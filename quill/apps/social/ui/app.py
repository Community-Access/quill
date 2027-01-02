"""QUILL Social desktop shell -- accessible three-pane UI (PRD 9, 10, 29).

Navigation tree | item list | details. Every pane is a named region, focus
moves predictably and is never stolen by a background refresh (PRD 28.3), and
every action is reachable by keyboard, menu, and the command center (PRD 3.2).
Up/Down move between items; Left/Right read the configured fields of the
focused item (PRD 10.1); Enter opens details. State is spoken through the
announcer and mirrored in the status bar so nothing important is hidden.

This is a self-contained shell for the first slice; the production target moves
the engine onto ``quill.ui.app_shell.AppShellFrame`` (PRD 44).
"""

from __future__ import annotations

import threading

import wx

from quill.apps.social import __build__, __title__, __version__, paths
from quill.apps.social import a11y as a11y_mod
from quill.apps.social import keymap as keymap_mod
from quill.apps.social.adapters.registry import adapter_for
from quill.apps.social.capabilities import CapabilityRegistry
from quill.apps.social.db import SocialStore
from quill.apps.social.fields import FieldProfile
from quill.apps.social.model import (
    Account,
    Workspace,
    now_ms,
)
from quill.apps.social.security.credentials import (
    InMemoryCredentialStore,
    WindowsCredentialManagerStore,
)
from quill.apps.social.services import subscriptions as subs_svc
from quill.apps.social.ui.account_dialogs import (
    _BLUESKY_APP_PASSWORDS_URL as _BLUESKY_APP_PASSWORDS_URL,
)
from quill.apps.social.ui.account_dialogs import _NETWORK_GUIDANCE as _NETWORK_GUIDANCE
from quill.apps.social.ui.account_dialogs import _OAUTH_NETWORKS as _OAUTH_NETWORKS
from quill.apps.social.ui.account_dialogs import INSTANCE_PRESETS as INSTANCE_PRESETS
from quill.apps.social.ui.account_dialogs import AddAccountDialog as AddAccountDialog
from quill.apps.social.ui.account_dialogs import PreferencesDialog as PreferencesDialog
from quill.apps.social.ui.ai import SocialAiMixin
from quill.apps.social.ui.announce import Announcer
from quill.apps.social.ui.format_time import _fmt_ms as _fmt_ms
from quill.apps.social.ui.frame_commands import SocialCommandsMixin
from quill.apps.social.ui.frame_feeds import SocialFeedsMixin
from quill.apps.social.ui.frame_menu import SocialMenuMixin
from quill.apps.social.ui.frame_timeline import SocialTimelineMixin
from quill.apps.social.ui.frame_tools import SocialToolsMixin
from quill.apps.social.ui.navigation_tree import NAV_TREE as NAV_TREE
from quill.apps.social.ui.reader_dialogs import AddFeedDialog as AddFeedDialog
from quill.apps.social.ui.reader_dialogs import FindDialog as FindDialog
from quill.apps.social.ui.reader_dialogs import HelpDialog as HelpDialog
from quill.apps.social.ui.reader_dialogs import NewFolderDialog as NewFolderDialog

# Navigation destinations (PRD 9.2). Each is (label, scope_id).
from quill.apps.social.ui.reader_dialogs import TextReportDialog as TextReportDialog
from quill.apps.social.ui.reader_dialogs import _folder_choice_entries as _folder_choice_entries
from quill.apps.social.ui.scribe import SocialScribeMixin
from quill.ui.close_under_modal import bind_close
from quill.ui.dpi import dip_size
from quill.ui.updates.host import ProductUpdateHost


