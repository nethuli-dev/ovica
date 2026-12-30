"""The two database scripts, run against the temporary server only."""

import importlib.util
import json
import re
from pathlib import Path

import psycopg
import pytest
from temporary_postgres import closed_port, temporary_server

from ovica_api import knowledge, loader, migrate

SCRIPTS = Path(__file__).parent.parent / "scripts"
NAMES = ["migrate_database", "load_knowledge"]
CODE = re.compile(r"--apply ([0-9a-f]{12})$", re.MULTILINE)


@pytest.fixture
def run(monkeypatch, capsys, server):
    """Runs a script with a chosen database address."""

    def run_script(name, url, *arguments, server_id=server.server_id):
        monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", server_id)
        if url is None:
            monkeypatch.delenv("OVICA_DATABASE_URL", raising=False)
        else:
            monkeypatch.setenv("OVICA_DATABASE_URL", url)
        spec = importlib.util.spec_from_file_location(
            name, SCRIPTS / f"{name}.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        code = module.main(list(arguments))
        printed = capsys.readouterr()
        return code, printed.out + printed.err

    return run_script


@pytest.fixture
def confirm(run):
    """Previews, then applies with the code that the preview showed."""

    def preview_and_apply(name, url, *arguments):
        status, shown = run(name, url, *arguments)
        assert status == 0, shown
        [code] = CODE.findall(shown)
        return run(name, url, *arguments, "--apply", code)

    return preview_and_apply


@pytest.fixture
def content(monkeypatch, tmp_path):
    """Lets a test edit a copy of the content file."""
    file = tmp_path / "pcos.json"
    raw = json.loads(knowledge.CONTENT_FILE.read_text())
    monkeypatch.setattr(
        knowledge.read_content, "__defaults__", (file,)
    )

    def edit(change=lambda raw: None):
        change(raw)
        file.write_text(json.dumps(raw))

    edit()
    return edit


def count_tables(server):
    with server.connect() as connection:
        return connection.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname = 'ovica_content'"
        ).fetchone()[0]


def count_shown(server):
    with server.connect() as connection:
        return connection.execute(
            "SELECT count(*) FROM ovica_content.passages"
            " WHERE retired_at IS NULL"
        ).fetchone()[0]


def test_the_whole_setup(run, confirm, server):
    status, shown = run("migrate_database", server.url)
    assert status == 0 and "Preview only" in shown
    assert 'Target: database "postgres" as user "ovica" on 127.0.0.1' in shown
    assert f"port {server.port}" in shown
    assert "Address read from: this terminal" in shown
    assert count_tables(server) == 0

    status, shown = confirm("migrate_database", server.url)
    assert status == 0 and "run 0001_create_content_tables" in shown
    assert "Done" in shown
    assert count_tables(server) == 6

    status, shown = run("load_knowledge", server.url)
    assert status == 0 and "Preview only" in shown
    assert "add 19 in passages" in shown
    assert "title: About PCOS" in shown and "newly shown: articles/" in shown
    assert server.password not in shown
    assert count_shown(server) == 0

    status, shown = confirm("load_knowledge", server.url)
    assert status == 0 and "add 19 in passages" in shown and "Done" in shown
    assert count_shown(server) == 19

    for name in NAMES:
        for arguments in [[], ["--apply", "0" * 12]]:
            status, shown = run(name, server.url, *arguments)
            assert status == 0 and "up to date" in shown


def test_an_ordinary_database_user_is_enough(run, confirm, server):
    """As in the setup steps: the user owns the database, and nothing else."""
    with server.connect() as connection:
        connection.autocommit = True
        connection.execute("CREATE ROLE plain LOGIN PASSWORD 'p@ss'")
        connection.execute("CREATE DATABASE plain OWNER plain")
    try:
        url = f"postgresql://plain:p%40ss@127.0.0.1:{server.port}/plain"
        for name in NAMES:
            status, shown = confirm(name, url)
            assert status == 0 and "Done" in shown
        assert count_tables(server) == 0  # In the other database.
    finally:
        with server.connect() as connection:
            connection.autocommit = True
            connection.execute("DROP DATABASE plain")
            connection.execute("DROP ROLE plain")


# The code.


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("code", ["", "0" * 12, "yes"])
def test_a_wrong_code_changes_nothing(run, confirm, server, name, code):
    if name == "load_knowledge":
        confirm("migrate_database", server.url)
    before = count_tables(server)
    status, shown = run(name, server.url, "--apply", code)
    assert status == 1 and "The code does not match" in shown
    assert count_tables(server) == before
    if before:
        assert count_shown(server) == 0


