"""One native look chooser/adapter for the shared QUILL and Lite agent windows.

Classic remains the same control, and the composer, task runner, permission
queue and existing keys never move into a look. The Answer List is a sibling
native panel on the existing window, subscribed to the Phase 0 model through
AgentViewsHost. Explicit switching is the only thing that moves focus.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from threading import Thread
from typing import Any

import wx

from quill.core.ai import agent_window_menu as rows
from quill.core.ai.agent_look_preferences import (
    ANSWER_LIST,
    CLASSIC,
    GUIDED,
    TERMINAL,
    WORKBENCH,
    LookPreference,
    load_preference,
    save_preference,
)
from quill.core.ai.agent_saved_session_index import SavedChat, saved_chats
from quill.core.ai.agent_terminal_commands import SlashCommand, parse_slash
from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.conversation_model import ConversationModel, Record, Session
from quill.core.paths import running_app_data_dir
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
from quill.ui.agent_guided_host import can_switch_guided
from quill.ui.agent_look_chooser import choose_agent_look as _chooser
from quill.ui.agent_look_panels import phase3_panels
from quill.ui.agent_look_position import classic_capture, classic_restore
from quill.ui.agent_terminal_panel import AgentTerminalPanel
from quill.ui.agent_views_host import (
    LIVE_AGENT_VIEWS as _LIVE,
)
from quill.ui.agent_views_host import (
    AgentViewsHost,
    ViewPosition,
    register_live_agent_view,
    unregister_live_agent_view,
)
from quill.ui.agent_voice_host import AgentVoiceBinding, AgentVoiceViewsMixin
from quill.ui.agent_workbench_panel import AgentWorkbenchPanel
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.menu_lifetime import replace_menu_bar
from quill.ui.native_task_minimize import minimize_help, return_minimized_session

# All simple Ctrl+Shift and Alt+Shift letters are already taken in one editor.
# Ctrl+Shift+L belongs to the editors' list formatting, never to an agent prompt.
# These scoped keys are intentionally not registered as global editor commands.
LOOK_KEY = "Ctrl+Shift+L"
ACCESSIBLE_KEY = "Alt+F2"
HELP_KEY = "Alt+F1"
_LOCAL_INSIGHT_IDS = (
    "tools.ai_turn_status",
    "tools.ai_what_shapes",
    "tools.ai_agent_activity",
    "tools.ai_answer_waiting",
    "app.repeat_last_result",
)


def _refresh_live() -> None:
    for view in list(_LIVE.values()):
        if (
            not view._closed
            and view.window
            and view.look.look in (ANSWER_LIST, WORKBENCH)
            and view.active_panel is not None
            and view.active_panel.IsShownOnScreen()
        ):
            view.active_panel.refresh_sessions()


def _models() -> list[ConversationModel]:
    return [view.model for view in list(_LIVE.values()) if not view._closed and view.window]


def _open_session(identity: str, source: NativeAgentViews | None = None) -> None:
    view = _LIVE.get(identity)
    if view is not None and view.window:
        if source is not None and return_minimized_session(view, source):
            return
        view.window.Raise()
        if view.active_panel is not None:
            view.active_panel.focus_messages()
        else:
            view.classic.SetFocus()


class NativeAgentViews(AgentVoiceViewsMixin, AgentViewsHost):
    """The Phase 0 views host plus its native look controls and preference."""

    def __init__(
        self,
        model: ConversationModel,
        show_classic: Callable[[Record], None],
        *,
        window: wx.Frame,
        parent: wx.Window,
        sizer: wx.Sizer,
        classic: wx.TextCtrl,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
        window_kind: str,
        data_dir: Path | None = None,
        chord_for: Callable[[str], str] | None = None,
        saved_directory: Path | None = None,
        saved_identity: Callable[[], str] | None = None,
        open_saved: Callable[[str], None] | None = None,
        guided_available: bool = False,
    ) -> None:
        super().__init__(model, show_classic)
        self.window = window
        self.classic = classic
        self._show_classic_callback = show_classic
        self._parent = parent
        self._sizer = sizer
        self._composer = composer
        self._announce = announce
        self._kind = window_kind
        self._root = data_dir if data_dir is not None else running_app_data_dir()
        self._voice: AgentVoiceBinding | None = None
        self._chord_for = chord_for
        self._look_key = self._available_key(chord_for)
        self._history_key = self._available_key(chord_for, "Ctrl+R")
        self._saved_directory = saved_directory
        self._saved_identity = saved_identity
        self._open_saved_callback = open_saved
        self._saved: tuple[SavedChat, ...] = ()
        self._saved_loading = False
        self._pane_key = self._available_key(chord_for, "F6") and self._available_key(
            chord_for, "Shift+F6"
        )
        self.look = LookPreference()
        self._focus_before_switch: Any = None
        self._classic_minimum: Any = None
        self._classic_label = self._preceding_label()
        self.answer = AgentAnswerListPanel(
            parent,
            model,
            composer=composer,
            announce=announce,
            sessions=_models,
            open_session=self._open_any_session,
            saved_sessions=self._saved_sessions,
            request_saved=self._request_saved,
        )
        self.terminal = AgentTerminalPanel(
            parent,
            model,
            composer=composer,
            announce=announce,
            available=self.available_slash_commands,
        )
        self.workbench = AgentWorkbenchPanel(
            parent,
            model,
            composer=composer,
            announce=announce,
            sessions=_models,
            open_session=self._open_any_session,
            saved_sessions=self._saved_sessions,
            request_saved=self._request_saved,
            current_project=self._project_key,
        )
        self._panels = {
            ANSWER_LIST: self.answer,
            TERMINAL: self.terminal,
            WORKBENCH: self.workbench,
            **phase3_panels(
                parent,
                model,
                composer=composer,
                announce=announce,
                guided_available=guided_available,
            ),
        }
        self._positions: dict[str, ViewPosition] = {}
        for view_panel in self._panels.values():
            sizer.Add(view_panel, 1, wx.EXPAND | wx.ALL, 8)
            sizer.Show(view_panel, False)
        self._menu()
        window.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        window.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroyed)
        self._closed = False
        self._register()
        try:
            preferred = load_preference(self._root, self._kind)
        except OSError:
            preferred = LookPreference()
        self.use(preferred, remember=False)

    def _saved_sessions(self) -> tuple[Session, ...]:
        live_ids = {
            view._saved_identity()
            for view in list(_LIVE.values())
            if view._saved_directory == self._saved_directory
            and not view._closed
            and view._saved_identity is not None
        }
        return tuple(item.as_session() for item in self._saved if item.session_id not in live_ids)

    def _request_saved(self) -> None:
        """Read saved chats only on explicit Sessions navigation, off the UI thread."""
        directory = self._saved_directory
        if directory is None or self._saved_loading or self._closed:
            return
        self._saved_loading = True

        def scan() -> None:
            try:
                items = saved_chats(directory)
            except OSError:
                wx.CallAfter(self._saved_loaded, None)
            else:
                wx.CallAfter(self._saved_loaded, items)

        try:
            Thread(target=scan, name="agent-saved-chats", daemon=True).start()
        except RuntimeError:
            self._saved_loaded(None)

    def _saved_loaded(self, items: tuple[SavedChat, ...] | None) -> None:
        self._saved_loading = False
        if self._closed or not self.window:
            return
        if items is not None:
            self._saved = items
            if self.look.look in (ANSWER_LIST, WORKBENCH):
                self.active_panel.refresh_sessions()
        else:
            self._announce("Saved conversations could not be loaded.")

    def _open_any_session(self, identity: str) -> None:
        if identity in _LIVE:
            _open_session(identity, self)
        elif self._open_saved_callback is not None and any(
            row.id == identity for row in self._saved_sessions()
        ):
            self._open_saved_callback(identity)
        else:
            self._announce("That session is no longer available.")

    @staticmethod
    def _available_key(chord_for: Callable[[str], str] | None, key: str = LOOK_KEY) -> bool:
        # A person may have customized a task-window insight key. It keeps
        # precedence: View > Agent Look is still always reachable by keyboard.
        if chord_for is None:
            return True
        from quill.core.lite.keymap import chord_identity

        return all(
            chord_identity(chord_for(command)) != chord_identity(key)
            for command in _LOCAL_INSIGHT_IDS
        )

    def _preceding_label(self) -> wx.Window | None:
        items = self._sizer.GetChildren()
        for index, item in enumerate(items):
            if index and item.GetWindow() is self.classic:
                preceding = items[index - 1].GetWindow()
                return preceding if isinstance(preceding, wx.StaticText) else None
        return None

    def _register(self) -> None:
        register_live_agent_view(self)
        self._registry_detach = self.model.subscribe(self._model_changed)
        _refresh_live()

    def _model_changed(self, _event: Any) -> None:
        _refresh_live()
        if self._voice is not None:
            self._voice.pending_changed()

    def _unregister(self) -> None:
        self._registry_detach()
        unregister_live_agent_view(self)
        _refresh_live()

    def _menu(self) -> None:
        # Agent Activity already owns Alt+V in a task window, so View has no
        # competing mnemonic. F10 reaches it; each row has a letter (agent_window_menu.py).
        menu = self._view_menu = wx.Menu()
        for label, handler in (
            (rows.with_key(rows.AGENT_LOOK, LOOK_KEY if self._look_key else ""), self.choose),
            (rows.with_key(rows.ACCESSIBLE_VIEW, ACCESSIBLE_KEY), self.accessible_view),
            (rows.with_key(rows.ACCESSIBILITY_HELP, HELP_KEY), self.accessibility_help),
        ):
            item = menu.Append(wx.ID_ANY, label)
            self.window.Bind(wx.EVT_MENU, lambda _event, run=handler: run(), item)
        bar = self.window.GetMenuBar()
        if bar is None:
            bar = wx.MenuBar()
            bar.Append(menu, "View")
            replace_menu_bar(self.window, bar)
        else:
            bar.Append(menu, "View")

    def choose(self) -> None:
        previous = wx.Window.FindFocus()
        choice = _chooser(
            self.window,
            self.look,
            look_key=self._look_key,
            guided_available=GUIDED in self._panels,
        )
        if choice is not None:
            self.use(choice, origin=previous)
        elif previous and self.window.IsDescendant(previous) and previous.IsShownOnScreen():
            previous.SetFocus()

    def _classic_position(self) -> ViewPosition:
        focus = self._focus_before_switch or wx.Window.FindFocus()
        return classic_capture(self.model, self.classic, reading=focus is self.classic)

    @property
    def active_panel(self) -> Any:
        return self._panels.get(self.look.look)

    def _project_key(self) -> str:
        project = getattr(getattr(self.window, "_runner", None), "project", None)
        return str(getattr(project, "key", ""))

    def _capture_active(self, active: Any) -> ViewPosition:
        return (
            active.capture(self._focus_before_switch)
            if active is not None
            else self._classic_position()
        )

    def use(self, choice: LookPreference, *, remember: bool = True, origin: Any = None) -> None:
        """One explicit look change; never recreates prompt, task or records."""
        if choice.look not in (CLASSIC, *self._panels):
            return
        if not can_switch_guided(self, choice.look):
            self._announce("Finish or stop the current turn before entering or leaving Guided.")
            return
        previous = origin or wx.Window.FindFocus()
        initial = ViewPosition()
        if choice.look != self.look.look:
            old = self.active_panel
            self._focus_before_switch = previous
            initial = self._capture_active(old)
            old_look = self.look.look
            if initial.pane:
                self._positions[old_look] = initial
            self.look = choice
            active = self.active_panel
            for view in self._panels.values():
                self._sizer.Show(view, view is active)
            self._sizer.Show(self.classic, active is None)
            if self._classic_label is not None:
                self._sizer.Show(self._classic_label, active is None)
            self._parent.Layout()
            if choice.look in (ANSWER_LIST, WORKBENCH):
                active._set_message_help(tab_to_review=choice.tab_to_review)
                active.refresh_sessions()

            def restore(_position: ViewPosition) -> None:
                if not initial.pane:
                    return
                # Native offsets are view-local. On a new look use record
                # identity only, not a transformed terminal/document offset.
                remembered = self._positions.get(choice.look)
                target = (
                    remembered
                    if remembered is not None and remembered.record_id == initial.record_id
                    else ViewPosition(initial.record_id, "messages")
                )
                if active is None:
                    classic_restore(self.model, self.classic, target)
                else:
                    active.restore(target)

            self.switch_view(
                active.on_model_event if active is not None else lambda _event: None,
                capture=lambda: self._capture_active(active),
                restore=restore,
                initial=initial,
            )
            self._focus_before_switch = None
        self.look = choice
        if choice.look in (ANSWER_LIST, WORKBENCH):
            self.active_panel._set_message_help(tab_to_review=choice.tab_to_review)
        if choice.look != CLASSIC:
            wx.CallAfter(self._fit_answer_panel)
        elif self._classic_minimum is not None:
            self.window.SetMinSize(self._classic_minimum)
            self._classic_minimum = None
        if (
            previous
            and self.window.IsDescendant(previous)
            and previous.IsShownOnScreen()
            and not initial.pane
        ):
            previous.SetFocus()
        refresh = getattr(self.window, "refresh_guided_controls", None)
        if callable(refresh):
            refresh()
        if remember:
            try:
                saved = save_preference(self._root, self._kind, choice)
            except OSError:
                saved = False
            if not saved:
                self._announce("This look is active here, but its preference could not be saved.")

    def _fit_answer_panel(self) -> None:
        """Grow only as needed to make the new reading fields reachable."""

        if self._closed or not self.window or self.look.look == CLASSIC:
            return
        self._parent.InvalidateBestSize()
        self.window.InvalidateBestSize()
        needed = self.window.ClientToWindowSize(self._parent.GetBestSize())
        current = self.window.GetSize()
        # Keep the previous Classic floor; never shrink or recenter on a switch.
        if self._classic_minimum is None:
            self._classic_minimum = self.window.GetMinSize()
        display = wx.Display.GetFromWindow(self.window)
        if display == wx.NOT_FOUND:
            display = 0
        area = wx.Display(display).GetClientArea()
        floor = wx.Size(min(needed.width, area.width), min(needed.height, area.height))
        self.window.SetMinSize(floor)
        if current.width < floor.width or current.height < floor.height:
            self.window.SetSize(
                wx.Size(max(current.width, floor.width), max(current.height, floor.height))
            )
        self._parent.Layout()

    def reset_model(self, model: ConversationModel) -> None:
        """New/Open Conversation is an explicit replacement, not a background append."""

        self.composer_changed()
        self._unregister()
        super().close()
        super().__init__(model, self._show_classic_callback)
        for view in self._panels.values():
            view.reset(model)
        self._positions.clear()
        self._register()
        active = self.active_panel
        if active is not None:
            self.switch_view(
                active.on_model_event,
                capture=lambda: self._capture_active(active),
                restore=active.restore,
            )

    @property
    def reading_control(self) -> wx.Window:
        active = self.active_panel
        if active is None:
            return self.classic
        if active is self.terminal:
            return self.terminal.output
        return getattr(active, "reading_control", None) or active.messages

    def place_hosted_message(self, index: int) -> bool:
        """Explicit search result anchoring, without touching the draft or focus."""

        if self.look.look == CLASSIC:
            return False
        messages = [record for record in self.model.records if record.speaker]
        if not 0 <= index < len(messages):
            return False
        select = getattr(self.active_panel, "select_message", None)
        if callable(select) and select(messages[index].id):
            return True
        self.use(LookPreference(ANSWER_LIST, self.look.tab_to_review), remember=False)
        return self.answer.select_message(messages[index].id)

    def show_classic_for_navigation(self) -> None:
        """Existing explicit plan/change navigation needs its complete transcript."""

        if self.look.look != CLASSIC:
            self.use(LookPreference(CLASSIC, self.look.tab_to_review), remember=False)
            self._announce("Classic view, to show the requested activity.")

    def accessible_view(self) -> None:
        if self.active_panel is not None:
            self.active_panel.accessible_view()
            return
        position = classic_capture(self.model, self.classic, reading=True)
        if not position.record_id:
            self._announce("No message selected.")
            return
        previous = wx.Window.FindFocus()
        if not read_message_as_text(self.window, chat_message_for(self.model, position.record_id)):
            return
        if previous and self.window.IsDescendant(previous) and previous.IsShownOnScreen():
            previous.SetFocus()

    def accessibility_help(self) -> None:
        focus = wx.Window.FindFocus()
        help_text = focus.GetHelpText() if focus and self.window.IsDescendant(focus) else ""
        chooser = f" {LOOK_KEY} opens Agent Look." if self._look_key else rows.LOOK_ROUTE
        self._announce(
            (
                help_text
                or "Read the conversation, review messages, and keep typing in the composer."
            )
            + chooser
            + " Alt F2 opens Accessible View for the current reading area."
            + (
                " F10, Down Arrow, O returns to another open idle task."
                if getattr(self.window, "_idle_revisit_installed", False)
                else ""
            )
            + minimize_help(self.window)
        )

    def _on_key(self, event: Any) -> None:
        if self._voice is not None and self._voice.handle_key(event):
            return
        key = event.GetKeyCode()
        if (
            self.look.look == TERMINAL
            and (key != ord("R") or not event.ControlDown() or self._history_key)
            and self.terminal.handle_prompt_key(event)
        ):
            return
        if self._pane_key and self.look.look == WORKBENCH and self.workbench.handle_pane_key(event):
            return
        if (
            self._look_key
            and event.ControlDown()
            and event.ShiftDown()
            and not event.AltDown()
            and key == ord("L")
        ):
            self.choose()
        elif event.AltDown() and not event.ControlDown() and not event.ShiftDown():
            if key == wx.WXK_F1:
                self.accessibility_help()
            elif key == wx.WXK_F2:
                self.accessible_view()
            else:
                event.Skip()
        elif (
            self.look.look in (ANSWER_LIST, WORKBENCH)
            and not self.look.tab_to_review
            and key == wx.WXK_TAB
            and event.ShiftDown()
            and not event.ControlDown()
            and not event.AltDown()
            and wx.Window.FindFocus() is self._composer()
        ):
            self.active_panel.focus_messages()
        else:
            event.Skip()

    def available_slash_commands(self) -> set[SlashCommand]:
        from quill.ui.agent_terminal_dispatch import available_commands

        return available_commands(self.window)

    def handle_terminal_command(self, text: str) -> bool:
        if self.look.look != TERMINAL:
            return False
        intent = parse_slash(text)
        if intent is None:
            return False
        from quill.ui.agent_terminal_dispatch import dispatch_command

        composer = self._composer()
        if composer is not None:
            dispatch_command(self, composer, intent)
        return True

    def _on_destroyed(self, event: Any) -> None:
        if event.GetEventObject() is self.window:
            self.close()
        event.Skip()

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            if self._voice is not None:
                self._voice.close()
            self._unregister()
            super().close()


def hosted_chat_views(
    window: Any, panel: wx.Panel, sizer: wx.Sizer, *, ask: bool
) -> NativeAgentViews:
    from quill.ui.agent_chat_views import build_hosted_chat_views

    return build_hosted_chat_views(window, panel, sizer, ask=ask, factory=NativeAgentViews)
