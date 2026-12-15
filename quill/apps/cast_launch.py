"""Cast startup arguments, runtime lifetime, and exact episode-link dispatch."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import wx

from quill.apps.cast_episode_handover import SLOT, forward, start_poll
from quill.core.podcasts.cast_episode_links import launch_link


@dataclass(frozen=True, slots=True)
class CastLaunch:
    arguments: Sequence[str]
    link: str
    safe_mode: bool
    primary: bool


def prepare_cast_launch(
    arguments: Sequence[str], apply_pending: Callable[[], None]
) -> CastLaunch | int:
    """A handled second launch or malformed protocol command exits before opening Cast."""
    from quill.core.ipc import try_claim_primary_instance
    from quill.stability.safe_mode import should_enable_safe_mode

    protocol, link = launch_link(arguments)
    if protocol and not link:
        return 2  # Never fall through to OPML or other routes.
    apply_pending()
    safe_mode = should_enable_safe_mode(arguments, os.environ)
    primary = try_claim_primary_instance(slot=SLOT)
    if link and not primary and not safe_mode and forward(link):
        return 0
    return CastLaunch(arguments, link, safe_mode, primary)


@contextmanager
def cast_runtime(launch: CastLaunch, required_components: Any) -> Iterator[None]:
    from quill.core import components
    from quill.core.ipc import release_primary_instance
    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    try:
        components.register_running_app("cast", required_components)
        log_listener = configure_logging(app_data_dir() / "logs")
        try:
            yield
        finally:
            log_listener.stop()
    finally:
        if launch.primary:
            release_primary_instance(slot=SLOT)


@contextmanager
def dispatch_cast_launch(frame: Any, launch: CastLaunch) -> Iterator[None]:
    if launch.link:
        from quill.ui.podcasts.episode_link_window import open_episode_link

        wx.CallAfter(open_episode_link, frame, link=launch.link)
    else:
        _open_legacy_launch(frame, launch.arguments)
    timer = start_poll(frame) if launch.primary else None
    try:
        yield
    finally:
        if timer is not None:
            try:
                timer.Stop()
            except RuntimeError:
                pass  # A destroyed owner may have disposed the timer already.


def _open_legacy_launch(frame: Any, arguments: Sequence[str]) -> None:
    from quill.core.podcasts.opml_cli import opml_path_from_argv

    opml = opml_path_from_argv(arguments)
    if opml is not None:
        wx.CallAfter(frame.podcast_import_opml_file, opml)
    for argument in arguments:
        if argument.lower().startswith("quill-cast://"):
            from quill.ui.podcasts.share_moment import open_share_link

            wx.CallAfter(open_share_link, frame, argument)
            break
