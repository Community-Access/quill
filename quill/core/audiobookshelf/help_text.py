"""What the Audiobookshelf windows are for, as F1 says it -- in every app.

The windows are shared (``quill/ui/audiobookshelf_*.py``), so their purposes
are written once here and merged into each app's ``surface_help`` catalogue
(Quill Radio's and Quill Player's), the way the Lineups window's are.

wx-free, pure.
"""

from __future__ import annotations

__all__ = ["PREFIX_PURPOSES", "PURPOSES"]

PURPOSES: dict[str, str] = {
    "Connect an Audiobookshelf Server": (
        "Connect your own Audiobookshelf server, so its audiobooks and podcasts "
        "appear in Quill Radio and Quill Player with your place kept in step "
        "with its phone apps. Type the server's address, choose how to sign in, "
        "and press Connect; the Result box says what happened. Plain http is "
        "allowed only on your own network, after a warning."
    ),
    "Audiobookshelf Library": (
        "Your Audiobookshelf server's books, as a tree: open a library, then a "
        "book. Its first row resumes where you left off, on any device; the "
        "rows after it start at a chapter. Your place is sent back to the "
        "server as you listen."
    ),
    "Audiobookshelf Servers": (
        "The Audiobookshelf servers this computer is connected to, shared by "
        "Quill Radio and Quill Player. Add another, sign in to one again, or "
        "remove one; nothing on the server itself changes."
    ),
}

#: Windows whose titles carry the server's name, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Sign In to ",
        "Sign in to an Audiobookshelf server again, for when its sign-in has "
        "expired, its password changed, or its certificate was replaced. The "
        "address is filled in; type the password or paste a new API token, and "
        "press Connect. The Result box says what happened.",
    ),
    (
        "Trust ",
        "Decide whether to trust a server certificate Windows does not "
        "recognize, which is normal for a server you set up yourself. The "
        "details box shows who it was issued to and its SHA-256 fingerprint; "
        "Trust pins exactly that certificate, and Quill refuses to connect if "
        "it ever changes. Don't Trust sends nothing.",
    ),
)
