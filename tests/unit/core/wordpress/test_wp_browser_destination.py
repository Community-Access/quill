"""What the WordPress and Forms hosts may open in the browser (#4695 C204)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.wordpress.browser_destination import (
    REFUSED,
    browser_destination,
    open_destination,
)

HOSTILE = [
    "javascript:alert(document.cookie)",
    "JavaScript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "file://server/share/setup.exe",
    "file:///C:/Windows/System32/cmd.exe",
    "C:\\Windows\\System32\\cmd.exe",
    "\\\\server\\share\\x.html",
    "ms-settings:privacy",
    "vbscript:msgbox(1)",
    "https://user:secret@radio.example/",
    "https://radio.example/\r\nx",
    "https:///no-host",
    "",
    "   ",
]


@pytest.mark.parametrize("url", HOSTILE)
def test_a_hostile_address_is_refused_and_said(url: str) -> None:
    opened: list[str] = []
    said: list[str] = []
    assert open_destination(url, said.append, opener=opened.append) is False
    assert opened == [] and said == [REFUSED]


@pytest.mark.parametrize(
    "url",
    [
        "https://radio.example/wp-admin/plugins.php",
        "http://127.0.0.1:9400/wp-admin/",
        " https://radio.example/?p=12&preview=true ",
        "mailto:help@example.org",
    ],
)
def test_web_and_mail_addresses_open(url: str) -> None:
    opened: list[str] = []
    said: list[str] = []
    assert open_destination(url, said.append, opener=opened.append) is True
    assert opened == [url.strip()] and said == []


def test_only_a_guide_page_in_the_guide_folder_opens_as_a_file(tmp_path: Path) -> None:
    guide = tmp_path / "wordpress-and-forms"
    guide.mkdir()
    page = guide / "wordpress-forms-3-sites.html"
    page.write_text("<p>guide</p>", encoding="utf-8")
    other = tmp_path / "elsewhere.html"
    other.write_text("<p>not the guide</p>", encoding="utf-8")
    script = guide / "run.bat"
    script.write_text("echo", encoding="utf-8")

    assert browser_destination(page.as_uri(), guide_folders=[guide]) == page.as_uri()
    assert browser_destination(page.as_uri()) == ""  # no guide folder named
    assert browser_destination(other.as_uri(), guide_folders=[guide]) == ""
    assert browser_destination(script.as_uri(), guide_folders=[guide]) == ""
    missing = (guide / "missing.html").as_uri()
    assert browser_destination(missing, guide_folders=[guide]) == ""
    climbing = page.as_uri().replace("wordpress-and-forms/", "wordpress-and-forms/../")
    assert browser_destination(climbing, guide_folders=[guide]) == ""
