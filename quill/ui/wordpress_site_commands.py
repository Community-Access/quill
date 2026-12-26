"""The picture helpers the media commands share (wordpress.md 6.4).

The commands that lived here moved: comments and categories and tags to
``wordpress_admin_commands.py`` and ``wordpress_terms_commands.py`` (9.8, 9.13),
and the Media Library window and Insert Picture to
``wordpress_media_library.py`` (6.1, 6.4). :class:`WordPressSiteCommands` is
empty and stays only because :class:`~quill.ui.wordpress_commands.WordPressCommands`
lists it; the helpers below are imported by the media modules.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.wordpress import local as lc
from quill.core.wordpress import site as wp
from quill.core.wordpress import site_media as wpm
from quill.ui import wordpress_item_dialogs as idlg


class WordPressSiteCommands:
    # Provided by WordPressCommands.
    host: Any
    local: lc.LocalStore


def picture_markup(
    text_format: str, src: str, answer: idlg.ImageAnswer, *, media_id: int = 0
) -> str:
    alt = answer.alt.replace('"', "'")
    if text_format == "markdown":
        caption = f' "{answer.caption}"' if answer.caption else ""
        options = ([f"id={media_id}"] if media_id else []) + (
            [f"size={answer.size_slug}"] if answer.size_slug else []
        )
        extra = f" {{{' '.join(options)}}}" if options else ""
        return f"\n![{alt}]({src}{caption}){extra}\n"
    width = f' width="{answer.width}"' if answer.width > 0 else ""
    decorative = ' role="presentation"' if answer.decorative else ""
    css = f' class="wp-image-{media_id}"' if media_id else ""
    img = f'<img src="{src}" alt="{alt}"{css}{width}{decorative}/>'
    if answer.link == "file":
        img = f'<a href="{src}">{img}</a>'
    elif answer.link:
        img = f'<a href="{answer.link}">{img}</a>'
    caption = f"<figcaption>{answer.caption}</figcaption>" if answer.caption else ""
    size = f" size-{answer.size_slug}" if answer.size_slug else ""
    return f'\n<figure class="wp-block-image{size}">{img}{caption}</figure>\n'


def picture_size_text(path: Path) -> str:
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
        return f"image is {width} by {height}, {wp.human_size(path.stat().st_size)}"
    except Exception:  # noqa: BLE001 - a picture Pillow cannot read still inserts
        return wp.human_size(path.stat().st_size)


def backup_media(
    api: Any, media: wpm.MediaItem, site_name: str, *, root: Path | None = None
) -> Path:
    """Download a copy before a permanent removal (6.3).

    The site names the file, so the name is made safe for this computer and a
    copy already in the folder is never overwritten: a second file of the same
    name is kept beside it as ``name (2).ext`` (#4698 row 32).
    """
    from urllib.request import Request

    from quill.core.url_guard import web_url
    from quill.core.wordpress.media_tools import CopySizeDiffers, MediaDownloadError

    # The copy is the only thing left once the file is removed, so it is proved
    # before the caller deletes anything (#3820 row 8): a sign-in page, an
    # error page or half a file used to be written as "the backup".
    kept = "Nothing was removed."
    address = web_url(media.source_url)
    if not address:
        raise MediaDownloadError(f"{site_name} gave no web address for this file. {kept}")
    request = Request(address, headers={"User-Agent": "QUILL"})
    with api._opener(request, timeout=api.timeout) as response:
        status = int(getattr(response, "status", 200) or 200)
        headers = getattr(response, "headers", None)
        kind = str(headers.get("Content-Type", "") if headers is not None else "").lower()
        data = response.read()
    expected = int(getattr(media, "filesize", 0) or 0)
    wanted = str(getattr(media, "mime_type", "") or "").lower()
    if status != 200 or not data:
        raise MediaDownloadError(f"{site_name} did not send the file to copy. {kept}")
    if kind.startswith("text/html") and not wanted.startswith("text/html"):
        raise MediaDownloadError(
            f"{site_name} sent a web page instead of the file, so there is no copy. {kept}"
        )
    if expected and len(data) != expected:
        # Asked, not refused (owner decision 2026-12-25): a site that optimises
        # its files after upload often reports the original size.
        raise CopySizeDiffers(
            f"The copy from {site_name} is {wp.human_size(len(data))}, but the library says "
            f"the file is {wp.human_size(expected)}.",
            data,
            len(data),
            expected,
        )
    return save_backup(data, media, site_name, root=root)


def save_backup(
    data: bytes, media: wpm.MediaItem, site_name: str, *, root: Path | None = None
) -> Path:
    """Write the downloaded *data* as the copy, never over an earlier one, and read it back."""
    from quill.core.safe_paths import safe_filename, unique_path
    from quill.core.wordpress.media_tools import MediaDownloadError

    kept = "Nothing was removed."
    base = root if root is not None else Path.home() / "Documents"
    folder = base / "Removed from WordPress" / safe_filename(site_name, fallback="WordPress site")
    name = safe_filename(media.filename or "", fallback=f"media-{media.id}")
    folder.mkdir(parents=True, exist_ok=True)
    for _attempt in range(100):
        target = unique_path(folder, name)
        try:
            with target.open("xb") as out:  # x: never replace a file that appeared meanwhile
                out.write(data)
        except FileExistsError:
            continue
        if target.read_bytes() != data:  # read back: a full disk can leave a short file
            target.unlink(missing_ok=True)
            raise MediaDownloadError(f"The copy could not be written to {folder}. {kept}")
        return target
    raise FileExistsError(f"No free name for {name} in {folder}.")


def remove_anyway(host: Any) -> bool:
    """Ask before removing a file whose whole copy is not the size the site reports (B21).

    Owner decision 2026-12-25: asked, never refused, because a site that
    optimises its files after upload often reports the original size. No is
    the default and Escape answers No, which removes nothing and says so.
    """
    from quill.ui import wordpress_dialogs as dlg

    if dlg.confirm(
        host.parent,
        host.show_modal,
        title="Remove from Library",
        message=(
            "The copy on this computer is a different size from the site's. "
            "Remove it from the library anyway?"
        ),
        yes_label="Yes",
        no_label="No",
    ):
        return True
    host.announce("Nothing was removed.")
    return False
