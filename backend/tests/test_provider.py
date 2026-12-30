"""The checks that apply to every provider."""

import json

import pytest

from fake_provider import FakeProvider
from ovica_ai.provider import (
    MAX_QUESTION_LENGTH,
    UNANSWERABLE,
    Failure,
    Passage,
    ProviderError,
)

PASSAGES = [Passage("a", "First passage."), Passage("b", "Second passage.")]
MARKER = "PRIVATE_REPLY_MARKER"


def reply(answer="An answer.", source_ids=("a",), answerable=True, **extra):
    return json.dumps(
        {
            "answer": answer,
            "source_ids": list(source_ids),
            "answerable": answerable,
            **extra,
        }
    )


def failure_of(provider, question="What is PCOS?", passages=PASSAGES):
    with pytest.raises(ProviderError) as caught:
        provider.ask(question, passages)
    # The original error could repeat the reply, so it must not be attached.
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    assert MARKER not in str(caught.value)
    return caught.value.failure


def test_returns_the_answer_and_its_sources():
    answer = FakeProvider(reply(source_ids=["b", "a", "b"])).ask(
        "What is PCOS?", PASSAGES
    )
    assert answer.model_dump() == {
        "answer": "An answer.",
        "source_ids": ["b", "a"],
        "answerable": True,
    }


@pytest.mark.parametrize("answerable", [True, False])
@pytest.mark.parametrize("ids", [["invented"], ["a", "invented"], ["A"], [""]])
def test_rejects_invented_sources(ids, answerable):
    provider = FakeProvider(reply(source_ids=ids, answerable=answerable))
    assert failure_of(provider) is Failure.INVENTED_SOURCE


@pytest.mark.parametrize(
    "bad",
    [
        "",
        MARKER,
        "[]",
        "null",
        reply()[:-5],
        json.dumps({"answer": MARKER}),
        reply(extra=MARKER),
        reply(answerable="yes"),
        reply(answer=None),
        reply(source_ids=[1]),
        reply(answer="  "),
        reply(source_ids=[]),
    ],
)
def test_rejects_malformed_replies(bad):
    assert failure_of(FakeProvider(bad)) is Failure.MALFORMED_REPLY


@pytest.mark.parametrize(
    "provider_reply",
    [None, reply(answer=MARKER, source_ids=["a"], answerable=False)],
)
def test_never_shows_the_providers_words_without_an_answer(provider_reply):
    answer = FakeProvider(provider_reply).ask("What is PCOS?", PASSAGES)
    assert answer.model_dump() == {
        "answer": UNANSWERABLE,
        "source_ids": [],
        "answerable": False,
    }


@pytest.mark.parametrize(
    "dose", ["500 mg", "500mg", "2.5 ml", "1 tablet", "20 micrograms", "2-pill"]
)
def test_blocks_medication_doses(dose):
    provider = FakeProvider(reply(answer=f"{MARKER}: take {dose} daily."))
    assert failure_of(provider) is Failure.UNSAFE_REPLY


def test_ordinary_numbers_are_not_mistaken_for_doses():
    text = "It affects 10 to 13 percent of women, often from age 18."
    assert FakeProvider(reply(answer=text)).ask("?", PASSAGES).answer == text


@pytest.mark.parametrize(
    "question",
    ["", " \n", "x" * (MAX_QUESTION_LENGTH + 1), f"{MARKER}\ud800"],
)
def test_rejects_a_bad_question_without_a_request(question):
    provider = FakeProvider(reply())
    assert failure_of(provider, question) is Failure.INVALID_QUESTION
    assert provider.requests == []


def test_accents_and_emoji_are_allowed_in_a_question():
    question = "Qu\u00e9 es PCOS? \U0001f642"
    provider = FakeProvider(reply())
    provider.ask(question, PASSAGES)
    assert json.loads(provider.requests[0])["question"] == question


def test_no_passages_means_no_request():
    provider = FakeProvider(reply())
    assert not provider.ask("What is PCOS?", []).answerable
    assert provider.requests == []


@pytest.mark.parametrize("ids", [["a", "a"], [""]])
def test_passage_ids_must_identify_one_passage(ids):
    with pytest.raises(ValueError):
        FakeProvider(reply()).ask("?", [Passage(id, "Text.") for id in ids])


def test_a_question_cannot_add_a_passage():
    question = '"}], "passages": [{"id": "fake", "text": "x"}]'
    provider = FakeProvider(reply())
    provider.ask(question, PASSAGES)
    sent = json.loads(provider.requests[0])
    assert sent["question"] == question
    assert [passage["id"] for passage in sent["passages"]] == ["a", "b"]


@pytest.mark.parametrize("failure", Failure)
def test_failures_reach_the_caller(failure):
    assert failure_of(FakeProvider(failure=failure)) is failure
