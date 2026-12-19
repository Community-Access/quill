"""Persistent skill store — installed ``.sqp`` multi-step AI workflows.

Skills used to be import-and-run only: the Skill Library dialog parsed a ``.sqp``
file and ran it, but nothing was saved, so there was no "my skills" to manage.
This module gives skills the same persistent, manageable shape that
:class:`~quill.core.prompt_library.PromptLibrary` gives prompts, so the unified
AI Library can offer Run / Import / Enable / Remove / Export on a real library.

A :class:`SkillStore` keeps each installed skill as its **original ``.sqp``
source** (markdown-with-front-matter) in an installed-skills directory, plus a
small JSON index for enabled-state. Source is preserved verbatim (never
re-serialized from the parsed model) so round-tripping a skill never loses
formatting or fields the parser doesn't model. Each skill's id is a stable slug
of its name, so re-importing the same skill replaces it rather than duplicating.

This module is wx-free and fully unit-testable. The UI maps it onto the existing
:func:`~quill.core.skill_pack.parse_skill` / ``run_skill`` primitives.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.skill_pack import SkillValidationError, parse_skill
from quill.core.storage import write_text_atomic

__all__ = [
    "InstalledSkill",
    "InvalidSkillFile",
    "SkillConflictError",
    "SkillStore",
    "slugify_skill_name",
]

_INDEX_FILE = "skills.json"
_SQP_SUFFIX = ".sqp"


def slugify_skill_name(name: str) -> str:
    """A stable, filesystem-safe id derived from a skill name.

    Lowercased, non-alphanumeric runs collapsed to single hyphens, trimmed. Empty
    or all-symbol names fall back to ``skill`` so an id is always non-empty.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "skill"


#: An installed id is a file stem in the skills folder: a slug for every skill
#: QUILL saved, though a hand-copied file keeps its own stem. Never a path.
_SKILL_ID = re.compile(r'^(?!\.+$)[^\\/:*?"<>|\x00-\x1f]+$')


class SkillConflictError(CodedError):
    """A different skill already holds the id a new one would be saved under.

    Raised by :meth:`SkillStore.add_source` instead of silently replacing it
    (#4699 D108). ``existing`` is the installed skill; pass ``replace=True``
    once the user has chosen to replace it.
    """

    code = "QUILL-AI-SKILL-CONFLICT"

    def __init__(self, existing: InstalledSkill) -> None:
        super().__init__(f"A different skill named '{existing.name}' is already installed.")
        self.existing = existing


@dataclass(frozen=True, slots=True)
class InvalidSkillFile:
    """An installed ``.sqp`` file that no longer reads, and why."""

    path: Path
    reason: str


@dataclass(frozen=True, slots=True)
class InstalledSkill:
    """One installed skill: its identity, metadata, source, and enabled state."""

    id: str
    name: str
    description: str
    author: str
    version: str
    source: str
    enabled: bool = True


