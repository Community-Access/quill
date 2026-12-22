"""What a Describe a Folder run is likely to cost, said before it runs (#2283).

A blind person describing three hundred pictures on their own key cannot see a
usage meter going up, so the one question asked before a run
(:func:`quill.core.ai.picture_batch.confirmation_sentence`) gains one honest
line about money -- and only when the money is theirs. The idea comes from Kelly
Ford's Image Description Toolkit (``idt_core/pricing.py``, MIT); this is QUILL's
own table and wording, not a copy.

**Shown only for My own key.** QUILL's free AI, a ChatGPT plan and Copilot are
not billed per picture to the person, so :func:`cost_line` says nothing for
them: a cost line there would be a number that is not true.

**Four honest answers, never a guess dressed as a price:**

* **no charge** -- Ollama on this computer: the model runs here.
* **your plan** -- Ollama Cloud bills by its plan, not per picture.
* **no price known** -- a custom service, or a model the table does not list.
  A model name is never sorted into a "tier" here: that is a guess, and a
  person deciding whether to send 300 pictures deserves to hear "not known".
* **an estimate** -- a listed model: pictures times the tokens one picture
  usually takes (the picture, the prompt and a paragraph back) at the table's
  prices, with the table's date and the words "an estimate".

**Never blocks.** It is arithmetic on a table in memory; nothing is fetched,
and a failure anywhere is an empty line, never a refusal to run.

**Keeping the table.** :data:`PRICES_AS_OF` is the date the prices were last
checked against each company's own price page (:data:`PRICE_SOURCES`). When a
company changes a price or adds a model, change the row and the date together;
``tests/unit/core/ai/test_picture_cost.py`` holds every row to a source and a
plausible range. A model left out is "no price known", which is the safe
failure.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = [
    "IMAGE_TOKENS",
    "OUTPUT_TOKENS",
    "PRICES",
    "PRICES_AS_OF",
    "PRICE_SOURCES",
    "PROMPT_TOKENS",
    "Price",
    "cost_line",
    "estimate_dollars",
    "price_for",
    "with_cost_line",
]

#: When the table was last checked against the companies' own price pages.
PRICES_AS_OF = "2026-12-22"

#: Where each company publishes the prices in :data:`PRICES`.
PRICE_SOURCES: dict[str, str] = {
    "openai": "https://developers.openai.com/api/docs/pricing",
    "gemini": "https://aistudio.google.com/docs/pricing",
    "claude": "https://www.anthropic.com/pricing#api",
}

_OWN_KEY = "own_key"
_OLLAMA = "ollama"
_OLLAMA_CLOUD = "ollama_cloud"
_OPENROUTER = "openrouter"
_CUSTOM = "custom"


@dataclass(frozen=True)
class Price:
    """A model's list price, in US dollars per million tokens."""

    input_per_million: float
    output_per_million: float


#: List prices per million tokens, standard tier, short prompts. Keys are the
#: model ids each company's API uses.
PRICES: dict[str, dict[str, Price]] = {
    # Checked against developers.openai.com/api/docs/pricing on 2026-12-22
    # (standard tier, short context). gpt-4.1-nano is no longer listed there,
    # so it says "no price known" rather than a remembered figure. gpt-5,
    # gpt-5-mini and gpt-5-nano shut down on 2026-12-11 and left the page; a
    # saved choice of one is priced and sent as its named replacement
    # (model_fallback.RETIRED: gpt-6.2-sol, gpt-6.1-terra, gpt-6-luna).
    "openai": {
        "gpt-6.3-astra": Price(8.0, 40.0),
        "gpt-6.2-astra": Price(8.0, 40.0),
        "gpt-6.2-sol": Price(2.0, 10.0),
        "gpt-6.1-sol": Price(2.0, 10.0),
        "gpt-6.1-terra": Price(1.0, 5.0),
        "gpt-6-astra": Price(10.0, 50.0),
        "gpt-6-sol": Price(2.0, 10.0),
        "gpt-6-luna": Price(0.10, 0.50),
        "gpt-5.6-sol": Price(5.0, 30.0),
        "gpt-5.6-terra": Price(2.0, 12.0),
        "gpt-5.6-luna": Price(0.20, 1.20),
        "gpt-5.5": Price(5.0, 30.0),
        "gpt-5.4": Price(2.50, 15.0),
        "gpt-5.4-mini": Price(0.75, 4.50),
        "gpt-5.4-nano": Price(0.20, 1.25),
        "gpt-5.2": Price(1.75, 14.0),
        "gpt-5.1": Price(1.25, 10.0),
        # gpt-4o, gpt-4o-mini, gpt-4.1 and gpt-4.1-mini shut down on 2027-01-14
        # (OpenAI's deprecations page, read 2026-12-15); a saved choice of one
        # is sent as gpt-6-luna (model_fallback.RETIRED), priced above.
    },
    # Checked against aistudio.google.com/docs/pricing on 2026-12-22 (paid
    # tier, text and image input, prompts up to 200k). Gemini 2.5 Pro, 2.5 Flash
    # and the 2.0 models are no longer listed, and 3.6 and 3.8 Flash change price
    # on 2027-01-01, so those say "no price known" rather than a stale figure.
    "gemini": {
        "gemini-3.1-pro-preview": Price(2.0, 12.0),
        "gemini-3-flash-preview": Price(0.50, 3.0),
        "gemini-3.5-flash-lite": Price(0.30, 2.50),
        "gemini-3.1-flash-lite": Price(0.25, 1.50),
        "gemini-2.5-flash-lite": Price(0.10, 0.40),
    },
    # Checked against the Claude API reference's model table on 2026-12-22.
    "claude": {
        "claude-opus-5-6": Price(4.0, 20.0),
        "claude-opus-5-5": Price(4.0, 20.0),
        "claude-opus-5": Price(5.0, 25.0),
        "claude-opus-4-8": Price(5.0, 25.0),
        "claude-opus-4-7": Price(5.0, 25.0),
        "claude-opus-4-6": Price(5.0, 25.0),
        "claude-sonnet-5-6": Price(2.0, 10.0),
        "claude-sonnet-5-5": Price(2.0, 10.0),
        "claude-sonnet-5": Price(2.0, 10.0),
        "claude-sonnet-4-6": Price(3.0, 15.0),
        "claude-haiku-5-5": Price(0.10, 0.50),
        "claude-haiku-4-5": Price(1.0, 5.0),
    },
}

