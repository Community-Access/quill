"""Accessible PR diff viewer: a pull request's files through QUILL's compare.

Unified GitHub Management, "PR Diff Viewer": a modal list-over-detail dialog —
one row per changed file, and the selected file's changes rendered by QUILL's
own compare engine (:mod:`quill.core.compare_service`) as the same spoken
difference walk Compare Documents gives ("Difference 2 of 5. Text changed at
line 41. base: ... this PR: ..."), never a raw unified patch.

Content for both sides is fetched off-thread through the provider
(``fetch_file_text`` at the PR's base/head shas); binary and over-1MB files
degrade to the file's own +/- counts and GitHub's patch text when present.
Read-only; same conventions as the parent GitHub Items dialog
(``show_modal_dialog``, every control named, GATE-40 threads via CallAfter).
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Any

from quill.core.github.diff_explanation import (
    GitHubDiffExplanationRequest,
    build_diff_explanation_request,
    format_diff_explanation,
)
from quill.core.github.diff_hunks import find_line
from quill.core.github.items_provider import GitHubItemsError, GitHubPullDiff
from quill.ui.change_walk_keys import bind_change_walk
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.github_items_view import pull_diff_file_label, render_pull_file_diff
from quill.ui.github_pr_diff_comments import GitHubPullDiffCommentsMixin
from quill.ui.text_positions import control_position

if TYPE_CHECKING:
    from collections.abc import Callable

    from quill.core.github.items_provider import GitHubItemsProvider


#: Arrowing down the file list fires a selection per file. The two blocking fetches
#: start only once the person has paused on one, so a run of arrow keys makes one
#: request pair, not one per file passed (#3746).
_FETCH_DEBOUNCE_MS = 300


class GitHubPullDiffDialog(GitHubPullDiffCommentsMixin):
    """Modal viewer for one PR's changed files, compared accessibly."""

    def __init__(
        self,
        parent: object,
        provider: GitHubItemsProvider,
        repo: str,
        diff: GitHubPullDiff,
        *,
        announce_cb: Callable[[str], None] | None = None,
        initial_file: str = "",
        initial_line: int = 0,
        initial_side: str = "RIGHT",
        ai_acquire: Callable[[], Callable[[str], str] | None] | None = None,
        on_pending_changed: Callable[[], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._provider = provider
        self._repo = repo
        self._diff = diff
        self._announce = announce_cb or (lambda _m: None)
        self._initial_file = initial_file
        self._initial_line = initial_line
        self._initial_side = initial_side
        self._ai_acquire = ai_acquire
        self._on_pending_changed = on_pending_changed
        self._load_token = 0  # invalidates stale content workers on reselect
        self._fetch_timer: Any = None  # the pending (debounced) fetch, if any
        self._closed = False
        self._current_file = None
        self._last_diff_text = ""
        self._ai_in_flight = False

        self.dialog = wx.Dialog(
            parent,
            title=f"PR #{diff.number} diff: {diff.title}"[:120],
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 680, 480))
        self.dialog.SetSize(dip_size(self.dialog, 820, 600))
        panel = wx.Panel(self.dialog)
        root = wx.BoxSizer(wx.VERTICAL)

        summary = (
            f"{len(diff.files)} changed file{'s' if len(diff.files) != 1 else ''}, "
            f"{diff.head_ref or 'head'} into {diff.base_ref or 'base'}"
        )
        if getattr(diff, "truncated", False):
            summary += f". More files changed; only the first {len(diff.files)} are listed"
        header = self._header = wx.StaticText(panel, label=summary)
        header.SetName("Pull request summary")
        root.Add(header, 0, wx.ALL, 8)

        self._files = wx.ListBox(panel, choices=[pull_diff_file_label(f) for f in diff.files])
        self._files.SetHelpText(
            "The changed files, one per row. Arrow to a file to read its changes below."
        )
        self._files.SetName("Changed files; select one to hear its differences")
        root.Add(self._files, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(panel, label="Differences"), 0, wx.LEFT | wx.TOP, 8)
        self._detail = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self._detail.SetHelpText(
            "The differences of the selected file, read-only. Arrow through it line by line; "
            "F8 and Shift+F8 move to the next and previous difference and say which one it is."
        )
        self._detail.SetName("Differences for the selected file, spoken the Compare Documents way")
        # F8 / Shift+F8: difference by difference, as in Compare (FUX-12).
        bind_change_walk(self._detail, self._announce)
        root.Add(self._detail, 2, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(panel, label="Selected review hunk"), 0, wx.LEFT | wx.TOP, 8)
        self._hunk = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self._hunk.SetName(
            "Exact changed line and surrounding hunk for the selected review comment"
        )
        self._hunk.SetHelpText("Read the changed line and its surrounding patch context.")
        root.Add(self._hunk, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self._build_line_controls(panel, root)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        close_btn = wx.Button(panel, wx.ID_CANCEL, "Close")
        close_btn.SetHelpText("Close this window. Escape does the same.")
        close_btn.SetName("Close diff viewer")
        self._explain_btn = wx.Button(panel, wx.ID_ANY, label="Explain Selected Change with AI")
        self._explain_btn.SetName("Explain Selected Change with AI")
        self._explain_btn.SetHelpText(
            "Sends this file's changes to the AI chosen in Choose Your AI; if they are very "
            "long, only the first part is sent. Under Auto, QUILL says which AI it will "
            "use first, and it asks before a different company is used. The answer names "
            "the file and the commit it explains."
        )
        self._explain_btn.Enable(False)
        btn_row.Add(self._explain_btn, 0, wx.RIGHT, 8)
        btn_row.AddStretchSpacer()
        btn_row.Add(close_btn)
        root.Add(btn_row, 0, wx.EXPAND | wx.ALL, 8)

        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.dialog.SetSizer(outer)
        self._files.Bind(wx.EVT_LISTBOX, self._on_select)
        self._explain_btn.Bind(wx.EVT_BUTTON, self._explain_selected_change)

    def show(self) -> None:
        wx = self._wx
        if self._diff.files:
            first = next(
                (
                    index
                    for index, file in enumerate(self._diff.files)
                    if file.filename == self._initial_file
                ),
                0,
            )
            self._files.SetSelection(first)
            self._on_select(None)
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_CANCEL,
            affirmative_label="Close",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Close",
            escape_id=wx.ID_CANCEL,
        )
        try:
            show_modal_dialog(self.dialog, "PR Diff", announce=self._announce)
        finally:
            self._closed = True
            self._load_token += 1  # a fetch already out can no longer touch the dialog
            self._cancel_pending_fetch()
            self.dialog.Destroy()

    # ------------------------------------------------------------------

    def _cancel_pending_fetch(self) -> None:
        timer, self._fetch_timer = self._fetch_timer, None
        if timer is not None:
            timer.Stop()

    def _on_select(self, event: object) -> None:
        index = self._files.GetSelection()
        if index < 0 or index >= len(self._diff.files):
            return
        pull_file = self._diff.files[index]
        self._ai_in_flight = False
        self._current_file = pull_file
        self._last_diff_text = ""
        self._explain_btn.Enable(False)
        self._fill_patch_lines(pull_file)
        if self._initial_line and pull_file.filename == self._initial_file:
            target = find_line(pull_file.patch, self._initial_line, side=self._initial_side)
            if target is None:
                self._hunk.SetValue(
                    f"Line {self._initial_line} is not in the current patch. "
                    "The thread may be outdated; read the file comparison below."
                )
                self._announce(self._hunk.GetValue())
            else:
                hunk_text, offset = target
                self._hunk.SetValue(hunk_text)
                # *offset* indexes the text; a plain box counts line breaks twice.
                self._hunk.SetInsertionPoint(control_position(self._hunk, hunk_text, offset))
                self._hunk.SetFocus()
                self._announce(
                    f"Review comment at {pull_file.filename}, line {self._initial_line}."
                )
        else:
            self._hunk.SetValue("Select a review conversation to jump to an exact hunk.")
        self._load_token += 1
        token = self._load_token
        self._detail.SetValue(f"Comparing {pull_file.filename}...")

        def worker() -> None:
            wx = self._wx
            try:
                base_text = (
                    ""
                    if pull_file.status == "added"
                    else self._provider.fetch_file_text(
                        self._repo,
                        pull_file.previous_filename or pull_file.filename,
                        self._diff.base_sha,
                    )
                )
                head_text = (
                    ""
                    if pull_file.status == "removed"
                    else self._provider.fetch_file_text(
                        self._repo, pull_file.filename, self._diff.head_sha
                    )
                )
                text = render_pull_file_diff(
                    pull_file.filename,
                    base_text,
                    head_text,
                    base_label=self._diff.base_ref or "base",
                    head_label=self._diff.head_ref or "this PR",
                )
            except GitHubItemsError as exc:
                # Binary / oversized content: fall back to the counts + patch.
                fallback = [f"{pull_file.filename}: {exc}"]
                fallback.append(f"+{pull_file.additions} -{pull_file.deletions} lines changed.")
                if pull_file.patch:
                    fallback.append("")
                    fallback.append("GitHub's unified patch:")
                    fallback.append(pull_file.patch)
                text = "\n".join(fallback)
            except Exception as exc:  # noqa: BLE001 - report, never crash the dialog
                text = f"Could not compare {pull_file.filename}: {exc}"
            wx.CallAfter(self._on_diff_ready, token, text)

        def start() -> None:
            self._fetch_timer = None
            if token != self._load_token or self._closed:
                return  # the person moved on, or closed the dialog, while it waited
            threading.Thread(  # GATE-40-OK: per-file content fetch + compare.
                target=worker, daemon=True
            ).start()

        self._cancel_pending_fetch()
        if event is None:  # the first file, opened with the dialog: no one is arrowing yet
            start()
        else:
            self._fetch_timer = self._wx.CallLater(_FETCH_DEBOUNCE_MS, start)

    def _on_diff_ready(self, token: int, text: str) -> None:
        if token != self._load_token:
            return  # the user already moved to a different file
        self._last_diff_text = text
        self._explain_btn.Enable(self._ai_acquire is not None)
        self._detail.SetValue(text)
        first_line = text.splitlines()[0] if text else "No differences"
        self._announce(first_line)

    def _explain_selected_change(self, _event: object) -> None:
        if self._ai_in_flight:
            self._announce("Please wait for the current AI explanation to finish.")
            return
        pull_file = self._current_file
        diff_text = self._last_diff_text
        if pull_file is None or not diff_text:
            self._announce("Load a changed file before asking AI to explain it.")
            return
        if self._ai_acquire is None:
            self._announce("AI explanation is unavailable here.")
            return
        acquired = self._ai_acquire()
        # The prompt is complete: sent as it is, not as a discussion to summarize.
        explain = getattr(acquired, "whole_prompt", acquired)
        if explain is None:
            self._announce("AI is not configured; explanation cancelled.")
            return
        self._ai_in_flight = True
        load_token = self._load_token
        request = build_diff_explanation_request(
            self._repo,
            self._diff,
            pull_file,
            diff_text,
        )
        self._explain_btn.Enable(False)
        self._detail.SetValue(f"Explaining {pull_file.filename} with your chosen AI...")

        def worker() -> None:
            try:
                summary = explain(request.prompt)
            except Exception as exc:  # noqa: BLE001 - preserve diff and report failure
                self._wx.CallAfter(
                    self._explanation_failed, load_token, pull_file.filename, str(exc)
                )
                return
            self._wx.CallAfter(
                self._explanation_ready,
                load_token,
                pull_file.filename,
                summary,
                request,
            )

        threading.Thread(
            target=worker, daemon=True
        ).start()  # GATE-40-OK: explicit diff explanation.

    def _explanation_failed(self, token: int, filename: str, error: str) -> None:
        if token != self._load_token:
            return
        self._ai_in_flight = False
        self._explain_btn.Enable(self._ai_acquire is not None and bool(self._last_diff_text))
        self._detail.SetValue(self._last_diff_text)
        self._announce(f"AI explanation failed for {filename}: {error}")

    def _explanation_ready(
        self,
        token: int,
        filename: str,
        summary: str,
        request: GitHubDiffExplanationRequest,
    ) -> None:
        if token != self._load_token:
            return
        self._ai_in_flight = False
        self._explain_btn.Enable(self._ai_acquire is not None)
        self._detail.SetValue(format_diff_explanation(summary, request))
        self._detail.SetInsertionPoint(0)
        self._announce(f"AI explanation ready for {filename}. {summary}")


__all__ = ["GitHubPullDiffDialog"]