class SocialFrame(
    ProductUpdateHost,
    SocialScribeMixin,
    SocialAiMixin,
    SocialMenuMixin,
    SocialTimelineMixin,
    SocialCommandsMixin,
    SocialFeedsMixin,
    SocialToolsMixin,
    wx.Frame,
):
    def __init__(self) -> None:
        super().__init__(None, title=__title__, size=dip_size(None, 1180, 760))
        self.data_dir = paths.data_dir()
        self._release_app_key = "social"
        from quill.core.data_format_ledger import record_running_build

        record_running_build("social", __version__)
        self.store = SocialStore(paths.db_path())
        self.a11y = a11y_mod.load(self.data_dir)
        self.keymap = keymap_mod.load(self.data_dir)
        self.caps = CapabilityRegistry()
        self.profile = FieldProfile()
        self.credentials = _make_credential_store()
        self.announcer = Announcer(self, verbosity=self.a11y.verbosity)

        self.current_scope = "home:all"
        self.current_scope_label = "Unified Home"
        self.last_search = ""
        self._items: list = []
        self._field_index = 0
        self._closing = False
        self._undo_mark: list[str] = []  # last bulk mark-all-read, for undo
        self._folders_by_parent: dict[str, list] = {}
        self._subs_by_folder: dict[str, list] = {}
        self._find_query = ""  # last Find Text phrase (all networks)
        self._find_direction = "forward"
        self._queue_reader = None  # lazily built listen-to-queue TTS reader
        self._refresh_in_flight = False  # guards overlapping background refreshes
        self._bg_store = None  # worker-thread store connection (lazy)

        self._first_run_seed()
        self._load_caps()
        self._build_menu()
        self._build_ui()
        a11y_mod.apply_to_frame(self, self.a11y)
        self._refresh_from_network(announce=False, local_only=True)
        self._populate_nav()
        self._load_scope(self.current_scope, self.current_scope_label)
        self.CreateStatusBar()
        ready = self._ready_sentence()
        self.announcer.say(ready, "normal")
        wx.CallAfter(self.SetStatusText, f"{ready} Press F1 for help.")  # after the say

        # Local scheduler tier starts after the first usable window. Timer and
        # network work are optional services, not prerequisites for reading it.
        self.scheduler = None
        self._sched_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._on_sched_tick, self._sched_timer)

        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        bind_close(self, self._on_close)  # behind an open modal
        self.Centre()

    def _resolve_adapter(self, account_id: str):
        """Resolve an account's adapter, passing credentials when supported."""
        acct = self.store.get_account(account_id)
        try:
            return adapter_for(acct, self.credentials)
        except TypeError:
            return adapter_for(acct)

    def _on_sched_tick(self, _e) -> None:
        """Publish any due local-tier plans (PRD 18.3, 18.12)."""
        if self._closing:
            return
        scheduler = self._ensure_scheduler()
        try:
            results = scheduler.run_due()
        except Exception:
            results = []
        published = [r for r in results if r.published]
        if published:
            self._refresh_from_network(announce=False)
            self._timeline_changed(show_arrivals=True)  # your own posts: shown at once
            self.announcer.say(f"Scheduler published {len(published)} post(s).", "normal")
        try:
            self._auto_refresh_feeds()
        except Exception:
            pass

    def _ensure_scheduler(self):
        from quill.apps.social.services.scheduler import Scheduler

        scheduler = self.scheduler
        if scheduler is None:
            scheduler = Scheduler(self.store, self._resolve_adapter)
            self.scheduler = scheduler
        return scheduler

    def _start_scheduler(self) -> None:
        self._ensure_scheduler()
        timer = self._sched_timer
        if not timer.IsRunning():
            timer.Start(30_000)

    @staticmethod
    def _report_startup_task_failure(label: str) -> None:
        import logging

        logging.getLogger(__name__).exception(
            "Optional Social startup task failed after the window was ready: %s", label
        )

    def _bg_store_conn(self):
        """A worker-thread store connection over the same DB (WAL, lazy).

        The UI keeps its own connection; the background refresh gets a separate
        one so SQLite is never touched cross-thread. ``busy_timeout`` (set in the
        store) serializes the rare write overlap between the two connections.
        """
        if self._bg_store is None:
            self._bg_store = SocialStore(self.store.path, check_same_thread=False)
        return self._bg_store

    def _auto_refresh_feeds(self) -> None:
        """Kick off a per-feed auto-refresh on a background thread (a11y 3.10.7).

        Network I/O and store writes run off the UI thread against a dedicated
        connection, so a slow feed (or a full-text crawl) never freezes the
        reader. When it finishes, tree counts update and a single polite
        announcement is marshalled back to the UI -- focus is never stolen.
        """
        from quill.apps.social.services import feed_refresh

        if self._closing or self._refresh_in_flight:
            return
        subs = subs_svc.list_subscriptions(self.store)
        if not subs or not feed_refresh.due_subscriptions(subs, now=now_ms()):
            return  # nothing due -- don't spin up a thread
        self._refresh_in_flight = True
        threading.Thread(target=self._auto_refresh_worker, daemon=True).start()

    def _auto_refresh_worker(self) -> None:
        """Background body of :meth:`_auto_refresh_feeds` (own store connection)."""
        from quill.apps.social.services import feed_refresh

        new_total = 0
        try:
            store = self._bg_store_conn()
            subs = subs_svc.list_subscriptions(store)
            new_total = feed_refresh.refresh_due(
                store,
                subs,
                lambda aid: adapter_for(store.get_account(aid), self.credentials),
                now=now_ms(),
            )
        except Exception:  # noqa: BLE001 - a background failure must never crash the app
            pass
        wx.CallAfter(self._auto_refresh_done, new_total)

    def _auto_refresh_done(self, new_total: int) -> None:
        """UI-thread completion: refresh tree counts and announce politely."""
        self._refresh_in_flight = False
        if self._closing:
            return
        # Tree counts always reflect the refresh; only the announcement is gated.
        self._refresh_feed_counts()
        if new_total:
            before = int(getattr(self, "_held", 0))
            self._timeline_changed(say_held=False)
            if self._held > before:  # some are waiting in the list being read
                self.announcer.say(self._held_sentence(), "normal")
            else:
                self.announcer.say(f"{new_total} new article(s).", "normal")

    # -- first run ------------------------------------------------------------

    def _ready_sentence(self) -> str:
        """What launch says (FUX-09): while the demo is the only account, that
        the timeline is a sample on this computer and how to connect a real one.

        The demo is marked where it is met, not only in F1 help, so nobody
        mistakes its posts for their own network.
        """
        accounts = self.store.list_accounts()
        if not accounts or any(a.network != "mock" for a in accounts):
            return "QUILL Social ready."
        if not self.GetTitle().endswith("(demo)"):
            self.SetTitle(f"{self.GetTitle()} (demo)")  # the title says it too
        key = self.keymap.chord_for("add_account")
        how = f"Add Account ({key})" if key else "Add Account, in the File menu,"
        return f"QUILL Social ready. Demo timeline only. {how} connects Mastodon or Bluesky."

    def _first_run_seed(self) -> None:
        """Give a brand-new install a workspace and a local demo account.

        The mock account makes the whole app usable immediately, before any real
        credential is entered (PRD 42), and is clearly labeled as a demo.
        """
        if self.store.list_accounts():
            return
        ws = self.store.put_workspace(Workspace(name="Personal", position=0))
        self.store.put_account(
            Account(
                account_id="acct_mock",
                network="mock",
                handle="@you@mock.social",
                display_name="You (demo)",
                local_alias="Demo timeline",
                workspace_id=ws.workspace_id,
                is_default=True,
            )
        )

    def _load_caps(self) -> None:
        for acct in self.store.list_accounts():
            self.caps.seed_from_network(acct.account_id, acct.network)

    # -- dialogs --------------------------------------------------------------

    def _on_add_account(self, _e) -> None:
        AddAccountDialog(self).run_and_apply(self)

    def _on_preferences(self, _e) -> None:
        PreferencesDialog(self, self.a11y).run_and_apply(self)

    def _on_about(self, _e) -> None:
        # The family's About: the same text, plus Licences and Notices, which
        # opens the THIRD-PARTY-NOTICES.txt the installer puts beside the app.
        from quill.core.app_version import describe_version
        from quill.ui.about_notices import show_about_dialog
        from quill.ui.dialog_contract import show_modal_dialog

        show_about_dialog(
            self,
            app="social",
            app_name="QUILL Social",
            body=f"{__title__} {describe_version(__version__, build=__build__)}\n\n"
            "Accessibility-first social workspace for Mastodon and Bluesky.\n"
            "Every conversation within reach.",
            announce=self.announcer.say,
            show_modal=show_modal_dialog,
        )

    def _on_close(self, _e) -> None:
        # Persist the current reading spot before teardown sets _closing.
        try:
            self._save_reading_position()
        except Exception:
            pass
        self._closing = True
        try:
            if getattr(self, "_sched_timer", None):
                self._sched_timer.Stop()
        except Exception:
            pass
        try:
            if getattr(self, "_queue_reader", None) is not None:
                self._queue_reader.stop()
        except Exception:
            pass
        try:
            a11y_mod.save(self.data_dir, self.a11y)
            keymap_mod.save(self.data_dir, self.keymap)
            if self._bg_store is not None:
                self._bg_store.close()
            self.store.close()
        except Exception:
            pass
        self._shutdown_release_tasks()
        self.Destroy()


