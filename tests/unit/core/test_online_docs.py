"""Help opens the web page when this copy has no guide (a quiet QuillVille install)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core import online_docs

_ROOT = Path(__file__).resolve().parents[3]
_SITE = _ROOT / "docs" / "site"


def test_every_page_named_is_on_the_site():
    missing = [
        f"{app}-{stem}"
        for app, stems in online_docs.PAGES.items()
        for stem in stems
        if not (_SITE / "docs" / f"{app}-{stem}.html").is_file()
    ]
    assert missing == []
    assert (_SITE / "docs.html").is_file()


@pytest.mark.parametrize(
    ("app", "stem", "page"),
    [
        ("weather", "userguide", "docs/weather-userguide.html"),
        ("weather", "release-notes-3.2", "docs/weather-release-notes-3.2.html"),
        ("radio", "release-notes-4.0", "docs/radio-release-notes.html"),
        ("cast", "release-notes-2.1.0", "docs/cast-release-notes.html"),
        ("QUILL-AS", "userguide", "docs/studio-userguide.html"),
        ("capture", "userguide", "docs.html"),
    ],
)
def test_the_page_for_a_document(app, stem, page):
    assert online_docs.online_page(app, stem) == f"https://quillforall.org/{page}"


@pytest.mark.parametrize("opens", [True, False])
def test_an_app_without_its_guide_opens_the_web_page(tmp_path, monkeypatch, opens):
    import webbrowser

    from quill.ui.app_shell import AppShellFrame

    shell = AppShellFrame.__new__(AppShellFrame)
    said: list[str] = []
    urls: list[str] = []
    shell._announce = said.append
    monkeypatch.setattr(webbrowser, "open", lambda url: bool(urls.append(url)) or opens)
    shell.open_app_document(
        [tmp_path / "docs" / "userguide.html", tmp_path / "standalone/weather/docs/userguide.html"],
        title="Quill Weather User Guide",
        cache_name="app-docs",
    )
    page = "https://quillforall.org/docs/weather-userguide.html"
    assert urls == [page]
    assert said == [
        "Quill Weather User Guide is not in this copy, so it opened online in your browser"
        if opens
        else f"Quill Weather User Guide is not in this copy. Read it online at {page}"
    ]
