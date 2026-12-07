"""Quill Weather background-check Scheduled Task helper. The actual schtasks
calls are Windows-only; these check the command shape and that everything is a
safe no-op off Windows. The schtasks argv is verified by capturing the
safe-subprocess call."""

from __future__ import annotations

import subprocess

from quill.platform.windows import scheduled_task


def test_launch_command_is_the_one_shot_check() -> None:
    cmd = scheduled_task.launch_command()
    assert cmd.strip().endswith("--check-once")
    assert cmd.startswith('"')  # exe path quoted


def test_task_name_is_specific() -> None:
    assert scheduled_task._TASK_NAME == "QuillWeatherAlertCheck"


def test_no_ops_off_windows(monkeypatch) -> None:
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: False)
    assert scheduled_task.register(10) is False
    assert scheduled_task.is_registered() is False
    assert scheduled_task.unregister() is False


def test_portable_does_not_query_or_change_host_task(monkeypatch) -> None:
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(scheduled_task, "running_portable", lambda: True)
    monkeypatch.setattr(
        scheduled_task,
        "_schtasks",
        lambda _args: (_ for _ in ()).throw(AssertionError("host task was touched")),
    )
    assert scheduled_task.is_registered() is False
    assert scheduled_task.register(15) is False
    assert scheduled_task.unregister() is False


def _fake_ok(*_a, **_k) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")


def _capture_register(monkeypatch, minutes: int) -> tuple[list[str], str]:
    """Register with schtasks faked out; the argv and the XML file it named."""
    captured: dict = {}

    def fake_run(args, **_kw):
        args = list(args)
        captured["args"] = args
        path = args[args.index("/XML") + 1]
        with open(path, encoding="utf-16") as handle:  # BOM required by schtasks
            captured["xml"] = handle.read()
        return _fake_ok()

    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(scheduled_task, "running_portable", lambda: False)
    monkeypatch.setattr(scheduled_task, "run_subprocess_safely", fake_run)
    assert scheduled_task.register(minutes) is True
    return captured["args"], captured["xml"]


def test_register_builds_the_task_from_xml(monkeypatch) -> None:
    args, xml = _capture_register(monkeypatch, 15)
    # Hardened to launch the absolute System32 binary rather than a bare
    # "schtasks" that a PATH/CWD plant could hijack.
    assert args[0].replace("/", "\\").lower().endswith(r"system32\schtasks.exe")
    assert args[1:3] == ["/Create", "/TN"] and "QuillWeatherAlertCheck" in args
    assert "/XML" in args and args[-1] == "/F"  # overwrite an existing task
    assert "/SC" not in args  # the argument form takes the battery defaults
    assert "<Interval>PT15M</Interval>" in xml
    assert "--check-once" in xml


def test_register_runs_on_battery_and_catches_up(monkeypatch) -> None:
    """#3429: Task Scheduler's defaults skip the check on battery and stop it
    when the charger is pulled; a laptop on battery heard no alerts."""
    _args, xml = _capture_register(monkeypatch, 15)
    assert "<DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>" in xml
    assert "<StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>" in xml
    assert "<StartWhenAvailable>true</StartWhenAvailable>" in xml
    assert scheduled_task.battery_bound(xml) is False


def test_register_clamps_interval_to_at_least_one(monkeypatch) -> None:
    _args, xml = _capture_register(monkeypatch, 0)
    assert "<Interval>PT1M</Interval>" in xml


def test_register_removes_its_temporary_definition(monkeypatch) -> None:
    import os

    args, _xml = _capture_register(monkeypatch, 15)
    assert not os.path.exists(args[args.index("/XML") + 1])


_OLD_TASK = """<Task><Settings><Enabled>true</Enabled></Settings>
<Triggers><TimeTrigger><Repetition><Interval>PT30M</Interval></Repetition>
<Enabled>true</Enabled></TimeTrigger></Triggers>
<Actions><Exec><Command>{exe}</Command><Arguments>--check-once</Arguments></Exec></Actions></Task>"""


def test_a_task_registered_with_battery_defaults_is_re_registered(monkeypatch) -> None:
    """An existing task from before build 2 (the /SC MINUTE form: no battery
    elements, so the defaults) is rewritten at its own cadence on launch."""
    from quill.core.app_command import split_command
    from quill.platform.windows import launch_heal

    exe, _ = split_command(scheduled_task.launch_command())
    xml = _OLD_TASK.format(exe=exe)
    assert scheduled_task.battery_bound(xml) is True
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(launch_heal, "heal_allowed", lambda frozen=None: True)
    calls: list[int] = []
    monkeypatch.setattr(scheduled_task, "register", lambda m: calls.append(m) or True)
    assert scheduled_task.heal_registered_task(query=lambda: xml) is True
    assert calls == [30]


def test_a_current_task_is_left_alone(monkeypatch) -> None:
    from quill.platform.windows import launch_heal

    xml = scheduled_task.task_xml(15, scheduled_task.launch_command())
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(launch_heal, "heal_allowed", lambda frozen=None: True)
    monkeypatch.setattr(
        scheduled_task, "register", lambda m: (_ for _ in ()).throw(AssertionError(m))
    )
    assert scheduled_task.heal_registered_task(query=lambda: xml) is False


def test_a_disabled_task_is_never_re_registered(monkeypatch) -> None:
    from quill.core.app_command import split_command
    from quill.platform.windows import launch_heal

    exe, _ = split_command(scheduled_task.launch_command())
    xml = _OLD_TASK.format(exe=exe).replace("<Enabled>true", "<Enabled>false", 1)
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(launch_heal, "heal_allowed", lambda frozen=None: True)
    monkeypatch.setattr(
        scheduled_task, "register", lambda m: (_ for _ in ()).throw(AssertionError(m))
    )
    assert scheduled_task.heal_registered_task(query=lambda: xml) is False


def test_failure_returns_false(monkeypatch) -> None:
    monkeypatch.setattr(scheduled_task, "is_windows", lambda: True)
    monkeypatch.setattr(
        scheduled_task,
        "run_subprocess_safely",
        lambda args, **_k: subprocess.CompletedProcess([], 1, "", "error"),
    )
    assert scheduled_task.register(10) is False
