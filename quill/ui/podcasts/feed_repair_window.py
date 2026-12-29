"""Review Feed Repairs: the shows whose feeds stopped working, and what Cast found.

Easy first. Most of the time the whole job is one key: the list opens on the
first show, its findings are right below it, and **Enter updates it** to the
address Cast suggests. Three buttons carry the three everyday answers --
Update, Keep Old Address, Remind Me Later -- and everything rarer (another
candidate, an address you know, the show's website, copying the findings,
searching again, removing the show) is on the row's own menu (Applications
key or Shift+F10) and on **More Actions...**, so the window never asks a
listener to tab past buttons they will not use.

A row reads as one sentence, the same one the findings start with
(``feed_repair_report.summary``): "Saints Podcast: moved to feeds.libsyn.com.
Suggested. 152 episodes, newest 8 December 2026." The findings below are plain
text with a heading per question, so a screen reader can read them line by
line or jump between them.

Update reads the new feed once, carries every played, downloaded and
in-progress episode across, and says what it did -- and Ctrl+Z (or Undo Last
Update on the row's menu) puts it back.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from quill.core.podcasts import feed_repair_store
from quill.core.podcasts.feed_repair import SUGGESTED, RepairFindings
from quill.core.podcasts.feed_repair_report import report, summary
from quill.ui.dpi import dip_size

logger = logging.getLogger(__name__)

__all__ = ["FeedRepairWindow", "open_feed_repairs"]


class FeedRepairWindow:
    """The review list as a peer window: made once, raised and re-read after."""

    TITLE = "Review Feed Repairs"
    MENU_TITLE = "Review Feed &Repairs"

    def __init__(self, parent: Any, *, host: Any) -> None:
        import wx

        self._wx = wx
        self._host = host
        self._rows: list[tuple[Any, RepairFindings]] = []
        self._busy: set[str] = set()
        self._last_updated = ""

        self.frame = wx.Frame(parent, title="Review Feed Repairs", size=dip_size(parent, 900, 620))
        self.frame.SetMinSize(dip_size(self.frame, 640, 460))
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)

        self._summary = wx.StaticText(panel, label="")
        root.Add(self._summary, 0, wx.EXPAND | wx.ALL, 10)

        # Label first: on wxMSW the label constructed before a control is its name.
        list_label = wx.StaticText(panel, label="&Podcasts to review:")
        root.Add(list_label, 0, wx.LEFT | wx.RIGHT, 10)
        self._list = wx.ListBox(panel, style=wx.LB_SINGLE)
        self._list.SetHelpText(
            "Each podcast whose feed stopped working, with what Cast found: where "
            "the show moved and how sure Cast is, or that it found nothing. Enter "
            "updates the selected podcast to the suggested address. Shift+F10 "
            "opens everything else you can do. Nothing here changes until you "
            "choose, and these podcasts are not refreshed while they wait."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        findings_label = wx.StaticText(panel, label="&Findings:")
        root.Add(findings_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self._findings = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self._findings.SetHelpText(
            "Everything Cast found about the selected podcast, under seven headings: "
            "what happened to the old feed, what Cast found, the evidence, old and "
            "new side by side, your listening history, things to know before you "
            "update, and other candidates. Read it line by line; it never changes "
            "anything."
        )
        root.Add(self._findings, 2, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._update_btn = wx.Button(panel, label="&Update to New Address")
        self._update_btn.SetHelpText(
            "Switch this podcast to the address Cast found. Your played, downloaded "
            "and in-progress episodes carry over; episodes only the old feed had "
            "stay as they are. Ctrl+Z puts it back."
        )
        self._keep_btn = wx.Button(panel, label="&Keep Old Address")
        self._keep_btn.SetHelpText(
            "Leave this podcast's address alone and start refreshing it again. Cast "
            "does not suggest a new address for it for a month."
        )
        self._later_btn = wx.Button(panel, label="Remind Me &Later")
        self._later_btn.SetHelpText(
            "Take this podcast off the list for a week. It is not refreshed while "
            "it waits, and nothing changes."
        )
        self._more_btn = wx.Button(panel, label="&More Actions...")
        self._more_btn.SetHelpText(
            "Everything else for this podcast: choose another candidate, enter an "
            "address you know, open the show's website, copy the findings, look "
            "again, undo the last update, or stop following the podcast."
        )
        close_btn = wx.Button(panel, label="Close")
        close_btn.SetHelpText("Close this window. Nothing on the list changes.")
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self.frame, close_btn, modeless=True)
        for button in (self._update_btn, self._keep_btn, self._later_btn, self._more_btn):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer()
        buttons.Add(close_btn, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        panel.SetSizer(root)

        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._show_selected())
        self._list.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self._on_update())
        self._list.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu)
        self._list.Bind(wx.EVT_CHAR_HOOK, self._on_list_key)
        self._update_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_update())
        self._keep_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_keep())
        self._later_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_later())
        self._more_btn.Bind(wx.EVT_BUTTON, lambda _e: self._open_menu(self._more_btn))

        self.frame.CentreOnParent()
        self._reload()

    # -- the list ------------------------------------------------------------ #

    @property
    def _library(self) -> Any:
        return self._host._podcast_library

    def _reload(self, *, keep_id: str = "") -> None:
        self._rows = feed_repair_store.reviews(self._library)
        self._list.Set([
            f"{summary(findings)} Updating." if str(show.id) in self._busy else summary(findings)
            for show, findings in self._rows
        ])
        wanted = next((i for i, (show, _f) in enumerate(self._rows) if str(show.id) == keep_id), 0)
        if self._rows:
            self._list.SetSelection(min(wanted, len(self._rows) - 1))
        self._update_summary()
        self._show_selected()

    def _update_summary(self) -> str:
        total = len(self._rows)
        suggested = sum(1 for _s, f in self._rows if f.status == SUGGESTED)
        if not total:
            said = "Nothing needs review. Every feed Cast follows is working or waiting."
        else:
            said = (
                f"{total} podcast{'' if total == 1 else 's'} to review; "
                f"Cast suggests a new address for {suggested}."
            )
        self._summary.SetLabel(said)
        return said

    def _selected(self) -> tuple[Any, RepairFindings] | None:
        index = self._list.GetSelection()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _show_selected(self) -> None:
        picked = self._selected()
        if picked is None:
            self._findings.SetValue("")
            for button in (self._update_btn, self._keep_btn, self._later_btn, self._more_btn):
                button.Enable(False)
            return
        show, findings = picked
        self._findings.SetValue(report(findings))
        self._findings.SetInsertionPoint(0)
        self._update_btn.Enable(findings.best is not None and str(show.id) not in self._busy)
        for button in (self._keep_btn, self._later_btn, self._more_btn):
            button.Enable(True)

    def _on_list_key(self, event: Any) -> None:
        if event.GetKeyCode() in (self._wx.WXK_RETURN, self._wx.WXK_NUMPAD_ENTER):
            self._on_update()
            return
        event.Skip()

    def _on_context_menu(self, event: Any) -> None:
        wx = self._wx
        position = event.GetPosition()
        if position == wx.DefaultPosition and self._list.GetSelection() != wx.NOT_FOUND:
            # From the keyboard: open at the selected row, not at the mouse.
            rect = self._list.GetItemRect(self._list.GetSelection())
            self._open_menu(self._list, rect.GetBottomLeft())
        else:
            self._open_menu(self._list)

    # -- the everyday answers -------------------------------------------------- #

    def _on_update(self, feed_url: str = "") -> None:
        picked = self._selected()
        if picked is None:
            return
        show, findings = picked
        if getattr(show, "public_collection_only", False):
            self._host._announce(
                "Collection feeds cannot be replaced here. Follow a new entry instead."
            )
            return
        target = feed_url or (findings.best.feed_url if findings.best else "")
        if not target:
            self._host._announce(
                f"Cast found no new address for {show.title}. More Actions has Enter "
                "Address, if you know it."
            )
            return
        show_id = str(show.id)
        if show_id in self._busy:
            self._host._announce(f"Still updating {show.title}.")
            return
        self._busy.add(show_id)
        self._list.SetFocus()  # before the button it was pressed on is disabled
        self._update_btn.Enable(False)
        # Said before: reading the new feed takes a moment.
        self._host._announce(f"Updating {show.title}...")

        def work() -> Any:
            from quill.core.podcasts.feed_reader import fetch_and_parse_feed

            return fetch_and_parse_feed(target)

        def done(_op: str, info: Any) -> None:
            self._busy.discard(show_id)
            current = self._library.find_show(show_id)
            if current is None:
                return
            applied = feed_repair_store.apply_repair(
                self._library, current, target, list(info.episodes)
            )
            self._host._save_podcast_library()
            from quill.ui import undo_last_ui

            _remember_undo(self._host, current)
            self._last_updated = show_id
            _refresh_feed(self._host, show_id)
            self._after_change(
                undo_last_ui.offer(
                    f"{current.title} updated. {applied.matched:,} of your episodes carried over."
                )
            )

        def failed(_op: str, error: BaseException) -> None:
            self._busy.discard(show_id)
            self._show_selected()
            sentence = str(error).split("] ", 1)[-1]
            self._host._announce(
                f"{show.title} was not updated: the new address did not answer. {sentence}"
            )

        self._host._task_manager.submit(
            "podcast-feed-repair-update", work, on_success=done, on_failure=failed
        )

    def _on_keep(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, _findings = picked
        feed_repair_store.keep_old_address(self._library, show)
        self._host._save_podcast_library()
        self._after_change(f"Kept {show.title}'s address. It is refreshed again.")

    def _on_later(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, _findings = picked
        feed_repair_store.remind_later(self._library, show)
        self._host._save_podcast_library()
        self._after_change(f"{show.title} comes back to this list in a week.")

    # -- everything else: one menu ---------------------------------------------- #

    def _open_menu(self, anchor: Any, where: Any = None) -> None:
        wx = self._wx
        picked = self._selected()
        if picked is None:
            return
        show, findings = picked
        menu = wx.Menu()
        entries: list[tuple[str, Callable[[], None], bool]] = [
            ("&Update to New Address", self._on_update, findings.best is not None),
            ("Choose &Another Address...", self._on_choose, len(findings.candidates) > 1),
            ("&Enter Address...", self._on_enter, True),
            ("Open the Show's &Website", self._on_website, bool(_website(findings))),
            ("&Copy Findings", self._on_copy, True),
            ("Look A&gain", self._on_again, not getattr(self._host, "_safe_mode", False)),
            ("&Keep Old Address", self._on_keep, True),
            ("Keep Old Address and &Don't Suggest Again", self._on_never, True),
            ("Remind Me &Later", self._on_later, True),
            ("U&ndo Last Update", self._on_undo, feed_repair_store.can_undo(self._library, show)),
            ("Stop &Following This Podcast...", self._on_remove, True),
        ]
        for label, action, enabled in entries:
            item_id = wx.NewIdRef()
            menu.Append(item_id, label)
            menu.Enable(item_id, enabled)
            menu.Bind(wx.EVT_MENU, lambda _e, run=action: run(), id=item_id)
        try:
            if where is None:
                anchor.PopupMenu(menu)
            else:
                anchor.PopupMenu(menu, where)
        finally:
            menu.Destroy()

    def _on_choose(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, findings = picked
        wx = self._wx
        choices = [
            f"{c.check.title or c.feed_url} ({_sureness(c)}, "
            f"{c.check.episode_count:,} episodes): {c.feed_url}"
            for c in findings.candidates
        ]
        dialog = wx.SingleChoiceDialog(
            self.frame, "Which address should this podcast use?", "Choose Another Address", choices
        )
        try:
            from quill.ui.dialog_contract import show_modal_dialog

            if show_modal_dialog(dialog, "Choose Another Address") != wx.ID_OK:
                return
            chosen = findings.candidates[dialog.GetSelection()].feed_url
        finally:
            dialog.Destroy()
        feed_repair_store.choose(self._library, show, chosen)
        self._host._save_podcast_library()
        self._reload(keep_id=str(show.id))
        self._say_later(f"{show.title} will use {chosen} when you update.")

    def _on_enter(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, _findings = picked
        wx = self._wx
        dialog = wx.TextEntryDialog(
            self.frame,
            f"The feed address for {show.title}. Cast checks it before offering it.",
            "Enter Address",
        )
        try:
            from quill.ui.dialog_contract import show_modal_dialog

            if show_modal_dialog(dialog, "Enter Address") != wx.ID_OK:
                return
            address = dialog.GetValue().strip()
        finally:
            dialog.Destroy()
        if not address:
            return
        self._search(show, extra_urls=(address,))

    def _on_again(self) -> None:
        picked = self._selected()
        if picked is not None:
            self._search(picked[0])

    def _search(self, show: Any, *, extra_urls: tuple[str, ...] = ()) -> None:
        from quill.ui.podcasts.feed_repair_hooks import start_search

        show_id = str(show.id)

        def done(findings: RepairFindings | None) -> None:
            if findings is not None:
                self._host._announce(summary(findings))
            self._reload(keep_id=show_id)

        if start_search(self._host, show, extra_urls=extra_urls, on_done=done):
            self._host._announce(f"Looking for {show.title}...")
        else:
            self._host._announce(f"Cast is already looking for {show.title}.")

    def _on_website(self) -> None:
        picked = self._selected()
        url = _website(picked[1]) if picked else ""
        if url:
            import webbrowser

            webbrowser.open(url)

    def _on_copy(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        clipboard = self._wx.TheClipboard
        if not clipboard.Open():
            self._host._announce("The clipboard could not be opened, so nothing was copied.")
            return
        try:
            clipboard.SetData(self._wx.TextDataObject(self._findings.GetValue()))
        finally:
            clipboard.Close()
        self._host._announce("Findings copied.")

    def _on_never(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, _findings = picked
        feed_repair_store.keep_old_address(self._library, show, never=True)
        self._host._save_podcast_library()
        self._after_change(f"Kept {show.title}'s address. Cast won't suggest another.")

    def _on_undo(self) -> None:
        # The updated podcast has usually left the list, so Ctrl+Z means the
        # last one updated here, then the selected one.
        show = self._library.find_show(self._last_updated) if self._last_updated else None
        if show is None:
            picked = self._selected()
            show = picked[0] if picked is not None else None
        if show is None:
            self._host._announce("Nothing to undo.")
            return
        self._last_updated = ""
        undo_update(self._host, show)
        self.refresh_after_change()

    def _on_remove(self) -> None:
        picked = self._selected()
        if picked is None:
            return
        show, _findings = picked
        from quill.ui.podcasts.show_actions import unsubscribe_show_prompt

        removed = unsubscribe_show_prompt(
            self.frame,
            self._library,
            show,
            announce=self._host._announce,
            on_change=lambda: self._host._save_podcast_library(),
            download_queue=getattr(self._host, "_podcast_download_queue", None),
        )
        if removed:
            self.refresh_after_change()

    # -- peer window contract ------------------------------------------------------ #

    def _after_change(self, sentence: str) -> None:
        """Rebuild the list, then say the outcome -- after, so the row the
        reader speaks for the rebuilt list does not talk over it."""
        self.refresh_after_change()
        if not self._rows:
            sentence = f"{sentence} Nothing left to review."
        self._say_later(sentence)

    def _say_later(self, sentence: str) -> None:
        self._wx.CallLater(150, lambda: self._host._announce(sentence, force=True))

    def refresh_after_change(self) -> None:
        picked = self._selected()
        index = self._list.GetSelection()
        keep = str(picked[0].id) if picked else ""
        self._reload(keep_id=keep)
        if keep and all(str(s.id) != keep for s, _f in self._rows) and self._rows:
            self._list.SetSelection(min(max(index, 0), len(self._rows) - 1))
            self._show_selected()
        focused = self._wx.Window.FindFocus()
        if focused is not None and not focused.IsEnabled():
            self._list.SetFocus()
        _changed_elsewhere(self._host)

    def menu_rows(self) -> list[tuple[str, Callable[[], None]]]:
        # Update's outcome offers Ctrl+Z; this frame has its own menu bar, so
        # the key has to be here too, or the offer would be a promise it broke.
        return [("&Undo Last Update	Ctrl+Z", self._on_undo)]

    def focus_target(self) -> Any:
        return self._list

    def refresh(self) -> None:
        picked = self._selected()
        self._reload(keep_id=str(picked[0].id) if picked else "")

    def summary(self) -> str:
        return str(self._summary.GetLabel())


def _sureness(candidate: Any) -> str:
    return "Suggested" if candidate.confidence == SUGGESTED else "Possible match"


def _website(findings: RepairFindings) -> str:
    best = findings.best
    return (best.check.homepage if best else "") or findings.old.homepage


def _refresh_feed(host: Any, show_id: str) -> None:
    try:
        from quill.ui.podcasts.feed_refresh import refresh_feed

        refresh_feed(host, show_id)
    except Exception:  # noqa: BLE001 - the update is saved; a refresh can wait
        logger.debug("Refresh after Feed Repair update failed", exc_info=True)


def _changed_elsewhere(host: Any) -> None:
    """The tree's Needs Review row follows the list: it loses a show as the
    show leaves review, and disappears with the last one."""
    hook = getattr(host, "_reload_library_tree", None)
    if callable(hook):
        hook()


def _remember_undo(host: Any, show: Any) -> None:
    """Ctrl+Z after an update puts the old address back (Undo Last)."""
    from quill.ui import undo_last_ui

    show_id = str(show.id)

    def _undo() -> None:
        current = host._podcast_library.find_show(show_id)
        if current is not None:
            undo_update(host, current)

    undo_last_ui.remember(
        "Update to New Address", str(show.title), "the old address and episode links", _undo
    )


def undo_update(host: Any, show: Any) -> None:
    if feed_repair_store.undo_last_repair(host._podcast_library, show):
        host._save_podcast_library()
        host._announce(f"{show.title} is back at its old address.")
    else:
        host._announce(f"{show.title} has no update to undo.")
    window = host.__dict__.get("_feed_repair_window")
    if window is not None:
        try:
            window.refresh()
        except RuntimeError:
            pass


def open_feed_repairs(
    host: Any, *, focus: bool = True, opener: Any = None, show_id: str = ""
) -> FeedRepairWindow:
    """Podcasts > Review Feed Repairs...: the list, on its first podcast -- or,
    from a show under Needs Review in the tree, on that show (*show_id*)."""
    from quill.ui.podcasts.peer_window import open_peer

    # The row is chosen before the window takes focus, so the reader speaks
    # that show's row on arrival rather than the first one and then a jump.
    existing = host.__dict__.get("_feed_repair_window")
    if show_id and existing is not None:
        try:
            existing._reload(keep_id=show_id)
        except RuntimeError:  # destroyed; open_peer makes a new one
            pass

    def make(owner: Any) -> FeedRepairWindow:
        made = FeedRepairWindow(owner.frame, host=owner)
        if show_id:
            made._reload(keep_id=show_id)
        return made

    window: FeedRepairWindow = open_peer(
        host, "_feed_repair_window", make, focus=focus, opener=opener
    )
    # An empty list says nothing by itself, so the summary answers the question
    # the window was opened to ask. With rows, the first row already says it.
    if focus and not window._rows:
        host._announce(window.summary())
    return window
