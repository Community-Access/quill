"""Consent-gated AI summaries for GitHub issues and pull requests."""

from __future__ import annotations

import threading

from quill.core.github.items_provider import GitHubItem, GitHubItemsError
from quill.ui.dialog_contract import dialog_alive


class GitHubItemsAiMixin:
    """Summarize a selected discussion using the user's configured AI route."""

    def _on_summarize(self) -> None:
        index = self._list.GetFirstSelected()
        model = self._rows[index] if 0 <= index < len(self._rows) else None
        if not isinstance(model, GitHubItem):
            self._announce("Select an issue or pull request to summarize.")
            return
        if self._ai_acquire is None:
            self._announce("AI summaries are unavailable here.")
            return
        summarize = self._ai_acquire()
        if summarize is None:
            self._announce("AI is not configured; summary cancelled.")
            return
        self._set_status(f"Summarizing #{model.number} with AI...")

        def worker() -> None:
            wx = self._wx
            from quill.core.github.thread_summary import compose_thread_text

            try:
                comments = self._provider.fetch_issue_comments(self._repo, model.number)
            except GitHubItemsError:
                comments = list(self._comments)
            thread_text = compose_thread_text(model.title, model.author, model.body, comments)
            truncated = "[... middle of the thread truncated ...]" in thread_text
            try:
                summary = summarize(thread_text)
            except Exception as exc:  # noqa: BLE001 - surface, never crash
                wx.CallAfter(self._set_status, f"Summary failed: {exc}")
                return
            wx.CallAfter(self._on_summary_ready, model.number, summary, model.url, truncated)

        threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: explicit AI request.

    def _with_ai_summary(self, number: int, text: str) -> str:
        # *text* with the AI summary written for item *number*, when there is one.
        block = getattr(self, "_ai_summaries", {}).get((self._repo, number))
        return f"{block}\n\n{'-' * 40}\n{text}" if block else text

    def _on_summary_ready(
        self, number: int, summary: str, source_url: str = "", truncated: bool = False
    ) -> None:
        if not dialog_alive(self.dialog):
            return
        source = source_url or f"GitHub item #{number}"
        evidence = f"Source: {source}"
        if truncated:
            evidence += (
                "\nContext note: the middle of the discussion was omitted to fit "
                "the AI input limit."
            )
        # Kept per item, so it stays with the row it was written for however far
        # the selection has moved since, and shows again when that row is reselected.
        if not hasattr(self, "_ai_summaries"):
            self._ai_summaries: dict[tuple[str, int], str] = {}
        shown = self._details.GetValue()
        older = self._ai_summaries.get((self._repo, number))
        if older and shown.startswith(f"{older}\n\n{'-' * 40}\n"):
            shown = shown[len(older) + 2 + 40 + 1 :]
        self._ai_summaries[(self._repo, number)] = (
            f"AI SUMMARY of #{number}:\n{summary}\n\n{evidence}"
        )
        if self._comment_target == (self._repo, number):
            # Still on that item: show it. Focus is not moved and the text is not
            # announced, so the reader is not taken out of the list mid-navigation.
            self._details.SetValue(self._with_ai_summary(number, shown))
            self._details.SetInsertionPoint(0)
            self._announce(f"Summary ready for #{number}. Tab to the details to read it.")
        else:
            self._announce(f"Summary ready for #{number}. Select it again to read the summary.")


__all__ = ["GitHubItemsAiMixin"]
