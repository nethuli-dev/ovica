"""Creates the content tables, using numbered SQL files.

A migration is one numbered change to the tables. PostgreSQL remembers which
ones have run, so each runs only once. To change the tables later, add a new
file. Never edit one that has already run.
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from ovica_api.database import Connection, RefusedChange, lock_for_changes
from ovica_api.plan import Confirm, Plan

MIGRATIONS_FOLDER = Path(__file__).parent / "migrations"

_CREATE_HISTORY = """
CREATE SCHEMA IF NOT EXISTS ovica_content;
CREATE TABLE IF NOT EXISTS ovica_content.schema_migrations (
    name text PRIMARY KEY,
    checksum text NOT NULL,
    structure text NOT NULL,
    applied_at timestamptz NOT NULL DEFAULT now()
);
"""

# The parts of the tables that are compared, as text: columns, constraints,
# indexes, triggers, rewrite rules (which include what a view shows) and row
# security. Other changes, such as permissions, functions, comments and storage
# settings, are not noticed. Changing this query makes databases that already
# exist look different, so it needs a plan for them.
_SELECT_STRUCTURE = """
SELECT concat_ws(' ', 'column', c.relname, c.relkind, a.attname,
                 format_type(a.atttypid, a.atttypmod), a.attnotnull,
                 a.attidentity, a.attgenerated,
                 pg_get_expr(d.adbin, d.adrelid)) AS part
FROM pg_class c
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0
LEFT JOIN pg_attrdef d ON d.adrelid = c.oid AND d.adnum = a.attnum
WHERE c.relnamespace = to_regnamespace('ovica_content')
  AND c.relkind NOT IN ('i', 'I') AND NOT a.attisdropped
UNION ALL
SELECT concat_ws(' ', 'table', relname, relkind, relpersistence,
                 relrowsecurity, relforcerowsecurity)
FROM pg_class
WHERE relnamespace = to_regnamespace('ovica_content')
  AND relkind NOT IN ('i', 'I')
UNION ALL
SELECT concat_ws(' ', 'constraint', conrelid::regclass, conname,
                 pg_get_constraintdef(oid))
FROM pg_constraint
WHERE connamespace = to_regnamespace('ovica_content')
  AND contype IN ('p', 'f', 'u', 'c')
UNION ALL
SELECT concat_ws(' ', 'index', pg_get_indexdef(c.oid))
FROM pg_class c
WHERE c.relnamespace = to_regnamespace('ovica_content')
  AND c.relkind IN ('i', 'I')
UNION ALL
-- PostgreSQL's own triggers too, because they enforce the foreign keys.
SELECT concat_ws(' ', 'trigger', c.relname, t.tgenabled, t.tgfoid::regproc,
                 CASE WHEN NOT t.tgisinternal THEN pg_get_triggerdef(t.oid) END)
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
WHERE c.relnamespace = to_regnamespace('ovica_content')
UNION ALL
SELECT concat_ws(' ', 'rewrite', c.relname, r.ev_enabled,
                 pg_get_ruledef(r.oid))
FROM pg_rewrite r
JOIN pg_class c ON c.oid = r.ev_class
WHERE c.relnamespace = to_regnamespace('ovica_content')
UNION ALL
SELECT concat_ws(' ', 'policy', c.relname, p.polname, p.polcmd,
                 p.polpermissive, p.polroles::text,
                 pg_get_expr(p.polqual, p.polrelid),
                 pg_get_expr(p.polwithcheck, p.polrelid))
