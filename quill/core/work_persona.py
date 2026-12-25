"""Work Personas (#896): a named bundle that ties together a feature profile,
a default working folder, favorite files, and (optionally) a keymap profile,
so a whole context -- school, work, a hobby project -- is one launch away.

Copy Tray, sessions, and feature profiles all already do their part; a
persona is just the small, named object that says which combination of them
belongs together. Applying one is a thin orchestration step (see
``quill.ui.main_frame_work_persona``), not new machinery of its own.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path

from quill.core.storage import (
    StoreUnreadableError,
    quarantine_damaged,
    read_json_strict,
    write_json_atomic,
)

logger = logging.getLogger(__name__)

__all__ = ["WorkPersona", "WorkPersonaStore"]


@dataclass(slots=True)
class WorkPersona:
    name: str
    technical_profile: str = "essential"
    working_folder: str = ""
    favorite_files: tuple[str, ...] = field(default_factory=tuple)
    keymap_profile: str = ""

    def display_label(self) -> str:
        folder = f" — {self.working_folder}" if self.working_folder else ""
        return f"{self.name}{folder}"


class WorkPersonaStore:
    """Persistent, named collection of :class:`WorkPersona` bundles."""

    _FILENAME = "work_personas.json"
    _VERSION = 1

    def __init__(self, data_dir: Path) -> None:
        self._path = data_dir / self._FILENAME
        self._personas: dict[str, WorkPersona] = {}
        # Set when the file exists but could not be read (a lock): every change
        # is refused, so a partial view is never saved over it (#3121).
        self._unreadable: StoreUnreadableError | None = None
        self._load()

    @property
    def unreadable(self) -> bool:
        """True when the saved personas could not be read; changes are refused."""
        return self._unreadable is not None

    def _check_writable(self) -> None:
        if self._unreadable is not None:
            raise self._unreadable

    def create(self, persona: WorkPersona) -> bool:
        """Add *persona*. Returns False (a no-op) if the name is already taken."""
        self._check_writable()
        if persona.name in self._personas:
            return False
        self._commit({**self._personas, persona.name: persona})
        return True

    def update(self, persona: WorkPersona) -> None:
        """Replace the stored persona sharing *persona*'s name."""
        self._check_writable()
        self._commit({**self._personas, persona.name: persona})

    def remove(self, name: str) -> None:
        self._check_writable()
        self._commit({k: v for k, v in self._personas.items() if k != name})

    def _commit(self, personas: dict[str, WorkPersona]) -> None:
        """Save *personas*; on a failed write, memory stays as the file still is.

        Each change used to be made in memory first, so a write the disk refused
        left the window showing a persona saved, or deleted, that was neither.
        """
        kept, self._personas = self._personas, personas
        try:
            self._save()
        except OSError:
            self._personas = kept
            raise

    def get(self, name: str) -> WorkPersona | None:
        return self._personas.get(name)

    def all(self) -> list[WorkPersona]:
        return sorted(self._personas.values(), key=lambda p: p.name.lower())

    def __len__(self) -> int:
        return len(self._personas)

    def _save(self) -> None:
        write_json_atomic(
            self._path,
            {
                "version": self._VERSION,
                "personas": [asdict(p) for p in self._personas.values()],
            },
        )

    def _load(self) -> None:
        """Read the personas. One bad entry skips itself, not the rest.

        A damaged file is kept aside as ``.bad-<n>`` and the store starts
        empty; a file that could not be read is left alone and every change is
        refused, never saved over it (#3121, family #3843).
        """
        try:
            raw = read_json_strict(self._path, {})
        except StoreUnreadableError as exc:
            if exc.damaged and quarantine_damaged(self._path) is not None:
                logger.warning("work personas: %s Kept it aside and started empty.", exc)
                return
            logger.warning("work personas: %s Not saving over it.", exc)
            self._unreadable = exc
            return
        items = raw.get("personas", []) if isinstance(raw, dict) else None
        if not isinstance(items, list):
            if quarantine_damaged(self._path) is None:
                self._unreadable = StoreUnreadableError(
                    f"{self._path.name} is damaged; it was left as it is.", damaged=True
                )
            return
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            favorites = item.get("favorite_files", [])
            self._personas[name] = WorkPersona(
                name=name,
                technical_profile=str(item.get("technical_profile", "essential")),
                working_folder=str(item.get("working_folder", "")),
                favorite_files=tuple(str(f) for f in favorites)
                if isinstance(favorites, list)
                else (),
                keymap_profile=str(item.get("keymap_profile", "")),
            )
