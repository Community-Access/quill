"""Chapter controls shared by Cast's main transport and episode row menus."""

from __future__ import annotations

from typing import Any

COMMANDS = (
    ("Previous Chapter", "podcast_previous_chapter"),
    ("Next Chapter", "podcast_next_chapter"),
    ("Chapter List...", "open_podcast_chapter_list"),
)


def chapter_controls_key(host: Any) -> tuple[str, str] | None:
    """Only use resolved chapters tied to the current playable episode."""
    controller = getattr(host, "_podcast_controller", None)
    state = getattr(controller, "state", None)
    if state is None or getattr(getattr(state, "state", None), "name", "") not in {
        "PLAYING",
        "PAUSED",
    }:
        return None
    key = (state.show_id, state.episode_guid)
    if not all(key) or key != getattr(host, "_podcast_chapters_key", None):
        return None
    return key if getattr(host, "_podcast_current_chapters", ()) else None


def chapter_area_enabled(host: Any) -> bool:
    enabled = getattr(host, "_cast_area_enabled", None)
    return not callable(enabled) or bool(enabled("transcripts"))


def run_for_episode(host: Any, command: str, key: tuple[str, str] | None) -> None:
    """Reject commands from an open menu if playback has since changed."""
    if not chapter_area_enabled(host) or key is None or chapter_controls_key(host) != key:
        host._announce("Chapter navigation is unavailable for this episode.")
        return
    getattr(host, command)()


def refresh_main_chapter_controls(host: Any) -> None:
    buttons = getattr(host, "_main_chapter_buttons", ())
    if not buttons:
        return
    import wx

    from quill.core.podcasts.interface_profiles import area_visible

    visible = chapter_area_enabled(host) and area_visible(
        getattr(host, "_podcast_library", None), "chapter_buttons"
    )
    enabled = bool(visible and chapter_controls_key(host))
    if not enabled and wx.Window.FindFocus() in buttons:
        host._play_pause_btn.SetFocus()
    layout_changed = False
    for button in buttons:
        if button.IsEnabled() != enabled:
            button.Enable(enabled)
        if button.IsShown() != visible:
            button.Show(visible)
            layout_changed = True
    if layout_changed:
        buttons[0].GetParent().Layout()


def append_main_chapter_controls(host: Any, parent: Any, root: Any) -> None:
    import wx

    row = wx.BoxSizer(wx.HORIZONTAL)
    buttons = []
    for label, command in COMMANDS:
        button = wx.Button(parent, label=label)
        button.Enable(False)
        button.SetHelpText(label + " for the current episode when chapters are available.")
        button.Bind(
            wx.EVT_BUTTON,
            lambda _event, cmd=command: run_for_episode(host, cmd, chapter_controls_key(host)),
        )
        row.Add(button, 0, wx.RIGHT, 6)
        buttons.append(button)
    host._main_chapter_buttons = tuple(buttons)
    root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
    refresh_main_chapter_controls(host)
