"""QuillVille: the front door to every QUILL app.

One window that knows every app in the family -- whether it is on this
computer, whether it is running, whether a newer version is out -- and can
install, open, update, repair or remove it. The design of record is
``docs/Product Requirement Documents and Specifications/quillville-hub.md``.

Everything that is not a window is in :mod:`quill.core.quillville` (wx-free,
strict-typed). The window is this frame and its mixins:

* :mod:`quill.apps.quillville_view` -- the Apps and What's New pages, the
  search, the list's keys and where focus lands when the window opens;
* :mod:`quill.apps.quillville_status` -- the status bar (F6), Read Status Bar
  and View > Status Bar;
* :mod:`quill.apps.quillville_messages` -- the Notifications page and the
  family's messages;
* :mod:`quill.apps.quillville_refresh` -- the catalogue, the computer and the
  releases, loaded at once and refreshed in the background;
* :mod:`quill.apps.quillville_actions` -- open, install, update, repair,
  uninstall and Update All, on the task manager;
* :mod:`quill.apps.quillville_tools` -- the family tools and the options;
* :mod:`quill.apps.quillville_removal` -- Tools > Emergency Removal;
* :mod:`quill.apps.quillville_menus` -- the menu bar, context menu and tray menu;
* :mod:`quill.apps.quillville_app_commands` -- Install as..., one app's release
  channel, its folder and its download link;
* :mod:`quill.apps.quillville_welcome` -- the welcome shown once, and again
  from Help.

Bootstrap mirrors the other family apps: single-instance through
:mod:`quill.core.ipc` on the ``quillville`` slot, an
:class:`~quill.ui.app_shell.AppShellFrame` host, per-monitor DPI awareness
before the ``wx.App``. In Safe Mode it goes online for nothing.
"""

from __future__ import annotations

import os
import sys
from typing import Any

import wx
import wx.adv

from quill.apps.quillville_actions import QuillVilleActionsMixin
from quill.apps.quillville_app_commands import QuillVilleAppCommandsMixin
from quill.apps.quillville_handoff import QuillVilleHandoffMixin
from quill.apps.quillville_menus import build_menu_bar, build_tray_menu
from quill.apps.quillville_messages import QuillVilleMessagesMixin
from quill.apps.quillville_model import Filter, QuillVilleServices
from quill.apps.quillville_news_clear import QuillVilleNewsClearMixin
from quill.apps.quillville_progress import QuillVilleProgressMixin
from quill.apps.quillville_refresh import QuillVilleRefreshMixin
from quill.apps.quillville_removal import QuillVilleRemovalMixin
from quill.apps.quillville_status import QuillVilleStatusMixin
from quill.apps.quillville_tools import QuillVilleToolsMixin
from quill.apps.quillville_view import QuillVilleViewMixin
from quill.apps.quillville_welcome import QuillVilleWelcomeMixin
from quill.core.support_message import SUPPORT_EMAIL
from quill.ui.app_shell import AppShellFrame
from quill.ui.dpi import dip_size

_TITLE = "QuillVille"
_VERSION = "1.1.1"
_BUILD = 3  # this version's build (docs/release/RELEASE.md, "Build numbers")
_REPO = "Community-Access/quill"
_IPC_SLOT = "quillville"
_DOC_REPO = "quill-quillville"

#: External tools this app needs staged beside the runtime: none. QuillVille
#: downloads and runs other apps' installers; it plays, records and converts
#: nothing itself (standalone/runtime/app-profiles.json says the same).
REQUIRED_COMPONENTS: tuple[str, ...] = ()
OPTIONAL_COMPONENTS: tuple[str, ...] = ()


