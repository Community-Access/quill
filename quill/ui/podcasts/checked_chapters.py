"""Checked playback for the active, completely downloaded Cast episode only."""

import os
from pathlib import Path

from quill.core.media.checked_chapters import Plan, intervals
from quill.ui.podcasts.main_chapter_controls import chapter_area_enabled, chapter_controls_key


def _direct_local(path):
    if not path.is_absolute() or str(path).startswith(("//", "\\")):
        return False
    if os.name == "nt":
        import ctypes

        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3, 5):
            return False
    for component in reversed((path, *path.parents)):
        if component.is_symlink() or (os.name == "nt" and component.is_junction()):
            return False
    return path.is_file()


def snapshot(host):
    controller = host._podcast_controller
    key = chapter_controls_key(host)
    if key is None or not chapter_area_enabled(host):
        raise ValueError("Play an episode with chapters first.")
    show = host._podcast_library.find_show(key[0])
    episode = show.find_episode(key[1]) if show is not None else None
    source = controller._enhanced_source
    if (
        episode is None
        or not episode.downloaded_path
        or not source
        or controller._is_enhanced()
        or controller._engine is not controller._stream_engine
        or controller._recovered_from
    ):
        raise ValueError(
            "Checked chapter playback requires a downloaded, seekable episode "
            "without sound enhancements."
        )
    try:
        path = Path(source)
        expected = Path(episode.downloaded_path)
        if not _direct_local(path) or not _direct_local(expected) or not path.samefile(expected):
            raise ValueError("Play the downloaded episode first; streaming is not supported.")
    except OSError as exc:
        raise ValueError("The downloaded episode is not available.") from exc
    rows = intervals(host._podcast_current_chapters, controller._engine.length_ms())
    return key, getattr(controller, "_checked_generation", 0), rows, source


def open_picker(host):
    from quill.ui.media.checked_chapters_dialog import choose, supported

    if not supported():
        host._announce("Checked chapters require wxPython 4.4 or newer.")
        return
    try:
        before = snapshot(host)
        controller = host._podcast_controller
        result = choose(
            host.frame,
            before[2],
            playing=controller.is_playing(),
            active=getattr(controller, "_checked_plan", None) is not None,
            announce=host._announce,
        )
        if result is None:
            return
        if snapshot(host) != before:
            host._announce(
                "The episode or its chapter timings changed. Open the chapter picker again."
            )
            return
        if result == "cancel-plan":
            controller.cancel_checked_chapters()
            return
        checks, finish = result
        if finish and not controller.is_playing():
            host._announce("Playback changed. Open the chapter picker again.")
            return
        plan = Plan.build(before[2], checks, controller.position_ms(), finish_current=finish)

        def still_current():
            try:
                return (
                    chapter_controls_key(host) == before[0]
                    and controller._enhanced_source == before[3]
                    and getattr(controller, "_checked_generation", 0) == before[1]
                    and not controller._is_enhanced()
                    and intervals(host._podcast_current_chapters, controller._engine.length_ms())
                    == before[2]
                )
            except (AttributeError, ValueError):
                return False

        controller.start_checked_chapters(plan, host._announce, still_current)
        host._announce(
            "Finishing the current chapter, then playing later checked chapters."
            if finish
            else "Playing checked chapters."
        )
    except ValueError as exc:
        host._announce(str(exc))
