"""The state table: one state and one sentence per row."""

from __future__ import annotations

from pathlib import Path

import pytest
from quillville_fakes import entry

from quill.core.quillville.fetch import AppRelease
from quill.core.quillville.local import LocalInstall
from quill.core.quillville.state import AppState, resolve_state

APP = entry()
FOLDER = Path("C:/Apps/Quill Radio")


def _release(version: str) -> AppRelease:
    return AppRelease(
        "radio", version, f"quill-radio-v{version}", "", "", False, "installer",
        f"Quill-Radio-Setup-{version}.exe", "https://github.com/x", "a" * 64,
    )  # fmt: skip


def _installed(version: str = "3.0.4", running: bool | None = False) -> LocalInstall:
    return LocalInstall(
        "radio", "installed", FOLDER, FOLDER / "QuillRadio.exe", version, running=running
    )


NONE = LocalInstall("radio", "none")


@pytest.mark.parametrize(
    ("local", "latest", "kwargs", "state", "action", "sentence"),
    [
        (NONE, _release("3.1.0"), {}, AppState.NOT_INSTALLED, "install",
         "Not installed. Version 3.1.0 is available."),
        # Install reads the listing first (a restart inside the interval has none).
        (NONE, None, {"releases_checked": False}, AppState.NOT_INSTALLED, "install",
         "Not installed. Install checks for its newest version first."),
        (NONE, _release("3.1.0"), {"needs_newer_quillville": True},
         AppState.NEEDS_NEWER_QUILLVILLE, "update_quillville",
         "Needs a newer QuillVille. Update QuillVille to install this app."),
        (_installed(), _release("3.0.4"), {}, AppState.INSTALLED, "open",
         "Installed, version 3.0.4, up to date."),
        (_installed(), None, {"releases_checked": False}, AppState.INSTALLED, "open",
         "Installed, version 3.0.4. Could not check for updates."),
        (_installed(), _release("3.1.0"), {}, AppState.UPDATE_AVAILABLE, "update",
         "Update available: 3.0.4 to 3.1.0."),
        (_installed(running=True), _release("3.1.0"), {}, AppState.RUNNING, "open",
         "Running, version 3.0.4. Version 3.1.0 is available."),
        (_installed(running=True), _release("3.0.4"), {}, AppState.RUNNING, "open",
         "Running, version 3.0.4."),
        (_installed(), _release("3.1.0"), {"working": "updating"}, AppState.WORKING, "none",
         "Working: updating."),
        (_installed(), _release("3.1.0"), {"needs_newer_quillville": True}, AppState.INSTALLED,
         "open",
         "Installed, version 3.0.4. Version 3.1.0 is available; update QuillVille to install it."),
        (LocalInstall("radio", "registered", version="3.0.4"), None, {}, AppState.INSTALLED,
         "none",
         "Installed, version 3.0.4, but its program could not be found. Try Repair or reinstall."),
    ],
)  # fmt: skip
def test_state_table(
    local: LocalInstall,
    latest: AppRelease | None,
    kwargs: dict[str, object],
    state: AppState,
    action: str,
    sentence: str,
) -> None:
    status = resolve_state(APP, local, latest, **kwargs)  # type: ignore[arg-type]
    assert status.state is state
    assert status.primary_action == action
    assert status.status == sentence


def test_running_unknown_is_never_called_running() -> None:
    status = resolve_state(APP, _installed(running=None), _release("3.0.4"))
    assert status.state is AppState.INSTALLED
    assert status.running is None


def test_running_with_an_update_still_flags_it() -> None:
    status = resolve_state(APP, _installed(running=True), _release("3.1.0"))
    assert status.update_available and status.can_update


def test_needs_newer_quillville_disables_install_and_update() -> None:
    status = resolve_state(APP, NONE, _release("3.1.0"), needs_newer_quillville=True)
    assert not status.can_install and not status.can_update


def test_source_mode_can_open_without_a_launcher() -> None:
    status = resolve_state(APP, NONE, None, source_mode=True)
    assert status.can_open and status.primary_action == "open"


def test_a_missing_launcher_is_said() -> None:
    local = LocalInstall("radio", "installed", FOLDER, None, "3.0.4")
    status = resolve_state(APP, local, _release("3.0.4"))
    assert status.status.endswith("Its program was not found in its folder.")
    assert not status.can_open


def test_every_state_has_a_label() -> None:
    assert {state.label for state in AppState} == {
        "Not installed",
        "Installed",
        "Update available",
        "Running",
        "Working",
        "Needs a newer QuillVille",
    }
    assert AppState("update_available") is AppState.UPDATE_AVAILABLE
