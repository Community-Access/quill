"""GitHub items viewer entry point for ``MainFrame`` (#924).

Adds the ``File > Open Remote > GitHub Items...`` command: a read-only,
screen-reader-first browser for a repository's issues, PRs, branches, commits,
tags, releases, and workflow runs, modeled on GHManage
(https://github.com/kellylford/GHManage).

The dialog itself (:mod:`quill.ui.github_items_dialog`) is wx-only; this mixin
is the glue that enforces the same gates every other GitHub entry point uses:

- Safe Mode refuses (#924 refuses_in_safe_mode).
- Consent + dependency check via ``_ensure_github_ready`` (shared with the
  browse/open/save-back flow in :mod:`quill.ui.main_frame_github`).
- Token from the OS credential store; the provider is constructed here and
  handed to the dialog so the dialog itself never touches secrets or consent.
- The current document's GitHub origin (if any) pre-fills the repository field.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.github.references import (
    GitHubReference,
    GitHubReferenceError,
    parse_github_reference,
)
from quill.core.github.token_store import load_github_token


class GitHubItemsMixin:
    """Mixin that adds the GitHub items viewer command to ``MainFrame``."""

    def start_github_issue_worktree(
        self,
        parent: object,
        repository: str,
        number: int,
        title: str,
        is_pr: bool = False,
    ) -> None:
        from quill.ui.github_issue_worktree import start_issue_worktree

        start_issue_worktree(self, parent, repository, number, title, is_pr)

    def resolve_github_pull_conflicts(
        self, parent: object, repository: str, number: int, head: str, base: str
    ) -> None:
        """Workbench: Resolve Conflicts in a Worktree, for pull request #*number*."""
        from quill.ui.github_issue_worktree import resolve_pull_conflicts

        resolve_pull_conflicts(self, parent, repository, number, head, base)

    def open_github_reference(self) -> None:
        """Open a pasted GitHub URL in the best available QUILL view."""
        wx = self._wx
        with wx.TextEntryDialog(
            self.frame,
            "Paste a GitHub URL or enter owner/repo:",
            "Open GitHub Reference",
        ) as dialog:
            dialog.SetName("GitHub URL or owner and repository")
            if self._show_modal_dialog(dialog, "Open GitHub Reference") != wx.ID_OK:
                return
            raw_reference = dialog.GetValue().strip()
        try:
            reference = parse_github_reference(raw_reference)
        except GitHubReferenceError as exc:
            self._show_message_box(
                str(exc),
                "Open GitHub Reference",
                wx.ICON_ERROR | wx.OK,
            )
            return

        if reference.kind == "file" and reference.supports_native_view:
            self.open_github_file_url(reference.url)
            return
        if reference.supports_native_view:
            self.open_github_items_viewer_for(
                reference.repository,
                initial_reference=reference,
            )
            return
        self._open_github_reference_in_browser(reference)

    def _open_github_reference_in_browser(self, reference: GitHubReference) -> None:
        """Explain a native-view gap before opening a link in the browser."""
        import webbrowser

        wx = self._wx
        kind = reference.kind.replace("_", " ")
        message = (
            f"QUILL does not have a native view for this {kind} link yet.\n\n"
            "Open the GitHub link in your default browser? QUILL will not attach "
            "your GitHub token to this browser request."
        )
        dialog = wx.MessageDialog(
            self.frame,
            message,
            "Open GitHub Reference in Browser",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_INFORMATION,
        )
        try:
            if self._show_modal_dialog(dialog, "Open GitHub Reference in Browser") != wx.ID_YES:
                return
        finally:
            dialog.Destroy()
        if webbrowser.open(reference.url, new=2):
            self._announce(f"Opened {kind} in your browser.")
        else:
            self._set_status("Could not open the GitHub link in your default browser.")

    def open_github_items_viewer(
        self, initial_view: str = "", node: str = "", then: str = "", repository: str = ""
    ) -> None:
        """File > Open Remote > GitHub Workbench, and the GitHub menu's doors.

        *initial_view* is the Items view to open on (``"runs"``, ``"releases"``);
        empty for the issues view, as it always opened. *node* is the GitHub
        Workbench node a door opens (``"inbox"``, ``"pulls"``), when the
        Workbench is the window in use, and *then* what to run once it is open
        (``github_workbench_commands.ADMIN_DOORS``).
        """
        # items_provider pulls the GitHub request stack (urllib); it is only
        # needed when the viewer is opened, so keep it off the cold-start path.
        from quill.core.github.items_provider import (
            GitHubItemsError,
            GitHubItemsProvider,
            refuse_in_safe_mode,
        )

        # Safe Mode disables all GitHub network services, including this one.
        try:
            refuse_in_safe_mode(self._safe_mode)
        except GitHubItemsError as exc:
            self._show_message_box(
                str(exc),
                "GitHub Items",
                self._wx.ICON_INFORMATION | self._wx.OK,
            )
            return
        # Consent + PyGithub availability -- same gate as browse/open/save-back.
        if not self._ensure_github_ready():
            return
        token = load_github_token()
        try:
            provider = GitHubItemsProvider(token=token or None)
        except GitHubItemsError as exc:
            self._show_message_box(
                str(exc),
                "GitHub Items",
                self._wx.ICON_INFORMATION | self._wx.OK,
            )
            return
        self._watch_github_token_expiry(token)  # main_frame_github_accounts
        # Prefill from the current document's GitHub origin when available so a
        # user editing a file from a repo can review that repo's issues in one
        # step instead of retyping owner/repo.
        initial_repo = repository or self._github_items_initial_repo()
        from quill.ui.github_workbench_commands import open_in_workbench_window

        window = open_in_workbench_window(
            self.frame,
            provider,
            repository=initial_repo,
            view=initial_view,
            announce=self._announce,
            node=node,
            then=then,
            editor_command=self._github_editor_command,
            editor_command_available=self._github_editor_has,
            open_file_url=self.open_github_file_url,
            gist_source=self._github_gist_source,
            ai_summarizer=self._github_ai_summarizer,
            ai_ask=self._github_ai_ask,
            start_worktree=self.start_github_issue_worktree,
            resolve_conflicts=self.resolve_github_pull_conflicts,
            open_document=lambda path: self.open_file(path),
        )
        # GX15: the grounded drafts (github_workbench_drafts.py) use the same
        # connection and consent as Summarize, asked for only when one is run.
        window.provider.ai_drafter = self._github_ai_drafter

    def open_github_items_viewer_for(
        self,
        full_name: str,
        *,
        initial_reference: GitHubReference | None = None,
        then: str = "",
    ) -> None:
        """Open the Workbench at the matching place in a selected repository.

        *then* runs once it is open (``filter:#42`` narrows to one item).
        """
        node = "overview"
        if initial_reference is not None:
            node = {
                "issue": "issues",
                "pull_request": "pulls",
                "discussion": "discussions",
                "release": "releases",
                "branch": "branches",
                "tag": "tags",
                "commit": "commits",
            }.get(initial_reference.kind, "overview")
        self.open_github_items_viewer(node=node, repository=full_name, then=then)
        return

    def _github_gist_source(self) -> tuple[str, str]:
        """(file name, text) a new gist starts from: the selection, else the document."""
        editor = getattr(self, "editor", None)
        text = editor.GetStringSelection() if editor is not None else ""
        if not text and editor is not None:
            text = editor.GetValue()
        path = getattr(getattr(self, "document", None), "path", None)
        return (Path(path).name if path else "notes.md"), text

    def _github_ai_ask(self, prompt: str, on_answer: Any) -> bool:
        """Ask How's request through QUILL's Choose Your AI (GH-R-118), as QUILL Lite's."""
        from quill.ui.github_workbench_ask_how import ask_through_editor

        return ask_through_editor(self, prompt, on_answer)

    def _github_ai_summarizer(self):
        """Resolve QUILL's AI connection for a thread summary, on demand.

        Called by the dialog on the UI thread when the user presses Summarize
        — never earlier, so opening the viewer alone can never prompt for AI
        setup. Returns a ``summarize(text) -> str`` closure that is safe to
        run off-thread (one bounded completion through the same connection
        and consent gates as every other keyed AI feature), or None when AI
        is off/declined.
        """
        result = self._ai_require_connection()
        if result is None:
            return None
        connection, api_key = result

        def summarize(thread_text: str) -> str:
            from quill.core.github.thread_summary import summarize_thread

            return summarize_thread(connection, api_key, thread_text)

        def whole_prompt(prompt: str) -> str:
            from quill.core.github.thread_summary import ask_whole_prompt

            return ask_whole_prompt(connection, api_key, prompt)

        # Explain Selected Change sends its own prompt as it is, never inside
        # the discussion-summary prompt (2026-11 audit, gap 10).
        summarize.whole_prompt = whole_prompt  # type: ignore[attr-defined]
        return summarize

    def _github_ai_drafter(self):
        """Like :meth:`_github_ai_summarizer`, for a bounded, source-cited draft prompt."""
        result = self._ai_require_connection()
        if result is None:
            return None
        connection, api_key = result

        def draft(prompt: str) -> str:
            from quill.core.github.thread_summary import generate_draft

            return generate_draft(connection, api_key, prompt)

        return draft

    def _github_items_initial_repo(self) -> str:
        """The current document's ``owner/repo``, from either origin source.

        Prefers the tracked Open-from-GitHub origin; falls back to the
        document's own git checkout (local git sync — a file opened from disk
        inside a clone with a GitHub ``origin`` remote prefills too).
        """
        path = getattr(getattr(self, "document", None), "path", None)
        try:
            origins = self._gh_state().origins
            if path:
                origin = origins.get(str(path))
                if origin is not None and origin.provider == "github":
                    return origin.repository
        except Exception:  # noqa: BLE001 - _gh_state must never crash the command
            pass
        try:
            from quill.core.github.local_repo import detect_github_repo

            return detect_github_repo(path)
        except Exception:  # noqa: BLE001 - detection is best-effort
            return ""