FROM pg_policy p
JOIN pg_class c ON c.oid = p.polrelid
WHERE c.relnamespace = to_regnamespace('ovica_content')
"""

_FILE_NAME = re.compile(r"[0-9]{4}_[a-z0-9_]+")
_COMMENT_OR_TEXT = re.compile(r"--[^\r\n]*|'(?:[^']|'')*'")

# These checks catch mistakes in our own files. They are not a security barrier
# against SQL that was written to get past them, so read every file as well.

# The only kinds of statement a migration may contain. They only add things.
# Everything else, such as COMMIT, is refused without having to be listed.
_ALLOWED = [
    re.compile(r"create table ovica_content\.\w+ ?\("),
    re.compile(r"create (unique )?index \w+ on ovica_content\.\w+ ?\("),
    re.compile(r"alter table ovica_content\.\w+ add "),
]
# Words that would make an allowed statement remove, change or copy data.
# "as" also refuses CREATE TABLE ... AS and calculated columns.
_REFUSED_WORDS = re.compile(
    r"\b(drop|truncate|delete|cascade|rename|select|execute|as|values)\b"
)
# A bracket may only follow one of these words. Any other word would be a
# function call, and a function can do anything.
_BEFORE_BRACKET = frozenset(
    "table on references key unique check in and or not include now length"
    " numeric decimal varchar char character varying time timestamp"
    " timestamptz".split()
)
_NAMED_TABLE = re.compile(r"\b(table|on|references) ovica_content\.\w+")
_UNSAFE_DEFAULT = re.compile(
    r"\bdefault (?!(text_value|[-+]?[0-9.]+|true|false|null|now ?\( ?\)"
    r"|current_date|current_timestamp)(\W|$))"
)
_OTHER_REFERENCE = re.compile(r"\breferences (?!ovica_content\.)")


class MigrationError(RefusedChange):
    """The tables or the files are not in a state that is safe to use."""


@dataclass(frozen=True)
class Migration:
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        """A fingerprint, which changes if the file is edited."""
        return hashlib.sha256(self.sql.encode()).hexdigest()


def read_migrations(folder: Path = MIGRATIONS_FOLDER) -> list[Migration]:
    """Reads every file in the folder. An unexpected one is an error, because
    skipping it silently would leave a change out."""
    files = sorted(folder.iterdir()) if folder.is_dir() else []
    files = [file for file in files if file.name != ".DS_Store"]
    for file in files:
        if file.suffix != ".sql" or not file.is_file():
            raise MigrationError(
                f"Unexpected item in the migrations folder: {file.name}"
            )
    migrations = [
        Migration(file.stem, file.read_text(encoding="utf-8")) for file in files
    ]
    check_migrations(migrations)
    return migrations


def check_migrations(migrations: list[Migration]) -> None:
    """Checks the names, the order and the SQL. Runs nothing."""
    if not migrations:
        raise MigrationError("No migration files were found.")
    for number, migration in enumerate(migrations, start=1):
        if not _FILE_NAME.fullmatch(migration.name):
            raise MigrationError(
                f"{migration.name}: names must look like 0002_add_topics.sql"
            )
        if int(migration.name[:4]) != number:
            raise MigrationError(
                f"{migration.name}: expected number {number:04}. Numbers must "
                "start at 0001, with no gaps or repeats."
            )
        _check_sql(migration)


def _check_sql(migration: Migration) -> None:
    plain = _COMMENT_OR_TEXT.sub(
        lambda found: " text_value " if found[0].startswith("'") else " ",
        migration.sql,
    )
    # What is left must contain none of PostgreSQL's other ways to write text,
    # names and comments, which could hide a statement from this check.
    if "\\" in migration.sql or re.search(r"""['"$]|/\*""", plain):
        raise MigrationError(
            f"{migration.name}: use only simple SQL, without \\, $, double "
            "quotes or /* */ comments."
        )
    statements = [" ".join(s.lower().split()) for s in plain.split(";")]
    statements = [statement for statement in statements if statement]
    if not statements:
        raise MigrationError(f"{migration.name}: the file has no SQL.")
    for statement in statements:
        if not _only_adds(statement):
            raise MigrationError(
                f"{migration.name}: a migration may only add tables, indexes, "
                "columns and constraints to ovica_content, with simple "
                f"defaults. This is not allowed: {statement[:60]}"
            )


def _only_adds(statement: str) -> bool:
    if not any(kind.match(statement) for kind in _ALLOWED):
        return False
    # One change for each ALTER TABLE, so that none hides after a comma.
    if statement.startswith("alter") and "," in _without_brackets(statement):
        return False
    words = re.findall(r"([\w.]+) ?\(", _NAMED_TABLE.sub(r"\1", statement))
    return _BEFORE_BRACKET.issuperset(words) and not (
        _REFUSED_WORDS.search(statement)
        or _UNSAFE_DEFAULT.search(statement)
        or _OTHER_REFERENCE.search(statement)
    )


def _without_brackets(statement: str) -> str:
    shorter = re.sub(r"\([^()]*\)", "", statement)
    return shorter if shorter == statement else _without_brackets(shorter)


def pending_migrations(
    connection: Connection, migrations: list[Migration]
) -> list[Migration]:
    """Returns the migrations still to run. Changes nothing."""
    check_migrations(migrations)
    if not _exists(connection, "schema_migrations"):
        if _exists(connection):
            raise MigrationError(
                "This database already has an ovica_content schema that was "
                "not created by these migrations. Nothing was changed."
            )
        return migrations

    applied = connection.execute(
        # As JSON, so that a history without one of these columns still reads.
        "SELECT to_jsonb(m) AS row FROM ovica_content.schema_migrations m"
        " ORDER BY name"
    ).fetchall()
    applied = [item["row"] for item in applied]
    if len(applied) > len(migrations) or not applied:
        raise MigrationError(
            "The migration history does not match the files. Nothing was "
            "changed."
        )
    for migration, row in zip(migrations, applied):
        if (row["name"], row.get("checksum")) != (
            migration.name,
            migration.checksum,
        ):
            raise MigrationError(
                f"Migration {row['name']} has already run, but its file is "
                "missing or was edited. Nothing was changed."
            )
    if applied[-1].get("structure") != _structure(connection):
        raise MigrationError(
            "The content tables are not as the migrations left them. Someone "
            "may have changed them by hand. Nothing was changed."
        )
    return migrations[len(applied) :]


def require_current_tables(connection: Connection) -> None:
    if pending_migrations(connection, read_migrations()):
        raise MigrationError(
            "The tables are not up to date. Run migrate_database.py first."
        )


def preview_migrations(
    connection: Connection, migrations: list[Migration]
) -> Plan[Migration]:
    pending = pending_migrations(connection, migrations)
    return Plan(
        changes=pending,
        lines=[f"run {migration.name}" for migration in pending],
        # Every file, so that the plan also covers what has already run.
        exact=[[m.name, m.checksum, m in pending] for m in migrations],
    )


def apply_migrations(
    connection: Connection,
    migrations: list[Migration],
    confirm: Confirm[Migration],
) -> Plan[Migration]:
    """Runs what is pending, once `confirm` has accepted the plan."""
    lock_for_changes(connection)
    plan = preview_migrations(connection, migrations)
    if not plan.changes:
        return plan
    confirm(plan)
    connection.execute(_CREATE_HISTORY)
    for migration in plan.changes:
        connection.execute(migration.sql.encode())
        connection.execute(
            "INSERT INTO ovica_content.schema_migrations"
            " (name, checksum, structure) VALUES (%s, %s, %s)",
            (migration.name, migration.checksum, _structure(connection)),
        )
    return plan


def _structure(connection: Connection) -> str:
    """A fingerprint of the parts that _SELECT_STRUCTURE lists."""
    parts = sorted(row["part"] for row in connection.execute(_SELECT_STRUCTURE))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def _exists(connection: Connection, table: str | None = None) -> bool:
    """Whether the table exists or, without a table, the schema."""
    row = connection.execute(
        "SELECT CASE WHEN %(table)s::text IS NULL"
        " THEN to_regnamespace('ovica_content') IS NOT NULL"
        " ELSE to_regclass('ovica_content.' || %(table)s::text) IS NOT NULL"
        " END AS found",
        {"table": table},
    ).fetchone()
    return row is not None and row["found"]
