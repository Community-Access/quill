"""Player's chapter picker: a temporary window returning to the Deck."""

from quill.core.media.checked_chapters import Plan, intervals
from quill.ui.media.checked_chapters_dialog import choose


def open_picker(host):
    panel = host._player
    path = host._book_path
    from quill.apps.player_session import _local, _safe_file

    if not panel.has_media() or path is None or _local(str(path)) is None or not _safe_file(path):
        host._announce("Open a local chaptered audio file first.")
        return
    if any(payload[0] != "seek" for _title, payload, _depth in host._chapter_nodes):
        host._announce("Checked playback supports one audio file, not a multi-file book.")
        return
    try:
        rows = intervals(host._chapters, panel.length_ms())
    except ValueError as exc:
        host._announce(str(exc))
        return
    # Load generation distinguishes reopening the very same file.
    generation = getattr(panel, "_checked_generation", 0)
    playing = panel.is_playing()

    def configure(dialog):
        hook = getattr(host, "_classic_modal_hook", None)
        if getattr(host, "_classic_active", False) and callable(hook):
            hook(dialog, "Chapters")

    try:
        result = choose(
            host.frame,
            rows,
            playing=playing,
            active=getattr(panel, "_checked_plan", None) is not None,
            configure=configure,
            announce=host._announce,
        )
        if result is None:
            return
        if host._book_path != path or generation != getattr(panel, "_checked_generation", 0):
            host._announce("The playing file changed. Open the chapter picker again.")
            return
        if result == "cancel-plan":
            panel.cancel_checked_chapters()
            return
        checks, finish_current = result
        if finish_current and not panel.is_playing():
            host._announce("Playback changed. Open the chapter picker again.")
            return
        if intervals(host._chapters, panel.length_ms()) != rows:
            host._announce("Chapter timings changed. Open the chapter picker again.")
            return
        # A native plugin helper can have a next track already queued, with
        # no acknowledged way to revoke the cue before it starts. Refuse this
        # new listening plan rather than promise an unverified stop boundary.
        if getattr(host, "_plugin_route", None) is not None:
            host._announce("Turn off Plugins before playing checked chapters.")
            return
        recovery = getattr(panel, "output_recovery", None)
        if recovery is not None and not recovery.may_play():
            return  # output recovery already owns the accessible status
        plan = Plan.build(rows, checks, panel.playhead_ms(), finish_current=finish_current)
        # A previously started crossfade may still have an old engine tail.
        # Settle it only after the explicit request passes all checks.
        for method in ("_end_overlap", "_end_fades"):
            finish = getattr(host, method, None)
            if callable(finish):
                finish()
        panel.start_checked_chapters(plan)
        host._announce(
            "Finishing the current chapter, then playing later checked chapters."
            if finish_current
            else "Playing checked chapters."
        )
    except ValueError as exc:
        host._announce(str(exc))
    finally:
        host._focus_deck()