def test_a_code_does_not_work_after_the_content_changes(
    run, confirm, server, content
):
    confirm("migrate_database", server.url)
    [code] = CODE.findall(run("load_knowledge", server.url)[1])

    def edit(raw):
        raw["articles"][0]["passages"][0]["text"] += " One more sentence."

    content(edit)
    status, shown = run("load_knowledge", server.url, "--apply", code)
    assert status == 1 and "The code does not match" in shown
    assert count_shown(server) == 0


def test_a_code_does_not_work_after_the_database_changes(
    run, confirm, server, content
):
    confirm("migrate_database", server.url)
    confirm("load_knowledge", server.url)

    def edit(raw):
        raw["articles"][0]["written_on"] = "2026-12-29"

    content(edit)
    [code] = CODE.findall(run("load_knowledge", server.url)[1])
    with server.connect() as connection:
        connection.execute(
            "UPDATE ovica_content.articles SET written_on = '2020-01-01'"
            " WHERE slug = 'about-pcos'"
        )
    status, shown = run("load_knowledge", server.url, "--apply", code)
    assert status == 1 and "The code does not match" in shown


def test_a_code_does_not_work_for_another_database(run, confirm, server):
    """The same names and plan, on another server and in another database."""
    [code] = CODE.findall(run("migrate_database", server.url)[1])
    with temporary_server() as other:
        status, shown = run(
            "migrate_database",
            other.url,
            "--apply",
            code,
            server_id=other.server_id,
        )
        assert status == 1 and "The code does not match" in shown
        # The expected ID is still that of the first server.
        for arguments in [[], ["--apply", code]]:
            status, shown = run("migrate_database", other.url, *arguments)
            assert status == 1 and "OVICA_DATABASE_SERVER_ID" in shown
            assert "Target" not in shown and other.server_id not in shown
        assert count_tables(other) == 0

    with server.connect() as connection:
        connection.autocommit = True
        connection.execute("CREATE DATABASE other")
    try:
        url = server.url.replace("/postgres", "/other")
        status, shown = run("migrate_database", url, "--apply", code)
        assert status == 1 and "The code does not match" in shown
    finally:
        with server.connect() as connection:
            connection.autocommit = True
            connection.execute("DROP DATABASE other")


def test_a_code_does_not_work_with_other_options(
    run, confirm, server, content
):
    confirm("migrate_database", server.url)
    confirm("load_knowledge", server.url)
    with server.connect() as connection:
        connection.execute(
            "UPDATE ovica_content.passages SET retired_at = now()"
            " WHERE id IN ('how-common', 'fertility')"
        )
    first = ["--restore", "passages/how-common"]
    second = ["--restore", "passages/fertility"]
    [code] = CODE.findall(run("load_knowledge", server.url, *first)[1])
    status, _ = run("load_knowledge", server.url, *second, "--apply", code)
    assert status == 1 and count_shown(server) == 17
    # The command that the preview prints includes the options.
    status, shown = run("load_knowledge", server.url, *first)
    assert f"load_knowledge.py --restore passages/how-common --apply {code}" in (
        shown
    )
    status, _ = run("load_knowledge", server.url, *first, "--apply", code)
    assert status == 0 and count_shown(server) == 18


# Refusals.


@pytest.mark.parametrize("arguments", [[], ["--apply", "0" * 12]])
def test_loading_needs_the_tables_first(run, server, arguments):
    status, shown = run("load_knowledge", server.url, *arguments)
    assert status == 1 and "Run migrate_database.py first" in shown
    assert count_tables(server) == 0


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("arguments", [[], ["--apply", "0" * 12]])
def test_a_redirect_is_refused(run, server, monkeypatch, name, arguments):
    monkeypatch.setenv("PGHOSTADDR", "127.0.0.1")
    status, shown = run(name, server.url, *arguments)
    monkeypatch.delenv("PGHOSTADDR")
    assert status == 1 and "unset PGHOSTADDR" in shown
    assert "Target" not in shown
    assert count_tables(server) == 0


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("arguments", [[], ["--apply", "0" * 12]])
def test_failures_are_clear_and_hide_the_password(run, server, name, arguments):
    with closed_port() as port:
        url = f"postgresql://ovica:SECRET@127.0.0.1:{port}/x"
        status, shown = run(name, url, *arguments)
    assert status == 1 and "Nothing was changed" in shown
    assert "SECRET" not in shown

    status, shown = run(name, server.url, *arguments)
    assert server.password not in shown

    status, shown = run(name, "postgresql://ovica:SECRET@/x", *arguments)
    assert status == 1 and "must look exactly like" in shown
    assert "SECRET" not in shown

    status, shown = run(name, None, *arguments)
    assert status == 1 and "OVICA_DATABASE_URL is missing" in shown


