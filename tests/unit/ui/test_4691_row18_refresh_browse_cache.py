"""#4691 row 18: Shift+Escape in browse mode refreshes the cache and says so.

The confirmation had been left as unreachable lines under another method's
``return``, so the key rebuilt the cache and reported nothing. Escape on its
own is the way out of browse mode and must stay that: no refresh, no
"refreshed".
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame_browse import BrowseModeMixin
from quill.ui.main_frame_quill_key import QuillKeyMixin

ESCAPE = 27


class _Host(BrowseModeMixin, QuillKeyMixin):
    def __init__(self) -> None:
        self._wx = SimpleNamespace(WXK_ESCAPE=ESCAPE)
        self._quill_key_mode_active = True
        self._quill_key_mode_sticky = True  # locked: no timeout in play
        self._quill_key_prefix_pending = False
        self._browse_navigation_cache = {"text": "stale"}
        self.feedback: list[tuple[str, str | None, str | None]] = []
        self.rebuilt = 0
        self.exited: list[str] = []

    def _quill_key_timeout(self) -> float:
        return 0.0

    def _is_bare_modifier_key(self, _key_code: int) -> bool:
        return False  # the test sends Escape itself, never a lone Shift

    def _browse_navigation_context(self) -> dict[str, object]:
        assert self._browse_navigation_cache is None, "the stale cache must be dropped first"
        self.rebuilt += 1
        self._browse_navigation_cache = {"text": "fresh"}
        return self._browse_navigation_cache

    def _quill_feedback(
        self, message: str, *, status_message: str | None = None, sound_kind: str | None = None
    ) -> None:
        self.feedback.append((message, status_message, sound_kind))

    def _exit_quill_key_mode(self, message: str) -> None:
        self._quill_key_mode_active = False
        self.exited.append(message)


class _Key:
    def __init__(self, *, shift: bool) -> None:
        self._shift = shift

    def GetKeyCode(self) -> int:  # noqa: N802
        return ESCAPE

    def ShiftDown(self) -> bool:  # noqa: N802
        return self._shift

    def ControlDown(self) -> bool:  # noqa: N802
        return False

    def AltDown(self) -> bool:  # noqa: N802
        return False

    def Skip(self) -> None:  # noqa: N802
        raise AssertionError("the key is consumed")


def test_shift_escape_refreshes_the_cache_confirms_once_and_stays_in_browse_mode() -> None:
    host = _Host()
    assert host._handle_quill_key_mode_event(_Key(shift=True)) is True
    assert host.rebuilt == 1
    assert host._browse_navigation_cache == {"text": "fresh"}
    assert host.feedback == [
        ("QUILL browse cache refreshed", "QUILL browse cache refreshed", "move")
    ]
    assert host._quill_key_mode_active is True and host.exited == []


def test_escape_alone_leaves_browse_mode_and_refreshes_nothing() -> None:
    host = _Host()
    assert host._handle_quill_key_mode_event(_Key(shift=False)) is True
    assert host.exited == ["Exited QUILL browse mode"]
    assert host.rebuilt == 0 and host.feedback == []
    assert host._browse_navigation_cache == {"text": "stale"}


def test_building_the_quick_nav_panel_context_confirms_nothing(monkeypatch) -> None:
    host = _Host()
    host._browse_navigation_cache = None
    host._last_find_query = ""
    host.document = SimpleNamespace(path=None)
    monkeypatch.setattr("quill.core.spellcheck.list_misspellings", lambda *_a, **_k: [])
    host._spell_dictionary = lambda: None
    context = host._quick_nav_panel_context()
    assert context["text"] == "fresh" and context["misspellings"] == []
    assert host.feedback == []