#: About how many input tokens one described picture takes, per company, at
#: the size QUILL sends (``picture_prep`` fits it to about 1,000 pixels a side):
#: OpenAI's tiles, Gemini's 258-token tiles and Anthropic's width times height
#: over 750.
IMAGE_TOKENS: dict[str, int] = {"openai": 800, "gemini": 1_100, "claude": 1_600}

#: The prompt (a style and, if chosen, the photo's details) and the answer.
PROMPT_TOKENS = 150
OUTPUT_TOKENS = 350

#: A dated snapshot id ("gpt-6-luna-2026-09-01", "claude-sonnet-5-20260101") or a
#: "-latest" alias prices as the model it names.
_SUFFIX = re.compile(r"(-\d{4}-\d{2}-\d{2}|-\d{8}|-latest|-\d{3})$")


def _base(model: str) -> str:
    name = model.strip().lower()
    if name.startswith("models/"):
        name = name[len("models/") :]
    return _SUFFIX.sub("", name)


def price_for(model: str, provider: str) -> tuple[str, Price] | None:
    """``(company, price)`` for *model* on *provider*, or None when not listed.

    OpenRouter names a model ``company/model`` and passes on the company's own
    list price, so its rows are the company's. Nothing is guessed from a name.
    """
    name = _base(model)
    if not name:
        return None
    if provider == _OPENROUTER:
        _vendor, _slash, rest = name.partition("/")
        name = _base(rest or name)
        for company, table in PRICES.items():
            found = table.get(name) or table.get(name.replace(".", "-"))
            if found is not None:
                return company, found
        return None
    listed = PRICES.get(provider)
    if listed is None:
        return None
    found = listed.get(name)
    return (provider, found) if found is not None else None


def estimate_dollars(pictures: int, model: str, provider: str) -> float | None:
    """The estimated cost of describing *pictures* pictures, or None when unknown."""
    priced = price_for(model, provider)
    if priced is None:
        return None
    company, price = priced
    tokens_in = IMAGE_TOKENS.get(company, 1_600) + PROMPT_TOKENS
    per_picture = (
        tokens_in * price.input_per_million + OUTPUT_TOKENS * price.output_per_million
    ) / 1_000_000
    return max(0, pictures) * per_picture


def _dollars(amount: float) -> str:
    if amount < 0.01:
        return "less than 1 cent"
    return f"about ${amount:,.2f}"


def _pictures(count: int) -> str:
    return f"{count} picture{'' if count == 1 else 's'}"


def cost_line(connection: str, provider: str, model: str, pictures: int) -> str:
    """One sentence about what *pictures* pictures cost on this route, or "".

    "" for every connection but My own key (QUILL's free AI, a ChatGPT plan and
    Copilot are not billed per picture), and for a run with nothing to send.
    """
    if connection != _OWN_KEY or pictures <= 0:
        return ""
    provider = (provider or "openai").strip().lower()
    model = (model or "").strip()
    from quill.core.ai.model_fallback import successor

    model = successor(provider, model) or model  # what is sent is what is priced
    if provider == _OLLAMA:
        return "Cost: no charge. Ollama runs on this computer."
    if provider == _OLLAMA_CLOUD:
        return "Cost: your plan. Ollama Cloud bills by its plan, not by the picture."
    if provider == _CUSTOM:
        return "Cost: no price known for your own service."
    from quill.core.ai.own_key_providers import ACCOUNT_NAMES, COMPANIES

    who = COMPANIES.get(provider, provider)
    try:
        amount = estimate_dollars(pictures, model, provider)
    except Exception:  # noqa: BLE001 - a cost line never stops a run
        amount = None
    if amount is None:
        named = f" for {model}" if model else ""
        return f"Cost: no price known{named}. {who}'s own price list has it."
    account = ACCOUNT_NAMES.get(provider, who)
    line = (
        f"Estimated cost: {_dollars(amount)} for {_pictures(pictures)} on your {account} "
        f"account with {model}, from QUILL's price list of {PRICES_AS_OF}. "
        "It is an estimate, not a bill."
    )
    if provider == "gemini":
        line += " A key on Google's free tier may not be charged at all."
    return line


def with_cost_line(question: str, line: str) -> str:
    """*question* with *line* put just before its closing question, if any."""
    if not line:
        return question
    head, sep, tail = question.rpartition(". ")
    if sep and tail.endswith("?"):
        return f"{head}. {line} {tail}"
    return f"{line} {question}" if question.endswith("?") else f"{question} {line}"


def question_with_cost(question: str, settings: object, pictures: int) -> str:
    """*question* with the cost line for *settings* (#2283); never raises.

    *settings* carries ``connection``, ``provider`` and ``model``. A cost line
    is never worth stopping a run, so any failure returns *question* unchanged.
    """
    try:
        line = cost_line(
            getattr(settings, "connection", ""),
            getattr(settings, "provider", ""),
            getattr(settings, "model", ""),
            pictures,
        )
        return with_cost_line(question, line)
    except Exception:  # noqa: BLE001 - see the docstring
        return question
