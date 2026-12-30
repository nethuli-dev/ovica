"""Copies the educational content into PostgreSQL. It never deletes a row.

    .venv/bin/python scripts/load_knowledge.py

This only shows the plan, and ends with the exact command that carries it out.
That command contains a code, which works only for that database and that plan.

Run migrate_database.py first. Run this after each content change.

The content file must have a "withdrawn" list, which may be empty: []. If it
names any IDs, the first load of a new database needs
--initialize-withdrawals. That option is refused as soon as the database has any
content or any withdrawal, so it cannot replace or clear what is there.
"""

import argparse
import sys

from ovica_api.knowledge import ContentError, read_content
from ovica_api.loader import Choices, apply_content, preview_content
from ovica_api.plan import run_script


def main(arguments: list[str] | None = None) -> int:
    # No abbreviations, so that only the full "--apply" can write.
    parser = argparse.ArgumentParser(
        description="Loads educational content.", allow_abbrev=False
    )
    parser.add_argument(
        "--restore",
        metavar="NAME",
        action="append",
        default=[],
        help="show hidden content again, such as passages/how-common or "
        "articles/symptoms",
    )
    parser.add_argument(
        "--same-meaning",
        metavar="NAME",
        action="append",
        default=[],
        help="confirm that new wording means the same as the old",
    )
    parser.add_argument(
        "--sources-checked",
        metavar="NAME",
        action="append",
        default=[],
        help="confirm that a passage's new sources support its text",
    )
    parser.add_argument(
        "--undo-withdrawal",
        metavar="NAME",
        action="append",
        default=[],
        help="allow a permanently withdrawn ID to be used again",
    )
    parser.add_argument(
        "--many-retired",
        action="store_true",
        help="allow more than a quarter of the content to be retired",
    )
    parser.add_argument(
        "--initialize-withdrawals",
        action="store_true",
        help="only for the first load of a new, empty database: register the "
        "file's withdrawn IDs, although the database has never had them. It "
        "cannot check their spelling, so check each one in the preview",
    )
    parser.add_argument(
        "--apply", metavar="CODE", help="make the changes that a preview showed"
    )
    given = parser.parse_args(arguments)
    choices = Choices(
        restore=frozenset(given.restore),
        same_meaning=frozenset(given.same_meaning),
        undo_withdrawal=frozenset(given.undo_withdrawal),
        sources_checked=frozenset(given.sources_checked),
        many_retired=given.many_retired,
        initialize_withdrawals=given.initialize_withdrawals,
    )
    options = [part for name in given.restore for part in ("--restore", name)]
    for name in given.same_meaning:
        options += ["--same-meaning", name]
    for name in given.sources_checked:
        options += ["--sources-checked", name]
    for name in given.undo_withdrawal:
        options += ["--undo-withdrawal", name]
    if given.many_retired:
        options.append("--many-retired")
    if given.initialize_withdrawals:
        options.append("--initialize-withdrawals")

    try:
        content = read_content()
    except ContentError as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1
    return run_script(
        "load_knowledge",
        options,
        given.apply,
        lambda connection: preview_content(connection, content, choices),
        lambda connection, confirm: apply_content(
            connection, content, confirm, choices
        ),
    )


if __name__ == "__main__":
    sys.exit(main())
