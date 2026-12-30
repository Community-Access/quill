"""Open Windows' own Default apps page; never set a default or register a portable copy."""

from __future__ import annotations

from typing import Any


def open_windows_defaults(host: Any) -> bool:
    from quill.platform.windows import editor_registration

    instructions = (
        "In Windows Settings, open Apps, then Default apps. Search for QUILL Player "
        "and choose it for the types you want. If it is not listed, install QUILL "
        "Player; the portable edition does not register itself."
    )
    if not editor_registration.open_settings("ms-settings:defaultapps"):
        host._show_message_box(instructions, "Set as Default Media Player")
        return False
    host._announce(instructions)
    return True
