"""AI thread summaries always retain a source link and omission note."""

from __future__ import annotations

from quill.ui.github_items_dialog_ai import GitHubItemsAiMixin


def test_summary_presents_its_github_source_and_truncation_status() -> None:
    class _Details:
        value = "Existing item details"

        def GetValue(self) -> str:
            return self.value

        def SetValue(self, value: str) -> None:
            self.value = value

        def SetFocus(self) -> None:
            pass

        def SetInsertionPoint(self, _index: int) -> None:
            pass

    announcements: list[str] = []

    class _Dialog(GitHubItemsAiMixin):
        class dialog:  # noqa: N801 - a live window stand-in
            @staticmethod
            def IsBeingDeleted() -> bool:
                return False

        _repo = "owner/repo"
        _comment_target = ("owner/repo", 42)

        def __init__(self) -> None:
            self._details = _Details()
            self._announce = announcements.append

    dialog = _Dialog()

    dialog._on_summary_ready(
        42,
        "The issue is waiting on a test fix.",
        "https://github.com/owner/repo/issues/42",
        True,
    )

    assert "The issue is waiting on a test fix." in dialog._details.value
    assert "https://github.com/owner/repo/issues/42" in dialog._details.value
    assert "middle of the discussion was omitted" in dialog._details.value
