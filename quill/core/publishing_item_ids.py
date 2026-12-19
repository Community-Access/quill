"""What a stored WordPress item reference may be (#4699 D107).

A WordPress post or page id becomes a path segment of a request that carries
the user's application password. A stored ``../users/1``, ``12?status=trash``
or ``12#x`` would steer that request to a different item or endpoint, so an
id is a positive whole number in plain ASCII digits, and nothing else; any
other reference is refused before a request is built.

wx-free, strict-typed.
"""

from __future__ import annotations

__all__ = ["INVALID_ITEM_ID", "is_wordpress_item_id"]

#: What the user hears when a stored reference is refused.
INVALID_ITEM_ID = (
    "This publishing item's stored reference is not a valid WordPress item number, "
    "so nothing was opened or changed."
)


def is_wordpress_item_id(remote_id: str) -> bool:
    """True only for a positive whole number written in ASCII digits."""
    text = remote_id.strip()
    return text.isascii() and text.isdigit() and len(text) <= 20 and int(text) > 0
