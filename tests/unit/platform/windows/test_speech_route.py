"""The speech-route block in diagnostics (#2435): why an announcement went where it did."""

from __future__ import annotations

import queue
import types

import pytest

from quill.platform.windows import narrator_announce, prism_bridge, speech_route
from quill.platform.windows.prism_bridge import AnnouncementEngine


@pytest.fixture(autouse=True)
def _clean() -> None:
    speech_route.reset_for_tests()
    narrator_announce.reset_for_tests()


def _engine(monkeypatch: pytest.MonkeyPatch, *, reader: bool) -> AnnouncementEngine:
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: reader)
    monkeypatch.setattr(prism_bridge.sys, "platform", "win32")
    monkeypatch.setattr(
        "quill.platform.windows.prism_bridge.import_module",
        lambda _name: (_ for _ in ()).throw(ImportError),
    )
    monkeypatch.setattr(prism_bridge, "_ao2_live_screen_reader", lambda: (None, None, None))
    return AnnouncementEngine("auto")


def _detect(name: str, source: str, found: bool = True):
    return lambda: types.SimpleNamespace(detected=found, name=name, source=source)


def test_diagnostics_environment_carries_a_speech_route_block(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: True)
    engine.announce("Saved")
    block = engine.diagnostics_environment()
    assert block["speech_route_last_route"] == "uia_notification"
    assert "reader detected" in str(block["speech_route_last_reason"])
    assert "speech_route_reader" in block
    assert block["speech_route_self_voice_while_reader"] == 0


def test_status_bar_route_is_named_when_uia_fails(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    engine.announce("Saved")
    assert speech_route.diagnostics_block()["speech_route_last_route"] == "status_bar_only"


def test_sapi_route_is_named_when_no_reader(monkeypatch) -> None:
    engine = _engine(monkeypatch, reader=False)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", False)
    monkeypatch.setattr(prism_bridge, "_ensure_tts_worker", lambda: None)
    monkeypatch.setattr(prism_bridge, "_enqueue_tts", lambda *a, **k: None)
    engine.announce("Saved")
    block = speech_route.diagnostics_block()
    assert block["speech_route_last_route"] == "sapi_self_voice"
    assert "no screen reader" in str(block["speech_route_last_reason"])


def test_reader_name_and_source_come_from_detection() -> None:
    block = speech_route.diagnostics_block(_detect("NVDA", "nvda.exe"))
    assert block["speech_route_reader"] == "NVDA"
    assert block["speech_route_reader_source"] == "nvda.exe"
    none = speech_route.diagnostics_block(_detect("none", "", found=False))
    assert none["speech_route_reader"] == "none"


def test_a_failing_detector_degrades_instead_of_raising() -> None:
    def boom():
        raise RuntimeError("snapshot failed")

    assert speech_route.diagnostics_block(boom)["speech_route_reader"] == "unknown"


def test_self_voice_while_a_reader_runs_is_counted() -> None:
    speech_route.note_self_voice(False)
    assert speech_route.diagnostics_block()["speech_route_self_voice_while_reader"] == 0
    speech_route.note_self_voice(True)
    block = speech_route.diagnostics_block()
    assert block["speech_route_self_voice_while_reader"] == 1
    assert block["speech_route_self_voice_utterances"] == 2


@pytest.mark.parametrize(
    "checks, expected, overlap",
    [
        ([True], [], 0),
        ([False, True], [], 0),
        ([False, False, True], ["hello"], 1),
        ([False, False, False], ["hello"], 0),
    ],
)
def test_the_worker_counts_an_utterance_spoken_across_a_reader_starting(
    monkeypatch, checks, expected, overlap
) -> None:
    # A reader already detected before Speak must suppress delivery. A reader
    # starting during a synchronous utterance still appears in diagnostics.
    answers = iter(checks)
    monkeypatch.setattr(prism_bridge, "_tts_queue", queue.Queue())
    monkeypatch.setattr(prism_bridge, "_screen_reader_active", lambda: next(answers))
    spoken: list[str] = []
    voice = types.SimpleNamespace(Speak=lambda msg, flags: spoken.append(msg))
    monkeypatch.setattr(prism_bridge, "_tts_voice", voice)
    monkeypatch.setattr(prism_bridge, "_build_tts_voice", lambda: voice)
    prism_bridge._tts_queue.put("hello")
    prism_bridge._tts_queue.put(None)
    prism_bridge._tts_worker_loop()
    assert spoken == expected
    assert prism_bridge._tts_queue.unfinished_tasks == 0
    block = speech_route.diagnostics_block()
    assert block["speech_route_self_voice_utterances"] == len(expected)
    assert block["speech_route_self_voice_while_reader"] == overlap


def test_uia_result_is_recorded_as_s_ok_hresult_or_failure(monkeypatch) -> None:
    monkeypatch.setattr(narrator_announce.sys, "platform", "win32")
    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: object())
    fake_dll = types.SimpleNamespace(UiaRaiseNotificationEvent=lambda *a: 0)
    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", lambda *a, **k: fake_dll, raising=False)
    assert narrator_announce.announce("hi") is True
    assert narrator_announce.last_result == "S_OK"
    assert speech_route.diagnostics_block()["speech_route_last_uia_result"] == "S_OK"

    fake_dll.UiaRaiseNotificationEvent = lambda *a: -2147220991
    assert narrator_announce.announce("hi") is False
    assert narrator_announce.last_result == "HRESULT 0x80040201"

    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: None)
    assert narrator_announce.announce("hi") is False
    assert narrator_announce.last_result == "no window provider"


