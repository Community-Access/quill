"""Cast startup and cold-launch routing for one-click episode review."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from typing import Any

import wx


def run_cast(
    frame_factory: Any, required_components: Any, apply_pending_at_launch: Callable[[], None]
) -> int:
    from quill.core.podcasts.cast_episode_links import launch_link
    from quill.stability.safe_mode import should_enable_safe_mode

    arguments = sys.argv[1:]
    protocol, link = launch_link(arguments)
    if protocol and not link:
        return 2  # External URI arguments must never fall through to OPML or other routes.

    from quill.apps.cast_episode_handover import SLOT, forward, start_poll
    from quill.core.ipc import release_primary_instance, try_claim_primary_instance

    apply_pending_at_launch()
    safe_mode = should_enable_safe_mode(arguments, os.environ)
    primary = try_claim_primary_instance(slot=SLOT)
    if link and not primary and not safe_mode and forward(link):
        return 0

    from quill.core import components
    from quill.core.paths import app_data_dir
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.logging_config import configure_logging
    from quill.ui.startup_launch import present_at_launch

    components.register_running_app("cast", required_components)
    log_listener = configure_logging(app_data_dir() / "logs")
    try:
        enable_dpi_awareness()
        app = wx.App()
        frame = frame_factory(safe_mode=safe_mode, resume_last_on_launch=not link)
        present_at_launch(frame, "QUILL Cast", in_tray=False if link else None, raise_window=False)
        if link:
            from quill.ui.podcasts.episode_link_window import open_episode_link

            wx.CallAfter(open_episode_link, frame, link=link)
        else:
            _open_legacy_launch(frame, arguments)
        timer = start_poll(frame) if primary else None
        try:
            app.MainLoop()
        finally:
            if timer is not None:
                try:
                    timer.Stop()
                except RuntimeError:
                    pass  # A destroyed owner may have disposed the timer already.
    finally:
        if primary:
            release_primary_instance(slot=SLOT)
        log_listener.stop()
    return 0


def _open_legacy_launch(frame: Any, arguments: list[str]) -> None:
    from quill.core.podcasts.opml_cli import opml_path_from_argv

    opml = opml_path_from_argv(arguments)
    if opml is not None:
        wx.CallAfter(frame.podcast_import_opml_file, opml)
    for argument in arguments:
        if argument.lower().startswith("quill-cast://"):
            from quill.ui.podcasts.share_moment import open_share_link

            wx.CallAfter(open_share_link, frame, argument)
            break
