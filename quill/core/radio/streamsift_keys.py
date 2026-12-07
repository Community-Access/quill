"""The Quill Radio keys that came with the ideas from StreamSift.

StreamSift is Andre Louis's screen-reader-first stream finder
(https://github.com/OnjLouis/StreamSift, MIT); the ideas are re-implemented in
QUILL's own code. The keys live here, apart from ``app_keymaps.py``, for the
same reason the song-mark and dial keys do: that table is at its size budget,
and a set of keys that arrive together is easier to review as one list.

A chord is bound in :data:`quill.core.app_keymaps.APP_KEYMAPS` ``["radio"]``
only, because these are app keys. In QUILL the same commands sit in the Internet
Radio menu with the Alt route the menu adds itself, and in the Command Palette.
"""

from __future__ import annotations

__all__ = ["STREAMSIFT_KEYS"]

STREAMSIFT_KEYS: dict[str, str] = {
    # Play Random Station: O, as in rand-O-m, on the Alt+Shift row beside
    # Play Random Favorite. Not Ctrl+Shift+O, which it held from 2026-11-27 to
    # 2026-12-07: that is the transport table's Mute in every other window, so
    # the one chord started a station here and muted everywhere else (#3499,
    # and the test that no Radio key shadows a transport key with another verb).
    "radio.play_random": "Alt+Shift+O",
    # Play Random Favorite: Alt+Shift+R. Every Ctrl+Alt+Shift letter is taken
    # (Q and R are the family's system-wide show and hide keys).
    "radio.play_random_favorite": "Alt+Shift+R",
}
