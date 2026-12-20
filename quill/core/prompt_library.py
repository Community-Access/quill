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
from dataclasses import asdict
from pathlib import Path
from typing import Any

from quill.core import file_lock
from quill.core.prompt_catalog import BUILTIN_PROMPTS, CATEGORIES, PQP_SCHEMA, Prompt
from quill.core.storage import StoreUnreadableError, read_json_strict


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
            set(override) - set(_OVERRIDABLE)
            or any(
                key in override and not isinstance(override[key], str)
                for key in ("name", "text", "category", "shortcut")
            )
            or ("enabled" in override and not isinstance(override["enabled"], bool))
        ):
            raise StoreUnreadableError(
                f"{path.name} contains an invalid prompt override; it was left as it is.",
                damaged=True,
            )


#: What a person may change on a built-in prompt; every one survives a reload (#3070).
_OVERRIDABLE: tuple[str, ...] = ("name", "text", "category", "shortcut", "enabled")


def _changed_labels(prompt: Prompt) -> dict[str, str]:
    shipped = next((b for b in BUILTIN_PROMPTS if b.id == prompt.id), None)
    return {
        key: str(getattr(prompt, key))
        for key in ("name", "category", "shortcut")
        if shipped is not None and getattr(prompt, key) != getattr(shipped, key)
    }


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
            # Reloading the same Quillin replaces its prompts, never doubles them.
            self._quillin_prompts = [p for p in self._quillin_prompts if p.id != pid]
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
        invalid = "Choose a prompt pack with a list of named text prompts."
        if not isinstance(data, dict) or not isinstance(data.get("prompts"), list):
            raise ValueError(invalid)
        candidates: list[tuple[str, str, str]] = []
        for item in data["prompts"]:
            if not isinstance(item, dict):
                raise ValueError(invalid)
            name, text, category = (
                item.get("name"),
                item.get("text"),
                item.get("category", "Custom"),
            )
            if (
                not isinstance(name, str)
                or not isinstance(text, str)
                or not isinstance(category, str)
            ):
                raise ValueError(invalid)
            if not name.strip() or not text.strip():
                raise ValueError(invalid)
            candidates.append((name.strip(), text.strip(), category))

        added: list[Prompt] = []
        with file_lock.guarded_write(self._path, require_lock=True, stale_after_s=60.0):
            prompts, original = self._read_prompts()
            names = {p.name.lower() for p in prompts.values()}
            names.update(p.name.lower() for p in self._quillin_prompts)
            for name, text, category in candidates:
                if name.lower() in names:
                    continue
                prompt = Prompt(
                    id=str(uuid.uuid4()),
                    name=name,
                    text=text,
                    category=category if category in CATEGORIES else "Custom",
                    source="user",
                )
                names.add(name.lower())
                prompts[prompt.id] = prompt
                added.append(prompt)
            if added:
                self._save(prompts, original)
            self._prompts = prompts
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
                    # Renames, categories and shortcuts only when changed, so a
                    # store nobody renamed stays readable by older builds.
                    **_changed_labels(prompt),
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
        data = read_json_strict(self._path, {}, expected_type=dict)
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
                for key in _OVERRIDABLE:
                    if key in override:
                        setattr(p, key, override[key])
        return prompts, data

    @staticmethod
    def _builtin_prompts() -> dict[str, Prompt]:
        return {prompt.id: Prompt(**asdict(prompt)) for prompt in BUILTIN_PROMPTS}

    def _is_overridden(self, p: Prompt) -> bool:
        orig = next((b for b in BUILTIN_PROMPTS if b.id == p.id), None)
        if orig is None:
            return False
        return any(getattr(p, key) != getattr(orig, key) for key in _OVERRIDABLE)
