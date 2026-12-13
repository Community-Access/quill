"""Community > ACB Media Podcasts...: pick from ACB's lineup, keep the order.

The first user of the shared picker
(:mod:`quill.ui.radio.catalogue_picker_dialog`). Everything app-shaped lives
here -- fetching off the UI thread, working out what you already have, saving
both stores, and saying what happened -- so the dialog itself stays a dialog
and Community Picks can reuse it unchanged.

Reading ACB's directory is a network call, so it is refused in Safe Mode and
never made on the UI thread: forty feeds' worth of OPML over a slow connection
is several seconds, and a window that freezes for several seconds is a window
somebody reports as crashed.
"""

from __future__ import annotations

from typing import Any

from quill.core.podcasts.acb_media_podcasts import ACB_PICKED_FOLDER
from quill.ui.radio.catalogue_picker_dialog import PickableItem, choose_from_catalogue

_TITLE = "ACB Media Podcasts"
_HEADING = (
    "Everything ACB Media publishes. Arrow the list on the left to hear what "
    "each one is, add the ones you want, then arrange them however you like."
)


def register(app: Any) -> None:
    """Register the command, beside the other Community verbs."""
    commands: Any = app.commands
    commands.try_register(
        "radio.acb_podcasts",
        "ACB Media Podcasts...",
        lambda: open_picker(app),
        feature_id="core.radio",
    )


def append_menu_item(host: Any, menu: Any, wx: Any) -> Any:
    """One item on the Community menu. The caller pins the id."""
    item_id = wx.NewIdRef()
    menu.Append(item_id, host._menu_label("ACB Media &Podcasts...", "radio.acb_podcasts"))
    host.frame.Bind(wx.EVT_MENU, lambda _e: open_picker(host), id=item_id)
    host._keep_menu_ids(item_id)
    return item_id


def open_picker(host: Any) -> None:
    """Fetch the directory, then offer it. Never raises into the menu."""
    if getattr(host, "_safe_mode", False):
        host._announce("Safe Mode is on, so ACB's podcast directory is not fetched.")
        return

    from quill.core.podcasts.acb_media_podcasts import fetch_acb_media_catalog

    tasks = getattr(host, "_task_manager", None)

    if tasks is None:
        host._announce("ACB's podcast directory could not be opened. Try again later.")
        return

    def _work(**_kwargs: Any) -> Any:
        shows = list(fetch_acb_media_catalog())
        if not shows:
            return shows, set()
        return shows, {(s.feed_url or "").strip().lower() for s in _library().shows}

    def _done(_op: str, result: Any) -> None:
        if _active(host):
            _offer(host, *result)

    def _failed(_op: str, error: BaseException) -> None:
        if _active(host):
            host._announce("ACB's directory or your podcast library could not be read.")

    host._announce("Reading ACB's podcast directory...")
    try:
        tasks.submit(
            "radio-acb-podcast-directory",
            _work,
            on_success=lambda op, shows: host._wx.CallAfter(_done, op, shows),
            on_failure=lambda op, error: host._wx.CallAfter(_failed, op, error),
        )
    except RuntimeError as error:
        _failed("", error)


def _active(host: Any) -> bool:
    from quill.ui.surface_lifetime import window_is_going

    return not getattr(host, "_exit_requested", False) and not window_is_going(host.frame)


def _library() -> Any:
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.subscriptions import load_library

    return load_library(app_data_dir(), strict=True)


def _offer(host: Any, shows: list[Any], subscribed: set[str]) -> None:
    if not shows:
        host._announce("ACB's podcast directory is empty just now. Try again later.")
        return
    items = [
        PickableItem(
            key=show.feed_url,
            title=show.title,
            description=show.description,
            already_have=show.feed_url.strip().lower() in subscribed,
            payload=show,
        )
        for show in shows
    ]
    already = sum(1 for item in items if item.already_have)
    heading = _HEADING
    if already:
        heading += f" You already have {already} of these."

    chosen = choose_from_catalogue(
        host, title=_TITLE, heading=heading, items=items, chosen_label="What you are adding"
    )
    if not chosen or not _active(host):
        return
    _apply(host, chosen)


def _apply(host: Any, chosen: list[PickableItem]) -> None:
    from dataclasses import replace

    from quill.core.paths import app_data_dir
    from quill.core.podcasts.pick_apply import PickToApply, apply_picks
    from quill.core.podcasts.subscriptions import PodcastLibraryReadError, save_library

    picks = [
        PickToApply(
            title=item.payload.title,
            feed_url=item.payload.feed_url,
            homepage=item.payload.homepage,
            description=item.payload.description,
            language=item.payload.language,
            category=item.payload.category,
        )
        for item in chosen
    ]

    def _work(**_kwargs: Any) -> Any:
        # Even an unchanged picker may have stayed open while Cast saved.
        # Reapply only the selected feeds, once, if another writer wins.
        for attempt in range(2):
            library = _library()
            outcome = apply_picks(picks, library=library, favorites=None, folder=ACB_PICKED_FOLDER)
            if not outcome.subscribed:
                return outcome
            try:
                save_library(app_data_dir(), library)
            except PodcastLibraryReadError:
                if attempt:
                    raise
            else:
                return outcome

    def _done(_op: str, outcome: Any) -> None:
        if not _active(host):
            return
        # Favorites belong to the live Radio window. Touch them only after
        # the subscription save succeeded, using the latest in-memory store.
        additions = apply_picks(
            picks,
            library=None,
            favorites=getattr(host, "_radio_favorites", None),
            folder=ACB_PICKED_FOLDER,
            stream_source="ACB Media",
        )
        if additions.favorited:
            try:
                host._save_radio_favorites()
            except OSError:
                host._announce("Subscriptions are up to date, but Favorites could not be saved.")
                return
        host._announce(_said(replace(outcome, favorited=additions.favorited)))

    def _failed(_op: str, error: BaseException) -> None:
        if _active(host):
            host._announce("Your podcast subscriptions could not be saved. Try again.")

    try:
        host._task_manager.submit(
            "radio-acb-podcast-save",
            _work,
            on_success=lambda op, result: host._wx.CallAfter(_done, op, result),
            on_failure=lambda op, error: host._wx.CallAfter(_failed, op, error),
        )
    except RuntimeError as error:
        _failed("", error)


def _said(outcome: Any) -> str:
    """What happened, in numbers -- a verb that touches many rows says how many."""
    if outcome.nothing_happened:
        return "Nothing was added; you already had all of them."
    parts = []
    if outcome.subscribed:
        shows = "show" if outcome.subscribed == 1 else "shows"
        parts.append(f"Subscribed to {outcome.subscribed} {shows}")
    if outcome.favorited:
        parts.append(
            f"added {outcome.favorited} to Favorites under {ACB_PICKED_FOLDER}, in your order"
        )
    said = ", and ".join(parts) + "."
    if outcome.already_subscribed:
        said += f" {outcome.already_subscribed} you already had."
    return said[0].upper() + said[1:]


__all__ = ["append_menu_item", "open_picker", "register"]
