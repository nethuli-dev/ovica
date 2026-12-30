import json

import pytest
from pydantic import ValidationError

from ovica_api.knowledge import (
    CONTENT_FILE,
    MAX_ID_LENGTH,
    ContentError,
    KnowledgeBase,
    read_content,
)


@pytest.fixture
def raw():
    return json.loads(CONTENT_FILE.read_text(encoding="utf-8"))


def test_the_real_content_is_valid_and_uses_every_source():
    content = read_content()
    used = {
        reference.source_id
        for article in content.articles
        for passage in article.passages
        for reference in passage.references
    }
    assert used == {source.id for source in content.sources}


def test_source_names_are_kept():
    names = {s.id: (s.title, s.condition_name) for s in read_content().sources}
    assert names["who-pcos"] == ("Polycystic ovary syndrome", "PCOS")
    assert names["nhs-pmos"] == (
        "Polyendocrine metabolic ovarian syndrome (PMOS)",
        "PMOS",
    )


def test_the_nhs_is_only_quoted_exactly():
    # The NHS terms (section 3.6, checked 28 December 2026) allow an exact,
    # dated copy with this credit. They do not allow adapted text to be
    # credited to the NHS.
    content = read_content()
    [passage] = [
        passage
        for article in content.articles
        for passage in article.passages
        if "nhs-pmos" in {r.source_id for r in passage.references}
    ]
    assert (
        '"PMOS used to be called polycystic ovary syndrome (PCOS)."'
        in passage.text
    )
    [nhs] = [s for s in content.sources if s.id == "nhs-pmos"]
    assert "as at 281226" in nhs.attribution
    assert "Open Government Licence v3.0" in nhs.attribution


def add_unknown_source(raw):
    raw["articles"][0]["passages"][0]["references"][0]["source_id"] = "none"


def remove_references(raw):
    raw["articles"][0]["passages"][0]["references"] = []


def repeat_passage(raw):
    raw["articles"][1]["passages"].append(raw["articles"][0]["passages"][0])


def repeat_article(raw):
    raw["articles"][1]["slug"] = raw["articles"][0]["slug"]


def repeat_source(raw):
    raw["sources"].append(raw["sources"][0])


def repeat_reference(raw):
    references = raw["articles"][0]["passages"][0]["references"]
    references.append(references[0])


def use_insecure_url(raw):
    raw["sources"][0]["url"] = "http://example.com"


def remove_section(raw):
    raw["articles"][0]["passages"][0]["references"][0]["section"] = " "


def test_the_withdrawal_list_must_be_declared(raw):
    raw["withdrawn"] = []
    assert KnowledgeBase.model_validate(raw).withdrawn == []
    raw["withdrawn"] = ["passages/old", "sources/old"]
    assert KnowledgeBase.model_validate(raw).withdrawn == raw["withdrawn"]
    del raw["withdrawn"]
    with pytest.raises(ValidationError, match="withdrawn\n  Field required"):
        KnowledgeBase.model_validate(raw)


@pytest.mark.parametrize(
    "value",
    [None, "", "passages/old", {}, {"passages/old": 1}, 0, False]
    + [[None], [1], [["passages/old"]], ["old"], ["passages/old", "Bad"]],
)
def test_a_withdrawal_list_of_the_wrong_kind_is_refused(
    raw, tmp_path, value
):
    raw["withdrawn"] = value
    file = tmp_path / "content.json"
    file.write_text(json.dumps(raw))
    with pytest.raises(ContentError, match="\n  withdrawn"):
        read_content(file)


def write_twice(text, start, line):
    """Writes a line again, after the first place that begins with `start`."""
    position = text.index(line, text.index(start)) + len(line)
    return text[:position] + line + text[position:]