def test_problems_are_shown_and_give_no_code(run, confirm, server, content):
    confirm("migrate_database", server.url)
    confirm("load_knowledge", server.url)

    def edit(raw):
        raw["articles"][0]["title"] = "Something else"

    content(edit)
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and "old: About PCOS" in shown
    assert "--same-meaning articles/about-pcos" in shown
    assert not CODE.findall(shown)

    option = ["--same-meaning", "articles/about-pcos"]
    status, shown = confirm("load_knowledge", server.url, *option)
    assert status == 0 and "Done" in shown


def test_a_content_file_that_is_not_valid(run, server, content):
    def edit(raw):
        raw["withdrawn"] = ["passages/how-common"]

    content(edit)
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and "Withdrawn IDs are in use" in shown


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize(
    "option", [["--aply"], ["--a", "x"], ["--app", "x"], ["--apply"]]
)
def test_only_the_full_option_can_write(run, server, name, option):
    with pytest.raises(SystemExit):
        run(name, server.url, *option)
    assert count_tables(server) == 0


def test_the_options_reach_the_loader(run, confirm, server, content):
    confirm("migrate_database", server.url)
    confirm("load_knowledge", server.url)
    name = "passages/how-common"
    kept = []

    def withdraw(raw):
        kept.append(raw["articles"][0]["passages"].pop())
        raw["withdrawn"] = [name]

    def undo(raw):
        raw["articles"][0]["passages"].append(kept.pop())
        raw["withdrawn"] = []

    content(withdraw)
    status, shown = confirm("load_knowledge", server.url)
    assert status == 0 and f"no longer shown: {name}" in shown
    content(undo)
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and "withdrawn permanently" in shown
    options = ["--undo-withdrawal", name, "--restore", name]
    status, shown = confirm("load_knowledge", server.url, *options)
    assert status == 0 and f"shown again: {name}" in shown
    assert count_shown(server) == 19


def test_registering_withdrawn_ids_in_a_new_database(
    run, confirm, server, content
):
    option = "--initialize-withdrawals"
    names = ["passages/how-common", "sources/old-source"]
    confirm("migrate_database", server.url)

    def withdraw(raw):
        raw["articles"][0]["passages"].pop()
        raw["withdrawn"] = names

    content(withdraw)
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and option in shown and not CODE.findall(shown)

    status, shown = run("load_knowledge", server.url, option)
    assert status == 0 and "Preview only" in shown
    assert "Register 2 permanently withdrawn IDs" in shown
    assert all(f"\n    {name}\n" in shown for name in names)
    [code] = CODE.findall(shown)
    assert f"load_knowledge.py {option} --apply {code}" in shown
    assert count_shown(server) == 0

    # The code is not enough without the option, or after another edit.
    for arguments in [["--apply", code], [option, "--apply", "0" * 12]]:
        status, _ = run("load_knowledge", server.url, *arguments)
        assert status == 1 and count_shown(server) == 0
    content(lambda raw: raw["withdrawn"].append("passages/another"))
    status, shown = run("load_knowledge", server.url, option, "--apply", code)
    assert status == 1 and "code does not match" in shown
    content(lambda raw: raw["withdrawn"].pop())

    status, shown = run("load_knowledge", server.url, option, "--apply", code)
    assert status == 0 and "Done" in shown and count_shown(server) == 18
    # It works once. After that, the normal command is enough.
    status, shown = run("load_knowledge", server.url, option)
    assert status == 1 and "already has rows" in shown
    assert not CODE.findall(shown)
    status, shown = run("load_knowledge", server.url)
    assert status == 0 and "up to date" in shown


@pytest.fixture
def nowhere():
    """An address that is complete, but where nothing answers."""
    with closed_port() as port:
        yield f"postgresql://ovica:x@127.0.0.1:{port}/postgres"


def test_a_valid_file_does_try_to_connect(run, nowhere, content, monkeypatch):
    """So the next tests show that a bad file is refused before that."""
    ports = []
    connect = psycopg.connect

    def recorded(**options):
        ports.append(options["port"])
        return connect(**options)

    monkeypatch.setattr(psycopg, "connect", recorded)
    status, shown = run("load_knowledge", nowhere)
    assert status == 1 and "could not be reached" in shown
    assert [f":{port}/" in nowhere for port in ports] == [True]


