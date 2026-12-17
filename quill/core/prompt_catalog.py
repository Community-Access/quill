"""Prompt catalog types and built-in prompt definitions."""

from __future__ import annotations

from dataclasses import dataclass

CATEGORIES: tuple[str, ...] = ("Editing", "Writing", "Structure", "Research", "Custom")
PQP_SCHEMA = "quill.prompt-pack/1"


@dataclass
class Prompt:
    id: str
    name: str
    text: str
    category: str = "Custom"
    is_builtin: bool = False
    enabled: bool = True
    shortcut: str = ""
    source: str = "user"


_GRAMMAR_TEXT = (
    "You are a grammar and style editor. Review the following text and list only the "
    "corrections needed. For each correction, give: the original phrase, the corrected "
    "phrase, and a one-sentence reason. Do not rewrite the whole passage. "
    'If the text is correct, say "No issues found."\n\nText:\n{selection}'
)

BUILTIN_PROMPTS: list[Prompt] = [
    Prompt(
        id="builtin-check-grammar",
        name="Check Grammar",
        text=_GRAMMAR_TEXT,
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-improve-clarity",
        name="Improve Clarity",
        text=(
            "Rewrite the following text to be clearer and easier to read, without changing "
            "its meaning or length significantly:\n\n{selection}"
        ),
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-make-concise",
        name="Make Concise",
        text=(
            "Rewrite the following text to be more concise, removing unnecessary words "
            "while preserving the full meaning:\n\n{selection}"
        ),
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-fix-grammar",
        name="Fix Grammar",
        text=(
            "Correct all grammar, punctuation, and spelling errors in the following text. "
            "Return only the corrected text with no explanation:\n\n{selection}"
        ),
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-active-voice",
        name="Active Voice",
        text=(
            "Rewrite the following text using active voice throughout. "
            "Return only the rewritten text:\n\n{selection}"
        ),
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-formal-tone",
        name="Formal Tone",
        text="Rewrite the following text in a formal, professional tone:\n\n{selection}",
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-conversational-tone",
        name="Conversational Tone",
        text="Rewrite the following text in a friendly, conversational tone:\n\n{selection}",
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-continue-from-here",
        name="Continue from Here",
        text=(
            "Continue writing naturally from the following text, matching its style and "
            "voice. Write about the same length as what is provided:\n\n{selection}"
        ),
        category="Writing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-summarize",
        name="Summarize",
        text="Write a one-paragraph summary of the following text:\n\n{selection}",
        category="Structure",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-bullet-points",
        name="Convert to Bullet Points",
        text=(
            "Convert the following text into a clear, well-organized list of "
            "bullet points:\n\n{selection}"
        ),
        category="Structure",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-define-term",
        name="Define This Term",
        text=(
            "Provide a clear, concise definition of the following term or concept. "
            "Include a brief example if helpful:\n\n{selection}"
        ),
        category="Research",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-counterarguments",
        name="Find Counterarguments",
        text=(
            "List the strongest counterarguments to the following claim or argument:\n\n{selection}"
        ),
        category="Research",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-paraphrase",
        name="Paraphrase",
        text=(
            "Paraphrase the following text: restate it in different words while keeping the "
            "same meaning, tone, and roughly the same length. Return only the paraphrased "
            "text:\n\n{selection}"
        ),
        category="Editing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-generate-faqs",
        name="Generate FAQs",
        text=(
            "Read the following text and write a list of frequently asked questions with "
            "clear, accurate answers based only on the content. Format each as a bold "
            "question followed by its answer:\n\n{selection}"
        ),
        category="Structure",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-step-by-step",
        name="Step-by-Step Instructions",
        text=(
            "Turn the following text into clear, numbered step-by-step instructions. Use one "
            "action per step, in the order they should be done, and keep each step short:"
            "\n\n{selection}"
        ),
        category="Structure",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-speech-draft",
        name="Draft a Speech",
        text=(
            "Write a short spoken speech based on the following notes or text. Use a natural, "
            "spoken rhythm with a clear opening, a few main points, and a closing line. "
            "Return only the speech:\n\n{selection}"
        ),
        category="Writing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-summary-email",
        name="Summary Email",
        text=(
            "Write a brief, professional email that summarizes the following text for a "
            "colleague. Include a short subject line, a one-line greeting, a concise summary "
            "of the key points, and a sign-off:\n\n{selection}"
        ),
        category="Writing",
        is_builtin=True,
        source="builtin",
    ),
    Prompt(
        id="builtin-social-post",
        name="Social Media Post",
        text=(
            "Write a single engaging social media post based on the following text. Keep it "
            "to 280 characters or fewer, in a natural voice, with no hashtags unless they "
            "add real value. Return only the post:\n\n{selection}"
        ),
        category="Writing",
        is_builtin=True,
        source="builtin",
    ),
]
