"""Undo the last confirmed publication only for its original document and site."""

from __future__ import annotations

from dataclasses import dataclass
from time import monotonic
from typing import Any

from quill.core.wordpress import site
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.workbench_item_versions import ItemText
from quill.ui import wordpress_dialogs as dlg


@dataclass(frozen=True)
class Published:
    key: str
    address: str
    username: str
    saved: ItemText
    before: ItemText | None
    at: float


def _text(item: site.Item) -> ItemText:
    return ItemText(
        f"{site.kind_route(item.kind)}/{item.id}", item.title, item.content, item.modified_gmt
    )


class PublishUndo:
    host: Any
    local: Any
    _last_publication: Published | None = None

    def remember_publication(
        self, copy: Any, profile: Any, item: site.Item, previous: list[site.Item]
    ) -> None:
        self._last_publication = None
        if item.status != "publish" or not item.id or not item.modified_gmt:
            return
        before = previous[0] if previous else None
        if before and before.id != item.id:
            return
        self._last_publication = Published(
            copy.key,
            profile.site_url,
            profile.username,
            _text(item),
            _text(before) if before and before.status == "publish" else None,
            monotonic(),
        )

    def can_undo_publish(self) -> bool:
        record = self._last_publication
        if record is None or monotonic() - record.at > 60 * getattr(
            self.host, "press_undo_minutes", 5
        ):
            return False
        copy = self.local.copy_for_path(self.host.current_path())
        return bool(
            copy
            and copy.key == record.key
            and copy.status == "publish"
            and copy.base_modified_gmt == record.saved.modified_gmt
            and f"{site.kind_route(copy.kind)}/{copy.remote_id}" == record.saved.route
        )

    def cmd_undo_publish(self) -> None:
        record = self._last_publication
        if not record or not self.can_undo_publish():
            self.host.announce(
                "No recent publication here, so use Previous Versions to review changes."
            )
            return
        found = self.current()  # type: ignore[attr-defined]
        if not found:
            return
        copy, profile = found
        if (profile.site_url, profile.username) != (record.address, record.username):
            self.host.announce("The connection changed, so check the site before undoing.")
            return
        before = record.before
        verb = "Restore the previous text of" if before else "Return to draft"
        if not dlg.confirm(
            self.host.parent,
            self.host.show_modal,
            title="Undo Publish",
            message=f"{verb} '{record.saved.title}' on {profile.name}?",
            yes_label="Undo Publish",
        ):
            return
        if self._last_publication is not record or not self.can_undo_publish():
            self.host.announce("The document changed, so check the site before undoing.")
            return
        api = self.api(profile)  # type: ignore[attr-defined]
        self._last_publication = None

        def work() -> site.Item:
            current = site.load_item(api, copy.kind, copy.remote_id)
            if current.status != "publish" or _text(current) != record.saved:
                raise WordPressApiError("The site copy changed, so compare it before undoing.")
            body = (
                {"title": before.title, "content": before.content}
                if before
                else {"status": "draft"}
            )
            raw = api.post(record.saved.route, body, context="edit")
            restored = site.item_from_payload(raw, copy.kind)
            expected = before or record.saved
            if (
                restored.id != copy.remote_id
                or restored.status != ("publish" if before else "draft")
                or not restored.modified_gmt
                or restored.title != expected.title
                or restored.content != expected.content
            ):
                raise WordPressApiError(
                    "Undo was not confirmed, so check the site before trying again."
                )
            return restored

        def done(restored: site.Item) -> None:
            fresh = self.local.load(record.key)
            if (
                fresh
                and fresh.base_modified_gmt == record.saved.modified_gmt
                and fresh.remote_id == restored.id
            ):
                fresh.status = restored.status
                fresh.base_modified_gmt = restored.modified_gmt
                fresh.link = restored.link
                self.local.save(fresh)
            result = "Previous text restored for" if before else "Returned to draft:"
            self.host.announce(f"{result} '{record.saved.title}' on {profile.name}.")

        self.host.run_task(
            "WordPress: undo publish",
            work,
            done,
            lambda exc: self.host.announce(
                exc.plain
                if isinstance(exc, WordPressApiError)
                else "Undo was not confirmed, so check the site."
            ),
        )
