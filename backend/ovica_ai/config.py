"""Settings, read from environment variables or from backend/.env."""

from pathlib import Path

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from ovica_ai.provider import Failure, ProviderError

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
_PLACEHOLDER = "replace-with-your-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore",
        # Pydantic's errors normally repeat the values they were given, and
        # one of those values is the key.
        hide_input_in_errors=True,
    )

    # SecretStr shows ********** if it is ever printed.
    api_key: SecretStr = Field(validation_alias="OPENAI_API_KEY")
    model: str = Field(
        "gpt-6-luna", validation_alias="OVICA_AI_MODEL", min_length=1
    )
    timeout_seconds: float = Field(
        30, validation_alias="OVICA_AI_TIMEOUT_SECONDS", gt=0, le=120
    )


def load_settings(env_file: Path | None = ENV_FILE) -> Settings:
    """Reads the settings, or raises a ProviderError that is safe to show."""
    failure = None
    try:
        settings = Settings(_env_file=env_file)
        key = settings.api_key.get_secret_value()
        if key.strip() in ("", _PLACEHOLDER):
            failure = Failure.MISSING_CREDENTIALS
        elif not key.isascii() or not key.isprintable() or " " in key:
            failure = Failure.UNREADABLE_CREDENTIALS
    except ValidationError as error:
        fields = {str(item["loc"][0]) for item in error.errors()}
        failure = (
            Failure.MISSING_CREDENTIALS
            if "OPENAI_API_KEY" in fields
            else Failure.INVALID_SETTINGS
        )
    except UnicodeError:  # The .env file was not saved as UTF-8.
        failure = Failure.INVALID_SETTINGS
    if failure:
        raise ProviderError(failure)
    return settings
