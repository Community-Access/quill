"""Check Last Recording and Ask About a Moment in QUILL Capture."""

import os
import sys
from pathlib import Path

import pytest
from PIL import Image

from quill.core.capture_review import Moment, verification_path
from quill.core.storage import write_json_atomic

needs_display = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)

VIDEO_CHECK = {
    "state": "Verified",
    "sentence": "Recording saved, 8 seconds.",
    "duration_seconds": 8.0,
    "checks": [{"name": "One video stream", "passed": True, "detail": "1 found (h264)"}],
}
AUDIO_CHECK = {
    "state": "Verified",
    "duration_seconds": 8.0,
    "checks": [{"name": "No video stream", "passed": True, "detail": "0 found (none)"}],
}


class _Tasks:
    def __init__(self):
        self.names = []

    def submit(self, name, work, *, on_success, on_failure):
        self.names.append(name)
        try:
            on_success(name, work())
        except Exception as error:  # noqa: BLE001
            on_failure(name, error)


class _Host:
    _safe_mode = False

    def _ai_switched_on(self):
        return not self._safe_mode

    def __init__(self):
        self.said = []
        self._task_manager = _Tasks()

    def _dialog_parent(self):
        return None

    def _announce(self, message):
        self.said.append(message)


def _video(tmp_path, check):
    video = tmp_path / "take.mp4"
    video.write_bytes(b"not really a video")
    write_json_atomic(verification_path(video), check)
    return video


def _picture(tmp_path, name="m.png"):
    path = tmp_path / name
    image = Image.new("RGB", (32, 24), (0, 0, 0))
    image.paste((255, 255, 255), (4, 4, 20, 16))
    image.save(path)
    return path


@needs_display
def test_a_recording_without_picture_has_no_moments_and_cannot_be_asked_about(
    wx_session_app, wx_call_after, tmp_path, quill_data_dir
):
    from quill.apps.capture_review import RecordingReviewDialog

    wx_call_after()
    host = _Host()
    dialog = RecordingReviewDialog(host, _video(tmp_path, AUDIO_CHECK))
    try:
        assert host._task_manager.names == []  # nothing to read: no picture
        assert not dialog.ask.IsEnabled()
        assert dialog.result.GetValue().startswith("Result: Verified.")
    finally:
        dialog.stop()
        dialog.Destroy()


@needs_display
def test_moments_are_read_listed_and_the_words_looked_for(
    wx_session_app, wx_call_after, tmp_path, quill_data_dir, monkeypatch
):
    import quill.apps.capture_review as review

    wx_call_after()
    picture = _picture(tmp_path)
    moments = [
        Moment(1.0, picture, text="Settings window"),
        Moment(3.0, picture, blank=True),
    ]
    monkeypatch.setattr(review, "read_moments", lambda *_args: moments)
    host = _Host()
    dialog = review.RecordingReviewDialog(host, _video(tmp_path, VIDEO_CHECK))
    try:
        assert host._task_manager.names == ["capture-review-moments"]
        assert dialog.list.GetStrings() == ["0:01, 2 words read", "0:03, blank picture"]
        dialog.terms.SetValue("settings, Exit")
        dialog.look(object())
        report = dialog.result.GetValue()
        assert 'Found "settings" at 0:01.' in report and 'Not found: "Exit".' in report
        assert host.said[-1] == "Not found: Exit."
        facts = dialog.facts()
        assert facts["moments"] == 2 and facts["blank_moments"] == 1
        assert facts["found"] == {"settings": ["0:01"], "Exit": []}
        assert "Settings window" not in repr(facts)  # the screen's words never go to Ask
    finally:
        dialog.stop()
        dialog.Destroy()


