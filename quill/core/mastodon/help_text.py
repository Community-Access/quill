"""F1 for the two Mastodon windows QUILL Player, QUILL Cast and Quill Radio open.

Each app's own ``surface_help`` catalogue takes these in, so the same window
says the same thing whichever app it was opened from.
"""

from __future__ import annotations

__all__ = ["PURPOSES"]

PURPOSES: dict[str, str] = {
    "Post to Mastodon": (
        "Check and change a post before it goes to Mastodon. Choose the account, edit "
        "the text, choose who can see it, then press Post. Nothing is sent until you "
        "do, and Escape closes the box without posting."
    ),
    "Mastodon Accounts": (
        "The Mastodon accounts QUILL can post from. Add signs you in on your server's "
        "own page in your browser, Remove deletes the saved sign-in from this computer, "
        "and the default account is the one a new post starts with."
    ),
}