def test_notification_failure_can_recover_without_restarting(monkeypatch):
    clock = [50.0]
    calls = []
    monkeypatch.setattr(narrator_announce, "sys", types.SimpleNamespace(platform="win32"))
    monkeypatch.setattr(narrator_announce, "monotonic", lambda: clock[0], raising=False)
    monkeypatch.setattr(narrator_announce, "_own_window_provider", lambda: object())

    def notify(*args):
        calls.append(args[3].value)
        if len(calls) == 1:
            raise OSError("temporary failure")
        return 0

    api = types.SimpleNamespace(UiaRaiseNotificationEvent=notify)
    monkeypatch.setattr(narrator_announce.ctypes, "WinDLL", lambda *a, **kw: api, raising=False)
    assert not narrator_announce.announce("first")
    assert narrator_announce.last_result == "raised OSError"
    assert not narrator_announce.available()
    assert not narrator_announce.announce("during cooldown")
    clock[0] += 30.0
    assert narrator_announce.available()
    assert narrator_announce.announce("next")
    assert calls == ["first", "next"]
    assert narrator_announce.last_result == "S_OK"


# -- #2588: a running but unreachable reader never gets a second voice ------------- #


@pytest.mark.parametrize("force_speech", [False, True])
def test_an_unreachable_reader_never_gets_a_windows_voice_over_it(
    monkeypatch, force_speech
) -> None:
    """JAWS or NVDA runs, but neither Prism, accessible_output2 nor UIA reaches it."""
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(prism_bridge, "_tts_engine_failed", False)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    spoken: list[str] = []
    monkeypatch.setattr(prism_bridge, "_ensure_tts_worker", lambda: None)
    monkeypatch.setattr(prism_bridge, "_enqueue_tts", lambda message, **_k: spoken.append(message))
    assert engine.announce("Reply ready", force_speech=force_speech) is None
    assert spoken == []
    block = speech_route.diagnostics_block()
    assert block["speech_route_last_route"] == "status_bar_only"
    assert block["speech_route_self_voice_utterances"] == 0


def test_each_route_and_reason_is_logged_once(caplog) -> None:
    caplog.set_level("INFO", logger=speech_route.__name__)
    for _ in range(3):
        speech_route.record("status_bar_only", "reader detected, UIA failed")
    speech_route.record("uia_notification", "reader detected, no bridge")
    speech_route.record("status_bar_only", "reader detected, UIA failed")
    lines = [r.getMessage() for r in caplog.records if r.name == speech_route.__name__]
    assert lines == [
        "Speech route: status_bar_only (reader detected, UIA failed).",
        "Speech route: uia_notification (reader detected, no bridge).",
    ]
    assert speech_route.diagnostics_block()["speech_route_last_route"] == "status_bar_only"


