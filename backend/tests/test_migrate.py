import re
import threading
from pathlib import Path

import pytest
from conftest import accept

import ovica_api
from ovica_api.database import (
    RefusedChange,
    StorageError,
    lock_for_changes,
    run_in_transaction,
)
from ovica_api.migrate import (
    Migration,
    MigrationError,
    _structure,
    apply_migrations,
    check_migrations,
    pending_migrations,
    read_migrations,
)

BACKEND = Path(ovica_api.__file__).parent.parent
NAMES = ["0001_create_content_tables", "0002_permanent_withdrawals"]
EXTRA = Migration("0003_more", "CREATE TABLE ovica_content.more (id int);")


@pytest.fixture
def migrate(empty_database):
    return lambda migrations, confirm=accept: run_in_transaction(
        empty_database,
        lambda c: apply_migrations(c, migrations, confirm).changes,
        read_only=False,
    )


@pytest.fixture
def pending(empty_database):
    return lambda migrations: run_in_transaction(
        empty_database,
        lambda c: pending_migrations(c, migrations),
        read_only=True,
    )


def names(migrations):
    return [migration.name for migration in migrations]


def tables(server):
    with server.connect() as connection:
        rows = connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='ovica_content'"
        )
        return {row[0] for row in rows}


def test_each_migration_runs_once(migrate, server):
    first = read_migrations()
    assert names(migrate(first)) == NAMES
    assert migrate(first) == []
    assert names(migrate([*first, EXTRA])) == ["0003_more"]
    assert migrate([*first, EXTRA]) == []
    assert tables(server) == {
        "schema_migrations",
        "sources",
        "articles",
        "passages",
        "passage_sources",
        "withdrawals",
        "more",
    }


def test_the_preview_changes_nothing(pending, server):
    assert names(pending(read_migrations())) == NAMES
    assert tables(server) == set()


def test_postgresql_refuses_changes_in_read_only_mode(empty_database, server):
    with pytest.raises(StorageError):
        run_in_transaction(
            empty_database,
            lambda c: apply_migrations(c, read_migrations(), accept),
            read_only=True,
        )
    assert tables(server) == set()


def test_a_plan_that_is_not_confirmed_changes_nothing(migrate, server):
    def refuse(plan):
        raise RefusedChange("no")

    with pytest.raises(RefusedChange):
        migrate(read_migrations(), refuse)
    assert tables(server) == set()


def test_an_edited_or_missing_migration_is_refused(migrate, server):
    first, second = read_migrations()
    edited = Migration(first.name, first.sql + " ")
    renamed = Migration("0001_other", first.sql)
    migrate([first, second, EXTRA])
    before = tables(server)
    third = Migration("0004_x", "CREATE TABLE ovica_content.x (id int)")
    for changed in [
        [edited, second, EXTRA],
        [renamed, second, EXTRA],
        [first, second],
    ]:
        with pytest.raises(MigrationError):
            migrate(changed)
    with pytest.raises(MigrationError):
        migrate([edited, second, EXTRA, third])
    assert tables(server) == before


def test_a_failed_migration_leaves_nothing_behind(migrate, server):
    broken = Migration("0003_broken", "CREATE TABLE ovica_content.x (id nope)")
    with pytest.raises(StorageError) as caught:
        migrate([*read_migrations(), broken])
    assert "Nothing was changed" in caught.value.detail
    assert tables(server) == set()


def test_tables_from_elsewhere_are_left_alone(migrate, server):
    with server.connect() as connection:
        connection.execute("CREATE SCHEMA ovica_content")
        connection.execute("CREATE TABLE ovica_content.articles (note text)")
        connection.execute("INSERT INTO ovica_content.articles VALUES ('x')")
    with pytest.raises(MigrationError, match="not created by these"):
        migrate(read_migrations())
    with server.connect() as connection:
        rows = connection.execute("SELECT note FROM ovica_content.articles")
        assert rows.fetchall() == [("x",)]


