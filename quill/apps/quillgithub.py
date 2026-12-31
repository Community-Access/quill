"""Quill GitHub -- a standalone, screen-reader-first GitHub application.

The feature implementation stays in ``quill/core/github`` and
``quill/ui/github_*``. This module owns only the standalone app shell,
entry point, account gate, dedicated editor, command palette, and menu.
"""

from __future__ import annotations

import os
import sys
import webbrowser
from pathlib import Path

import wx

from quill.core.github.consent import (
    load_github_consent_complete,
    save_github_consent_complete,
)
from quill.core.github.github_provider import GitHubDependencyError, require_pygithub
from quill.core.github.items_provider import (
    GitHubItemsError,
    GitHubItemsProvider,
    refuse_in_safe_mode,
)
from quill.core.github.token_store import load_github_token
from quill.ui.app_shell import AppShellFrame
from quill.ui.dpi import dip_size
from quill.ui.github_accounts_flow import GitHubAccountsFlow, GitHubAccountsHost
from quill.ui.github_dialogs import GitHubConsentDialog
from quill.ui.github_workbench_window import open_github_workbench
from quill.ui.hosted_ai_app_adapter import AppAiMixin
from quill.ui.hosted_ai_commands import HostedAiMixin
from quill.ui.palette import CommandPaletteDialog

_TITLE = "Quill GitHub"

#: The editor commands the Workbench may ask its opener for, and this app's own
#: handler for each. Account > Manage GitHub Accounts is the one this app has;
#: the Repository Actions that live in QUILL's menus are not here yet, and the
#: Workbench says why for each of those.
_WORKBENCH_EDITOR_COMMANDS: dict[str, str] = {"file.github_manage_accounts": "manage_accounts"}

#: What this app is, granted to itself at start: GitHub, and the remote-file
#: feature GitHub depends on, which three of QUILL's profiles turn off.
PRODUCT_FEATURES: frozenset[str] = frozenset({"core.github_remote", "core.remote"})
_VERSION = "1.0.0"
_BUILD = 1
_REPO = "Community-Access/quill"
_IPC_SLOT = "quillgithub"

REQUIRED_COMPONENTS: tuple[str, ...] = ()
OPTIONAL_COMPONENTS: tuple[str, ...] = ()


