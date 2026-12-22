"""Cast Notifications-place actions, extracted without behavior changes."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("quill.ui.podcasts.places_host")


class CastPlaceNoticeMixin:
    """Open, act on and dismiss notifications in the Places host."""

    def _notice_by_id(self, notice_id: str) -> Any:
        from quill.core.notifications import load_notifications

        try:
            return next((n for n in load_notifications() if n.id == notice_id), None)
        except Exception:  # noqa: BLE001
            return None

    def _open_notice(self, notice_id: str) -> None:
        from quill.core.notifications import mark_read

        notice = self._notice_by_id(notice_id)
        if notice is None:
            return
        if not notice.read:
            mark_read(notice.id)
            self._refresh_place(keep=True)
        target = str(getattr(notice, "target", "") or "")
        if not target:
            self._announce("There is nothing to open for this one.")  # type: ignore[attr-defined]
            return
        self.open_notification_target(target)  # type: ignore[attr-defined]

    def _notice_verb(self, notice_id: str, verb: str) -> None:
        """Play Now ("play") or Add to Queue ("queue") on a notice row."""
        from quill.ui.podcasts import notice_actions

        notice = self._notice_by_id(notice_id)
        if notice is None:
            return
        done = (
            notice_actions.play_now(self, notice)
            if verb == "play"
            else notice_actions.add_to_queue(self, notice)
        )
        if done:
            self._refresh_place(keep=True)

    def _dismiss_notice(self, notice_id: str) -> None:
        from quill.core.notifications import load_notifications, save_notifications

        try:
            entries = load_notifications()
            kept = [n for n in entries if n.id != notice_id]
            if len(kept) == len(entries):
                self._announce(  # type: ignore[attr-defined]
                    "Cast could not find this notification. Reopen Notifications and try again."
                )
                return
            save_notifications(kept)
        except Exception as error:  # noqa: BLE001 - keep the row selected for retry
            logger.warning("Could not remove a Cast notification (%s)", type(error).__name__)
            self._announce(  # type: ignore[attr-defined]
                "Cast could not remove this notification. Press Delete to try again."
            )
            return
        self._refresh_place(keep=False)
        self._announce("Notification removed. Nothing it was about was touched.")  # type: ignore[attr-defined]
