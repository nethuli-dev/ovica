import json
import logging
import subprocess
import sys
from dataclasses import replace

import pytest
from conftest import accept
from fastapi.testclient import TestClient
from pydantic import SecretStr
from temporary_postgres import closed_port

from ovica_ai import provider
from ovica_api import repository, schemas
from ovica_api.database import (
    StorageError,
    UnsafeConnection,
    run_in_transaction,
)
from ovica_api.knowledge import (
    MAX_ID_LENGTH,
    NOTICE,
    KnowledgeBase,
    read_content,
)
from ovica_api.loader import apply_content
from ovica_api.main import create_app
from ovica_api.repository import PostgresRepository
from ovica_api.settings import SettingsError

DATABASE_LOG = "ovica_api.repository"
MARKER = "PRIVATE_QUESTION_MARKER"


READS = [
    ("GET", "/v1/topics"),
    ("GET", "/v1/topics/about-pcos"),
    ("POST", "/v1/retrieve"),
]


@pytest.fixture
def loaded(migrated):
    """The address of a database with the real content."""
    run_in_transaction(
        migrated,
        lambda connection: apply_content(
            connection, read_content(), accept
        ),
        read_only=False,
    )
    return migrated


def assert_all_unavailable(client):
    """Every reply is controlled, and says nothing about the reason."""
    health = client.get("/v1/health")
    assert health.status_code == 200
    assert health.json() == {"server": "ok", "database": "unavailable"}
    for method, path in READS:
        body = {"question": MARKER} if method == "POST" else None
        reply = client.request(method, path, json=body)
        assert reply.status_code == 503
        assert reply.json() == {"detail": str(StorageError())}


@pytest.fixture
def client(memory):
    return TestClient(create_app(memory))


@pytest.fixture
def offline_client():
    class Offline:
        def is_available(self):
            return False

        def _fail(self, *_):
            raise StorageError

        articles = article = passages = _fail

    return TestClient(create_app(Offline()))


def test_health(client):
    reply = client.get("/v1/health")
    assert reply.status_code == 200
    assert reply.json() == {"server": "ok", "database": "ok"}


def test_health_without_a_database(offline_client):
    reply = offline_client.get("/v1/health")
    assert reply.status_code == 200
    assert reply.json() == {"server": "ok", "database": "unavailable"}


def test_topics_link_to_articles_with_sources(client):
    topics = client.get("/v1/topics").json()["topics"]
    assert len(topics) == len(read_content().articles)
    for topic in topics:
        article = client.get(f"/v1/topics/{topic['slug']}").json()
        assert article["title"] == topic["title"]
        assert article["notice"] == NOTICE
        for passage in article["passages"]:
            assert passage["sources"]
            for source in passage["sources"]:
                assert source["url"].startswith("https://")
                assert source["title"] and source["section"]


def test_an_unknown_topic(client):
    assert client.get("/v1/topics/none").status_code == 404


@pytest.mark.parametrize("slug", ["UPPER", "a%00b", "a'b", "a" * 81])
def test_a_topic_name_with_unusual_characters(client, slug):
    assert client.get(f"/v1/topics/{slug}").status_code == 422


@pytest.mark.parametrize("name", ["PCOS", "PMOS"])
def test_retrieve(client, name):
    reply = client.post(
        "/v1/retrieve", json={"question": f" How common is {name}? "}
    )
    assert reply.status_code == 200
    body = reply.json()
    # Only passages: nothing that could be mistaken for an answer.
    assert set(body) == {"passages", "notice"}
    assert body["notice"] == NOTICE
    assert body["passages"][0]["id"] == "how-common"
    assert body["passages"][0]["sources"][0]["id"] == "who-pcos"


def test_retrieve_only_returns_reviewed_text(client, memory):
    known = {p.id: p.text for p in memory.passages()}
    question = {"question": f"Do my irregular periods mean PCOS? {MARKER}"}
    reply = client.post("/v1/retrieve", json=question)
    passages = reply.json()["passages"]
    assert passages
    assert all(known[p["id"]] == p["text"] for p in passages)
    assert MARKER not in reply.text


def test_retrieve_without_a_match(client):
    reply = client.post("/v1/retrieve", json={"question": "Capital of Peru?"})
    assert reply.status_code == 200
    assert reply.json() == {"passages": [], "notice": NOTICE}


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ({}, "missing"),
        ({"question": ""}, "string_too_short"),
        ({"question": " \n"}, "string_too_short"),
        ({"question": MARKER * 100}, "string_too_long"),
        ({"question": [MARKER]}, "string_type"),
        ({"question": "PCOS?", "symptoms": MARKER}, "extra_forbidden"),
        ({"question": "PCOS?", MARKER: 1}, "extra_forbidden"),
        ({"question": f"{MARKER}\ud800"}, "string_unicode"),
    ],
)
def test_invalid_questions_are_refused_without_repeating_them(
    client, body, problem
):
    reply = client.post(
        "/v1/retrieve",
        content=json.dumps(body),
        headers={"content-type": "application/json"},
    )
    assert reply.status_code == 422
    assert reply.json()["problems"] == [problem]
    assert MARKER not in reply.text


