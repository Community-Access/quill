"""QuillVille 1.0.0 build 2's two fixes, in the real window.

* **A restart inside the check interval still reads the releases.** The
  listing is not kept between sessions, so 1.0.0+1 opened with every app that
  was not installed reading "Could not check for a version to install" and
  Install dimmed until F5.
* **An installer that has to close QuillVille is reported when it comes back.**
  The installer runs outside QuillVille's job (the core tests hold that); the
  window keeps a record while it runs and, at the next start, says what the
  installer did and starts any install that was still waiting its turn.

The world, the harness and the frame builder are ``test_quillville_app.py``'s.
"""

# The fixtures are imported by name, so each test argument "redefines" one.
# ruff: noqa: F811

from __future__ import annotations

import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.unit.apps.test_quillville_app import (  # noqa: F401 - the fixtures, by name
    _NOW,
    Harness,
    World,
    _select,
    harness,
    make_frame,
    world,
)

wx = pytest.importorskip("wx")

from quill.core.quillville import install_handoff as handoff  # noqa: E402
from quill.core.quillville.settings import QuillVilleSettings, save_settings  # noqa: E402

_STUDIO = "QUILL-Studio-Setup-Shared-2.0.0.exe"


class _Clock(datetime):
    """The wall clock the interval gate reads, held at the services' clock."""

    @classmethod
    def now(cls, tz: Any = None) -> datetime:  # type: ignore[override]
        return _NOW.astimezone(tz)


# -- the releases, after a restart ---------------------------------------------------- #


def test_a_restart_inside_the_interval_still_reads_the_releases(
    make_frame, world, quill_data_dir, monkeypatch
) -> None:
    import datetime as datetime_module

    monkeypatch.setattr(datetime_module, "datetime", _Clock)
    checked = (_NOW - timedelta(hours=1)).isoformat(timespec="seconds")
    save_settings(quill_data_dir, QuillVilleSettings(last_checked=checked))
    frame = make_frame(world)
    assert frame._check_due() is False  # the interval has not passed...
    assert world.release_reads == 1  # ...but this session had no listing
    row = _select(frame, "studio")
    assert row.status.status == "Not installed. Version 2.0.0 is available."
    assert frame._primary.IsEnabled()
    assert frame._background_check() is False  # once read, the interval rules again


def test_with_checks_off_nothing_goes_online_until_install_asks(
    make_frame, world, harness, quill_data_dir
) -> None:
    save_settings(quill_data_dir, QuillVilleSettings(check_automatically=False))
    frame = make_frame(world)
    assert world.checks == 0 and world.release_reads == 0
    row = _select(frame, "studio")
    assert row.status.status == "Not installed. Install checks for its newest version first."
    assert row.status.primary_action == "install" and frame._primary.IsEnabled()
    frame.cmd_primary()
    assert "Checking for the newest version of QUILL Studio..." in harness.said
    assert world.release_reads == 1
    assert world.downloads == [_STUDIO]
    assert "QUILL Studio 2.0.0 is installed." in harness.said


def test_an_install_that_cannot_read_the_releases_says_so_once(
    make_frame, world, harness, quill_data_dir
) -> None:
    save_settings(quill_data_dir, QuillVilleSettings(check_automatically=False))
    world.payload = None
    frame = make_frame(world)
    _select(frame, "studio")
    frame.cmd_install_app()
    assert harness.said[-1] == (
        "Could not check for a version to install. Check the connection, then try again."
    )
    assert frame._pending_installs == [] and world.downloads == []


# -- the record kept while an installer runs ------------------------------------------- #


def test_an_installer_is_recorded_while_it_runs_and_cleared_after(
    make_frame, world, harness, monkeypatch
) -> None:
    written: list[handoff.InstallRecord] = []
    real_write = handoff.write_record

    def write(folder: Path, record: handoff.InstallRecord) -> None:
        written.append(record)
        real_write(folder, record)

    monkeypatch.setattr(handoff, "write_record", write)
    frame = make_frame(world)
    _select(frame, "studio")
    frame.cmd_install_app()
    assert [(r.key, r.version, r.action, r.asset_name) for r in written] == [
        ("studio", "2.0.0", "install", _STUDIO)
    ]
    assert handoff.read_outcomes(world.root / "downloads") == []  # cleared: said already
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."


def _leave(world: World, key: str, name: str, version: str, asset: str, code: int | None) -> None:
    downloads = world.root / "downloads"
    handoff.write_record(
        downloads, handoff.InstallRecord(key, name, version, "install", asset, time.time())
    )
    if code is not None:
        folder = handoff.records_dir(downloads)
        (folder / f"{asset}.code").write_text(str(code), encoding="ascii")


def test_after_an_installer_closed_quillville_it_says_what_happened_and_carries_on(
    make_frame, world, harness
) -> None:
    # Weather's installer replaced the runtime (and closed QuillVille);
    # Studio's was waiting its turn behind it.
    world.entries.clear()
    _leave(world, "weather", "Quill Weather", "3.0.1", "Quill-Weather-Setup-Shared-3.0.1.exe", 0)
    _leave(world, "studio", "QUILL Studio", "2.0.0", _STUDIO, None)
    make_frame(world)
    spoken = [later.args[0] for later in harness.later if later.args]
    assert (
        "QuillVille reopened: the installer updated the shared runtime QuillVille runs on. "
        "Quill Weather 3.0.1 is installed."
    ) in spoken
    assert world.downloads == [_STUDIO]  # the install that was waiting, started again
    assert handoff.read_outcomes(world.root / "downloads") == []


def test_safe_mode_reads_no_records(make_frame, world, harness) -> None:
    _leave(world, "studio", "QUILL Studio", "2.0.0", _STUDIO, None)
    make_frame(world, safe_mode=True)
    assert world.downloads == []
    assert handoff.read_outcomes(world.root / "downloads") != []
