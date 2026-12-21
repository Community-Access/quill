"""A good discussion write is not reported as a failed one when the reload fails."""

from __future__ import annotations

import pytest

pytest.importorskip("wx")

from quill.ui.github_discussion_dialog import GitHubDiscussionDialog  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402


class _Provider:
    is_authenticated = True


@pytest.fixture
def window():
    import wx

    shared_wx_app()
    frame = wx.Frame(None)
    said: list[str] = []
    dialog = GitHubDiscussionDialog(
        frame,
        _Provider(),
        repo="o/r",
        number=7,
        announce_cb=said.append,  # type: ignore[arg-type]
    )
    yield dialog, said
    dialog.dialog.Destroy()
    frame.Destroy()


def test_a_failed_reload_after_a_good_write_still_says_the_write_worked(window) -> None:
    dialog, said = window
    dialog._token = 1
    dialog._loaded(1, None, "GitHub is busy.", "Reply posted.")
    assert said[-1] == "Reply posted. The discussion could not be refreshed: GitHub is busy."


def test_a_plain_load_failure_keeps_its_own_wording(window) -> None:
    dialog, said = window
    dialog._token = 1
    dialog._loaded(1, None, "GitHub is busy.", "")
    assert said[-1] == "Could not load the discussion: GitHub is busy."
