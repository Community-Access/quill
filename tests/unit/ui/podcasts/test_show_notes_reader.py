"""The Show Notes window reads with the Notes reader, and the reader takes a window's own keys."""

from __future__ import annotations

import pytest
import wx

from tests.wx_session import shared_wx_app

NOTES = '<h2>Guests</h2><p>With <a href="https://example.com/jane">Jane</a> at 1:05.</p>'


@pytest.fixture
def wx_app():
    yield wx.GetApp() or shared_wx_app()


def test_the_show_notes_window_is_the_notes_reader_with_send_and_save(wx_app) -> None:
    from quill.ui.podcasts.show_notes_dialog import ShowNotesWindow

    parent = wx.Frame(None)
    said: list[str] = []
    seeks: list[int] = []
    sent: list[str] = []
    try:
        dialog = ShowNotesWindow(
            parent,
            episode_title="Thursday",
            description_html=NOTES,
            on_send_to_editor=lambda text, **_about: sent.append(text),
            announce_cb=said.append,
            on_seek=seeks.append,
            podcast_title="The Daily",
        )
        assert dialog.frame.GetTitle() == "Show Notes -- Thursday"
        assert dialog.reader.document.headings[0].text == "Guests"
        assert dialog.reader.links_btn.GetName() == "Links, 1 in these notes"
        # Seeking works here exactly as in Now Playing; Tab is not a stop.
        span = dialog.reader.document.timestamps[0]
        dialog.reader.field.SetSelection(span.start, span.end)
        assert dialog.reader._activate_span() is True
        assert seeks == [65_000]
        dialog._on_send_to_editor_click(None)
        assert sent == ["Guests\nWith Jane at 1:05."] or sent[0].startswith("Guests")
        assert dialog.show_links.__name__ == "show_links"
        dialog.frame.Destroy()
    finally:
        parent.Destroy()


def test_the_reader_takes_a_windows_own_access_keys_and_a_placeholder(wx_app) -> None:
    from quill.ui.notes_reader import NotesReader

    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        sizer = wx.BoxSizer(wx.VERTICAL)
        reader = NotesReader(
            panel,
            sizer,
            label="Sh&ow notes:",
            announce=lambda _m: None,
            labels={"copy": "&Copy Notes", "links": "Lin&ks", "browser": "View in B&rowser"},
        )
        assert reader.copy_btn.GetLabel() == "&Copy Notes"
        assert reader.links_btn.GetLabel() == "Lin&ks"
        reader.set_placeholder("Select an episode to read its show notes here.")
        assert reader.field.GetValue() == "Select an episode to read its show notes here."
        assert not reader.copy_btn.IsEnabled()
        assert not reader.links_btn.IsEnabled()
        reader.set_notes(NOTES, title="Thursday")
        assert reader.copy_btn.IsEnabled()
    finally:
        frame.Destroy()


def test_empty_notes_replace_a_placeholder_even_when_the_content_key_matches(wx_app) -> None:
    from quill.ui.notes_reader import NotesReader

    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        reader = NotesReader(panel, wx.BoxSizer(wx.VERTICAL), announce=lambda _message: None)
        reader.set_notes("", title="")
        reader.set_placeholder("Loading show notes...")
        reader.set_notes("", title="")
        assert reader.field.GetValue() != "Loading show notes..."
        assert reader._placeholder is None
        assert not reader.copy_btn.IsEnabled()
    finally:
        frame.Destroy()


def test_the_main_panel_pane_follows_the_library_cursor(wx_app) -> None:
    """The mixin's refresh, driven on a stand-in with the pane and a selection."""
    from types import SimpleNamespace

    from quill.ui.notes_reader import NotesReader
    from quill.ui.podcasts.main_panel import CastMainPanelMixin

    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        sizer = wx.BoxSizer(wx.VERTICAL)
        episode = SimpleNamespace(guid="ep", title="Thursday", description=NOTES)
        show = SimpleNamespace(title="The Daily", description="<p>A daily show.</p>")

        class Host(CastMainPanelMixin):
            def __init__(self) -> None:
                self.selection: object = None
                self._notes_pane = NotesReader(panel, sizer, announce=lambda _m: None)

            def _selected_episode(self):
                return (show, episode) if self.selection == "episode" else None

            def _selected_show(self):
                return show if self.selection == "show" else None

        host = Host()
        host._refresh_notes_pane()
        assert host._notes_pane.field.GetValue().startswith("Select an episode")
        host.selection = "episode"
        host._refresh_notes_pane()
        assert host._notes_pane.document.headings[0].text == "Guests"
        host.selection = "show"
        host._refresh_notes_pane()
        assert host._notes_pane.field.GetValue() == "A daily show."
    finally:
        frame.Destroy()


def test_each_copy_menu_owns_its_handlers(wx_app, monkeypatch) -> None:
    from quill.core.podcasts import notes_export
    from quill.ui.notes_reader import NotesReader

    frame = wx.Frame(None)
    try:
        reader = NotesReader(wx.Panel(frame), wx.BoxSizer(wx.VERTICAL), announce=lambda _: None)
        reader.set_notes(NOTES, title="Episode")
        selected = []
        monkeypatch.setattr(reader, "_copy_as", selected.append)

        def choose(menu):
            index = len(selected) % len(notes_export.FORMATS)
            item = menu.GetMenuItems()[index]
            event = wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId())
            assert menu.ProcessEvent(event)
            return True

        monkeypatch.setattr(reader.copy_btn, "PopupMenu", choose)
        for _ in range(5 * len(notes_export.FORMATS)):
            reader._on_copy_menu(None)
        assert selected == list(notes_export.FORMATS) * 5
    finally:
        frame.Destroy()


def test_copy_as_formatted_keeps_the_text_around_a_link_as_text(wx_app, monkeypatch) -> None:
    """#4711 B16: Copy Notes > Formatted escapes the words beside a link.

    The clipboard is a recording fake, so this never touches the real one.
    """
    from quill.core.podcasts import notes_export
    from quill.ui.notes_reader import NotesReader

    class _Clipboard:
        def __init__(self) -> None:
            self.data = []

        def Open(self) -> bool:
            return True

        def Close(self) -> None:
            pass

        def SetData(self, data) -> bool:
            self.data.append(data)
            return True

    clipboard = _Clipboard()
    monkeypatch.setattr(wx, "TheClipboard", clipboard)
    spoken = []
    frame = wx.Frame(None)
    try:
        reader = NotesReader(wx.Panel(frame), wx.BoxSizer(wx.VERTICAL), announce=spoken.append)
        reader.set_notes(
            '<p>Use &lt;b&gt; tags, see <a href="https://example.com/g">the guide</a>'
            " &amp; more</p>",
            title="Episode",
        )
        html = reader.copy_notes(notes_export.FORMATTED)
        assert (
            '<p>Use &lt;b&gt; tags, see <a href="https://example.com/g">the guide</a>'
            " &amp; more</p>"
        ) in html
        assert "<b>" not in html
        assert len(clipboard.data) == 1
        assert spoken and spoken[-1].startswith("Copied")
    finally:
        frame.Destroy()
