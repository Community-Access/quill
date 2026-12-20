"""Validate Office formatting counts before expanding them into text."""

from quill.io.office_text import OfficeReadError


def repeat_count(raw: str, limit: int, description: str, *, minimum: int = 0) -> int:
    try:
        count = int(raw)
    except ValueError:
        count = -1
    if not minimum <= count <= limit:
        raise OfficeReadError(
            f"QUILL cannot expand this {description}, reduce it in the original and try again."
        )
    return count
