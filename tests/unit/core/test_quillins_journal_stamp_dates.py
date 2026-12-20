"""Journal Stamp's date header on Windows, and a custom pattern it cannot use (#3477).

The US style used ``%-d``, a glibc extension Windows' ``strftime`` rejects, so on
Windows every new journal document in that style raised instead of getting a
header. A custom pattern was passed to ``strftime`` unguarded, with the same
result. Both are driven here through the real ``document.created`` handler.
"""

from __future__ import annotations

import importlib.util
from datetime import date
from types import ModuleType
from typing import Any

import pytest

from quill.core.quillins.loader import bundled_extensions_root


def _load() -> ModuleType:
    path = bundled_extensions_root() / "journal-stamp" / "extension.py"
    spec = importlib.util.spec_from_file_location("journal_stamp_extension_3477", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Api:
    def __init__(self, **settings: Any) -> None:
        self.settings = {"folder_pattern": "journal", **settings}
        self.inserted: list[str] = []
        self.announced: list[str] = []

    def get_setting(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)

    def insert_text(self, text: str) -> None:
        self.inserted.append(text)

    def announce(self, text: str) -> None:
        self.announced.append(text)


class _FixedDate(date):
    @classmethod
    def today(cls) -> _FixedDate:
        return cls(2026, 3, 7)


class _WindowsLikeDate(_FixedDate):
    """A date whose strftime refuses what Windows refuses: glibc's ``%-`` flags."""

    def strftime(self, fmt: str) -> str:
        if "%-" in fmt or fmt.rstrip().endswith("%"):
            raise ValueError("Invalid format string")
        return super().strftime(fmt)


_EVENT = {"file_path": r"C:\Users\me\journal\today.md"}


@pytest.fixture
def stamp(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    module = _load()
    monkeypatch.setattr(module, "date", _WindowsLikeDate)
    return module


def test_us_style_has_no_leading_zero_and_works_where_percent_dash_does_not(stamp) -> None:
    api = _Api(date_format="us", header_separator="none")
    stamp.on_document_created(api, _EVENT)
    assert api.inserted == ["March 7, 2026\n"]


@pytest.mark.parametrize("pattern", ["%-d %B", "%Y %", "   "])
def test_unusable_custom_pattern_inserts_nothing_and_says_why(stamp, pattern: str) -> None:
    api = _Api(date_format="custom", custom_date_pattern=pattern)
    stamp.on_document_created(api, _EVENT)
    assert api.inserted == []
    assert len(api.announced) == 1
    assert "did not add a date header" in api.announced[0]
    assert "settings" in api.announced[0]


def test_a_good_custom_pattern_still_stamps(stamp) -> None:
    api = _Api(date_format="custom", custom_date_pattern="%d/%m/%Y", header_separator="none")
    stamp.on_document_created(api, _EVENT)
    assert api.inserted == ["07/03/2026\n"]
    assert api.announced == ["Journal header: 07/03/2026"]