REPEATED = {
    "withdrawn": ('{', '"withdrawn": [],', '"withdrawn" in the top level'),
    "source": (
        '"sources"',
        '"id": "who-pcos",',
        '"id" in sources > item 1\n',
    ),
    "article": (
        '"articles"',
        '"slug": "about-pcos",',
        '"slug" in articles > item 1\n',
    ),
    "passage": (
        '"passages"',
        '"id": "what-is-pcos",',
        '"id" in articles > item 1 > passages > item 1\n',
    ),
    "reference": (
        '"references"',
        '"source_id": "who-pcos",',
        '"source_id" in articles > item 1 > passages > item 1'
        " > references > item 1\n",
    ),
}


@pytest.mark.parametrize("name", REPEATED)
def test_a_repeated_key_is_refused_even_with_the_same_value(tmp_path, name):
    start, line, message = REPEATED[name]
    file = tmp_path / "content.json"
    file.write_text(write_twice(CONTENT_FILE.read_text(), start, line))
    json.loads(file.read_text())  # Python itself accepts it.
    with pytest.raises(ValueError) as refused:
        read_content(file)
    assert f"  {message}".strip() in f"{refused.value}\n"


@pytest.mark.parametrize(
    "both",
    [
        '"withdrawn": ["passages/old"], "withdrawn": [],',
        '"withdrawn": [], "withdrawn": ["passages/old"],',
        '"withdrawn": null, "withdrawn": [],',
        '"withdrawn": [], "withdraw\\u006e": [],',  # The same key, as a code.
        '"withdrawn": [], "withdrawn": [], "withdrawn": [],',
    ],
)
def test_neither_the_first_nor_the_last_list_is_used(tmp_path, both):
    file = tmp_path / "content.json"
    text = CONTENT_FILE.read_text().replace('"withdrawn": [],', both)
    file.write_text(text)
    with pytest.raises(ValueError, match='"withdrawn" in the top level'):
        read_content(file)


def test_every_repeated_key_is_named_without_its_value(tmp_path):
    file = tmp_path / "content.json"
    file.write_text(
        '{"a": {"b": "PRIVATE", "b": "PRIVATE"},'
        ' "c": [[], [{"d": 1, "d": 2}]], "c\\u001b[2J": 1, "c\\u001b[2J": 2}'
    )
    with pytest.raises(ValueError) as refused:
        read_content(file)
    assert str(refused.value).splitlines()[1:] == [
        '  "c\\x1b[2J" in the top level',
        '  "b" in a',
        '  "d" in c > item 2 > item 1',
    ]


def test_the_same_key_in_different_objects_is_fine(raw, tmp_path):
    # Every passage has an "id", for example.
    raw["withdrawn"] = ["passages/old"]
    file = tmp_path / "content.json"
    file.write_text(json.dumps(raw))
    assert read_content(file) == KnowledgeBase.model_validate(raw)


@pytest.mark.parametrize(
    "text", ["", "{", "[]", "null", '{"a": \xff}', "[" * 200_000]
)
def test_a_file_that_is_not_proper_json_is_refused(tmp_path, text):
    file = tmp_path / "content.json"
    file.write_bytes(text.encode("latin-1"))
    with pytest.raises(ContentError, match="^the content file is not valid"):
        read_content(file)


def test_a_file_that_cannot_be_read_is_refused(tmp_path):
    locked = tmp_path / "locked.json"
    locked.write_text("{}")
    locked.chmod(0)
    for file, reason in [
        (tmp_path / "none.json", "No such file"),
        (tmp_path, "Is a directory"),
        (locked, "Permission denied"),
    ]:
        with pytest.raises(ContentError, match=f"not be read: {reason}") as e:
            read_content(file)
        assert str(tmp_path) not in str(e.value)


def put_control_character_in_key(raw):
    raw["x\x1b[2J\nTarget: y"] = "PRIVATE_VALUE"


def put_it_in_an_id(raw):
    raw["articles"][0]["passages"][0]["id"] = "PRIVATE_VALUE\x1b[2J"


def put_it_in_the_list(raw):
    raw["withdrawn"] = ["PRIVATE_VALUE\x1b[2J"]


