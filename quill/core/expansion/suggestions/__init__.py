"""Suggestions from your typing (Quill Inkwell, section 19, IW-SUG).

An opt-in learner that notices phrases you type often and offers to make each
one an abbreviation. Off until you say Yes to a plain explanation, and built to
be stricter about privacy than any expander it was compared with:

* **What it sees.** Only finished words the keyboard hook already let through:
  never a password box (asked on every word, :mod:`quill.core.expansion.ring_buffer`),
  a password manager, a sign-in window, an excluded program, QUILL's own editor,
  or text QUILL Transcribe types while dictating (its keys carry Inkwell's own
  signature, and the hook ignores them). The hook only hands the word over; the
  learning happens on its own thread (:mod:`.learner`), never inside the hook.
* **What it keeps** (:mod:`.store`). Phrases of 3 to 12 words, never single
  words. Each is counted under a keyed, scrambled number (an HMAC whose key
  lives only inside the encrypted file); the words themselves are kept only
  once a phrase has been seen :data:`~.store.SUGGEST_AFTER` times within
  :data:`~.store.WITHIN_DAYS` days. Anything not seen again within
  :data:`~.store.WITHIN_DAYS` days is forgotten.
* **Where.** One file in Inkwell's data folder, encrypted for this Windows
  account (DPAPI). With no way to encrypt, it lives in memory only. Never
  sent anywhere, no AI, no network, and never in a family backup.
* **Off means gone.** Turning suggestions off deletes the file and everything
  in memory at once.

Pure and wx-free (the encryption is handed in), strict-typed.
"""

from __future__ import annotations

from quill.core.expansion.suggestions.learner import LearnRules, SuggestionLearner, TypedWord
from quill.core.expansion.suggestions.phrases import PhraseWindow, propose_abbreviation
from quill.core.expansion.suggestions.store import (
    MAX_WORDS,
    MIN_WORDS,
    STORE_FILENAME,
    SUGGEST_AFTER,
    WITHIN_DAYS,
    Candidate,
    Protector,
    SuggestionStore,
    SuggestionStoreError,
)

__all__ = [
    "MAX_WORDS",
    "MIN_WORDS",
    "STORE_FILENAME",
    "SUGGEST_AFTER",
    "WITHIN_DAYS",
    "Candidate",
    "LearnRules",
    "PhraseWindow",
    "Protector",
    "SuggestionLearner",
    "SuggestionStore",
    "SuggestionStoreError",
    "TypedWord",
    "propose_abbreviation",
]
