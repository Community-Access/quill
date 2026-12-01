"""Book details lookup and cover download for the Studio's Book page.

Split from ``pages_shared.py`` (GATE-11). Both calls are network requests, so
they run on a worker through :func:`quill.ui.off_thread.run_off_thread` and the
answer lands on the UI thread only while the page is alive and the request is
still the newest (family #3828).
"""

from __future__ import annotations

from pathlib import Path

import wx

from quill.core.i18n import _
from quill.ui.dialog_contract import show_message_box


def _announce(message: str) -> None:
    from quill.platform.sr_announce import announce

    announce(message)


class BookLookupMixin:
    """The Look up book details button and its cover offer."""

    def _on_lookup(self) -> None:
        """Fill the fields from Open Library / MusicBrainz (consented, explicit)."""
        title = self.title.GetValue().strip()
        if not title:
            show_message_box(
                str(_("Type the book's title first, then look it up.")),
                str(_("Look up book details")),
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        if not self._lookup_consented:
            answer = show_message_box(
                str(
                    _(
                        "QUILL will contact Open Library and MusicBrainz — free, public"
                        " book catalogs — to search for this title. Only the title and"
                        " author you typed are sent. Continue?"
                    )
                ),
                str(_("Look up book details")),
                wx.YES_NO | wx.ICON_QUESTION,
                self,
            )
            if answer != wx.YES:
                return
            self._lookup_consented = True
        from quill.core.metadata_lookup import search
        from quill.ui.off_thread import run_off_thread

        author = self.author.GetValue().strip()
        self._lookup_token += 1
        mine = self._lookup_token
        run_off_thread(
            lambda: search(title, author),
            lambda results: self._on_lookup_results(title, results),
            failed=self._on_lookup_failed,
            name="studio-book-lookup",
            announce=_announce,
            busy=str(_("Looking up book details")),
            alive=self._lookup_alive,
            current=lambda: mine == self._lookup_token,
        )

    def _lookup_alive(self) -> bool:
        """False once the page is gone: a late reply must not touch dead widgets."""
        try:
            return not self.IsBeingDeleted()
        except RuntimeError:
            return False

    def _on_lookup_failed(self, error: BaseException) -> None:
        show_message_box(
            str(_("The book lookup did not work: {error}")).format(error=error),
            str(_("Look up book details")),
            wx.OK | wx.ICON_INFORMATION,
            self,
        )

    def _on_lookup_results(self, title: str, results: list) -> None:
        if not results:
            show_message_box(
                str(_("No matches were found for that title.")),
                str(_("Look up book details")),
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
            return
        with wx.SingleChoiceDialog(
            self,
            str(_("Choose the matching book; its details fill the form:")),
            str(_("Look up book details")),
            [r.display for r in results],
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # GATE-42-OK: native chooser
                return
            chosen = results[picker.GetSelection()]
        self.title.SetValue(chosen.title or title)
        if chosen.author:
            self.author.SetValue(chosen.author)
        if chosen.genre:
            self.genre.SetValue(chosen.genre)
        if chosen.year:
            self.year.SetValue(chosen.year)
        if chosen.cover_id and not self.cover.GetValue().strip():
            self._offer_cover(chosen.cover_id)

    def _cover_target(self) -> Path | None:
        """Where the fetched jacket should land: cover.jpg beside the sources."""
        if self._source_provider is None:
            return None
        try:
            folder = self._source_provider().source_folder
        except Exception:  # noqa: BLE001 - a half-filled wizard must not crash lookup
            return None
        if not str(folder) or str(folder) == ".":
            return None
        return Path(folder) / "cover.jpg"

    def _offer_cover(self, cover_id: int) -> None:
        """One more consented fetch: the chosen match's jacket as cover.jpg."""
        from quill.core.metadata_lookup import fetch_cover

        target = self._cover_target()
        if target is None:
            return
        answer = show_message_box(
            str(
                _(
                    "The chosen match has a cover image on Open Library."
                    " Download it as {name} next to your audio and use it"
                    " for the book?"
                ).format(name=target.name)
            ),
            str(_("Download cover art")),
            wx.YES_NO | wx.ICON_QUESTION,
            self,
        )
        if answer != wx.YES:
            return
        from quill.ui.off_thread import run_off_thread

        self._cover_token += 1
        mine = self._cover_token

        def failed(exc: BaseException) -> None:
            show_message_box(
                str(exc), str(_("Download cover art")), wx.OK | wx.ICON_INFORMATION, self
            )

        run_off_thread(
            lambda: fetch_cover(cover_id, target),
            lambda written: self.cover.SetValue(str(written)),
            failed=failed,
            name="studio-cover-fetch",
            announce=_announce,
            busy=str(_("Downloading the cover")),
            alive=self._lookup_alive,
            current=lambda: mine == self._cover_token,
        )
