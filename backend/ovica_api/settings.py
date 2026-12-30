"""The database address, from the environment or from backend/.env.

The address is strict on purpose. Anything that is missing from it could be
filled in by PostgreSQL's own settings, and lead to a different database.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
NAME = "OVICA_DATABASE_URL"
SERVER_ID_NAME = "OVICA_DATABASE_SERVER_ID"

# The only address allowed. "localhost" is refused, because it can mean two
# addresses (127.0.0.1 and ::1), with a different server on each. This does not
# prove that the server runs on this Mac: a tunnel or a container can pass the
# connection on. The server ID is what tells one server from another.
HOST = "127.0.0.1"

_ADDRESS = re.compile(
    r"postgresql://(?P<user>[A-Za-z0-9_.-]+)"
    r":(?P<password>(?:[^\s%/?#@]|%[0-9A-Fa-f]{2})+)"
    rf"@{re.escape(HOST)}:(?P<port>[0-9]{{1,5}})"
    r"/(?P<database>[A-Za-z0-9_.-]+)"
)


class SettingsError(Exception):
    """The database address is not usable. Never contains the address."""


@dataclass(frozen=True)
class DatabaseAddress:
    user: str
    password: SecretStr
    port: int
    database: str
    server_id: str  # The server that is expected to answer.
    origin: str = "the program"  # Where the address was read from.


class _EnvFile(BaseSettings):
    # The address contains a password, so errors must not repeat it.
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)

    url: SecretStr | None = Field(None, validation_alias=NAME)
    server_id: SecretStr | None = Field(None, validation_alias=SERVER_ID_NAME)

    @classmethod
    def settings_customise_sources(cls, *_, dotenv_settings, **__):
        return (dotenv_settings,)  # The file only, not the environment.


def parse_address(
    url: str, server_id: str, origin: str = "the program"
) -> DatabaseAddress:
    match = _ADDRESS.fullmatch(url)
    parts = _read_parts(match) if match else None
    if match is None or parts is None:
        raise SettingsError(
            f"{NAME} must look exactly like "
            f"postgresql://USER:PASSWORD@{HOST}:PORT/DATABASE, with nothing "
            f"missing or added. Use {HOST}, not localhost. In the password, "
            "write special characters as codes, such as %40 for @."
        )
    if not re.fullmatch(r"[0-9]{1,20}", server_id):
        raise SettingsError(
            f"{SERVER_ID_NAME} must be the number that identifies your "
            'PostgreSQL server. See "Identify the server" in OVICA_PROJECT.md.'
        )
    port, password = parts
    return DatabaseAddress(
        match["user"], password, port, match["database"], server_id, origin
    )


def _read_parts(match: re.Match[str]) -> tuple[int, SecretStr] | None:
    port = int(match["port"])
    try:
        password = unquote(match["password"], errors="strict")
    except UnicodeError:
        return None
    if not 1 <= port <= 65535 or not password.isprintable():
        return None
    return port, SecretStr(password)


def load_database_address(
    env_file: Path | None | Literal["default"] = "default",
) -> DatabaseAddress:
    file = ENV_FILE if env_file == "default" else env_file
    found = None
    try:
        found = _EnvFile(_env_file=file)
    except (ValidationError, UnicodeError):
        pass
    # Raised outside the "except" block, so that the original is not attached.
    if found is None:
        raise SettingsError("The database settings are not readable in .env.")

    url, origin = _choose(NAME, found.url)
    server_id, _ = _choose(SERVER_ID_NAME, found.server_id)
    return parse_address(url, server_id, origin)


def _choose(name: str, in_file: SecretStr | None) -> tuple[str, str]:
    """Returns the value and where it was found. Never guesses between two."""
    from_file = in_file.get_secret_value() if in_file else ""
    from_terminal = os.environ.get(name, "")
    if from_file and from_terminal and from_file != from_terminal:
        raise SettingsError(
            f"{name} is set in this terminal and in .env, with different "
            f"values. To use the one in .env, run: unset {name}"
        )
    if from_file:
        return from_file, ".env"
    if from_terminal:
        return from_terminal, "this terminal"
    raise SettingsError(f"{name} is missing. See backend/.env.example.")
