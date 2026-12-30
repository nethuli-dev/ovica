import random

import pytest

from ovica_api.retrieval import MAX_RESULTS, find_passages


@pytest.fixture
def ids(memory):
    passages = memory.passages()
    return lambda question: [p.id for p in find_passages(question, passages)]


@pytest.mark.parametrize(
    ("question", "best"),
    [
        ("What is PCOS?", "what-is-pcos"),
        ("What is PMOS?", "what-is-pcos"),
        ("Why was PCOS renamed to PMOS?", "pcos-and-pmos-names"),
        ("How common is it?", "how-common"),
        ("My periods are irregular", "period-changes"),
        ("Does PCOS cause hair loss?", "skin-and-hair"),
        ("Why do I have so many pimples?", "skin-and-hair"),
        ("Does it go away after menopause?", "after-menopause"),
        ("What causes PMOS?", "cause-unknown"),
        ("Does my mother having it matter?", "family-history"),
        ("What is insulin resistance?", "androgens-and-insulin"),
        ("How do doctors test for it?", "how-diagnosed"),
        ("Do I need to have cysts?", "cysts-not-required"),
        ("Can I get pregnant if I have PCOS?", "fertility"),
        ("Is PCOS linked to heart disease?", "linked-conditions"),
        ("Does it affect mood and anxiety?", "emotional-wellbeing"),
        ("Is there a cure?", "managing-pcos"),
        ("What should I eat?", "everyday-habits"),
    ],
)
def test_the_best_passage_comes_first(ids, question, best):
    found = ids(question)
    assert found[0] == best
    assert len(found) <= MAX_RESULTS


@pytest.mark.parametrize(
    "name",
    [
        "PMOS",
        "pcos",
        "Polycystic Ovary Syndrome",
        "poly-cystic ovarian syndrome",
        "Polyendocrine Metabolic Ovarian Syndrome",
        "polyendocrine metabolic ovary syndrome",
    ],
)
@pytest.mark.parametrize("question", ["What is {}?", "How common is {}?"])
def test_every_name_finds_the_same_passages(ids, question, name):
    found = ids(question.format(name))
    assert found and found == ids(question.format("PCOS"))


@pytest.mark.parametrize("question", ["What is PCOS?", "What is PMOS?"])
def test_both_names_explain_the_name_change(ids, question):
    assert "pcos-and-pmos-names" in ids(question)


@pytest.mark.parametrize(
    "question",
    [
        "What is the capital of France?",
        "PCOS capital of France",  # Naming the condition is not enough.
        "How do I treat a broken leg?",
        "How much metformin should I take?",
        "Do I have it?",
        "hello",
        "?!",
        "\U0001f642",
        "\u591a\u56ca\u5375\u5de2",
    ],
)
def test_no_close_match_returns_nothing(ids, question):
    assert ids(question) == []


def test_no_passages():
    assert find_passages("What is PCOS?", []) == []


def test_the_result_does_not_depend_on_word_order_or_repetition(ids):
    words = "irregular periods and insulin resistance with acne".split()
    expected = ids(" ".join(words))
    assert expected
    for seed in range(5):
        shuffled = random.Random(seed).sample(words, len(words))
        assert ids(" ".join(shuffled * 2)) == expected