def test_broken_json_is_refused_without_repeating_it(client):
    reply = client.post(
        "/v1/retrieve",
        content=f'{{"question": "{MARKER}',
        headers={"content-type": "application/json"},
    )
    assert reply.status_code == 422
    assert MARKER not in reply.text


def test_a_question_cannot_be_put_in_the_address(client):
    # Addresses are written to server logs.
    assert client.get("/v1/retrieve?question=x").status_code == 405


@pytest.mark.parametrize(
    ("method", "path"),
    READS,
)
def test_database_problems_give_a_clear_error(offline_client, method, path):
    body = {"question": MARKER} if method == "POST" else None
    reply = offline_client.request(method, path, json=body)
    assert reply.status_code == 503
    assert reply.json() == {"detail": str(StorageError())}


def test_questions_are_not_logged_or_printed(client, caplog, capfd):
    caplog.set_level("DEBUG")
    client.post("/v1/retrieve", json={"question": MARKER})
    printed = capfd.readouterr()
    assert MARKER not in caplog.text + printed.out + printed.err


def test_the_whole_path_through_postgresql(migrated):
    run_in_transaction(
        migrated,
        lambda connection: apply_content(
            connection, read_content(), accept
        ),
        read_only=False,
    )
    client = TestClient(create_app(PostgresRepository(migrated)))
    assert client.get("/v1/health").json()["database"] == "ok"
    reply = client.post("/v1/retrieve", json={"question": "What is PMOS?"})
    ids = [passage["id"] for passage in reply.json()["passages"]]
    assert ids[:2] == ["what-is-pcos", "pcos-and-pmos-names"]


def test_starting_and_using_the_api_changes_no_tables(server):
    def tables():
        with server.connect() as connection:
            return connection.execute(
                "SELECT schemaname, tablename FROM pg_tables ORDER BY 1, 2"
            ).fetchall()

    before = tables()
    with TestClient(create_app(PostgresRepository(server.address))) as client:
        assert client.get("/v1/health").json()["database"] == "unavailable"
        assert client.get("/v1/topics").status_code == 503
    assert tables() == before


def test_only_the_agreed_endpoints_exist(client):
    # An AI answer endpoint must wait until AI-H1 and AI-H2 are resolved.
    assert set(client.get("/openapi.json").json()["paths"]) == {
        "/v1/health",
        "/v1/topics",
        "/v1/topics/{slug}",
        "/v1/retrieve",
    }


