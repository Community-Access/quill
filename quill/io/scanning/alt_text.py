"""Per-page alternative text kept with a Scan page and bound to its image version."""

import io
from pathlib import Path

from PIL import Image

from quill.core.ai.reviewed_picture_alt import PURPOSE_KEY, known_purpose
from quill.io.picture_clean_copy import SharePicture, prepare_share_picture
from quill.io.scanning.document import ScanPage
from quill.io.scanning.working_page import working_image

#: The shared reviewed-picture lengths, in order, and the page field each is kept in.
FIELDS = {
    "Concise": "alt_concise",
    "Short": "alt_short",
    "Medium": "alt_medium",
    "Long / extended description": "alt_extended",
}
#: Longest side of the reviewed picture. Bounded so one request stays within
#: every supported provider's image limit; the reviewer sees these exact pixels.
MAX_SIDE = 2048


def page_drafts(page: ScanPage) -> dict[str, str]:
    """The page's four lengths, and its purpose under PURPOSE_KEY."""
    drafts = {length: getattr(page, field) for length, field in FIELDS.items()}
    drafts[PURPOSE_KEY] = known_purpose(page.alt_purpose)
    return drafts


def _stored_purpose(purpose: object) -> str:
    """Informative is stored as "", so opening and closing changes nothing."""
    name = known_purpose(purpose)
    return "" if name == "Informative" else name


def keep_drafts(page: ScanPage, drafts: dict[str, str], version: str) -> bool:
    """Store reviewed text on the page. Return False, changing nothing, when unchanged."""
    values = {field: str(drafts.get(length, "")) for length, field in FIELDS.items()}
    values["alt_purpose"] = _stored_purpose(drafts.get(PURPOSE_KEY))
    if all(getattr(page, field) == value for field, value in values.items()):
        return False
    for field, value in values.items():
        setattr(page, field, value)
    page.alt_version = version
    return True


def needs_review(page: ScanPage, version: str) -> bool:
    """Existing text written for other pixels is kept but marked for review."""
    written = any(getattr(page, field) for field in FIELDS.values())
    return written and page.alt_version != version


def is_sensitive(page: ScanPage) -> bool:
    """A paired sensitive card side (#4053 guard) is never sent anywhere."""
    return bool(getattr(page, "pair_id", ""))


def page_picture(image: Path, turns: int) -> tuple[SharePicture, tuple[int, int]]:
    """Render the working page as a new metadata-free PNG. The original stays untouched."""
    with working_image(image, turns) as source, Image.open(source) as original:
        if original.width * original.height > 40_000_000:
            raise ValueError("Page exceeds image limit")
        original.thumbnail((MAX_SIDE, MAX_SIDE))
        size = original.size
        staged = io.BytesIO()
        original.save(staged, format="PNG")
    staged.seek(0)
    return prepare_share_picture(staged, "PNG"), size
