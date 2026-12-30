import pytest
from temporary_postgres import (
    block_other_servers,
    block_private_file,
    clear_postgres_environment,
    temporary_server,
)

from ovica_api import settings
from ovica_api.database import run_in_transaction
from ovica_api.knowledge import (
    Article,
    ArticleSummary,
    Citation,
    Passage,
    read_content,
)
from ovica_api.migrate import apply_migrations, read_migrations

# When pytest starts, before any test can connect to anything.
clear_postgres_environment()
block_other_servers()
block_private_file()


def accept(plan):
    """Confirms any plan. Only the scripts need the code."""


@pytest.fixture(autouse=True)
def _no_private_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "ENV_FILE", tmp_path / "no.env")
    monkeypatch.delenv(settings.NAME, raising=False)
    monkeypatch.delenv(settings.SERVER_ID_NAME, raising=False)


@pytest.fixture(scope="session")
def _server():
    with temporary_server() as server:
        yield server


@pytest.fixture
def server(_server):
    """The temporary server, confirmed again for each test, and emptied."""
    with _server.connect() as connection:
        connection.execute("DROP SCHEMA IF EXISTS ovica_content CASCADE")
    return _server


@pytest.fixture
def empty_database(server):
    """The address of a database without tables."""
    return server.address


@pytest.fixture
def migrated(empty_database):
    """The address of a database with empty content tables."""
    run_in_transaction(
        empty_database,
        lambda c: apply_migrations(c, read_migrations(), accept),
        read_only=False,
    )
    return empty_database


class MemoryRepository:
    """The real content without a database, for fast tests."""

    def __init__(self):
        content = read_content()
        sources = {source.id: source for source in content.sources}
        self._articles = [
            Article(
                **entry.model_dump(exclude={"passages"}),
                passages=[
                    Passage(
                        id=passage.id,
                        article_slug=entry.slug,
                        heading=passage.heading,
                        text=passage.text,
                        sources=[
                            Citation(
                                **sources[ref.source_id].model_dump(),
                                section=ref.section,
                            )
                            for ref in passage.references
                        ],
                    )
                    for passage in entry.passages
                ],
            )
            for entry in content.articles
        ]

    def is_available(self):
        return True

    def articles(self):
        return [
            ArticleSummary(**article.model_dump(exclude={"passages"}))
            for article in self._articles
        ]

    def article(self, slug):
        return next((a for a in self._articles if a.slug == slug), None)

    def passages(self):
        return [p for article in self._articles for p in article.passages]


@pytest.fixture
def memory():
    return MemoryRepository()
