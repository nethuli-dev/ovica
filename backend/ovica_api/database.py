"""Connects to PostgreSQL. All database work goes through one function.

Before any work starts, it checks that the connection reached the server and
the database that the settings name. Any doubt stops it.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from ovica_api.settings import HOST, DatabaseAddress

type Connection = psycopg.Connection[dict[str, Any]]

# Any fixed number works. It names the lock that all of Ovica's changes share.
_CHANGE_LOCK = 684_220_147

_CANNOT_CONNECT = (
    "PostgreSQL could not be reached, or it refused the login. Nothing was "
    "changed. Check that it is running, that OVICA_DATABASE_URL is correct, "
    "and that the server uses scram-sha-256 passwords."
)
_WRONG_TARGET = (
    "The connection did not reach the database that OVICA_DATABASE_URL names. "
    "Nothing was changed."
)
_WRONG_SERVER = (
    "This is not the PostgreSQL server that OVICA_DATABASE_SERVER_ID names. "
    "Nothing was changed. Find out which server is answering before you change "
    "that setting."
)
_UNKNOWN_RESULT = (
    "The connection failed while the changes were being saved. They were "
    "either all saved or not saved at all, and it is NOT KNOWN which. Run the "
    "preview again to find out."
)


class StorageError(Exception):
    """The database could not be used.

    The message is safe for anyone. `detail` is for the developer. Neither
    contains the password.
    """

    def __init__(self, detail: str = "") -> None:
        super().__init__("The educational content is not available right now.")
        self.detail = detail


class UnsafeConnection(StorageError):
    """The connection might go, or went, to the wrong database."""


class RefusedChange(Exception):
    """A change was stopped before anything was saved."""


@dataclass(frozen=True)
class Target:
    """The database that was reached.

    The server reports everything except the port, which is the one that the
    driver connected to.
    """

    database: str
    user: str
    port: int
    server_id: str  # Made by PostgreSQL when a server is first created.
    database_id: int

    def __str__(self) -> str:
        return (
            f'database "{self.database}" as user "{self.user}" on {HOST}, '
            f"port {self.port} (server ID {self.server_id})"
        )


def check_environment() -> None:
    """PostgreSQL's driver obeys PG* variables. PGHOSTADDR, for example, can
    replace the server that an address names."""
    names = sorted(name for name in os.environ if name.startswith("PG"))
    if names:
        raise UnsafeConnection(
            "Nothing was changed, and no connection was made, because these "
            "variables could redirect it. Remove them with: unset "
            + " ".join(names)
        )


def run_in_transaction[T](
    address: DatabaseAddress, work: Callable[[Connection], T], *, read_only: bool
) -> T:
    """Saves everything that `work` does, or nothing if any part fails.

    With `read_only`, PostgreSQL itself refuses every change.
    """
    check_environment()
    problem = _CANNOT_CONNECT
    try:
        with psycopg.connect(
            host=HOST,
            hostaddr=HOST,
            port=address.port,
            dbname=address.database,
            user=address.user,
            password=address.password.get_secret_value(),
            # The password itself is never sent, and the server has to prove
            # that it was set up with the same one.
            require_auth="scram-sha-256",
            connect_timeout=3,
            row_factory=dict_row,
        ) as connection:
            problem = "PostgreSQL refused a step. Nothing was changed."
            connection.read_only = read_only
            # Reading: every query sees the same moment. Writing: queries see
            # the newest data, after waiting for the lock.
            connection.isolation_level = (
                IsolationLevel.REPEATABLE_READ
                if read_only
                else IsolationLevel.READ_COMMITTED
            )
            connection.execute("SET LOCAL search_path = pg_catalog")
            _check_target(connection, address)
            result = work(connection)
            if not read_only:
                problem = _UNKNOWN_RESULT
            # Leaving this block saves the changes.
        return result
    except psycopg.errors.LockNotAvailable:
        problem = (
            "Another program is changing the content. Nothing was changed. "
            "Try again when it has finished."
        )
    except psycopg.Error as error:
        # A fixed code, such as 42P01 for a missing table. The error's own text
        # is left out, because it can contain private details.
        if error.sqlstate:
            problem += f" (PostgreSQL error code {error.sqlstate})"
    # Raised outside the "except" block, so that the original error, which can
    # name the server and the user, is not attached.
    raise StorageError(problem)


def read_target(connection: Connection) -> Target:
    row = connection.execute(
        "SELECT current_database() AS database, current_user AS user,"
        " (SELECT system_identifier::text FROM pg_control_system())"
        " AS server_id,"
        " (SELECT oid::bigint FROM pg_database"
        " WHERE datname = current_database()) AS database_id"
    ).fetchone()
    assert row is not None
    return Target(port=connection.info.port, **row)


def _check_target(connection: Connection, address: DatabaseAddress) -> None:
    # "hostaddr" is the address really used. "host" is only a name.
    target = read_target(connection)
    reached = (
        connection.info.hostaddr,
        target.port,
        target.database,
        target.user,
    )
    if reached != (HOST, address.port, address.database, address.user):
        raise UnsafeConnection(_WRONG_TARGET)
    # Another server could have the same names and password.
    if target.server_id != address.server_id:
        raise UnsafeConnection(_WRONG_SERVER)


def lock_for_changes(connection: Connection) -> None:
    """Lets only one of Ovica's scripts change the database at a time.

    It does not stop other programs, which do not ask for this lock.
    PostgreSQL releases the lock when the transaction ends, however it ends.
    """
    connection.execute("SET LOCAL lock_timeout = '3s'")
    row = connection.execute(
        "SELECT pg_try_advisory_xact_lock(%s) AS locked", (_CHANGE_LOCK,)
    ).fetchone()
    if row is None or not row["locked"]:
        raise RefusedChange(
            "Another Ovica script is changing this database. Nothing was "
            "changed. Try again when it has finished."
        )
