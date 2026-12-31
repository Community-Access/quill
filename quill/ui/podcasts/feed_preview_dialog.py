"""See what a podcast actually is, before subscribing to it.

Add Podcast subscribed straight from a search result, so the only way to find
out what a feed held was to follow it and then unfollow -- which leaves an
episode list, possibly some downloads, and a library entry somebody has to
undo. **Subscribing from a title alone is the thing that produces regret**, and
a title is all a search result shows.

So: a read-only look first. Title, publisher, how many episodes, the show's own
description as a text field somebody arrows through, and the ten most recent
episode titles with their dates -- which between them answer "is this the show
I meant, is it still running, and is it in my language".

Browse can also pass explicit Play and Queue commands to the normal Cast
player; the preview itself never follows a show on those actions.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size

__all__ = ["FeedPreviewDialog"]

#: How many episode titles are shown. Enough to see the run of a show and its
#: cadence; not so many that the list becomes the thing being read.
PREVIEW_EPISODES = 10


class FeedPreviewDialog:
    """Read-only look at a feed. ``show()`` returns True when Subscribe was pressed."""

    def __init__(
        self,
        parent: object,
        *,
        feed: Any,
        announce_cb: Callable[[str], None] | None = None,
        episode_action: Callable[[Any, bool], bool] | None = None,
        transcribe_action: Callable[[Any], None] | None = None,
        allow_follow: bool = True,
        collection_follow: bool = False,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._subscribe = False
        self._allow_follow = allow_follow
        self._episode_action = episode_action
        self._transcribe_action = transcribe_action
        title = str(getattr(feed, "title", "") or "This podcast")
        episodes = list(getattr(feed, "episodes", []) or [])

        self.dialog = wx.Dialog(
            parent,
            title=f"Preview -- {title}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 520))
        root = wx.BoxSizer(wx.VERTICAL)

        from quill.core.podcasts.cast_discovery import feed_feature_summary

        feature_summary = feed_feature_summary(episodes[:PREVIEW_EPISODES])
        publisher = str(getattr(feed, "author", "") or getattr(feed, "publisher", "") or "")
        headline = title if not publisher else f"{title}, by {publisher}"
        count = len(episodes)
        headline += f". {count} episode{'' if count == 1 else 's'}."
        heading = wx.StaticText(self.dialog, label=headline)
        heading.SetName("What this podcast is")
        root.Add(heading, 0, wx.ALL | wx.EXPAND, 10)

        root.Add(
            wx.StaticText(self.dialog, label="&About this podcast:"), 0, wx.LEFT | wx.RIGHT, 10
        )
        self._description = wx.TextCtrl(
            self.dialog,
            value="\n\n".join(
                filter(
                    None,
                    (
                        _plain_text(str(getattr(feed, "description", "") or "No description.")),
                        feature_summary,
                    ),
                )
            ),
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        self._description.SetName("The podcast's own description")
        self._description.SetHelpText(
            "The podcast's description in the publisher's own words, followed by "
            "what its recent episodes offer, such as chapters or transcripts. "
            "Read only; use the arrow keys to read it."
        )
        root.Add(self._description, 1, wx.EXPAND | wx.ALL, 10)

        root.Add(wx.StaticText(self.dialog, label="&Recent episodes:"), 0, wx.LEFT | wx.RIGHT, 10)
        self._episodes = wx.ListBox(
            self.dialog, choices=[_episode_label(row) for row in episodes[:PREVIEW_EPISODES]]
        )
        self._episodes.SetName("The ten most recent episodes")
        self._episodes.SetHelpText(
            "The podcast's most recent episodes. The box below describes the one "
            "you select. Where Play Episode is offered, Enter plays the selected "
            "episode without following the podcast."
        )
        root.Add(self._episodes, 1, wx.EXPAND | wx.ALL, 10)

        # What each episode is about, before you follow (earshot.md E8): a
        # title is often not enough to tell whether a show is for you.
        root.Add(
            wx.StaticText(self.dialog, label="Episode &description:"), 0, wx.LEFT | wx.RIGHT, 10
        )
        self._episode_rows = episodes[:PREVIEW_EPISODES]
        self._episode_description = wx.TextCtrl(
            self.dialog, value="", style=wx.TE_MULTILINE | wx.TE_READONLY
        )
        self._episode_description.SetName("The selected episode's description")
        self._episode_description.SetHelpText(
            "What the episode selected in Recent episodes is about, in the "
            "publisher's own words. Choose another episode to read its description."
        )
        root.Add(self._episode_description, 1, wx.EXPAND | wx.ALL, 10)
        self._episodes.Bind(wx.EVT_LISTBOX, lambda _e: self._show_episode_description())
        if episode_action is not None:
            self._episodes.Bind(wx.EVT_CHAR_HOOK, self._on_episode_key)
            self._episodes.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._play_or_queue(False))
        if transcribe_action is not None:
            self._episodes.Bind(wx.EVT_CONTEXT_MENU, self._episode_menu)
        if self._episode_rows:
            self._episodes.SetSelection(0)
            self._show_episode_description()

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        if episode_action is not None:
            self._add_playback_buttons(buttons)
        if transcribe_action is not None:
            transcribe_btn = wx.Button(self.dialog, label="Transcri&be Episode...")
            transcribe_btn.SetHelpText(
                "Review the selected publisher episode for transcription, without following."
            )
            transcribe_btn.Enable(bool(self._episode_rows))
            transcribe_btn.Bind(wx.EVT_BUTTON, lambda _event: self._transcribe())
            buttons.Add(transcribe_btn, 0, wx.RIGHT, 6)
        subscribe_btn = wx.Button(self.dialog, wx.ID_OK, "&Follow")
        close_btn = wx.Button(self.dialog, wx.ID_CANCEL, "&Close")
        subscribe_btn.SetHelpText(
            (
                "Follow in My Collection Podcasts, separate from your personal library. "
                "No media downloads automatically."
            )
            if collection_follow
            else (
                "Follows this podcast, so its new episodes arrive in your library, "
                "and closes this window."
            )
        )
        close_btn.SetHelpText("Closes this window without following the podcast.")
        if allow_follow:
            buttons.Add(subscribe_btn, 0, wx.RIGHT, 6)
        else:
            subscribe_btn.Hide()
            subscribe_btn.Disable()
            heading.SetLabel(
                headline + " Preview only; following a public collection feed is not available."
            )
        buttons.Add(close_btn, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        self.dialog.SetSizer(root)
        subscribe_btn.Bind(wx.EVT_BUTTON, self._on_subscribe)
        # A wx.Dialog answers ID_CANCEL for free, but this surface can be shown
        # modelessly by a caller that has one, and a Close that does nothing is
        # the failure test_close_button_contract exists to catch.
        # modeless is keyword-only: passing wx.ID_CANCEL positionally raised
        # TypeError here, so this window was never once built and Preview
        # "did nothing" from 2026-08-21 until 2026-11-27.
        bind_close_button(self.dialog, close_btn, modeless=False)
        self._headline = headline

    def _show_episode_description(self) -> None:
        index = self._episodes.GetSelection()
        row = self._episode_rows[index] if 0 <= index < len(self._episode_rows) else None
        text = _plain_text(str(getattr(row, "description", "") or "")) if row else ""
        self._episode_description.SetValue(
            text if text != "No description." else "This episode has no description."
        )

    def _add_playback_buttons(self, buttons: Any) -> None:
        wx = self._wx
        play = wx.Button(self.dialog, label="&Play Episode")
        play.SetHelpText("Play the selected episode without following this podcast.")
        play.Bind(wx.EVT_BUTTON, lambda _event: self._play_or_queue(False))
        queue = wx.Button(self.dialog, label="Add to Play &Queue")
        queue.SetHelpText("Queue the selected episode without following this podcast.")
        queue.Bind(wx.EVT_BUTTON, lambda _event: self._play_or_queue(True))
        for control in (play, queue):
            control.Enable(bool(self._episode_rows))
            buttons.Add(control, 0, wx.RIGHT, 6)

    def _episode_menu(self, _event: Any) -> None:
        index = self._episodes.GetSelection()
        if not 0 <= index < len(self._episode_rows):
            return
        episode = self._episode_rows[index]
        callback = self._transcribe_action
        if callback is None:
            return
        menu = self._wx.Menu()
        try:
            item = menu.Append(self._wx.ID_ANY, "Transcribe Episode...")
            menu.Bind(self._wx.EVT_MENU, lambda _e: callback(episode), item)
            self._episodes.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _transcribe(self) -> None:
        index = self._episodes.GetSelection()
        if not 0 <= index < len(self._episode_rows) or self._transcribe_action is None:
            self._announce("Choose a recent episode first.")
            return
        self._transcribe_action(self._episode_rows[index])

    def _on_episode_key(self, event: Any) -> None:
        if event.GetKeyCode() in (self._wx.WXK_RETURN, self._wx.WXK_NUMPAD_ENTER):
            self._play_or_queue(False)
        else:
            event.Skip()

    def _play_or_queue(self, enqueue: bool) -> None:
        index = self._episodes.GetSelection()
        if not 0 <= index < len(self._episode_rows) or self._episode_action is None:
            self._announce("Choose a recent episode first.")
            return
        if self._episode_action(self._episode_rows[index], enqueue) and not enqueue:
            self.dialog.EndModal(self._wx.ID_CANCEL)

    def _on_subscribe(self, event: Any) -> None:
        self._subscribe = self._allow_follow
        event.Skip()

    def show(self) -> bool:
        from quill.ui.dialog_contract import show_modal_dialog

        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK if self._allow_follow else self._wx.ID_CANCEL,
            affirmative_label="Follow" if self._allow_follow else "Close",
            cancel_id=self._wx.ID_CANCEL,
            escape_id=self._wx.ID_CANCEL,
        )
        self._announce(f"Previewing {self._headline}")
        try:
            answer = show_modal_dialog(self.dialog, "Preview", announce=self._announce)
            return bool(self._allow_follow and self._subscribe and answer == self._wx.ID_OK)
        finally:
            self.dialog.Destroy()


def _plain_text(raw: str) -> str:
    """A feed description as something a text field can hold.

    Feeds put HTML in here more often than not, and a read-only field showing
    ``<p>`` tags is a field somebody has to read around.
    """
    import re

    from quill.core.display_text import clean_display_text, unwrap_escaped_html

    text = re.sub(r"(?i)<\s*br\s*/?>", "\n", unwrap_escaped_html(raw))
    text = re.sub(r"(?i)</\s*(p|div|li)\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return clean_display_text(text).strip() or "No description."


def _episode_label(episode: Any) -> str:
    """One episode row: what it is and when it came out, as one sentence."""
    title = str(getattr(episode, "title", "") or "Untitled episode")
    published = str(getattr(episode, "published", "") or "").strip()
    return f"{title}, {published[:10]}" if published else title
