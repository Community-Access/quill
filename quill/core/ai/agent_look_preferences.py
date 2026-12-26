"""Per-window native agent look choices (#5205 Q8–Q10).

Use the running app's own data folder (including Lite/portable copies). Existing
users stay on Classic unless they choose otherwise; a later explicit first-run
experience may supply the new-user default without guessing from a missing
preferences file. Unknown future look IDs are preserved on disk.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.storage import write_json_atomic
from quill.core.versioned_store import load_with_migration

STORE_FILE = "agent-looks.json"
CLASSIC = "classic"
ANSWER_LIST = "answer_list"
TERMINAL = "terminal"
WORKBENCH = "workbench"
OUTLINE = "outline"
DOCUMENT = "document"
CHANGES = "changes"
BRAILLE_FIRST = "braille_first"
GUIDED = "guided"
SUPPORTED_LOOKS = (
    CLASSIC,
    ANSWER_LIST,
    TERMINAL,
    WORKBENCH,
    OUTLINE,
    DOCUMENT,
    CHANGES,
    BRAILLE_FIRST,
    GUIDED,
)
SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class LookPreference:
    look: str = CLASSIC
    tab_to_review: bool = True


def _future(raw: dict[str, object]) -> bool:
    version = raw.get("schema_version")
    return isinstance(version, int) and version > SCHEMA_VERSION


def _read(root: Path) -> dict[str, object]:
    return load_with_migration(
        root / STORE_FILE,
        store_name="agent-looks",
        parse=dict,
        serialize=lambda raw: {**raw, "schema_version": SCHEMA_VERSION},
        is_legacy=lambda raw: "schema_version" not in raw,
        default=lambda: {"schema_version": SCHEMA_VERSION},
        is_future=_future,
    )


def load_preference(root: Path, window_kind: str) -> LookPreference:
    raw = _read(root)
    windows = raw.get("windows")
    row = windows.get(window_kind, windows.get("default")) if isinstance(windows, dict) else None
    if not isinstance(row, dict):
        return LookPreference()
    look = row.get("look")
    tab = row.get("tab_to_review", True)
    return LookPreference(
        look if isinstance(look, str) and look in SUPPORTED_LOOKS else CLASSIC,
        tab if isinstance(tab, bool) else True,
    )


def save_preference(root: Path, window_kind: str, choice: LookPreference) -> bool:
    """Save an explicit change only; never downgrade a newer schema."""

    raw = _read(root)
    version = raw.get("schema_version")
    if isinstance(version, int) and version > SCHEMA_VERSION:
        return False
    prior = raw.get("windows")
    windows = dict(prior) if isinstance(prior, dict) else {}
    row = windows.get(window_kind)
    updated = dict(row) if isinstance(row, dict) else {}
    updated.update({"look": choice.look, "tab_to_review": choice.tab_to_review})
    windows[window_kind] = updated
    write_json_atomic(
        root / STORE_FILE, {**raw, "schema_version": SCHEMA_VERSION, "windows": windows}
    )
    return True
