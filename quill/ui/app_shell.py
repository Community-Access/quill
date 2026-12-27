"""Shared shell for standalone companion apps (Quill Radio, Quill Cast, ...).

Each companion app is a small top-level ``wx.Frame`` that runs on its own,
outside ``MainFrame``, but reuses the exact same feature mixins QUILL itself
uses (``RadioMixin``, ``PodcastsMixin``, ...) instead of reimplementing menu
or tray logic. Those mixins only ever touch a small, fixed set of attributes
on their host (``self.frame``, ``self._wx``, ``self._safe_mode``,
``self._task_manager``, ``self._announce``, ``self._show_message_box``,
``self._set_status``, ``self.settings``, ``self.commands``,
``self._binding_for``, ``self._refresh_statusbar``) -- this class supplies
that same protocol, so ``class RadioAppFrame(AppShellFrame, RadioMixin)``
gets the whole feature (menus, commands, tray submenu, recording, favorites)
for free. See docs/planning/apps.md for the design rationale.
"""

from __future__ import annotations

import contextlib
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import wx
import wx.adv

from quill.core.a11y_regions import RegionTracker
from quill.core.commands import CommandRegistry
from quill.core.features import FeatureManager
from quill.core.keymap import DEFAULT_KEYMAP, load_keymap
from quill.core.keymap_query import split_chord_segments
from quill.core.safety.feature_lock import load_feature_locks
from quill.core.settings import load_settings
from quill.platform.announce_engine import AnnouncementEngine
from quill.stability.task_manager import TaskManager
from quill.ui import modal_stack, startup_launch
from quill.ui.activity_window import ActivityMixin
from quill.ui.announce_commands import AnnounceCommandsMixin
from quill.ui.announce_shim import build_announcement
from quill.ui.app_availability import CommandAvailabilityMixin
from quill.ui.app_shell_components import ComponentDownloadsMixin
from quill.ui.app_shell_startup import AppShellStartupMixin
from quill.ui.app_shell_startup import init_app_sound as init_app_sound
from quill.ui.dialog_contract import (
    focus_primary_control,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size
from quill.ui.keybinding_parse import KeybindingParseMixin
from quill.ui.menu_lifetime import MenuLifetimeMixin
from quill.ui.presentation_status import invalidate_shell_status, owner_status_text
from quill.ui.show_hide_key_picker import ShowHideKeyMixin


class AppShellFrame(
    AppShellStartupMixin,
    ActivityMixin,
    AnnounceCommandsMixin,
    ComponentDownloadsMixin,
    KeybindingParseMixin,
    CommandAvailabilityMixin,
    ShowHideKeyMixin,
    MenuLifetimeMixin,  # each bar build one ID generation; IDs freed with the frame
):
    """Mixin: implements the MainFrame host protocol for standalone apps.

    Inheriting :class:`KeybindingParseMixin` gives the companion app frames the
    same three pure keybinding parsers ``MainFrame`` uses, so the shared
    ``GlobalHotkeysMixin`` and ``KeymapEditorMixin`` resolve them via the MRO
    without a second copy.
    """

    def _keymap_listed_entries(self) -> list[tuple[str, str]]:
        """The Keyboard Shortcuts rows: this app's commands, not the editor's.

        QUILL's Quick Nav letters are listed only where there is a document to
        navigate. The editor showed fourteen "QUILL Quick Nav" rows on H, A,
        L... in Quill Radio, keys that do nothing there (2026-09-25). Display
        only: conflict naming and diagnostics still know the ids.
        """
        return [
            (title, command_id)
            for title, command_id in self._keymap_editor_entries()
            if not command_id.startswith("quill.quick_nav.")
        ]

    def _init_app_shell(
        self,
        title: str,
        *,
        safe_mode: bool = False,
        size: tuple[int, int] | wx.Size | None = None,
        app_id: str = "",
    ) -> None:
        self._wx = wx
        self._safe_mode = safe_mode
        startup_launch.defer_ssl_trust_setup(wx)
        if size is None:
            size = dip_size(None, 480, 360)
        self.frame = wx.Frame(None, title=title, size=size)
        # Maximized on a fresh machine, and the way you left it on one you have
        # used. *size* stops being "the window" and becomes the fallback for a
        # user who has un-maximized but never resized. An app that passes no
        # app_id keeps the old fixed-size behaviour, so this cannot change a
        # surface nobody has opted in.
        if app_id:
            from quill.core.data_format_ledger import record_running_build
            from quill.ui.window_state import apply_window_geometry

            record_running_build(app_id, "")
            apply_window_geometry(self.frame, app_id, default_size=size)
            self._startup_app_id = app_id
            self._defer_startup_tasks((("launch maintenance", self._note_launch_for_maintenance),))
            from quill.ui.updates.started import confirm_for_shell

            wx.CallAfter(confirm_for_shell, self, app_id)
        # F1 context help, on every shell app from day one: install the wx
        # help provider (SetHelpText stores nothing without one) and register
        # the shared handler the dialog contract binds onto every window it
        # shows; the main frame binds F1 directly since no show path wraps it.
        # An app with an authored purpose catalogue (Quill Radio) re-activates
        # with its own resolver afterwards -- last registration wins.
        from quill.ui import app_context_help

        app_context_help.activate()
        app_context_help.install(self.frame, wx=wx)
        self._app_icon = self._load_app_icon()
        if self._app_icon is not None:
            self.frame.SetIcon(self._app_icon)
        self.frame.CreateStatusBar()
        self.settings = load_settings()
        self.keymap = dict(DEFAULT_KEYMAP) if safe_mode else load_keymap()
        self.commands = CommandRegistry()
        # 11.2: see CommandAvailabilityMixin.
        self.commands.set_availability_probe(self._command_unavailable_reason)
        self._task_manager = TaskManager()
        self._region_tracker = RegionTracker()
        # Same unlock store and kill-switch cache MainFrame consults, so a
        # feature unlocked in QUILL (Help > Redeem Unlock Code...) is unlocked
        # in the companion apps too, and a safety advisory locks it everywhere.
        self.features = FeatureManager.load(persistent=not safe_mode)
        self._feature_locks = load_feature_locks()
        self._init_menu_lifetime()  # _menu_id_refs, released when the frame is destroyed
        self._announcement_engine = AnnouncementEngine(self.settings.announcement_backend)
        # #1283: the standalone apps braille their announcements too -- the bug
        # was reported against Quill Radio, which lives on this shell.
        self._announcement_engine.set_braille_enabled(
            bool(getattr(self.settings, "announcement_braille", True))
        )
        # The two accessibility commands every shell is supposed to carry.
        # register_announcement_commands() shipped with no caller, so for six
        # companion apps "Repeat Last Announcement" and the Self-Test existed
        # only as dead code -- exactly the "is any of this reaching me?"
        # answer a screen-reader user needs when something goes quiet. Both
        # use try_register, so an app that registers its own copy still wins.
        self.register_announcement_commands()
        # Activity and Repeat Last Result (qc.md F-10): the same two keys,
        # F9 and Shift+F9, in every app on this shell.
        self._register_activity_commands()
        # qc.md F-01: a failed settings or history write is said once, with
        # Retry and Open Folder in Activity, instead of crashing or vanishing.
        from quill.ui.persistence_reporting import install as _report_writes

        self._stop_write_reports = _report_writes(self)
        # Earcons need a loaded sound pack, but loading it is optional work.
        # Queue it behind readiness so a sound-pack or device problem cannot
        # hold the first named, focusable window hostage. Safe Mode stays silent.
        if not safe_mode:
            # Where this app's own sounds play (ui/app_sounds): its own choice,
            # by its app id, for every companion app at once.
            self._app_sounds_id, self._app_sounds_name = app_id, title
            self._defer_startup_tasks((("application sounds", self._start_app_sounds),))
        self._tray_icon: wx.adv.TaskBarIcon | None = None
        self._status_message = ""
        # Set by an explicit menu/tray "Exit" so the app's close handler quits for
        # real instead of honoring minimize-on-close -- otherwise Exit is swallowed
        # straight back into the tray and the app can never be closed (#1193).
        self._exit_requested = False
        # Guards against a second close (e.g. a rapid second Alt+F4) stacking a
        # second confirm dialog on top of the first -- see handle_app_close.
        self._closing_in_progress = False

    # -- MainFrame-mixin host protocol ---------------------------------------

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        """Announce on every channel this app can reach (#1299).

        One change here gives all six companion apps braille, earcons,
        notification recording and the transcript at once -- Quill Radio,
        Cast, Audio Studio, Converter, Weather and Podcasts all share this
        shell, and every injected surface (Command Palette, Table Studio,
        Reveal Codes) reaches it through the same _announce_fn.

        ``sound`` names a :class:`~quill.core.sound_events.SoundEvent` to lead
        with. It defaults to "" because most announcements are prose, but the
        sound channel is useless without it: the companion-app cue ids shipped
        in the catalogue while every announcement here was built with an empty
        event, so ``SoundSink`` returned early and the apps were silent. A cue
        also arrives *before* the words, which is what makes it a confirmation
        rather than an echo.
        """
        message = owner_status_text(self, message)
        self._status_message = message
        self._set_status(message)
        self._speak_announcement(message, force=force, sound=sound)

    def _speak_announcement(self, message: str, *, force: bool = False, sound: str = "") -> None:
        service = self._announce_service()
        message = owner_status_text(self, message)
        if service is None:
            self._announcement_engine.announce(message, force_speech=force)
            return
        service.announce(build_announcement(message, force=force, sound_event=sound))

    def register_announcement_commands(self) -> None:
        """Repeat Last Announcement and the Self-Test, in every app (#1304, #1305).

        Registered on the shell rather than per app so a companion app
        cannot ship without the two commands that answer "what did it
        just say?" and "is any of this reaching me?"
        """
        self.commands.try_register(
            "app.repeat_last_announcement",
            "Repeat Last Announcement",
            self.repeat_last_announcement,
            feature_id="core.accessibility",
        )
        self.commands.try_register(
            "app.announcement_self_test",
            "Announcement Self-Test...",
            self.run_announcement_self_test,
            feature_id="core.accessibility",
        )

    def _announce_service(self):
        """The announcement service for this app, built on first use."""
        service = getattr(self, "_announcement_service", None)
        if service is None:
            from quill.ui.announce_wiring import build_announcement_service

            service = build_announcement_service(self)
            self._announcement_service = service
            subscribe = getattr(service, "subscribe_presentation_change", None)
            if callable(subscribe):
                subscribe(lambda: invalidate_shell_status(self))
        return service

    def _set_status(self, message: str) -> None:
        # A held update's one line stays after whatever the app writes, until
        # the offer opens (FUX-15, quill/ui/updates/quiet.py).
        message = owner_status_text(self, message)
        self._status_base = message
        note = owner_status_text(self, getattr(self, "_maintenance_note", ""))
        bar = self.frame.GetStatusBar()
        if bar is not None:
            bar.SetStatusText(f"{message}  {note}".strip() if note else message)

    def _show_message_box(
        self, message: str, caption: str, style: int | None = None, parent: object = None
    ) -> int:
        if style is None:  # plain OK box like wx.MessageBox; None used to crash
            style = wx.OK | wx.ICON_INFORMATION
        self._region_tracker.enter(caption)
        try:
            return wx.MessageBox(  # MSGBOX-OK: app_shell's own implementation
                message, caption, style, self._dialog_parent(parent)
            )
        finally:
            self._region_tracker.exit(caption)

    def _dialog_parent(self, parent: object = None) -> object:
        """The modal on top, else the frame. Dialogs, not just message boxes:
        a file picker opened from a dialog has the same focus problem."""
        return modal_stack.stack_of(self).parent_for(parent, fallback=self.frame)

    def _binding_for(self, command_id: str) -> str | None:
        binding = self.keymap.get(command_id)
        if binding is None:
            return DEFAULT_KEYMAP.get(command_id)
        cleaned = binding.strip()
        return cleaned or None

    def _refresh_statusbar(self) -> None:
        """Subclasses override to compose their app's own status text."""

    def _load_app_icon(self) -> object | None:
        """The frozen exe's own embedded icon (PyInstaller stamps it into
        QuillRadio.exe / QUILLCast.exe), used for the title bar, Alt+Tab,
        and the tray. None in a dev run or off Windows -- callers fall back
        to the stock art."""
        if not getattr(sys, "frozen", False) or not sys.platform.startswith("win"):
            return None
        try:
            icon = wx.Icon(wx.IconLocation(sys.executable, 0))
            return icon if icon.IsOk() else None
        except Exception:  # noqa: BLE001 - a bad icon must never block startup
            return None

    def _apply_app_keymap(self, app_id: str) -> None:
        """Merge this app's own menu accelerators in as defaults (in memory).

        App keys, not editor keys: Ctrl+B is Browse Stations in Quill Radio and
        Bold in QUILL. The rule is pure: ``core.app_keymap_overrides``."""
        from quill.core.app_keymaps import app_keymap_overrides
        from quill.core.keymap import saved_clears

        self._app_keymap_id = app_id  # who is asking, for Dictate Here (D-16)
        cleared = frozenset() if getattr(self, "_safe_mode", False) else saved_clears()  # #4362
        self.keymap.update(app_keymap_overrides(app_id, self.keymap, cleared=cleared))

    def _menu_label(self, title: str, command_id: str) -> str:
        binding = self._binding_for(command_id)
        # A two-step chord stays off the label (wx misparses it, #612); Ctrl+, is one step.
        if not binding or len(split_chord_segments(binding)) > 1:
            return title
        return f"{title}\t{binding}"

    # -- keymap editing support (Help > Keyboard Shortcuts...) ----------------
    #
    # The Keyboard Shortcuts editor (KeymapEditorMixin) and keymap import/reset
    # call these three the same way MainFrame's KeymapIoMixin does. The apps
    # bake accelerators into their menu-item labels via _menu_label (they use no
    # AcceleratorTable for menus), so re-applying a keymap edit is a menu-bar
    # rebuild plus a global-hotkey reload -- there is nothing else to refresh.

    def _set_keyboard_pack(self, pack_name: str) -> None:
        from quill.core.settings import save_settings

        self.settings.keyboard_pack = pack_name
        save_settings(self.settings)

    def _mark_keyboard_pack_custom(self) -> None:
        from quill.core.keymap import KEYBOARD_PACK_CUSTOM

        if self.settings.keyboard_pack == KEYBOARD_PACK_CUSTOM:
            return
        self._set_keyboard_pack(KEYBOARD_PACK_CUSTOM)

    def _reload_shortcuts_from_keymap(self) -> None:
        """Live-reapply a keymap change: rebuild the menu bar so the baked-in
        accelerator labels refresh, re-sync the app's dynamic status, then
        re-register the system-wide hotkeys. ``_build_menu_bar`` replaces the
        menu bar cleanly (wx deletes the old one) so nothing is duplicated."""
        build = getattr(self, "_build_menu_bar", None)
        if callable(build):
            build()
        refresh = getattr(self, "_refresh_statusbar", None)
        if callable(refresh):
            refresh()
        if hasattr(self, "_reload_global_hotkeys"):
            self._reload_global_hotkeys()

    def _show_modal_dialog(
        self, dialog: object, label: str, *, restore_editor_focus: bool = True
    ) -> int:
        del restore_editor_focus  # no editor in a companion app
        dialog_cls = getattr(self._wx, "Dialog", None)
        if dialog_cls is not None and type(dialog) is dialog_cls:
            focus_primary_control(dialog)
        stack = modal_stack.stack_of(self)
        stack.push(dialog)
        try:
            return show_modal_dialog(
                dialog,
                label,
                enter_region=self._region_tracker.enter,
                exit_region=self._region_tracker.exit,
            )
        finally:
            stack.pop(dialog)

    # -- system tray (mirrors MainFrame._ensure_tray_icon) -------------------

    def _ensure_tray_icon(self, build_menu: Callable[[wx.Menu], None], *, tooltip: str) -> None:
        if self._tray_icon is not None:
            return
        # Same limitation MainFrame documents: wx.adv.TaskBarIcon produces a
        # Dock tile on macOS, not a menu-bar extra, so there is no notification
        # -area tray to add there. Skip quietly rather than misrepresent it.
        if sys.platform == "darwin":
            return
        taskbar_icon = wx.adv.TaskBarIcon()
        icon = self._app_icon or wx.ArtProvider.GetIcon(wx.ART_INFORMATION, wx.ART_OTHER, (16, 16))
        taskbar_icon.SetIcon(icon, tooltip)
        # One click restores (2026-12-01: only a double click did).
        taskbar_icon.Bind(wx.adv.EVT_TASKBAR_LEFT_UP, lambda _e: self._on_tray_left_click())
        taskbar_icon.Bind(wx.adv.EVT_TASKBAR_LEFT_DCLICK, lambda _e: self._on_tray_left_click())
        taskbar_icon.Bind(
            wx.adv.EVT_TASKBAR_RIGHT_UP, lambda _e: self._on_tray_right_click(build_menu)
        )
        self._tray_icon = taskbar_icon

    def _exit_application(self) -> None:
        """Quit for real from an explicit menu/tray "Exit".

        Flags the request so the app's EVT_CLOSE handler bypasses
        minimize-on-close (and the accidental-Alt+F4 confirm) -- a deliberate
        Exit must never bounce back into the tray (#1193). Restores the window
        first so any shutdown UI is visible rather than stuck behind the tray.
        """
        self._exit_requested = True
        if self._tray_icon is not None:
            self._restore_from_tray()
        self.frame.Close()

    def handle_app_close(
        self,
        event: object,
        *,
        close_action: str,
        protected: bool,
        confirm: Callable[[], str | None],
        shutdown: Callable[[], bool | None],
    ) -> None:
        """Shared EVT_CLOSE flow for the standalone companion apps (Radio, Cast,
        Studio), so all three share one close path instead of three copies.

        ``close_action`` is the persisted "ask" / "exit" / "minimize" preference;
        ``protected`` says whether there is work worth confirming before losing
        (live playback, a recording, a running background job); ``confirm`` shows
        the app's own confirm dialog and returns "exit", "minimize", or ``None``
        (cancel / keep open); ``shutdown`` runs the app's teardown just before
        the window closes. A teardown may return False to defer a vetoable
        close while background writes finish; it must re-close the frame when ready.

        Crucially, ``confirm`` is NEVER called from inside this handler. Showing a
        modal from within an EVT_CLOSE handler is unreliable on wxMSW: notably
        with a screen reader's low-level keyboard hook active, ShowModal can
        return without ever displaying, so the close is silently vetoed and the
        keystroke appears to do nothing (the Quill Radio "Alt+F4 does nothing
        while a station plays" bug). When a confirm is needed we veto and run it
        deferred via CallAfter, then act on the result in ``_run_close_confirm``.
        """
        if not event.CanVeto():
            # An OS log-off / shutdown (or a forced close) cannot be vetoed.
            # Honour it directly: run teardown -- recorder cleanup, resume-marker
            # clear -- then Skip so the window actually closes. Vetoing to
            # minimize or to defer a confirm would be ignored by the OS AND skip
            # shutdown, stranding a stale resume marker and leaking the recorder.
            shutdown()
            self._release_app_hotkeys()
            event.Skip()
            return
        if getattr(self, "_closing_in_progress", False):
            event.Veto()
            return
        if getattr(self, "_exit_requested", False):
            self._exit_requested = False  # a deliberate Exit bypasses minimize + confirm
            action = "exit"
        else:
            action = close_action
        if action == "ask":
            if not protected:
                action = "exit"  # nothing to protect -> close like a normal window
            else:
                self._closing_in_progress = True
                event.Veto()
                self._wx.CallAfter(self._run_close_confirm, confirm)
                return
        if action == "minimize":
            event.Veto()
            self._send_to_tray()
            return
        if shutdown() is False:
            event.Veto()
            return
        self._release_app_hotkeys()  # media and Show/Hide keys (#3585)
        event.Skip()

    def _run_close_confirm(self, confirm: Callable[[], str | None]) -> None:
        """Deferred half of :meth:`handle_app_close`: show the confirm dialog
        OUTSIDE the close handler and act on the choice. Cancel keeps the window
        open; Minimize tucks it to the tray; Exit re-enters the close path
        deliberately (``_exit_requested`` + ``frame.Close()``) so the shared
        shutdown + Skip run there. The guard set when this was scheduled clears
        once the dialog is done -- even if it raises -- so a crash can't wedge the
        app permanently closed."""
        try:
            decision = confirm()
        finally:
            self._closing_in_progress = False
        if decision is None:
            return
        if decision == "minimize":
            self._send_to_tray()
            return
        self._exit_requested = True
        self.frame.Close()

    def _remove_tray_icon(self) -> None:
        """Take the icon out of the notification area, and let go of it.

        Both calls are guarded and the reference is dropped either way (#1465).
        ``RemoveIcon`` is the one that matters -- it is the NIM_DELETE that makes
        the icon actually disappear -- so a failure in ``Destroy`` must not stop
        it having happened, and neither may stop the app from closing. An icon
        left behind is the failure a user sees; an exception on the way out is
        one they cannot act on.
        """
        icon = self._tray_icon
        if icon is None:
            return
        self._tray_icon = None
        try:
            icon.RemoveIcon()
        except Exception:  # noqa: BLE001 - shutdown must never block exit
            pass
        try:
            icon.Destroy()
        except Exception:  # noqa: BLE001 - shutdown must never block exit
            pass

    def _restore_from_tray(self) -> None:
        from quill.ui.tray_restore import restore_window

        restore_window(self.frame, getattr(self, "_focus_initial_control", None))

    def _on_tray_left_click(self) -> None:
        wx.CallAfter(self._restore_from_tray)  # after the shell's notification returns

    def _on_tray_right_click(self, build_menu: Callable[[wx.Menu], None]) -> None:
        """The tray menu: Show, whatever the app adds, and Exit.

        Two things here are not style (#1465, "the systray icon does not exit
        the app").

        **Exit runs after the menu has gone, not inside it.** A tray menu
        command is dispatched from inside ``TaskBarIcon.PopupMenu``, so calling
        it directly meant the close path ran while that modal loop was still on
        the stack -- and the close path's last act is to destroy the
        ``TaskBarIcon`` whose menu is still open. Destroying a window from
        inside its own event loop is how the NIM_DELETE goes missing: the
        process ends and the icon stays in the notification area until
        something makes Windows re-poll it. ``CallAfter`` lets the menu close
        first, which is the same reason ``handle_app_close`` defers its confirm
        dialog rather than showing one from inside EVT_CLOSE.

        **Both rows carry the access key they are named after.** Windows
        first-letter matching in a popup depends on what the app inserted in
        between; an explicit mnemonic does not. The reporter pressed E for Exit,
        which is now the letter Exit claims.
        """
        if self._tray_icon is None:
            return
        title = self.frame.GetTitle()
        menu = wx.Menu()
        try:
            show_id, exit_id = wx.NewIdRef(), wx.NewIdRef()
            menu.Append(show_id, f"&Show {title}")
            menu.Bind(wx.EVT_MENU, lambda _e: wx.CallAfter(self._restore_from_tray), id=show_id)
            menu.AppendSeparator()
            build_menu(menu)
            menu.AppendSeparator()
            menu.Append(exit_id, f"&Exit {title}")
            menu.Bind(wx.EVT_MENU, lambda _e: wx.CallAfter(self._exit_application), id=exit_id)
            self._tray_icon.PopupMenu(menu)
        finally:
            from quill.ui.menu_lifetime import destroy_menu

            destroy_menu(menu)

    # -- hardware media keys ---------------------------------------------------

    _MEDIA_KEY_CODES = {
        "play_pause": 0xB3,  # VK_MEDIA_PLAY_PAUSE
        "stop": 0xB2,  # VK_MEDIA_STOP
        "next": 0xB0,  # VK_MEDIA_NEXT_TRACK
        "previous": 0xB1,  # VK_MEDIA_PREV_TRACK
    }

    def _register_media_keys(self, handlers: dict[str, Callable[[], None]]) -> None:
        """Keyboard media keys drive this app even from the tray (Windows).

        RegisterHotKey is system-wide, so the app owns the keys it registers
        until ``_unregister_media_keys``; a key another app already grabbed
        stays theirs (registration fails quietly rather than fighting)."""
        if not sys.platform.startswith("win"):
            return
        self._unregister_media_keys()  # a second start replaces, never stacks
        self._media_key_ids: list[int] = []
        base = 0x7A00  # arbitrary app-local hotkey-id space
        for offset, (action, handler) in enumerate(sorted(handlers.items())):
            keycode = self._MEDIA_KEY_CODES.get(action)
            if keycode is None:
                continue
            hotkey_id = base + offset
            try:
                if not self.frame.RegisterHotKey(hotkey_id, 0, keycode):
                    continue
            except Exception:  # noqa: BLE001 - a denied key must never block startup
                continue
            self.frame.Bind(wx.EVT_HOTKEY, lambda _e, h=handler: h(), id=hotkey_id)
            self._media_key_ids.append(hotkey_id)

    #: App-local hotkey id for the show/hide-to-tray toggle (distinct from the
    #: media-key id space above).
    _TRAY_TOGGLE_HOTKEY_ID = 0x7B00

    def _register_tray_hotkey(self, chord: str) -> bool:
        """Register a unique system-wide chord that shows this app or hides it to
        the tray, so it is one keystroke away even when another window has focus.
        Best-effort and Windows-only; a chord another app owns stays theirs, and
        is the only case answered False (no chord, or not Windows, is True)."""
        if not sys.platform.startswith("win") or not chord:
            return True
        from quill.ui.tray_hotkey import parse_hotkey

        parsed = parse_hotkey(wx, chord)
        if parsed is None:
            return False
        flags, key_code = parsed
        self._release_tray_hotkey()  # re-registering replaces, never stacks
        try:
            if not self.frame.RegisterHotKey(self._TRAY_TOGGLE_HOTKEY_ID, flags, key_code):
                return False
        except Exception:  # noqa: BLE001 - a denied chord must never block startup
            return False
        self.frame.Bind(
            wx.EVT_HOTKEY, lambda _e: self.toggle_window_to_tray(), id=self._TRAY_TOGGLE_HOTKEY_ID
        )
        self._tray_hotkey_registered = True
        return True

    def _release_tray_hotkey(self) -> None:
        if getattr(self, "_tray_hotkey_registered", False):
            self._release_hotkey(self._TRAY_TOGGLE_HOTKEY_ID)
            self._tray_hotkey_registered = False

    def _release_hotkey(self, hotkey_id: int) -> None:  # and its handler; never raises
        with contextlib.suppress(Exception):
            self.frame.UnregisterHotKey(hotkey_id)
        with contextlib.suppress(Exception):
            self.frame.Unbind(wx.EVT_HOTKEY, id=hotkey_id)

    def toggle_window_to_tray(self) -> None:
        """Hide the window to the tray if it is showing, or bring it back if it is
        hidden/minimized (the show/hide global-hotkey action)."""
        frame = self.frame
        if frame.IsShown() and not frame.IsIconized():
            frame.Hide()  # the tray icon keeps the app reachable
            self._announce(f"{frame.GetTitle()} hidden to the tray.")
        else:
            self._restore_from_tray()
            self._announce(f"{frame.GetTitle()} shown.")

    def _unregister_media_keys(self) -> None:  # media only; Studio stops per book (#3585)
        for hotkey_id in getattr(self, "_media_key_ids", []):
            self._release_hotkey(hotkey_id)
        self._media_key_ids = []

    def _release_app_hotkeys(self) -> None:  # app shutdown: every key we hold
        self._unregister_media_keys()
        self._release_tray_hotkey()

    # -- bundled documentation (Help > User Guide / Release Notes / PRD) --------

    def open_app_document(self, candidates: list[Path], *, title: str, cache_name: str) -> None:
        """Open a bundled doc in the system browser: the first *candidates*
        path that exists on disk wins, tried in order. A ``.html`` candidate
        opens directly (the standalone apps' own build ships pre-rendered
        HTML next to the exe, mirroring QUILL's docs-artifact pipeline); a
        ``.md`` candidate is rendered through the same markdown renderer
        QUILL's own ``open_user_guide`` uses and cached under
        ``app_data_dir()/cache_name`` so repeat opens don't re-render.
        Missing entirely (a dev checkout with no sibling doc repo, or a
        stripped-down build) is a quiet announcement, never an error dialog.
        """
        import webbrowser

        path: Path | None = None
        for candidate in candidates:
            try:
                if candidate.is_file():
                    path = candidate
                    break
            except OSError:
                continue
        if path is None:
            self._announce(f"{title} was not found in this build.")
            return
        if path.suffix.lower() == ".html":
            target = path
        else:
            import os

            from quill.core.paths import app_data_dir

            try:
                text = path.read_text(encoding="utf-8")
            except OSError as error:
                self._announce(f"Could not read {title}: {error}")
                return
            from quill.core.browser_preview import render_preview_html

            html_content = render_preview_html(title, text, "markdown")
            target_dir = app_data_dir() / cache_name
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
                target = target_dir / f"{path.stem}.html"
                temp_path = target.with_suffix(".tmp")
                temp_path.write_text(html_content, encoding="utf-8")
                os.replace(temp_path, target)
            except OSError as error:
                self._announce(f"Could not write {title}: {error}")
                return
        if webbrowser.open(target.as_uri()):
            self._announce(f"Opened {title} in browser")
        else:
            self._announce(f"{title} saved to {target}")

    def _doc_candidates(self, repo_dir_name: str, stem: str) -> list[Path]:
        """Where *stem* (``"userguide"``, ``"release-notes-1.0"``, ``"prd"``)
        might live, in order: a packaged build's own ``docs\\`` next to the exe
        (HTML preferred, Markdown as fallback), this checkout's
        ``standalone/<app>/docs``, then the historical sibling doc repo. The
        in-repo path matters because the standalone apps were consolidated into
        ``standalone/``, so the sibling layout (``D:\\quill-weather`` beside
        ``D:\\QUILL``) no longer exists and a dev run found no docs at all.
        Best-effort: a stem resolving nowhere is a quiet announcement."""
        from quill.core.app_folders import app_folders

        candidates: list[Path] = []
        # The app's own folder -- beside QuillRadio.exe, which the launcher
        # names -- not the shared runtime's, which holds no documents
        # (quill.core.app_folders says how 3.0 lost the User Guide).
        for folder in app_folders():
            candidates.append(folder / "docs" / f"{stem}.html")
            candidates.append(folder / "docs" / f"{stem}.md")
        repo_root = Path(__file__).resolve().parents[2]
        app = repo_dir_name.removeprefix("quill-")  # quill-weather -> weather
        for root in (repo_root / "standalone" / app, repo_root.parent / repo_dir_name):
            candidates.append(root / "docs" / f"{stem}.html")
            candidates.append(root / "docs" / f"{stem}.md")
        return candidates

    # -- report a bug ------------------------------------------------------------

    def report_bad_station(
        self, station: object, *, source_app: str = "", app_version: str = ""
    ) -> None:
        """Open an editable support draft without stream or feed addresses.

        Filter the window title too, since it can include a playback label.
        """
        from quill.core.radio.bad_station_report import build_bad_station_report, report_label

        summary, body = build_bad_station_report(station)
        frame = getattr(self, "frame", None)
        app = source_app or (frame.GetTitle() if frame is not None else "")
        self.report_app_bug(
            source_app=report_label(app) or "Quill Radio",
            app_version=report_label(app_version),
            prefill_summary=summary,
            prefill_body=body,
        )

    def report_app_bug(
        self,
        *,
        source_app: str,
        app_version: str = "",
        prefill_summary: str = "",
        prefill_body: str = "",
    ) -> None:
        """Get Help from Support: the shared surface, carrying THIS app's name.

        Reports carry the app's own identity and version ("Quill Radio 3.0.0"),
        not the underlying quill package version, so whoever answers knows
        which product the person was actually running.

        ``prefill_summary``/``prefill_body`` (used by Report Bad Station) go
        straight into the form's Subject and What Happened, so the station does
        not have to be described by hand.

        The old name is kept because Report Bad Station and the command tables
        call it; :attr:`get_help_from_support` is the name the menu uses.
        """
        from quill.ui.support_dialog import open_support_message

        open_support_message(
            self,
            source_app=source_app,
            app_version=app_version,
            prefill_summary=prefill_summary,
            prefill_body=prefill_body,
        )

    #: Help > Get Help from Support... -- the same flow under the name the menu
    #: item and the docs use. One method, two names, no second implementation.
    get_help_from_support = report_app_bug

    def _copy_to_clipboard(self, text: str) -> bool:
        """Best-effort copy; a clipboard we can't open is never fatal.

        Returns True when the text reached the clipboard. #1282: this used to
        return None while ``MainFrame._copy_to_clipboard`` returned a bool, and
        the shared radio mixin branches on that value -- so in the standalone
        apps a copy that actually worked announced "Could not copy to the
        clipboard." Same contract in both hosts now.
        """
        try:
            if wx.TheClipboard.Open():
                try:
                    wx.TheClipboard.SetData(wx.TextDataObject(text))
                finally:
                    wx.TheClipboard.Close()
                return True
        except Exception:  # noqa: BLE001 - clipboard failures must not strand the user
            pass
        return False

    # -- command palette -------------------------------------------------------

    def open_command_palette(self) -> None:
        """The same Command Palette QUILL has, naturally scoped: a companion
        app's registry holds only its own commands (radio/podcasts, media,
        unlock codes), so the palette lists exactly this app's features."""
        from quill.ui.palette import CommandPaletteDialog

        # binding_for: a companion app registers most commands with no binding,
        # so without it the palette listed every command with no keystroke.
        dialog = CommandPaletteDialog(
            self.frame,
            self.commands,
            self.features,
            announce_fn=self._announce,
            binding_for=self._binding_for,
        )
        dialog.show_modal_and_run()

    # -- per-app update check (Help > Check for Updates...) ------------------

    def _running_portable_build(self) -> bool:
        """True when this is the extracted portable bundle, not an install.

        Asked of the *app's* folder, not of ``sys.executable``: on the shared
        runtime that is QuillVilleRuntime.exe in %LOCALAPPDATA%, which has no
        uninstaller beside it, so every installed listener answered True and
        was offered the portable .zip on every update (#1100; reported again
        2026-08-16). See :mod:`quill.core.install_edition`.
        """
        from quill.core.install_edition import PORTABLE, detect

        return detect() == PORTABLE

    def check_for_app_updates(
        self,
        *,
        repo_slug: str,
        current_version: str,
        silent_no_update: bool = False,
        app_key: str = "",
        match_edition: bool = True,
        release_loader: Callable[[bool], object] | None = None,
    ) -> None:
        """The same in-app experience QUILL gives: check this app's own GitHub
        releases, download the installer in-app with spoken progress
        milestones, then offer Install now / Open folder. Only QUILL's extras
        (signed manifest feed, portable zip swaps, version skipping) stay in
        QUILL itself.

        ``silent_no_update`` is for the automatic startup check (mirrors
        MainFrame's ``check_for_updates(silent_no_update=True)``): the
        "Checking..."/"up to date"/error paths stay quiet -- a launch is not
        the place to announce nothing happened -- but a genuine available
        update still shows the same interactive prompt either way, since
        these small apps have no notification-center equivalent to defer to.

        Every app publishes two downloads, an installer and a portable zip
        (owner decision, 2026-10-11), and either value of ``match_edition``
        chooses between those two only. ``match_edition=False`` lets the
        portable check above decide on its own instead of also asking
        ``install_edition.detect()``. See :mod:`quill.apps.lite_updates`.
        """
        from quill.core.updates import fetch_app_releases, fetch_releases, is_newer_version

        api_url = f"https://api.github.com/repos/{repo_slug}/releases"
        from quill.ui.updates.quiet import run_held, shell_offer_when_quiet

        if not silent_no_update and run_held(app_key):
            return  # an offer held for a quiet moment: asked for, so now (FUX-15)
        if not silent_no_update:
            self._announce("Checking for updates")
        prefer_portable = self._running_portable_build()
        # Builds a portable copy skipped for having only Setup (#4719).
        setup_only: list[object] = []
        app_prefix = ""
        if app_key:
            from quill.core.companion_install import ASSET_PREFIX
            from quill.core.release_catalog import BY_KEY

            # A held app is not offered as a sibling download, but its own check
            # must still read its own assets, never the editor's releases (#4719).
            known = BY_KEY.get(app_key)
            app_prefix = ASSET_PREFIX.get(app_key) or (known.lookup_asset_prefix if known else "")

        def _fetch(**_kw: object) -> object:
            # Absorb the task manager's injected kwargs (cancellation_token, ...).
            if release_loader is not None:
                return release_loader(prefer_portable)
            if app_prefix:

                def _legacy() -> object:
                    return fetch_app_releases(
                        app_prefix,
                        api_url,
                        prefer_portable=prefer_portable,
                        match_edition=match_edition,
                        setup_only=setup_only,
                    )

                from quill.core.updater.profiles import PROFILES

                if app_key in PROFILES:
                    # The signed v2 list when this app has one; the old GitHub
                    # path only while none is published (release channels).
                    from quill.core.updater.feed_fetch import releases_for_check

                    return releases_for_check(
                        app_key, _legacy, portable=prefer_portable, setup_only=setup_only
                    )
                return _legacy()
            return fetch_releases(api_url, prefer_portable=prefer_portable)

        def _report(_name: str, releases: object) -> None:
            def _show() -> None:
                # The channel decides what may be offered, and the newest by
                # *version* wins -- never GitHub's list order (release channels).
                from quill.core.updater.check import evaluate, up_to_date_text
                from quill.core.updater.preflight import portable_gap_text

                result = evaluate(app_key, current_version, list(releases))
                for notice in result.notices:
                    self._announce(notice)
                newest = result.target
                if newest is None or not is_newer_version(current_version, newest.version):
                    if not silent_no_update:
                        # A manual check deserves a real dialog, not just a spoken
                        # announcement that's easy to miss over other app noise.
                        self._show_message_box(
                            portable_gap_text(current_version, setup_only, result.state)
                            or up_to_date_text(
                                current_version, result.state, known_app=bool(app_key)
                            ),
                            "Check for Updates",
                            wx.ICON_INFORMATION | wx.OK,
                        )
                    return
                if silent_no_update:
                    # Beta and Dev fetch it quietly first (owner decision 11).
                    from quill.ui.updates.background import shell_found

                    if shell_found(self, app_key, newest, result.state, current_version):
                        return

                # The same dialog QUILL shows, with the release notes in it
                # (it replaced a Yes/No "Download it now?" that said nothing
                # about what was in the release).
                def _offer() -> None:
                    from quill.ui.update_notice import show_update_available

                    choice = show_update_available(
                        self.frame,
                        app_name=self._update_app_name(),
                        current_version=current_version,
                        release=newest,
                        show_modal_dialog=self._show_modal_dialog,
                        announce=self._announce,
                    )
                    if choice == "update":
                        self._download_app_update(newest)

                if silent_no_update:  # FUX-15: never over playback or recording
                    shell_offer_when_quiet(self, app_key, newest, _offer)
                else:
                    _offer()

            wx.CallAfter(_show)

        def _failed(_name: str, error: BaseException) -> None:
            if silent_no_update:
                return
            wx.CallAfter(
                self._show_message_box,
                f"Could not check for updates: {startup_launch.tls_problem(error) or error}",
                "Check for Updates",
                wx.ICON_ERROR | wx.OK,
            )

        self._task_manager.submit(
            "app-update-check", _fetch, on_success=_report, on_failure=_failed
        )

    def _update_app_name(self) -> str:
        """The app's own name for the update dialog's first line.

        Several of these apps can be open at once, so a dialog that says only
        "Update available: 2.1.0" makes the user guess which window it belongs
        to. The window title is the app's own name for itself.
        """
        return str(self.frame.GetTitle() or "").strip()

    def _app_update_check_due(self, last_check: str, *, interval_hours: int = 24) -> bool:
        """True when enough time has passed since the last update check.

        Mirrors ``MainFrame._update_check_due``: throttles only the silent
        startup check so a companion app doesn't hit the network on every
        single launch. Manual checks (Help > Check for Updates) always run.
        """
        from datetime import UTC, datetime, timedelta

        last = last_check.strip()
        if not last:
            return True
        try:
            previous = datetime.fromisoformat(last)
        except ValueError:
            return True
        if previous.tzinfo is None:
            previous = previous.replace(tzinfo=UTC)
        return datetime.now(UTC) - previous >= timedelta(hours=interval_hours)

    def _download_app_update(self, release: object) -> None:
        """Download the release asset and offer the install actions.

        The download, the spoken milestones and the post-download dialog all
        live in :mod:`quill.ui.update_download`, shared with QUILL Lite -- which
        is not an AppShell app and would otherwise need a second copy of every
        line of it.
        """
        from quill.core.paths import app_data_dir
        from quill.ui.update_download import download_and_offer_install

        download_and_offer_install(
            self.frame,
            release=release,
            target_dir=app_data_dir() / "updates",
            portable=self._running_portable_build(),
            announce=self._announce,
            show_message_box=self._show_message_box,
            show_modal_dialog=self._show_modal_dialog,
            submit=self._task_manager.submit,
            close_app=self._exit_application,
        )

    def _apply_update_and_restart(self, release: object, target: Path) -> None:
        """Apply the downloaded update and relaunch (one-click). On any failure
        the app stays open and the user can still Open folder to update by hand."""
        from quill.ui.update_download import apply_and_restart

        apply_and_restart(
            release=release,
            target=target,
            portable=self._running_portable_build(),
            announce=self._announce,
            show_message_box=self._show_message_box,
            close_app=self._exit_application,
        )

    # -- calling back into full QUILL ----------------------------------------

    def open_in_quill(self, *paths: str) -> None:
        """Launch a full Quill process (v1: always a new process rather than
        focusing an existing one -- see docs/planning/apps.md for the
        follow-up IPC-based version)."""
        from quill.core.app_command import is_generic_interpreter

        # A frozen quill.exe starts QUILL bare; the shared runtime (and any
        # python) needs -m quill, or it starts nothing (2026-09-27).
        bare = getattr(sys, "frozen", False) and not is_generic_interpreter(sys.executable)
        command = [sys.executable, *paths] if bare else [sys.executable, "-m", "quill", *paths]
        try:
            # A detached, independent GUI process, not a monitored tool
            # invocation -- run_subprocess_safely blocks on a timeout, which
            # is the wrong shape for "launch a sibling app and don't wait".
            subprocess.Popen(command, close_fds=True)  # noqa: S603
        except OSError as error:
            self._show_message_box(
                f"Could not start Quill: {error}", "Open in Quill", wx.ICON_ERROR | wx.OK
            )

    # -- lifecycle ------------------------------------------------------------
    #
    # No default EVT_CLOSE binding here: each app's own close handler already
    # needs to shut down its feature-specific controllers (player, recorder,
    # scheduler, ...) before exit, and calls self._remove_tray_icon() itself
    # as part of that -- see e.g. quill/apps/radio.py's _on_radio_app_close.
