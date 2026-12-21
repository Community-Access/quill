"""Off-the-UI-thread Auphonic actions for Presets and Audition (#2200 PR 5).

Each function here is one explicit button press: Read Preset Settings, Save to
Account (create or update a preset) and the audition run. Each starts one
worker thread and hands its answer back on the UI thread with ``wx.CallAfter``,
the same pattern as the account check in :mod:`quill.apps.converter_auphonic`.
Opening a window, choosing a field or reading the help never reaches here.

Every request is the shared client's, through the one reviewed egress site
(:func:`quill.core.publish.auphonic._request`): HTTPS only, verified TLS, a
bounded timeout, the token from the credential store. There is no delete.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.publish.auphonic_plan import AuphonicChoices
from quill.core.publish.auphonic_run import Outcome, said

_log = logging.getLogger(__name__)


def _spawn(name: str, work: Callable[[], None]) -> None:
    # GATE-40-OK: the same short daemon thread plus wx.CallAfter as start_account_check
    threading.Thread(target=work, daemon=True, name=name).start()  # GATE-40-OK: converter worker


def start_read_preset(token: str, preset_uuid: str, deliver: Callable[[Any, str], None]) -> None:
    """Read one preset's saved settings; ``deliver(detail, error)`` on the UI thread."""

    def worker() -> None:
        from quill.core.publish import auphonic_presets

        try:
            detail = auphonic_presets.get_preset(token, preset_uuid)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, said(error))
            return
        wx.CallAfter(deliver, detail, "")

    _spawn("converter-auphonic-preset-read", worker)


def start_save_preset(token: str, request: Any, deliver: Callable[[Any, str], None]) -> None:
    """Create or update a preset; ``deliver(preset, error)`` on the UI thread.

    *request* is a :class:`~quill.core.publish.auphonic_preset_save.SaveRequest`
    the person has already seen and consented to. An update delivers the preset
    it updated (uuid and name).
    """

    def worker() -> None:
        from quill.core.publish import auphonic_presets
        from quill.core.publish.auphonic import Preset
        from quill.core.publish.auphonic_preset_save import UPDATE

        try:
            if request.kind == UPDATE:
                auphonic_presets.update_preset(token, request.uuid, request.body)
                saved = Preset(uuid=request.uuid, name=request.name)
            else:
                saved = auphonic_presets.create_preset(token, request.body)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            _log.warning("Saving an Auphonic preset failed")
            wx.CallAfter(deliver, None, said(error))
            return
        wx.CallAfter(deliver, saved, "")

    _spawn("converter-auphonic-preset-save", worker)


def start_audition(
    token: str,
    choices: AuphonicChoices,
    files: list[Path],
    out_dir: Path,
    ffmpeg: str,
    *,
    on_progress: Callable[[str, float], None],
    deliver: Callable[[Outcome], None],
    is_cancelled: Callable[[], bool],
) -> None:
    """Prepare the samples and send the audition; ``deliver(outcome)`` on the UI thread.

    The audition is a production of its own, so it is recorded in Production
    History like one, but it never joins Auphonic Work Waiting: its pending
    record lives in the audition's own temporary folder, which is deleted with
    the player, because a result nobody can play is not worth resuming.
    """

    def worker() -> None:
        from quill.core.publish.auphonic_audition import run_audition
        from quill.core.publish.auphonic_history import history_path
        from quill.core.publish.auphonic_run import FAILED, Runner

        runner = Runner(
            token,
            out_dir / "pending.json",
            on_progress=lambda text, fraction: wx.CallAfter(on_progress, text, fraction),
            is_cancelled=is_cancelled,
            check_credits=True,
            history=history_path(),
        )
        try:
            outcome = run_audition(runner, choices, files, out_dir, ffmpeg=ffmpeg)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            _log.exception("Auphonic audition failed")
            outcome = Outcome("audition", FAILED, f"The audition failed: {said(error)}")
        wx.CallAfter(deliver, outcome)

    _spawn("converter-auphonic-audition", worker)
