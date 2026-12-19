"""QuillPress File > Open Document as Page and its single-draft undo."""

from __future__ import annotations

from html import escape
from typing import Any

from quill.core.wordpress import local, site, site_media
from quill.core.wordpress.press_word import Page, read_page
from quill.ui import wordpress_dialogs as dlg
from quill.ui import wordpress_listen_dialogs as ldlg
from quill.ui.wordpress_open_commands import item_properties


def _create(api: Any, page: Page) -> site.Item:
    blocks = page.blocks
    for index, (token, data, mime) in enumerate(page.pictures, 1):
        ext = "png" if mime == "image/png" else "jpg"
        media = site_media.upload_media(api, f"page-image-{index}.{ext}", data, mime)
        if not media.id or not media.source_url.startswith(("https://", "http://")):
            raise ValueError("Unconfirmed image")
        blocks = blocks.replace(token, escape(media.source_url))
    draft = site.Item(0, "page", page.title, blocks, "draft")
    raw = api.post(site.kind_route("page"), draft.to_body(), context="edit")
    if raw.get("status") != "draft" or raw.get("type") != "page":
        raise ValueError("Unconfirmed draft")
    item = site.item_from_payload(raw, "page")
    if not item.id or not item.content:
        raise ValueError("Missing draft content")
    return item


def open_document(cmd: Any) -> None:
    host = cmd.host
    if getattr(cmd, "_creating_page", False):
        host.announce("Wait for the current draft to finish before importing another.")
        return
    store = cmd.need_site()
    if store is None:
        return
    title = "Open Document as Page"
    profile = cmd.pick_site(store, title)
    if not profile:
        return
    path = ldlg.pick_file(
        host.parent,
        host.show_modal,
        title=title,
        wildcard="Word and Rich Text (*.docx, *.rtf)|*.docx;*.rtf",
    )
    if not path:
        return
    original = host.current_path(), host.current_text()

    def failed(exc: BaseException) -> None:
        cmd._creating_page = False
        host.announce(
            "Could not confirm the draft, so check Pages and the Media Library before retrying."
        )

    def preview(page: Page) -> None:
        cmd._creating_page = False
        images = " Upload the pictures to the Media Library and" if page.pictures else ""
        question = " make" if images else " Make"
        if not dlg.confirm(
            host.parent,
            host.show_modal,
            title=title,
            message=f"{page.summary()}{images}{question} a draft on {profile.name}?",
            yes_label="Make Draft",
        ):
            return
        api = cmd.api(profile)

        def saved(item: site.Item) -> None:
            cmd._creating_page = False
            if original != (host.current_path(), host.current_text()):
                host.announce(f"Draft saved on {profile.name}, so use Open to review it.")
                return
            copy = local.WorkingCopy(
                profile.id,
                "page",
                local.new_local_id(),
                item.id,
                item.title,
                item.content,
                "html",
                item_properties(item),
                item.modified_gmt,
                item.link,
            )
            try:
                target = cmd.local.write_document(copy)
                host.open_path(target)
            except OSError:
                host.announce(f"Draft saved on {profile.name}, so use Open to try again.")
                return
            if host.current_path() != target:
                host.announce(f"Draft saved on {profile.name}, so use Open to try again.")
                return
            cmd._imported_page = (
                copy.key,
                profile.site_url,
                profile.username,
                item,
                host.current_text(),
            )
            host.announce(f"Saved {item.title} as a page draft on {profile.name}.")
            if page.pictures:
                cmd.cmd_alt_text_review()

        cmd._creating_page = True
        host.run_task("WordPress: create page draft", lambda: _create(api, page), saved, failed)

    def unreadable(exc: BaseException) -> None:
        cmd._creating_page = False
        host.announce("Save as DOCX with embedded PNG or JPEG pictures and try again.")

    cmd._creating_page = True
    host.run_task("WordPress: read document", lambda: read_page(path), preview, unreadable)


def undo_document(cmd: Any) -> bool:
    record = getattr(cmd, "_imported_page", None)
    if record is None:
        return False
    key, address, user, saved, text = record
    host = cmd.host
    copy = cmd.local.copy_for_path(host.current_path())
    if (
        not copy
        or copy.key != key
        or copy.remote_id != saved.id
        or copy.status != "draft"
        or host.current_text() != text
        or not saved.modified_gmt
        or copy.base_modified_gmt != saved.modified_gmt
    ):
        return False
    found = cmd.current()
    if not found:
        return True
    _, profile = found
    if (profile.site_url, profile.username) != (address, user):
        host.announce("The connection changed, so check the site before undoing.")
        return True
    if not dlg.confirm(
        host.parent,
        host.show_modal,
        title="Undo Page Import",
        message=(
            f"Move the draft '{saved.title}' on {profile.name} to the Trash? "
            "Uploaded pictures stay in the Media Library."
        ),
        yes_label="Move to Trash",
    ):
        return True
    api = cmd.api(profile)

    def work() -> site.Item | None:
        if site.load_item(api, "page", saved.id) != saved:
            return None
        return site.trash_item(api, "page", saved.id)

    def failed(exc: BaseException) -> None:
        host.announce("Could not confirm Trash, so check Pages before trying again.")

    def done(item: site.Item | None) -> None:
        if item is None:
            host.announce("The page changed, so open it again to review the draft.")
        elif item.id != saved.id or item.status != "trash":
            failed(ValueError())
        else:
            copy.status = "trash"
            copy.base_modified_gmt = item.modified_gmt
            cmd.local.save(copy)
            host.announce(f"Moved {saved.title} to the Trash on {profile.name}.")

    cmd._imported_page = None
    host.run_task("WordPress: undo page import", work, done, failed)
    return True