class QuillGitHubFrame(AppShellFrame, AppAiMixin):
    """The standalone Quill GitHub app shell."""

    _AI_APP = "quillgithub"
    _AI_AGENT_NAME = "Quill GitHub"
    #: This app has a document, so an answer can go into it.
    _insert_below = HostedAiMixin._insert_below

    def __init__(self, *, safe_mode: bool = False) -> None:
        self._init_app_shell(
            _TITLE,
            safe_mode=safe_mode,
            size=dip_size(None, 980, 680),
            app_id="quillgithub",
        )
        # This app IS GitHub: the editor's release gate on core.github_remote
        # (pulled out of QUILL on 2026-12-25) must not apply here, nor a
        # profile that turned remote files off. Safety locks still apply.
        self.features.grant_product_features(PRODUCT_FEATURES)
        self.bind_app_close()  # no teardown of its own; an open modal still ends first
        panel = wx.Panel(self.frame)
        panel.SetName("Quill GitHub content")
        # The label is built immediately before the control: on wxMSW that is
        # where a screen reader takes the control's name from.
        label = wx.StaticText(panel, label="Document")
        self.control = wx.TextCtrl(
            panel,
            value="",
            style=wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_PROCESS_TAB,
        )
        self.control.SetName("Document")
        self.control.SetHelpText("GitHub file text or issue content. Save As keeps a local copy.")
        self.path: Path | None = None
        self._modified = False

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(label, 0, wx.LEFT | wx.TOP, 4)
        root.Add(self.control, 1, wx.EXPAND)
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(outer)

        self.control.Bind(wx.EVT_TEXT, self._on_text)
        self.control.Bind(wx.EVT_KEY_DOWN, self._on_editor_key)
        self._build_menu()
        self._register_commands()

        self.control.SetInsertionPoint(0)
        self.control.SetFocus()

    def _on_text(self, _event: wx.TextEvent) -> None:
        self._modified = True
        self._set_status("Document modified")

    def _on_editor_key(self, event: wx.KeyEvent) -> None:
        event.Skip()

    def _binding_for(self, command_id: str) -> str:
        return str(getattr(self.keymap, command_id, "") or "")

    def _build_menu(self) -> None:
        menu_bar = wx.MenuBar()

        file_menu = wx.Menu()
        items = (
            ("&Open GitHub Workbench...\tCtrl+Shift+G", "open-workbench", self.open_workbench),
            ("Open by &URL...\tCtrl+Alt+O", "open-url", self.open_by_url),
            ("Manage GitHub &Accounts...", "accounts", self.manage_accounts),
            ("&Save As...\tCtrl+Shift+S", "save-as", self.save_as),
            ("&Exit\tCtrl+Q", "exit", self.exit_app),
        )
        for label, _name, handler in items:
            item = file_menu.Append(wx.ID_ANY, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, fn=handler: fn(), item)
        menu_bar.Append(file_menu, "&File")

        view_menu = wx.Menu()
        palette = view_menu.Append(wx.ID_ANY, "Command &Palette...\tCtrl+Shift+P")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_palette(), palette)
        menu_bar.Append(view_menu, "&View")

        ai_menu = wx.Menu()
        ask = ai_menu.Append(wx.ID_ANY, "Ask About This &Document...\tCtrl+Alt+Z")
        choose = ai_menu.Append(wx.ID_ANY, "Choose Your &AI...\tCtrl+4")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.cmd_ai_ask_document(), ask)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._open_choose_ai(), choose)
        menu_bar.Append(ai_menu, "&AI")

        help_menu = wx.Menu()
        palette_help = help_menu.Append(wx.ID_ANY, "Quill GitHub &Guide\tCtrl+F1")
        about = help_menu.Append(wx.ID_ABOUT, "&About...\tAlt+F1")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_guide(), palette_help)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.show_about(), about)
        # The family's messages for this app (qv.md, Q-N2).
        from quill.ui.family_news import FAMILY_NEWS_LABEL, open_family_news

        news = help_menu.Insert(1, wx.ID_ANY, FAMILY_NEWS_LABEL)
        self.frame.Bind(wx.EVT_MENU, lambda _e: open_family_news(self, app_key="quillgithub"), news)
        from quill.ui.whats_new import insert_whats_new_rows

        insert_whats_new_rows(self, help_menu, 2, "quillgithub", _TITLE)  # and Changelog
        menu_bar.Append(help_menu, "&Help")

        from quill.ui.menu_lifetime import replace_menu_bar

        replace_menu_bar(self.frame, menu_bar)  # and destroy the old bar

    def _open_choose_ai(self) -> None:
        handler = getattr(self, "cmd_ai_choose", None)
        if callable(handler):
            handler()

    def _register_commands(self) -> None:
        for command_id, title, handler in (
            ("github.workbench", "Open GitHub Workbench", self.open_workbench),
            ("github.open_url", "Open GitHub URL", self.open_by_url),
            ("github.accounts", "Manage GitHub Accounts", self.manage_accounts),
            ("github.save_as", "Save As", self.save_as),
            ("github.palette", "Command Palette", self.open_palette),
        ):
            # "core.github" was never a feature, so the palette listed nothing.
            self.commands.try_register(command_id, title, handler, feature_id="core.github_remote")

    def open_palette(self) -> None:
        dialog = CommandPaletteDialog(
            self.frame,
            self.commands,
            feature_manager=self.features,
            announce_fn=self._announce,
            binding_for=self._binding_for,
        )
        dialog.dialog.ShowModal()

    def open_guide(self) -> None:
        webbrowser.open("https://community-access.github.io/quill/docs/github-guide.html")

    def show_about(self) -> None:
        from quill.core.app_version import describe_version
        from quill.ui.about_notices import show_app_about

        show_app_about(
            self,
            f"Quill GitHub\nVersion {describe_version(_VERSION, build=_BUILD)}",
            app="quillgithub",
            app_name="Quill GitHub",
        )

    def exit_app(self) -> None:
        self.frame.Close(force=True)

    def save_as(self) -> bool:
        dialog = wx.FileDialog(
            self.frame,
            message="Save As",
            wildcard="Text files (*.txt)|*.txt|Markdown (*.md)|*.md|All files (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return False
        path = Path(dialog.GetPath())
        dialog.Destroy()
        try:
            path.write_text(self.control.GetValue(), encoding="utf-8")
            self.path = path
            self._modified = False
            self._set_status(f"Saved {path.name}")
            return True
        except OSError as exc:
            self._show_message_box(str(exc), "Save As")
            return False

    def open_by_url(self) -> None:
        dialog = wx.TextEntryDialog(
            self.frame,
            "GitHub repository, issue, pull request, or file URL:",
            "Open GitHub URL",
        )
        if dialog.ShowModal() != wx.ID_OK:
            dialog.Destroy()
            return
        url = dialog.GetValue().strip()
        dialog.Destroy()
        if not url:
            return
        self.open_github_url(url)

    def open_github_url(self, url: str) -> None:
        # open_workbench takes no node: passing one raised TypeError, so Open
        # by URL never opened anything (found 2026-12-25).
        self.open_workbench(repository=self._repository_from_url(url))

    def _repository_from_url(self, url: str) -> str:
        import re

        match = re.search(r"github\.com[:/]+([^/]+)/([^/#]+)", url)
        if not match:
            return ""
        return f"{match.group(1)}/{match.group(2).removesuffix('.git')}"

    def manage_accounts(self) -> None:
        host = GitHubAccountsHost(
            parent=self.frame,
            set_status=self._set_status,
            set_status_quiet=lambda text: self._set_status(text),
            message_box=lambda message, caption, style: self._show_message_box(
                message, caption, style
            ),
            run_in_background=lambda fn: self._task_manager.submit(
                "GitHub account check",
                fn,
                on_success=lambda _op, _result: None,
                on_failure=lambda _op, exc: self._announce(str(exc)),
            ),
            call_after=lambda fn, *args, **kwargs: wx.CallAfter(fn, *args, **kwargs),
            app_name=_TITLE,
            submit=lambda name, fn, on_success=None, on_failure=None: self._task_manager.submit(
                name, fn, on_success=on_success, on_failure=on_failure
            ),
        )
        GitHubAccountsFlow(host, on_signed_in=self.open_workbench).manage()

    def _github_provider(self) -> GitHubItemsProvider | None:
        try:
            refuse_in_safe_mode(bool(self._safe_mode))
            require_pygithub()
        except (GitHubItemsError, GitHubDependencyError) as exc:
            self._show_message_box(str(exc), _TITLE)
            return None
        if not load_github_consent_complete():
            if not GitHubConsentDialog(self.frame).show():
                return None
            save_github_consent_complete()
        token = load_github_token()
        try:
            return GitHubItemsProvider(token=token)
        except GitHubItemsError as exc:
            self._show_message_box(str(exc), _TITLE)
            return None

    def open_workbench(self, repository: str = "") -> None:
        provider = self._github_provider()
        if provider is None:
            return
        open_github_workbench(
            self.frame,
            provider,
            repository=repository,
            announce=self._announce,
            guide_product="quill",
            open_document=self.open_document,
            open_file_url=self.open_github_file_url,
            editor_command=self._workbench_editor_command,
            editor_command_available=self._workbench_editor_has,
        )

    def _workbench_editor_has(self, command_id: str) -> bool:
        """Whether this app can do one of the editor commands the Workbench asks for."""
        return command_id in _WORKBENCH_EDITOR_COMMANDS

    def _workbench_editor_command(self, command_id: str) -> bool:
        """Run it, after the Workbench's menu has closed. False when this app has none."""
        name = _WORKBENCH_EDITOR_COMMANDS.get(command_id)
        if name is None:
            return False
        wx.CallAfter(getattr(self, name))
        return True

    def open_document(self, path: Path) -> None:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            self._show_message_box(str(exc), "Open Document")
            return
        self.control.SetValue(text)
        self.control.SetInsertionPoint(0)
        self.path = path
        self._modified = False
        self._set_status(f"Opened {path.name}")

    def open_github_file_url(self, url: str) -> None:
        from quill.core.github.references import GitHubReferenceError, parse_github_reference

        try:
            reference = parse_github_reference(url)
        except GitHubReferenceError as exc:
            self._announce(str(exc))
            return
        if reference.kind != "file" or not reference.path:
            self._announce("That link is not a GitHub file.")
            return

        def worker() -> None:
            provider = self._github_provider()
            if provider is None:
                return
            try:
                text = provider.fetch_repo_file_text(
                    reference.repository, reference.path, reference.ref
                )
            except GitHubItemsError as exc:
                wx.CallAfter(self._announce, str(exc))
                return
            finally:
                provider.close()
            wx.CallAfter(self.control.SetValue, text)
            wx.CallAfter(self.control.SetInsertionPoint, 0)
            wx.CallAfter(self._set_status, f"Opened {reference.path} from GitHub")

        self._task_manager.submit(
            f"Opening {reference.path}",
            worker,
            on_success=lambda _op, _result: None,
            on_failure=lambda _op, exc: self._announce(str(exc)),
        )

    def _ai_control(self) -> wx.TextCtrl:
        return self.control

    def _ai_switch_route(self) -> str:
        return "AI menu, Choose Your AI"


def main() -> int:
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()
    from quill.core.ipc import release_primary_instance, try_claim_primary_instance
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    if not try_claim_primary_instance(slot=_IPC_SLOT):
        return 0
    enable_dpi_awareness()
    app = wx.App()
    frame = QuillGitHubFrame(safe_mode=safe_mode)
    frame.frame.Show()
    frame.frame.Raise()
    try:
        app.MainLoop()
    finally:
        release_primary_instance(slot=_IPC_SLOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
