"""Runs the real OpenAI package against simulated replies, with no internet."""

import json
import logging
import traceback

import httpx2
import openai
import pytest
from openai.resources.responses import Responses

from ovica_ai.config import Settings
from ovica_ai.openai_provider import MAX_OUTPUT_TOKENS, OpenAIProvider
from ovica_ai.provider import Failure, Passage, ProviderError

FAKE_KEY = "sk-test-not-a-real-key-0123456789"
QUESTION = "PRIVATE_QUESTION_MARKER"
BODY = "PRIVATE_BODY_MARKER"
PASSAGES = [Passage("a", "A passage.")]
JSON = {"content-type": "application/json"}
GOOD = {"answer": "An answer.", "source_ids": ["a"], "answerable": True}


def message(*content, status="completed"):
    """A reply in the form that OpenAI's Responses API uses."""
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "model": "gpt-6-luna",
        "status": status,
        "output": [
            {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "status": status,
                "content": list(content),
            }
        ],
    }


def text(value):
    return {"type": "output_text", "text": value, "annotations": []}


class Server:
    """Stands in for OpenAI, and remembers what it was sent."""

    def __init__(self, status=200, body=None, error=None, headers=None):
        self.status, self.body, self.error = status, body, error
        self.headers = headers
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        if isinstance(self.body, bytes):
            return httpx2.Response(
                self.status, content=self.body, headers=self.headers
            )
        return httpx2.Response(self.status, json=self.body)


def ask(server, passages=PASSAGES):
    settings = Settings(_env_file=None, OPENAI_API_KEY=FAKE_KEY)
    client = httpx2.Client(transport=httpx2.MockTransport(server))
    return OpenAIProvider(settings, http_client=client).ask(QUESTION, passages)


def error_of(server):
    with pytest.raises(ProviderError) as caught:
        ask(server)
    error = caught.value
    # Nothing private may be shown, or stored where a tool could collect it.
    assert error.__context__ is None and error.__cause__ is None
    shown = "".join(traceback.format_exception(error)) + repr(vars(error))
    for private in [FAKE_KEY, QUESTION, BODY]:
        assert private not in shown
    assert len(server.requests) == 1, "a failure must not be retried"
    return error


def failure_of(server):
    return error_of(server).failure


def test_success():
    server = Server(body=message(text(json.dumps(GOOD))))
    assert ask(server).model_dump() == GOOD

    [request] = server.requests
    assert str(request.url) == "https://api.openai.com/v1/responses"
    assert request.headers["authorization"] == f"Bearer {FAKE_KEY}"
    body = json.loads(request.content)
    assert body["model"] == "gpt-6-luna"
    assert body["store"] is False
    assert body["max_output_tokens"] == MAX_OUTPUT_TOKENS
    assert body["text"]["format"]["strict"] is True
    assert "Never diagnose" in body["instructions"]
    assert QUESTION not in body["instructions"]
    assert FAKE_KEY not in request.content.decode()


