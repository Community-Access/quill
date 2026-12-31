"""Real wx Player smoke and timing instrumentation; Windows/AT acceptance separate."""

from time import perf_counter

import pytest

wx = pytest.importorskip("wx")


@pytest.mark.skipif(not wx.App.IsDisplayAvailable(), reason="Native display required")
@pytest.mark.parametrize("start_classic", [False, True])
def test_classic_startup_auxiliary_restore_and_time_to_usable(
    wx_session_app, quill_data_dir, monkeypatch, start_classic
):
    from quill.apps.player import QuillMediaPlayerFrame
    from quill.apps.player_close import stop_player_clocks
    from quill.apps.player_transport import save_deck_pref
    from quill.core.media.player_classic_commands import DECK, EQ, LIBRARY, PLAYLIST, RECOVERY
    from quill.core.media.player_playlist import track_item

    save_deck_pref("classic_startup", "on" if start_classic else "off")
    save_deck_pref("startup_session", "fresh")
    started = perf_counter()
    player = QuillMediaPlayerFrame()
    try:
        player.frame.Show()
        wx.YieldIfNeeded()
        print(f"startup classic={start_classic}: {(perf_counter() - started) * 1000:.1f} ms")
        assert player._classic_active is start_classic
        if start_classic:
            assert player._playlist_view is None
            assert player._advanced_panel is None
            assert player._chapter_tree is None
            assert player._bookmarks_list is None
            assert not getattr(player, "_ai_text", None)
        else:
            assert player.frame.GetMenuBar() is not None
            assert player._playlist_view is not None
            player._on_toggle_classic()
        assert player.frame.GetMenuBar() is None
        assert all(c is player._deck or not c.IsShown() for c in player._main_panel.GetChildren())
        player._replace_playlist([track_item("A.mp3"), track_item("B.mp3")], whole_book=False)
        engine = player._player
        start = perf_counter()
        player._toggle_classic_window(PLAYLIST)
        wx.YieldIfNeeded()
        print(f"first Playlist: {(perf_counter() - start) * 1000:.1f} ms")
        assert player._playlist_view.GetItemCount() == 2
        assert player._playlist_view.IsShownOnScreen()
        assert not player._notebook.IsShown()
        # The combined detached menu generation owns both playlist batch
        # commands as well as the independent Classic and chapter chords.
        if wx.Platform == "__WXMSW__":
            from quill.ui.media.checked_chapters_dialog import supported

            assert supported()
            calls = []
            with monkeypatch.context() as patch:
                patch.setattr(player, "_on_mark_tracks", lambda *_: calls.append("mark"))
                patch.setattr(player, "_on_relocate_tracks", lambda *_: calls.append("relocate"))
                patch.setattr(player, "_open_checked_chapters", lambda: calls.append("chapters"))
                player._build_menu_bar()
                for chord in ("Ctrl+Alt+Shift+T", "Ctrl+Alt+Shift+O"):
                    assert player._classic_menu_item(chord, DECK) is None
                    item = player._classic_menu_item(chord, PLAYLIST)
                    assert item is not None
                    player._classic_dispatch_item(item, PLAYLIST)
                player._run_classic_mode("chapters", DECK)
                assert calls == ["mark", "relocate", "chapters"]
                assert player._classic_menu_item("Ctrl+Alt+Shift+F5", DECK) is not None
                assert player._classic_menu_item(RECOVERY, DECK) is not None
                assert player.frame.GetMenuBar() is None
                assert player._player is engine
                assert not player._notebook.IsShown()
            player._build_menu_bar()  # retire test callbacks before later menu checks
        start = perf_counter()
        player._toggle_classic_window(EQ)
        wx.YieldIfNeeded()
        print(f"first EQ: {(perf_counter() - start) * 1000:.1f} ms")
        old = player._dsp_panel._band_sliders[0].GetValue()
        player._run_classic_mode("eq_up_0", EQ)
        assert player._dsp_panel._band_sliders[0].GetValue() == old + 1
        assert not player._notebook.IsShown()
        started = perf_counter()
        player._classic_open_library()
        wx.YieldIfNeeded()
        print(f"first Library: {(perf_counter() - started) * 1000:.1f} ms")
        library = player._classic_windows[LIBRARY][0]
        assert not library.IsModal()
        assert library._query.GetValue() == ""
        player._focus_classic_window(EQ)
        assert library.IsShown()
        player._cycle_classic(EQ, 1)
        wx.YieldIfNeeded()
        assert player._classic_context() == LIBRARY
        player._close_classic_window(LIBRARY)
        assert library._retired

        from quill.ui.app_preferences_dialog import PreferencesDialog

        original_modal = player._show_modal_dialog

        def timed_help(dialog, label, **kwargs):
            assert dialog.results.GetCount() > 20
            wx.CallAfter(
                lambda: (
                    print(f"first F1: {(perf_counter() - started) * 1000:.1f} ms"),
                    dialog.EndModal(wx.ID_CANCEL),
                )
            )
            return original_modal(dialog, label, **kwargs)

        started = perf_counter()
        with monkeypatch.context() as patch:
            patch.setattr(player, "_show_modal_dialog", timed_help)
            player._classic_help(EQ)
        assert player.frame.GetMenuBar() is None
        assert not player._notebook.IsShown()

        original_show = PreferencesDialog.show

        def timed_preferences(dialog):
            wx.CallAfter(
                lambda: (
                    print(f"first Preferences: {(perf_counter() - started) * 1000:.1f} ms"),
                    dialog.dialog.EndModal(wx.ID_CANCEL),
                )
            )
            return original_show(dialog)

        started = perf_counter()
        with monkeypatch.context() as patch:
            patch.setattr(PreferencesDialog, "show", timed_preferences)
            player._classic_open_preferences(EQ)
        assert player.frame.GetMenuBar() is None
        assert not player._notebook.IsShown()
        player._close_classic_window(EQ)
        player._close_classic_window(PLAYLIST)
        started = perf_counter()
        player._leave_classic()
        wx.YieldIfNeeded()
        print(f"first normal expansion: {(perf_counter() - started) * 1000:.1f} ms")
        assert player.frame.GetMenuBar() is not None
        assert player._player is engine
        assert len(player._playlist) == 2
        assert player._playlist_view is not None
        assert player._chapter_tree is not None
        assert player._bookmarks_list is not None
        # Repeated native detach/rebuild/restore owns exactly one generation.
        for _round in range(3):
            player._on_toggle_classic()
            old = player._classic_menu
            old_id = player._classic_menu_item(RECOVERY, DECK).GetId()
            player._build_menu_bar()
            assert player.frame.GetMenuBar() is None
            assert player._classic_menu is not old
            assert player._classic_menu_item(RECOVERY, DECK).GetId() != old_id
            # A queued popup may outlive that old native menu; do not touch it.
            player._classic_dispatch_item(None, "Deck", generation=old)
            live = player._classic_menu
            player._leave_classic()
            assert player.frame.GetMenuBar() is live
            assert player._classic_menu is None
        assert player._player is engine
    finally:
        stop_player_clocks(player)
        player.frame.Destroy()


