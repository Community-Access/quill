"""Import OPML's podcast chooser, driven the way a keyboard user drives it."""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.podcasts.models import PodcastShow  # noqa: E402
from quill.core.podcasts.subscriptions import PodcastLibrary  # noqa: E402

OPML = """<?xml version="1.0"?>
<opml version="2.0"><body>
  <outline text="News">
    <outline text="CBC Front Burner" type="rss" xmlUrl="https://cbc.example/frontburner"/>
    <outline text="CBC The Current" type="rss" xmlUrl="https://cbc.example/current"/>
  </outline>
  <outline text="Tech">
    <outline text="Accessible Podcast" type="rss" xmlUrl="https://a11y.example/feed"/>
    <outline text="Followed Show" type="rss" xmlUrl="https://followed.example/feed"/>
  </outline>
  <outline text="Blind Abilities" type="rss" xmlUrl="https://blind.example/feed"/>
</body></opml>
"""


class _Tasks:
    """A task manager that runs work when told to, on the calling thread."""

    def __init__(self, *, deferred: bool = False) -> None:
        self.deferred = deferred
        self.pending: list[tuple[Any, Any, Any]] = []

    def submit(self, _name: str, func: Any, on_success: Any = None, on_failure: Any = None):
        self.pending.append((func, on_success, on_failure))
        if not self.deferred:
            self.run()

    def run(self) -> None:
        while self.pending:
            func, ok, failed = self.pending.pop(0)
            try:
                outcome = func()
            except Exception as error:  # noqa: BLE001
                failed(None, error)
            else:
                ok(None, outcome)


class _Key:
    def __init__(self, code: int, *, ctrl: bool = False, shift: bool = False) -> None:
        self.code, self.ctrl, self.shift = code, ctrl, shift
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self.code

    def GetUnicodeKey(self) -> int:  # noqa: N802
        return self.code

    def ControlDown(self) -> bool:  # noqa: N802
        return self.ctrl

    def ShiftDown(self) -> bool:  # noqa: N802
        return self.shift

    def AltDown(self) -> bool:  # noqa: N802
        return False

    def HasAnyModifiers(self) -> bool:  # noqa: N802
        return self.ctrl or self.shift

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


class _Later:
    """wx.CallLater, fired by the test rather than by a running event loop."""

    queue: list[_Later] = []

    def __init__(self, _ms: int, func: Any, *args: Any) -> None:
        self.func, self.args, self.running = func, args, True
        _Later.queue.append(self)

    def IsRunning(self) -> bool:  # noqa: N802 - wx's name
        return self.running

    def Restart(self, _ms: int | None = None) -> None:  # noqa: N802
        self.running = True

    def Stop(self) -> None:  # noqa: N802
        self.running = False


def _fire() -> None:
    """Run every timer that is due, and those they start, until none is left."""
    while _Later.queue:
        later = _Later.queue.pop(0)
        if later.running:
            later.running = False
            later.func(*later.args)


@pytest.fixture
def window(wx_session_app, tmp_path, monkeypatch):
    from types import SimpleNamespace

    from quill.ui.podcasts.opml_import_dialog import OpmlImportDialog

    _Later.queue = []
    monkeypatch.setattr(wx, "CallLater", _Later)

    path = tmp_path / "subscriptions.opml"
    path.write_text(OPML, encoding="utf-8")
    spoken: list[str] = []
    library = PodcastLibrary(
        shows=[
            PodcastShow(id="f1", title="Followed Show", feed_url="https://followed.example/feed")
        ]
    )
    made: list[Any] = []

    def build(tasks: _Tasks | None = None) -> Any:
        host = SimpleNamespace(
            frame=None, _wx=wx, _announce=spoken.append, _task_manager=tasks or _Tasks()
        )
        dialog = OpmlImportDialog(
            None,
            host=host,
            library=library,
            path=path,
            task_manager=tasks or _Tasks(),
            safe_mode=False,
            announce_cb=spoken.append,
        )
        dialog._check_feeds.SetValue(False)
        dialog.spoken = spoken
        dialog.library = library
        made.append(dialog)
        return dialog

    yield build
    for dialog in made:
        if dialog.frame:
            dialog.frame.Destroy()