class QuillVilleFrame(
    AppShellFrame,
    QuillVilleViewMixin,
    QuillVilleStatusMixin,
    QuillVilleRefreshMixin,
    QuillVilleActionsMixin,
    QuillVilleProgressMixin,
    QuillVilleAppCommandsMixin,
    QuillVilleToolsMixin,
    QuillVilleRemovalMixin,
    QuillVilleMessagesMixin,
    QuillVilleNewsClearMixin,
    QuillVilleWelcomeMixin,
    QuillVilleHandoffMixin,
):
    """The family's own app: every QUILL app, its state, and what to do with it."""

    def __init__(
        self, *, safe_mode: bool = False, services: QuillVilleServices | None = None
    ) -> None:
        self._init_app_shell(
            _TITLE, safe_mode=safe_mode, size=dip_size(None, 820, 600), app_id="quillville"
        )
        from quill.core.quillville.settings import load_settings

        self._services = services if services is not None else QuillVilleServices.real()
        self._settings = load_settings(self._services.data_dir)
        self._filter: Filter = "all"
        self._rows = []
        self._shown = []
        self._locals: dict[str, Any] = {}
        self._payload: list[object] | None = None
        self._releases_checked = False
        self._check_problem = ""
        self._working: dict[str, str] = {}
        self._new_keys: frozenset[str] = frozenset()
        self._announced_updates: set[tuple[str, str]] = set()
        self._refreshing = False
        self._update_all_running = False
        self._said_for_query = ""
        self._best_match = None
        self._search_timer = None
        self._pending_installs: list[str] = []
        self._option_item_ids: dict[str, Any] = {}
        self._apply_app_keymap("quillville")
        # F1: QuillVille's authored purposes lead every answer
        # (GATE-QUILLVILLE-HELP); the shell activated the generic resolver.
        from quill.core.quillville import surface_help
        from quill.ui import app_context_help

        app_context_help.activate(surface_help.purpose_for_title)
        self._tray_available = self._tray_works()
        self._build_menu_bar()
        self._build_main_panel()
        self._init_messages()
        self._load_initial()
        self.sync_option_checks()  # Portable follows the edition just read
        if self._tray_available:
            self._ensure_tray_icon(self._build_tray_menu, tooltip=f"{_TITLE} - Ready")
            self._update_tray_name()
        self.frame.Bind(wx.EVT_CLOSE, self._on_close)
        self.frame.Bind(wx.EVT_ACTIVATE, self._on_activate)
        # A third handler on the same event (each Skips): focus on the first
        # control whenever the window is activated with focus nowhere inside.
        self.frame.Bind(wx.EVT_ACTIVATE, self._on_view_activate)
        self._start_ipc_poll()
        self._start_check_timer()
        if safe_mode:
            self._check_problem = "Safe Mode: not checked"
            self._refresh_status_cells()
            wx.CallLater(
                1500,
                self._say_once,
                "Safe Mode: QuillVille does not go online or check for updates.",
            )
        else:
            wx.CallAfter(self._background_check)
            # An installer that had to close the last QuillVille: what it did.
            wx.CallAfter(self._report_handed_off_installs)
            from quill.platform.windows import launch_heal, quillville_startup

            launch_heal.heal_in_background(
                self._task_manager, quillville_startup.heal_launch_at_startup
            )

    @staticmethod
    def _tray_works() -> bool:
        if sys.platform == "darwin":
            return False
        try:
            return bool(wx.adv.TaskBarIcon.IsAvailable())
        except Exception:  # noqa: BLE001 - assume the usual Windows desktop
            return True

    def _say_once(self, sentence: str) -> None:
        self._announce(sentence)

    # -- menus ---------------------------------------------------------------------- #

    def _build_menu_bar(self) -> None:
        from quill.core.app_version import installed_version

        build_menu_bar(self, title=_TITLE, version=installed_version(_VERSION, build=_BUILD))

    def _build_tray_menu(self, menu: wx.Menu) -> None:
        build_tray_menu(self, menu)

    def cmd_to_tray(self) -> None:
        """File > Minimize to Tray (and back)."""
        if not self._tray_available:
            self._announce("Windows has no notification area for QuillVille.")
            return
        self.toggle_window_to_tray()

    # -- help, about, updates ------------------------------------------------------- #

    def open_user_guide(self) -> None:
        self.open_app_document(
            self._doc_candidates(_DOC_REPO, "userguide"),
            title="QuillVille User Guide",
            cache_name="app-docs",
        )

    def _show_about(self) -> None:
        from quill.core.app_version import describe_version
        from quill.ui.about_notices import show_app_about

        show_app_about(
            self,
            f"{_TITLE} {describe_version(_VERSION, build=_BUILD)}\n\n"
            "The front door to every QUILL app: find one by saying what you want to do, "
            "install it, open it, keep it up to date, and back up the whole family's "
            "settings. It only runs what the family published and signed."
            "\n\nFree, and part of the QuillVille family."
            f"\n\nSupport: {SUPPORT_EMAIL}",
            app="quillville",
            app_name=_TITLE,
        )

    def check_for_updates(self) -> None:
        """Help > Check for Updates: QuillVille itself, as every app does.

        The installer's recorded version, not the runtime's constant, and an
        installer or a portable zip (``match_edition=False``), as QUILL
        Transcribe does."""
        from quill.ui.updates.shell import installed_app_version

        self.check_for_app_updates(
            repo_slug=_REPO,
            current_version=installed_app_version("quillville"),
            app_key="quillville",
            match_edition=False,
        )

    # -- a second launch -------------------------------------------------------------- #

    def _start_ipc_poll(self) -> None:
        timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, self._on_ipc_timer, timer)
        timer.Start(800)
        self._ipc_timer = timer

    def _on_ipc_timer(self, _event: object) -> None:
        from quill.core.ipc import drain_open_requests

        if drain_open_requests(slot=_IPC_SLOT):
            self._restore_from_tray()
            # Reopened by an installer's watcher while this copy was opened by hand.
            self._report_handed_off_installs()

    # -- closing ------------------------------------------------------------------------ #

    def _keeps_running_in_tray(self) -> bool:
        """Closing the window keeps QuillVille in the tray while it checks in the background."""
        return bool(
            self._tray_available and self._settings.check_automatically and not self._safe_mode
        )

    def _on_close(self, event: wx.CloseEvent) -> None:
        if not event.CanVeto():  # Windows is signing out: no questions
            self._shut_down()
            event.Skip()
            return
        if not self._exit_requested and self._keeps_running_in_tray():
            event.Veto()
            self.frame.Hide()
            self._announce(
                f"{_TITLE} is still running in the notification area, to check for "
                "updates. File, Exit closes it."
            )
            return
        self._exit_requested = False
        self._shut_down()
        event.Skip()

    def _shut_down(self) -> None:
        for name in ("_ipc_timer", "_check_timer"):
            timer = getattr(self, name, None)
            if timer is not None:
                timer.Stop()
        search_timer = getattr(self, "_search_timer", None)
        if search_timer is not None:
            search_timer.Stop()
        self._remove_tray_icon()


