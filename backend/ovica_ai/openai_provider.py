"""Asks OpenAI. This is the only file that knows about its API."""

import httpx2
import openai

from ovica_ai.config import Settings
from ovica_ai.provider import AIProvider, Failure, ProviderError

# Limits the cost of one reply. It includes the model's hidden reasoning.
MAX_OUTPUT_TOKENS = 2000

_REPLY_FORMAT = {
    "type": "json_schema",
    "name": "ovica_answer",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "source_ids": {"type": "array", "items": {"type": "string"}},
            "answerable": {"type": "boolean"},
        },
        "required": ["answer", "source_ids", "answerable"],
        "additionalProperties": False,
    },
}

# OpenAI reports these with the same status as a rate limit, but waiting does
# not fix them.
_BILLING_CODES = {
    "credit_balance_exhausted",
    "insufficient_quota",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
}


class OpenAIProvider(AIProvider):
    def __init__(
        self, settings: Settings, http_client: httpx2.Client | None = None
    ) -> None:
        self._model = settings.model
        self._client = openai.OpenAI(
            api_key=settings.api_key.get_secret_value(),
            # Fixed, so that an environment variable cannot send the key to
            # another server.
            base_url="https://api.openai.com/v1",
            timeout=settings.timeout_seconds,
            # One call is one request, with no hidden extra cost.
            max_retries=0,
            http_client=http_client,
        )

    def _generate(self, instructions: str, request: str) -> str | None:
        failure, status, response = None, None, None
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=instructions,
                input=request,
                text={"format": _REPLY_FORMAT},
                reasoning={"effort": "low"},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                # OpenAI would otherwise keep the reply for later retrieval.
                # Its separate abuse monitoring logs are not affected.
                store=False,
            )
        except openai.OpenAIError as error:
            failure = _failure(error)
            status = getattr(error, "status_code", None)
        # The OpenAI package does not wrap the next errors in its own type.
        except UnicodeEncodeError:  # Something could not be sent as text.
            failure = Failure.INVALID_REQUEST
        except (ValueError, RecursionError):  # The reply was not valid JSON.
            failure = Failure.MALFORMED_REPLY
        # Raised outside the "except" blocks, so that the original error, which
        # can contain part of the key, is not attached.
        if failure:
            raise ProviderError(failure, status)
        return _reply_text(response)


def _failure(error: openai.OpenAIError) -> Failure:
    # The order matters: a timeout is also a kind of connection error.
    match error:
        case openai.APITimeoutError():
            return Failure.TIMEOUT
        case openai.APIConnectionError():
            return Failure.NETWORK
        case openai.AuthenticationError():
            return Failure.INVALID_CREDENTIALS
        case openai.PermissionDeniedError() | openai.NotFoundError():
            return Failure.ACCESS_DENIED
        case openai.RateLimitError():
            billing = (
                error.code in _BILLING_CODES
                or error.type == "insufficient_quota"
            )
            return Failure.BILLING if billing else Failure.RATE_LIMITED
        case openai.APIResponseValidationError():
            return Failure.MALFORMED_REPLY
        case openai.APIStatusError(status_code=408):
            return Failure.TIMEOUT
        # 409 is a temporary conflict, so it is not our mistake.
        case openai.APIStatusError(status_code=code) if (
            400 <= code < 500 and code != 409
        ):
            return Failure.INVALID_REQUEST
        case _:
            return Failure.UNAVAILABLE


def _reply_text(response: object) -> str | None:
    """Finds the reply without trusting that the response is well formed."""
    status = getattr(response, "status", None)
    if status == "failed":
        raise ProviderError(Failure.UNAVAILABLE)
    if status != "completed":  # For example, cut off by the output limit.
        raise ProviderError(Failure.MALFORMED_REPLY)
    parts = [
        part
        for item in getattr(response, "output", None) or []
        if getattr(item, "type", None) == "message"
        for part in getattr(item, "content", None) or []
    ]
    if any(getattr(part, "type", None) == "refusal" for part in parts):
        return None
    texts = [getattr(part, "text", None) for part in parts]
    return "".join(text for text in texts if isinstance(text, str))
