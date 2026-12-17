"""Post a clip to Mastodon from the Clips window (Podcast PR 9).

The order is: check the account can attach audio, check the clip will fit the
server's limit, cut the audio exactly as Save would (``render_for``), and only
then open the compose dialog. **Nothing is uploaded or posted until the person
presses Post there**; the post's address is spoken afterwards. A text-only post
with the link needs none of this and is always offered when audio cannot be
attached.
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from threading import Event
from typing import Any

import wx

from quill.core.mastodon import accounts as account_store
from quill.core.mastodon import client, media
from quill.core.podcasts import chapter_audio as ca
from quill.core.podcasts import clip_post
from quill.core.podcasts import clips as cl

__all__ = ["post_clip"]

_AGAIN = (
    "This account was connected before QUILL could attach audio, so it needs to sign in "
    "again once. Yes opens the account list to remove it and add it back. No posts the "
    "words and a link to the episode instead, with no audio."
)


def _ask(window: Any, text: str, title: str, style: int) -> int:
    box = wx.MessageDialog(window.frame, text, title, style)
    try:
        return int(window._show(box, title))
    finally:
        box.Destroy()


def post_clip(window: Any, clip: cl.Clip) -> None:
    host = window._host
    if getattr(host, "_safe_mode", False):
        window._say("Mastodon posting is disabled in Safe Mode.")
        return
    from quill.ui.mastodon_dialogs import MastodonAccountsDialog

    accounts = account_store.list_accounts()
    if not accounts:
        window._say("Add a Mastodon account to post.")
        MastodonAccountsDialog(host.frame, announce=host._announce).show()
        accounts = account_store.list_accounts()
        if not accounts:
            return
    pair = window._resolve(clip)
    if pair is None:
        return
    show, episode = pair
    account = account_store.get_account(account_store.default_account_id() or "") or accounts[0]
    with_audio = True
    if media.needs_media_scope(account.scopes):
        answer = _ask(window, _AGAIN, "Sign In Again?", wx.YES_NO | wx.CANCEL | wx.YES_DEFAULT)
        if answer == wx.ID_YES:
            MastodonAccountsDialog(host.frame, announce=host._announce).show()
            return
        if answer != wx.ID_NO:
            return
        with_audio = False
    audio = Path(str(getattr(episode, "downloaded_path", "") or ""))
    if with_audio and not audio.is_file():
        window._say("Download the episode first; the audio is cut from the saved file.")
        return
    from quill.ui.dialog_contract import dialog_alive
    from quill.ui.podcasts import chapter_list_actions as act

    if window.job is not None:
        window._say("Please wait for the current clip task to finish.")
        return
    # Escape hides this peer, which can be reopened before a request returns.
    # Bind once for the frame lifetime, with a fresh cancellation flag per post.
    if not hasattr(window, "_clip_post_cancel"):

        def on_show(event: Any) -> None:
            if not event.IsShown():
                window._clip_post_cancel.set()
            event.Skip()

        window.frame.Bind(wx.EVT_SHOW, on_show)
    dismissed = window._clip_post_cancel = Event()
    selected = replace(clip)
    instance = account.instance_url

    def current() -> bool:
        if (
            dismissed.is_set()
            or window._clip_post_cancel is not dismissed
            or getattr(host, "_cast_closing", False)
            or getattr(host, "_cast_closed", False)
            or getattr(host, "_safe_mode", False)
            or not dialog_alive(window.frame)
            or not window.frame.IsShown()
            or not window.frame.IsActive()
            or window.selected() != [selected]
        ):
            return False
        live = window._resolve(selected)
        return (
            live is not None
            and live[0] is show
            and live[1] is episode
            and (not with_audio or Path(episode.downloaded_path or "") == audio)
            and account_store.get_account(account.id) == account
        )

    def work(job: act.Job) -> tuple[media.MediaLimits | None, int, Event] | None:
        if dismissed.is_set() or job.cancel.is_set():
            return None
        limits = media.media_limits(instance) if with_audio else None
        if dismissed.is_set() or job.cancel.is_set():
            return None
        try:
            limit = client.instance_character_limit(instance)
        except client.MastodonError:
            limit = client.DEFAULT_CHARACTER_LIMIT
        return limits, limit, job.cancel

    def done(result: tuple[media.MediaLimits | None, int, Event] | None) -> None:
        if result is None or result[2].is_set() or not current():
            return
        limits, limit, _ = result
        if limits is None or not limits.accepts_mp3:
            if limits is not None:
                window._say("This server does not accept MP3 audio. Posting the words and link.")
            _compose(window, selected, show, episode, None, account, [account], limit)
            return
        chosen = selected
        if not media.fits(selected.length_ms, limits):
            longest = media.longest_clip_ms(limits)
            question = (
                f"This clip is {cl.spoken_length(selected.length_ms)}, more than the server takes. "
                f"Shorten it to the first {cl.spoken_length(longest)}?"
            )
            if _ask(window, question, "Clip Too Long", wx.YES_NO | wx.YES_DEFAULT) != wx.ID_YES:
                return
            chosen = replace(selected, end_ms=selected.start_ms + longest)
        if current():
            window._say("Cutting the clip.")
            _cut_then_compose(
                window, chosen, show, episode, audio, account, accounts, limit, current
            )

    window._say("Checking the Mastodon server. Close Clips to cancel.")
    act._spawn(window, "clip-post-limits", work, done)


def _cut_then_compose(
    window: Any,
    clip: cl.Clip,
    show: Any,
    episode: Any,
    audio: Path,
    account: Any,
    accounts: Any,
    limit: int = client.DEFAULT_CHARACTER_LIMIT,
    current: Callable[[], bool] | None = None,
) -> None:
    from quill.ui.podcasts import chapter_list_actions as act
    from quill.ui.podcasts.clip_host import render_for

    scratch = Path(tempfile.mkdtemp(prefix="quill-clip-post-"))
    name = ca.chapter_file_name(
        ca.DEFAULT_PATTERN,
        podcast=str(show.title),
        episode=str(episode.title),
        chapter=clip.title,
        ext="mp3",
    )
    target = scratch / name
    render = render_for(clip, int(float(episode.duration_seconds or 0) * 1000))
    tags = ca.ChapterTags(str(show.title), str(episode.title), clip.title)

    def work(job: Any) -> tuple[Path, Event]:
        try:
            path = ca.cut_chapter(
                audio,
                target,
                render.start_ms,
                render.end_ms,
                tags=tags,
                audio_filter=render.audio_filter(),
            )
            return path, job.cancel
        except BaseException:
            # done() never runs for a failed or cancelled cut, so the scratch
            # folder (and any partial MP3) would be left behind for good.
            shutil.rmtree(scratch, ignore_errors=True)
            raise

    def done(result: tuple[Path, Event]) -> None:
        path, cancelled = result
        try:
            if not cancelled.is_set() and (current is None or current()):
                _compose(window, clip, show, episode, path, account, accounts, limit)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    act._spawn(window, "clip-post-cut", work, done)


def _compose(
    window: Any,
    clip: cl.Clip,
    show: Any,
    episode: Any,
    path: Path | None,
    account: Any,
    accounts: Any,
    limit: int,
) -> None:
    from quill.ui.mastodon_dialogs import MastodonComposeDialog
    from quill.ui.podcasts.chapter_list_open import _episode_cues
    from quill.ui.podcasts.clip_host import preview

    host = window._host
    cues = ca.cues_between(_episode_cues(show.id, episode.guid), clip.start_ms, clip.end_ms)
    words = " ".join(c.text for c in cues)
    text = clip_post.post_text(
        clip,
        str(show.title),
        str(episode.title),
        words,
        str(getattr(episode, "link", "") or ""),
        limit,
    )
    dialog = MastodonComposeDialog(
        window.frame,
        initial_text=text,
        initial_character_limit=limit,
        accounts=accounts,
        default_account_id=account.id,
        announce=host._announce,
        spell_review=getattr(host, "_spell_review_textctrl", None),
        media_path=path,
        media_alt=words,
        on_preview=(lambda: preview(host, clip)) if path is not None else None,
    )
    if dialog.show() == wx.ID_OK:
        url = dialog.posted_url or ""
        host._announce("Posted to Mastodon." + (f" {url}" if url else ""))
