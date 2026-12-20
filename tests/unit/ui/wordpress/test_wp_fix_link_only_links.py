"""Fix a Broken Link changes the link, and its undo changes only that link (#4698 row 11)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core.wordpress.link_fix import replace_link  # noqa: E402
from quill.ui import wordpress_dialogs, wordpress_workbench_dialogs  # noqa: E402
from quill.ui.wordpress_workbench_problems import WorkbenchProblemCommands  # noqa: E402

OLD = "http://old.example/page"
NEW = "https://new.example/page"


def test_replace_link_touches_only_attribute_values() -> None:
    text = f"<p>Our old site was {OLD}.</p><a href=\"{OLD}\">here</a><img src='{OLD}'>"
    changed, count = replace_link(text, OLD, NEW)
    assert count == 2
    assert f"Our old site was {OLD}." in changed
    assert f'href="{NEW}"' in changed and f"src='{NEW}'" in changed


def test_replace_link_matches_an_escaped_query_string() -> None:
    old = "http://x.example/?a=1&b=2"
    changed, count = replace_link('<a href="http://x.example/?a=1&amp;b=2">x</a>', old, "http://y")
    assert (changed, count) == ('<a href="http://y">x</a>', 1)


class _Site:
    def __init__(self, content: str) -> None:
        self.content = content
        self.posts: list[str] = []

    def get(self, _route: str, **_params: Any) -> dict[str, Any]:
        return {"content": {"raw": self.content}}

    def post(self, _route: str, body: dict[str, str]) -> dict[str, Any]:
        self.content = body["content"]
        self.posts.append(body["content"])
        return {}


class _Bench(WorkbenchProblemCommands):
    def __init__(self, site: _Site) -> None:
        self.parent = None
        self.show_modal = None
        self.said: list[str] = []
        self.changes: list[Any] = []
        self.site = site
        self.history = SimpleNamespace(record=self.changes.append)

    def say(self, text: str) -> None:
        self.said.append(text)

    def ctx(self, _site: str) -> Any:
        return SimpleNamespace(api=self.site)

    def background(self, _what: str, work: Any, done: Any) -> None:
        done(work())

    def refresh(self) -> None:
        pass


def _row() -> Any:
    raw = {"target_url": OLD, "source_type": "post", "source_id": 7}
    cells = {"target": OLD, "test": "My Post"}
    return SimpleNamespace(raw=raw, site="Example", cell=lambda name: cells.get(name, ""))


def test_fix_and_undo_change_only_the_link(monkeypatch) -> None:
    monkeypatch.setattr(wordpress_dialogs, "ask_text", lambda *_a, **_k: NEW)
    monkeypatch.setattr(wordpress_workbench_dialogs, "ask_preview", lambda *_a, **_k: True)
    body = f'<p>We moved from {OLD}.</p><a href="{OLD}">read it</a>'
    site = _Site(body)
    bench = _Bench(site)
    bench._fix_link(_row())
    assert site.content == f'<p>We moved from {OLD}.</p><a href="{NEW}">read it</a>'
    # Somebody edits the post on the site before Undo.
    site.content += "<p>A paragraph added on the site.</p>"
    said = bench.changes[0].undo()
    assert said == "The link in My Post is back as it was."
    assert site.content == body + "<p>A paragraph added on the site.</p>"