def test_the_route_line_never_carries_what_was_announced(monkeypatch, caplog) -> None:
    caplog.set_level("DEBUG")
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    engine.announce("Dear Sam, the diagnosis is confidential")
    assert "confidential" not in caplog.text
    assert "confidential" not in repr(engine.diagnostics_environment())
    assert "Speech route: status_bar_only" in caplog.text


# -- #2588: the person is told once, and the report says how it was spoken -------- #


def test_an_unreachable_reader_is_explained_once_in_notifications(monkeypatch) -> None:
    """Shown, with the reason, once: never one notice per announcement."""
    from quill.core.notifications import load_notifications

    monkeypatch.setattr(speech_route, "_reader_name", lambda: "JAWS")
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    for text in ("Reply ready", "Saved", "Dear Sam, the diagnosis is confidential"):
        engine.announce(text)

    notices = [n for n in load_notifications() if n.title == speech_route.UNREACHABLE_TITLE]
    assert len(notices) == 1
    body = notices[0].body
    assert body.startswith("JAWS is running, but this app could not hand it announcements")
    assert "never used over a running screen reader" in body
    assert "confidential" not in body and "Reply ready" not in body


def test_a_reached_reader_posts_no_notice(monkeypatch) -> None:
    from quill.core.notifications import load_notifications

    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: True)
    engine.announce("Saved")
    assert load_notifications() == []


def test_a_notice_that_cannot_be_written_does_not_cost_the_announcement(monkeypatch) -> None:
    import quill.core.notifications as notifications

    def boom(**_kw):
        raise OSError("disk full")

    monkeypatch.setattr(notifications, "add_notice", boom)
    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    assert engine.announce("Saved") is None
    assert speech_route.diagnostics_block()["speech_route_last_route"] == "status_bar_only"


@pytest.mark.parametrize(
    ("route", "why", "said"),
    [
        (
            "prism:NVDA",
            "live reader bridge",
            "Last announcement: by the screen reader, through Prism (NVDA). "
            "Windows voice over a running screen reader: never.",
        ),
        (
            "uia_notification",
            "reader detected, no bridge",
            "Last announcement: by the screen reader, through a UI Automation notification. "
            "Windows voice over a running screen reader: never.",
        ),
        (
            "sapi_self_voice",
            "no screen reader detected",
            "Last announcement: by a Windows voice, because no screen reader was running. "
            "Windows voice over a running screen reader: never.",
        ),
        (
            "status_bar_only",
            "reader detected, UIA failed",
            "Last announcement: not spoken: a screen reader was running and could not be "
            "reached, so the text went to the status bar only. "
            "Windows voice over a running screen reader: never.",
        ),
    ],
)
def test_the_support_sentence_names_the_route_in_plain_words(route, why, said) -> None:
    speech_route.record(route, why)
    assert speech_route.support_sentence() == said


def test_the_support_sentence_before_anything_is_said_and_after_an_overlap() -> None:
    assert speech_route.support_sentence() == (
        "Last announcement: nothing has been announced this session. "
        "Windows voice over a running screen reader: never."
    )
    speech_route.note_self_voice(True)
    assert speech_route.support_sentence().endswith("running screen reader: 1 time.")
    speech_route.note_self_voice(True)
    assert speech_route.support_sentence().endswith("running screen reader: 2 times.")


def test_every_app_s_support_report_carries_the_route_and_not_the_words(monkeypatch) -> None:
    """Help > Get Help from Support is one form for the whole family."""
    from quill.core.support_message import SupportMessage, build_body
    from quill.core.support_screen_reader import speech_route_fact

    engine = _engine(monkeypatch, reader=True)
    monkeypatch.setattr(narrator_announce, "announce", lambda *a, **k: False)
    engine.announce("Dear Sam, the diagnosis is confidential")
    fact = speech_route_fact()
    assert list(fact) == ["Speech route"]
    body = build_body(SupportMessage(product="Quill Radio", summary="s", message="m", extra=fact))
    assert "Speech route: Last announcement: not spoken: a screen reader was running" in body
    assert "confidential" not in body


