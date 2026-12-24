"""Compare Branches: ahead/behind counts, commits, and changed files between
two branches (GHManage parity, Ctrl+Shift+B).

Opened from :class:`~quill.ui.github_items_dialog.GitHubItemsDialog`'s
Branches view with an already-fetched
:class:`~quill.core.github.items_provider.GitHubBranchComparison` -- the same
fetch-then-open pattern already used for the PR diff viewer's
``_show_diff_dialog``. Two pages: Commits (a plain list) and Changed Files
(a list-over-detail pane that renders each file's differences through
QUILL's own compare engine, the same rendering
:class:`~quill.ui.github_pr_diff_dialog.GitHubPullDiffDialog` uses for a pull
request -- fetched here at the two branch names as refs rather than a PR's
base/head shas). A Commits Behind page lists what the base has that the head
lacks, and the summary names an open pull request between the two; the
sentences are :mod:`quill.core.github.compare_words`.
"""

from __future__ import annotations

import threading
import webbrowser
from typing import TYPE_CHECKING

from quill.core.github import compare_words
from quill.core.github.items_provider import GitHubBranchComparison, GitHubItemsError
from quill.ui.change_walk_keys import bind_change_walk
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.github_items_view import pull_diff_file_label, render_pull_file_diff
from quill.ui.spoken_name import set_spoken_name

if TYPE_CHECKING:
    from collections.abc import Callable

    from quill.core.github.items_provider import GitHubItemsProvider