# -- small dialogs ------------------------------------------------------------


def _make_credential_store():
    """Prefer the OS credential vault; fall back to an in-memory store (PRD 31.1).

    Secrets never touch the database -- only an opaque reference is persisted.
    """
    try:
        if WindowsCredentialManagerStore.available():
            return WindowsCredentialManagerStore()
    except Exception:
        pass
    return InMemoryCredentialStore()


def run() -> int:

    from quill.stability.logging_config import configure_logging

    listener = configure_logging(paths.data_dir() / "logs")
    try:
        return _run_window()
    finally:
        listener.stop()


def _run_window() -> int:
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    from quill.apps.social.surface_help import purpose_for_title
    from quill.ui import app_context_help

    # Keep F1 on the main frame bound to the existing keyboard guide.
    app_context_help.activate(purpose_for_title)
    frame = SocialFrame()
    from quill.ui.family_backup_commands import hold_running_marker

    frame._running_marker = hold_running_marker("social")
    frame.Show()
    from quill.ui.startup_launch import defer_ssl_trust_setup

    defer_ssl_trust_setup(wx)
    from quill.ui.startup_launch import defer_product_startup_tasks, ensure_ssl_trust

    def refresh_after_tls() -> None:
        ensure_ssl_trust()
        frame._refresh_from_network(announce=False)

    defer_product_startup_tasks(
        "social",
        wx,
        (
            ("local scheduler", frame._start_scheduler),
            ("live timeline refresh", refresh_after_tls),
        ),
        on_failure=frame._report_startup_task_failure,
    )
    app.MainLoop()
    return 0