MISSING = object()


def set_list(value):
    def change(raw):
        raw.pop("withdrawn", None)
        if value is not MISSING:
            raw["withdrawn"] = value

    return change


def every_row(server):
    with server.connect() as connection:
        return {
            table: connection.execute(
                f"SELECT xmin::text, t::text FROM ovica_content.{table} t"
                " ORDER BY 2"
            ).fetchall()
            for table in [
                "sources",
                "articles",
                "passages",
                "passage_sources",
                "withdrawals",
            ]
        }


@pytest.mark.parametrize("option", [[], ["--initialize-withdrawals"]])
@pytest.mark.parametrize("value", [MISSING, None, "passages/x", {}, ["Bad"]])
def test_a_file_that_does_not_declare_its_list_writes_nothing(
    run, confirm, server, nowhere, content, option, value
):
    """Uses a code that was correct for a valid file with the same content."""
    confirm("migrate_database", server.url)

    def shorten(raw):
        raw["articles"][0]["passages"].pop()
        raw["withdrawn"] = ["passages/how-common"] if option else []

    content(shorten)
    [code] = CODE.findall(run("load_knowledge", server.url, *option)[1])
    before = every_row(server)
    assert not any(before.values())

    content(set_list(value))
    for url in [server.url, nowhere]:  # It fails before it connects.
        for arguments in [[], ["--apply", code]]:
            status, shown = run("load_knowledge", url, *option, *arguments)
            assert status == 1 and "content file is not valid" in shown
            assert "\n  withdrawn" in shown and "Target:" not in shown
            assert "reached" not in shown
            assert not CODE.findall(shown)
    assert every_row(server) == before


@pytest.mark.parametrize("option", [[], ["--initialize-withdrawals"]])
@pytest.mark.parametrize("place", ["withdrawn", "passage"])
def test_a_file_with_a_repeated_key_writes_nothing(
    run, confirm, server, nowhere, content, tmp_path, option, place
):
    """The last value is the valid one, so its code would be correct."""
    confirm("migrate_database", server.url)

    def shorten(raw):
        raw["articles"][0]["passages"].pop()
        raw["withdrawn"] = ["passages/how-common"] if option else []

    content(shorten)
    [code] = CODE.findall(run("load_knowledge", server.url, *option)[1])
    before = every_row(server)

    file = tmp_path / "pcos.json"
    key, extra = {
        "withdrawn": ('"withdrawn": ', '["passages/hidden"], '),
        "passage": ('"heading": ', '"Hidden", '),
    }[place]
    text = file.read_text()
    file.write_text(text.replace(key, key + extra + key, 1))

    for url in [server.url, nowhere]:  # It fails before it connects.
        for arguments in [[], ["--apply", code]]:
            status, shown = run("load_knowledge", url, *option, *arguments)
            assert status == 1 and "written more than once" in shown
            assert f"  {key.split(':')[0]} in " in shown
            assert "Target:" not in shown and "idden" not in shown
            assert "reached" not in shown
            assert not CODE.findall(shown)
    assert every_row(server) == before

    # Without the repeated key, the same code works.
    file.write_text(text)
    status, _ = run("load_knowledge", server.url, *option, "--apply", code)
    assert status == 0 and count_shown(server) == 18


def test_a_file_that_is_not_json_is_a_clear_failure(run, server, tmp_path, content):
    (tmp_path / "pcos.json").write_text('{"withdrawn": [')
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and "FAILED: the content file is not valid" in shown


def test_a_content_file_that_cannot_be_read(run, server, tmp_path, content):
    (tmp_path / "pcos.json").unlink()
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and shown == (
        "FAILED: the content file could not be read: No such file or "
        "directory\n"
    )


def test_an_unknown_key_cannot_control_the_terminal(run, server, content):
    content(lambda raw: raw.update({"x\x1b[2J": "PRIVATE_VALUE"}))
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and "  x\\x1b[2J: Extra inputs" in shown
    assert "\x1b" not in shown and "PRIVATE_VALUE" not in shown


