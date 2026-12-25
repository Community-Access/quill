"""The shared update bridge refuses to restart under unfinished work (#2560).

Every app's "Install and restart now" goes through
``quill.ui.update_apply.apply_update_and_restart``, so this is the one check.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import quill.core.self_update as self_update
from quill.core import work_in_progress as wip
from quill.ui.update_apply import apply_update_and_restart


@pytest.fixture(autouse=True)
def _clean():
    wip.reset_for_tests()
    yield
    wip.reset_for_tests()


def _apply(monkeypatch, tmp_path: Path, **kw):
    staged: list[dict] = []
    said: list[str] = []
    errors: list[str] = []
    monkeypatch.setattr(self_update, "begin_self_update", lambda **k: staged.append(k))
    close = apply_update_and_restart(
        target=tmp_path / "Setup.exe",
        portable=False,
        version="1.2.0",
        app_data_dir=tmp_path,
        announce=said.append,
        show_error=errors.append,
        **kw,
    )
    return close, staged, said, errors


def test_a_running_task_turns_now_into_later_and_says_why(monkeypatch, tmp_path) -> None:
    wip.hold(lambda: "Do a Document Task is still running a task")
    close, staged, said, errors = _apply(monkeypatch, tmp_path)
    assert close is False  # the window stays open: nothing is lost
    assert [k["when"] for k in staged] == ["on_close"]
    assert said == [
        "Do a Document Task is still running a task, so update 1.2.0 will be installed "
        "when you close the app, not now."
    ]
    assert errors == []


def test_nothing_unfinished_restarts_now(monkeypatch, tmp_path) -> None:
    close, staged, said, _errors = _apply(monkeypatch, tmp_path)
    assert close is True and [k["when"] for k in staged] == ["now"]
    assert said == ["Installing update 1.2.0 and restarting"]


def test_on_close_is_already_later_and_is_not_questioned(monkeypatch, tmp_path) -> None:
    close, staged, said, _errors = _apply(
        monkeypatch, tmp_path, when="on_close", busy=lambda: "A command is still running"
    )
    assert close is True and [k["when"] for k in staged] == ["on_close"]
    assert said == ["Update 1.2.0 will be installed when you close the app."]


# -- said on screen, with the way to go on later ----------------------------- #


def test_the_reason_goes_on_screen_and_is_not_also_announced(monkeypatch, tmp_path) -> None:
    """A box the reader reads is the one telling: speaking it too says it twice."""
    wip.hold(lambda: "AI Conversation is still waiting for a reply")
    shown: list[str] = []
    close, staged, said, errors = _apply(monkeypatch, tmp_path, show_notice=shown.append)
    assert close is False and [k["when"] for k in staged] == ["on_close"]
    assert shown == [
        "AI Conversation is still waiting for a reply, so update 1.2.0 will be installed "
        "when you close the app, not now."
    ]
    assert said == [] and errors == []


def test_every_app_s_install_now_shows_the_box_and_stays_open(monkeypatch, tmp_path) -> None:
    """``update_download.apply_and_restart`` is what all the apps call."""
    import wx

    from quill.ui.update_download import apply_and_restart

    wip.hold(lambda: "Do a Document Task is still running a task")
    staged: list[dict] = []
    boxes: list[tuple] = []
    said: list[str] = []
    closed: list[bool] = []
    monkeypatch.setattr(self_update, "begin_self_update", lambda **k: staged.append(k))
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    apply_and_restart(
        release=type("R", (), {"version": "3.0.0", "prerelease": False})(),
        target=tmp_path / "Setup.exe",
        portable=False,
        announce=said.append,
        show_message_box=lambda *a: boxes.append(a),
        close_app=lambda: closed.append(True),
    )
    assert closed == [] and said == []
    assert [k["when"] for k in staged] == ["on_close"]
    assert boxes == [
        (
            "Do a Document Task is still running a task, so update 3.0.0 will be "
            "installed when you close the app, not now.",
            "Update",
            wx.ICON_INFORMATION | wx.OK,
        )
    ]


def test_a_route_that_cannot_wait_refuses_and_says_what_to_do() -> None:
    import wx

    from quill.ui.update_apply import refused_for_unfinished_work

    boxes: list[tuple] = []
    assert refused_for_unfinished_work(lambda *a: boxes.append(a)) is False
    assert boxes == []
    wip.hold(lambda: "Ask Quill is still writing a reply")
    assert refused_for_unfinished_work(lambda *a: boxes.append(a)) is True
    assert boxes == [
        (
            "Ask Quill is still writing a reply, so closing the app to install the update "
            "now would lose it. Finish or stop that first, then try again.",
            "Update",
            wx.ICON_INFORMATION | wx.OK,
        )
    ]


def test_the_editor_s_installer_routes_do_not_close_under_unfinished_work() -> None:
    """QUILL's two older exits (run the installer, open the download page)."""
    from types import SimpleNamespace

    import wx

    from quill.ui.main_frame_updates import UpdatesMixin

    calls: list[str] = []
    frame = UpdatesMixin.__new__(UpdatesMixin)
    frame._wx = wx
    frame._show_message_box = lambda message, *_a: (calls.append(message), wx.YES)[1]
    frame._can_close_all_documents = lambda: calls.append("closed documents") or True
    frame._open_with_default_app = lambda _t: calls.append("ran installer")
    frame.exit_app = lambda: calls.append("exit")
    frame._record_notification = lambda *a, **k: None
    frame._set_status = lambda *a, **k: None
    wip.hold(lambda: "Do a Project Task is still running a task")

    frame._launch_installer(Path("Setup.exe"))
    frame._open_update_download_flow(SimpleNamespace(version="1.1.0", download_url="https://x"))

    assert "exit" not in calls and "ran installer" not in calls
    assert sum("Do a Project Task is still running a task, so closing" in c for c in calls) == 2

    wip.reset_for_tests()
    frame._launch_installer(Path("Setup.exe"))
    assert calls[-3:] == ["closed documents", "ran installer", "exit"]


