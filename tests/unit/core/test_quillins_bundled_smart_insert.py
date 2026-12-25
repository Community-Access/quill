"""Unit tests for the bundled Smart Insert Quillin's argument-aware handlers.

Covers the =rand(paragraphs, lines) and =todo(count) handlers honoring the
arguments parsed from a smart trigger, and falling back to defaults when no
arguments are supplied. No wx and no subprocess.
"""

from __future__ import annotations

import importlib.util
from typing import Any

from quill.core.quillins.loader import bundled_extensions_root

_DIR = bundled_extensions_root() / "smart-insert"


def _load_extension() -> Any:
    spec = importlib.util.spec_from_file_location("smart_insert_ext", _DIR / "extension.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeApi:
    def __init__(self, settings: dict[str, object] | None = None) -> None:
        self._settings = settings or {}
        self.inserted: list[str] = []
        self.announced: list[str] = []

    def get_setting(self, key: str) -> object:
        return self._settings.get(key)

    def insert_text(self, text: str) -> None:
        self.inserted.append(text)

    def announce(self, message: str) -> None:
        self.announced.append(message)

    def show_choices(self, title: str, items: list[str]) -> str:
        return items[0]


class TestInsertRand:
    def test_honors_paragraph_and_line_args(self) -> None:
        ext = _load_extension()
        api = _FakeApi()
        ext.insert_rand(api, {"trigger": "rand", "args": ["4", "2"]})
        text = api.inserted[0]
        # 4 paragraphs separated by blank lines, 2 lines each.
        assert text.count("Paragraph 4, line 2") == 1
        assert "Paragraph 5" not in text
        assert text.count("\n\n") == 3  # 4 paragraphs -> 3 blank-line separators

    def test_defaults_when_no_args(self) -> None:
        ext = _load_extension()
        api = _FakeApi()
        ext.insert_rand(api, {"trigger": "rand", "args": []})
        text = api.inserted[0]
        assert "Paragraph 3, line 3" in text
        assert "Paragraph 4" not in text

    def test_defaults_when_no_event(self) -> None:
        ext = _load_extension()
        api = _FakeApi()
        ext.insert_rand(api)
        assert "Paragraph 3, line 3" in api.inserted[0]

    def test_non_numeric_args_fall_back_to_defaults(self) -> None:
        ext = _load_extension()
        api = _FakeApi()
        ext.insert_rand(api, {"args": ["abc", ""]})
        assert "Paragraph 3, line 3" in api.inserted[0]


class TestInsertTodo:
    def test_honors_count_arg(self) -> None:
        ext = _load_extension()
        api = _FakeApi()
        ext.insert_todo(api, {"trigger": "todo", "args": ["7"]})
        assert api.inserted[0].count("- [ ]") == 7

    def test_defaults_to_setting_when_no_args(self) -> None:
        ext = _load_extension()
        api = _FakeApi({"default_todo_count": 4})
        ext.insert_todo(api, {"args": []})
        assert api.inserted[0].count("- [ ]") == 4


# --- large insertions (#4714 row 46) -------------------------------------------


class _GatedApi:
    """The host's own rule: a method works only with its capability granted."""

    def __init__(self, answer: object = "Yes, insert", settings: dict | None = None) -> None:
        import json

        from quill.core.quillins.host import _METHOD_CAPABILITY

        manifest = json.loads((_DIR / "manifest.json").read_text(encoding="utf-8"))
        self._granted = set(manifest["capabilities"])
        self._needs = _METHOD_CAPABILITY
        self._answer = answer
        self._settings = settings or {}
        self.inserted: list[str] = []
        self.announced: list[str] = []
        self.asked: list[tuple[str, list[str]]] = []

    def _check(self, method: str) -> None:
        from quill.core.quillins.model import CapabilityError

        if self._needs[method] not in self._granted:
            raise CapabilityError(self._needs[method])

    def get_setting(self, key: str) -> object:
        self._check("get_setting")
        return self._settings.get(key)

    def insert_text(self, text: str) -> None:
        self._check("insert_text")
        self.inserted.append(text)

    def announce(self, message: str) -> None:
        self._check("announce")
        self.announced.append(message)

    def show_choices(self, title: str, items: list[str]) -> object:
        self._check("show_choices")
        self.asked.append((title, list(items)))
        if isinstance(self._answer, Exception):
            raise self._answer
        return self._answer


class TestLargeInsertConfirmation:
    def test_the_question_uses_a_capability_the_manifest_declares(self) -> None:
        """It was not declared: the question raised, and =rand(100) did nothing."""
        ext = _load_extension()
        api = _GatedApi()
        ext.insert_rand(api, {"args": ["100", "1"]})
        assert [title for title, _items in api.asked] == ["Insert 100 paragraphs of sample text?"]
        assert api.inserted and "Paragraph 100, line 1" in api.inserted[0]
        assert api.announced == ["Inserted 100 paragraphs of sample text."]

    def test_every_handler_stays_inside_the_declared_capabilities(self) -> None:
        ext = _load_extension()
        api = _GatedApi()
        for handler in (ext.insert_bug, ext.insert_meeting, ext.insert_journal):
            handler(api)
        ext.insert_log_entry(api)
        ext.insert_brf_test(api)
        ext.insert_todo(api, {"args": ["60"]})
        ext.insert_rand(api, {"args": ["60"]})
        assert len(api.inserted) == 7

    def test_no_inserts_nothing_and_says_so(self) -> None:
        ext = _load_extension()
        for answer in ("No, cancel", None, ""):
            api = _GatedApi(answer)
            ext.insert_rand(api, {"args": ["100"]})
            assert api.inserted == []
            assert api.announced == ["Smart Insert canceled. Nothing was inserted."]

    def test_a_question_that_cannot_be_asked_inserts_nothing_and_is_not_called_a_cancel(
        self,
    ) -> None:
        ext = _load_extension()
        api = _GatedApi(RuntimeError("the host could not show it"))
        ext.insert_rand(api, {"args": ["100"]})
        assert api.inserted == []
        assert api.announced == [
            "Smart Insert could not ask before inserting 100 paragraphs of sample text, "
            "so nothing was inserted."
        ]

    def test_the_threshold_means_this_many_or_more(self) -> None:
        """The setting says "this many paragraphs or more"; the code asked only above it."""
        ext = _load_extension()
        api = _GatedApi("No, cancel", {"large_insert_threshold": 50})
        ext.insert_rand(api, {"args": ["49"]})
        assert api.asked == [] and len(api.inserted) == 1
        ext.insert_rand(api, {"args": ["50"]})
        assert len(api.asked) == 1 and len(api.inserted) == 1

    def test_turning_confirmation_off_never_asks(self) -> None:
        ext = _load_extension()
        api = _GatedApi("No, cancel", {"confirm_large_insertions": False})
        ext.insert_rand(api, {"args": ["400"]})
        assert api.asked == [] and len(api.inserted) == 1

    def test_a_large_todo_list_asks_too(self) -> None:
        """Its trigger declares the same threshold and never honoured it."""
        ext = _load_extension()
        api = _GatedApi("No, cancel")
        ext.insert_todo(api, {"args": ["80"]})
        assert api.asked == [("Insert 80 to-do items?", ["Yes, insert", "No, cancel"])]
        assert api.inserted == []
        ext.insert_todo(_GatedApi("No, cancel"), {"args": ["7"]})
