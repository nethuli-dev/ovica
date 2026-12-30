import random
import threading
from collections import Counter

import pytest
from conftest import accept

from ovica_api import loader
from ovica_api.database import (
    RefusedChange,
    StorageError,
    lock_for_changes,
    run_in_transaction,
)
from ovica_api.knowledge import KnowledgeBase, read_content
from ovica_api.loader import Change, Choices, apply_content, preview_content
from ovica_api.repository import PostgresRepository

TABLES = ["sources", "articles", "passages", "passage_sources"]


@pytest.fixture
def apply(migrated):
    def run(content, confirm=accept, **choices):
        return run_in_transaction(
            migrated,
            lambda c: apply_content(c, content, confirm, choose(**choices)),
            read_only=False,
        ).changes

    return run


@pytest.fixture
def plan(migrated):
    return lambda content, **choices: run_in_transaction(
        migrated,
        lambda c: preview_content(c, content, choose(**choices)),
        read_only=True,
    )


@pytest.fixture
def preview(plan):
    return lambda content: plan(content).changes


@pytest.fixture
def snapshot(server):
    """Every row, with "xmin": PostgreSQL's mark of who last wrote it."""

    def read():
        with server.connect() as connection:
            return {
                table: connection.execute(
                    f"SELECT xmin::text, * FROM ovica_content.{table}"
                    " ORDER BY 2, 3, 4"
                ).fetchall()
                for table in TABLES
            }

    return read


def choose(
    restore=(),
    same_meaning=(),
    undo=(),
    sources=(),
    many_retired=False,
    initialize=False,
):
    return Choices(
        restore=frozenset(restore),
        same_meaning=frozenset(same_meaning),
        undo_withdrawal=frozenset(undo),
        sources_checked=frozenset(sources),
        many_retired=many_retired,
        initialize_withdrawals=initialize,
    )


def edited(change):
    raw = read_content().model_dump()
    change(raw)
    return KnowledgeBase.model_validate(raw)


def test_a_first_load_adds_everything(apply, migrated, memory):
    assert {change.action for change in apply(read_content())} == {"add"}
    repository = PostgresRepository(migrated)
    assert repository.is_available()
    assert repository.articles() == memory.articles()
    assert repository.passages() == memory.passages()
    for article in memory.articles():
        assert repository.article(article.slug) == memory.article(article.slug)
    assert repository.article("none") is None


def test_loading_twice_does_not_touch_a_single_row(apply, snapshot):
    apply(read_content())
    before = snapshot()
    assert all(before.values())
    assert apply(read_content()) == []
    assert snapshot() == before


def test_the_preview_matches_the_load_and_changes_nothing(
    apply, preview, snapshot
):
    planned = preview(read_content())
    assert not any(snapshot().values())
    assert apply(read_content()) == planned
    assert preview(read_content()) == []


def test_an_edit_updates_only_that_row(apply, snapshot, migrated):
    apply(read_content())
    before = snapshot()

    def edit(raw):
        raw["articles"][0]["passages"][0]["heading"] = "A new heading"

    changes = apply(edited(edit), same_meaning=["passages/what-is-pcos"])
    assert changes == [Change("update", "passages", ("what-is-pcos",))]
    after = snapshot()
    different = {t: set(after[t]) - set(before[t]) for t in TABLES}
    assert Counter({t: len(rows) for t, rows in different.items()}) == Counter(
        passages=1
    )
    headings = [p.heading for p in PostgresRepository(migrated).passages()]
    assert "A new heading" in headings


def test_removed_content_is_hidden_kept_and_only_returns_by_name(
    apply, plan, snapshot, migrated, memory
):
    apply(read_content())
    before = snapshot()

    def remove_last_article(raw):
        raw["articles"].pop()

    changes = apply(edited(remove_last_article))
    assert {change.action for change in changes} == {"retire"}
    repository = PostgresRepository(migrated)
    assert repository.article("long-term-health") is None
    assert "managing-pcos" not in {p.id for p in repository.passages()}
    after = snapshot()
    assert {t: len(after[t]) for t in TABLES} == {
        t: len(before[t]) for t in TABLES
    }
    assert apply(edited(remove_last_article)) == []

    # Back in the file, as in an older version of it: still hidden.
    after = snapshot()
    assert apply(read_content()) == []
    assert snapshot() == after
    assert repository.article("long-term-health") is None
    shown = "\n".join(plan(read_content()).lines)
    assert "--restore articles/long-term-health" in shown

    returning = memory.article("long-term-health")
    # The article alone does not bring its passages back.
    apply(read_content(), restore=["articles/long-term-health"])
    assert repository.article("long-term-health") is None
    names = [f"passages/{passage.id}" for passage in returning.passages]
    # Nor do its passages bring the article back, although it is not retired
    # any more.
    with pytest.raises(RefusedChange, match="--restore articles/long-term"):
        apply(read_content(), restore=names)
    assert repository.article("long-term-health") is None
    names.append("articles/long-term-health")
    assert {c.action for c in apply(read_content(), restore=names)} == {
        "restore"
    }
    assert repository.passages() == memory.passages()


