"""AI Prompt Library — named prompts for document editing and research.

Provides :class:`PromptLibrary` backed by atomic JSON storage and a fixed set
of built-in prompts that ship with QUILL. Users can add, edit, enable, and
disable prompts. Built-in prompts are always present; their text and enabled
state can be overridden but they cannot be removed.

Quillins can contribute additional prompts by placing a ``prompts.json`` file
in their directory and calling :meth:`PromptLibrary.load_quillin_prompts`.
Quillin-sourced prompts are held in memory only and are not persisted.

Prompt text may use ``{selection}`` (selected text), ``{document}`` (full
document), and ``{title}`` (document title) as substitution placeholders.

PQL (QUILL Prompt Library) file format — a JSON object::

    {
        "schema": "quill.prompt-pack/1",
        "name": "Pack display name",
        "prompts": [
            {"name": "...", "text": "...", "category": "..."}
        ]
    }
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from quill.core import file_lock
from quill.core.storage import StoreUnreadableError, read_json_strict

CATEGORIES: tuple[str, ...] = ("Editing", "Writing", "Structure", "Research", "Custom")
PQP_SCHEMA = "quill.prompt-pack/1"


@dataclass
class Prompt:
    id: str
    name: str
    text: str
    category: str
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


def validate_prompt_store_data(path: Path, data: dict[str, Any]) -> None:
    """Validate the shared Prompt Library document before a caller rewrites it."""
    prompts = data.get("user_prompts", [])
    overrides = data.get("builtin_overrides", {})
    if (
        not isinstance(prompts, list)
        or any(not isinstance(item, dict) for item in prompts)
        or not isinstance(overrides, dict)
        or any(not isinstance(item, dict) for item in overrides.values())
    ):
        raise StoreUnreadableError(
            f"{path.name} has the wrong JSON shape; it was left as it is.",
            damaged=True,
        )
    fields = set(Prompt.__dataclass_fields__)
    for item in prompts:
        try:
            prompt = Prompt(**{key: value for key, value in item.items() if key in fields})
        except TypeError as error:
            raise StoreUnreadableError(
                f"{path.name} contains an invalid prompt; it was left as it is.",
                damaged=True,
            ) from error
        if (
            not all(
                isinstance(value, str)
                for value in (prompt.id, prompt.name, prompt.text, prompt.category)
            )
            or not isinstance(prompt.shortcut, str)
            or not isinstance(prompt.source, str)
            or not isinstance(prompt.enabled, bool)
            or not isinstance(prompt.is_builtin, bool)
            or prompt.is_builtin
        ):
            raise StoreUnreadableError(
                f"{path.name} contains an invalid prompt; it was left as it is.",
                damaged=True,
            )
    for override in overrides.values():
        if (
            set(override) - {"text", "enabled"}
            or ("text" in override and not isinstance(override["text"], str))
            or ("enabled" in override and not isinstance(override["enabled"], bool))
        ):
            raise StoreUnreadableError(
                f"{path.name} contains an invalid prompt override; it was left as it is.",
                damaged=True,
            )


class PromptLibrary:
    """Load, persist, and query AI prompts."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._prompts: dict[str, Prompt] = {}
        self._quillin_prompts: list[Prompt] = []
        self._prompts = self._builtin_prompts()
        if path.exists():
            self._load()

    # -- query ----------------------------------------------------------------

    def all(self) -> list[Prompt]:
        return sorted(
            list(self._prompts.values()) + self._quillin_prompts,
            key=lambda p: (p.category, p.name),
        )

    def enabled_only(self) -> list[Prompt]:
        return [p for p in self.all() if p.enabled]

    def find_by_name(self, name: str) -> Prompt | None:
        name_lower = name.lower()
        for p in self.all():
            if p.name.lower() == name_lower:
                return p
        return None

    def find_by_id(self, prompt_id: str) -> Prompt | None:
        if prompt_id in self._prompts:
            return self._prompts[prompt_id]
        for p in self._quillin_prompts:
            if p.id == prompt_id:
                return p
        return None

    # -- mutation -------------------------------------------------------------

    def add(self, name: str, text: str, category: str, shortcut: str = "") -> Prompt:
        with file_lock.guarded_write(self._path, require_lock=True, stale_after_s=60.0):
            prompts, data = self._read_prompts()
            p = Prompt(
                id=str(uuid.uuid4()),
                name=name,
                text=text,
                category=category if category in CATEGORIES else "Custom",
                shortcut=shortcut,
                source="user",
            )
            prompts[p.id] = p
            self._save(prompts, data)
            self._prompts = prompts
        return p

    def upsert_external(
        self,
        *,
        id: str,
        name: str,
        text: str,
        category: str = "Custom",
        shortcut: str = "",
        source: str = "user",
    ) -> Prompt:
        """Insert or replace a user prompt by explicit id (import / migration).

        Unlike :meth:`add` (which mints a fresh uuid), this preserves a caller-
        supplied id so an import or a store migration is idempotent and
        reversible. Refuses to overwrite a built-in prompt. The prompt is
        persisted immediately.
        """
        with file_lock.guarded_write(self._path, require_lock=True, stale_after_s=60.0):
            prompts, data = self._read_prompts()
            existing = prompts.get(id)
            if existing is not None and existing.is_builtin:
                raise ValueError("Built-in prompts cannot be overwritten.")
            p = Prompt(
                id=id,
                name=name,
                text=text,
                category=category if category in CATEGORIES else "Custom",
                shortcut=shortcut,
                source=source,
            )
            prompts[id] = p
            self._save(prompts, data)
            self._prompts = prompts
        return p

    def update(self, prompt_id: str, **kwargs: Any) -> None:
        with file_lock.guarded_write(self._path, require_lock=True, stale_after_s=60.0):
            prompts, data = self._read_prompts()
            p = prompts.get(prompt_id)
            if p is None:
                raise KeyError(prompt_id)
            allowed = {"name", "text", "category", "shortcut", "enabled"}
            for k, v in kwargs.items():
                if k in allowed:
                    setattr(p, k, v)
            self._save(prompts, data)
            self._prompts = prompts

    def remove(self, prompt_id: str) -> None:
        with file_lock.guarded_write(self._path, require_lock=True, stale_after_s=60.0):
            prompts, data = self._read_prompts()
            p = prompts.get(prompt_id)
            if p is None:
                raise KeyError(prompt_id)
            if p.is_builtin:
                raise ValueError("Built-in prompts cannot be removed.")
            del prompts[prompt_id]
            self._save(prompts, data)
            self._prompts = prompts

    def enable(self, prompt_id: str) -> None:
        self.update(prompt_id, enabled=True)

    def disable(self, prompt_id: str) -> None:
        self.update(prompt_id, enabled=False)

    # -- Quillin integration --------------------------------------------------

    def load_quillin_prompts(self, prompts_json_path: Path) -> None:
        """Load prompts from a Quillin-provided prompts.json file."""
        if not prompts_json_path.exists():
            return
        try:
            items = json.loads(prompts_json_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        if not isinstance(items, list):
            return
        source = prompts_json_path.parent.name
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            text = str(item.get("text", "")).strip()
            category = str(item.get("category", "Custom"))
            if not name or not text:
                continue
            if category not in CATEGORIES:
                category = "Custom"
            pid = f"{source}-{name.lower().replace(' ', '-')}"
            self._quillin_prompts.append(
                Prompt(id=pid, name=name, text=text, category=category, source=source)
            )

    # -- PQL import / export --------------------------------------------------

    def export_pqp(self, path: Path, prompt_ids: list[str] | None = None) -> int:
        """Export prompts to a .pqp file. Returns the count written."""
        prompts = (
            self.all() if prompt_ids is None else [p for p in self.all() if p.id in prompt_ids]
        )
        pack = {
            "schema": PQP_SCHEMA,
            "name": path.stem,
            "prompts": [{"name": p.name, "text": p.text, "category": p.category} for p in prompts],
        }
        path.write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
        return len(pack["prompts"])

    def import_pqp(self, path: Path) -> list[Prompt]:
        """Import prompts from a .pqp file. Returns newly added prompts."""
        data = json.loads(path.read_text(encoding="utf-8"))
        added: list[Prompt] = []
        for item in data.get("prompts", []):
            name = str(item.get("name", "")).strip()
            text = str(item.get("text", "")).strip()
            category = str(item.get("category", "Custom"))
            if not name or not text:
                continue
            if self.find_by_name(name) is not None:
                continue
            added.append(self.add(name, text, category))
        return added

    # -- persistence ----------------------------------------------------------

    def _save(self, prompts: dict[str, Prompt], original: dict[str, Any]) -> None:
        from quill.core.storage import write_json_atomic

        original_rows = {
            str(item.get("id", "")): item
            for item in original.get("user_prompts", [])
            if isinstance(item, dict)
        }
        user_prompts = []
        for prompt in prompts.values():
            if prompt.is_builtin:
                continue
            row = dict(original_rows.get(prompt.id, {}))
            row.update(asdict(prompt))
            user_prompts.append(row)
        original_overrides = original.get("builtin_overrides", {})
        builtin_overrides = {
            **(original_overrides if isinstance(original_overrides, dict) else {}),
        }
        for prompt in prompts.values():
            if not prompt.is_builtin:
                continue
            if self._is_overridden(prompt):
                builtin_overrides[prompt.id] = {
                    **(
                        builtin_overrides.get(prompt.id, {})
                        if isinstance(builtin_overrides, dict)
                        else {}
                    ),
                    "text": prompt.text,
                    "enabled": prompt.enabled,
                }
            else:
                builtin_overrides.pop(prompt.id, None)
        data = dict(original)
        data["user_prompts"] = user_prompts
        data["builtin_overrides"] = builtin_overrides
        write_json_atomic(self._path, data)

    def _load(self) -> None:
        try:
            self._prompts, _data = self._read_prompts()
        except StoreUnreadableError:
            return

    def _read_prompts(self) -> tuple[dict[str, Prompt], dict[str, Any]]:
        data = read_json_strict(self._path, {})
        if not isinstance(data, dict):  # guarded by read_json_strict
            raise StoreUnreadableError(
                f"{self._path.name} has the wrong JSON shape; it was left as it is.",
                damaged=True,
            )
        validate_prompt_store_data(self._path, data)
        prompts = self._builtin_prompts()
        fields = {f for f in Prompt.__dataclass_fields__}
        for item in data.get("user_prompts", []):
            p = Prompt(**{key: value for key, value in item.items() if key in fields})
            prompts[p.id] = p
        for pid, override in data.get("builtin_overrides", {}).items():
            if pid in prompts and isinstance(override, dict):
                p = prompts[pid]
                if "text" in override:
                    p.text = override["text"]
                if "enabled" in override:
                    p.enabled = override["enabled"]
        return prompts, data

    @staticmethod
    def _builtin_prompts() -> dict[str, Prompt]:
        return {prompt.id: Prompt(**asdict(prompt)) for prompt in BUILTIN_PROMPTS}

    def _is_overridden(self, p: Prompt) -> bool:
        orig = next((b for b in BUILTIN_PROMPTS if b.id == p.id), None)
        if orig is None:
            return False
        return p.text != orig.text or not p.enabled
