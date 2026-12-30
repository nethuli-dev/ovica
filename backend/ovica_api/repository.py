"""Reads the educational content from PostgreSQL. It never writes.

It never receives a user's question.
"""

import logging
from typing import Any, Protocol

from pydantic import ValidationError

from ovica_api.database import Connection, StorageError, run_in_transaction
from ovica_api.knowledge import Article, ArticleSummary, Citation, Passage
from ovica_api.settings import DatabaseAddress

# Python prints warnings to the terminal, also when Uvicorn runs the API. Log
# only a StorageError's `detail`, which never contains private information.
_log = logging.getLogger(__name__)

# Withdrawn content stays in the database, but is never shown. A passage is
# also hidden if a source that it currently uses is withdrawn, because part of
# its text may rest on that source. A retired link is only ignored: the
# passage stays visible while it has another one.
#
# loader.py predicts the result of this query. Change both together.
_SELECT_CONTENT = """
WITH hidden AS (
    SELECT name FROM ovica_content.withdrawals WHERE undone_at IS NULL
    UNION ALL
    SELECT 'articles/' || slug FROM ovica_content.articles
    WHERE retired_at IS NOT NULL
    UNION ALL
    SELECT 'passages/' || id FROM ovica_content.passages
    WHERE retired_at IS NOT NULL
    UNION ALL
    SELECT 'sources/' || id FROM ovica_content.sources
    WHERE retired_at IS NOT NULL
)
SELECT a.slug, a.title AS article_title, a.summary, a.written_on,
       p.id AS passage_id, p.heading, p.text,
       s.id, s.publisher, s.title, s.url, s.condition_name, s.page_date,
       s.checked_on, s.attribution, ps.section
FROM ovica_content.articles a
JOIN ovica_content.passages p ON p.article_slug = a.slug
JOIN ovica_content.passage_sources ps ON ps.passage_id = p.id
JOIN ovica_content.sources s ON s.id = ps.source_id
WHERE ps.retired_at IS NULL
  AND 'articles/' || a.slug NOT IN (SELECT name FROM hidden)
  AND 'passages/' || p.id NOT IN (SELECT name FROM hidden)
  AND NOT EXISTS (
      SELECT FROM ovica_content.passage_sources other
      WHERE other.passage_id = p.id
        AND other.retired_at IS NULL
        AND 'sources/' || other.source_id IN (SELECT name FROM hidden)
  )
ORDER BY a.position, p.position, ps.position
"""


def select_content(connection: Connection) -> list[dict[str, Any]]:
    """What readers can see: one row for each source of each passage."""
    return connection.execute(_SELECT_CONTENT).fetchall()


class KnowledgeRepository(Protocol):
    """What the API needs. Tests can supply it without a database."""

    def is_available(self) -> bool: ...
    def articles(self) -> list[ArticleSummary]: ...
    def article(self, slug: str) -> Article | None: ...
    def passages(self) -> list[Passage]: ...


class PostgresRepository:
    def __init__(self, address: DatabaseAddress) -> None:
        self._address = address

    def is_available(self) -> bool:
        """True only if the content can be read, not just the server reached."""
        try:
            if self._read():
                return True
        except StorageError:  # Already logged.
            return False
        _log.warning(
            "The database has no content to show. Run load_knowledge.py."
        )
        return False

    def articles(self) -> list[ArticleSummary]:
        return [
            ArticleSummary(**article.model_dump(exclude={"passages"}))
            for article in self._read()
        ]

    def article(self, slug: str) -> Article | None:
        return next((a for a in self._read() if a.slug == slug), None)

    def passages(self) -> list[Passage]:
        return [p for article in self._read() for p in article.passages]

    def _read(self) -> list[Article]:
        """Reads everything with one query, so that a load that happens at the
        same time cannot mix old and new content.

        Logs why it failed, because the API's replies do not say."""
        try:
            return _articles(
                run_in_transaction(
                    self._address, select_content, read_only=True
                )
            )
        except StorageError as error:
            _log.warning("The content cannot be read. %s", error.detail)
            raise


def _articles(rows: list[dict[str, Any]]) -> list[Article]:
    """Refuses everything if one row is not valid, for example because it was
    changed by hand. Showing the rest could hide that something is wrong."""
    try:
        return _build(rows)
    except ValidationError as error:
        # Only the names of the columns. The values could be anything.
        fields = {
            [part for part in problem["loc"] if isinstance(part, str)][-1]
            for problem in error.errors()
        }
    # Raised outside the "except" block, so that the values are not attached.
    raise StorageError(
        "A stored row is not valid. Check these columns: "
        + ", ".join(sorted(fields))
    )


def _build(rows: list[dict[str, Any]]) -> list[Article]:
    # One row for each source of each passage, in order.
    articles: dict[str, dict[str, Any]] = {}
    passages: dict[str, dict[str, Any]] = {}
    for row in rows:
        slug = row.pop("slug")
        article = {
            "slug": slug,
            "title": row.pop("article_title"),
            "summary": row.pop("summary"),
            "written_on": row.pop("written_on"),
            "passages": [],
        }
        passage = {
            "id": row.pop("passage_id"),
            "article_slug": slug,
            "heading": row.pop("heading"),
            "text": row.pop("text"),
            "sources": [],
        }
        kept = articles.setdefault(slug, article)
        if passage["id"] not in passages:
            passages[passage["id"]] = passage
            kept["passages"].append(passage)
        passages[passage["id"]]["sources"].append(Citation(**row))
    return [Article(**article) for article in articles.values()]