def _rows(dialog: Any) -> list[str]:
    box = dialog._chooser.list
    return [box.GetString(i) for i in range(box.GetCount())]


def _pump_until(predicate: Any) -> None:
    _fire()
    assert predicate()


def test_the_list_arrives_with_every_new_show_included_and_says_so(window) -> None:
    dialog = window()
    _fire()  # the opening sentence waits for the reader to read the first row
    rows = _rows(dialog)
    assert rows[0] == "Included: CBC Front Burner, in News"
    assert "Left out: Followed Show, in Tech, already followed" in rows
    assert dialog.focus_target() is dialog._chooser.list
    assert dialog._chooser.list.GetSelection() == 0
    assert dialog._start_btn.GetLabel() == "&Import 4 Podcasts"
    assert dialog.spoken[-1].startswith("Importing 4 of 4 podcasts into 2 folders.")
    assert dialog.spoken[-1].endswith("Enter imports; Space leaves one out.")
    # The file has folders, so the folder chooser is there.
    assert dialog._chooser.folder.IsShown()


def test_space_toggles_the_focused_row_and_speaks_the_count(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    key = _Key(wx.WXK_SPACE)
    chooser._on_list_key(key)
    assert not key.skipped
    assert _rows(dialog)[0] == "Left out: CBC Front Burner, in News"
    before = list(dialog.spoken)
    _fire()  # after the reader's re-read of the changed row, not over it
    assert dialog.spoken[len(before) :] == ["Left out. 3 of 4 included."]
    assert dialog._start_btn.GetLabel() == "&Import 3 Podcasts"
    assert chooser.summary.GetLabel() == "Importing 3 of 4 podcasts into 2 folders."


def test_ctrl_a_and_ctrl_shift_a_include_and_leave_out_everything_shown(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser._on_list_key(_Key(ord("A"), ctrl=True, shift=True))
    _fire()
    assert dialog.spoken[-1] == "Left out all 4."
    assert all(not row.startswith("Included") for row in _rows(dialog))
    chooser._on_list_key(_Key(ord("A"), ctrl=True))
    _fire()
    # Every row that can be included is, the show already followed too.
    assert dialog.spoken[-1] == "Included all 4. 1 show you follow filed here too."
    chooser.invert_btn.ProcessWindowEvent(
        wx.CommandEvent(wx.EVT_BUTTON.typeId, chooser.invert_btn.GetId())
    )
    _fire()
    assert dialog.spoken[-1] == "Inverted. 0 of 4 included."
    assert _rows(dialog)[-1] == "Left out: Followed Show, in Tech, already followed"


def test_the_filter_narrows_live_speaks_once_paused_and_buttons_say_these(window) -> None:
    dialog = window()
    _fire()
    chooser = dialog._chooser
    before = len(dialog.spoken)
    chooser.filter.SetValue("cbc")  # EVT_TEXT, as typing sends
    assert _rows(dialog) == [
        "Included: CBC Front Burner, in News",
        "Included: CBC The Current, in News",
    ]
    assert len(dialog.spoken) == before  # nothing spoken per keystroke
    assert chooser._speak_later is not None
    assert chooser.include_btn.GetLabel() == "Include &All These"
    assert chooser.leave_btn.GetLabel() == "&Leave All These Out"
    _pump_until(lambda: len(dialog.spoken) > before)
    assert dialog.spoken[-1] == "2 podcasts match."
    chooser.leave_btn.ProcessWindowEvent(
        wx.CommandEvent(wx.EVT_BUTTON.typeId, chooser.leave_btn.GetId())
    )
    _fire()
    assert dialog.spoken[-1] == "Left out the 2 podcasts shown. 2 of 4 included."
    # The summary counts the whole import, not the filtered view.
    assert chooser.summary.GetLabel() == "Importing 2 of 4 podcasts into 1 folder."


def test_escape_clears_a_filter_before_it_closes_anything(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser.filter.SetValue("cbc")
    key = _Key(wx.WXK_ESCAPE)
    chooser._on_filter_key(key)
    assert not key.skipped
    assert chooser.filter.GetValue() == ""
    assert len(_rows(dialog)) == 5
    assert dialog.spoken[-1] == "Filter cleared. Showing all 5 podcasts."
    assert chooser._speak_later is None
    again = _Key(wx.WXK_ESCAPE)
    chooser._on_filter_key(again)
    assert again.skipped  # an empty filter lets Escape close the window


def test_down_arrow_from_the_filter_goes_into_the_list(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser.filter.SetValue("accessible")
    key = _Key(wx.WXK_DOWN)
    chooser._on_filter_key(key)
    assert not key.skipped
    assert chooser.list.GetSelection() == 0


def test_the_folder_chooser_narrows_to_one_folder(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    labels = [chooser.folder.GetString(i) for i in range(chooser.folder.GetCount())]
    assert labels == ["All folders", "News, 2 podcasts", "Tech, 2 podcasts"]
    chooser.folder.SetSelection(1)
    chooser._on_folder(None)
    assert len(_rows(dialog)) == 2
    chooser.set_shown(False)
    _fire()
    assert dialog.spoken[-1] == "Left out the 2 podcasts shown. 2 of 4 included."


def test_typing_a_letter_in_the_list_jumps_to_a_title(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser._on_list_char(_Key(ord("b")))
    assert _rows(dialog)[chooser.list.GetSelection()].startswith("Included: Blind Abilities")


def test_import_with_nothing_included_explains_instead_of_importing(window) -> None:
    dialog = window()
    dialog._chooser.set_shown(False)
    dialog._on_start(None)
    assert not dialog._running
    assert dialog.spoken[-1].startswith("Nothing is included, so there is nothing to import.")
    assert len(dialog.library.shows) == 1


def test_import_brings_only_what_is_included(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser.filter.SetValue("cbc")
    chooser.set_shown(False)
    chooser._on_list_key(_Key(wx.WXK_RETURN))  # Enter in the list imports
    _pump_until(lambda: not dialog._running)
    assert dialog._chooser.imported
    titles = sorted(show.title for show in dialog.library.shows)
    assert titles == ["Accessible Podcast", "Blind Abilities", "Followed Show"]
    assert "News" not in {folder.name for folder in dialog.library.folders}
    assert any("You left out 2." in said for said in dialog.spoken)
    chooser.toggle_focused()
    assert dialog.spoken[-1] == "This file has been imported; the list is read-only now."
    # Ctrl+I (the window menu's Import file) and Enter do not import it twice.
    shows = len(dialog.library.shows)
    dialog._on_start(None)
    chooser._on_list_key(_Key(wx.WXK_RETURN))
    _fire()
    assert len(dialog.library.shows) == shows
    assert dialog.spoken[-1] == "This file has been imported; the list is read-only now."


def test_enter_before_the_file_is_read_imports_everything_once_it_is(window) -> None:
    tasks = _Tasks(deferred=True)
    dialog = window(tasks)
    assert dialog._chooser.list.GetCount() == 0
    dialog._on_start(None)
    assert dialog._running
    tasks.run()
    _pump_until(lambda: not dialog._running)
    assert len(dialog.library.shows) == 5


def test_space_ends_a_type_ahead_search_rather_than_joining_it(window) -> None:
    dialog = window()
    chooser = dialog._chooser
    chooser._on_list_char(_Key(ord("b")))
    chooser._on_list_key(_Key(wx.WXK_SPACE))
    assert chooser._typed == ""
    assert _rows(dialog)[chooser.list.GetSelection()].startswith("Left out: Blind Abilities")


def test_moving_into_the_list_drops_a_pending_count(window) -> None:
    dialog = window()
    _fire()
    chooser = dialog._chooser
    chooser.filter.SetValue("cbc")
    before = len(dialog.spoken)
    chooser._on_filter_key(_Key(wx.WXK_DOWN))
    _fire()
    assert len(dialog.spoken) == before  # the rows say what the filter found
    chooser.filter.SetValue("zzz")
    chooser._on_filter_key(_Key(wx.WXK_DOWN))
    assert dialog.spoken[-1] == "No podcasts match."
