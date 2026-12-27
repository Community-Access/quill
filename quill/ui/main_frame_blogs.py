"""QUILL's door to the shared blog commands: their rows in Tools > Share.

An adapter, the shape of ``main_frame_mastodon_social.py``: every command is in
a provider's commands mixin -- :mod:`quill.ui.writefreely_commands`,
:mod:`quill.ui.micropub_commands`, :mod:`quill.ui.ghost_commands` -- which QUILL
Lite reaches too
(``quill/apps/lite_blogs.py``). What is QUILL's own here is the host's half --
the document as Markdown, and the menu rows -- and
``tests/unit/ui/test_blog_shared_commands.py`` asserts this module defines
nothing else, because a second implementation is how the two editors drift.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.ghost_commands import GHOST_ROWS, GhostCommandsMixin
from quill.ui.micropub_commands import MICROPUB_ROWS, MicropubCommandsMixin
from quill.ui.writefreely_commands import WRITEFREELY_ROWS, WriteFreelyCommandsMixin

__all__ = ["BLOG_SHARE_GROUPS", "BlogShareMenuMixin"]

#: Tools > Share after Mastodon's rows: one group per provider, a separator
#: before each. ``(command id, menu label, handler)``, keyless (rule 9).
BLOG_SHARE_GROUPS: tuple[tuple[tuple[str, str, str], ...], ...] = (
    WRITEFREELY_ROWS,
    MICROPUB_ROWS,
    GHOST_ROWS,
)


class BlogShareMenuMixin(WriteFreelyCommandsMixin, MicropubCommandsMixin, GhostCommandsMixin):
    """The shared blog commands, hosted by QUILL's main frame."""

    def _blog_post_source(self) -> tuple[str, str] | None:
        """``(title, Markdown)`` for the document in front, whatever it is written in."""
        from quill.core.format_transitions import convert_text
        from quill.ui.blog_publish_commands import split_title

        editor = getattr(self, "editor", None)
        if editor is None:
            return None
        markdown = ""
        if self._current_editor_mode() == "rich":  # type: ignore[attr-defined]
            wrapper = self._active_richedit()  # type: ignore[attr-defined]
            if wrapper is not None:
                try:
                    from quill.io.rtf import rtf_to_markdown

                    rtf = bytes(wrapper.get_rtf()).decode("utf-8", errors="replace")
                    markdown = rtf_to_markdown(rtf)
                except Exception:  # noqa: BLE001 - fall back to the characters
                    markdown = ""
        if not markdown.strip():
            text = str(editor.GetValue())
            source = str(self._current_markup_context() or "plain")  # type: ignore[attr-defined]
            markdown = convert_text(text, source, "markdown") if source != "markdown" else text
        path = getattr(getattr(self, "document", None), "path", None)
        fallback = Path(path).stem if path else ""
        return split_title(markdown, fallback)

    def _append_blog_share_rows(self, share_menu: Any) -> None:
        """Tools > Share: each provider's Publish and Sign Out, after Mastodon's rows."""
        import wx

        refs = getattr(self, "_blog_id_refs", None)
        if refs is None:
            # Keep the refs: wx frees an id whose WindowIDRef is collected.
            refs = {row[0]: wx.NewIdRef() for group in BLOG_SHARE_GROUPS for row in group}
            self._blog_id_refs = refs
        for group in BLOG_SHARE_GROUPS:
            share_menu.AppendSeparator()
            for command_id, label, handler in group:
                run = getattr(self, handler)
                self.commands.try_register(  # type: ignore[attr-defined]
                    command_id,
                    label.replace("&", ""),
                    run,
                    self._binding_for(command_id),  # type: ignore[attr-defined]
                )
                share_menu.Append(refs[command_id], self._menu_label(label, command_id))  # type: ignore[attr-defined]
                self.frame.Bind(wx.EVT_MENU, lambda _e, h=run: h(), id=refs[command_id])

    def _command_to_menu_id_map(self) -> dict[str, int]:
        mapping: dict[str, int] = super()._command_to_menu_id_map()  # type: ignore[misc]
        for command_id, ref in (getattr(self, "_blog_id_refs", None) or {}).items():
            mapping[command_id] = int(ref)
        return mapping
