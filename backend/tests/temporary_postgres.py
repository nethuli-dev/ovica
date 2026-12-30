"""A real PostgreSQL server for tests: temporary, private and empty.

Tests run destructive SQL, so they may only ever reach this server. Four
protections work together:

1. Settings that could redirect a connection are removed.
2. The server needs a random password, and answers on this Mac only.
3. `block_other_servers` refuses any connection to another server, before it is
   made, and confirms the server's identity after it.
4. `block_private_file` refuses to open backend/.env.

The last two cover Python code in the test process that uses psycopg and opens
files in the usual way. They do not cover other programs that a test starts.
"""

import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import tuple_row
from pydantic import SecretStr

from ovica_api.settings import HOST, NAME, SERVER_ID_NAME, DatabaseAddress

_HOMEBREW = "/opt/homebrew/opt/postgresql@16/bin"
_PRIVATE_FILE = Path(__file__).resolve().parent.parent / ".env"

_running: dict[int, "TemporaryServer"] = {}  # By port.
_closed_ports: set[int] = set()
_real_connect = psycopg.Connection.connect


class NotTemporary(Exception):
    """The server could not be confirmed, so nothing destructive may run."""


class PrivateFile(Exception):
    """A test tried to open the developer's own settings."""


def clear_postgres_environment() -> None:
    """PostgreSQL reads PG* variables, and PGHOSTADDR can even replace the
    server that an address names."""
    for name in list(os.environ):
        if name.startswith("PG") or name in (NAME, SERVER_ID_NAME):
            del os.environ[name]


@dataclass(frozen=True)
class TemporaryServer:
    folder: Path
    name: str  # Random, and set when the server starts.
    port: int
    password: str = field(repr=False)
    server_id: str = ""

    @property
    def address(self) -> DatabaseAddress:
        return DatabaseAddress(
            "ovica",
            SecretStr(self.password),
            self.port,
            "postgres",
            self.server_id,
        )

    @property
    def url(self) -> str:
        return (
            f"postgresql://ovica:{self.password}@{HOST}:{self.port}/postgres"
        )

    def confirm(self) -> None:
        """Raises NotTemporary unless the address reaches this server."""
        with self.connect():
            pass

    @contextmanager
    def connect(self) -> Iterator[psycopg.Connection]:
        """How a test runs its own SQL."""
        problem = None
        try:
            connection = psycopg.connect(self.url, connect_timeout=3)
        except psycopg.Error:
            problem = "The temporary server could not be reached."
        if problem:
            raise NotTemporary(problem)
        with connection:
            self.check(connection)
            connection.rollback()  # Ends the check's own transaction.
            yield connection

    def check(self, connection: psycopg.Connection) -> None:
        """Changes nothing. Any doubt counts as "not temporary"."""
        try:
            row = connection.cursor(row_factory=tuple_row).execute(
                "SELECT setting, pg_read_file('ovica-test-name')"
                " FROM pg_settings WHERE name = 'data_directory'"
            ).fetchone()  # fmt: skip
        except psycopg.Error:
            row = None
        if row != (str(self.folder / "data"), self.name):
            raise NotTemporary("This is not the temporary test server.")


def _guarded_connect(conninfo: str = "", **options):
    leftover = [name for name in os.environ if name.startswith("PG")]
    if leftover:
        raise NotTemporary(f"These variables are set: {leftover}")
    given = conninfo_to_dict(
        conninfo,
        **{
            name: options[name]
            for name in ("host", "hostaddr", "port", "service")
            if name in options
        },
    )
    port = int(given.get("port") or 0)
    if (
        given.get("host") != HOST
        or given.get("hostaddr", HOST) != HOST
        or "service" in given
        or port not in _running.keys() | _closed_ports
    ):
        raise NotTemporary("Tests may only connect to the temporary server.")
    connection = _real_connect(conninfo, **options)
    if connection.info.user == "ovica":  # Others may not read the identity.
        try:
            _running[port].check(connection)
        except BaseException:
            connection.close()
            raise
        connection.rollback()  # Ends the check's own transaction.
    return connection


def block_other_servers() -> None:
    def refuse(*_, **__):
        raise NotTemporary("Tests may not use asynchronous connections.")

    psycopg.connect = _guarded_connect
    psycopg.Connection.connect = _guarded_connect
    psycopg.AsyncConnection.connect = refuse


def block_private_file() -> None:
    """Python calls this before it opens any file."""

    def check(event: str, arguments: tuple) -> None:
        if event == "open" and isinstance(arguments[0], (str, bytes, Path)):
            path = os.path.abspath(os.fsdecode(arguments[0]))
            if path == str(_PRIVATE_FILE):
                raise PrivateFile("Tests may not open backend/.env.")

    sys.addaudithook(check)


@contextmanager
def closed_port() -> Iterator[int]:
    """A port that is reserved, and where nothing answers."""
    with socket.socket() as reserved:
        reserved.bind((HOST, 0))
        port = reserved.getsockname()[1]
        _closed_ports.add(port)
        try:
            yield port
        finally:
            _closed_ports.remove(port)


@contextmanager
def temporary_server() -> Iterator[TemporaryServer]:
    """Starts a server, then stops and removes it."""
    clear_postgres_environment()
    path = os.pathsep.join([os.environ.get("PATH", ""), _HOMEBREW])
    initdb = shutil.which("initdb", path=path)
    if initdb is None:
        raise NotTemporary("PostgreSQL is missing: brew install postgresql@16")
    pg_ctl = Path(initdb).with_name("pg_ctl")
    # A short path, because macOS limits the length of a socket's path.
    # Resolved, because /tmp is a link on macOS. Only this user can open it.
    folder = Path(tempfile.mkdtemp(prefix="ovica-pg-", dir="/tmp")).resolve()
    data = folder / "data"
    with socket.socket() as free:
        free.bind((HOST, 0))
        port = free.getsockname()[1]
    server = TemporaryServer(
        folder,
        f"ovica-test-{secrets.token_hex(8)}",
        port,
        secrets.token_hex(16),
    )
    password_file = folder / "password"
    password_file.write_text(server.password)

    def run(*command: str | Path) -> None:
        # LC_ALL: PostgreSQL may refuse to start on macOS without it.
        environment = {**os.environ, "LC_ALL": "C"}
        subprocess.run(
            command, check=True, env=environment, stdout=subprocess.DEVNULL
        )

    options = f"-c listen_addresses={HOST} -p {port} -k {folder} -c fsync=off"
    try:
        run(initdb, "-D", data, "-U", "ovica", "-A", "scram-sha-256",
            f"--pwfile={password_file}", "-E", "UTF8",
            "--no-sync")  # fmt: skip
        password_file.unlink()
        (data / "ovica-test-name").write_text(server.name)
        report = subprocess.run(
            [pg_ctl.with_name("pg_controldata"), "-D", data],
            check=True, env={**os.environ, "LC_ALL": "C"},
            capture_output=True, text=True,
        ).stdout  # fmt: skip
        [server_id] = re.findall(r"system identifier: +([0-9]+)", report)
        server = replace(server, server_id=server_id)
        run(pg_ctl, "-D", data, "-l", folder / "log", "-o", options, "-w",
            "start")  # fmt: skip
        _running[port] = server
        try:
            yield server
        finally:
            del _running[port]
            run(pg_ctl, "-D", data, "-m", "immediate", "-w", "stop")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
