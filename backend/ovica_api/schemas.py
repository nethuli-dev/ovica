"""The shapes of the API's requests and responses."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from ovica_api.knowledge import NOTICE, Article, ArticleSummary, Passage

MAX_QUESTION_LENGTH = 1000


class Health(BaseModel):
    server: Literal["ok"] = "ok"
    database: Literal["ok", "unavailable"]


class Topics(BaseModel):
    topics: list[ArticleSummary]


class Topic(Article):
    notice: str = NOTICE


class RetrieveRequest(BaseModel):
    # Extra fields are refused, so that health records cannot be attached.
    model_config = ConfigDict(extra="forbid", strict=True)

    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=MAX_QUESTION_LENGTH,
        ),
    ]


class RetrieveResponse(BaseModel):
    """Passages that share words with the question. Not an answer to it."""

    passages: list[Passage]
    notice: str = NOTICE


class Problem(BaseModel):
    detail: str


class InvalidRequest(Problem):
    problems: list[str]  # Kinds of problem, such as "string_too_long".