@pytest.mark.parametrize(
    ("name", "module", "function"),
    [
        ("load_knowledge", loader, "preview_content"),
        ("migrate_database", migrate, "preview_migrations"),
    ],
)
def test_postgresql_refuses_a_change_during_a_preview(
    run, confirm, server, monkeypatch, name, module, function
):
    """Stands in for a mistake in the preview: it writes, then goes on."""
    confirm("migrate_database", server.url)
    preview = getattr(module, function)
    reached = []

    def write_first(connection, *arguments):
        reached.append(True)
        connection.execute(
            "INSERT INTO ovica_content.withdrawals VALUES ('x', now())"
        )
        return preview(connection, *arguments)

    monkeypatch.setattr(module, function, write_first)
    status, shown = run(name, server.url)
    assert reached and status == 1
    assert "25006" in shown  # PostgreSQL's code for "read-only transaction".
    assert not any(every_row(server).values())


def test_changed_sources_are_confirmed_by_name(run, confirm, server, content):
    confirm("migrate_database", server.url)
    confirm("load_knowledge", server.url)
    content(lambda raw: raw["articles"][0]["passages"][0]["references"].pop())
    option = ["--sources-checked", "passages/what-is-pcos"]
    status, shown = run("load_knowledge", server.url)
    assert status == 1 and " ".join(option) in shown
    assert not CODE.findall(shown)
    status, shown = run("load_knowledge", server.url, *option)
    assert f"load_knowledge.py {' '.join(option)} --apply" in shown
    status, shown = confirm("load_knowledge", server.url, *option)
    assert status == 0 and "Done" in shown


def test_an_empty_list_loads_normally(run, confirm, server, content):
    confirm("migrate_database", server.url)
    content(set_list([]))
    status, shown = confirm("load_knowledge", server.url)
    assert status == 0 and "Done" in shown and count_shown(server) == 19


@pytest.mark.parametrize("value", [MISSING, []])
def test_an_older_file_cannot_bypass_the_registered_ids(
    run, confirm, server, content, value
):
    confirm("migrate_database", server.url)
    kept = []

    def withdraw(raw):
        kept.append(raw["articles"][0]["passages"].pop())
        raw["withdrawn"] = ["passages/how-common"]

    content(withdraw)
    status, _ = confirm(
        "load_knowledge", server.url, "--initialize-withdrawals"
    )
    assert status == 0
    before = every_row(server)

    def make_older(raw):
        raw["articles"][0]["passages"].append(kept.pop())
        set_list(value)(raw)

    content(make_older)
    for option in [[], ["--initialize-withdrawals"]]:
        for arguments in [[], ["--apply", "0" * 12]]:
            status, shown = run(
                "load_knowledge", server.url, *option, *arguments
            )
            assert status == 1 and not CODE.findall(shown)
            if value is MISSING:
                assert "Field required" in shown
            else:
                assert "was withdrawn permanently" in shown
    assert every_row(server) == before


def test_the_help_and_the_guide_explain_the_registration(run, server, capsys):
    with pytest.raises(SystemExit) as stopped:
        run("load_knowledge", server.url, "--help")
    assert stopped.value.code == 0
    shown = " ".join(capsys.readouterr().out.split())
    assert "--initialize-withdrawals only for the first load of a new" in shown
    assert "cannot check their spelling" in shown
    document = (SCRIPTS.parent.parent / "OVICA_PROJECT.md").read_text()
    assert "load_knowledge.py --initialize-withdrawals --apply CODE" in document


# The setup steps in OVICA_PROJECT.md.


def test_the_identification_step_only_reads_and_finds_the_id(server):
    document = (SCRIPTS.parent.parent / "OVICA_PROJECT.md").read_text()
    section = document.split("#### Identify the server")[1]
    command = section.index("psql -X")
    assert command < section.index("createuser -h") < section.index("createdb -h")
    assert "stop here" in section[command : section.index("createuser -h")]

    script = section.split("<<'SQL'\n")[1].split("\nSQL\n")[0]
    lines = script.splitlines()
    assert lines[:2] == ["\\x on", "BEGIN READ ONLY;"]
    assert lines[-1] == "ROLLBACK;"
    statements = " ".join(lines[2:-1]).split(";")[:-1]
    assert len(statements) == 4
    with server.connect() as connection:
        connection.read_only = True
        results = [connection.execute(s).fetchall() for s in statements]
    [identity] = results[0]
    assert identity[0].startswith("PostgreSQL 16")
    assert identity[1] == str(server.folder / "data")
    assert str(identity[2]) == "127.0.0.1" and identity[3] == server.port
    assert identity[4] == "scram-sha-256"
    assert str(identity[5]) == server.server_id
    assert {row[5] for row in results[1]} == {"scram-sha-256"}