def test_a_removed_source_link_is_hidden_and_kept(
    apply, snapshot, migrated
):
    apply(read_content())
    count = len(snapshot()["passage_sources"])

    def remove_link(raw):
        raw["articles"][0]["passages"][0]["references"].pop()

    [change] = apply(edited(remove_link), sources=["passages/what-is-pcos"])
    assert (change.action, change.table) == ("retire", "passage_sources")
    passage = PostgresRepository(migrated).passages()[0]
    assert len(passage.sources) == 2
    assert len(snapshot()["passage_sources"]) == count


def test_rows_added_by_hand_are_retired_not_deleted(apply, server, preview):
    apply(read_content())
    with server.connect() as connection:
        connection.execute(
            "INSERT INTO ovica_content.articles"
            " VALUES ('by-hand', 'Title', 'Summary', '2026-01-01', 99)"
        )
    expected = [Change("retire", "articles", ("by-hand",))]
    assert preview(read_content()) == expected
    assert apply(read_content()) == expected
    with server.connect() as connection:
        row = connection.execute(
            "SELECT title, retired_at IS NOT NULL FROM ovica_content.articles"
            " WHERE slug = 'by-hand'"
        ).fetchone()
    assert row == ("Title", True)


def test_a_failed_load_saves_nothing(apply, snapshot):
    apply(read_content())
    before = snapshot()

    content = read_content()
    first = content.articles[0]
    entry = first.passages[0]
    # Skips our own checks, so that PostgreSQL has to refuse the last step,
    # after the title has already been changed.
    unknown = entry.references[0].model_copy(update={"source_id": "none"})
    entry = entry.model_copy(update={"references": [unknown]})
    article = first.model_copy(
        update={"title": "Changed", "passages": [entry, *first.passages[1:]]}
    )
    broken = content.model_copy(
        update={"articles": [article, *content.articles[1:]]}
    )
    with pytest.raises(StorageError):
        apply(
            broken,
            same_meaning=[f"articles/{first.slug}"],
            sources=[f"passages/{entry.id}"],
        )
    assert snapshot() == before


def test_other_tables_are_left_alone(apply, server):
    with server.connect() as connection:
        connection.execute("CREATE TABLE public.articles (note text)")
        connection.execute("INSERT INTO public.articles VALUES ('keep me')")
    try:
        apply(read_content())
        with server.connect() as connection:
            rows = connection.execute("SELECT note FROM public.articles")
            assert rows.fetchall() == [("keep me",)]
    finally:
        with server.connect() as connection:
            connection.execute("DROP TABLE public.articles")


def withdraw(server, table, column, key):
    """What a developer might do by hand, for unsafe content."""
    with server.connect() as connection:
        done = connection.execute(
            f"UPDATE ovica_content.{table} SET retired_at = now()"
            f" WHERE {column} = %s",
            (key,),
        )
        assert done.rowcount >= 1


@pytest.mark.parametrize(
    ("table", "column", "key"),
    [
        ("passages", "id", "how-common"),
        ("articles", "slug", "about-pcos"),
        ("sources", "id", "nhs-pmos"),
        ("passage_sources", "passage_id", "how-common"),
    ],
)
def test_content_withdrawn_by_hand_is_hidden_and_stays_hidden(
    apply, plan, server, migrated, memory, table, column, key
):
    apply(read_content())
    withdraw(server, table, column, key)

    hidden = {
        "passages": {"how-common"},
        "articles": {p.id for p in memory.article("about-pcos").passages},
        "sources": {
            p.id for p in memory.passages() if key in {s.id for s in p.sources}
        },
        "passage_sources": {"how-common"},
    }[table]
    assert hidden
    expected = {p.id for p in memory.passages()} - hidden
    repository = PostgresRepository(migrated)

    def shown():
        everywhere = {
            p.id
            for summary in repository.articles()
            for p in repository.article(summary.slug).passages
        }
        assert everywhere == {p.id for p in repository.passages()}
        return everywhere

    assert shown() == expected
    # Neither a normal load nor an unrelated change brings it back.
    assert apply(read_content()) == []

    def change_date(raw):
        raw["articles"][1]["written_on"] = "2026-12-29"

    assert len(apply(edited(change_date))) == 1
    assert shown() == expected

    owner = "passages" if table == "passage_sources" else table
    names = {f"passages/{id}" for id in hidden}
    if owner != "passages":
        # Naming only the article or source is not enough.
        with pytest.raises(RefusedChange, match="readers would see it again"):
            apply(edited(change_date), restore=[f"{owner}/{key}"])
        assert shown() == expected
    apply(edited(change_date), restore=names | {f"{owner}/{key}"})
    assert shown() == {p.id for p in memory.passages()}


def test_an_article_without_visible_passages_is_not_listed(
    apply, server, migrated
):
    apply(read_content())
    withdraw(server, "passages", "article_slug", "about-pcos")
    repository = PostgresRepository(migrated)
    assert "about-pcos" not in {a.slug for a in repository.articles()}
    assert repository.article("about-pcos") is None