class SkillStore:
    """List, persist, and manage installed ``.sqp`` skills in a directory."""

    def __init__(self, directory: Path) -> None:
        self._dir = directory

    # -- query ----------------------------------------------------------------

    def all(self) -> list[InstalledSkill]:
        """Every installed skill that still parses, sorted by display name.

        A ``.sqp`` file that no longer parses is skipped rather than raising, so
        one bad file never breaks the whole library view.
        """
        if not self._dir.exists():
            return []
        state = self._load_state()
        skills: list[InstalledSkill] = []
        for path in self._dir.glob(f"*{_SQP_SUFFIX}"):
            skill = self._read(path, state)
            if skill is not None:
                skills.append(skill)
        skills.sort(key=lambda s: s.name.lower())
        return skills

    def invalid(self) -> list[InvalidSkillFile]:
        """The installed files :meth:`all` leaves out, each with its reason.

        One bad file must not hide the rest of the library, and must not be
        hidden itself either: the UI can name these so they can be removed
        or repaired (#4699 D108).
        """
        if not self._dir.exists():
            return []
        found: list[InvalidSkillFile] = []
        for path in sorted(self._dir.glob(f"*{_SQP_SUFFIX}")):
            try:
                parse_skill(path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                found.append(InvalidSkillFile(path, "it is not UTF-8 text"))
            except OSError as exc:
                found.append(InvalidSkillFile(path, f"it could not be read ({exc.strerror})"))
            except SkillValidationError as exc:
                found.append(InvalidSkillFile(path, str(exc)))
        return found

    def unreadable_summary(self) -> str:
        """One sentence naming the files :meth:`invalid` found, or ``""``."""
        broken = self.invalid()
        if not broken:
            return ""
        names = ", ".join(entry.path.name for entry in broken)
        return f"{len(broken)} skill file(s) could not be read and are not listed: {names}"

    def find_by_id(self, skill_id: str) -> InstalledSkill | None:
        if not _SKILL_ID.fullmatch(skill_id):
            return None
        path = self._path_for(skill_id)
        return self._read(path, self._load_state()) if path.exists() else None

    def find_by_name(self, name: str) -> InstalledSkill | None:
        return self.find_by_id(slugify_skill_name(name))

    def get_source(self, skill_id: str) -> str:
        """The raw ``.sqp`` source for a skill, or '' when not installed."""
        if not _SKILL_ID.fullmatch(skill_id):
            return ""
        path = self._path_for(skill_id)
        if not path.exists():
            return ""
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            return ""

    # -- mutation -------------------------------------------------------------

    def add_source(
        self,
        source: str,
        *,
        replace: bool = False,
        confirm: Callable[[str], bool] | None = None,
    ) -> InstalledSkill:
        """Install a skill from ``.sqp`` source text. Raises on invalid source.

        The id is the slug of the parsed name. Installing the very same source
        again is harmless; a *different* skill under that id (an update, or
        another name with the same slug) raises :class:`SkillConflictError`
        unless *replace* says the user chose to replace it, or *confirm* -- asked
        the question in words -- answers yes. An existing file
        that no longer reads is never overwritten silently either. The write
        is atomic, so a failed save leaves the previous skill intact
        (#4699 D108).
        """
        pack = parse_skill(source)  # raises SkillValidationError on bad source
        skill_id = slugify_skill_name(pack.name)
        path = self._path_for(skill_id)
        if path.exists() and not replace:
            existing = self._read(path, self._load_state())
            if existing is None:
                existing = InstalledSkill(skill_id, path.name, "", "", "", "", enabled=False)
            elif existing.source == source:
                return existing
            question = (
                f"A different skill named '{existing.name}' is already installed. Replace it?"
            )
            if confirm is None or not confirm(question):
                raise SkillConflictError(existing)
        self._dir.mkdir(parents=True, exist_ok=True)
        write_text_atomic(path, source)
        skill = self._read(path, self._load_state())
        assert skill is not None  # we just wrote valid source
        return skill

    def import_sqp(
        self,
        path: Path,
        *,
        replace: bool = False,
        confirm: Callable[[str], bool] | None = None,
    ) -> InstalledSkill:
        """Install a skill from a ``.sqp`` file on disk (conflicts as in add_source)."""
        return self.add_source(path.read_text(encoding="utf-8"), replace=replace, confirm=confirm)

    def export_sqp(self, skill_id: str, path: Path) -> None:
        """Write a skill's source to ``path``. Raises KeyError if not installed."""
        source = self.get_source(skill_id)
        if not source:
            raise KeyError(skill_id)
        path.write_text(source, encoding="utf-8")

    def remove(self, skill_id: str) -> None:
        """Delete an installed skill and forget its enabled-state."""
        path = self._path_for(skill_id)
        if not path.exists():
            raise KeyError(skill_id)
        path.unlink()
        state = self._load_state()
        if skill_id in state:
            del state[skill_id]
            self._save_state(state)

    def enable(self, skill_id: str) -> None:
        self._set_enabled(skill_id, True)

    def disable(self, skill_id: str) -> None:
        self._set_enabled(skill_id, False)

    # -- internals ------------------------------------------------------------

    def _path_for(self, skill_id: str) -> Path:
        if not _SKILL_ID.fullmatch(skill_id):
            # An id is always a slug; anything else could name a file outside
            # the skills folder (``../x``) -- treat it as not installed.
            raise KeyError(skill_id)
        return self._dir / f"{skill_id}{_SQP_SUFFIX}"

    def _read(self, path: Path, state: dict[str, bool]) -> InstalledSkill | None:
        try:
            source = path.read_text(encoding="utf-8")
            pack = parse_skill(source)
        except (OSError, UnicodeDecodeError, SkillValidationError):
            # One unreadable file (not UTF-8, say) must not take the whole
            # list down with it; invalid() names it instead (#4699 D108).
            return None
        skill_id = path.stem
        return InstalledSkill(
            id=skill_id,
            name=pack.name,
            description=pack.description,
            author=pack.author,
            version=pack.version,
            source=source,
            enabled=state.get(skill_id, True),
        )

    def _set_enabled(self, skill_id: str, value: bool) -> None:
        if not self._path_for(skill_id).exists():
            raise KeyError(skill_id)
        state = self._load_state()
        state[skill_id] = value
        self._save_state(state)

    def _load_state(self) -> dict[str, bool]:
        from quill.core.storage import read_json

        data = read_json(self._dir / _INDEX_FILE, default={})
        if not isinstance(data, dict):
            return {}
        return {str(k): bool(v) for k, v in data.items()}

    def _save_state(self, state: dict[str, bool]) -> None:
        from quill.core.storage import write_json_atomic

        self._dir.mkdir(parents=True, exist_ok=True)
        write_json_atomic(self._dir / _INDEX_FILE, state)
