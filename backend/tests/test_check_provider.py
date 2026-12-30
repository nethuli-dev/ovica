"""The command-line check, without making its real request."""

import importlib.util
from pathlib import Path

import pytest

from fake_provider import FakeProvider
from ovica_ai.provider import Failure, ProviderError

SCRIPT = Path(__file__).parent.parent / "scripts" / "check_provider.py"


@pytest.fixture
def check(monkeypatch):
    spec = importlib.util.spec_from_file_location("check_provider", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def use(provider):
        settings = type("Settings", (), {"model": "test-model"})
        monkeypatch.setattr(module, "load_settings", lambda: settings)
        monkeypatch.setattr(module, "OpenAIProvider", lambda _: provider)
        return module.main()

    module.use = use
    return module


def test_success(check, capsys):
    good = '{"answer": "Yes.", "source_ids": ["how-common"], "answerable": true}'
    provider = FakeProvider(good)
    assert check.use(provider) == 0
    assert len(provider.requests) == 1
    output = capsys.readouterr().out
    assert "how-common" in output
    assert "do not prove" in " ".join(output.split())


def test_an_unanswered_question_is_not_a_success(check, capsys):
    assert check.use(FakeProvider(None)) == 1
    assert "FAILED" in capsys.readouterr().err


def test_a_failure_gives_a_clear_message(check, capsys):
    assert check.use(FakeProvider(failure=Failure.INVALID_CREDENTIALS)) == 1
    assert "did not accept the key" in capsys.readouterr().err


def test_a_failure_shows_the_http_status(check, monkeypatch, capsys):
    def fail(*_):
        raise ProviderError(Failure.INVALID_REQUEST, status=400)

    provider = FakeProvider()
    monkeypatch.setattr(provider, "_generate", fail)
    assert check.use(provider) == 1
    assert "FAILED (INVALID_REQUEST, HTTP 400)" in capsys.readouterr().err


def test_no_key_sends_nothing(check, monkeypatch, capsys):
    def no_key():
        raise ProviderError(Failure.MISSING_CREDENTIALS)

    def must_not_run(_):
        pytest.fail("a provider was created without a key")

    monkeypatch.setattr(check, "load_settings", no_key)
    monkeypatch.setattr(check, "OpenAIProvider", must_not_run)
    assert check.main() == 1
    assert "No AI provider key" in capsys.readouterr().err