@needs_display
def test_nothing_is_sent_without_approval_and_the_approved_frame_is_what_is_sent(
    wx_session_app, wx_call_after, tmp_path, quill_data_dir, monkeypatch
):
    import quill.apps.capture_review as review
    import quill.core.ai.reviewed_picture_alt as core_alt
    import quill.ui.reviewed_picture_alt as ui_alt

    wx_call_after()
    picture = _picture(tmp_path)
    monkeypatch.setattr(review, "read_moments", lambda *_args: [Moment(2.0, picture, text="x")])
    sent, approvals = [], []
    monkeypatch.setattr(
        core_alt, "answer_question", lambda pixels, approval: sent.append(pixels) or "It shows x."
    )

    def approve(host, label, shared, prompt, **_kwargs):
        approvals.append((label, prompt))
        return None if len(approvals) == 1 else object()

    monkeypatch.setattr(ui_alt, "approve_picture_request", approve)
    host = _Host()
    dialog = review.RecordingReviewDialog(host, _video(tmp_path, VIDEO_CHECK))
    try:
        dialog.send()
        assert host.said[-1] == "Type a question first." and not approvals
        dialog.question.SetValue("Is the settings window showing?")
        dialog.send()  # declined
        assert len(approvals) == 1 and sent == []
        assert approvals[0][0].startswith("the moment at 0:02")
        assert "Is the settings window showing?" in approvals[0][1]
        dialog.send()  # approved
        assert len(sent) == 1 and sent[0]
        assert dialog.answer.GetValue() == "It shows x."
        assert host._task_manager.names[-1] == "capture-moment-question"
    finally:
        dialog.stop()
        dialog.Destroy()


@needs_display
def test_closing_deletes_only_the_moments_folder(
    wx_session_app, wx_call_after, tmp_path, quill_data_dir, monkeypatch
):
    import quill.apps.capture_review as review

    wx_call_after()

    def fake_read(_video, _duration, folder, _stop):
        folder.mkdir(parents=True)
        return [Moment(1.0, _picture(folder))]

    monkeypatch.setattr(review, "read_moments", fake_read)
    video = _video(tmp_path, VIDEO_CHECK)
    dialog = review.RecordingReviewDialog(_Host(), video)
    folder = dialog.folder
    assert folder.is_dir()
    dialog.stop()
    dialog.Destroy()
    assert not folder.exists()
    assert video.is_file() and verification_path(video).is_file()


@needs_display
def test_the_window_refuses_while_recording_and_without_a_file(
    wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors
):
    from quill.apps.capture import CaptureFrame
    from quill.apps.capture_review import BUSY, NO_FILE

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    said = []
    monkeypatch.setattr(window, "_announce", lambda message, **_k: said.append(message))
    try:
        window._review_last()
        assert said[-1] == NO_FILE
        window._session = object()
        window._review_last()
        assert said[-1] == BUSY
        window._session = None
        opened = []
        monkeypatch.setattr(window, "_review_last", lambda **kw: opened.append(kw))
        window.cmd_capture_ask_moment()  # Safe Mode: AI is off, nothing opens
        assert opened == []
        bar = window.frame.GetMenuBar()
        labels = [bar.GetMenuLabel(i) for i in range(bar.GetMenuCount())]
        assert labels[-2:] == ["A&I", "&Help"]
    finally:
        window.frame.Close()


@needs_display
def test_ask_reads_the_last_check_and_never_its_path(
    wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors
):
    from quill.apps.capture import CaptureFrame
    from quill.core.ai.app_ask_context import facts_text

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    try:
        assert "no recording has been checked yet" in facts_text(window._app_ask_facts("", ""))
        window._capture_review_facts = {
            "state": "Verified",
            "checks": [{"name": "Length", "passed": True, "detail": str(Path("C:/x/take.mp4"))}],
            "moments": 8,
            "blank_moments": 0,
            "found": {"Save": ["0:03"]},
        }
        text = facts_text(window._app_ask_facts("Did it work?", ""))
        assert "Check result: Verified" in text and "Save: found at 0:03" in text
        assert "C:" not in text
    finally:
        window.frame.Close()


