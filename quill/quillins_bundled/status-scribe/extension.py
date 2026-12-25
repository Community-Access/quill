"""Status Scribe — live document statistics in the status bar.

Pushes a word/character/sentence count into a status bar cell after every save
and on tab activation.  Demonstrates:
- ``status_bar`` contribution (get_count_cell handler)
- ``api.log()`` developer logging routed to the Developer Console
- ``quillin.enabled`` / ``quillin.disabled`` lifecycle events
- ``settings.changed`` event for live preference hot-reload
"""

from __future__ import annotations

_last_count: int = 0
_last_status: str | None = None


def register(api) -> None:
    api.register_command("on_after_save", on_after_save)
    api.register_command("on_activated", on_activated)
    api.register_command("on_enabled", on_enabled)
    api.register_command("on_disabled", on_disabled)
    api.register_command("on_settings_changed", on_settings_changed)
    api.register_command("on_timer_refresh", on_timer_refresh)
    api.register_command("get_count_cell", _get_count_cell_handler)


# ---------------------------------------------------------------------------
# Status bar cell handler
# ---------------------------------------------------------------------------


def _count_text(api) -> str:
    """Return the current cell text given a live API handle."""
    mode = api.get_setting("count_mode", "words")
    show_label = api.get_setting("show_label", True)
    prefix = {"words": "Words", "chars": "Chars", "sentences": "Sents"}.get(mode, "Words")
    if show_label:
        return f"{prefix}: {_last_count}"
    return str(_last_count)


def _get_count_cell_handler(api) -> None:
    """Push the current count into the status bar when the host polls the cell."""
    api.set_status(_count_text(api))


# ---------------------------------------------------------------------------
# Document event handlers
# ---------------------------------------------------------------------------


def on_after_save(api, event: dict) -> None:
    """Recount after a save. Speaks only when the user asked it to.

    This deliberately does **not** call ``api.set_status``. The cell is already
    fed by ``get_count_cell`` whenever the host renders the status bar, so the
    push was redundant -- and on the editor host it also reached the spoken
    channel, so every Ctrl+S said "Words: 386" no matter what
    ``announce_on_save`` was set to. Paired with Journal Stamp (which announces
    its own count after every save) that made QUILL say the same number twice,
    in two different phrasings, on a single save. Same trap ``on_timer_refresh``
    below already documents; ``announce_on_save`` is the one and only way this
    Quillin speaks.
    """
    _refresh_count(api)
    if api.get_setting("announce_on_save", False):
        api.announce(_count_text(api))


def _push_changed_count(api) -> None:
    global _last_status
    _refresh_count(api)
    status = _count_text(api)
    if status != _last_status:
        api.set_status(status)
        _last_status = status


def on_activated(api, event: dict) -> None:
    _push_changed_count(api)


def on_enabled(api, event: dict) -> None:
    api.log("Status Scribe enabled — status bar cell is live.")


def on_disabled(api, event: dict) -> None:
    global _last_count, _last_status
    _last_status = None
    _last_count = 0
    api.log("Status Scribe disabled — cell cleared.")


def on_settings_changed(api, event: dict) -> None:
    key: str = event.get("key", "")
    value = event.get("value")
    api.log(f"Status Scribe setting changed: {key} = {value!r}")
    _push_changed_count(api)


def on_timer_refresh(api, event: dict) -> None:
    """Timer tick: recount the active document so the cell never goes stale.

    ``event`` carries ``timer_id`` and ``interval_seconds``.

    This is a *background* refresh, so it deliberately does **not** call
    ``api.set_status`` — that routes to the host status line, which a screen reader
    speaks, and a recurring timer pushing the same value made QUILL announce e.g.
    "Words: 0" every few minutes. The recount updates ``_last_count``; the status
    bar cell reflects it the next time the host renders the cell via
    ``get_count_cell``. Saves and tab switches still update (and may speak) the cell.
    """
    interval = event.get("interval_seconds")
    _refresh_count(api)
    api.log(f"Status Scribe: timer refresh ({interval}s) -> {_last_count}")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _refresh_count(api) -> None:
    global _last_count
    try:
        text: str = api.get_text()
    except Exception:
        return
    mode = api.get_setting("count_mode", "words")
    if mode == "chars":
        _last_count = len(text)
    elif mode == "sentences":
        import re

        # Count the pieces that hold something: splitting "One. Two." leaves
        # an empty piece after the last full stop, which used to be counted as
        # a third sentence.
        _last_count = sum(1 for piece in re.split(r"[.!?]+", text) if piece.strip())
    else:
        _last_count = len(text.split())
    api.log(f"Status Scribe: count refreshed to {_last_count} ({mode})")
