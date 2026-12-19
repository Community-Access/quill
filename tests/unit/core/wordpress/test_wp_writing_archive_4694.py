"""#4694 row 55: Download My Writing records each item's own outcome, writes
atomically, honours a change of format, survives a damaged manifest and names
pictures safely."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.wordpress import site as wp
from quill.core.wordpress import writing_archive as wa


def _summaries(*titles: str) -> list[Any]:
    return [
        SimpleNamespace(id=n, title=t, modified_gmt="2026-01-01T00:00:00", status="publish")
        for n, t in enumerate(titles, 1)
    ]


@pytest.fixture
def site(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {"posts": _summaries("First", "Second"), "fail_write": set()}

    def list_items(_api: Any, kind: str, **_kw: Any) -> list[Any]:
        return state["posts"] if kind == "post" else []

    def load_item(_api: Any, kind: str, item_id: int) -> wp.Item:
        title = next(s.title for s in state["posts"] if s.id == item_id)
        return wp.Item(
            id=item_id, kind=kind, title=title, content=f"<p>{title} text</p>", status="publish"
        )

    monkeypatch.setattr(wa.wp, "list_items", list_items)
    monkeypatch.setattr(wa.wp, "load_item", load_item)
    monkeypatch.setattr(wa.xs, "site_pictures", lambda _content, _url: [])
    return state


def test_a_disk_error_on_one_item_fails_that_item_only(
    tmp_path: Path, site: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    real = wa._write_item

    def flaky(path: Path, text: str, *, word: bool) -> None:
        if "first" in path.name:
            raise OSError(28, "No space left on device")
        real(path, text, word=word)

    monkeypatch.setattr(wa, "_write_item", flaky)
    result = wa.download_writing(object(), tmp_path, "https://site")  # type: ignore[arg-type]
    assert result.saved == 1
    assert len(result.failed) == 1 and result.failed[0].startswith("First:")
    manifest = json.loads((tmp_path / wa.MANIFEST).read_text(encoding="utf-8"))
    assert list(manifest["done"]) == ["post-2"]  # the failed one is fetched next time


def test_changing_format_saves_again_in_the_new_one(
    tmp_path: Path, site: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    wa.download_writing(object(), tmp_path, "https://site")  # type: ignore[arg-type]
    written: list[str] = []
    monkeypatch.setattr(
        wa, "_write_item", lambda path, _text, *, word: written.append(f"{path.name}:{word}")
    )
    result = wa.download_writing(object(), tmp_path, "https://site", word=True)  # type: ignore[arg-type]
    assert result.saved == 2 and result.unchanged == 0
    assert all(name.endswith(".docx:True") for name in written)


def test_a_damaged_manifest_entry_is_dropped_not_fatal(
    tmp_path: Path, site: dict[str, Any]
) -> None:
    (tmp_path / wa.MANIFEST).write_text(
        json.dumps({"done": {"post-1": "not a mapping", "post-2": ["nor", "this"]}}),
        encoding="utf-8",
    )
    result = wa.download_writing(object(), tmp_path, "https://site")  # type: ignore[arg-type]
    assert result.saved == 2 and not result.failed


def test_items_and_the_contents_page_are_written_atomically(
    tmp_path: Path, site: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    atomic: list[str] = []
    real = wa.write_bytes_atomic

    def recording(path: Path, data: bytes, **kw: Any) -> None:
        atomic.append(path.name)
        real(path, data, **kw)

    monkeypatch.setattr(wa, "write_bytes_atomic", recording)
    wa.download_writing(object(), tmp_path, "https://site")  # type: ignore[arg-type]
    assert "index.md" in atomic
    assert any(name.startswith("first-1") for name in atomic)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://site/wp-content/uploads/2026/01/..", "2026-01-picture"),
        ("https://site/wp-content/uploads/2026/01/a%3Ab%3F.png", "2026-01-a b .png"),
        ("https://site/CON", "picture"),
        ("https://site/wp-content/uploads/2026/01/cat.jpg", "2026-01-cat.jpg"),
    ],
)
def test_picture_names_are_safe(url: str, expected: str) -> None:
    assert wa._picture_name(url) == expected