def test_real_frames_are_taken_from_a_generated_video_and_black_is_blank(tmp_path, quill_data_dir):
    import threading

    from quill.apps.capture_review import read_moments
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.stability.safe_subprocess import run_subprocess_safely

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        pytest.skip("FFmpeg is not installed")
    video = tmp_path / "made.mp4"
    run_subprocess_safely(
        [
            ffmpeg,
            "-hide_banner",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x240:rate=10:duration=2",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:size=320x240:rate=10:duration=2",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1[v]",
            "-map",
            "[v]",
            "-pix_fmt",
            "yuv420p",
            "-y",
            str(video),
        ],
        timeout_seconds=120,
        input="",
    )
    if not video.is_file():
        pytest.skip("FFmpeg could not make the test video here")
    moments = read_moments(video, 4.0, tmp_path / "moments", threading.Event())
    assert [m.seconds for m in moments] == [0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75]
    assert all(not m.problem for m in moments)
    assert [m.blank for m in moments] == [False] * 4 + [True] * 4


@pytest.mark.parametrize("case", ["approve", "decline", "selection", "account", "off"])
@needs_display
def test_plan_frame_uses_real_review_with_no_implicit_key_fallback(
    case, wx_session_app, wx_call_after, tmp_path, quill_data_dir, monkeypatch
):
    import base64
    from types import SimpleNamespace

    import wx

    import quill.apps.capture_review as review
    from quill.apps.capture_ai import CaptureAiMixin
    from quill.core.ai import plan_pictures
    from quill.core.ai.connection_caps import record_for
    from quill.io.scanning.alt_text import page_picture

    wx_call_after()
    first = _picture(tmp_path, "one.png")
    second = _picture(tmp_path, "two.png")
    Image.new("RGB", (32, 24), "blue").save(second)
    monkeypatch.setattr(
        review, "read_moments", lambda *_: [Moment(1.0, first), Moment(2.0, second)]
    )
    account = SimpleNamespace(
        signed_in=True,
        state=SimpleNamespace(
            account_label="test@example.invalid",
            client_id="test",
            subject="original",
            connected_at="now",
        ),
    )
    service = SimpleNamespace(
        connection_in_use="chatgpt",
        chatgpt=account,
        can_do=lambda capability, connection: (capability, connection) == ("pictures", "chatgpt"),
        connection_model=lambda _: "fixture-vision",
        capability_record=lambda route: record_for(route, model="fixture-vision"),
    )
    sent = []

    def respond(actual_account, **kwargs):
        assert actual_account is account
        sent.append(kwargs)
        return SimpleNamespace(text="Blue.")

    monkeypatch.setattr(plan_pictures, "respond_on_plan", respond)

    class Host(_Host):
        _reviewed_plan_route = CaptureAiMixin._reviewed_plan_route

        def _ai_service(self):
            return service

        def _show_message_box(self, message, title, style):
            assert title == "Approve one image request"
            assert style & wx.NO_DEFAULT
            assert "test@example.invalid" in message
            assert "No API key is used" in message
            assert page_picture(second, 0)[0].version in message
            if case == "selection":
                dialog.list.SetSelection(0)
            if case == "account":
                account.state.subject = "changed"
            if case == "off":
                self._safe_mode = True
            return wx.NO if case == "decline" else wx.YES

    dialog = review.RecordingReviewDialog(Host(), _video(tmp_path, VIDEO_CHECK))
    try:
        dialog.list.SetSelection(1)
        dialog.question.SetValue("What colour is this?")
        dialog.send()
        if case != "approve":
            assert sent == []
            return
        [request] = sent
        assert "tools" not in request
        [message] = request["items"]
        prompt, image = message["content"]
        assert "What colour is this?" in prompt["text"]
        assert "take.mp4" not in repr(message)
        pixels = base64.b64decode(image["image_url"].split(",", 1)[1])
        assert pixels == page_picture(second, 0)[0].encoded
        assert pixels != page_picture(first, 0)[0].encoded
        assert dialog.answer.GetValue() == "Blue."
    finally:
        dialog.stop()
        dialog.Destroy()
