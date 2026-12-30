"""The two lists of package versions match what is installed."""

import re
import tomllib
from importlib.metadata import distributions
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
# pip installs the others, and is not one of Ovica's packages.
NOT_LISTED = {"pip", "ovica-backend"}
EXACT = re.compile(r"([A-Za-z0-9._-]+)(?:\[[a-z]+\])?==([0-9][0-9A-Za-z.]*)")


def normal(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def read(lines):
    found = {}
    for line in lines:
        match = EXACT.fullmatch(line)
        assert match, f"not an exact version: {line}"
        assert normal(match[1]) not in found, f"listed twice: {line}"
        found[normal(match[1])] = match[2]
    return found


def test_every_installed_package_has_a_fixed_version():
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text())["project"]
    direct = read(
        project["dependencies"] + project["optional-dependencies"]["dev"]
    )
    lines = (BACKEND / "constraints.txt").read_text().splitlines()
    others = read(line for line in lines if line and line[0] != "#")
    assert not direct.keys() & others.keys()

    installed = {normal(d.metadata["Name"]): d.version for d in distributions()}
    for name in NOT_LISTED:
        installed.pop(name, None)
    assert installed == direct | others


def test_the_guide_installs_with_both_lists():
    guide = (BACKEND.parent / "OVICA_PROJECT.md").read_text()
    assert 'pip install -e ".[dev]" -c constraints.txt' in guide