@pytest.mark.parametrize(
    "choices",
    [
        {"restore": ["passages/how-common"]},  # Not retired.
        {"restore": ["passages/none"]},
        {"restore": ["how-common"]},
        {"same_meaning": ["passages/how-common"]},  # Not changed.
        {"undo": ["passages/how-common"]},  # Not withdrawn.
        {"sources": ["passages/how-common"]},  # The same sources.
        {"restore": ["articles/about-pcos"]},  # Not hidden.
    ],
)
def test_an_option_that_matches_nothing_is_refused(apply, plan, choices):
    apply(read_content())
    assert plan(read_content(), **choices).problems
    with pytest.raises(RefusedChange):
        apply(read_content(), **choices)


def test_withdrawn_ids_cannot_be_used_again(apply, migrated):
    name = "passages/what-is-pcos"

    def mark(raw):
        raw["withdrawn"] = [name]

    with pytest.raises(ValueError, match="Withdrawn IDs are in use"):
        edited(mark)

    def withdraw_properly(raw):
        mark(raw)
        del raw["articles"][0]["passages"][0]

    apply(read_content())
    assert {c.action for c in apply(edited(withdraw_properly))} == {
        "retire",
        "update",  # The passages after it move up.
        "withdraw",
    }
    ids = {p.id for p in PostgresRepository(migrated).passages()}
    assert "what-is-pcos" not in ids


def new_text(raw):
    raw["articles"][0]["passages"][0]["text"] = "Something else entirely."


def new_article(raw):
    raw["articles"][1]["title"] = "Something else"


def new_source(raw):
    raw["sources"][0]["url"] = "https://example.com/other"


def moved_passage(raw):
    raw["articles"][1]["passages"].insert(
        0, raw["articles"][0]["passages"].pop()
    )


@pytest.mark.parametrize(
    ("change", "name"),
    [
        (new_text, "passages/what-is-pcos"),
        (new_article, "articles/symptoms"),
        (new_source, "sources/who-pcos"),
        (moved_passage, "passages/how-common"),
    ],
)
def test_an_id_does_not_silently_get_a_new_meaning(
    apply, plan, snapshot, change, name
):
    apply(read_content())
    before = snapshot()
    planned = plan(edited(change))
    assert [f"--same-meaning {name}" in p for p in planned.problems] == [True]
    with pytest.raises(RefusedChange, match="new ID"):
        apply(edited(change))
    assert snapshot() == before

    confirmed = plan(edited(change), same_meaning=[name])
    assert confirmed.problems == []
    assert apply(edited(change), same_meaning=[name]) == confirmed.changes


def test_the_plan_shows_the_old_and_new_text(apply, plan, memory):
    apply(read_content())
    shown = "\n".join(plan(edited(new_text)).lines)
    assert f"old: {memory.passages()[0].text}" in shown
    assert "new: Something else entirely." in shown


def test_a_retired_id_does_not_return_with_a_new_meaning(apply, server):
    apply(read_content())
    withdraw(server, "passages", "id", "what-is-pcos")
    name = "passages/what-is-pcos"
    with pytest.raises(RefusedChange, match="new ID"):
        apply(edited(new_text), restore=[name])
    assert apply(edited(new_text), restore=[name], same_meaning=[name])


def test_an_incomplete_file_cannot_retire_most_of_the_content(
    apply, plan, snapshot
):
    apply(read_content())
    before = snapshot()

    def keep_one_article(raw):
        del raw["articles"][1:]

    problems = plan(edited(keep_one_article)).problems
    assert any("--many-retired" in problem for problem in problems)
    with pytest.raises(RefusedChange, match="--many-retired"):
        apply(edited(keep_one_article))
    assert snapshot() == before
    assert apply(edited(keep_one_article), many_retired=True)


# Changes at the same time.


def test_a_second_load_is_refused_while_one_is_working(
    apply, migrated, snapshot
):
    def second_load(connection):
        lock_for_changes(connection)
        with pytest.raises(RefusedChange, match="Another Ovica script"):
            apply(read_content())

    run_in_transaction(migrated, second_load, read_only=False)
    assert not any(snapshot().values())


