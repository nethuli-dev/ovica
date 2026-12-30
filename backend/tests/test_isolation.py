"""Destructive test SQL must never reach another server."""

import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import psycopg
import pytest
from temporary_postgres import (
    HOST,
    NotTemporary,
    PrivateFile,
    closed_port,
    temporary_server,
)

BACKEND = Path(__file__).resolve().parent.parent


def test_the_temporary_server_is_confirmed(server):
    server.confirm()


@pytest.mark.parametrize(
    "change", [{"name": "ovica-test-other"}, {"folder": Path("/tmp/none")}]
)
def test_a_server_that_does_not_match_is_refused(server, change):
    expected = replace(server, **change)
    with server.connect() as connection:
        with pytest.raises(NotTemporary):
            expected.check(connection)


def test_a_server_that_cannot_be_reached_is_refused(server):
    with closed_port() as port:
        with pytest.raises(NotTemporary):
            replace(server, port=port).confirm()


def test_the_temporary_server_needs_its_password(server):
    """Other programs on this Mac can reach the port, but not log in."""
    wrong = replace(server, password="wrong")
    for host in [HOST, str(server.folder)]:
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, psycopg\n"
                "try:\n    psycopg.connect(sys.argv[1])\n"
                "except psycopg.OperationalError as e:\n"
                "    print('password' in str(e))",
                f"host={host} port={server.port} user=ovica dbname=postgres",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        assert result.stdout.strip() == "True"
    with pytest.raises(NotTemporary):
        wrong.confirm()
    assert server.password not in repr(server)


@pytest.mark.parametrize("name", ["PGHOSTADDR", "PGSERVICE", "PGPORT"])
def test_variables_that_redirect_are_refused(server, monkeypatch, name):
    monkeypatch.setenv(name, "1")
    with pytest.raises(NotTemporary, match=name):
        server.confirm()


@pytest.mark.parametrize(
    "address",
    [
        "",
        "postgresql://ovica:x@localhost:5432/ovica",
        "postgresql://ovica:x@127.0.0.1:5432/ovica",
        "postgresql://ovica:x@127.0.0.1/ovica",
        "host=/tmp dbname=ovica",
        "service=other",
    ],
)
@pytest.mark.parametrize(
    "connect", [lambda a: psycopg.connect(a), lambda a: psycopg.Connection.connect(a)]
)  # fmt: skip
def test_direct_connections_to_other_servers_are_blocked(
    server, address, connect
):
    with pytest.raises(NotTemporary, match="only connect to the temporary"):
        connect(address)


def test_two_temporary_servers_are_not_confused(server):
    with temporary_server() as other:
        other.confirm()
        with pytest.raises(NotTemporary):
            replace(server, port=other.port, password=other.password).confirm()


@pytest.mark.parametrize("path", [BACKEND / ".env", str(BACKEND / ".env")])
def test_the_private_settings_file_cannot_be_opened(path):
    # Refused before the file is opened, so this reads nothing.
    with pytest.raises(PrivateFile):
        open(path)
    with pytest.raises(PrivateFile):
        Path(path).read_text()


def test_the_environment_is_cleared_before_tests_start():
    code = (
        "import os, conftest;"
        "print([n for n in os.environ"
        " if n.startswith('PG') or n.startswith('OVICA_DATABASE')])"
    )
    dangerous = {
        "PGHOST": "x",
        "PGHOSTADDR": "x",
        "PGSERVICE": "x",
        "PGPASSWORD": "x",
        "OVICA_DATABASE_URL": "x",
        "OVICA_DATABASE_SERVER_ID": "x",
    }
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).parent,
        env={**os.environ, **dangerous},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "[]"
