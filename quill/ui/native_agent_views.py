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
from weakref import WeakValueDictionary

import wx

from quill.core.ai.agent_look_preferences import (
    ANSWER_LIST,
    CLASSIC,
    LookPreference,
    load_preference,
    save_preference,
)
from quill.core.ai.agent_saved_session_index import SavedChat, saved_chats
from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.conversation_model import ConversationModel, Record, Session
from quill.core.paths import running_app_data_dir
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
from quill.ui.agent_look_position import classic_capture, classic_restore
from quill.ui.agent_views_host import AgentViewsHost, ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.menu_lifetime import replace_menu_bar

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
_LIVE: WeakValueDictionary[str, NativeAgentViews] = WeakValueDictionary()


def _refresh_live() -> None:
    for view in list(_LIVE.values()):
        if (
            not view._closed
            and view.window
            and view.look.look == ANSWER_LIST
            and view.answer.IsShownOnScreen()
        ):
            view.answer.refresh_sessions()


def _models() -> list[ConversationModel]:
    return [view.model for view in list(_LIVE.values()) if not view._closed and view.window]


def _open_session(identity: str) -> None:
    view = _LIVE.get(identity)
    if view is not None and view.window:
        view.window.Raise()
        if view.look.look == ANSWER_LIST:
            view.answer.focus_messages()
        else:
            view.classic.SetFocus()


def _chooser(
    window: wx.Window, current: LookPreference, *, look_key: bool
) -> LookPreference | None:
    options = (
        LookPreference(CLASSIC, current.tab_to_review),
        LookPreference(ANSWER_LIST, True),
        LookPreference(ANSWER_LIST, False),
    )
    dialog = wx.SingleChoiceDialog(
        window,
        "Choose how to read and work in this conversation. Your conversation and draft stay."
        + (" Ctrl Shift L opens this chooser." if look_key else ""),
        "Agent Look",
        [
            "Classic",
            "Answer List: Tab to review; Enter opens formatted view",
            "Answer List: Enter to review; Tab to composer",
        ],
    )
    dialog.SetHelpText(
        "Arrow to one look, then press Enter to use it. Escape keeps the current look."
    )
    dialog.SetSelection(0 if current.look == CLASSIC else (1 if current.tab_to_review else 2))
    apply_modal_ids(
        dialog,
        affirmative_id=wx.ID_OK,
        affirmative_label="Choose look",
        cancel_id=wx.ID_CANCEL,
        cancel_label="Cancel",
    )
    try:
        if show_modal_dialog(dialog, "Agent Look") != wx.ID_OK:
            return None
        selected = dialog.GetSelection()
        return options[selected] if 0 <= selected < len(options) else None
    finally:
        dialog.Destroy()


