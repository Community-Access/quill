"""Help > Make a Key Card...: a print card and a braille-ready file of every key.

The card is made from the one key table the window is built from
(:mod:`quill.tools.build_github_key_card`), so it can never teach a key the
window does not have. The window is the same one QUILL and QUILL Lite open, so
the command reaches both editors. It asks where to save (a Save As box, with the
file name filled in), writes two files on this computer, sends nothing, and says
where they went (PRD D15, GH-R-115).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["KEY_CARD_REASONS", "KEY_CARD_VERBS", "GitHubWorkbenchKeyCardMixin"]

KEY_CARD_VERBS: dict[str, frozenset[str]] = {"make_key_card": frozenset({"view"})}
KEY_CARD_REASONS: dict[str, str] = {"make_key_card": "The key card is always here."}

_TITLE = "Make a Key Card"
_DEFAULT_NAME = "github-workbench-key-card.html"


class GitHubWorkbenchKeyCardMixin:
    frame: Any

    def _fits_make_key_card(self, _row: object) -> bool:
        return True

    def _key_card_target(self) -> Path | None:
        from quill.ui.dialog_contract import show_modal_dialog

        wx = self.frame._wx
        with wx.FileDialog(
            self.frame.frame,
            _TITLE,
            defaultFile=_DEFAULT_NAME,
            wildcard="Web page (*.html)|*.html",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as box:
            box.SetHelpText(
                "Choose where to save the print card. The braille-ready text file is saved "
                "beside it, with the same name."
            )
            if show_modal_dialog(box, _TITLE) != wx.ID_OK:
                return None
            return Path(box.GetPath())

    def _do_make_key_card(self, _ref: Any, _row: object) -> None:
        from quill.tools.build_github_key_card import write_cards

        target = self._key_card_target()
        if target is None:
            return
        try:
            page, braille = write_cards(target)
        except OSError as exc:
            self._say(f"Could not make the key card: {exc}")  # type: ignore[attr-defined]
            return
        self._say(  # type: ignore[attr-defined]
            f"Made the key card: {page.name} to print or read, and {braille.name} for a "
            f"braille page, in {page.parent}."
        )
