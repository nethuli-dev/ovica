"""The web API. Start it from the backend folder with:

    .venv/bin/uvicorn --factory ovica_api.main:create_app

It gives no AI answers. Do not add them before findings AI-H1 (unsafe
medical statements) and AI-H2 (unsupported answers) are resolved and tested.
"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ovica_api.database import StorageError, check_environment
from ovica_api.knowledge import MAX_ID_LENGTH
from ovica_api.repository import KnowledgeRepository, PostgresRepository
from ovica_api.retrieval import find_passages
from ovica_api.schemas import (
    Health,
    InvalidRequest,
    Problem,
    RetrieveRequest,
    RetrieveResponse,
    Topic,
    Topics,
)
from ovica_api.settings import load_database_address

_UNAVAILABLE = {503: {"model": Problem}}
_INVALID = {422: {"model": InvalidRequest}}

Slug = Annotated[
    str, Path(pattern=r"^[a-z0-9-]+$", max_length=MAX_ID_LENGTH)
]


def create_app(repository: KnowledgeRepository | None = None) -> FastAPI:
    """Builds the app. Tests pass their own repository."""
    if repository is None:
        # Stops the start. Every connection is checked again when it is made.
        check_environment()
        repository = PostgresRepository(load_database_address())
    knowledge = repository
    app = FastAPI(
        title="Ovica API",
        version="0.1.0",
        description="General PCOS education with sources. Not medical advice.",
    )

    @app.exception_handler(StorageError)
    def storage_problem(_: Request, error: StorageError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.exception_handler(RequestValidationError)
    def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
        # FastAPI's own reply repeats what was sent, which may be private.
        problems = sorted({problem["type"] for problem in error.errors()})
        return JSONResponse(
            {"detail": "The request was not valid.", "problems": problems},
            status_code=422,
        )

    # These are plain functions, not "async", because reading the database
    # waits. FastAPI runs them in threads, so other requests continue.

    @app.get("/v1/health")
    def health() -> Health:
        available = knowledge.is_available()
        return Health(database="ok" if available else "unavailable")

    @app.get("/v1/topics", responses=_UNAVAILABLE)
    def topics() -> Topics:
        return Topics(topics=knowledge.articles())

    @app.get(
        "/v1/topics/{slug}",
        responses={404: {"model": Problem}, **_INVALID, **_UNAVAILABLE},
    )
    def topic(slug: Slug) -> Topic:
        article = knowledge.article(slug)
        if article is None:
            raise HTTPException(404, "There is no article with this name.")
        return Topic(**article.model_dump())

    # POST, because a question in a web address would end up in server logs.
    @app.post("/v1/retrieve", responses={**_INVALID, **_UNAVAILABLE})
    def retrieve(request: RetrieveRequest) -> RetrieveResponse:
        """Finds passages by shared words. It does not answer the question."""
        found = find_passages(request.question, knowledge.passages())
        return RetrieveResponse(passages=found)

    return app
