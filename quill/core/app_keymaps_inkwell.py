"""Quill Inkwell's menu accelerators (``APP_KEYMAPS["inkwell"]``).

Kept apart from ``quill/core/app_keymaps.py`` under GATE-11 (the shape of
``app_keymaps_weather``): ``app_keymaps`` still owns the table; this module only
holds Inkwell's rows and the reasons for them. Inkwell's other menu keys are
literal labels in ``quill/apps/inkwell.py``. wx-free.
"""

from __future__ import annotations

from quill.core.app_keymaps_ai import SMALL_APP_AI_KEYMAPS

__all__ = ["INKWELL_KEYMAPS"]

INKWELL_KEYMAPS: dict[str, str] = {
    **SMALL_APP_AI_KEYMAPS["inkwell"],  # AI rows, rule-11 comments: app_keymaps_ai.py
    # File > Back Up Family Settings and Restore Family Settings: the keys Quill
    # Radio, QUILL Cast, QUILL Player, QUILL Scan and Quill Weather give the same
    # two rows (rule 2), once-a-year commands on a long key (rule 9). Free on this
    # bar, and Inkwell registers neither system-wide.
    "inkwell.family_backup": "Ctrl+Shift+F10",
    "inkwell.family_restore": "Ctrl+Shift+F11",
}