@pytest.mark.parametrize(
    "change",
    [
        "ALTER TABLE ovica_content.articles ADD COLUMN extra text",
        "ALTER TABLE ovica_content.articles DROP COLUMN summary",
        "ALTER TABLE ovica_content.articles ALTER COLUMN title DROP NOT NULL",
        "ALTER TABLE ovica_content.passages"
        " DROP CONSTRAINT passages_article_slug_fkey",
        "CREATE INDEX extra ON ovica_content.articles (title)",
        "CREATE TABLE ovica_content.extra (id int)",
        "DROP TABLE ovica_content.passage_sources",
        "ALTER TABLE ovica_content.schema_migrations DROP COLUMN structure",
        "DELETE FROM ovica_content.schema_migrations",
        "CREATE RULE quiet AS ON UPDATE TO ovica_content.articles"
        " DO INSTEAD NOTHING",
        "CREATE VIEW ovica_content.v AS SELECT 1 AS x",
        "ALTER TABLE ovica_content.articles ENABLE ROW LEVEL SECURITY",
        "ALTER TABLE ovica_content.articles FORCE ROW LEVEL SECURITY",
        "CREATE POLICY p ON ovica_content.articles USING (false)",
        "ALTER TABLE ovica_content.passages DISABLE TRIGGER ALL",
        "ALTER TABLE ovica_content.withdrawals SET UNLOGGED",
    ],
)
def test_tables_changed_by_hand_are_noticed(migrate, pending, server, change):
    migrate(read_migrations())
    assert pending(read_migrations()) == []
    with server.connect() as connection:
        connection.execute(change)
    for step in [pending, migrate]:
        with pytest.raises(MigrationError):
            step(read_migrations())


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (
            "CREATE VIEW ovica_content.v AS SELECT 1 AS x",
            "CREATE OR REPLACE VIEW ovica_content.v AS SELECT 2 AS x",
        ),
        (
            "CREATE RULE r AS ON UPDATE TO ovica_content.articles DO ALSO"
            " NOTHING",
            "ALTER TABLE ovica_content.articles DISABLE RULE r",
        ),
        (
            "CREATE TRIGGER t BEFORE UPDATE ON ovica_content.articles"
            " EXECUTE FUNCTION suppress_redundant_updates_trigger()",
            "ALTER TABLE ovica_content.articles DISABLE TRIGGER t",
        ),
        (
            "CREATE POLICY p ON ovica_content.articles USING (true)",
            "ALTER POLICY p ON ovica_content.articles USING (false)",
        ),
    ],
)
def test_the_fingerprint_changes_with_each_part(
    migrate, empty_database, server, first, second
):
    migrate(read_migrations())
    seen = set()
    for change in [None, first, second]:
        if change:
            with server.connect() as connection:
                connection.execute(change)
        seen.add(run_in_transaction(empty_database, _structure, read_only=True))
    assert len(seen) == 3


def test_the_documentation_names_changes_that_are_not_noticed(
    migrate, pending, server
):
    """If one of these is noticed one day, correct OVICA_PROJECT.md."""
    migrate(read_migrations())
    with server.connect() as connection:
        connection.execute("GRANT USAGE ON SCHEMA ovica_content TO public")
        connection.execute("COMMENT ON TABLE ovica_content.articles IS 'x'")
        connection.execute(
            "CREATE FUNCTION ovica_content.f() RETURNS int LANGUAGE sql"
            " AS 'SELECT 1'"
        )
        connection.execute(
            "ALTER TABLE ovica_content.articles SET (fillfactor = 50)"
        )
    assert pending(read_migrations()) == []


# Checks before anything runs.