def test_loads_at_the_same_moment_add_everything_once(
    apply, migrated, memory
):
    start = threading.Barrier(5)
    results = []

    def run():
        start.wait()
        try:
            results.append("added" if apply(read_content()) else "nothing")
        except RefusedChange:
            results.append("refused")

    threads = [threading.Thread(target=run) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 5 and results.count("added") == 1
    assert PostgresRepository(migrated).passages() == memory.passages()


def test_a_change_by_hand_cannot_slip_in_after_confirmation(apply, server):
    apply(read_content())
    seen = []

    def edit_by_hand(plan):
        with server.connect() as connection:
            connection.execute("SET lock_timeout = '100ms'")
            try:
                connection.execute(
                    "UPDATE ovica_content.articles SET title = 'By hand'"
                )
            except Exception as error:
                seen.append(type(error).__name__)
                connection.rollback()

    apply(
        edited(new_text), edit_by_hand, same_meaning=["passages/what-is-pcos"]
    )
    assert seen == ["LockNotAvailable"]


def test_a_load_waits_only_briefly_for_a_change_by_hand(apply, server):
    with server.connect() as connection:
        connection.execute(
            "LOCK TABLE ovica_content.passages IN ROW EXCLUSIVE MODE"
        )
        with pytest.raises(StorageError) as caught:
            apply(read_content())
    assert "Another program" in caught.value.detail


def test_readers_see_all_of_a_load_or_none_of_it(apply, migrated, memory):
    apply(read_content())
    repository = PostgresRepository(migrated)
    during = []

    def read_meanwhile(plan):
        during.append(repository.article("about-pcos"))

    name = "passages/what-is-pcos"
    apply(edited(new_text), read_meanwhile, same_meaning=[name])
    assert during == [memory.article("about-pcos")]
    article = repository.article("about-pcos")
    assert article.passages[0].text == "Something else entirely."


def test_one_article_is_read_in_one_transaction(
    apply, migrated, monkeypatch
):
    apply(read_content())
    calls = []

    def counted(*arguments, **options):
        calls.append(1)
        return run_in_transaction(*arguments, **options)

    monkeypatch.setattr("ovica_api.repository.run_in_transaction", counted)
    assert PostgresRepository(migrated).article("about-pcos")
    assert calls == [1]


# Nothing that is hidden is shown again without --restore.


def find(raw, id):
    return next(p for a in raw["articles"] for p in a["passages"] if p["id"] == id)


def drop_nhs(raw):
    passage = find(raw, "pcos-and-pmos-names")
    passage["references"] = [
        r for r in passage["references"] if r["source_id"] != "nhs-pmos"
    ]


def refused_until_named(plan, apply, snapshot, content, name, **choices):
    """Checks the preview and the load, before and after naming."""
    before = snapshot()
    planned = plan(content, **choices)
    assert [p for p in planned.problems if f"--restore {name}" in p]
    assert f"  shown again: {name}" in planned.lines
    with pytest.raises(RefusedChange, match="readers would see it again"):
        apply(content, **choices)
    assert snapshot() == before
    assert apply(content, restore=[name], **choices)


def test_dropping_a_withdrawn_source_does_not_show_the_passage_again(
    apply, plan, snapshot, server, migrated
):
    apply(read_content())
    withdraw(server, "sources", "id", "nhs-pmos")
    repository = PostgresRepository(migrated)
    name = "pcos-and-pmos-names"
    assert name not in {p.id for p in repository.passages()}
    refused_until_named(
        plan,
        apply,
        snapshot,
        edited(drop_nhs),
        f"passages/{name}",
        sources=[f"passages/{name}"],
    )
    assert name in {p.id for p in repository.passages()}


def test_moving_a_passage_out_of_a_withdrawn_article_does_not_show_it_again(
    apply, plan, snapshot, server, migrated
):
    apply(read_content())
    withdraw(server, "articles", "slug", "about-pcos")
    repository = PostgresRepository(migrated)
    assert "how-common" not in {p.id for p in repository.passages()}
    refused_until_named(
        plan,
        apply,
        snapshot,
        edited(moved_passage),
        "passages/how-common",
        same_meaning=["passages/how-common"],
    )
    shown = {p.id: p.article_slug for p in repository.passages()}
    assert shown["how-common"] == "symptoms"
    assert "what-is-pcos" not in shown  # Still in the withdrawn article.


def test_a_new_source_link_does_not_show_a_passage_again(
    apply, plan, snapshot, server
):
    apply(read_content())
    withdraw(server, "passage_sources", "passage_id", "how-common")

    def add_link(raw):
        find(raw, "how-common")["references"].append(
            {"source_id": "nichd-pcos", "section": "New"}
        )

    refused_until_named(
        plan,
        apply,
        snapshot,
        edited(add_link),
        "passages/how-common",
        sources=["passages/how-common"],
    )


# An article that is hidden only because all its passages are.


def add_new_passage(raw):
    raw["articles"][0]["passages"].append(
        {
            "id": "brand-new",
            "heading": "New",
            "text": "New text.",
            "references": [{"source_id": "who-pcos", "section": "New"}],
        }
    )


def move_visible_passage(raw):
    raw["articles"][0]["passages"].append(
        raw["articles"][1]["passages"].pop()
    )


@pytest.mark.parametrize(
    ("change", "choices"),
    [
        (add_new_passage, {}),
        (
            move_visible_passage,
            {"same_meaning": ["passages/after-menopause"]},
        ),
    ],
)
def test_an_article_does_not_return_with_another_passage(
    apply, plan, snapshot, server, migrated, change, choices
):
    apply(read_content())
    withdraw(server, "passages", "article_slug", "about-pcos")
    repository = PostgresRepository(migrated)
    refused_until_named(
        plan,
        apply,
        snapshot,
        edited(change),
        "articles/about-pcos",
        **choices,
    )
    article = repository.article("about-pcos")
    assert len(article.passages) == 1  # The hidden ones did not return.
    assert apply(edited(change)) == []  # It needs no option any more.


def test_the_plan_says_that_an_article_is_shown_again(apply, plan, server):
    apply(read_content())
    withdraw(server, "passages", "article_slug", "about-pcos")
    lines = plan(edited(add_new_passage)).lines
    assert "  shown again: articles/about-pcos" in lines
    assert "  newly shown: passages/brand-new" in lines


def test_a_visible_article_can_get_new_passages(apply, plan):
    apply(read_content())
    assert plan(edited(add_new_passage)).problems == []

    # Also if all its old passages leave in the same load.
    def replace_all(raw):
        raw["articles"][0]["passages"].clear()
        add_new_passage(raw)

    assert plan(edited(replace_all)).problems == []


# The sources of a passage.


def add_source(raw):
    find(raw, "how-common")["references"].append(
        {"source_id": "nichd-pcos", "section": "New"}
    )


def remove_source(raw):
    find(raw, "how-common")["references"].pop()


def replace_sources(raw):
    find(raw, "how-common")["references"] = [
        {"source_id": "nichd-pcos", "section": "New"}
    ]


def another_section(raw):
    find(raw, "how-common")["references"][0]["section"] = "Another"


@pytest.mark.parametrize(
    "change", [add_source, remove_source, replace_sources, another_section]
)
def test_different_sources_have_to_be_confirmed(
    apply, plan, snapshot, change
):
    apply(read_content())
    before = snapshot()
    name = "passages/how-common"
    [problem] = plan(edited(change)).problems
    assert f"--sources-checked {name}" in problem
    for choices in [
        {},
        {"same_meaning": [name]},
        {"restore": [name]},
        {"sources": ["passages/what-is-pcos"]},
    ]:
        with pytest.raises(RefusedChange, match="sources"):
            apply(edited(change), **choices)
    assert snapshot() == before
    assert plan(edited(change), sources=[name]).problems == []
    assert apply(edited(change), sources=[name])
    assert apply(edited(change)) == []


def test_other_changes_need_no_confirmation_of_sources(apply, plan):
    apply(read_content())

    def change_order(raw):
        find(raw, "how-common")["references"].reverse()

    def remove_passage(raw):
        raw["articles"][0]["passages"].pop()

    for change in [change_order, remove_passage, add_new_passage]:
        planned = plan(edited(change))
        assert planned.changes and planned.problems == []


def test_the_plan_says_what_readers_will_no_longer_see(apply, plan):
    apply(read_content())

    def remove_article(raw):
        raw["articles"].pop()

    lines = plan(edited(remove_article)).lines
    assert "  no longer shown: articles/long-term-health" in lines
    assert "  no longer shown: passages/managing-pcos" in lines


# Permanent withdrawals.


def without(id, withdrawn=True):
    def change(raw):
        for article in raw["articles"]:
            article["passages"] = [
                p for p in article["passages"] if p["id"] != id
            ]
        if withdrawn:
            raw["withdrawn"] = [f"passages/{id}"]

    return edited(change)


def test_a_permanent_withdrawal_survives_older_files(
    apply, plan, snapshot, migrated, server, memory
):
    name = "passages/how-common"
    apply(read_content())
    planned = plan(without("how-common"))
    assert "withdraw 1 in withdrawals" in planned.lines
    apply(without("how-common"))
    repository = PostgresRepository(migrated)

    def is_shown():
        return "how-common" in {p.id for p in repository.passages()}

    before = snapshot()
    # The older file still uses the ID, and has no "withdrawn" list.
    for choices in [{}, {"restore": [name]}]:
        with pytest.raises(RefusedChange, match="withdrawn permanently"):
            apply(read_content(), **choices)
    # A file that never mentions the ID does not undo anything either.
    assert apply(without("how-common", withdrawn=False)) == []
    assert snapshot() == before and not is_shown()

    # Even a change by hand does not show it.
    with server.connect() as connection:
        for table in ["passages", "passage_sources"]:
            connection.execute(
                f"UPDATE ovica_content.{table} SET retired_at = NULL"
            )
    assert not is_shown()

    # Both permissions are needed.
    with pytest.raises(RefusedChange, match=f"--restore {name}"):
        apply(read_content(), undo=[name])
    assert not is_shown()
    changes = apply(read_content(), undo=[name], restore=[name])
    assert "undo withdrawal of" in {change.action for change in changes}
    assert is_shown() and repository.passages() == memory.passages()

    # It can be withdrawn again, and the row was never removed.
    apply(without("how-common"))
    with pytest.raises(RefusedChange, match="withdrawn permanently"):
        apply(read_content(), restore=[name])


def test_undoing_a_withdrawal_does_not_show_anything_by_itself(
    apply, migrated
):
    apply(read_content())
    apply(without("how-common"))
    name = "passages/how-common"
    # The file still withdraws it.
    with pytest.raises(RefusedChange, match="still withdraws it"):
        apply(without("how-common"), undo=[name])
    [change] = apply(without("how-common", withdrawn=False), undo=[name])
    assert (change.action, change.key) == ("undo withdrawal of", (name,))
    assert apply(read_content()) != [change]
    shown = {p.id for p in PostgresRepository(migrated).passages()}
    assert "how-common" not in shown


@pytest.mark.parametrize(
    "name",
    [
        "passages/how-comon",
        "articles/how-common",  # A passage, not an article.
        "sources/none",
    ],
)
@pytest.mark.parametrize("loaded", [True, False])
def test_unknown_withdrawn_ids_are_refused(
    apply, plan, snapshot, name, loaded
):
    if loaded:
        apply(read_content())
    before = snapshot()

    def mark(raw):
        raw["withdrawn"] = [name]

    assert any(name in p for p in plan(edited(mark)).problems)
    with pytest.raises(RefusedChange, match="never had"):
        apply(edited(mark))
    assert snapshot() == before


@pytest.mark.parametrize("kind", ["articles", "sources"])
def test_articles_and_sources_can_be_withdrawn_permanently(
    apply, migrated, kind
):
    apply(read_content())

    def change(raw):
        if kind == "articles":
            raw["articles"].pop()
            raw["withdrawn"] = ["articles/long-term-health"]
        else:
            drop_nhs(raw)
            raw["sources"] = [s for s in raw["sources"] if s["id"] != "nhs-pmos"]
            raw["withdrawn"] = ["sources/nhs-pmos"]

    sources = [] if kind == "articles" else ["passages/pcos-and-pmos-names"]
    apply(edited(change), sources=sources)
    with pytest.raises(RefusedChange, match=f"{kind}/.* was withdrawn"):
        apply(read_content())


# Withdrawn IDs in a new database.

UNKNOWN = ["articles/old-article", "passages/how-common", "sources/old-source"]


@pytest.fixture
def registry(server):
    """Every withdrawal, with PostgreSQL's mark of who last wrote it."""

    def read():
        with server.connect() as connection:
            return connection.execute(
                "SELECT xmin::text, * FROM ovica_content.withdrawals ORDER BY 2"
            ).fetchall()

    return read


def new_file(names=UNKNOWN):
    """A file without "how-common", which withdraws IDs."""

    def change(raw):
        raw["articles"][0]["passages"].pop()
        raw["withdrawn"] = list(names)

    return edited(change)


def refused(plan, apply, snapshot, registry, content, match, **choices):
    before = snapshot(), registry()
    assert any(match in p for p in plan(content, **choices).problems)
    with pytest.raises(RefusedChange, match=match):
        apply(content, **choices)
    assert (snapshot(), registry()) == before


def test_a_new_database_can_register_withdrawn_ids(
    apply, plan, snapshot, registry, migrated, memory
):
    planned = plan(new_file(), initialize=True)
    assert planned.problems == [] and registry() == []
    assert planned.lines[0].startswith("Register 3 permanently withdrawn IDs")
    assert planned.lines[1:4] == [f"  {name}" for name in UNKNOWN]

    seen = []
    apply(new_file(), seen.append, initialize=True)
    assert (seen[0].exact, seen[0].lines) == (planned.exact, planned.lines)
    assert [row[1] for row in registry()] == UNKNOWN
    assert all(row[3] is None for row in registry())
    shown = {p.id for p in PostgresRepository(migrated).passages()}
    assert shown == {p.id for p in memory.passages()} - {"how-common"}

    # The next loads need no option, and write nothing.
    before = snapshot(), registry()
    assert apply(new_file()) == []
    assert (snapshot(), registry()) == before


def test_a_new_database_still_refuses_unknown_ids_without_the_option(
    apply, plan, snapshot, registry
):
    refused(plan, apply, snapshot, registry, new_file(), "never had")


@pytest.mark.parametrize("table", [*TABLES, "withdrawals", "undone"])
def test_registering_is_refused_if_the_database_has_any_row(
    apply, plan, snapshot, registry, server, table
):
    """One row is enough, even one that readers cannot see."""
    source = (
        "INSERT INTO ovica_content.sources VALUES ('s', 'p', 't',"
        " 'https://example.com', 'PCOS', 'd', now(), NULL, now())"
    )
    article = (
        "INSERT INTO ovica_content.articles (slug, title, summary, written_on,"
        " position, retired_at) VALUES ('a', 't', 's', now(), 0, now())"
    )
    passage = (
        "INSERT INTO ovica_content.passages (id, article_slug, heading, text,"
        " position, retired_at) VALUES ('p', 'a', 'h', 't', 0, now())"
    )
    link = (
        "INSERT INTO ovica_content.passage_sources (passage_id, source_id,"
        " section, position, retired_at) VALUES ('p', 's', 'x', 0, now())"
    )
    statements = {
        "sources": [source],
        "articles": [article],
        "passages": [article, passage],
        "passage_sources": [source, article, passage, link],
        "withdrawals": [
            "INSERT INTO ovica_content.withdrawals VALUES ('passages/x', now())"
        ],
        "undone": [
            "INSERT INTO ovica_content.withdrawals"
            " VALUES ('passages/x', now(), now())"
        ],
    }[table]
    with server.connect() as connection:
        for statement in statements:
            connection.execute(statement)
    name = "withdrawals" if table == "undone" else table
    content = new_file()
    refused(
        plan, apply, snapshot, registry, content, "new, empty", initialize=True
    )
    planned = plan(content, initialize=True)
    [problem] = [p for p in planned.problems if "already has rows" in p]
    assert name in problem
    # The unknown IDs are still refused too, and no line promises otherwise.
    assert sum("never had" in p for p in planned.problems) == 3
    assert not any(line.startswith("Register") for line in planned.lines)


def test_registering_cannot_add_to_or_replace_the_registry(
    apply, plan, snapshot, registry
):
    apply(new_file(), initialize=True)
    for names in [UNKNOWN, ["passages/other"], [*UNKNOWN, "passages/other"]]:
        refused(
            plan,
            apply,
            snapshot,
            registry,
            new_file(names),
            "already has rows",
            initialize=True,
        )
    # Without the option, a new unknown ID is refused as before.
    refused(
        plan,
        apply,
        snapshot,
        registry,
        new_file([*UNKNOWN, "passages/other"]),
        "never had",
    )


def test_registering_needs_a_list(apply, plan, snapshot, registry):
    refused(
        plan,
        apply,
        snapshot,
        registry,
        read_content(),
        "no withdrawn IDs",
        initialize=True,
    )


@pytest.mark.parametrize(
    "name",
    [
        "",
        "how-common",
        "passages/",
        "passages/How-Common",
        "passages/how common",
        "passages/how-common\n",
        "passages/a/b",
        "passage_sources/how-common",
        "withdrawals/how-common",
        "passages/x'; DROP TABLE ovica_content.withdrawals; --",
    ],
)
def test_malformed_withdrawn_ids_are_refused(name):
    with pytest.raises(ValueError, match="withdrawn"):
        new_file([name])


@pytest.mark.parametrize(
    "name", ["sources/nhs-pmos", "articles/symptoms", "passages/what-is-pcos"]
)
def test_an_id_cannot_be_registered_and_used(
    apply, plan, snapshot, registry, name
):
    with pytest.raises(ValueError, match="Withdrawn IDs are in use"):
        new_file([name])
    # The loader refuses it too, if the check of the file is ever missed.
    content = read_content().model_copy(update={"withdrawn": [name]})
    refused(
        plan,
        apply,
        snapshot,
        registry,
        content,
        f"{name} was withdrawn permanently",
        initialize=True,
    )


def test_older_files_cannot_bring_back_a_registered_id(
    apply, plan, snapshot, registry, migrated
):
    name = "passages/how-common"
    apply(new_file(), initialize=True)
    before = registry()

    def is_shown():
        passages = PostgresRepository(migrated).passages()
        return "how-common" in {p.id for p in passages}

    # An older file that uses the ID, and has no list.
    for choices in [{}, {"restore": [name]}, {"many_retired": True}]:
        refused(
            plan,
            apply,
            snapshot,
            registry,
            read_content(),
            "withdrawn permanently",
            **choices,
        )
    # An older file that has no list, but does not use the ID.
    assert apply(without("how-common", withdrawn=False)) == []
    assert registry() == before

    # Undoing alone is not enough, in one load or in two.
    needed = f"--restore {name}"
    refused(
        plan, apply, snapshot, registry, read_content(), needed, undo=[name]
    )
    apply(without("how-common", withdrawn=False), undo=[name])
    refused(plan, apply, snapshot, registry, read_content(), needed)
    assert not is_shown()
    apply(read_content(), restore=[name])
    assert is_shown() and len(registry()) == 3  # No row was removed.


@pytest.mark.parametrize("kind", ["articles", "sources"])
def test_registered_articles_and_sources_need_both_permissions(
    apply, plan, snapshot, registry, kind
):
    name = {"articles": "articles/new", "sources": "sources/new"}[kind]
    apply(new_file([name]), initialize=True)

    def use(raw):
        raw["articles"][0]["passages"].pop()
        if kind == "articles":
            passage = {**raw["articles"][0]["passages"][0], "id": "new-text"}
            raw["articles"].append(
                {**raw["articles"][0], "slug": "new", "passages": [passage]}
            )
        else:
            raw["sources"].append({**raw["sources"][0], "id": "new"})

    content = edited(use)
    refused(
        plan, apply, snapshot, registry, content, "withdrawn permanently"
    )
    refused(
        plan,
        apply,
        snapshot,
        registry,
        content,
        f"--restore {name}",
        undo=[name],
    )
    assert apply(content, undo=[name], restore=[name])


def test_a_failed_registration_saves_nothing(
    apply, snapshot, registry, monkeypatch
):
    write = loader._write

    def lose_one(connection, change):
        if change.key != ("sources/old-source",):
            write(connection, change)

    monkeypatch.setattr(loader, "_write", lose_one)
    with pytest.raises(RefusedChange, match="not exactly as planned"):
        apply(new_file(), initialize=True)
    assert registry() == [] and not any(snapshot().values())


def test_registrations_at_the_same_moment_register_once(apply, registry):
    start = threading.Barrier(4)
    results = []

    def run(number):
        start.wait()
        try:
            names = [*UNKNOWN, f"passages/from-{number}"]
            results.append(len(apply(new_file(names), initialize=True)))
        except RefusedChange:
            results.append(0)

    threads = [threading.Thread(target=run, args=(n,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(map(bool, results)) == [False, False, False, True]
    assert len(registry()) == 4


# The preview is complete, and the load does exactly what it says.


def test_the_plan_shows_the_text_of_everything_new(plan):
    shown = "\n".join(plan(read_content()).lines)
    for article in read_content().articles:
        assert f"  {article.slug}\n    title: {article.title}\n" in shown
        assert f"summary: {article.summary}" in shown
        assert f"  newly shown: articles/{article.slug}" in shown
        for passage in article.passages:
            assert f"  {passage.id}\n" in shown
            assert f"heading: {passage.heading}" in shown
            assert f"text: {passage.text}" in shown
            assert f"  newly shown: passages/{passage.id}" in shown
            for reference in passage.references:
                assert (
                    f"{passage.id} / {reference.source_id} / "
                    f"{reference.section}" in shown
                )
    for source in read_content().sources:
        assert f"url: {source.url}" in shown


def test_the_plan_shows_retired_and_restored_rows(apply, plan, server):
    apply(read_content())
    lines = plan(without("how-common", withdrawn=False)).lines
    assert "retire 1 in passages" in lines
    assert "    heading: How common is it?" in lines
    withdraw(server, "passages", "id", "how-common")
    lines = plan(read_content(), restore=["passages/how-common"]).lines
    assert "restore 1 in passages" in lines
    assert any(line.startswith("    text: The World Health") for line in lines)
    assert "  shown again: passages/how-common" in lines


def test_text_cannot_change_how_the_plan_looks(apply, plan):
    apply(read_content())

    def edit(raw):
        raw["articles"][0]["passages"][0]["text"] = "a\x1b[2J\nTarget: b\u202e"

    lines = plan(edited(edit)).lines
    assert "    text, new: a\\x1b[2J\\nTarget: b\\u202e" in lines
    assert all(line.isprintable() for line in lines)


def test_ids_from_the_database_cannot_change_how_the_plan_looks(
    apply, plan, server
):
    """A row that was added by hand can have any ID."""
    apply(read_content())
    with server.connect() as connection:
        connection.execute(
            "INSERT INTO ovica_content.articles VALUES"
            " (%s, 'T', 'S', '2026-01-01', 99)",
            ("a\x1b[2Jb",),
        )
        connection.execute(
            "INSERT INTO ovica_content.passages VALUES (%s, %s, 'H', 'T', 99)",
            ("p\x1b[2Jq", "a\x1b[2Jb"),
        )
        connection.execute(
            "INSERT INTO ovica_content.passage_sources"
            " VALUES (%s, 'who-pcos', 'S', 0)",
            ("p\x1b[2Jq",),
        )
    planned = plan(read_content(), restore=["passages/x\x1b[2J"])
    assert "  no longer shown: passages/p\\x1b[2Jq" in planned.lines
    assert planned.problems
    for line in planned.lines + planned.problems:
        assert line.isprintable()


@pytest.mark.parametrize("seed", range(8))
def test_the_prediction_matches_the_database(
    apply, plan, server, migrated, seed
):
    """Withdraws rows by hand at random, then loads a changed file.

    The loader itself compares every row and the visible passages with the
    plan. This also compares them with what the preview said.
    """
    chance = random.Random(seed)
    apply(read_content())
    with server.connect() as connection:
        for table in TABLES:
            rows = connection.execute(
                f"SELECT ctid FROM ovica_content.{table} ORDER BY ctid"
            ).fetchall()
            for (row,) in chance.sample(rows, max(1, len(rows) // 5)):
                connection.execute(
                    f"UPDATE ovica_content.{table} SET retired_at = now()"
                    " WHERE ctid = %s",
                    (row,),
                )

    def change(raw):
        drop_nhs(raw)
        moved_passage(raw)
        raw["articles"][chance.randrange(6)]["title"] = "New"
        gone = chance.choice(raw["articles"][2]["passages"])
        raw["articles"][2]["passages"].remove(gone)

    content = edited(change)
    choices = {
        "restore": set(),
        "same_meaning": set(),
        "sources": set(),
        "many_retired": True,
    }
    # Follows the plan's own instructions until nothing is missing.
    while problems := plan(content, **choices).problems:
        for problem in problems:
            for option, key in [
                ("--restore ", "restore"),
                ("--same-meaning ", "same_meaning"),
                ("--sources-checked ", "sources"),
            ]:
                if option in problem:
                    name = problem.split(option)[1].split()[0].rstrip(".")
                    assert name not in choices[key]
                    choices[key].add(name)

    repository = PostgresRepository(migrated)
    before = {p.id for p in repository.passages()}
    planned = plan(content, **choices)
    seen = []
    apply(content, lambda real: seen.append(real), **choices)
    assert seen[0].exact == planned.exact and seen[0].lines == planned.lines
    after = {p.id for p in repository.passages()}
    stated = {
        line.split("passages/")[1]: line.split(":")[0].strip()
        for line in planned.lines
        if "shown" in line and ": passages/" in line
    }
    assert {i for i, s in stated.items() if s == "shown again"} == after - before
    assert {i for i, s in stated.items() if s == "no longer shown"} == (
        before - after
    )
    assert plan(content).changes == []


@pytest.mark.parametrize(
    "interference",
    [
        # Changes a row that the plan does not mention.
        "UPDATE ovica_content.articles SET summary = 'x'"
        " WHERE slug = 'symptoms'",
        # Changes a row that the plan does mention.
        "UPDATE ovica_content.passages SET text = 'x'"
        " WHERE id = 'what-is-pcos'",
        "UPDATE ovica_content.sources SET retired_at = now()",
    ],
)
def test_a_result_that_differs_from_the_plan_is_undone(
    apply, snapshot, monkeypatch, interference
):
    apply(read_content())
    before = snapshot()
    write = loader._write

    def write_more(connection, change):
        write(connection, change)
        connection.execute(interference)

    monkeypatch.setattr(loader, "_write", write_more)
    with pytest.raises(RefusedChange, match="not exactly as planned"):
        apply(edited(new_text), same_meaning=["passages/what-is-pcos"])
    assert snapshot() == before
