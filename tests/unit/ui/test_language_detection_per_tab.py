"""Language and Braille suggestions are kept per document (#4546).

The last suggestion was one value for the whole window, so a second document
that detected the same language as the first was silently suppressed even
though its own profile still needed changing.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.main_frame_language_detect import LanguageDetectMixin

PYTHON = (
    "import os\nimport sys\n\n\ndef main(argv):\n    for name in argv:\n"
    "        print(name)\n    return 0\n\n\nif __name__ == '__main__':\n"
    "    sys.exit(main(sys.argv))\n"
)
BRAILLE = (
    ",! QUICK ,BROWN ,FOX JUMPS OV} ! LAZY ,DOG4\n"
    "#A4 ,! FIRST C8APT}3 ,A ,TALE\n"
    ",?IS IS A L9E OF GRADE #B ,BRAILLE4\n"
    ",WE CONT9UE ) MORE ,BRAILLE TEXT 6 F NEXT L9E4\n"
)


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text

    def GetValue(self) -> str:  # noqa: N802 - wx's name
        return self.text


def _tab(text: str) -> Any:
    return SimpleNamespace(
        editor=_Editor(text),
        document=SimpleNamespace(path=None),
        _language_profile=None,
        _language_profile_pinned=False,
        _language_suggestion=None,
    )


class _Host(LanguageDetectMixin):
    def __init__(self, mode: str, *tabs: Any) -> None:
        self.settings = SimpleNamespace(language_detection_mode=mode)
        self.tabs = list(tabs)
        self.active = tabs[0]
        self.acted: list[tuple[str, str]] = []
        self.statuses: list[str] = []

    @property
    def _current_tab(self) -> Any:
        return self.active

    @property
    def editor(self) -> Any:
        return self.active.editor

    @property
    def document(self) -> Any:
        return self.active.document

    def _act_on_language_detection(self, mode: str, language: str, confidence: float) -> None:
        self.acted.append((self.tabs.index(self.active), language))

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)


@pytest.mark.parametrize("mode", ["prompt", "auto", "hint"])
def test_each_document_gets_its_own_first_suggestion(mode: str) -> None:
    host = _Host(mode, _tab(PYTHON), _tab(PYTHON))
    host._run_language_detection(host.tabs[0])
    host._run_language_detection(host.tabs[0])  # same document: no nag
    host.active = host.tabs[1]
    host._run_language_detection(host.tabs[1])
    assert [index for index, _language in host.acted] == [0, 1]


def test_a_result_pending_across_a_tab_switch_is_dropped() -> None:
    host = _Host("prompt", _tab(PYTHON), _tab(PYTHON))
    pending_for = host.tabs[0]
    host.active = host.tabs[1]
    host._run_language_detection(pending_for)
    assert host.acted == []
    assert host.tabs[1]._language_suggestion is None


def test_braille_hints_are_per_document_too() -> None:
    host = _Host("prompt", _tab(BRAILLE), _tab(BRAILLE))
    host._run_language_detection(host.tabs[0])
    host._run_language_detection(host.tabs[0])
    host.active = host.tabs[1]
    host._run_language_detection(host.tabs[1])
    assert len(host.statuses) == 2
    assert all("Braille" in status for status in host.statuses)
