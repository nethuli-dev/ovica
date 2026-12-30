import traceback
from pathlib import Path

import pytest

from ovica_api import settings
from ovica_api.settings import (
    SettingsError,
    load_database_address,
    parse_address,
)

ID = "OVICA_DATABASE_SERVER_ID"
GOOD = "postgresql://ovica:SECRET@127.0.0.1:5432/ovica"


def test_a_complete_address():
    address = parse_address(
        "postgresql://a_b:p%40ss%3A%2F:x@127.0.0.1:65535/d-1", "42"
    )
    assert (address.user, address.port, address.database) == (
        "a_b",
        65535,
        "d-1",
    )
    assert address.password.get_secret_value() == "p@ss:/:x"
    assert "p@ss" not in repr(address)


@pytest.mark.parametrize(
    "url",
    [
        # Something is missing.
        "postgresql://",
        "postgresql:///ovica",
        "postgresql://127.0.0.1:5432/ovica",
        "postgresql://ovica@127.0.0.1:5432/ovica",
        "postgresql://ovica:@127.0.0.1:5432/ovica",
        "postgresql://:SECRET@127.0.0.1:5432/ovica",
        "postgresql://ovica:SECRET@:5432/ovica",
        "postgresql://ovica:SECRET@127.0.0.1/ovica",
        "postgresql://ovica:SECRET@127.0.0.1:/ovica",
        "postgresql://ovica:SECRET@127.0.0.1:5432",
        "postgresql://ovica:SECRET@127.0.0.1:5432/",
        # Another server, or more than one.
        "postgresql://ovica:SECRET@localhost:5432/ovica",
        "postgresql://ovica:SECRET@[::1]:5432/ovica",
        "postgresql://ovica:SECRET@db.example.com:5432/ovica",
        "postgresql://ovica:SECRET@127.0.0.1.example.com:5432/ovica",
        "postgresql://ovica:SECRET@127.0.0.1:5432,10.0.0.1:5432/ovica",
        "postgresql://ovica:SECRET@10.0.0.1:1@127.0.0.1:5432/ovica",
        # Extra settings.
        f"{GOOD}?hostaddr=10.0.0.1",
        f"{GOOD}?service=other",
        f"{GOOD}?options=-csearch_path%3Dx",
        f"{GOOD}?",
        f"{GOOD}#x",
        # Other forms.
        "host=127.0.0.1 port=5432 dbname=ovica user=ovica password=SECRET",
        "service=SECRET",
        "postgresql://ovica:SECRET@127.0.0.1:0/ovica",
        "postgresql://ovica:SECRET@127.0.0.1:70000/ovica",
        "postgresql://ovica:SECRET@127.0.0.1:5432/host%3D10.0.0.1",
        "postgresql://ovica:SEC/RET@127.0.0.1:5432/ovica",
        "postgresql://ovica:SECRET%@127.0.0.1:5432/ovica",
        "postgresql://ovica:SECRET%00@127.0.0.1:5432/ovica",
        "postgresql://ovica:SECRET%FF@127.0.0.1:5432/ovica",
        f"{GOOD}\n",
        f" {GOOD}",
    ],
)
def test_any_other_address_is_refused_without_repeating_it(url):
    with pytest.raises(SettingsError, match="must look exactly like") as caught:
        parse_address(url, "42")
    assert caught.value.__context__ is None
    shown = "".join(traceback.format_exception_only(caught.value))
    assert "SECRET" not in shown and "10.0.0.1" not in shown


def test_where_the_address_comes_from(tmp_path, monkeypatch):
    file = tmp_path / ".env"
    file.write_text(f"OPENAI_API_KEY=x\nOVICA_DATABASE_URL={GOOD}\n{ID}=42")
    assert load_database_address(file).origin == ".env"

    monkeypatch.setenv("OVICA_DATABASE_URL", GOOD)
    monkeypatch.setenv(ID, "42")
    assert load_database_address(None).origin == "this terminal"
    assert load_database_address(file).origin == ".env"

    monkeypatch.setenv("OVICA_DATABASE_URL", GOOD.replace("/ovica", "/other"))
    with pytest.raises(SettingsError, match="different values") as caught:
        load_database_address(file)
    assert "SECRET" not in str(caught.value)

    monkeypatch.setenv("OVICA_DATABASE_URL", GOOD)
    monkeypatch.setenv(ID, "43")
    with pytest.raises(SettingsError, match=f"{ID} is set in this terminal"):
        load_database_address(file)


@pytest.mark.parametrize(
    "value", ["", "x", "-1", "1.5", "4 2", "42x", "\u0664\u0662", "1" * 21]
)
def test_the_server_id_is_required_and_is_a_number(tmp_path, value):
    file = tmp_path / ".env"
    file.write_text(f"OVICA_DATABASE_URL={GOOD}\n{ID}={value}")
    with pytest.raises(SettingsError, match=ID) as caught:
        load_database_address(file)
    assert "SECRET" not in str(caught.value)


def test_a_missing_or_unreadable_address(tmp_path, monkeypatch):
    file = tmp_path / ".env"
    file.write_text("OVICA_DATABASE_URL=")
    for missing in [None, file, tmp_path / "none"]:
        with pytest.raises(SettingsError, match="missing") as caught:
            load_database_address(missing)
        assert caught.value.__context__ is None

    file.write_bytes(b"OVICA_DATABASE_URL=\xff\xfe")
    with pytest.raises(SettingsError, match="not readable") as caught:
        load_database_address(file)
    assert caught.value.__context__ is None


def test_the_example_file_has_only_placeholders(tmp_path):
    example = Path(settings.__file__).parent.parent / ".env.example"
    values = dict(
        line.split("=", 1)
        for line in example.read_text().splitlines()
        if line and not line.startswith("#")
    )
    assert values == {
        "OPENAI_API_KEY": "replace-with-your-key",
        "OVICA_DATABASE_URL": "postgresql://ovica:replace-with-your-password"
        "@127.0.0.1:5432/ovica",
        ID: "replace-with-your-server-id",
    }
    assert parse_address(values["OVICA_DATABASE_URL"], "42").port == 5432
    # An unedited copy cannot connect to anything.
    with pytest.raises(SettingsError, match=ID):
        load_database_address(example)
