"""A provider for tests: free, offline and with the same reply every time."""

from ovica_ai.provider import AIProvider, Failure, ProviderError


class FakeProvider(AIProvider):
    def __init__(
        self, reply: str | None = None, failure: Failure | None = None
    ) -> None:
        self.reply = reply
        self.failure = failure
        self.requests: list[str] = []

    def _generate(self, instructions: str, request: str) -> str | None:
        self.requests.append(request)
        if self.failure:
            raise ProviderError(self.failure)
        return self.reply
