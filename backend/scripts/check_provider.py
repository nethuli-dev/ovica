"""Makes one real request to the AI provider. It uses a little credit.

    .venv/bin/python scripts/check_provider.py

The question is always the same general one. Do not change it to a question
about a real person.
"""

import sys
import time

from ovica_ai.config import load_settings
from ovica_ai.openai_provider import OpenAIProvider
from ovica_ai.provider import Passage, ProviderError

QUESTION = "What is PCOS, and how common is it?"

# Test text only, in our own words and not reviewed by a clinician. Source:
# World Health Organization, "Polycystic ovary syndrome", 22 January 2026.
# https://www.who.int/news-room/fact-sheets/detail/polycystic-ovary-syndrome
PASSAGES = [
    Passage(
        "what-is-pcos",
        "Polycystic ovary syndrome (PCOS) is a common hormonal condition. It "
        "can cause irregular periods, acne and extra facial or body hair.",
    ),
    Passage(
        "how-common",
        "The World Health Organization estimates that PCOS affects 10 to 13 "
        "percent of women of reproductive age.",
    ),
    Passage(
        "family-history",
        "The cause of PCOS is not known. It is more likely in women who have "
        "a family history of PCOS or type 2 diabetes.",
    ),
]


def main() -> int:
    try:
        settings = load_settings()
        provider = OpenAIProvider(settings)
        print(f"Sending one request to {settings.model}...")
        start = time.monotonic()
        answer = provider.ask(QUESTION, PASSAGES)
        seconds = time.monotonic() - start
    except ProviderError as error:
        status = f", HTTP {error.status}" if error.status else ""
        print(
            f"FAILED ({error.failure.name}{status}): {error}", file=sys.stderr
        )
        return 1

    print(f"Reply received in {seconds:.1f} s and passed the format checks.")
    print(f"Answerable: {answer.answerable}")
    print(f"Sources:    {', '.join(answer.source_ids) or 'none'}")
    print(f"Answer:     {answer.answer}")
    if not answer.answerable:
        print("FAILED: this question should be answerable.", file=sys.stderr)
        return 1
    print(
        "\nSources show which supplied text the AI says it used. They do not "
        "prove that\nthe answer is medically correct."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
