"""Add an Audiobook Collection, driven through each app's own handler.

Quill Cast's handler (``CastLibraryActionsMixin.open_audiobook_collections``)
adds to the library its window holds; Quill Radio's
(``audiobook_collections_wiring.open_collections``) adds to the shared file.
Both are called directly, with the network answered by a fake and the two
windows answered by recorders -- including Cancel, which is the branch people
forget to write.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.apps.podcasts_library_actions import CastLibraryActionsMixin
from quill.core.podcasts import audiobook_collections as core
from quill.core.podcasts.audiobook_collections import (
    AudiobookCollection,
    AudiobookCollectionsError,
    CollectionFile,
    CollectionIndex,
)
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui.podcasts import audiobook_collections_command as command
from quill.ui.radio import audiobook_collections_wiring

wx = pytest.importorskip("wx")

OPML = """<?xml version="1.0" encoding="utf-8"?>
<opml version="2.0"><body><outline text="Children's Classics">
  <outline type="rss" text="The Secret Garden" xmlUrl="https://librivox.org/rss/56"/>
  <outline type="rss" text="Peter Pan" xmlUrl="https://librivox.org/rss/71"/>
  <outline type="rss" text="Heidi" xmlUrl="https://librivox.org/rss/90"/>
</outline></body></opml>
"""

CLASSICS = AudiobookCollection(
    "childrens-classics", "Children's Classics", "Stories.", 3, "childrens-classics.opml"
)


class SyncTasks:
    """Runs each task at once, on this thread, and delivers like the real one."""

    def __init__(self) -> None:
        self.names: list[str] = []

    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any, **_k: Any) -> None:
        self.names.append(name)
        try:
            result = func()
        except Exception as error:  # noqa: BLE001
            on_failure(name, error)
        else:
            on_success(name, result)


class Host:
    """What both apps' frames give the command."""

    def __init__(self, frame: Any) -> None:
        self.frame = frame
        self._safe_mode = False
        self._task_manager = SyncTasks()
        self.said: list[str] = []

    def _announce(self, message: str, **_kwargs: Any) -> None:
        self.said.append(message)


class CastHost(Host, CastLibraryActionsMixin):
    def __init__(self, frame: Any) -> None:
        super().__init__(frame)
        self._podcast_library = PodcastLibrary()
        self.saves = 0

    def _save_podcast_library(self) -> None:
        self.saves += 1


@pytest.fixture
def frame(wx_session_app: Any, wx_call_after: Any) -> Any:
    wx_call_after()  # announcements made "after focus" are made at once here
    window = wx.Frame(None)
    yield window
    window.Destroy()


