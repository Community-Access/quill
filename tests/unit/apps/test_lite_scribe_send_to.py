"""Explorer's Send To > Convert with Scribe for Documents, in QUILL Lite (PRD 8.10)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.apps import lite_cli, lite_scribe_send_to
from quill.core.lite import inbox


def test_the_scribe_flag_turns_the_files_into_files_to_convert() -> None:
    paths, mode, check, new_instance, scribe = lite_cli.parse_args(["--scribe", "a.pdf", "b.docx"])
    assert [p.name for p in paths] == ["a.pdf", "b.docx"] and scribe
    assert (mode, check, new_instance) == (None, False, False)
    assert lite_cli.parse_args(["a.txt"])[4] is False


def test_a_sent_file_is_asked_for_as_a_scribe_file_and_opens_no_window(tmp_path: Path) -> None:
    lines = inbox.request_lines([tmp_path / "a.pdf"], None, scribe=True)
    assert lines == [f"{inbox.SCRIBE_PREFIX}{(tmp_path / 'a.pdf').resolve()}"]
    assert inbox.NEW_DEFAULT not in lines  # nothing is opened: the dialog is the answer
    directory = tmp_path / "inbox"
    directory.mkdir()
    assert inbox.post_request([tmp_path / "a.pdf"], None, directory=directory, scribe=True)
    assert inbox.read_requests(directory) == lines


class _App(lite_scribe_send_to.LiteScribeSendToMixin):
    def __init__(self, *, on: bool = True) -> None:
        self.on = on
        self.shell = None
        self.said: list[str] = []
        self.voice = type("V", (), {"speak": lambda _s, text: self.said.append(text)})()

    def feature_enabled(self, _area: str) -> bool:
        return self.on


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The timers the mixin sets, the dialogs it opens, and what is in front."""
    seen: dict[str, Any] = {"timers": [], "converted": [], "active": None}
    monkeypatch.setattr(
        lite_scribe_send_to.wx,
        "CallLater",
        lambda ms, fn, *a: seen["timers"].append((ms, fn)),
    )
    monkeypatch.setattr(lite_scribe_send_to.wx, "GetActiveWindow", lambda: seen["active"])
    controller = type(
        "C", (), {"convert_files": lambda _s, paths: seen["converted"].append(paths)}
    )()
    monkeypatch.setattr("quill.apps.lite_window_scribe.lite_controller", lambda _app: controller)
    return seen


def test_files_sent_together_open_one_convert_dialog(sent: dict[str, Any]) -> None:
    app = _App()
    for name in ("a.pdf", "b.docx", "a.pdf"):
        app.scribe_send_to_request(Path(name))
    assert [ms for ms, _fn in sent["timers"]] == [lite_scribe_send_to.GATHER_MS]  # one wait
    sent["timers"][0][1]()
    assert sent["converted"] == [[Path("a.pdf"), Path("b.docx")]]
    assert app.said == []  # the dialog's own title is the screen reader's to say


def test_a_dialog_that_is_open_holds_the_request_and_says_so_once(
    sent: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    class Modal:
        def IsModal(self) -> bool:  # noqa: N802 - wx API shape
            return True

        def GetTitle(self) -> str:  # noqa: N802 - wx API shape
            return "Preferences"

    monkeypatch.setattr(lite_scribe_send_to.wx, "Dialog", Modal)
    sent["active"] = Modal()
    app = _App()
    app.scribe_send_to_request(Path("a.pdf"))
    for _ in range(3):  # the gather wait, then two retries, all blocked
        _ms, run = sent["timers"].pop(0)
        run()
    assert sent["converted"] == []
    assert app.said == ["Convert with Scribe for Documents is waiting until you close Preferences."]
    assert [ms for ms, _fn in sent["timers"]] == [lite_scribe_send_to.RETRY_MS]
    sent["active"] = None  # closed: the same request goes ahead
    sent["timers"].pop(0)[1]()
    assert sent["converted"] == [[Path("a.pdf")]]


def test_with_the_area_off_nothing_is_sent_and_it_says_how_to_turn_it_on(
    sent: dict[str, Any],
) -> None:
    app = _App(on=False)
    app.scribe_send_to_request(Path("a.pdf"))
    sent["timers"][0][1]()
    assert sent["converted"] == []
    assert app.said == [
        "Scribe for Documents is off in QUILL Lite, so nothing was sent. "
        "Turn it on in Tools, Customize Features."
    ]