@pytest.mark.parametrize(
    "sql",
    [
        "COMMIT",
        "BEGIN",
        "CREATE TABLE ovica_content.a (id int); COMMIT;",
        "CREATE TABLE ovica_content.a (id int); -- note\nCoMmIt",
        "END; CREATE TABLE ovica_content.a (id int)",
        "ROLLBACK",
        "SAVEPOINT x",
        "PREPARE TRANSACTION 'x'",
        "SET search_path = public",
        "DROP TABLE ovica_content.articles",
        "TRUNCATE ovica_content.articles",
        "DELETE FROM ovica_content.articles",
        "UPDATE ovica_content.articles SET title = 'x'",
        "INSERT INTO ovica_content.articles VALUES ('x')",
        "ALTER TABLE ovica_content.articles DROP COLUMN title",
        "ALTER TABLE ovica_content.articles ADD a int, DROP COLUMN title",
        "ALTER TABLE ovica_content.articles ADD a int, ALTER title TYPE int",
        "ALTER TABLE ovica_content.articles RENAME TO x",
        "ALTER TABLE public.other ADD a int",
        "CREATE TABLE public.other (id int)",
        "CREATE TABLE IF NOT EXISTS ovica_content.a (id int)",
        "CREATE TABLE ovica_content.a (id) AS SELECT 1",
        "CREATE TABLE ovica_content.a"
        " (id text REFERENCES ovica_content.articles ON DELETE CASCADE)",
        "CREATE FUNCTION ovica_content.f() RETURNS int LANGUAGE sql"
        " AS 'SELECT 1'",
        "DO 'BEGIN COMMIT; END'",
        "CREATE TABLE ovica_content.a (id) AS TABLE ovica_content.articles",
        "CREATE TABLE ovica_content.a (id) AS VALUES (1)",
        "CREATE TABLE ovica_content.a (id)\nAS\nEXECUTE x",
        "CREATE TABLE ovica_content.a (id int DEFAULT random())",
        "CREATE TABLE ovica_content.a (id int DEFAULT (1 + f(2)))",
        "CREATE TABLE ovica_content.a (id int DEFAULT(1))",
        "CREATE TABLE ovica_content.a (id text DEFAULT current_user)",
        "CREATE TABLE ovica_content.a (id text DEFAULT 'x' || f ('y'))",
        "CREATE TABLE ovica_content.a (id int DEFAULT ovica_content.f())",
        "CREATE TABLE ovica_content.a (id int DEFAULT nextval('s'))",
        "CREATE TABLE ovica_content.a (id int CHECK (pg_sleep(9) IS NULL))",
        "CREATE TABLE ovica_content.a (id int, b int"
        " GENERATED ALWAYS AS (id + 1) STORED)",
        "CREATE TABLE ovica_content.a (id text REFERENCES public.other)",
        "CREATE INDEX i ON ovica_content.articles (f(title))",
        "CREATE INDEX i ON ovica_content.articles (title) WHERE f(title)",
        "ALTER TABLE ovica_content.articles ADD a xml"
        " DEFAULT query_to_xml('x', true, true, '')",
        "ALTER TABLE ovica_content.articles ADD a bool"
        " DEFAULT pg_terminate_backend(1)",
        # Ways to hide a statement from the check.
        "CREATE TABLE ovica_content.a (id text DEFAULT E'\\''); COMMIT; --')",
        "CREATE TABLE ovica_content.a (id text DEFAULT $$'$$); COMMIT; --'",
        "/* ' */ COMMIT; /* ' */",
        'CREATE TABLE ovica_content.a ("it\'s" int); COMMIT; --\'',
        "CREATE TABLE ovica_content.a (id int); --x\rCOMMIT",
        "CREATE TABLE ovica_content.a (id text DEFAULT 'x)",
        "",
        "-- only a comment",
        ";",
    ],
)
def test_unsafe_sql_is_refused_before_it_runs(migrate, server, sql):
    unsafe = Migration("0003_unsafe", sql)
    with pytest.raises(MigrationError, match="0003_unsafe"):
        check_migrations([*read_migrations(), unsafe])
    with pytest.raises(MigrationError):
        migrate([*read_migrations(), unsafe])
    assert tables(server) == set()


