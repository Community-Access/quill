"""QUILL's rows for the four Describe commands (#2282), and nothing else.

The commands themselves are the shared mixin's
(:mod:`quill.ui.describe_screen_commands`), the same code QUILL Lite runs, so
this module only does what is QUILL's own: an **AI > Describe** submenu in the
family's one AI menu shape, the four commands in QUILL's registry -- early, so
that the Global Hotkeys table finds Describe the Active Window's default key a
command to run -- and the menu label showing the system-wide key a row has,
since none of the four has an in-app one (``quill/core/describe_screen.py`` says why).

Like :class:`quill.ui.main_frame_hosted_ai.HostedAiCommandsMixin`, which mixes
this in, it has no command of its own.
"""

from __future__ import annotations

from typing import Any

__all__ = ["DESCRIBE_ROWS", "DESCRIBE_SUBMENU", "DescribeRowsMixin"]

#: The submenu's title: QUILL Lite's Tools > AI > Describe, the same letter.
DESCRIBE_SUBMENU = "Des&cribe"

#: ``(command id, label, handler)``: QUILL Lite's rows and access keys
#: (quill/core/lite/commands_ai.py).
DESCRIBE_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.describe_screen", "Describe the &Screen", "cmd_describe_screen"),
    ("tools.describe_window", "Describe the Active &Window", "cmd_describe_window"),
    ("tools.describe_focus", "Describe the &Focused Item", "cmd_describe_focus"),
    (
        "tools.describe_clipboard_picture",
        "Describe the &Clipboard Picture",
        "cmd_describe_clipboard_picture",
    ),
)
# tests/unit/ui/test_describe_screen_commands.py holds this to the one table of
# ids and titles in quill/core/describe_screen.py.


class DescribeRowsMixin:
    """AI > Describe in QUILL; the handlers are the shared mixin's."""

    def _describe_menu_ids(self) -> dict[str, Any]:
        ids = getattr(self, "_describe_ids", None)
        if ids is None:
            import wx

            ids = {command_id: wx.NewIdRef() for command_id, _label, _h in DESCRIBE_ROWS}
            self._describe_ids = ids
        return ids

    def _register_describe_commands(self) -> None:
        """Register the four once. Called while the commands are built, before the
        Global Hotkeys table is registered with Windows."""
        for command_id, label, handler_name in DESCRIBE_ROWS:
            self.commands.try_register(
                command_id,
                label.replace("&", ""),
                getattr(self, handler_name),
                self._binding_for(command_id),
            )

    def _describe_label(self, label: str, command_id: str) -> str:
        """The row's label with its key: the in-app one if somebody bound one, else
        the system-wide key from Global Hotkeys, which works inside QUILL too."""
        shown = self._menu_label(label, command_id)
        if "\t" in shown:
            return shown
        bindings = getattr(self, "_global_hotkey_bindings", None)
        chord = bindings().get(command_id, "") if callable(bindings) else ""
        return f"{shown}\t{chord}" if chord else shown

    def _append_describe_rows(self, ai_menu: Any) -> None:
        """AI > Describe, in the Ask group beside Ask About an Image."""
        import wx

        from quill.core.i18n import _

        self._register_describe_commands()
        ids = self._describe_menu_ids()
        sub = wx.Menu()
        for command_id, label, handler_name in DESCRIBE_ROWS:
            shown = self._ai_gated_label(handler_name, _(label))  # codex.md 10A.8
            sub.Append(ids[command_id], self._describe_label(shown, command_id))
        ai_menu.AppendSubMenu(sub, _(DESCRIBE_SUBMENU))
        if getattr(self, "_describe_rows_wired", False):
            return
        self._describe_rows_wired = True
        for command_id, _label, handler_name in DESCRIBE_ROWS:
            handler = getattr(self, handler_name)
            self.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=ids[command_id])

    def _command_to_menu_id_map(self) -> dict[str, int]:
        mapping: dict[str, int] = super()._command_to_menu_id_map()  # type: ignore[misc]
        mapping.update(self._describe_menu_ids())
        return mapping