class GitHubCompareBranchesDialog:
    """Modal viewer for the ahead/behind/commits/files between two branches."""

    def __init__(
        self,
        parent: object,
        provider: GitHubItemsProvider,
        repo: str,
        comparison: GitHubBranchComparison,
        *,
        announce_cb: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._provider = provider
        self._repo = repo
        self._comparison = comparison
        self._announce = announce_cb or (lambda _m: None)
        self._load_token = 0  # invalidates stale content workers on reselect

        self.dialog = wx.Dialog(
            parent,
            title=f"Compare {comparison.base}...{comparison.head}"[:120],
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 680, 480))
        self.dialog.SetSize(dip_size(self.dialog, 820, 600))
        panel = wx.Panel(self.dialog)
        root = wx.BoxSizer(wx.VERTICAL)

        summary = wx.StaticText(panel, label=self._summary_line())
        summary.SetName("Comparison summary")
        summary.Wrap(780)
        root.Add(summary, 0, wx.ALL, 8)

        notebook = wx.Notebook(panel)
        notebook.SetName("Comparison detail")
        notebook.SetHelpText(
            "The comparison in pages: the commits each branch has that the other "
            "lacks, and the changed files. Press Ctrl+Tab to move between pages."
        )

        ahead_page = wx.Panel(notebook)
        self._commits_list = wx.ListCtrl(ahead_page, style=wx.LC_REPORT | wx.BORDER_SIMPLE)
        self._commits_list.SetHelpText(
            "The commits the second branch has that the first does not, newest first. "
            "GitHub gives at most 250; the tab says when there are more."
        )
        self._commits_list.SetName(f"Commits {comparison.head} has that {comparison.base} does not")
        set_spoken_name(
            self._commits_list, f"Commits {comparison.head} has that {comparison.base} does not"
        )
        self._fill_commit_page(
            notebook,
            ahead_page,
            self._commits_list,
            comparison.commits,
            compare_words.ahead_tab_title(comparison),
        )
        behind_page = wx.Panel(notebook)
        self._behind_list = wx.ListCtrl(behind_page, style=wx.LC_REPORT | wx.BORDER_SIMPLE)
        self._behind_list.SetHelpText(
            "The commits the first branch has that the second lacks, newest first: what "
            "it is behind by. GitHub gives at most 250; the tab says when there are more."
        )
        self._behind_list.SetName(f"Commits {comparison.base} has that {comparison.head} does not")
        set_spoken_name(
            self._behind_list, f"Commits {comparison.base} has that {comparison.head} does not"
        )
        self._fill_commit_page(
            notebook,
            behind_page,
            self._behind_list,
            comparison.behind_commits,
            compare_words.behind_tab_title(comparison),
        )

        files_panel = wx.Panel(notebook)
        files_sizer = wx.BoxSizer(wx.VERTICAL)
        self._files = wx.ListBox(
            files_panel, choices=[pull_diff_file_label(f) for f in comparison.files]
        )
        self._files.SetHelpText(
            "The changed files, one per row. Arrow to a file to read its changes below."
        )
        self._files.SetName("Changed files; select one to hear its differences")
        set_spoken_name(self._files, "Changed files; select one to hear its differences")
        files_sizer.Add(self._files, 1, wx.EXPAND | wx.ALL, 6)
        files_sizer.Add(wx.StaticText(files_panel, label="Differences"), 0, wx.LEFT | wx.TOP, 6)
        self._detail = wx.TextCtrl(
            files_panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP
        )
        self._detail.SetHelpText(
            "The differences of the selected file, read-only. Arrow through it line by line; "
            "F8 and Shift+F8 move to the next and previous difference and say which one it is."
        )
        # F8 / Shift+F8: difference by difference, as in Compare (FUX-12).
        bind_change_walk(self._detail, self._announce)
        self._detail.SetName(
            f"Differences for the selected file, {comparison.base} vs {comparison.head}"
        )
        files_sizer.Add(self._detail, 2, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        files_panel.SetSizer(files_sizer)
        notebook.AddPage(files_panel, f"Changed Files ({len(comparison.files)})")

        root.Add(notebook, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        self._browser_btn = wx.Button(panel, label="Open on &GitHub")
        self._browser_btn.SetHelpText("Open this on GitHub in your browser.")
        self._browser_btn.SetName("Open this comparison on GitHub in your browser")
        self._browser_btn.Enable(bool(comparison.permalink_url))
        self._pull_btn = wx.Button(panel, label="Open &Pull Request")
        self._pull_btn.SetHelpText(
            "Open the pull request already open between these two, in your browser. "
            "Greyed when there is none."
        )
        self._pull_btn.Enable(bool(comparison.pull_url))
        close_btn = wx.Button(panel, wx.ID_CANCEL, "Close")
        close_btn.SetHelpText("Close this window. Escape does the same.")
        close_btn.SetName("Close comparison")
        btn_row.Add(self._browser_btn, 0, wx.RIGHT, 6)
        btn_row.Add(self._pull_btn, 0, wx.RIGHT, 6)
        btn_row.AddStretchSpacer()
        btn_row.Add(close_btn)
        root.Add(btn_row, 0, wx.EXPAND | wx.ALL, 8)

        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.dialog.SetSizer(outer)

        self._files.Bind(wx.EVT_LISTBOX, self._on_select_file)
        self._browser_btn.Bind(wx.EVT_BUTTON, self._on_open_browser)
        self._pull_btn.Bind(wx.EVT_BUTTON, self._on_open_pull)

    def _fill_commit_page(
        self, notebook: object, page: object, listing: object, commits: tuple, title: str
    ) -> None:
        """Fill one page of commits, newest first: SHA, author, date, first line."""
        wx = self._wx
        for i, col in enumerate(("SHA", "Author", "Date", "Message")):
            listing.InsertColumn(i, col, width=dip(listing, 170 if col == "Message" else 110))
        for commit in commits:
            idx = listing.InsertItem(listing.GetItemCount(), commit.short_sha)
            listing.SetItem(idx, 1, commit.author)
            listing.SetItem(idx, 2, commit.date[:10])
            listing.SetItem(idx, 3, commit.message.splitlines()[0] if commit.message else "")
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(listing, 1, wx.EXPAND | wx.ALL, 6)
        page.SetSizer(sizer)
        notebook.AddPage(page, title)

    def _summary_line(self) -> str:
        return compare_words.summary(self._comparison)

    def show(self) -> None:
        wx = self._wx
        if self._comparison.files:
            self._files.SetSelection(0)
            self._on_select_file(None)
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
            show_modal_dialog(self.dialog, "Compare Branches", announce=self._announce)
        finally:
            self.dialog.Destroy()

    # ------------------------------------------------------------------

    def _on_open_browser(self, _event: object) -> None:
        if self._comparison.permalink_url:
            webbrowser.open(self._comparison.permalink_url)
            self._announce("Opened comparison in browser")

    def _on_open_pull(self, _event: object) -> None:
        if self._comparison.pull_url:
            webbrowser.open(self._comparison.pull_url)
            self._announce(f"Opened pull request #{self._comparison.pull_number} in browser")

    def _on_select_file(self, _event: object) -> None:
        index = self._files.GetSelection()
        if index < 0 or index >= len(self._comparison.files):
            return
        pull_file = self._comparison.files[index]
        self._load_token += 1
        token = self._load_token
        self._detail.SetValue(f"Comparing {pull_file.filename}...")
        base = self._comparison.base
        head = self._comparison.head

        def worker() -> None:
            wx = self._wx
            try:
                base_text = (
                    ""
                    if pull_file.status == "added"
                    else self._provider.fetch_file_text(
                        self._repo, pull_file.previous_filename or pull_file.filename, base
                    )
                )
                head_text = (
                    ""
                    if pull_file.status == "removed"
                    else self._provider.fetch_file_text(self._repo, pull_file.filename, head)
                )
                text = render_pull_file_diff(
                    pull_file.filename, base_text, head_text, base_label=base, head_label=head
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

        threading.Thread(  # GATE-40-OK: per-file content fetch + compare.
            target=worker, daemon=True
        ).start()

    def _on_diff_ready(self, token: int, text: str) -> None:
        if token != self._load_token:
            return  # the user already moved to a different file
        self._detail.SetValue(text)
        first_line = text.splitlines()[0] if text else "No differences"
        self._announce(first_line)


__all__ = ["GitHubCompareBranchesDialog"]
