"""Copies the reviewed content into PostgreSQL without deleting anything.

New rows are added and changed rows are updated. A row that is no longer in
the content file is retired: it stays in the database, but the API stops
showing it. Nothing that is hidden is shown again, for whatever reason, until
someone restores it by name.

The file can also withdraw an ID permanently. The database remembers that, so
an older file cannot bring the content back. Only a new, empty database may
accept withdrawn IDs that it has never had, and only when asked to.

An ID keeps its meaning for ever, because an old answer or note may still
refer to it. So a change of wording has to be confirmed by name, and text with
a new meaning needs a new ID. A passage's sources also have to be confirmed if
they change, because no script can tell whether they support its text.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from psycopg import sql

from ovica_api.database import Connection, RefusedChange, lock_for_changes
from ovica_api.knowledge import KnowledgeBase
from ovica_api.migrate import require_current_tables
from ovica_api.plan import Confirm, Plan
from ovica_api.repository import select_content

type Row = dict[str, Any]

# Retiring more than this part of a table needs its own option, because the
# content file may be old or incomplete.
_MOST_RETIRED = 1 / 4


@dataclass(frozen=True)
class _Table:
    name: str
    key: tuple[str, ...]  # The columns that identify a row.
    meaning: tuple[str, ...]  # What a reader would understand from the row.
    details: tuple[str, ...]

    @property
    def values(self) -> tuple[str, ...]:
        return self.meaning + self.details


_LINKS = "passage_sources"

# In this order, because later tables refer to rows in earlier ones.
_TABLES = [
    _Table(
        "sources",
        ("id",),
        ("publisher", "title", "url"),
        ("condition_name", "page_date", "checked_on", "attribution"),
    ),
    _Table(
        "articles", ("slug",), ("title", "summary"), ("written_on", "position")
    ),
    _Table(
        "passages", ("id",), ("article_slug", "heading", "text"), ("position",)
    ),
    _Table(
        _LINKS, ("passage_id", "source_id", "section"), (), ("position",)
    ),
]  # fmt: skip
# Not content, so it follows its own rules: see _withdrawal_changes.
_WITHDRAWALS = _Table("withdrawals", ("name",), (), ())
_BY_NAME = {table.name: table for table in [*_TABLES, _WITHDRAWALS]}


@dataclass(frozen=True)
class Choices:
    """What the developer allowed by name, such as "passages/how-common"."""

    restore: frozenset[str] = frozenset()
    same_meaning: frozenset[str] = frozenset()
    undo_withdrawal: frozenset[str] = frozenset()
    sources_checked: frozenset[str] = frozenset()
    many_retired: bool = False
    # Accept withdrawn IDs that a new, empty database cannot know.
    initialize_withdrawals: bool = False


@dataclass(frozen=True)
class Change:
    # "add", "update", "restore" or "retire", or for a permanent withdrawal
    # "withdraw" or "undo withdrawal of".
    action: str
    table: str
    key: tuple[str, ...]
    old: Row | None = field(default=None, compare=False, repr=False)
    new: Row | None = field(default=None, compare=False, repr=False)

    @property
    def name(self) -> str:
        """What the options call this row. A link belongs to its passage."""
        table = "passages" if self.table == _LINKS else self.table
        return f"{table}/{self.key[0]}"

    def different(self, columns: tuple[str, ...]) -> list[str]:
        if self.old is None or self.new is None:
            return []
        return [c for c in columns if self.old[c] != self.new[c]]


type State = dict[str, dict[tuple[str, ...], Row]]  # Table, key, row.


def preview_content(
    connection: Connection,
    content: KnowledgeBase,
    choices: Choices = Choices(),
) -> Plan[Change]:
    """Returns what a load would change. Changes nothing."""
    require_current_tables(connection)
    before = _read_state(connection)
    wanted = _rows(content)
    changes: list[Change] = []
    hidden: list[Change] = []
    problems: list[str] = []
    for table in _TABLES:
        found = _compare(table, before[table.name], wanted[table.name])
        waiting = [
            c
            for c in found
            if c.action == "restore" and c.name not in choices.restore
        ]
        hidden += waiting
        found = [c for c in found if c not in waiting]
        changes += found
        problems += _too_many_retired(
            table, before[table.name], found, choices
        )
    changes += _withdrawal_changes(before, content, choices)
    after = _predict(before, changes)

    shown_before, shown_after = _shown(before), _shown(after)
    # Rows that exist, but that readers do not see now. An article can also be
    # hidden only because all its passages are, so a new passage could show it.
    again = {
        name
        for name in _names(shown_after) - _names(shown_before)
        if _is_stored(before, name)
    }
    new_sources = _new_sources(before, wanted, changes)
    # A withdrawn ID without a row, because it was registered in a new
    # database. Its content would otherwise look like something new.
    returning = {
        c.name
        for c in changes
        if c.action == "add" and (c.name,) in before[_WITHDRAWALS.name]
    }
    not_new = _initialization_problems(before, content, choices)
    problems += not_new
    problems += _withdrawal_problems(before, after, wanted, content, choices)
    problems += [
        f"{name} was withdrawn permanently in the past. If readers may see it "
        f"now, add --restore {name}"
        for name in sorted(returning - _withdrawn(after) - choices.restore)
    ]
    problems += [
        f"{name} is hidden now, and readers would see it again. If that is "
        f"right, add --restore {name}"
        for name in sorted(again - choices.restore)
    ]
    problems += _unconfirmed_wording(changes, choices)
    problems += [
        f"{name} would get different sources. If they support its text, add "
        f"--sources-checked {name}"
        for name in sorted(new_sources - choices.sources_checked)
    ]
    problems += [
        f"--sources-checked {name}: the sources of nothing with this name "
        "would change"
        for name in sorted(choices.sources_checked - new_sources)
    ]
    problems += _unused_names(changes, again | returning, choices)
    return Plan(
        changes,
        [
            _printable(line)
            for line in [
                *([] if not_new else _initialization_lines(content, choices)),
                *_lines(changes, hidden),
                *_visibility_lines(shown_before, shown_after, again),
            ]
        ],
        exact=[
            [[c.action, c.table, c.key, c.old, c.new] for c in changes],
            [[c.table, c.key, c.old, c.new] for c in hidden],
            sorted(shown_before.items()),
            sorted(shown_after.items()),
            sorted(_withdrawn(before)),
            choices.initialize_withdrawals,
        ],
        problems=[_printable(problem) for problem in problems],
    )


def apply_content(
    connection: Connection,
    content: KnowledgeBase,
    confirm: Confirm[Change],
    choices: Choices = Choices(),
) -> Plan[Change]:
    """Makes the changes, once `confirm` has accepted the plan."""
    lock_for_changes(connection)
    require_current_tables(connection)
    # Nobody else can write until this ends, so the plan stays true. Reading
    # can continue.
    connection.execute(
        "LOCK TABLE ovica_content.sources, ovica_content.articles,"
        " ovica_content.passages, ovica_content.passage_sources,"
        " ovica_content.withdrawals IN SHARE ROW EXCLUSIVE MODE"
    )
    plan = preview_content(connection, content, choices)
    plan.refuse_problems()
    if not plan.changes:
        return plan
    confirm(plan)
    planned = _predict(_read_state(connection), plan.changes)
    for change in plan.changes:
        _write(connection, change)
    _check_result(connection, planned)
    return plan


def _check_result(connection: Connection, planned: State) -> None:
    """Compares the database, and what the API would show, with the plan.

    A difference is an error, so PostgreSQL undoes every change.
    """
    visible = {
        row["passage_id"]: row["slug"] for row in select_content(connection)
    }
    if (
        _comparable(_read_state(connection)) != _comparable(planned)
        or visible != _shown(planned)
    ):
        raise RefusedChange(
            "The result was not exactly as planned. Nothing was changed."
        )


def _predict(before: State, changes: list[Change]) -> State:
    """The rows as they will be. Only whether a time is set matters."""
    after = {table: dict(rows) for table, rows in before.items()}
    for change in changes:
        old, new = change.old or {}, change.new or {}
        if change.action == "retire":
            row = {**old, "retired_at": "now"}
        elif change.action == "withdraw":
            row = {**new, "withdrawn_at": "now", "undone_at": None}
        elif change.action == "undo withdrawal of":
            row = {**old, "undone_at": "now"}
        else:
            row = {**new, "retired_at": None}
        after[change.table][change.key] = row
    return after


def _comparable(state: State) -> State:
    return {
        table: {
            key: {
                column: value is not None if column.endswith("_at") else value
                for column, value in row.items()
            }
            for key, row in rows.items()
        }
        for table, rows in state.items()
    }


def _shown(state: State) -> dict[str, str]:
    """The passages that readers see, and their articles.

    This follows the query in repository.py. _check_result compares the two.
    """
    hidden = _withdrawn(state) | {
        f"{table}/{key[0]}"
        for table in ("articles", "passages", "sources")
        for key, row in state[table].items()
        if row["retired_at"] is not None
    }
    sources: dict[str, set[str]] = {}
    for (passage, source, _), row in state[_LINKS].items():
        if row["retired_at"] is None:
            sources.setdefault(passage, set()).add(f"sources/{source}")
    return {
        id: row["article_slug"]
        for (id,), row in state["passages"].items()
        if id in sources
        and not hidden & sources[id]
        and f"passages/{id}" not in hidden
        and f"articles/{row['article_slug']}" not in hidden
    }


def _names(shown: dict[str, str]) -> set[str]:
    """The passages, and the articles that are listed because of them."""
    return {f"passages/{id}" for id in shown} | {
        f"articles/{slug}" for slug in shown.values()
    }


def _is_stored(state: State, name: str) -> bool:
    table, id = name.split("/", 1)
    return (id,) in state[table]


def _new_sources(
    before: State, wanted: dict[str, list[Row]], changes: list[Change]
) -> set[str]:
    """Passages that stay in the file, but would rest on other sources.

    A link that only returns is not included: --restore names its passage."""
    in_file = {f"passages/{row['id']}" for row in wanted["passages"]}
    return {
        change.name
        for change in changes
        if change.table == _LINKS
        and change.action in ("add", "retire")
        and change.name in in_file
        and _is_stored(before, change.name)
    }


def _withdrawn(state: State) -> set[str]:
    return {
        name
        for (name,), row in state[_WITHDRAWALS.name].items()
        if row["undone_at"] is None
    }


def _withdrawal_changes(
    before: State, content: KnowledgeBase, choices: Choices
) -> list[Change]:
    """A withdrawal that is missing from the file stays in the database."""
    withdrawn = _withdrawn(before)
    in_file = set(content.withdrawn)
    stored = before[_WITHDRAWALS.name]
    return [
        Change(
            "withdraw",
            _WITHDRAWALS.name,
            (name,),
            stored.get((name,)),
            {"name": name},
        )
        for name in sorted(in_file - withdrawn)
    ] + [
        Change(
            "undo withdrawal of",
            _WITHDRAWALS.name,
            (name,),
            stored[(name,)],
        )
        for name in sorted((choices.undo_withdrawal & withdrawn) - in_file)
    ]


def _initialization_problems(
    before: State, content: KnowledgeBase, choices: Choices
) -> list[str]:
    """Any row counts, also a retired one or a withdrawal that was undone."""
    if not choices.initialize_withdrawals:
        return []
    used = [table for table, rows in before.items() if rows]
    if used:
        return [
            "--initialize-withdrawals works only in a new, empty database. "
            f"This one already has rows in: {', '.join(used)}"
        ]
    if not content.withdrawn:
        return [
            "--initialize-withdrawals: the content file has no withdrawn IDs"
        ]
    return []


def _initialization_lines(
    content: KnowledgeBase, choices: Choices
) -> list[str]:
    if not choices.initialize_withdrawals:
        return []
    names = sorted(set(content.withdrawn))
    return [
        f"Register {len(names)} permanently withdrawn IDs in a new database. "
        "It cannot check their spelling, so compare each one with your records:",
        *(f"  {_printable(name)}" for name in names),
    ]


def _withdrawal_problems(
    before: State,
    after: State,
    wanted: dict[str, list[Row]],
    content: KnowledgeBase,
    choices: Choices,
) -> list[str]:
    named = [table for table in _TABLES if table.name != _LINKS]
    known = {
        f"{table.name}/{key[0]}" for table in named for key in before[table.name]
    }
    known |= {name for (name,) in before[_WITHDRAWALS.name]}
    if choices.initialize_withdrawals and not any(before.values()):
        known |= set(content.withdrawn)
    used = {
        f"{table.name}/{_key(table, row)[0]}"
        for table in named
        for row in wanted[table.name]
    }
    return [
        f'"withdrawn" names {name}, which this database has never had. Check '
        "the spelling. Only a new, empty database can accept it, with "
        "--initialize-withdrawals"
        for name in sorted(set(content.withdrawn) - known)
    ] + [
        f"{name} was withdrawn permanently, but is in the content file. The "
        "file may be old. Remove it from the file. To allow it again, add "
        f"--undo-withdrawal {name} --restore {name}"
        for name in sorted(used & _withdrawn(after))
    ] + [
        f"--undo-withdrawal {name}: this is not withdrawn permanently, or the "
        "content file still withdraws it"
        for name in sorted(
            choices.undo_withdrawal
            - (_withdrawn(before) - set(content.withdrawn))
        )
    ]


def _compare(
    table: _Table, stored: dict[tuple[str, ...], Row], wanted: list[Row]
) -> list[Change]:
    changes = []
    for row in wanted:
        key = _key(table, row)
        old = stored.get(key)
        if old is None:
            action = "add"
        elif old["retired_at"] is not None:
            action = "restore"
        elif any(old[column] != row[column] for column in table.values):
            action = "update"
        else:
            continue
        changes.append(Change(action, table.name, key, old, row))
    in_file = {_key(table, row) for row in wanted}
    for key, old in sorted(stored.items()):
        if key not in in_file and old["retired_at"] is None:
            changes.append(Change("retire", table.name, key, old))
    return changes


def _too_many_retired(
    table: _Table,
    stored: dict[tuple[str, ...], Row],
    changes: list[Change],
    choices: Choices,
) -> list[str]:
    shown = sum(row["retired_at"] is None for row in stored.values())
    retired = sum(change.action == "retire" for change in changes)
    if (
        table.name == _LINKS  # Links follow their passages.
        or choices.many_retired
        or retired <= shown * _MOST_RETIRED
    ):
        return []
    return [
        f"This would retire {retired} of {shown} in {table.name}. Is the "
        "content file complete and up to date? If it is, add --many-retired"
    ]


def _unconfirmed_wording(
    changes: list[Change], choices: Choices
) -> list[str]:
    return [
        f"{change.name} would get different content. If it still means the "
        f"same, add --same-meaning {change.name}. If not, give the new "
        "content a new ID"
        for change in changes
        if change.different(_BY_NAME[change.table].meaning)
        and change.name not in choices.same_meaning
    ]


def _unused_names(
    changes: list[Change], again: set[str], choices: Choices
) -> list[str]:
    restored = again | {c.name for c in changes if c.action == "restore"}
    reworded = {
        c.name for c in changes if c.different(_BY_NAME[c.table].meaning)
    }
    return [
        f"--restore {name}: nothing with this name is both hidden and in the "
        "content file"
        for name in sorted(choices.restore - restored)
    ] + [
        f"--same-meaning {name}: nothing with this name would be reworded"
        for name in sorted(choices.same_meaning - reworded)
    ]


def _lines(changes: list[Change], hidden: list[Change]) -> list[str]:
    """Every row that would change, with its content."""
    lines = []
    counts = Counter((change.action, change.table) for change in changes)
    for (action, table), count in counts.items():
        lines.append(f"{action} {count} in {table}")
        for change in changes:
            if (change.action, change.table) == (action, table):
                lines.append(f"  {' / '.join(map(_printable, change.key))}")
                lines += [f"    {line}" for line in _row_lines(change)]
    if hidden:
        lines.append("Retired earlier, so these stay hidden:")
        lines += [
            f"  {' / '.join(map(_printable, change.key))}"
            f" (to restore it: --restore {change.name})"
            for change in hidden
        ]
    return lines


def _row_lines(change: Change) -> list[str]:
    table = _BY_NAME[change.table]
    different = change.different(table.values)
    lines = []
    for column in table.values:
        old = _printable((change.old or {}).get(column))
        new = _printable((change.new or {}).get(column))
        if change.action == "retire":
            if column in ("title", "heading"):
                lines.append(f"{column}: {old}")
        elif column in different:
            lines += [f"{column}, old: {old}", f"{column}, new: {new}"]
        elif change.action in ("add", "restore"):
            lines.append(f"{column}: {new}")
    return lines


def _visibility_lines(
    before: dict[str, str], after: dict[str, str], again: set[str]
) -> list[str]:
    lines = [
        f"  {'shown again' if name in again else 'newly shown'}: {name}"
        for name in sorted(_names(after) - _names(before))
    ] + [
        f"  no longer shown: {name}"
        for name in sorted(_names(before) - _names(after))
    ]
    return ["What readers would see differently:", *lines] if lines else []


def _printable(value: Any) -> str:
    """Shows control characters as codes, so that text from the file or the
    database cannot change how the plan looks in the terminal."""
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape").decode()
        for c in str(value)
    )


def _write(connection: Connection, change: Change) -> None:
    table = _BY_NAME[change.table]
    row = change.new
    if change.action == "withdraw":
        query = sql.SQL(
            "INSERT INTO {} (name, withdrawn_at) VALUES (%(name)s, now())"
            " ON CONFLICT (name) DO UPDATE"
            " SET withdrawn_at = now(), undone_at = NULL"
        ).format(_name(table))
    elif row is None:
        column = "undone_at" if table is _WITHDRAWALS else "retired_at"
        query = sql.SQL("UPDATE {} SET {} = now() WHERE {}").format(
            _name(table), sql.Identifier(column), _matches_key(table)
        )
        row = dict(zip(table.key, change.key))
    elif change.action == "add":
        columns = table.key + table.values
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            _name(table),
            sql.SQL(", ").join(map(sql.Identifier, columns)),
            sql.SQL(", ").join(map(sql.Placeholder, columns)),
        )
    else:
        query = sql.SQL("UPDATE {} SET {}, retired_at = NULL WHERE {}").format(
            _name(table),
            sql.SQL(", ").join(map(_equals, table.values)),
            _matches_key(table),
        )
    connection.execute(query, row)


def _read_state(connection: Connection) -> State:
    state: State = {}
    for table in _BY_NAME.values():
        query = sql.SQL("SELECT * FROM {}").format(_name(table))
        rows = connection.execute(query)
        state[table.name] = {_key(table, row): row for row in rows}
    return state


def _name(table: _Table) -> sql.Identifier:
    return sql.Identifier("ovica_content", table.name)


def _equals(column: str) -> sql.Composed:
    return sql.SQL("{} = {}").format(
        sql.Identifier(column), sql.Placeholder(column)
    )


def _matches_key(table: _Table) -> sql.Composed:
    return sql.SQL(" AND ").join(map(_equals, table.key))


def _key(table: _Table, row: Row) -> tuple[str, ...]:
    return tuple(row[column] for column in table.key)


def _rows(content: KnowledgeBase) -> dict[str, list[Row]]:
    """Turns the content file into one list of rows for each table."""
    passages: list[Row] = []
    links: list[Row] = []
    for article in content.articles:
        for passage in article.passages:
            passages.append(
                {
                    "id": passage.id,
                    "article_slug": article.slug,
                    "heading": passage.heading,
                    "text": passage.text,
                    "position": len(passages),
                }
            )
            links += [
                {
                    "passage_id": passage.id,
                    "source_id": reference.source_id,
                    "section": reference.section,
                    "position": position,
                }
                for position, reference in enumerate(passage.references)
            ]
    return {
        "sources": [source.model_dump() for source in content.sources],
        "articles": [
            {**article.model_dump(exclude={"passages"}), "position": position}
            for position, article in enumerate(content.articles)
        ],
        "passages": passages,
        _LINKS: links,
    }
