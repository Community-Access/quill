"""QUILL Studio's keys for the family's AI rows and the Auphonic hand-over.

Split from :mod:`quill.core.app_keymaps` (GATE-11: extract, never rebaseline)
and spread into ``APP_KEYMAPS["studio"]`` there. wx-free.
"""

from __future__ import annotations

from quill.core.auphonic_handoff import CHORD, STUDIO_COMMAND

__all__ = ["STUDIO_FAMILY_KEYMAPS"]

STUDIO_FAMILY_KEYMAPS: dict[str, str] = {
    # The family's AI (codex.md Phase 3). No Window menu here, so the
    # editors' Ctrl+8, Ctrl+4 and Ctrl+6 hold, from DEFAULT_KEYMAP
    # (decision 14). Use My ChatGPT Subscription keeps its id, once keyless
    # on the Capture menu, and takes the family's Alt+F5 (rule 2). Privacy
    # Agreement takes Radio's Alt+Shift+F2: Ctrl+Alt+Shift+K is Ask AI
    # About a Video in app_keymaps.py (rule 11; app_ai_keys.APP_AI_DIVERGENCES).
    # Describe a Picture: the family's Describe key (codex.md 10B.6).
    "studio.chatgpt_account": "Alt+F5",
    "tools.hosted_ai_privacy": "Alt+Shift+F2",
    "studio.describe_picture": "Ctrl+F5",
    # Book Tools > Process with Auphonic in Quill Converter... (#2189): Q for
    # Queue, the one thing the command does. The same chord in Quill Radio's
    # Recordings and on QUILL Cast's Episode menu (rule 2), free on all three
    # bars and in Quill Converter, and nobody's system-wide key.
    STUDIO_COMMAND: CHORD,
}
