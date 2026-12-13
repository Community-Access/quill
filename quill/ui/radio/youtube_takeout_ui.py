"""Station > Import YouTube Subscriptions...: a file picker, and you are done.

The command behind :mod:`quill.core.radio.youtube_takeout`. A listener asked
whether Quill Radio could sign in to YouTube and sync their history; both are
impossible (Premium is tied to YouTube's own player, and watch history was
removed from third-party reach years ago). What they actually wanted was not
to paste forty channel addresses -- and that needs no account at all.

Three things this deliberately does *not* do, each of which the OAuth route
would have required: no Google sign-in, no Cloud project for the listener to
create, no credential to store. It reads a file they exported themselves, once,
and adds the channels to the branch they already have. It therefore works
offline and in Safe Mode, because nothing here touches the network.

Host-taking functions, like ``youtube_ui`` beside it.
"""

from __future__ import annotations

from typing import Any

TITLE = "Import YouTube Subscriptions"

#: Said before the file picker opens. It names where the file comes from,
#: because "subscriptions.csv" is only obvious to somebody who already knows.
EXPLAINER = (
    "This adds the YouTube channels you already follow, from a file you export "
    "from Google -- no sign-in, no account, and nothing sent anywhere.\n\n"
    "At takeout.google.com, choose YouTube and YouTube Music, limit it to "
    "'subscriptions', and download the archive. Inside it, the file is:\n\n"
    "    YouTube and YouTube Music\\subscriptions\\subscriptions.csv\n\n"
    "This is a one-time import: nothing keeps syncing afterwards, and nothing "
    "runs in the background. Continue to pick the file?"
)


def import_subscriptions(host: Any) -> None:
    """Ask for a Takeout subscriptions.csv and follow every channel in it."""
    if getattr(host, "_takeout_pending", False):
        host._announce("Your subscriptions are already being imported.")
        return
    wx = host._wx

    confirm = wx.MessageDialog(
        host.frame, EXPLAINER, TITLE, wx.OK | wx.CANCEL | wx.ICON_INFORMATION
    )
    try:
        if host._show_modal_dialog(confirm, TITLE) != wx.ID_OK:
            host._announce("Import cancelled.")
            return
    finally:
        confirm.Destroy()

    picker = wx.FileDialog(
        host.frame,
        "Choose your subscriptions.csv",
        wildcard="Subscriptions export (*.csv)|*.csv|All files (*.*)|*.*",
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    )
    try:
        if host._show_modal_dialog(picker, TITLE) != wx.ID_OK:
            host._announce("Import cancelled.")
            return
        path = picker.GetPath()
    finally:
        picker.Destroy()

    _import_file(host, path)


def _import_file(host: Any, path: str) -> None:
    from pathlib import Path

    from quill.core.radio.youtube_channels import ChannelStore, YouTubeStoreWriteError
    from quill.core.radio.youtube_takeout import parse_subscriptions
    from quill.ui.surface_lifetime import window_is_going

    frame = host.frame
    host._takeout_pending = True
    host._announce("Reading your subscriptions...")

    def work(**_kwargs: Any) -> tuple[int, int]:
        text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
        channels = parse_subscriptions(text)
        if not channels:
            return 0, 0
        added = ChannelStore().add_many((channel.url, channel.name) for channel in channels)
        return added, len(channels) - added

    def finished() -> bool:
        host._takeout_pending = False
        return host.frame is frame and (frame is None or not window_is_going(frame))

    def done(_operation: str, counts: tuple[int, int]) -> None:
        if not finished():
            return
        added, already = counts
        if not (added or already):
            host._announce(
                "No channels were found in that file. Check it is the subscriptions.csv "
                "from your Google export."
            )
            return
        host._announce(_summary(added, already))
        refresh = getattr(host, "_refresh_youtube_channels", None)
        if added and callable(refresh):
            refresh()

    def failed(_operation: str, error: BaseException) -> None:
        if not finished():
            return
        if isinstance(error, YouTubeStoreWriteError):
            host._announce("Your followed channels could not be saved. Nothing was imported.")
        else:
            host._announce("That file could not be imported. Check the file and try again.")

    try:
        host._task_manager.submit(
            "radio-takeout-import", work, on_success=done, on_failure=failed, safe_to_cancel=False
        )
    except RuntimeError as error:
        failed("", error)


def _summary(added: int, already_there: int) -> str:
    """What happened, in one sentence (pure).

    Counts first, and the "already following" number stated rather than
    silently folded in: importing forty channels and hearing "added 3" with no
    explanation reads as a failure.
    """
    if added and already_there:
        return (
            f"Imported {added} channel{'s' if added != 1 else ''}; "
            f"{already_there} you already followed. Find them under YouTube in Browse Stations."
        )
    if added:
        return (
            f"Imported {added} channel{'s' if added != 1 else ''}. "
            "Find them under YouTube in Browse Stations."
        )
    return (
        f"Nothing new to import: you already follow all "
        f"{already_there} channel{'s' if already_there != 1 else ''} in that file."
    )
