"""Creates the content tables in PostgreSQL.

    .venv/bin/python scripts/migrate_database.py

This only shows the plan, and ends with the exact command that carries it out.
That command contains a code, which works only for that database and that plan.
"""

import argparse
import sys

from ovica_api.migrate import (
    apply_migrations,
    preview_migrations,
    read_migrations,
)
from ovica_api.plan import run_script


def main(arguments: list[str] | None = None) -> int:
    # No abbreviations, so that only the full "--apply" can write.
    parser = argparse.ArgumentParser(
        description="Creates the content tables.", allow_abbrev=False
    )
    parser.add_argument(
        "--apply", metavar="CODE", help="make the changes that a preview showed"
    )
    code = parser.parse_args(arguments).apply
    return run_script(
        "migrate_database",
        [],
        code,
        lambda connection: preview_migrations(connection, read_migrations()),
        lambda connection, confirm: apply_migrations(
            connection, read_migrations(), confirm
        ),
    )


if __name__ == "__main__":
    sys.exit(main())
