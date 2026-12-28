"""Help > What's New and Help > Changelog: the shared openers every QuillVille app calls."""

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
    opened = whats_new.open_changelog(
        "radio",
        "Quill Radio",
        said.append,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is True
    assert urls == [(docs / "CHANGELOG.html").as_uri()]
    assert said == ["Opened Quill Radio Changelog in your browser"]


def test_a_missing_changelog_opens_the_online_one_and_says_so(tmp_path: Path, monkeypatch) -> None:
    """Quill Radio 4.0.0 (2026-12-27): an installed copy with no changelog said
    "What's New ... was not found in this build" and stopped there."""
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_changelog(
        "radio",
        "Quill Radio",
        said.append,
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is True
    assert urls == ["https://quillforall.org/docs/radio-changelog.html"]
    assert said == [
        "Quill Radio Changelog is not in this copy, so it opened online in your browser"
    ]
    assert not any("not found in this build" in line for line in said)


def test_with_no_browser_the_online_address_is_said(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    said: list[str] = []
    opened = whats_new.open_changelog(
        "cast", "QUILL Cast", said.append, folders=[tmp_path], open_url=lambda _u: False
    )
    assert opened is False
    assert said == [
        "QUILL Cast Changelog is not in this copy. "
        "Read it online at https://quillforall.org/docs/cast-changelog.html"
    ]


def test_an_app_with_no_changelog_page_gets_the_documentation_page(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    urls: list[str] = []
    whats_new.open_changelog(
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
    whats_new.open_changelog(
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
    whats_new.open_changelog(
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
        whats_new.open_changelog(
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
    opened = whats_new.open_changelog(
        "beacon", "QuillBeacon", said.append, folders=[tmp_path], open_url=lambda _u: True
    )
    assert opened is False
    assert len(said) == 1 and said[0].startswith("Could not open QuillBeacon Changelog")


# -- What's New is the running version's notes (2026-12-27) -----------------


def _pages(tmp_path: Path, *names: str) -> Path:
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    for name in names:
        (docs / name).write_text(f"<p>{name}</p>", encoding="utf-8")
    return docs


def test_the_exact_versions_page_wins(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    docs = _pages(tmp_path, "whats-new-4.0.0.html", "whats-new-4.0.1.html", "whats-new-4.0.1.md")
    found = whats_new.find_whats_new("radio", "4.0.1+1", folders=[tmp_path])
    assert found == docs / "whats-new-4.0.1.html"


def test_no_other_versions_page_is_ever_shown(tmp_path: Path, monkeypatch) -> None:
    """The owner's rule (2026-12-27): 4.0.0's notes are not 4.0.1's, so a
    version without its own page gets the changelog offer, not a neighbour's."""
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    _pages(
        tmp_path,
        "whats-new-3.1.0.html",
        "whats-new-3.2.0.html",
        "whats-new-3.2.2.html",
        "whats-new-3.2.9.html",
    )
    assert whats_new.find_whats_new("weather", "3.2.3+1", folders=[tmp_path]) is None


def test_a_rebuild_shares_its_versions_page(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    docs = _pages(tmp_path, "whats-new-4.0.1.html")
    for running in ("4.0.1", "4.0.1+1", "4.0.1+2", "4.0.1-beta.3"):
        found = whats_new.find_whats_new("radio", running, folders=[tmp_path])
        assert found == docs / "whats-new-4.0.1.html", running


def test_a_checkout_finds_the_source_page_by_the_same_rule(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    release = tmp_path / "docs" / "release" / "whats-new"
    release.mkdir(parents=True)
    (release / "whats-new-cast-2.0.1.md").write_text("# notes", encoding="utf-8")
    assert whats_new.find_whats_new("cast", "2.0.1+1", folders=[]) == (
        release / "whats-new-cast-2.0.1.md"
    )


def test_another_minors_page_is_never_shown(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    _pages(tmp_path, "whats-new-3.1.0.html", "whats-new-4.1.0.html")
    assert whats_new.find_whats_new("radio", "4.0.1+1", folders=[tmp_path]) is None
    assert whats_new.find_whats_new("radio", "", folders=[tmp_path]) is None


def test_quills_own_pages_are_named_for_quill(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path)
    release = tmp_path / "docs" / "release" / "whats-new"
    release.mkdir(parents=True)
    (release / "whats-new-radio-1.0.0.html").write_text("radio", encoding="utf-8")
    assert whats_new.find_whats_new("quill", "1.0.0+2", folders=[]) is None
    (release / "whats-new-quill-1.0.0.html").write_text("quill", encoding="utf-8")
    assert whats_new.find_whats_new("quill", "1.0.0+2", folders=[]) == (
        release / "whats-new-quill-1.0.0.html"
    )


def test_every_released_app_in_this_checkout_finds_its_page() -> None:
    for app in ("radio", "cast", "converter", "player", "quilllite", "quillville", "weather"):
        version = whats_new.running_version(app)
        assert whats_new.find_whats_new(app, version, folders=[]) is not None, (app, version)


def test_whats_new_opens_the_running_versions_page_without_asking(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    docs = _pages(tmp_path, "whats-new-4.0.1.html", "CHANGELOG.html")
    asked: list[str] = []
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        said.append,
        ask=lambda question, _title: asked.append(question) or True,
        version="4.0.1+1",
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is True and asked == []
    assert urls == [(docs / "whats-new-4.0.1.html").as_uri()]
    assert said == ["Opened What's New in Quill Radio in your browser"]


def test_with_no_page_yes_opens_the_changelog(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    docs = _pages(tmp_path, "whats-new-3.0.0.html", "CHANGELOG.html")
    asked: list[tuple[str, str]] = []
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        said.append,
        ask=lambda question, title: asked.append((question, title)) or True,
        version="4.0.1+1",
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert asked == [
        (
            "What's New for Quill Radio 4.0.1 isn't in this copy. Open the full changelog instead?",
            "What's New in Quill Radio",
        )
    ]
    assert opened is True
    assert urls == [(docs / "CHANGELOG.html").as_uri()]
    assert said == ["Opened Quill Radio Changelog in your browser"]


def test_with_no_page_and_no_changelog_yes_goes_online_and_says_so(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    said: list[str] = []
    urls: list[str] = []
    whats_new.open_whats_new(
        "cast",
        "QUILL Cast",
        said.append,
        ask=lambda _q, _t: True,
        version="2.0.1+1",
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert urls == ["https://quillforall.org/docs/cast-changelog.html"]
    assert said == ["QUILL Cast Changelog is not in this copy, so it opened online in your browser"]


def test_with_no_page_no_closes_quietly(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(whats_new, "_REPO_ROOT", tmp_path / "nowhere")
    _pages(tmp_path, "CHANGELOG.html")
    said: list[str] = []
    urls: list[str] = []
    opened = whats_new.open_whats_new(
        "radio",
        "Quill Radio",
        said.append,
        ask=lambda _q, _t: False,
        version="4.0.1+1",
        folders=[tmp_path],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened is False and said == [] and urls == []


class _FakeDialog:
    made: list[tuple[str, str, int]] = []

    def __init__(self, _parent, message: str, caption: str, style: int) -> None:
        _FakeDialog.made.append((message, caption, style))

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        return None


class _FakeWx:
    YES_NO, YES_DEFAULT, ICON_QUESTION = 1, 2, 4
    ID_YES, ID_NO = 5103, 5104
    MessageDialog = _FakeDialog


def test_the_question_is_yes_no_with_yes_the_default_through_the_modal_runner() -> None:
    _FakeDialog.made.clear()
    shown: list[str] = []
    for answer, expected in ((_FakeWx.ID_YES, True), (_FakeWx.ID_NO, False)):
        result = whats_new.ask_yes_no(
            None,
            "What's New in Quill Radio",
            "Open the full changelog instead?",
            show_modal=lambda _d, label, answer=answer: shown.append(label) or answer,
            wx_module=_FakeWx,
        )
        assert result is expected
    assert shown == ["What's New in Quill Radio"] * 2
    assert _FakeDialog.made[0][2] == _FakeWx.YES_NO | _FakeWx.YES_DEFAULT | _FakeWx.ICON_QUESTION


def test_a_hosts_asker_uses_the_hosts_own_modal_runner(monkeypatch) -> None:
    calls: list[tuple[object, str, str, object]] = []

    def fake_ask(parent, title, question, *, show_modal=None, wx_module=None):
        calls.append((parent, title, question, show_modal))
        return show_modal("dialog", title) == 1

    monkeypatch.setattr(whats_new, "ask_yes_no", fake_ask)
    runs: list[str] = []
    host = type("Host", (), {})()
    host.frame = "frame"
    host._show_modal_dialog = lambda _d, label: runs.append(label) or 1
    assert whats_new.host_asker(host)("Open it?", "What's New") is True
    assert calls[0][0] == "frame" and runs == ["What's New"]