def test_ordinary_additions_are_allowed(migrate, server):
    more = Migration(
        "0003_more",
        "-- It's fine to commit, drop or \"quote\" things in a comment.\n"
        "CREATE TABLE ovica_content.topics (\n"
        "  id text PRIMARY KEY DEFAULT 'drop; commit; it''s text',\n"
        "  size numeric(4, 2) NOT NULL CHECK (size > 0),\n"
        "  name varchar(9) DEFAULT 'none' CHECK (length(name) > 1),\n"
        "  kind text DEFAULT 'as; f(x)' CHECK (kind IN ('a', 'as; f(x)')),\n"
        "  added timestamptz NOT NULL DEFAULT now(),\n"
        "  many int DEFAULT -1, few bool DEFAULT false, UNIQUE (name, kind)\n"
        ");\n"
        "ALTER TABLE ovica_content.articles ADD COLUMN topic text"
        " REFERENCES ovica_content.topics;\n"
        "ALTER TABLE ovica_content.articles"
        " ADD CONSTRAINT one_title UNIQUE (title, summary);\n"
        "CREATE UNIQUE INDEX by_size ON ovica_content.topics (size, id);\n",
    )
    assert names(migrate([*read_migrations(), more])) == [
        *NAMES,
        "0003_more",
    ]
    assert "topics" in tables(server)


GOOD = "CREATE TABLE ovica_content.a (id int);"


@pytest.mark.parametrize(
    "files",
    [
        [],
        ["2_add.sql"],
        ["0002_second.sql"],
        ["0001_first.sql", "0003_third.sql"],
        ["0001_first.sql", "0001_other.sql"],
        ["0000_zero.sql", "0001_first.sql"],
        ["0001_first.sql", "0002-second.sql"],
        ["0001_first.sql", "0002_Second.sql"],
        ["0001_first.sql", "0002_second.SQL"],
        ["0001_first.sql", "0002_second.txt"],
        ["0001_first.sql", ".0002_second.sql"],
    ],
)
def test_unexpected_files_are_refused(tmp_path, files):
    folder = tmp_path / "migrations"
    folder.mkdir()
    for file in files:
        (folder / file).write_text(GOOD)
    with pytest.raises(MigrationError):
        read_migrations(folder)


def test_a_missing_folder_is_refused_and_a_good_one_is_read(tmp_path):
    folder = tmp_path / "migrations"
    with pytest.raises(MigrationError, match="No migration files"):
        read_migrations(folder)
    folder.mkdir()
    for file in ["0002_second.sql", "0001_first.sql", ".DS_Store"]:
        (folder / file).write_text(GOOD)
    assert names(read_migrations(folder)) == ["0001_first", "0002_second"]


# Runs at the same time.


def test_a_second_run_is_refused_while_one_is_working(
    migrate, empty_database, server
):
    def second_run(connection):
        lock_for_changes(connection)
        with pytest.raises(RefusedChange, match="Another Ovica script"):
            migrate(read_migrations())

    run_in_transaction(empty_database, second_run, read_only=False)
    assert tables(server) == set()
    # The lock was released with the transaction.
    assert names(migrate(read_migrations())) == NAMES


def test_runs_at_the_same_moment_apply_each_migration_once(migrate, server):
    start = threading.Barrier(5)
    results = []

    def run():
        start.wait()
        try:
            results.append(len(migrate(read_migrations())))
        except RefusedChange:
            results.append("refused")

    threads = [threading.Thread(target=run) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 5
    assert results.count(len(NAMES)) == 1
    assert set(results) <= {0, len(NAMES), "refused"}
    with server.connect() as connection:
        history = connection.execute(
            "SELECT count(*) FROM ovica_content.schema_migrations"
        ).fetchone()
    assert history == (len(NAMES),)


def test_no_destructive_sql_in_the_application():
    """Migration files have a stricter check, in check_migrations."""
    files = [*BACKEND.glob("ovica_api/**/*.py"), *BACKEND.glob("scripts/*.py")]
    assert len(files) > 10
    destructive = re.compile(
        r"\b(drop\s+\w|truncate\s+\w|delete\s+from|on\s+delete|rename\s+to"
        r"|alter\s+table\s+\{)",
        re.IGNORECASE,
    )
    assert destructive.search("ALTER TABLE x DROP CONSTRAINT y")
    for file in files:
        assert not destructive.search(file.read_text(encoding="utf-8")), file
