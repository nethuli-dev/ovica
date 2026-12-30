import pytest

from ovica_ai.config import load_settings
from ovica_ai.provider import Failure, ProviderError

FAKE_KEY = "sk-test-not-a-real-key-0123456789"
NAMES = ["OPENAI_API_KEY", "OVICA_AI_MODEL", "OVICA_AI_TIMEOUT_SECONDS"]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)


def failure_of(env_file=None):
    with pytest.raises(ProviderError) as caught:
        load_settings(env_file)
    assert caught.value.__context__ is None
    assert FAKE_KEY not in repr(caught.value)
    return caught.value.failure


def test_defaults(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)
    settings = load_settings(None)
    assert settings.api_key.get_secret_value() == FAKE_KEY
    assert (settings.model, settings.timeout_seconds) == ("gpt-6-luna", 30)


def test_reads_an_env_file(tmp_path):
    file = tmp_path / ".env"
    file.write_text(f"OPENAI_API_KEY={FAKE_KEY}\nOVICA_AI_MODEL=other\nX=1\n")
    settings = load_settings(file)
    assert settings.api_key.get_secret_value() == FAKE_KEY
    assert settings.model == "other"


def test_no_key(tmp_path):
    assert failure_of() is Failure.MISSING_CREDENTIALS
    assert failure_of(tmp_path / "none") is Failure.MISSING_CREDENTIALS


@pytest.mark.parametrize("value", ["", "  ", "replace-with-your-key"])
def test_an_empty_or_example_key_counts_as_missing(monkeypatch, value):
    monkeypatch.setenv("OPENAI_API_KEY", value)
    assert failure_of() is Failure.MISSING_CREDENTIALS


@pytest.mark.parametrize(
    "key",
    [
        f"\u201c{FAKE_KEY}\u201d",  # Curly quotes, which TextEdit may add.
        f"{FAKE_KEY}\u00e9",
        f"{FAKE_KEY}\udcff",  # How Python reads an invalid byte.
        f"{FAKE_KEY}\nX-Header:x",
        f"{FAKE_KEY} x",
        f" {FAKE_KEY}",
    ],
)
def test_a_key_with_unusual_characters_is_refused(monkeypatch, key):
    monkeypatch.setenv("OPENAI_API_KEY", key)
    assert failure_of() is Failure.UNREADABLE_CREDENTIALS


@pytest.mark.parametrize("encoding", ["utf-16", "latin-1"])
def test_an_env_file_in_the_wrong_encoding(tmp_path, encoding):
    file = tmp_path / ".env"
    file.write_bytes(f"OPENAI_API_KEY={FAKE_KEY}\n# \u00e9\n".encode(encoding))
    assert failure_of(file) is Failure.INVALID_SETTINGS


@pytest.mark.parametrize("timeout", ["0", "-1", "121", FAKE_KEY])
def test_invalid_settings(monkeypatch, timeout):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)
    monkeypatch.setenv("OVICA_AI_TIMEOUT_SECONDS", timeout)
    assert failure_of() is Failure.INVALID_SETTINGS


def test_settings_hide_the_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_KEY)
    settings = load_settings(None)
    for text in [str(settings), repr(settings), settings.model_dump_json()]:
        assert FAKE_KEY not in text
