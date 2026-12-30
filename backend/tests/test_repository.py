"""The connection, and how its problems are reported.

test_loader.py checks the content.
"""

import traceback
from dataclasses import replace

import psycopg
import pytest
from pydantic import SecretStr
from temporary_postgres import closed_port, temporary_server

from ovica_api import database
from ovica_api.database import (
    StorageError,
    UnsafeConnection,
    read_target,
    run_in_transaction,
)
from ovica_api.repository import PostgresRepository

PASSWORD = "PRIVATE_PASSWORD_MARKER"


def nothing(connection):
    return None


@pytest.mark.parametrize("fixture", ["empty_database", "migrated"])
def test_a_database_without_content_is_unavailable(request, fixture):
    address = request.getfixturevalue(fixture)
    assert not PostgresRepository(address).is_available()


def test_missing_tables_are_an_error(empty_database):
    with pytest.raises(StorageError):
        PostgresRepository(empty_database).passages()


@pytest.mark.parametrize("read_only", [True, False])
@pytest.mark.parametrize("problem", ["no server", "wrong password"])
def test_errors_do_not_reveal_the_connection(
    server, problem, read_only, caplog
):
    caplog.set_level("DEBUG")
    address = replace(server.address, password=SecretStr(PASSWORD))
    with closed_port() as port:
        if problem == "no server":
            address = replace(address, port=port, user="somebody")
        with pytest.raises(StorageError) as caught:
            run_in_transaction(address, nothing, read_only=read_only)
    error = caught.value
    assert error.__context__ is None and error.__cause__ is None
    shown = "".join(traceback.format_exception(error)) + error.detail
    assert PASSWORD not in shown and "somebody" not in shown
    assert "could not be reached, or it refused the login" in error.detail
    # The driver may log the server's address at DEBUG level, which is off by
    # default. It must never log the password.
    assert PASSWORD not in caplog.text
    assert PASSWORD not in repr(address)


# Redirection. The guard in temporary_postgres.py is not needed here: the
# application has to refuse by itself, before it calls the driver.


@pytest.fixture
def connections(monkeypatch):
    """Records every attempt to connect."""
    attempts = []
    connect = psycopg.connect

    def recorded(**options):
        attempts.append(options)
        return connect(**options)

    monkeypatch.setattr(psycopg, "connect", recorded)
    return attempts


@pytest.mark.parametrize(
    "name",
    """PGHOST PGHOSTADDR PGPORT PGDATABASE PGUSER PGPASSWORD PGPASSFILE
    PGSERVICE PGSERVICEFILE PGSYSCONFDIR PGOPTIONS PGSSLMODE PGREQUIREAUTH
    PGTARGETSESSIONATTRS PGLOADBALANCEHOSTS PGSOMETHINGNEW""".split(),
)
@pytest.mark.parametrize("read_only", [True, False])
def test_every_pg_variable_stops_the_connection(
    server, monkeypatch, connections, name, read_only
):
    monkeypatch.setenv(name, "PRIVATE_VALUE")
    with pytest.raises(UnsafeConnection, match="not available") as caught:
        run_in_transaction(server.address, nothing, read_only=read_only)
    assert connections == []
    assert name in caught.value.detail
    assert "PRIVATE_VALUE" not in caught.value.detail


def test_nothing_is_left_for_the_driver_to_fill_in(server, connections):
    run_in_transaction(server.address, nothing, read_only=True)
    [options] = connections
    assert options["host"] == options["hostaddr"] == "127.0.0.1"
    assert options["port"] == server.port
    assert options["dbname"] == "postgres" and options["user"] == "ovica"
    assert options["password"] == server.password
    assert options["require_auth"] == "scram-sha-256"


def test_a_connection_that_reached_another_server_is_refused(
    server, monkeypatch
):
    """The second protection, if a redirect ever got past the first.

    The other server is a second temporary one, standing in for a developer's
    own.
    """
    with temporary_server() as other:
        connect = psycopg.connect

        def redirected(**options):
            options |= {"port": other.port, "password": other.password}
            return connect(**options)

        monkeypatch.setattr(psycopg, "connect", redirected)
        done = []
        for read_only in [True, False]:
            with pytest.raises(UnsafeConnection) as caught:
                run_in_transaction(
                    server.address, done.append, read_only=read_only
                )
            assert "did not reach" in caught.value.detail
            # The names, port and password are all right. Only the ID is not.
            same_names = replace(other.address, server_id=server.server_id)
            with pytest.raises(UnsafeConnection) as caught:
                run_in_transaction(
                    same_names, done.append, read_only=read_only
                )
            assert "OVICA_DATABASE_SERVER_ID" in caught.value.detail
            assert other.server_id not in caught.value.detail
        assert done == []


