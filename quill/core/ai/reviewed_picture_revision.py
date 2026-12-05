"""One explicit edit of a reviewed ordinary still; return a separate candidate."""

import io
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.ai import image_generation
from quill.core.assistant_ai import load_provider_api_key
from quill.io.picture_clean_copy import SharePicture, prepare_share_picture


@dataclass(frozen=True)
class RevisionRoute:
    provider: str
    endpoint: str
    model: str


@dataclass(frozen=True)
class RevisionApproval:
    route: RevisionRoute
    version: str
    instructions: str


def _openai_route() -> RevisionRoute:
    """The one supported edit route: the provider's default image model, the
    same one picture generation uses (no edit-only model name in code)."""
    return RevisionRoute(
        "openai", image_generation.EDIT_ENDPOINT, image_generation.DEFAULT_MODELS["openai"]
    )


def revision_route(provider: str, *, safe_mode: bool, ai_enabled: bool) -> RevisionRoute | None:
    if safe_mode or not ai_enabled or provider != "openai" or not load_provider_api_key(provider):
        return None
    return _openai_route()


def revise_picture(
    current: Callable[[], tuple[SharePicture, bool] | None],
    current_route: Callable[[], RevisionRoute | None],
    approval: RevisionApproval | None,
    cancelled: Callable[[], bool],
) -> SharePicture:
    if approval is None or cancelled() or not approval.instructions.strip():
        raise ValueError("Review the selected picture and approve the edit first.")
    selected = current()
    if selected is None or selected[1] is not True:
        raise ValueError("Revision requires a selected, confirmed non-sensitive picture.")
    picture = selected[0]
    if picture.format != "PNG" or picture.version != approval.version:
        raise ValueError("The selected picture changed. Review it again.")
    clean = prepare_share_picture(io.BytesIO(picture.encoded), "PNG")
    if clean.version != approval.version:
        raise ValueError("Review the opaque, metadata-free PNG before sending.")
    route = current_route()
    if route is None or route != approval.route or route != _openai_route():
        raise ValueError("The approved edit service is unavailable.")
    key = load_provider_api_key(route.provider)
    if not key or cancelled():
        raise ValueError("Edit permission changed before sending.")
    returned = image_generation.edit_image(
        "openai", key, clean.encoded, approval.instructions, model=route.model
    )
    if cancelled():
        raise ValueError("The revision was discarded.")
    return prepare_share_picture(io.BytesIO(returned), "PNG")