def main() -> int:
    """Start QuillVille, or bring the one already running to the front."""
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()  # Windows certificate trust before anything can go online
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()  # queued Data Folder move, before any data read
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    from quill.core.ipc import (
        enqueue_open_request,
        release_primary_instance,
        try_claim_primary_instance,
    )

    if not try_claim_primary_instance(slot=_IPC_SLOT):
        enqueue_open_request(None, slot=_IPC_SLOT)
        return 0

    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    log_listener = configure_logging(app_data_dir() / "logs")
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    frame = QuillVilleFrame(safe_mode=safe_mode)
    frame._log_listener = log_listener
    if frame._tray_available and "--tray" in sys.argv and "--window" not in sys.argv:
        frame.frame.Hide()
    else:
        # Shown, in front and focused exactly as a restore from the tray is:
        # Raise alone is refused when the launcher (a shortcut, a console)
        # still holds the foreground, and the window then opened behind it
        # with focus nowhere. The app list, once Windows has activated it.
        from quill.ui.tray_restore import restore_window

        restore_window(frame.frame, frame._focus_initial_control)
        # The welcome, the first time only (qv.md 1a), over the list it leads to.
        wx.CallAfter(frame.maybe_show_welcome)
    try:
        app.MainLoop()
    finally:
        release_primary_instance(slot=_IPC_SLOT)
        log_listener.stop()
    return 0


__all__ = ["QuillVilleFrame", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
