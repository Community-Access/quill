"""Shared lifecycle guard for collection workers and review dialogs."""

from __future__ import annotations

from typing import Any


def alive(host: Any) -> bool:
    from quill.ui.surface_lifetime import window_is_going

    return not (
        getattr(host, "_closing_in_progress", False)
        or getattr(host, "_cast_closing", False)
        or window_is_going(host.frame)
    )


def begin(host: Any) -> int:
    generation = getattr(host, "_media_collection_generation", 0) + 1
    host._media_collection_generation = generation
    return generation


def current(host: Any, generation: int) -> bool:
    return alive(host) and getattr(host, "_media_collection_generation", 0) == generation


def deliver(host: Any, generation: int, callback: Any, *args: Any) -> None:
    if not current(host, generation):
        return

    def run() -> None:
        if current(host, generation):
            callback(*args)

    host._wx.CallAfter(run)


def modal(host: Any, dialog: Any, title: str) -> int:
    from quill.ui.dialog_contract import show_modal_dialog

    if not alive(host):
        return host._wx.ID_CANCEL
    return show_modal_dialog(dialog, title, announce=host._announce)
