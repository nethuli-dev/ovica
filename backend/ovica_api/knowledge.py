"""The educational content: its shape, and the checks it must pass.

`content/pcos.json` is where the content is written and reviewed. A script
copies it into PostgreSQL, and the API reads only from PostgreSQL.
"""

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

CONTENT_FILE = Path(__file__).parent / "content" / "pcos.json"

NOTICE = (
    "General education, not medical advice or a diagnosis. This content was "
    "written from the listed sources and has not been reviewed by a "
    "clinician. For questions about your own health, please speak to a "
    "healthcare professional. If it may be urgent, contact your local "
    "emergency services."
)

# The API accepts the same length in an address, so every article can be opened.
MAX_ID_LENGTH = 80


def _written_as_a_day(value: Any) -> Any:
    """Pydantic alone also accepts numbers: 0 would become 1970-01-01."""
    if type(value) is date:  # From PostgreSQL. A datetime is not accepted.
        return value
    if isinstance(value, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value
    ):
        return value
    raise ValueError("a date must be text, such as 2026-12-28")


Day = Annotated[date, BeforeValidator(_written_as_a_day)]
Id = Annotated[
    str,
    StringConstraints(
        pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=MAX_ID_LENGTH
    ),
]
Text = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Model):
    """A page that the content is based on."""

    id: Id
    publisher: Text
    title: Text  # Exactly as the source writes it.
    url: Annotated[str, StringConstraints(pattern=r"^https://\S+$")]
    condition_name: Text  # The name this source uses: PCOS, PMOS or both.
    page_date: Text  # The date shown on the page.
    checked_on: Day  # When we read it.
    attribution: Text | None = None  # Wording that its licence asks for.


class Citation(Source):
    """A source, with the section of the page that a passage is based on."""

    section: Text


class Passage(_Model):
    """A short piece of an article, with its sources."""

    id: Id
    article_slug: Id
    heading: Text
    text: Text
    sources: list[Citation]


class ArticleSummary(_Model):
    slug: Id
    title: Text
    summary: Text
    written_on: Day


class Article(ArticleSummary):
    passages: list[Passage]


# The next classes describe the content file, where a passage names its
# sources by ID instead of repeating them.


class Reference(_Model):
    source_id: Id
    section: Text


class PassageEntry(_Model):
    id: Id
    heading: Text
    text: Text
    references: list[Reference] = Field(min_length=1)


class ArticleEntry(ArticleSummary):
    passages: list[PassageEntry] = Field(min_length=1)


def _short_enough(name: str) -> str:
    if len(name.split("/")[1]) > MAX_ID_LENGTH:
        raise ValueError(f"an ID has at most {MAX_ID_LENGTH} characters")
    return name


WithdrawnId = Annotated[
    str,
    StringConstraints(
        pattern=r"^(sources|articles|passages)/[a-z0-9]+(-[a-z0-9]+)*$"
    ),
    AfterValidator(_short_enough),
]


class KnowledgeBase(_Model):
    sources: list[Source] = Field(min_length=1)
    articles: list[ArticleEntry] = Field(min_length=1)
    # IDs that must never be used again, such as "passages/unsafe-advice". The
    # loader copies them into PostgreSQL, where they stay. Every file must have
    # this list, even if it is empty, so that a forgotten one is noticed.
    withdrawn: list[WithdrawnId]

    @model_validator(mode="after")
    def _check_ids(self) -> Self:
        source_ids = [source.id for source in self.sources]
        passages = [p for a in self.articles for p in a.passages]
        _refuse_duplicates("source", source_ids)
        _refuse_duplicates("article", [a.slug for a in self.articles])
        _refuse_duplicates("passage", [p.id for p in passages])
        for passage in passages:
            used = [reference.source_id for reference in passage.references]
            unknown = set(used) - set(source_ids)
            if unknown:
                raise ValueError(f"{passage.id}: unknown sources {unknown}")
            if len(set(passage.references)) != len(passage.references):
                raise ValueError(f"{passage.id}: repeated reference")
        used_ids = {f"sources/{id}" for id in source_ids}
        used_ids |= {f"articles/{article.slug}" for article in self.articles}
        used_ids |= {f"passages/{passage.id}" for passage in passages}
        returned = sorted(used_ids.intersection(self.withdrawn))
        if returned:
            raise ValueError(f"Withdrawn IDs are in use: {returned}")
        return self


