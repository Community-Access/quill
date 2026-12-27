"""Help > What's New: the shared changelog opener every QuillVille app calls."""

from __future__ import annotations

from pathlib import Path

from quill.ui import whats_new


def test_a_packaged_build_prefers_its_own_docs_folder(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.html").write_text("<p>new</p>", encoding="utf-8")
    assert whats_new.find_changelog("radio", folders=[tmp_path]) == docs / "CHANGELOG.html"


def test_html_wins_over_markdown_in_the_same_folder(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.md").write_text("# new", encoding="utf-8")
    (docs / "CHANGELOG.html").write_text("<p>new</p>", encoding="utf-8")
    assert whats_new.find_changelog("cast", folders=[tmp_path]).suffix == ".html"


def test_a_checkout_finds_each_apps_changelog() -> None:
    for app in ("quilllite", "radio", "cast", "transcribe", "converter", "studio", "weather"):
        found = whats_new.find_changelog(app, folders=[])
        assert found is not None, app
        assert app in found.as_posix(), (app, found)


def test_quill_itself_reads_the_root_changelog() -> None:
    found = whats_new.find_changelog("quill", folders=[])
    assert found is not None and found.parent == whats_new._REPO_ROOT


def test_opening_announces_the_outcome(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.html").write_text("<p>new</p>", encoding="utf-8")
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        said.append,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is True
    assert urls == [(docs / "CHANGELOG.html").as_uri()]
    assert said == ["Opened What's New in Quill Radio in your browser"]


def test_a_missing_changelog_opens_the_online_one_and_says_so(tmp_path: Path, monkeypatch) -> None:
    """Quill Radio 4.0.0 (2026-12-27): an installed copy with no changelog said
    "What's New ... was not found in this build" and stopped there."""
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        said.append,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is True
    assert urls == ["https://quillforall.org/docs/radio-changelog.html"]
    assert said == [
        "What's New in Quill Radio is not in this copy, so it opened online in your browser"
    ]
    assert not any("not found in this build" in line for line in said)


def test_with_no_browser_the_online_address_is_said(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    said: list[str] = []
    opened = whats_new.open_whats_new(
        "cast", "QUILL Cast", said.append, folders=[tmp_path], open_url=lambda _u: False
    )
    assert opened is False
    assert said == [
        "What's New in QUILL Cast is not in this copy. "
        "Read it online at https://quillforall.org/docs/cast-changelog.html"
    ]


def test_an_app_with_no_changelog_page_gets_the_documentation_page(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    urls: list[str] = []
    whats_new.open_whats_new(
        "nowhere",
        "Nothing",
        lambda _m: None,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert urls == [whats_new.ONLINE_DOCS_INDEX]


def test_a_changelog_on_disk_is_preferred_to_the_online_one(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.html").write_text("<p>new</p>", encoding="utf-8")
    urls: list[str] = []
    whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        lambda _m: None,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert urls == [(docs / "CHANGELOG.html").as_uri()]


def test_every_online_changelog_is_a_page_the_site_publishes() -> None:
    site = whats_new._REPO_ROOT / "docs" / "site"
    for app, url in whats_new.ONLINE_CHANGELOGS.items():
        assert url.startswith("https://quillforall.org/"), (app, url)
        page = site / url.removeprefix("https://quillforall.org/")
        assert page.is_file(), (app, url, page)


def test_a_markdown_only_changelog_is_rendered_to_html(tmp_path: Path, quill_data_dir) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.md").write_text("# Changelog\n\n- one", encoding="utf-8")
    urls: list[str] = []
    whats_new.open_whats_new(
        "beacon",
        "QuillBeacon",
        lambda _m: None,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert urls and urls[0].endswith("CHANGELOG.html")
    assert "whats-new" in urls[0]


def test_two_apps_markdown_changelogs_do_not_share_one_cache(
    tmp_path: Path, quill_data_dir
) -> None:
    """Tracker #3816 row 59: every app's Markdown changelog sits in a folder
    named ``docs``, so a folder-named cache made the apps overwrite each other."""
    from urllib.parse import urlparse
    from urllib.request import url2pathname

    urls: dict[str, str] = {}
    for app, body in (("radio", "Radio history"), ("cast", "Cast history")):
        root = tmp_path / app
        (root / "docs").mkdir(parents=True)
        (root / "docs" / "CHANGELOG.md").write_text(f"# {body}\n", encoding="utf-8")
        whats_new.open_whats_new(
            app,
            app.title(),
            lambda _m: None,
            folders=[root],
            open_url=lambda url, app=app: urls.__setitem__(app, url) or True,
        )
    assert urls["radio"] != urls["cast"]
    radio_html = Path(url2pathname(urlparse(urls["radio"]).path)).read_text(encoding="utf-8")
    assert "Radio history" in radio_html and "Cast history" not in radio_html


def test_an_undecodable_markdown_changelog_is_said_not_raised(
    tmp_path: Path, quill_data_dir
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "CHANGELOG.md").write_bytes(b"# Changelog\n\n\xff\xfe caf\xe9\n")
    said: list[str] = []
    opened = whats_new.open_whats_new(
        "beacon", "QuillBeacon", said.append, folders=[tmp_path], open_url=lambda _u: True
    )
    assert opened is False
    assert len(said) == 1 and said[0].startswith("Could not open What's New in QuillBeacon")