class NativeAgentViews(AgentViewsHost):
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
        self._look_key = self._available_key(chord_for)
        self._saved_directory = saved_directory
        self._saved_identity = saved_identity
        self._open_saved_callback = open_saved
        self._saved: tuple[SavedChat, ...] = ()
        self._saved_loading = False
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
        sizer.Add(self.answer, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Show(self.answer, False)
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
            if self.look.look == ANSWER_LIST:
                self.answer.refresh_sessions()
        else:
            self._announce("Saved conversations could not be loaded.")

    def _open_any_session(self, identity: str) -> None:
        if identity in _LIVE:
            _open_session(identity)
        elif self._open_saved_callback is not None and any(
            row.id == identity for row in self._saved_sessions()
        ):
            self._open_saved_callback(identity)
        else:
            self._announce("That session is no longer available.")

    @staticmethod
    def _available_key(chord_for: Callable[[str], str] | None) -> bool:
        # A person may have customized a task-window insight key. It keeps
        # precedence: View > Agent Look is still always reachable by keyboard.
        if chord_for is None:
            return True
        from quill.core.lite.keymap import chord_identity

        return all(
            chord_identity(chord_for(command)) != chord_identity(LOOK_KEY)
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
        _LIVE[self.model.session.id] = self
        self._registry_detach = self.model.subscribe(lambda _event: _refresh_live())
        _refresh_live()

    def _unregister(self) -> None:
        self._registry_detach()
        if _LIVE.get(self.model.session.id) is self:
            del _LIVE[self.model.session.id]
        _refresh_live()

    def _menu(self) -> None:
        # Agent Activity already owns Alt+V in a task window, so View has no
        # competing mnemonic. F10 and the scoped chooser key reach it.
        menu = wx.Menu()
        chooser = "Agent &Look..." + (f"\t{LOOK_KEY}" if self._look_key else "")
        for label, handler in (
            (chooser, self.choose),
            (f"Accessible View\t{ACCESSIBLE_KEY}", self.accessible_view),
            (f"Accessibility Help\t{HELP_KEY}", self.accessibility_help),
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
        choice = _chooser(self.window, self.look, look_key=self._look_key)
        if choice is not None:
            self.use(choice, origin=previous)
        elif previous and self.window.IsDescendant(previous) and previous.IsShownOnScreen():
            previous.SetFocus()

    def _classic_position(self) -> ViewPosition:
        focus = self._focus_before_switch or wx.Window.FindFocus()
        return classic_capture(self.model, self.classic, reading=focus is self.classic)

    def _answer_position(self) -> ViewPosition:
        return self.answer.capture(self._focus_before_switch)

    def use(self, choice: LookPreference, *, remember: bool = True, origin: Any = None) -> None:
        """One explicit look change; never recreates the prompt or task model."""

        if choice.look not in (CLASSIC, ANSWER_LIST):
            return
        previous = origin or wx.Window.FindFocus()
        if choice.look != self.look.look:
            self._focus_before_switch = previous
            answer = choice.look == ANSWER_LIST
            initial = self._classic_position()
            self._sizer.Show(self.answer, answer)
            self._sizer.Show(self.classic, not answer)
            if self._classic_label is not None:
                self._sizer.Show(self._classic_label, not answer)
            self._parent.Layout()
            self.look = choice
            if answer:
                self.answer._set_message_help(tab_to_review=choice.tab_to_review)
                self.answer.refresh_sessions()
                self.switch_view(
                    self.answer.on_model_event,
                    capture=self._answer_position,
                    restore=self.answer.restore,
                    initial=initial,
                )
            else:
                self.switch_view(
                    lambda _event: None,
                    capture=self._classic_position,
                    restore=lambda position: classic_restore(self.model, self.classic, position),
                )
            self._focus_before_switch = None
        self.look = choice
        self.answer._set_message_help(tab_to_review=choice.tab_to_review)
        if choice.look == ANSWER_LIST:
            wx.CallAfter(self._fit_answer_panel)
        elif self._classic_minimum is not None:
            self.window.SetMinSize(self._classic_minimum)
            self._classic_minimum = None
        # A chooser invoked from the composer/status must return there, still
        # with the unsent draft and exact selection in the *same* text control.
        if (
            previous
            and self.window.IsDescendant(previous)
            and previous.IsShownOnScreen()
            and previous
            not in (self.classic, self.answer.messages, self.answer.review, self.answer.sessions)
        ):
            previous.SetFocus()
        if remember:
            try:
                saved = save_preference(self._root, self._kind, choice)
            except OSError:
                saved = False
            if not saved:
                self._announce("This look is active here, but its preference could not be saved.")

    def _fit_answer_panel(self) -> None:
        """Grow only as needed to make the new reading fields reachable."""

        if self._closed or not self.window or self.look.look != ANSWER_LIST:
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

        self._unregister()
        super().close()
        super().__init__(model, self._show_classic_callback)
        self.answer.reset(model)
        self._register()
        if self.look.look == ANSWER_LIST:
            self.switch_view(
                self.answer.on_model_event,
                capture=self._answer_position,
                restore=self.answer.restore,
            )

    @property
    def reading_control(self) -> wx.Window:
        return self.answer.messages if self.look.look == ANSWER_LIST else self.classic

    def place_hosted_message(self, index: int) -> bool:
        """Explicit search result anchoring, without touching the draft or focus."""

        if self.look.look != ANSWER_LIST:
            return False
        messages = [record for record in self.model.records if record.speaker]
        return 0 <= index < len(messages) and self.answer.select_message(messages[index].id)

    def show_classic_for_navigation(self) -> None:
        """Existing explicit plan/change navigation needs its complete transcript."""

        if self.look.look == ANSWER_LIST:
            self.use(LookPreference(CLASSIC, self.look.tab_to_review), remember=False)
            self._announce("Classic view, to show the requested activity.")

    def accessible_view(self) -> None:
        if self.look.look == ANSWER_LIST:
            self.answer.accessible_view()
            return
        position = classic_capture(self.model, self.classic, reading=True)
        if not position.record_id:
            self._announce("No message selected.")
            return
        previous = wx.Window.FindFocus()
        read_message_as_text(self.window, chat_message_for(self.model, position.record_id))
        if previous and self.window.IsDescendant(previous) and previous.IsShownOnScreen():
            previous.SetFocus()

    def accessibility_help(self) -> None:
        focus = wx.Window.FindFocus()
        help_text = focus.GetHelpText() if focus and self.window.IsDescendant(focus) else ""
        chooser = f" {LOOK_KEY} opens Agent Look." if self._look_key else " View opens Agent Look."
        self._announce(
            (
                help_text
                or "Read the conversation, review messages, and keep typing in the composer."
            )
            + chooser
            + " Alt F2 opens the selected message as text."
        )

    def _on_key(self, event: Any) -> None:
        key = event.GetKeyCode()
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
            self.look.look == ANSWER_LIST
            and not self.look.tab_to_review
            and key == wx.WXK_TAB
            and event.ShiftDown()
            and not event.ControlDown()
            and not event.AltDown()
            and wx.Window.FindFocus() is self._composer()
        ):
            self.answer.focus_messages()
        else:
            event.Skip()

    def _on_destroyed(self, event: Any) -> None:
        if event.GetEventObject() is self.window:
            self.close()
        event.Skip()

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._unregister()
            super().close()


def hosted_chat_views(
    window: Any, panel: wx.Panel, sizer: wx.Sizer, *, ask: bool
) -> NativeAgentViews:
    """Use the same native look for both hosted chat and application Ask."""

    def open_saved(identity: str) -> None:
        from quill.core.ai.agent_saved_session_index import load_selected_chat

        if window._busy or window._message.GetValue().strip():
            window._announce(
                "Finish the current reply or clear your unsent draft "
                "before opening a saved conversation."
            )
            return
        selected = load_selected_chat(window._store, identity)
        if selected is None:
            window._announce("That saved conversation is no longer available.")
        else:
            window.load_session(selected)

    return NativeAgentViews(
        window._conversation.model,
        lambda row: window._append_classic(row.classic_text or ""),
        window=window,
        parent=panel,
        sizer=sizer,
        classic=window._transcript,
        composer=lambda: getattr(window, "_message", None),
        announce=window._announce,
        window_kind="ask" if ask else "conversation",
        saved_directory=window._store,
        saved_identity=lambda: getattr(window._session, "session_id", ""),
        open_saved=open_saved if window._store is not None else None,
    )