def test_modeless_library_explicit_play_and_retirement_no_native_window():
    from quill.ui.media.library_dialog import LibraryDialog
    from quill.ui.off_thread import LatestOnly

    class Stub:
        _retired = False
        _latest = LatestOnly()
        _modeless_close = None

        def __init__(self):
            self.played = []
            self.closed = []
            self._modeless_play = self.played.append
            self._modeless_close = lambda: self.closed.append(True)

        def selected_book(self):
            return "synthetic book"

        def IsBeingDeleted(self):
            return False

    dialog = Stub()
    request = dialog._latest.issue()
    assert LibraryDialog._alive(dialog)
    LibraryDialog._activate_book(dialog)
    assert dialog.played == ["synthetic book"]
    LibraryDialog._close_modeless(dialog)
    assert dialog.closed == [True]
    LibraryDialog.retire(dialog)
    assert not request()
    assert not LibraryDialog._alive(dialog)
    LibraryDialog._activate_book(dialog)
    LibraryDialog._close_modeless(dialog)
    assert dialog.played == ["synthetic book"]
    assert dialog.closed == [True]


def test_classic_detached_menu_ownership_and_destroy_are_exact():
    from quill.apps.player_classic_menu import PlayerClassicMenuMixin

    class Bar:
        destroyed = 0

        def Destroy(self):
            self.destroyed += 1

    class Frame:
        bar = None

        def GetMenuBar(self):
            return self.bar

        def SetMenuBar(self, bar):
            self.bar = bar

    class Host(PlayerClassicMenuMixin):
        frame = Frame()
        _classic_active = True

    class Event:
        def GetEventObject(self):
            return host.frame

        def Skip(self):
            pass

    host = Host()
    original = Bar()
    host.frame.bar = original
    for _ in range(5):
        host._detach_classic_menu()
        assert host.frame.bar is None and host._classic_menu is original
        host._attach_classic_menu()
        assert host.frame.bar is original and host._classic_menu is None
    assert original.destroyed == 0
    host._detach_classic_menu()
    host._release_detached_classic_menu(Event())
    host._release_detached_classic_menu(Event())
    assert original.destroyed == 1 and host._classic_menu is None
    assert not host._classic_active


