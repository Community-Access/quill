"""Tools > AI > Describe in QUILL Lite: the four handlers, called (#2282).

Every test calls a handler through a lambda, because the coverage gate
(``quill.tools.lite_command_coverage``) looks for the call in the source. What
is faked is below the handlers: the capture (no screen is grabbed in a test),
the reading of text, the worker (run in place), the consent question and the
AI service. What is exercised is the order the module promises -- capture,
gates, request, answer -- and that the capture never outlives the request.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.platform.windows.describe_capture import Captured
from quill.platform.windows.screen_capture import ScreenCaptureError


class _Service:
    """A seeing connection whose picture requests are recorded."""

    signed_in = True
    own_key_active = False
    chatgpt_active = True
    direct = True

    def __init__(self, *, answer: str = "A settings window. It has two tabs.", error: str = ""):
        self.answer = answer
        self.error = error
        self.images: list[tuple[Path, str, bool]] = []

    def refresh_limits(self, on_done=None):
        pass

    def unavailable_reason(self, feature=""):
        return ""

    def describe_image(self, path, question, *, on_done, on_error, **_kw):
        self.images.append((Path(path), question, Path(path).exists()))
        if self.error:
            on_error(self.error)
        else:
            on_done(self.answer)


class _Result:
    """Stands in for the AI Result window and records what it was given."""

    made: list[dict] = []

    def __init__(self, *args, **kwargs):
        type(self).made.append(kwargs)

    def Show(self):  # noqa: N802 - wx API shape
        pass

    def Raise(self):  # noqa: N802 - wx API shape
        pass

    def SetFocus(self):  # noqa: N802 - wx API shape
        pass

    def Bind(self, *_a, **_k):  # noqa: N802 - wx API shape
        pass


@pytest.fixture
def describe(monkeypatch, tmp_path):
    """The machinery under the four handlers, faked; returns its record."""
    import quill.platform.windows.describe_capture as capture_module
    import quill.ui.describe_screen_commands as commands
    import quill.ui.hosted_ai_pad as pad
    import quill.ui.hosted_ai_picture_consent as consent

    state: dict = {"consent": True, "text": "", "captured": [], "error": None, "own_file": None}

    def fake_capture(mode):
        if state["error"] is not None:
            raise state["error"]
        if state["own_file"] is not None:
            made = Captured(mode, state["own_file"], state["own_file"].name, temporary=False)
        else:
            folder = tmp_path / f"quill-describe-{len(state['captured'])}"
            folder.mkdir()
            path = folder / "capture.png"
            path.write_bytes(b"\x89PNG pixels")
            made = Captured(
                mode,
                path,
                "Settings (Control Panel)",
                focus_role="button" if mode == "focus" else "",
                focus_name="Apply" if mode == "focus" else "",
            )
        state["captured"].append(made)
        return made

    def run_now(name, func, *, on_success, on_failure):
        try:
            result = func()
        except Exception as error:  # noqa: BLE001 - the worker's own contract
            on_failure(name, error)
            return
        on_success(name, result)

    monkeypatch.setattr(capture_module, "capture", fake_capture)
    monkeypatch.setattr(commands, "_read_text", lambda _path: state["text"])
    monkeypatch.setattr(commands, "_submit", run_now)
    monkeypatch.setattr(commands, "_call_after", lambda func, *args: func(*args))
    monkeypatch.setattr(consent, "ask_picture_consent", lambda *_a: state["consent"])
    _Result.made = []
    monkeypatch.setattr(pad, "AiResultFrame", _Result)
    return state


def _window(lite_window, monkeypatch, service):
    win = lite_window("text")
    monkeypatch.setattr(win, "_ai_service", lambda: service)
    monkeypatch.setattr(win, "_safe_mode", False, raising=False)
    return win


def test_describe_the_active_window_says_a_summary_and_shows_the_whole_answer(
    lite_window, describe, monkeypatch
):
    service = _Service()
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_window())(win)

    assert len(service.images) == 1
    path, question, existed = service.images[0]
    assert existed, "the capture must exist while the request runs"
    assert "the active window" in question
    assert "Settings (Control Panel)" in question
    assert not path.exists(), "the capture is deleted once the answer is back"
    assert "A settings window." in win.announcements
    shown = _Result.made[-1]
    assert shown["title"] == "Describe the Active Window"
    assert "written by AI" in shown["text"]
    assert "It has two tabs." in shown["text"]
    assert shown["on_replace"] is None
    assert shown["on_save"] is not None


def test_a_screen_of_text_is_read_here_first_and_the_ai_is_told_not_to_invent_it(
    lite_window, describe, monkeypatch
):
    describe["text"] = " ".join(f"word{n}" for n in range(60))
    service = _Service()
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_screen())(win)

    _path, question, _existed = service.images[0]
    assert "the whole screen" in question
    assert "do not transcribe" in question
    text = _Result.made[-1]["text"]
    assert text.startswith("Text read on this computer")
    assert text.index("word59") < text.index("written by AI")
    assert any(said.startswith("Mostly text, 60 words.") for said in win.announcements)


def test_describe_the_focused_item_tells_the_ai_what_the_tree_says(
    lite_window, describe, monkeypatch
):
    service = _Service(answer="An Apply button, greyed out.")
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_focus())(win)

    _path, question, _existed = service.images[0]
    assert "the item that has focus" in question
    assert 'button "Apply"' in question
    assert _Result.made[-1]["title"] == "Describe the Focused Item"


def test_an_empty_clipboard_is_a_sentence_and_nothing_is_sent(lite_window, describe, monkeypatch):
    describe["error"] = ScreenCaptureError("The clipboard holds no picture. Copy a picture.")
    service = _Service()
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_clipboard_picture())(win)

    assert service.images == []
    assert "The clipboard holds no picture. Copy a picture." in win.announcements
    assert _Result.made == []


def test_a_copied_picture_file_is_described_and_never_deleted(
    lite_window, describe, monkeypatch, tmp_path
):
    own = tmp_path / "holiday.png"
    own.write_bytes(b"\x89PNG mine")
    describe["own_file"] = own
    service = _Service(answer="A beach at sunset.")
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_clipboard_picture())(win)

    assert service.images[0][0] == own
    assert own.exists(), "the person's own file is theirs"
    assert _Result.made[-1]["title"] == "Describe the Clipboard Picture"


def test_saying_no_to_the_picture_consent_sends_nothing_and_keeps_nothing(
    lite_window, describe, monkeypatch
):
    describe["consent"] = False
    service = _Service()
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_window())(win)

    assert service.images == []
    assert not describe["captured"][0].path.exists()
    assert "Nothing was sent." in win.announcements


def test_a_failed_request_is_said_and_the_capture_is_still_deleted(
    lite_window, describe, monkeypatch
):
    service = _Service(error="The AI could not be reached.")
    win = _window(lite_window, monkeypatch, service)

    (lambda w: w.cmd_describe_screen())(win)

    assert "The AI could not be reached." in win.announcements
    assert not describe["captured"][0].path.exists()
    assert _Result.made == []


def test_safe_mode_captures_nothing(lite_window, describe, monkeypatch):
    service = _Service()
    win = _window(lite_window, monkeypatch, service)
    monkeypatch.setattr(win, "_safe_mode", True, raising=False)

    (lambda w: w.cmd_describe_window())(win)

    assert describe["captured"] == []
    assert service.images == []
    assert any("Safe Mode" in said for said in win.announcements)


def test_with_ai_switched_off_nothing_is_captured(lite_window, describe, monkeypatch):
    service = _Service()
    win = _window(lite_window, monkeypatch, service)
    monkeypatch.setattr(win.app, "feature_enabled", lambda area: area != "hosted_ai")

    (lambda w: w.cmd_describe_focus())(win)

    assert describe["captured"] == []
    assert service.images == []


def test_a_connection_that_cannot_see_sends_nothing_and_deletes_the_capture(
    lite_window, describe, monkeypatch
):
    service = _Service()
    win = _window(lite_window, monkeypatch, service)
    monkeypatch.setattr(win, "_ai_capable", lambda capability: capability != "pictures")

    (lambda w: w.cmd_describe_window())(win)

    assert service.images == []
    assert not describe["captured"][0].path.exists()


def test_save_picture_writes_the_pixels_only_when_asked(
    lite_window, describe, monkeypatch, tmp_path
):
    import wx

    import quill.ui.dialog_contract as contract

    service = _Service()
    win = _window(lite_window, monkeypatch, service)
    (lambda w: w.cmd_describe_window())(win)
    target = tmp_path / "kept"

    class _Dialog:
        def __init__(self, *_a, **_k):
            pass

        def GetPath(self):  # noqa: N802 - wx API shape
            return str(target)

        def Destroy(self):  # noqa: N802 - wx API shape
            pass

    monkeypatch.setattr(wx, "FileDialog", _Dialog)
    monkeypatch.setattr(contract, "show_modal_dialog", lambda _d, _t: wx.ID_OK)

    _Result.made[-1]["on_save"]()

    assert (tmp_path / "kept.png").read_bytes() == b"\x89PNG pixels"
    assert "Picture saved as kept.png." in win.announcements
