"""Every WordPress host opens only safe browser destinations, and says when it refuses (#4695 C204).

QUILL's, the family apps' and QuillPress's hosts all used to hand any address
straight to ``webbrowser.open``; the addresses come from site records (a post's
link, a plugin event's address) and may be ``file://``, ``javascript:`` or a
custom protocol.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

# Imported at collection: QuillPress's module pulls in the whole command
# catalogue, which is slow enough on a cold disk to outrun a test's timeout.
from quill.apps.quillpress import QuillPressFrame, QuillPressHost
from quill.core.wordpress.browser_destination import REFUSED
from quill.ui.main_frame_wordpress import QuillWordPressHost
from quill.ui.wordpress_family import FamilyWordPressHost
from quill.ui.wordpress_host import open_checked
from quill.ui.wordpress_workbench_help import guide_contents

HOSTILE = [
    "javascript:alert(1)",
    "file://server/share/setup.exe",
    "file:///C:/Windows/System32/cmd.exe",
    "data:text/html,<script>alert(1)</script>",
    "ms-settings:privacy",
    "C:\\Windows\\System32\\cmd.exe",
]


def _hosts(said: list[str]) -> list[Any]:
    app = SimpleNamespace(_announce=said.append)
    frame = SimpleNamespace(_announce=said.append)
    return [
        QuillWordPressHost(app),
        FamilyWordPressHost(app),
        QuillPressHost(app),  # type: ignore[arg-type]
        SimpleNamespace(open_in_browser=lambda url: QuillPressFrame.open_in_browser(frame, url)),  # type: ignore[arg-type]
    ]


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    seen: list[str] = []
    monkeypatch.setattr("webbrowser.open", lambda url, *a, **k: seen.append(url) or True)
    return seen


@pytest.mark.parametrize("url", HOSTILE)
def test_every_host_refuses_a_hostile_address_and_says_so(url: str, opened: list[str]) -> None:
    said: list[str] = []
    for host in _hosts(said):
        host.open_in_browser(url)
    assert opened == []
    assert said == [REFUSED] * 4


def test_every_host_still_opens_a_site_page_and_a_mail_address(opened: list[str]) -> None:
    said: list[str] = []
    for host in _hosts(said):
        host.open_in_browser("https://radio.example/wp-admin/plugins.php")
        host.open_in_browser("mailto:help@example.org")
    assert opened == ["https://radio.example/wp-admin/plugins.php", "mailto:help@example.org"] * 4
    assert said == []


def test_the_bundled_guide_still_opens_as_a_file() -> None:
    contents = guide_contents()
    if contents is None:
        pytest.skip("the WordPress and Forms guide is not in this tree")
    opened: list[str] = []
    said: list[str] = []
    assert open_checked(contents.as_uri(), said.append, opened.append) is True
    assert opened == [contents.as_uri()] and said == []
    beside = contents.parent.parent / "not-the-guide.html"
    assert open_checked(beside.as_uri(), said.append, opened.append) is False
    assert said == [REFUSED]