@pytest.mark.parametrize(
    ("part", "value"),
    [("database", "other"), ("user", "other"), ("port", 1), ("server_id", "1")],
)
def test_the_server_must_confirm_each_part(server, monkeypatch, part, value):
    real = read_target
    monkeypatch.setattr(
        database, "read_target", lambda c: replace(real(c), **{part: value})
    )
    with pytest.raises(UnsafeConnection):
        run_in_transaction(server.address, nothing, read_only=False)


def test_a_server_that_accepts_any_password_is_refused(server):
    """It could be any program: it did not prove that it knows the password."""
    rules = server.folder / "data" / "pg_hba.conf"
    original = rules.read_text()

    def use(text):
        rules.write_text(text)
        # The superuser's own rule stays first, so that tests can still log in.
        with server.connect() as connection:
            connection.execute("SELECT pg_reload_conf()")

    with server.connect() as connection:
        connection.execute("CREATE ROLE visitor LOGIN")
    try:
        use(f"host all visitor 127.0.0.1/32 trust\n{original}")
        visitor = replace(server.address, user="visitor")
        with pytest.raises(StorageError) as caught:
            run_in_transaction(visitor, nothing, read_only=True)
        assert "scram-sha-256" in caught.value.detail
    finally:
        use(original)
        with server.connect() as connection:
            connection.execute("DROP ROLE visitor")


# What the developer is told about the result.


def test_a_step_that_fails_says_that_nothing_changed(server):
    with pytest.raises(StorageError) as caught:
        run_in_transaction(
            server.address, lambda c: c.execute("SELECT 1/0"), read_only=False
        )
    assert "Nothing was changed" in caught.value.detail


def test_only_the_code_of_a_database_error_is_shown(server):
    """PostgreSQL's own text can repeat the values of a row."""

    def work(connection):
        connection.execute("CREATE TEMP TABLE t (a text PRIMARY KEY)")
        for _ in range(2):
            connection.execute("INSERT INTO t VALUES ('PRIVATE_VALUE')")

    with pytest.raises(StorageError) as caught:
        run_in_transaction(server.address, work, read_only=False)
    assert caught.value.detail == (
        "PostgreSQL refused a step. Nothing was changed."
        " (PostgreSQL error code 23505)"
    )
    shown = "".join(traceback.format_exception(caught.value))
    assert "PRIVATE_VALUE" not in shown


@pytest.mark.parametrize("saved", [True, False])
def test_a_connection_lost_while_saving_has_an_unknown_result(
    server, monkeypatch, saved
):
    commit = psycopg.Connection.commit

    def lost(connection):
        if connection.info.transaction_status.name == "INTRANS":
            if saved:
                commit(connection)
            connection.close()
            raise psycopg.OperationalError("connection lost")

    def work(connection):
        connection.execute("CREATE SCHEMA ovica_content")
        monkeypatch.setattr(psycopg.Connection, "commit", lost)

    with pytest.raises(StorageError) as caught:
        run_in_transaction(server.address, work, read_only=False)
    monkeypatch.undo()
    assert "NOT KNOWN" in caught.value.detail
    assert "othing was changed" not in caught.value.detail
    with server.connect() as connection:
        found = connection.execute(
            "SELECT to_regnamespace('ovica_content') IS NOT NULL"
        ).fetchone()
    assert found == (saved,)


def test_a_connection_lost_before_saving_changes_nothing(server):
    def work(connection):
        connection.execute("CREATE SCHEMA ovica_content")
        pid = connection.info.backend_pid
        with server.connect() as other:
            other.execute("SELECT pg_terminate_backend(%s)", (pid,))
        connection.execute("SELECT 1")

    with pytest.raises(StorageError) as caught:
        run_in_transaction(server.address, work, read_only=False)
    assert "Nothing was changed" in caught.value.detail