def test_the_api_does_not_load_the_ai_provider():
    code = (
        "import sys, ovica_api.main;"
        "print([m for m in sys.modules if m.split('.')[0] in"
        " ('openai', 'ovica_ai')])"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "[]"


def test_the_question_limit_matches_the_ai_provider():
    assert schemas.MAX_QUESTION_LENGTH == provider.MAX_QUESTION_LENGTH


def test_the_api_does_not_start_if_it_could_be_redirected(
    server, monkeypatch
):
    monkeypatch.setenv("OVICA_DATABASE_URL", server.url)
    monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", server.server_id)
    create_app()
    monkeypatch.setenv("PGHOSTADDR", "127.0.0.1")
    with pytest.raises(UnsafeConnection):
        create_app()


def test_the_api_does_not_start_with_an_incomplete_address(monkeypatch):
    monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", "1")
    monkeypatch.setenv("OVICA_DATABASE_URL", "postgresql://127.0.0.1/ovica")
    with pytest.raises(SettingsError):
        create_app()


def test_a_running_api_refuses_a_redirect_without_details(
    server, monkeypatch
):
    client = TestClient(create_app(PostgresRepository(server.address)))
    monkeypatch.setenv("PGHOSTADDR", "127.0.0.1")
    assert client.get("/v1/health").json()["database"] == "unavailable"
    reply = client.get("/v1/topics")
    assert reply.status_code == 503
    assert reply.json() == {"detail": str(StorageError())}


@pytest.mark.parametrize("server_id", [None, "", "unknown"])
def test_the_api_does_not_start_without_a_server_id(
    server, monkeypatch, server_id
):
    monkeypatch.setenv("OVICA_DATABASE_URL", server.url)
    if server_id is not None:
        monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", server_id)
    with pytest.raises(SettingsError, match="OVICA_DATABASE_SERVER_ID"):
        create_app()


def test_the_api_reads_nothing_from_an_unexpected_server(
    migrated, server, monkeypatch
):
    """The server has the right names, password, tables and content."""
    run_in_transaction(
        migrated,
        lambda connection: apply_content(
            connection, read_content(), accept
        ),
        read_only=False,
    )
    monkeypatch.setenv("OVICA_DATABASE_URL", server.url)
    monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", server.server_id)
    client = TestClient(create_app())
    assert client.get("/v1/health").json()["database"] == "ok"

    other = str(int(server.server_id) + 1)
    monkeypatch.setenv("OVICA_DATABASE_SERVER_ID", other)
    client = TestClient(create_app())
    assert client.get("/v1/health").json()["database"] == "unavailable"
    for reply in [
        client.get("/v1/topics"),
        client.get("/v1/topics/about-pcos"),
        client.post("/v1/retrieve", json={"question": "What is PCOS?"}),
    ]:
        assert reply.status_code == 503
        assert reply.json() == {"detail": str(StorageError())}


def test_postgresql_refuses_a_change_during_any_read(
    loaded, server, monkeypatch, caplog
):
    """Stands in for a mistake in the query: it writes, then goes on."""
    select = repository.select_content
    reached = []

    def write_first(connection):
        reached.append(True)
        connection.execute("UPDATE ovica_content.articles SET title = 'x'")
        return select(connection)

    monkeypatch.setattr(repository, "select_content", write_first)
    assert_all_unavailable(TestClient(create_app(PostgresRepository(loaded))))
    assert len(reached) == 1 + len(READS)
    assert "25006" in caplog.text  # "read-only transaction"
    with server.connect() as connection:
        changed = connection.execute(
            "SELECT count(*) FROM ovica_content.articles WHERE title = 'x'"
        ).fetchone()
    assert changed == (0,)


@pytest.mark.parametrize(
    ("change", "column"),
    [
        ("sources SET url = 'http://PRIVATE_VALUE'", "url"),
        ("sources SET publisher = ' '", "publisher"),
        ("passages SET text = ''", "text"),
        ("articles SET title = ''", "title"),
        ("articles SET written_on = 'infinity'", None),  # The driver refuses.
    ],
)
def test_an_invalid_stored_row_is_a_controlled_failure(
    loaded, server, caplog, change, column
):
    with server.connect() as connection:
        connection.execute(f"UPDATE ovica_content.{change}")
    # The client raises any error that the API does not handle.
    assert_all_unavailable(TestClient(create_app(PostgresRepository(loaded))))
    if column:
        assert f"Check these columns: {column}" in caplog.text
    assert "PRIVATE_VALUE" not in caplog.text
    with pytest.raises(StorageError) as caught:
        PostgresRepository(loaded).passages()
    assert caught.value.__context__ is None


@pytest.mark.parametrize(
    ("problem", "logged"),
    [
        ("stopped", "could not be reached"),
        ("password", "could not be reached"),
        ("server", "OVICA_DATABASE_SERVER_ID"),
        ("tables", "42P01"),
        ("variable", "unset PGHOSTADDR"),
    ],
)
def test_the_reason_is_logged_without_private_details(
    server, monkeypatch, caplog, problem, logged
):
    caplog.set_level(logging.WARNING)
    with closed_port() as port:
        address = {
            "stopped": replace(server.address, port=port),
            "password": replace(server.address, password=SecretStr("WRONG_PW")),
            "server": replace(server.address, server_id="987654321"),
        }.get(problem, server.address)
        if problem == "variable":
            monkeypatch.setenv("PGHOSTADDR", "PRIVATE_VALUE")
        assert_all_unavailable(
            TestClient(create_app(PostgresRepository(address)))
        )
    ours = [r for r in caplog.records if r.name == DATABASE_LOG]
    assert len(ours) == 1 + len(READS)
    assert all(logged in r.getMessage() for r in ours)
    assert all(r.exc_info is None for r in ours)
    for private in [
        MARKER,
        "WRONG_PW",
        "PRIVATE_VALUE",
        "987654321",
        "postgresql://",
        server.password,
        server.server_id,
    ]:
        assert private not in caplog.text


def test_a_database_without_content_is_logged(migrated, caplog):
    client = TestClient(create_app(PostgresRepository(migrated)))
    assert client.get("/v1/health").json()["database"] == "unavailable"
    assert "Run load_knowledge.py" in caplog.text


def test_the_log_reaches_the_terminal_under_uvicorn(server):
    """Uvicorn sets up only its own logs, so this has to be checked."""
    code = (
        "import logging.config, uvicorn.config;"
        "logging.config.dictConfig(uvicorn.config.LOGGING_CONFIG);"
        "import ovica_api.repository as r;"
        "r._log.warning('REASON')"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stderr.strip() == "REASON"


def test_the_longest_article_id_can_be_opened(migrated):
    raw = read_content().model_dump()
    slug = raw["articles"][0]["slug"] = "a" * MAX_ID_LENGTH
    run_in_transaction(
        migrated,
        lambda connection: apply_content(
            connection, KnowledgeBase.model_validate(raw), accept
        ),
        read_only=False,
    )
    client = TestClient(create_app(PostgresRepository(migrated)))
    assert slug in {t["slug"] for t in client.get("/v1/topics").json()["topics"]}
    assert client.get(f"/v1/topics/{slug}").status_code == 200
    assert client.get(f"/v1/topics/{slug}a").status_code == 422