# -- the windows that hold work ---------------------------------------------- #


def test_a_window_holds_until_it_is_destroyed_not_until_a_child_is(wx_session_app) -> None:
    import wx

    from quill.ui.update_apply import hold_while_open

    frame = wx.Frame(None, title="Host")
    # A panel stands in for the window: a child is destroyed at once, where a
    # frame waits for the idle loop a test does not run.
    holder = wx.Panel(frame)
    child = wx.Button(holder, label="Gone soon")
    hold_while_open(holder, lambda: "Holder has unfinished work")
    try:
        assert wip.why_not_now() == "Holder has unfinished work"
        child.Destroy()  # its destroy event travels up through the holder
        assert wip.why_not_now() == "Holder has unfinished work"
        holder.Destroy()
        assert wip.why_not_now() == ""
        assert wip._reasons == {}  # the hold itself is gone, not only silent
    finally:
        frame.Destroy()


def test_an_ai_conversation_holds_a_reply_on_its_way_and_an_unsent_message(
    wx_session_app,
) -> None:
    """The hosted chat every app's Ask and both editors open (a fake running reply)."""
    from types import SimpleNamespace

    from quill.core.ai.gateway_client import GatewayLimits
    from quill.ui.hosted_ai_chat import AiChatFrame

    pending: list = []
    service = SimpleNamespace(
        own_key_active=False,
        limits=GatewayLimits(max_input_tokens=3000),
        unavailable_reason=lambda _f="": "",
        converse=lambda prompt, chunks, history, *, on_done, on_error, **_k: pending.append(
            on_done
        ),
    )
    frame = AiChatFrame(None, service, announce=lambda _m: None)
    try:
        assert wip.why_not_now() == ""  # not on screen yet
        frame.Show()
        assert wip.why_not_now() == ""
        frame._message.SetValue("What is a haiku?")
        assert wip.why_not_now() == "A message typed in AI Conversation has not been sent"
        frame._send()
        frame._message.SetValue("")
        assert wip.why_not_now() == "AI Conversation is still waiting for a reply"
        pending[0]("Seventeen syllables.", SimpleNamespace(monthly_cap=90, daily_cap=19), 0)
        assert wip.why_not_now() == ""
    finally:
        frame.Destroy()


def test_ask_quill_holds_a_reply_a_proposed_change_and_an_unsent_message(
    wx_session_app,
) -> None:
    """QUILL's own chat: what it holds is read from its real fields."""
    import wx

    from quill.ui.assistant_panel import AskQuillChatDialog

    chat = AskQuillChatDialog.__new__(AskQuillChatDialog)
    chat.dialog = wx.Dialog(None, title="Ask Quill")
    chat.input = wx.TextCtrl(chat.dialog)
    chat._stream_active = False
    chat._pending = None
    try:
        chat._hold_updates_back()
        assert wip.why_not_now() == ""  # not on screen
        chat.dialog.Show()
        assert wip.why_not_now() == ""
        chat.input.SetValue("Tighten the second paragraph")
        assert wip.why_not_now() == "A message typed in Ask Quill has not been sent"
        chat._pending = ("replace", "New text", "")
        assert wip.why_not_now() == "Ask Quill has a change waiting for your answer"
        chat._stream_active = True
        assert wip.why_not_now() == "Ask Quill is still writing a reply"
        chat._stream_active, chat._pending = False, None
        chat.input.SetValue("")
        assert wip.why_not_now() == ""
    finally:
        chat.dialog.Destroy()


# -- one bridge, by construction --------------------------------------------- #


def _calls(name: str) -> set[str]:
    """Modules under quill/ that call *name* (an AST walk, not a grep)."""
    import ast
    import subprocess

    repo = Path(__file__).resolve().parents[3]
    root = repo / "quill"
    listed = subprocess.run(  # noqa: S603 - the tracked sources, which is what ships
        ["git", "grep", "-l", "-F", name, "--", "quill/*.py"],  # noqa: S607
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    assert listed, f"nothing under quill/ mentions {name}"
    found: set[str] = set()
    for path in (repo / line for line in listed):
        text = path.read_text(encoding="utf-8", errors="replace")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Call):
                func = node.func
                called = getattr(func, "attr", None) or getattr(func, "id", None)
                if called == name:
                    found.add(path.relative_to(root).as_posix())
    return found


def test_only_the_shared_bridge_starts_an_update_helper() -> None:
    """A second route to the helper would be a second place to forget the check."""
    assert _calls("begin_self_update") == {"ui/update_apply.py"}
    assert _calls("apply_update_and_restart") == {"ui/update_download.py"}
    assert _calls("apply_and_restart") <= {
        "ui/update_download.py",  # the downloaded dialog every app shows
        "ui/app_shell.py",  # Radio, Cast, Studio and the other shell apps
        "ui/main_frame_updates.py",  # QUILL
    }
