"""The shared start-minimized pieces (quill/ui/startup_launch.py).

wx-free on purpose: the launch decision and QUILL's hidden first show are
plain logic over a frame's attributes, and the menu row's label is a string
the menu accelerator rule reads.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.release_catalog import PRODUCTS
from quill.ui import startup_launch
from quill.ui.startup_launch import (
    START_MINIMIZED_LABEL,
    defer_after_ssl_trust,
    defer_product_startup_tasks,
    defer_ssl_trust_setup,
    defer_startup_tasks,
    editor_starts_hidden,
    present_at_launch,
    run_startup_tasks,
    starts_in_tray,
)


@pytest.mark.parametrize(
    ("argv", "saved", "expected"),
    [
        ([], False, False),
        ([], True, True),
        (["--tray"], False, True),
        (["--window"], True, False),  # a login launch that asked for the window
        (["--tray", "--window"], False, False),
    ],
)
def test_window_beats_tray_and_the_saved_option(argv, saved, expected) -> None:
    assert starts_in_tray(saved, argv) is expected


def test_the_menu_row_advertises_a_key_and_an_access_letter() -> None:
    label, _tab, key = START_MINIMIZED_LABEL.partition("\t")
    assert key == "Ctrl+Alt+L"
    assert "&" in label and not label.startswith("&M")


def test_ssl_setup_is_queued_before_later_startup_network(monkeypatch) -> None:
    from quill.core import net

    queued: list[object] = []
    configured: list[bool] = []
    monkeypatch.setattr(net, "configure_ssl_trust", lambda: configured.append(True))
    defer_ssl_trust_setup(SimpleNamespace(CallAfter=queued.append))
    queued.append(lambda: configured.append(configured == [True]))

    assert configured == []
    queued[0]()
    assert configured == [True]


def test_deferred_startup_failure_does_not_break_readiness_or_later_capability() -> None:
    ran: list[str] = []
    failures: list[str] = []

    def fail() -> None:
        ran.append("failed")
        raise RuntimeError("optional device missing")

    run_startup_tasks(
        (
            ("device startup", fail),
            ("later capability", lambda: ran.append("available")),
        ),
        on_failure=failures.append,
    )

    assert ran == ["failed", "available"]
    assert failures == ["device startup"]


def test_network_callback_cannot_run_before_tls_is_ready(monkeypatch) -> None:
    events: list[str] = []
    queued: list[object] = []
    monkeypatch.setattr(startup_launch, "ensure_ssl_trust", lambda: events.append("tls"))

    defer_after_ssl_trust(
        SimpleNamespace(CallAfter=queued.append),
        (("catalog refresh", lambda: events.append("network")),),
    )

    assert events == []
    queued[0]()
    assert events == ["tls", "network"]


def test_failed_tls_setup_blocks_the_guarded_network_callback(monkeypatch) -> None:
    events: list[str] = []
    failures: list[str] = []
    queued: list[object] = []

    def fail_tls() -> None:
        events.append("tls")
        raise RuntimeError("trust store unavailable")

    monkeypatch.setattr(startup_launch, "ensure_ssl_trust", fail_tls)
    defer_after_ssl_trust(
        SimpleNamespace(CallAfter=queued.append),
        (("feed refresh", lambda: events.append("network")),),
        on_failure=failures.append,
    )

    queued[0]()
    assert events == ["tls"]
    assert failures == ["feed refresh"]


def test_startup_tasks_wait_for_the_window_event_turn() -> None:
    queued: list[object] = []
    ran: list[str] = []

    defer_startup_tasks(
        SimpleNamespace(CallAfter=queued.append),
        (("optional store", lambda: ran.append("loaded")),),
    )

    assert ran == []
    assert len(queued) == 1
    queued[0]()
    assert ran == ["loaded"]


@pytest.mark.parametrize(
    "path,needle",
    [
        ("quill/ui/main_frame.py", "run_product_startup_tasks"),
        ("quill/apps/lite_startup.py", "run_product_startup_tasks"),
        ("quill/apps/beacon/startup.py", "defer_product_startup_tasks"),
        ("quill/apps/social/ui/app.py", "defer_product_startup_tasks"),
        ("quill/apps/scan_startup.py", "defer_product_startup_tasks"),
    ],
)
def test_direct_window_products_use_the_failure_isolated_startup_guard(
    path: str, needle: str
) -> None:
    root = Path(__file__).resolve().parents[3]
    assert needle in (root / path).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "path",
    [
        "quill/apps/radio.py",
        "quill/apps/podcasts.py",
        "quill/apps/transcribe.py",
        "quill/apps/converter.py",
        "quill/apps/studio.py",
        "quill/apps/inkwell.py",
        "quill/apps/weather.py",
    ],
)
def test_shell_products_inherit_the_shared_deferred_startup_path(path: str) -> None:
    root = Path(__file__).resolve().parents[3]
    assert "AppShellFrame" in (root / path).read_text(encoding="utf-8")
    shell = (root / "quill/ui/app_shell_startup.py").read_text(encoding="utf-8")
    assert "defer_product_startup_tasks" in shell


def test_all_buildable_products_have_a_startup_deferral_path() -> None:
    from quill.core.release_catalog import PRODUCTS

    buildable = {entry.key for entry in PRODUCTS if entry.buildable}
    assert buildable == {
        "quill",
        "quilllite",
        "radio",
        "cast",
        "transcribe",
        "converter",
        "studio",
        "inkwell",
        "weather",
        "social",
        "beacon",
        "quillgithub",
        "quillpress",
        "quillscan",
        "quillville",
        "player",
    }
    root = Path(__file__).resolve().parents[3]
    assert "defer_services(frame, wx" in (root / "quill/apps/beacon/app.py").read_text(
        encoding="utf-8"
    )
    shared = (root / "quill/ui/app_shell_startup.py").read_text(encoding="utf-8")
    assert "defer_product_startup_tasks" in shared


@pytest.mark.parametrize(
    "product_id",
    [entry.key for entry in PRODUCTS if entry.buildable],
)
def test_every_buildable_product_has_an_executable_isolated_startup_hook(
    product_id: str,
) -> None:
    queued: list[object] = []
    ran: list[str] = []
    failures: list[str] = []

    def fail() -> None:
        ran.append("failed")
        raise RuntimeError("optional startup failed")

    defer_product_startup_tasks(
        product_id,
        SimpleNamespace(CallAfter=queued.append),
        (
            ("optional device", fail),
            ("later capability", lambda: ran.append("available")),
        ),
        on_failure=failures.append,
    )

    assert ran == []
    queued[0]()
    assert ran == ["failed", "available"]
    assert failures == [f"{product_id}: optional device"]


def test_radio_and_podcast_network_bootstraps_use_the_tls_gate() -> None:
    root = Path(__file__).resolve().parents[3]
    radio = (root / "quill/ui/radio/startup_bootstrap.py").read_text(encoding="utf-8")
    podcast = (root / "quill/ui/podcasts/startup_bootstrap.py").read_text(encoding="utf-8")
    assert "defer_after_ssl_trust" in radio
    assert "defer_after_ssl_trust" in podcast


class _Frame:
    def __init__(self, shown: bool = False) -> None:
        self.shown = shown
        self.calls: list[str] = []

    def IsShown(self) -> bool:  # noqa: N802 - wx's name
        return self.shown

    def Hide(self) -> None:  # noqa: N802
        self.calls.append("hide")

    def Show(self) -> None:  # noqa: N802
        self.calls.append("show")

    def Raise(self) -> None:  # noqa: N802
        self.calls.append("raise")


def test_a_tray_launch_stays_hidden_and_says_where_it_went() -> None:
    said: list[str] = []
    host = SimpleNamespace(frame=_Frame(), _set_status=said.append)
    assert present_at_launch(host, "Quill Radio", in_tray=True) is False
    assert host.frame.calls == ["hide"]
    assert said == ["Quill Radio started minimized to the system tray."]


def test_a_window_already_showing_goes_to_the_tray_the_apps_own_way() -> None:
    sent: list[bool] = []
    host = SimpleNamespace(frame=_Frame(shown=True), _set_status=None)
    present_at_launch(host, "Quill Inkwell", in_tray=True, to_tray=lambda: sent.append(True))
    assert sent == [True] and host.frame.calls == []


def test_an_ordinary_launch_shows_and_raises() -> None:
    host = SimpleNamespace(frame=_Frame(), _set_status=None)
    assert present_at_launch(host, "QUILL Cast", in_tray=False, raise_window=False) is True
    assert host.frame.calls == ["show"]


def _editor(*, tray_enabled: bool, icon: object) -> SimpleNamespace:
    status: list[str] = []
    queued: list[object] = []
    editor = SimpleNamespace(
        settings=SimpleNamespace(tray_enabled=tray_enabled),
        _tray_icon=None,
        frame=_Frame(),
        starting_up=True,
        _startup_deferred_ran=False,
        _run_deferred_startup_tasks=object(),
        _wx=SimpleNamespace(CallAfter=queued.append),
        _set_status=status.append,
        status=status,
        queued=queued,
    )
    editor._ensure_tray_icon = lambda: setattr(editor, "_tray_icon", icon)
    return editor


def test_quill_hides_only_when_its_tray_icon_really_exists(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    no_icon = _editor(tray_enabled=True, icon=None)
    assert editor_starts_hidden(no_icon, True) is False
    assert no_icon.frame.calls == [] and no_icon.starting_up is True

    hidden = _editor(tray_enabled=True, icon=object())
    assert editor_starts_hidden(hidden, True) is True
    assert hidden.frame.calls == ["hide"]
    assert hidden.starting_up is False
    assert hidden.queued == [hidden._run_deferred_startup_tasks]


def test_quill_shows_normally_without_the_flag_or_the_tray(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert editor_starts_hidden(_editor(tray_enabled=True, icon=object()), False) is False
    assert editor_starts_hidden(_editor(tray_enabled=False, icon=object()), True) is False


def test_settings_apply_writes_the_choice_and_the_run_key(monkeypatch) -> None:
    from quill.platform.windows import startup, startup_options

    calls: list[tuple] = []
    monkeypatch.setattr(
        startup_options, "set_start_minimized", lambda app, on: calls.append(("choice", app, on))
    )
    monkeypatch.setattr(
        startup,
        "set_launch_at_startup",
        lambda on, *, start_minimized: calls.append(("run", on, start_minimized)),
    )
    settings = SimpleNamespace(
        launch_at_windows_startup=True, start_minimized_at_windows_startup=True
    )
    startup_launch.apply_editor_startup(settings)
    assert calls == [("choice", "quill", True), ("run", True, True)]


class _ModalFrame:
    """A frame a launch-time modal can disable, and that can be activated."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        self.handlers: list[object] = []

    def IsEnabled(self) -> bool:  # noqa: N802 - wx's name
        return self.enabled

    def Bind(self, _event: object, handler: object) -> None:  # noqa: N802
        self.handlers.append(handler)

    def Unbind(self, _event: object, handler: object) -> None:  # noqa: N802
        self.handlers.remove(handler)


def test_initial_focus_waits_for_a_launch_modal_to_close(monkeypatch) -> None:
    """Focus on a frame a modal has disabled fails ("'SetFocus' failed with
    error 0x00000057"); it lands once the frame is active again instead."""
    import wx

    queued: list[tuple[object, tuple[object, ...]]] = []
    monkeypatch.setattr(wx, "CallAfter", lambda fn, *args: queued.append((fn, args)))
    focused: list[bool] = []
    frame = _ModalFrame(enabled=False)

    startup_launch.focus_when_usable(frame, lambda: focused.append(True))
    assert focused == [] and len(frame.handlers) == 1

    event = SimpleNamespace(Skip=lambda: None, GetActive=lambda: True)
    frame.handlers[0](event)
    assert frame.handlers == []
    frame.enabled = True
    fn, args = queued.pop()
    fn(*args)
    assert focused == [True]


def test_initial_focus_on_a_usable_frame_is_immediate() -> None:
    focused: list[bool] = []
    startup_launch.focus_when_usable(_ModalFrame(enabled=True), lambda: focused.append(True))
    assert focused == [True]