def _refuse_duplicates(kind: str, ids: list[str]) -> None:
    repeated = [id for id, count in Counter(ids).items() if count > 1]
    if repeated:
        raise ValueError(f"Repeated {kind} IDs: {repeated}")


class ContentError(ValueError):
    """The content file cannot be used. The message is safe to print: it has
    no control characters, and says where a problem is, not what was written.
    """


class _JsonObject(dict[str, Any]):
    """A JSON object that remembers which keys were written more than once."""

    def __init__(self, pairs: list[tuple[str, Any]]) -> None:
        # An ordinary dictionary would silently keep only the last value.
        super().__init__(pairs)
        counts = Counter(key for key, _ in pairs)
        self.repeated = [key for key, count in counts.items() if count > 1]


_NOT_VALID = "the content file is not valid."
_MOST_PROBLEMS = 20


def _refuse_repeated_keys(text: bytes) -> None:
    try:
        found = _repeated_keys(json.loads(text, object_pairs_hook=_JsonObject))
    except RecursionError:
        raise ContentError(
            f"{_NOT_VALID} It has too many levels."
        ) from None
    if found:
        raise ContentError(
            f"{_NOT_VALID} The same key is written more than once:\n" + "\n".join(found)
        )


def _repeated_keys(value: Any, place: str = "") -> list[str]:
    """Says where each repeated key is, but never shows its values."""
    if isinstance(value, _JsonObject):
        found = [
            f'  "{_safe(key)}" in {place or "the top level"}'
            for key in value.repeated
        ]
        inside = [(_safe(key), item) for key, item in value.items()]
    elif isinstance(value, list):
        found = []
        inside = [(f"item {n}", item) for n, item in enumerate(value, 1)]
    else:
        return []
    for name, item in inside:
        found += _repeated_keys(item, f"{place} > {name}" if place else name)
    return found


def _safe(key: str) -> str:
    """Control characters as codes, because a key can be any text."""
    return ascii(key)[1:-1][:60]


def read_content(file: Path = CONTENT_FILE) -> KnowledgeBase:
    """Raises only ContentError, whatever is wrong with the file."""
    try:
        text = file.read_bytes()
        _refuse_repeated_keys(text)
        return KnowledgeBase.model_validate_json(text)
    except ContentError:
        raise
    except OSError as error:
        reason = error.strerror or "unknown reason"
        problem = f"the content file could not be read: {reason}"
    except ValidationError as error:
        problem = "\n".join([_NOT_VALID, *_problem_lines(error)])
    except ValueError as error:  # Not JSON, or not UTF-8 text.
        where = (
            f" See line {error.lineno}, column {error.colno}."
            if isinstance(error, json.JSONDecodeError)
            else ""
        )
        problem = f"{_NOT_VALID} It is not proper JSON.{where}"
    # Raised outside the "except" blocks, so that the original error, which can
    # repeat the content, is not attached.
    raise ContentError(problem)


def _problem_lines(error: ValidationError) -> list[str]:
    """Pydantic's own text repeats the values, and prints keys as they are."""
    problems = error.errors(
        include_input=False, include_context=False, include_url=False
    )
    lines = []
    for problem in problems[:_MOST_PROBLEMS]:
        place = " > ".join(
            f"item {part + 1}" if isinstance(part, int) else _safe(part)
            for part in problem["loc"]
        )
        lines.append(f"  {place or 'the whole file'}: {problem['msg']}")
    if len(problems) > _MOST_PROBLEMS:
        lines.append(f"  and {len(problems) - _MOST_PROBLEMS} more")
    return lines