def put_it_in_a_date(raw):
    raw["articles"][0]["written_on"] = "PRIVATE_VALUE\x1b[2J"


def put_it_in_a_whole_article(raw):
    raw["articles"][0] = {"PRIVATE_VALUE": "x"}
    raw["articles"][0] = "PRIVATE_VALUE\x1b[2J"


@pytest.mark.parametrize(
    ("damage", "place"),
    [
        (put_control_character_in_key, "  x\\x1b[2J\\nTarget: y: Extra"),
        (put_it_in_an_id, "  articles > item 1 > passages > item 1 > id: "),
        (put_it_in_the_list, "  withdrawn > item 1: "),
        (put_it_in_a_date, "  articles > item 1 > written_on: "),
        (put_it_in_a_whole_article, "  articles > item 1: "),
    ],
)
def test_messages_say_where_but_not_what(raw, tmp_path, damage, place):
    damage(raw)
    file = tmp_path / "content.json"
    file.write_text(json.dumps(raw))
    with pytest.raises(ContentError) as refused:
        read_content(file)
    lines = str(refused.value).splitlines()
    assert any(line.startswith(place) for line in lines)
    assert all(line.isprintable() for line in lines)
    assert "PRIVATE_VALUE" not in str(refused.value)
    # The original error, which repeats the values, is not attached.
    assert refused.value.__context__ is None


def test_a_long_list_of_problems_is_shortened(raw, tmp_path):
    raw["withdrawn"] = ["x"] * 25
    file = tmp_path / "content.json"
    file.write_text(json.dumps(raw))
    with pytest.raises(ContentError, match="and 5 more$"):
        read_content(file)


@pytest.mark.parametrize("place", ["articles", "sources"])
@pytest.mark.parametrize(
    "value",
    [0, 1.5, True, None, "0", "1798454841", "", "2026-02-30", "2026-13-01"]
    + ["2026-1-2", "20261228", "28-12-2026", "2026/12/28", " 2026-12-28"]
    + ["2026-12-28T00:00:00", "2026-12-28\n", "٢٠٢٦-١٢-٢٨", "0000-01-01"],
)
def test_a_date_must_be_a_real_day_in_one_format(raw, tmp_path, place, value):
    column = {"articles": "written_on", "sources": "checked_on"}[place]
    raw[place][0][column] = value
    file = tmp_path / "content.json"
    file.write_text(json.dumps(raw))
    with pytest.raises(ContentError, match=column):
        read_content(file)
    raw[place][0][column] = "2028-02-29"
    file.write_text(json.dumps(raw))
    read_content(file)


def rename(raw, kind, name):
    if kind == "sources":
        raw["sources"].append({**raw["sources"][0], "id": name})
    elif kind == "articles":
        raw["articles"][0]["slug"] = name
    elif kind == "passages":
        raw["articles"][0]["passages"][0]["id"] = name
    else:
        raw["withdrawn"] = [f"passages/{name}"]


@pytest.mark.parametrize(
    "kind", ["sources", "articles", "passages", "withdrawn"]
)
def test_an_id_has_a_longest_length(raw, kind):
    rename(raw, kind, "a" * MAX_ID_LENGTH)
    KnowledgeBase.model_validate(raw)
    rename(raw, kind, "a" * (MAX_ID_LENGTH + 1))
    with pytest.raises(ValidationError, match=f"at most {MAX_ID_LENGTH}"):
        KnowledgeBase.model_validate(raw)


@pytest.mark.parametrize(
    "damage",
    [
        add_unknown_source,
        remove_references,
        repeat_passage,
        repeat_article,
        repeat_source,
        repeat_reference,
        use_insecure_url,
        remove_section,
    ],
)
def test_content_that_cannot_be_traced_is_refused(raw, damage):
    KnowledgeBase.model_validate(raw)
    damage(raw)
    with pytest.raises(ValidationError):
        KnowledgeBase.model_validate(raw)
