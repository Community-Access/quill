"""Reopening last session in QUILL Lite: asked about, and answerable in parts.

It reopened everything silently until 2026-09-19, which is right for one file and
wrong for four. These tests drive the real ``QuillLiteApp`` methods with a
duck-typed ``self`` rather than a wx application, because what is under test is
the decision and the bookkeeping -- which files open, what gets remembered, and
what is said -- and none of that needs a window.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pytest

from quill.apps.lite import QuillLiteApp
from quill.apps.lite_window_commands import DocumentCommandsMixin
from quill.core.session_restore import (
    ASK_ALWAYS,
    ASK_NEVER,
    ASK_WHEN_IT_MATTERS,
    SessionEntry,
)
from quill.ui.session_restore_dialog import SessionRestoreAnswer


@dataclass
class _Settings:
    session_files: list[str] = field(default_factory=list)
    session_restore_ask: str = "when_it_matters"
    restore_session: bool = True
    session_active_file: str = ""


@dataclass
class _Frame:
    path: Path | None


class _Voice:
    def __init__(self) -> None:
        self.said: list[str] = []

    def speak(self, text: str) -> None:
        self.said.append(text)


class _App:
    """Enough of ``QuillLiteApp`` for the session methods to run."""

    def __init__(self, files: list[str]) -> None:
        self.settings = _Settings(session_files=list(files))
        self.voice = _Voice()
        self.shell = object()
        self.opened: list[Path] = []
        self.saved = 0
        self.queued = 0
        self.frames: list[_Frame] = []
        self.active_frame: _Frame | None = None
        self.focused: list[_Frame] = []

    def open_path(self, path: Path) -> bool:
        self.opened.append(Path(path))
        frame = _Frame(Path(path))
        self.frames.append(frame)
        self.active_frame = frame  # as focus_frame does: the newest is in front
        return True

    def _frame_for(self, path: Path) -> _Frame | None:
        return next((f for f in self.frames if f.path == Path(path)), None)

    def focus_frame(self, frame: _Frame) -> None:
        self.focused.append(frame)
        self.active_frame = frame

    def save_settings(self) -> None:
        self.saved += 1

    def _queue_settings_save(self) -> None:
        self.queued += 1

    # The three methods under test, taken from the real class.
    choose_session_documents = QuillLiteApp.choose_session_documents
    _open_session_entries = QuillLiteApp._open_session_entries
    _restore_session = QuillLiteApp._restore_session
    remember_session = QuillLiteApp.remember_session
    _focus_last_active = QuillLiteApp._focus_last_active


@pytest.fixture
def three(tmp_path: Path) -> list[str]:
    paths = []
    for name in ("one.txt", "two.md", "three.rtf"):
        target = tmp_path / name
        target.write_text("x", encoding="utf-8")
        paths.append(str(target))
    return paths


class _Asked(list):  # type: ignore[type-arg]
    """What the dialog was asked, and the ask mode it was asked in."""

    def __init__(self) -> None:
        super().__init__()
        self.modes: list[str] = []
        self.announcers: list = []


def _answer(monkeypatch, answer: SessionRestoreAnswer) -> _Asked:
    """Patch the dialog where ``lite.py`` imports it, and record what it was asked."""
    # A list of what the dialog was shown, carrying the mode it was shown in
    # as an attribute -- a list, because every existing caller compares this
    # against [] or reads its length. The mode decides which half of the
    # Never Ask Again / Ask Me Next Time pair the window offers, so a caller
    # that forgets to pass it greys out the only way back from never.
    asked = _Asked()

    def fake(
        _parent: object,
        entries: tuple[SessionEntry, ...],
        *,
        mode: str = ASK_WHEN_IT_MATTERS,
        announce=None,
    ) -> SessionRestoreAnswer:
        asked.append(entries)
        asked.announcers.append(announce)
        asked.modes.append(mode)
        return answer

    monkeypatch.setattr("quill.ui.session_restore_dialog.ask_session_restore", fake)
    return asked


# --------------------------------------------------------------------------- #
# The launch decision
# --------------------------------------------------------------------------- #


def test_one_file_still_opens_without_a_question(monkeypatch, three: list[str]) -> None:
    app = _App(three[:1])
    asked = _answer(monkeypatch, SessionRestoreAnswer())

    assert app._restore_session() is True

    assert app.opened == [Path(three[0])]
    assert asked == [], "one file that is still there needs no conversation"


def test_three_files_are_asked_about(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    asked = _answer(
        monkeypatch,
        SessionRestoreAnswer(open_paths=(three[0],), remembered=tuple(three)),
    )

    app._restore_session()

    assert len(asked) == 1
    assert len(asked[0]) == 3
    assert app.opened == [Path(three[0])], "only what was chosen"
    # The same window speaks through QUILL Lite's mirrored voice (#4712 row 19).
    assert asked.announcers == [app.voice.speak]


def test_a_missing_file_is_asked_about_even_on_its_own(monkeypatch, tmp_path: Path) -> None:
    here = tmp_path / "here.txt"
    here.write_text("x", encoding="utf-8")
    app = _App([str(here), str(tmp_path / "gone.txt")])
    asked = _answer(monkeypatch, SessionRestoreAnswer(remembered=(str(here),)))

    app._restore_session()

    assert len(asked) == 1, "a file that moved is exactly the case silence hides"


def test_never_ask_reopens_without_a_question(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    app.settings.session_restore_ask = ASK_NEVER
    asked = _answer(monkeypatch, SessionRestoreAnswer())

    app._restore_session()

    assert asked == []
    assert len(app.opened) == 3


def test_always_ask_asks_about_one_file(monkeypatch, three: list[str]) -> None:
    app = _App(three[:1])
    app.settings.session_restore_ask = ASK_ALWAYS
    asked = _answer(monkeypatch, SessionRestoreAnswer(remembered=tuple(three[:1])))

    app._restore_session()

    assert len(asked) == 1


# --------------------------------------------------------------------------- #
# The answers
# --------------------------------------------------------------------------- #


def test_opening_two_of_three_says_so(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    _answer(
        monkeypatch,
        SessionRestoreAnswer(open_paths=(three[0], three[2]), remembered=tuple(three)),
    )

    assert app.choose_session_documents() is True

    assert app.opened == [Path(three[0]), Path(three[2])]
    # Counted against what was *chosen*, not against the whole list: the person
    # picked two and got two, and "Reopened 2 of 3" would read as a failure.
    assert any("Reopened all 2 documents" in said for said in app.voice.said)


def test_a_chosen_file_that_will_not_open_is_counted_out_loud(
    monkeypatch, three: list[str], tmp_path: Path
) -> None:
    """The shortfall is the whole reason the sentence carries numbers."""
    gone = str(tmp_path / "gone.txt")
    app = _App(three)
    _answer(
        monkeypatch,
        SessionRestoreAnswer(open_paths=(three[0], gone), remembered=tuple(three)),
    )

    app.choose_session_documents()

    assert app.opened == [Path(three[0])]
    assert any("Reopened 1 of 2" in said for said in app.voice.said)


def test_not_now_opens_nothing_and_keeps_the_list(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    _answer(
        monkeypatch,
        SessionRestoreAnswer(
            remembered=tuple(three),
            spoken="Nothing reopened. The same documents are offered next time.",
        ),
    )

    assert app.choose_session_documents() is False

    assert app.opened == []
    assert app.settings.session_files == three
    assert any("offered next time" in said for said in app.voice.said)


def test_forgetting_shortens_the_list_and_leaves_the_files(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    _answer(
        monkeypatch,
        SessionRestoreAnswer(
            remembered=(three[0],),
            forgotten=2,
            spoken="Forgot 2 documents. 1 still remembered. The files themselves are untouched.",
        ),
    )

    app.choose_session_documents()

    assert app.settings.session_files == [three[0]]
    assert app.queued == 1, "a Forget that is not saved is a Forget that did not happen"
    assert all(Path(path).is_file() for path in three), "forgetting must not delete"


def test_never_ask_again_writes_the_preference(monkeypatch, three: list[str]) -> None:
    app = _App(three)
    _answer(
        monkeypatch,
        SessionRestoreAnswer(
            open_paths=tuple(three),
            remembered=tuple(three),
            ask_mode=ASK_NEVER,
            spoken="Last session will reopen without asking from now on.",
        ),
    )

    app.choose_session_documents()

    assert app.settings.session_restore_ask == ASK_NEVER


def test_the_window_is_told_which_way_the_preference_is_set(monkeypatch, three: list[str]) -> None:
    """The mode goes *in*, not only out.

    It is what decides which half of the Never Ask Again / Ask Me Next Time pair
    the window offers. A caller that does not pass it leaves the window showing
    the default, so somebody who had pressed Never Ask Again would find the one
    button that undoes it greyed out.
    """
    app = _App(three)
    app.settings.session_restore_ask = ASK_NEVER
    asked = _answer(monkeypatch, SessionRestoreAnswer())

    app.choose_session_documents()

    assert asked.modes == [ASK_NEVER]


def test_ask_me_next_time_puts_never_ask_again_back(monkeypatch, three: list[str]) -> None:
    """The round trip, which is the whole reason the twin exists.

    Never Ask Again used to be the only answer in this window that could not be
    taken back from inside the app: nothing else wrote the preference, and the
    button's help text named a different setting.
    """
    app = _App(three)
    app.settings.session_restore_ask = ASK_NEVER
    _answer(
        monkeypatch,
        SessionRestoreAnswer(
            open_paths=tuple(three),
            remembered=tuple(three),
            ask_mode=ASK_WHEN_IT_MATTERS,
            spoken="You will be asked about last session again when it matters.",
        ),
    )

    app.choose_session_documents()

    assert app.settings.session_restore_ask == ASK_WHEN_IT_MATTERS


def test_remembering_session_stays_synchronous_for_shutdown() -> None:
    app = _App([])
    app.frames = []

    app.remember_session()

    assert app.saved == 1
    assert app.queued == 0


def test_the_document_you_were_in_is_remembered(three: list[str]) -> None:
    """FUX-01: which window you were in, not only which were open."""
    app = _App([])
    app.frames = [_Frame(Path(p)) for p in three]
    app.active_frame = app.frames[1]

    app.remember_session()

    assert app.settings.session_files == three
    assert app.settings.session_active_file == three[1]


def test_reopening_puts_you_back_in_that_document(three: list[str]) -> None:
    """Opening in order leaves the last one in front; the one you were in wins."""
    app = _App(three)
    app.settings.session_restore_ask = ASK_NEVER
    app.settings.session_active_file = three[0]

    app._restore_session()

    assert app.active_frame is not None and app.active_frame.path == Path(three[0])
    assert app.voice.said == []  # the reader says the window it lands in


def test_a_remembered_active_file_that_did_not_open_changes_nothing(
    three: list[str], tmp_path: Path
) -> None:
    app = _App(three)
    app.settings.session_restore_ask = ASK_NEVER
    app.settings.session_active_file = str(tmp_path / "gone.txt")

    app._restore_session()

    assert app.focused == []
    assert app.active_frame is not None and app.active_frame.path == Path(three[-1])


def test_nothing_remembered_says_so_rather_than_opening_an_empty_window(monkeypatch) -> None:
    app = _App([])
    asked = _answer(monkeypatch, SessionRestoreAnswer())

    assert app.choose_session_documents() is False

    assert asked == []
    assert "Nothing was open last time" in app.voice.said[0]


def test_a_remembered_file_that_has_gone_is_not_opened(monkeypatch, tmp_path: Path) -> None:
    gone = str(tmp_path / "gone.txt")
    app = _App([gone])
    _answer(monkeypatch, SessionRestoreAnswer(open_paths=(gone,), remembered=(gone,)))

    app.choose_session_documents()

    assert app.opened == []
    assert any("Opened none" in said for said in app.voice.said)


# --------------------------------------------------------------------------- #
# The command
# --------------------------------------------------------------------------- #


class _Window:
    """The command's way in: a document window that defers to its app."""

    def __init__(self) -> None:
        self.app = _Reached()

    cmd_reopen_last_session = DocumentCommandsMixin.cmd_reopen_last_session


class _Reached:
    def __init__(self) -> None:
        self.calls = 0

    def choose_session_documents(self) -> bool:
        self.calls += 1
        return True


def test_the_command_reaches_the_app() -> None:
    win = _Window()

    win.cmd_reopen_last_session()

    assert win.app.calls == 1
