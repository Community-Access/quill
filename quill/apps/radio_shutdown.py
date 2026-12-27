"""Quill Radio's teardown, step by step, with a record of what failed (F-06).

Moved out of ``quill/apps/radio.py`` (GATE-11) when every step started running
through :class:`quill.core.shutdown_report.ShutdownReport`. The order is the
order it always was; what changed is that a failed **must-record** step -- the
"last seen" stamp that lets the next launch report missed recordings, and the
clearing of the active-recording marker that tells a clean close from a crash --
is now written down and said once at the next launch, instead of being
indistinguishable from success.

Also here: the launch side, :func:`radio_launch_notice`, and the Retry that
Recent Problems offers on a "Closing" row -- the same two writes, now.
"""

from __future__ import annotations

from typing import Any

__all__ = ["radio_launch_notice", "retry_radio_final_writes", "run_radio_shutdown"]


def run_radio_shutdown(app: Any) -> None:
    from quill.core.paths import app_data_dir
    from quill.core.shutdown_report import BACKGROUND, BEST_EFFORT, MUST_RECORD, ShutdownReport

    report = ShutdownReport("radio", "Quill Radio")
    # Lambdas, not bound methods: the attribute lookup itself must happen inside
    # the guard, because a frame torn down half-built may not have it.
    report.step("quillins", BEST_EFFORT, lambda: _shutdown_quillins(app))
    # The modeless surfaces are parentless peer frames: nothing destroys them
    # with the main window, and any left alive would keep the process running
    # after Exit.
    windows = getattr(app, "_windows", None)
    if windows is not None:
        report.step("peer_windows", BEST_EFFORT, lambda: windows.destroy_all_except(app.frame))
    report.step("last_seen", MUST_RECORD, lambda: app._stamp_radio_last_seen())
    # A favorite's volume is saved a moment after the keys go quiet; write
    # one still waiting now, before the window (and its timer) goes.
    report.step("favorite_volume", MUST_RECORD, lambda: _flush_favorite_volume(app))
    # Stop Weather Guardian's timer without flipping its persisted on state, so
    # a clean exit resumes monitoring on the next launch.
    report.step(
        "weather_monitor",
        BEST_EFFORT,
        lambda: app.stop_weather_monitoring(announce=False, persist=False),
    )
    # Songs heard but not yet queued are written down before the workers stop.
    report.step("scrobbling", BEST_EFFORT, lambda: _stop_scrobbling(app))
    for timer_attr in ("_radio_last_seen_timer", "_ipc_timer"):
        timer = getattr(app, timer_attr, None)
        if timer is not None:
            report.step(timer_attr.strip("_"), BEST_EFFORT, timer.Stop)
    report.step("recording_marker", MUST_RECORD, lambda: app._clear_radio_recording_marker())
    # Dial tuning's warm neighbours are mpv players of their own, and the hiss
    # a loop of its own: neither may outlive the window (#1195).
    controller = getattr(app, "_radio_controller", None)
    dial = getattr(controller, "_dial_tuning", None)
    for name, action in (
        # Stop the wake watcher before tearing down the player. Its daemon
        # signals shutdown without waiting, as the embedded radio does.
        ("wake_timer", getattr(getattr(app, "_radio_wake_watcher", None), "shutdown", None)),
        ("dial_tuning", getattr(dial, "shutdown", None)),
        ("player", getattr(controller, "shutdown", None)),
        # The receiver relay is a loopback server and an upstream connection to
        # someone else's machine: it must not outlive the window (#5028).
        ("receiver_relay", getattr(getattr(app, "_receiver_session", None), "shutdown", None)),
        ("recorder", getattr(getattr(app, "_radio_recorder", None), "shutdown", None)),
        ("scheduler", getattr(getattr(app, "_radio_scheduler", None), "shutdown", None)),
        # A wx.Timer still running when its frame goes is a timer that can fire
        # into a destroyed window.
        ("feed_monitor", getattr(getattr(app, "_podcast_refresh_monitor", None), "stop", None)),
        ("reminders", getattr(getattr(app, "_reminder_monitor", None), "stop", None)),
    ):
        report.step(name, BEST_EFFORT, action)
    # A catalogue refresh still downloading would keep the process alive after
    # the window is gone (a pool worker is joined at interpreter exit); this
    # makes it give up at its next page, and swap nothing in.
    report.step("catalog_refresh", BEST_EFFORT, lambda: _stop_catalog_refresh(app))
    report.step("tasks", BACKGROUND, lambda: app._task_manager.shutdown(wait=False))
    report.step(
        "radio_history",
        MUST_RECORD,
        lambda: _flush_radio_history(app),
    )
    report.step("media_keys", BEST_EFFORT, lambda: app._unregister_media_keys())
    report.step("global_hotkeys", BEST_EFFORT, lambda: app._unregister_global_hotkeys())
    report.step("favorite_hotkeys", BEST_EFFORT, lambda: _release_favorite_hotkeys(app))
    report.step("second_output", BEST_EFFORT, lambda: _stop_second_output(app))
    report.step("tray", BEST_EFFORT, lambda: app._remove_tray_icon())
    report.persist(app_data_dir())


def _flush_favorite_volume(app: Any) -> None:
    from quill.ui.radio import favorite_volume_save

    favorite_volume_save.flush(app)


def _stop_catalog_refresh(app: Any) -> None:
    from quill.ui.radio import catalog_ui

    catalog_ui.pause(app)


def _stop_scrobbling(app: Any) -> None:
    from quill.ui.radio import scrobble_commands

    scrobble_commands.shutdown(app)


def _shutdown_quillins(app: Any) -> None:
    host = getattr(app, "_app_host", None)
    shutdown = getattr(host, "shutdown", None)
    if callable(shutdown):
        shutdown()


def _release_favorite_hotkeys(app: Any) -> None:
    from quill.ui.radio import favorite_hotkeys_ui

    favorite_hotkeys_ui.unregister_all(app)


def _stop_second_output(app: Any) -> None:
    from quill.ui.radio import second_output_ui

    second_output_ui.shutdown(app)


def _flush_radio_history(app: Any) -> None:
    from quill.ui.radio.history_save import close_history_writer

    if not close_history_writer(app):
        raise TimeoutError("Radio history snapshot was not confirmed before shutdown")


def retry_radio_final_writes(app: Any) -> str:
    """Recent Problems' Retry on a "Closing" row: stamp and marker, now.

    The marker is cleared only when nothing is recording: clearing it under a
    live recording would make a crash during that recording look like a clean
    close, which is the one thing the marker exists to tell apart.
    """
    app._stamp_radio_last_seen()
    recorder = getattr(app, "_radio_recorder", None)
    count = getattr(recorder, "active_count", None)
    if callable(count) and count():
        return (
            "Saved when Quill Radio was last open. The recording note stays "
            "while you are recording."
        )
    app._clear_radio_recording_marker()
    return "Saved when Quill Radio was last open, and cleared the recording note, now."


def radio_launch_notice(app: Any) -> None:
    """At launch, deferred: register the Retry, then say the notice if any."""
    from quill.ui.shutdown_notice import register_shutdown_retry, surface_previous_shutdown

    register_shutdown_retry(lambda: retry_radio_final_writes(app))
    surface_previous_shutdown(app, "radio")
