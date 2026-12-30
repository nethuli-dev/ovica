"""Finds the passages that share the most meaningful words with a question.

Plain Python with no database and no AI: the same question and passages always
give the same result. A match means that words are shared. It does not mean
that a passage answers the question, or that it is medically correct.
"""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

from ovica_api.knowledge import Passage

MAX_RESULTS = 3
# A passage must share more than this part of the question's topic words.
_MIN_SHARED = 1 / 3
_HEADING_WEIGHT = 2

# PCOS and PMOS are two names for one condition, so both, and their full
# forms, count as the same word.
_CONDITION = "pcos"
_CONDITION_NAMES = re.compile(
    r"\b(pcos|pmos|poly\s?cystic ovar(y|ian|ies)( syndrome)?"
    r"|polyendocrine metabolic ovar(y|ian) syndrome)\b"
)

_IGNORED = frozenset(
    """
    a about affect affected affects after all also am an and any are as at be because been before but
    by can could did do does doing don dont explain for from get getting give
    go had has have having help her how i if im in into is it its just know
    like make many may me mean might more most much my of on one or other our
    out people person please s she should so some someone t tell than that
    the their them then there these they thing this those to up us very was
    way we were what when where which who why will with woman women would you
    your
    """.split()
)

# Different words for one idea. Only the first word of a line is compared.
_SAME_MEANING = """
period menstrual menstruation menstruate cycle bleeding
fertility infertility infertile fertile conceive conceiving
pregnancy pregnant
hair hairy hirsutism balding baldness bald
acne pimple spot
diagnosis diagnose diagnosed diagnosing test testing tested
treatment treat treated treating medicine medication cure cured manage managed
cause caused causing
symptom sign
risk risky
weight overweight obesity
mood depression depressed depressing anxiety anxious emotional
common prevalence
family genetic inherited hereditary mother sister
diabetes diabetic
cyst cystic
exercise activity active
food eating eat diet
name named called renamed rename
tired tiredness fatigue
ultrasound scan
androgen testosterone
"""
# Phrases that mean something different from their separate words.
_PHRASES = [
    (r"\bhair (loss|thinning)\b", "hair"),
    (r"\b(get|getting|become|becoming) pregnant\b", "fertility"),
]
_MEANING = {
    word: line.split()[0]
    for line in _SAME_MEANING.strip().splitlines()
    for word in line.split()
}


def find_passages(
    question: str, passages: Sequence[Passage], limit: int = MAX_RESULTS
) -> list[Passage]:
    """Returns the best matches first, or an empty list if none is close."""
    asked = _words(question)
    topics = asked - {_CONDITION}
    headings = [_words(passage.heading) for passage in passages]
    bodies = [_words(passage.text) for passage in passages]
    found_in = Counter(w for h, b in zip(headings, bodies) for w in h | b)

    scored = []
    for passage, heading, body in zip(passages, headings, bodies):
        if topics:
            # Almost every passage names the condition, so sharing only that
            # word says nothing about the topic.
            shared = topics & (heading | body)
            if not shared or len(shared) / len(topics) <= _MIN_SHARED:
                continue
        elif not asked & heading:  # Only the condition was named, or nothing.
            continue
        # Rare words count for more than words that many passages use.
        score = sum(
            math.log(1 + len(passages) / found_in[word])
            * (_HEADING_WEIGHT * (word in heading) + (word in body))
            for word in sorted(asked)
            if word in found_in
        )
        scored.append((score, passage))
    # Sorting keeps the article order for equal scores.
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [passage for _, passage in scored[:limit]]


def _words(text: str) -> frozenset[str]:
    # Removes accents and capital letters, and treats "poly-cystic" as
    # "poly cystic".
    plain = unicodedata.normalize("NFKD", text).casefold()
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    plain = re.sub(r"['\u2019]", "", plain)
    plain = re.sub(r"[^a-z0-9]+", " ", plain)
    plain = _CONDITION_NAMES.sub(_CONDITION, plain)
    for pattern, replacement in _PHRASES:
        plain = re.sub(pattern, replacement, plain)
    return frozenset(
        _simplify(word) for word in plain.split() if word not in _IGNORED
    )


def _simplify(word: str) -> str:
    if word not in _MEANING and word != _CONDITION:
        if len(word) > 3 and word[-1] == "s" and word[-2] not in "siu":
            word = word[:-1]  # "symptoms" becomes "symptom".
    return _MEANING.get(word, word)