def test_an_environment_variable_cannot_redirect_the_key(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.com/v1")
    server = Server(body=message(text(json.dumps(GOOD))))
    ask(server)
    assert server.requests[0].url.host == "api.openai.com"


@pytest.mark.parametrize(
    ("status", "code", "failure"),
    [
        (401, "invalid_api_key", Failure.INVALID_CREDENTIALS),
        (403, None, Failure.ACCESS_DENIED),
        (404, "model_not_found", Failure.ACCESS_DENIED),
        (429, "rate_limit_exceeded", Failure.RATE_LIMITED),
        (429, "slow_down", Failure.RATE_LIMITED),
        (429, "credit_balance_exhausted", Failure.BILLING),
        (429, "project_spend_limit_exceeded", Failure.BILLING),
        (429, None, Failure.RATE_LIMITED),
        (400, None, Failure.INVALID_REQUEST),
        (413, None, Failure.INVALID_REQUEST),
        (422, None, Failure.INVALID_REQUEST),
        (408, None, Failure.TIMEOUT),
        (409, None, Failure.UNAVAILABLE),
        (500, None, Failure.UNAVAILABLE),
        (502, None, Failure.UNAVAILABLE),
        (503, "server_is_overloaded", Failure.UNAVAILABLE),
    ],
)
def test_error_replies(status, code, failure):
    # A real 401 repeats part of the key, so this one repeats everything.
    details = {"message": f"{FAKE_KEY} {QUESTION} {BODY}", "code": code}
    error = error_of(Server(status, {"error": details}))
    assert (error.failure, error.status) == (failure, status)


def test_billing_is_recognised_by_its_type_too():
    details = {"code": "a_new_code", "type": "insufficient_quota"}
    assert failure_of(Server(429, {"error": details})) is Failure.BILLING


@pytest.mark.parametrize(
    ("status", "failure"),
    [(400, Failure.INVALID_REQUEST), (500, Failure.UNAVAILABLE)],
)
@pytest.mark.parametrize("body", [b"", f"{{{BODY}".encode(), b"\xff", b"[]"])
def test_an_error_with_a_broken_body_keeps_its_status(status, failure, body):
    error = error_of(Server(status, body, headers=JSON))
    assert (error.failure, error.status) == (failure, status)


@pytest.mark.parametrize(
    ("error", "failure"),
    [
        (httpx2.ReadTimeout("slow"), Failure.TIMEOUT),
        (httpx2.ConnectTimeout("slow"), Failure.TIMEOUT),
        (httpx2.ConnectError("offline"), Failure.NETWORK),
        (httpx2.ReadError("lost"), Failure.NETWORK),
    ],
)
def test_network_problems(error, failure):
    raised = error_of(Server(error=error))
    assert (raised.failure, raised.status) == (failure, None)


@pytest.mark.parametrize(
    "body",
    [
        b"not JSON",
        b"",
        {},
        [],
        {"status": "completed", "output": None},
        {"status": "completed", "output": [{"type": "message"}]},
        message(text("not JSON")),
        message(text(json.dumps(GOOD)), status="incomplete"),
    ],
)
def test_malformed_replies(body):
    assert failure_of(Server(body=body)) is Failure.MALFORMED_REPLY


@pytest.mark.parametrize(
    "body",
    [
        f"{{{BODY}".encode(),
        f'{{"a": "{BODY}'.encode() + b'\xff"}',  # Not valid text.
        b"[" * 200_000,  # Nested too deeply for Python to read.
        b'{"a": ' + b"9" * 5000 + b"}",  # A number too long for Python.
    ],
)
def test_broken_json_replies(body):
    # The OpenAI package only reads a body as JSON if it is labelled as JSON.
    server = Server(body=body, headers=JSON)
    assert failure_of(server) is Failure.MALFORMED_REPLY


def test_text_that_cannot_be_sent():
    server = Server()
    with pytest.raises(ProviderError) as caught:
        ask(server, [Passage("a", f"{BODY}\ud800")])
    assert caught.value.failure is Failure.INVALID_REQUEST
    assert caught.value.__context__ is None
    assert server.requests == []


@pytest.fixture
def originals(monkeypatch):
    """Records the errors that the OpenAI package raises, before we hide them.

    Without this, a test could pass only because nothing private was raised.
    """
    recorded = []
    create = Responses.create

    def recording_create(*args, **kwargs):
        try:
            return create(*args, **kwargs)
        except Exception as error:
            recorded.append(error)
            raise

    monkeypatch.setattr(Responses, "create", recording_create)
    return recorded


def assert_only_safe_details(error, original, failure, status):
    # "raise ... from None" only hides __context__, so check it directly.
    assert error.__context__ is None
    assert error.__cause__ is None
    assert not hasattr(error, "__notes__")
    assert error.args == (failure.value,)
    assert vars(error) == {"failure": failure, "status": status}

    # Our own functions must not keep the original in a variable either.
    for frame, _ in traceback.walk_tb(error.__traceback__):
        if frame.f_globals["__name__"].startswith("ovica_ai."):
            assert all(v is not original for v in frame.f_locals.values())

    shown = "".join(traceback.format_exception(error))
    assert type(original).__name__ not in shown
    assert "another exception" not in shown and "direct cause" not in shown
    for private in [FAKE_KEY, QUESTION, BODY]:
        assert private not in shown + str(error) + repr(error)


@pytest.mark.parametrize(
    ("status", "kind", "failure"),
    [
        (401, openai.AuthenticationError, Failure.INVALID_CREDENTIALS),
        (500, openai.APIStatusError, Failure.UNAVAILABLE),
    ],
)
def test_an_openai_error_is_not_kept(originals, status, kind, failure):
    details = {"message": f"{FAKE_KEY} {BODY}"}
    with pytest.raises(ProviderError) as caught:
        ask(Server(status, {"error": details}))

    # The original really does hold the key, the request and the reply.
    [original] = originals
    assert isinstance(original, kind)
    assert FAKE_KEY in str(original) and BODY in original.response.text
    assert QUESTION in original.request.content.decode()
    assert_only_safe_details(caught.value, original, failure, status)


def test_an_encoding_error_is_not_kept(originals):
    with pytest.raises(ProviderError) as caught:
        ask(Server(), [Passage("a", f"{BODY}\ud800")])

    [original] = originals
    assert isinstance(original, UnicodeEncodeError)
    assert BODY in original.object  # It holds the text it could not encode.
    assert_only_safe_details(
        caught.value, original, Failure.INVALID_REQUEST, None
    )


def test_a_broken_json_error_is_not_kept(originals):
    with pytest.raises(ProviderError) as caught:
        ask(Server(body=f"{{{BODY}".encode(), headers=JSON))

    [original] = originals
    assert isinstance(original, json.JSONDecodeError)
    assert BODY in original.doc  # It holds the whole reply.
    assert_only_safe_details(
        caught.value, original, Failure.MALFORMED_REPLY, None
    )


def test_a_failed_reply_is_a_provider_problem():
    server = Server(body=message(status="failed"))
    assert failure_of(server) is Failure.UNAVAILABLE


def test_invented_sources_are_rejected():
    invented = json.dumps({**GOOD, "source_ids": ["invented"]})
    server = Server(body=message(text(invented)))
    assert failure_of(server) is Failure.INVENTED_SOURCE


def test_a_refusal_is_unanswerable():
    refusal = {"type": "refusal", "refusal": "PROVIDER_WORDS"}
    answer = ask(Server(body=message(refusal)))
    assert not answer.answerable
    assert "PROVIDER_WORDS" not in answer.answer


def test_nothing_private_is_logged_or_printed(caplog, capfd):
    # As if someone had set OPENAI_LOG=debug. This also warns us if a new
    # version of the OpenAI package starts to log questions.
    logging.getLogger("openai").setLevel(logging.DEBUG)
    caplog.set_level(logging.DEBUG)
    ask(Server(body=message(text(json.dumps(GOOD)))))
    failure_of(Server(401, {"error": {"message": FAKE_KEY}}))

    printed = capfd.readouterr()
    everything = caplog.text + printed.out + printed.err
    for private in [FAKE_KEY, QUESTION, GOOD["answer"]]:
        assert private not in everything