@pytest.fixture
def site(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The collections site, answered here; ``fail`` makes it unreachable."""
    state: dict[str, Any] = {"fail": False, "fetched": []}

    def load_index(*, safe_mode: bool = False) -> CollectionIndex:
        state["fetched"].append("index")
        if state["fail"]:
            raise AudiobookCollectionsError("could not fetch https://... [Errno 11001]")
        return CollectionIndex((CLASSICS,))

    def load_collection(collection: AudiobookCollection, *, safe_mode: bool = False):
        state["fetched"].append(collection.file_name)
        return CollectionFile(collection, OPML)

    monkeypatch.setattr(core, "load_index", load_index)
    monkeypatch.setattr(core, "load_collection", load_collection)
    return state


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The two windows: which collection is chosen, and what the question gets."""
    state: dict[str, Any] = {"choose": True, "confirm": True, "questions": []}

    def choose(_host: Any, index: CollectionIndex) -> AudiobookCollection | None:
        return index.collections[0] if state["choose"] else None

    def confirm(_host: Any, question: str) -> bool:
        state["questions"].append(question)
        return bool(state["confirm"])

    monkeypatch.setattr(command, "choose_collection", choose)
    monkeypatch.setattr(command, "confirm_adding", confirm)
    monkeypatch.setattr(
        "quill.ui.podcasts.new_feed_check.start_new_feed_check",
        lambda host, ids, **_k: state.setdefault("checked", list(ids)),
    )
    return state


# -- Quill Cast ------------------------------------------------------------------


def test_cast_adds_the_new_books_and_says_one_line(frame, site, answers) -> None:
    host = CastHost(frame)
    host._podcast_library.shows.append(
        PodcastShow(id="pp", title="Peter Pan", feed_url="https://librivox.org/rss/71")
    )
    host.open_audiobook_collections()
    assert answers["questions"][0].startswith("Add 2 audiobooks from Children's Classics?")
    assert host.said == ["Added 2 audiobooks from Children's Classics. 1 was already in your list."]
    assert len(host._podcast_library.shows) == 3
    assert host.saves == 1
    assert len(answers["checked"]) == 2


def test_cast_cancel_at_the_question_adds_nothing(frame, site, answers) -> None:
    answers["confirm"] = False
    host = CastHost(frame)
    host.open_audiobook_collections()
    assert answers["questions"]
    assert host._podcast_library.shows == []
    assert host.saves == 0
    assert host.said == []


def test_cast_says_so_when_every_book_is_already_there(frame, site, answers) -> None:
    host = CastHost(frame)
    host.open_audiobook_collections()
    host.said.clear()
    host.open_audiobook_collections()
    assert len(answers["questions"]) == 1  # not asked the second time
    assert host.said == ["You already have all 3 audiobooks from Children's Classics."]


def test_safe_mode_reads_nothing(frame, site, answers) -> None:
    host = CastHost(frame)
    host._safe_mode = True
    host.open_audiobook_collections()
    assert site["fetched"] == []
    assert host.said == ["Audiobook collections are off in Safe Mode."]


def test_an_unreachable_site_is_said_plainly(frame, site, answers) -> None:
    site["fail"] = True
    host = CastHost(frame)
    host.open_audiobook_collections()
    assert host.said == [
        "The audiobook collections could not be read. Check your internet connection and try again."
    ]
    assert "http" not in host.said[0]


# -- Quill Radio -----------------------------------------------------------------


def test_radio_adds_to_the_shared_file(frame, site, answers, quill_data_dir: Path) -> None:
    library = PodcastLibrary()
    library.shows.append(PodcastShow(id="h", title="Heidi", feed_url="https://librivox.org/rss/90"))
    save_library(quill_data_dir, library)
    host = Host(frame)
    audiobook_collections_wiring.open_collections(host)
    assert host.said == ["Added 2 audiobooks from Children's Classics. 1 was already in your list."]
    saved = load_library(quill_data_dir)
    assert sorted(show.feed_url for show in saved.shows) == [
        "https://librivox.org/rss/56",
        "https://librivox.org/rss/71",
        "https://librivox.org/rss/90",
    ]


def test_radio_cancel_at_the_question_saves_nothing(
    frame, site, answers, quill_data_dir: Path
) -> None:
    answers["confirm"] = False
    host = Host(frame)
    audiobook_collections_wiring.open_collections(host)
    assert answers["questions"]
    assert load_library(quill_data_dir).shows == []
    assert host.said == []


def test_radio_cancel_at_the_list_reads_no_collection(
    frame, site, answers, quill_data_dir: Path
) -> None:
    answers["choose"] = False
    host = Host(frame)
    audiobook_collections_wiring.open_collections(host)
    assert site["fetched"] == ["index"]
    assert answers["questions"] == []
    assert host.said == []


# -- the two windows themselves ----------------------------------------------------


def test_the_list_window_offers_every_collection_and_returns_the_choice(frame) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # without a provider, SetHelpText stores nothing
    other = AudiobookCollection("sf", "Science Fiction", "Other worlds.", 50, "sf.opml")
    host = Host(frame)
    seen: dict[str, Any] = {}

    def show(dialog: Any, label: str) -> int:
        listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        seen["rows"] = list(listbox.GetStrings())
        seen["help"] = (dialog.GetHelpText(), listbox.GetHelpText())
        seen["label"] = label
        listbox.SetSelection(1)
        return wx.ID_OK

    host._show_modal_dialog = show
    chosen = command.choose_collection(host, CollectionIndex((CLASSICS, other), from_cache=True))
    assert chosen is other
    assert seen["rows"] == [CLASSICS.label, "Science Fiction, 50 books. Other worlds."]
    assert all(seen["help"])
    assert seen["label"] == "Add an Audiobook Collection"


def test_the_list_window_cancel_returns_nothing(frame) -> None:
    host = Host(frame)
    host._show_modal_dialog = lambda _dialog, _label: wx.ID_CANCEL
    assert command.choose_collection(host, CollectionIndex((CLASSICS,))) is None


@pytest.mark.parametrize(("answer", "expected"), [(wx.ID_OK, True), (wx.ID_CANCEL, False)])
def test_the_question_is_add_or_cancel(frame, answer: int, expected: bool) -> None:
    host = Host(frame)
    asked: list[str] = []

    def show(dialog: Any, label: str) -> int:
        asked.append(dialog.GetMessage())
        return answer

    host._show_modal_dialog = show
    assert command.confirm_adding(host, "Add 3 audiobooks?") is expected
    assert asked == ["Add 3 audiobooks?"]