def test_classic_detached_generation_rebuild_reattaches_before_shared_retirement(monkeypatch):
    from quill.apps import player_classic_menu as module

    events = []

    def generation(build):
        def run(host):
            assert host.frame.bar == "old" and host._classic_menu is None
            events.append("retire old generation")
            build(host)

        run._quill_menu_generation = True
        return run

    monkeypatch.setattr(module, "menu_generation", generation)

    class Host:
        _classic_menu = "old"

        class Frame:
            bar = None

        frame = Frame()

        def _attach_classic_menu(self):
            self.frame.bar, self._classic_menu = self._classic_menu, None

        def _detach_classic_menu(self):
            self._classic_menu, self.frame.bar = self.frame.bar, None

        @module._classic_menu_generation
        def rebuild(self):
            self.frame.bar = "new"

    host = Host()
    assert Host.rebuild._quill_menu_generation
    host.rebuild()
    assert events == ["retire old generation"]
    assert host._classic_menu == "new" and host.frame.bar is None


def test_classic_stale_popup_never_touches_retired_wx_item():
    from quill.apps.player_classic_menu import PlayerClassicMenuMixin

    class Host(PlayerClassicMenuMixin):
        _classic_active = True
        _classic_menu = object()

    # None deliberately cannot be queried for a label or identifier.
    Host()._classic_dispatch_item(None, "Deck", generation=object())


@pytest.mark.parametrize(
    "answer,accepted", [(wx.YES, True), (wx.ID_YES, True), (wx.NO, False), (wx.ID_NO, False)]
)
def test_remove_missing_reference_uses_native_message_box_values(tmp_path, answer, accepted):
    from quill.apps.player_classic_actions import PlayerClassicActionsMixin
    from quill.core.media.player_playlist import track_item

    class Host(PlayerClassicActionsMixin):
        def __init__(self):
            self._playlist = [track_item(tmp_path / "missing.mp3")]
            self.removed = []

        def _show_message_box(self, *args):
            return answer

        def _classic_remove_rows(self, rows):
            self.removed.extend(rows)

        def _announce(self, text):
            pass

    host = Host()
    host._classic_remove_missing()
    assert host.removed == ([0] if accepted else [])


def test_classic_chapter_key_dispatches_to_checked_picker_in_each_context():
    from types import SimpleNamespace

    from quill.apps.player_classic_mode import PlayerClassicModeMixin
    from quill.core.media.player_classic_commands import DECK, EQ, LIBRARY, PLAYLIST

    entry = wx.AcceleratorEntry()
    assert entry.FromString("Ctrl+Alt+Shift+F5")
    assert entry.GetKeyCode() == wx.WXK_F5
    for context in (DECK, EQ, LIBRARY, PLAYLIST):
        calls = []
        host = SimpleNamespace(
            _classic_active=True,
            _classic_context=lambda scope=context: scope,
            _run_classic_mode=lambda action, scope, received=calls: received.append((
                action,
                scope,
            )),
        )
        event = SimpleNamespace(
            GetKeyCode=lambda: wx.WXK_F5,
            ControlDown=lambda: True,
            AltDown=lambda: True,
            ShiftDown=lambda: True,
        )
        PlayerClassicModeMixin._on_winamp_char_hook(host, event)
        assert calls == [("chapters", context)]