def test_the_support_form_adds_the_route_to_what_it_sends() -> None:
    """The form itself asks for it: a fact nobody collects is not in the report."""
    import ast
    from pathlib import Path

    import quill.ui.support_dialog as support_dialog

    tree = ast.parse(Path(support_dialog.__file__).read_text(encoding="utf-8"))
    build = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_message_from_fields"
    )
    called = {
        getattr(call.func, "id", getattr(call.func, "attr", ""))
        for call in ast.walk(build)
        if isinstance(call, ast.Call)
    }
    assert "speech_route_fact" in called


# -- #2588: nothing but the bridge may start a live voice -------------------------- #

#: Every module that creates a live Windows or macOS voice, and why it may.
#: This list may only shrink: a new entry is a second voice until somebody shows
#: it checks for a running screen reader first, or is content the person asked
#: to hear on a separate audio path.
_LIVE_VOICE_SITES = {
    "quill/platform/windows/sapi5.py": "the engine itself: builds the voice others ask for",
    "quill/platform/windows/prism_bridge.py": (
        "announcements: queued only when no reader runs, re-checked before each Speak"
    ),
    "quill/platform/macos/tts.py": "the macOS engine itself",
    "quill/apps/social/services/tts_player.py": (
        "the listen queue: articles the person chose to hear, not announcements"
    ),
}

_LIVE_VOICE_MARKS = ("SAPI.SpVoice", "create_voice(", "NSSpeechSynthesizer.alloc", "pyttsx3.init")


def test_only_the_reviewed_modules_create_a_live_voice() -> None:
    import subprocess
    from pathlib import Path

    repo = Path(__file__).resolve().parents[4]
    command = ["git", "grep", "-l", "-F"]
    for mark in _LIVE_VOICE_MARKS:
        command += ["-e", mark]
    listed = subprocess.run(  # noqa: S603 - the tracked sources, which is what ships
        [*command, "--", "quill/*.py"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    found: set[str] = set()
    for name in listed:
        code = "\n".join(
            "" if line.lstrip().startswith("#") else line
            for line in (repo / name).read_text(encoding="utf-8").splitlines()
        )
        code = _strip_docstrings(code)
        if any(mark in code for mark in _LIVE_VOICE_MARKS):
            found.add(name)
    assert found, "the scan found no voice at all, so it is not looking"
    assert found <= set(_LIVE_VOICE_SITES), (
        f"new live-voice site(s): {sorted(found - set(_LIVE_VOICE_SITES))}. Announcements go "
        "through AnnouncementEngine.announce, which never speaks over a running reader."
    )
    assert set(_LIVE_VOICE_SITES) <= found, "an entry no longer creates a voice: remove it"


def _strip_docstrings(code: str) -> str:
    """*code* with string-only statements (docstrings) blanked, so prose is not a hit."""
    import ast

    lines = code.splitlines()
    for node in ast.walk(ast.parse(code)):
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            for index in range(node.lineno - 1, node.end_lineno or node.lineno):
                lines[index] = ""
    return "\n".join(lines)


def test_the_announcement_voice_is_only_queued_where_no_reader_runs() -> None:
    """The one queueing call sits behind the reader check, in the source itself."""
    import ast
    from pathlib import Path

    tree = ast.parse(Path(prism_bridge.__file__).read_text(encoding="utf-8"))

    def queues(node: ast.AST) -> bool:
        return any(
            isinstance(call, ast.Call) and getattr(call.func, "id", "") == "_enqueue_tts"
            for call in ast.walk(node)
        )

    # Two queueing calls in the bridge since QUILL Player's Windows voice choice
    # (quill/platform/windows/self_voice.py, which also holds the key-press
    # purge and Play a Sample): the automatic fallback, which asks whether a
    # reader runs, and Always, which the app chose. Each sits behind its reason.
    assert sum(queues(call) for call in ast.walk(tree) if isinstance(call, ast.Call)) == 2
    around = [
        ast.unparse(node.test)
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and any(queues(stmt) for stmt in node.body)
    ]
    assert any("self_voice.may_speak(_screen_reader_active())" in test for test in around)
    assert any("self_voice.ALWAYS" in test for test in around)
