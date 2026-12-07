"""Publish dialog support: outcomes after the window closed, and the SFTP password store.

Split from ``publish_dialog.py`` (GATE-11). An upload or Auphonic run keeps going
on a worker after Publish is closed; everything it calls back into goes through
here so a destroyed window is skipped rather than touched.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import wx

from quill.core.i18n import _
from quill.core.publish.destinations import SftpDestination
from quill.ui.dialog_contract import show_message_box

_log = logging.getLogger("quill.ui.audio_studio.publish_dialog")


class PublishSupportMixin:
    """Lifetime-safe messages, the background-outcome announcer, and the password store."""

    #: Set when the window is destroyed (``EVT_WINDOW_DESTROY``).
    _gone = False

    def _on_destroyed(self, event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is self:
            self._gone = True
        event.Skip()

    def _error(self, message: str) -> None:
        show_message_box(
            message,
            str(_("Publish Audiobook")),
            wx.OK | wx.ICON_ERROR,
            None if self._gone else self,
        )

    def _info(self, message: str) -> None:
        show_message_box(
            message,
            str(_("Publish Audiobook")),
            wx.OK | wx.ICON_INFORMATION,
            None if self._gone else self,
        )

    def _finish(self, done: Callable[[object], str], result: object) -> None:
        """Announce the outcome of a background run, even if this window has closed."""
        try:
            text = done(result)
        except RuntimeError:  # a widget the outcome wanted to refresh is gone
            return
        self._announce(text)

    def _load_password(self, dest: SftpDestination) -> str | None:
        try:
            from quill.platform.windows.credential_manager import load_generic_credential

            credential = load_generic_credential(dest.credential_target)
            return credential.secret if credential is not None else None
        except Exception:  # noqa: BLE001 - no credential store on this platform
            return None

    def _save_password(self, dest: SftpDestination, password: str) -> bool:
        try:
            from quill.platform.windows.credential_manager import save_generic_credential

            save_generic_credential(dest.credential_target, password, user_name=dest.username)
        except Exception:  # noqa: BLE001
            _log.warning("Could not store the SFTP password in the credential manager")
            return False
        return True

    def _on_write_feed(self) -> None:
        from quill.core.publish.rss import FeedItem, write_rss
        from quill.core.speech.ffmpeg import probe_duration_ms

        media_url = self._media_url.GetValue().strip()
        if not media_url:
            dest = self.collect_destination()
            from quill.core.publish.sftp_publish import public_url

            media_url = public_url(dest, self._book.path.name)
        if not media_url:
            self._error(str(_("Give the public URL where the audio will live (or a URL base).")))
            return
        out = self._book.path.with_suffix(".rss")
        if out.exists():
            answer = show_message_box(
                str(_("{name} already exists next to the book. Replace it?")).format(name=out.name),
                str(_("Write feed file")),
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            if answer != wx.YES:
                return
        book = self._book
        self._announce(str(_("Writing {name}").format(name=out.name)))

        def work(_progress: Callable[[str, int, int], None]) -> object:
            # ffprobe is a subprocess: it runs on the background pool, not in
            # the button handler.
            item = FeedItem(
                path=book.path,
                media_url=media_url,
                title=book.tags.album or book.path.stem,
                duration_s=probe_duration_ms(book.path) // 1000,
                has_chapters=book.path.with_suffix(".chapters.json").is_file(),
            )
            return write_rss([item], book.tags, out, feed_url=media_url)

        def done(result: object) -> str:
            name = result.name if isinstance(result, Path) else out.name
            self._info(
                str(
                    _(
                        "Wrote {name}. Upload it (and the audio) to your server, then"
                        " subscribe to its public URL in any podcast app."
                    ).format(name=name)
                )
            )
            return str(_("Wrote {name} next to the book").format(name=name))

        self._run(str(_("Write feed file")), work, done)
