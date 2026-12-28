"""Bind explicit learning and sample practice to the native host's real preferences."""

from __future__ import annotations

import sys
from typing import Any

import wx

from quill.core.ai.agent_learning_chooser import LearningCapabilities
from quill.core.ai.agent_learning_commit import (
    persist_learning,
    preference_snapshot,
    restore_preferences,
)
from quill.core.ai.agent_learning_scope import LearningScope
from quill.core.ai.agent_local_capture import installed_local_engines
from quill.core.ai.agent_local_voice_runtime import installed_agent_voices
from quill.core.ai.agent_look_preferences import LookPreference, save_preference
from quill.core.ai.agent_practice_guide import practice_guides
from quill.ui.agent_guided_host import can_switch_guided
from quill.ui.agent_learning_dialog import choose_learning_preset
from quill.ui.agent_practice_dialog import open_practice
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import agent_window_is_live


def capabilities_for(view: Any) -> LearningCapabilities:
    try:
        local_input = bool(
            installed_local_engines(view._voice.hooks.settings.windows_dictation_language or "en")
        )
    except Exception:  # noqa: BLE001
        local_input = False
    try:
        local_output = any(
            row.installed
            for rows in installed_agent_voices(view._voice.hooks.settings).values()
            for row in rows
        )
    except Exception:  # noqa: BLE001
        local_output = False
    try:
        current_signals = view._voice.hooks.current_sound_available()
    except Exception:  # noqa: BLE001
        current_signals = False
    return LearningCapabilities(
        frozenset(("classic", *view._panels)),
        local_voice_input=local_input,
        local_voice_output=local_output,
        vscode_signals=False,
        current_signals=current_signals,
    )


def screen_reader_active() -> bool:
    try:
        if sys.platform == "win32":
            from quill.platform.windows.sr_detect import cached_screen_reader_active
        elif sys.platform == "darwin":
            from quill.platform.macos.sr_detect import cached_screen_reader_active
        else:
            return False
        return cached_screen_reader_active()
    except Exception:  # noqa: BLE001
        return False


def open_learning(view: Any, hooks: Any, *, first_run: bool = False) -> bool:
    if view._voice is None:
        return False
    scope = LearningScope.capture(view, hooks)

    def current_context() -> bool:
        return scope.current(live=agent_window_is_live, presenting=presenting)

    if not current_context():
        return False
    if view._voice.panel.capture.active or getattr(view._voice.continuous, "active", False):
        view._announce("Stop local voice input before opening learning presets.")
        return False
    settings = hooks.settings
    previous = preference_snapshot(settings)
    current = view.look
    result = choose_learning_preset(
        view.window,
        settings,
        current.look,
        capabilities_for(view),
        first_run=first_run,
        screen_reader_active=screen_reader_active() if first_run else False,
        announce=view._announce,
        current_capabilities=lambda: capabilities_for(view),
        current_context=current_context,
    )
    if result is None:
        return False
    if not current_context():
        restore_preferences(settings, previous)
        return False
    if not can_switch_guided(view, result.look):
        restore_preferences(settings, previous)
        view._announce("Finish or stop the current turn before applying this preset.")
        return False
    choice = LookPreference(result.look, current.tab_to_review)
    committed = persist_learning(
        settings,
        previous,
        result,
        current.look,
        save=hooks.save,
        save_look=lambda _: save_preference(
            view._root, "default" if first_run else view._kind, choice
        ),
    )
    if not committed.accepted:
        view._announce(committed.message)
        return False
    view.use(choice, remember=False)
    view._voice.panel.sync_preferences()
    view._announce("Selected learning preferences applied.")
    return True


def explain_selected_record(view: Any) -> None:
    """Read the selected live record's known decision, never ask the AI to guess."""
    from quill.core.ai.agent_record_explanation import explain_record
    from quill.core.ai.chat_navigation import ChatMessage
    from quill.ui.agent_views_host import LIVE_AGENT_VIEWS
    from quill.ui.ai_conversation_tools import read_message_as_text
    from quill.ui.conversation_read_privacy import ReadReviewScope, owner_protected
    from quill.ui.external_change_timer import modal_window_open

    try:
        window, model = view.window, view.model
        session = model.session.id
        panel = view.active_panel
        reader = panel if panel is not None else view.classic
        learning = LearningScope.capture(view, view._voice.hooks)
    except (AttributeError, RuntimeError):
        return

    def current() -> bool:
        try:
            return bool(
                learning.current(live=agent_window_is_live, presenting=owner_protected)
                and LIVE_AGENT_VIEWS.get(session) is view
                and model.session.id == session
                and view.active_panel is panel
                and window.IsShownOnScreen()
                and reader.IsShownOnScreen()
                and not modal_window_open(window)
            )
        except (AttributeError, RuntimeError):
            return False

    if not current():
        view._announce("Open the current conversation privately before reviewing a recorded step.")
        return
    privacy = ReadReviewScope(window)
    try:
        position = view._capture_active(panel)
        if not position.record_id:
            view._announce("Select a recorded plan, step, command, change or error first.")
            return
        try:
            record = model.record(position.record_id)
        except KeyError:
            view._announce("Select a recorded plan, step, command, change or error first.")
            return
        text = explain_record(model, record.id)
        if not text:
            view._announce("Select a recorded plan, step, command, change or error first.")
            return

        def selected() -> bool:
            try:
                return bool(
                    current()
                    and privacy.valid
                    and not privacy.protected
                    and model.record(record.id) is record
                    and view._capture_active(panel).record_id == record.id
                )
            except (AttributeError, KeyError, RuntimeError):
                return False

        previous = wx.Window.FindFocus()
        if not selected():
            return
        completed = read_message_as_text(window, ChatMessage(1, 1, "Recorded explanation", text))
        if (
            completed
            and selected()
            and previous
            and window.IsDescendant(previous)
            and previous.IsShownOnScreen()
            and window.IsActive()
        ):
            previous.SetFocus()
    finally:
        privacy.close()


def install_learning_actions(view: Any, hooks: Any) -> None:
    from quill.core.ai.agent_window_menu import (
        LEARNING_PRESETS,
        PRACTICE_MENU,
        WHY_DID_IT,
        practice_labels,
    )

    menu = view._view_menu
    item = menu.Append(wx.ID_ANY, LEARNING_PRESETS)
    view.window.Bind(wx.EVT_MENU, lambda _: open_learning(view, hooks), item)
    item = menu.Append(wx.ID_ANY, WHY_DID_IT)
    view.window.Bind(wx.EVT_MENU, lambda _: explain_selected_record(view), item)
    practice = wx.Menu()
    guides = practice_guides(("classic", *view._panels))
    for guide, label in zip(guides, practice_labels(g.label for g in guides), strict=True):
        item = practice.Append(wx.ID_ANY, label)

        def run(_event: wx.CommandEvent, look=guide.look) -> None:
            current = ("classic", *view._panels)
            if look not in current:
                view._announce("That look is not available in this window.")
                return
            open_practice(view.window, look=look, supported=current, announce=view._announce)

        view.window.Bind(wx.EVT_MENU, run, item)
    menu.AppendSubMenu(practice, PRACTICE_MENU)
    install_first_run(view, hooks)


_ONBOARDING: set[int] = set()


def install_first_run(view: Any, hooks: Any) -> None:
    """Show only for a new, actually shown editor profile, once at a safe idle moment."""
    if hooks.settings.agent_first_run_seen:
        return

    def show_once() -> None:
        if (
            hooks.settings.agent_first_run_seen
            or view._closed
            or not view.window.IsShownOnScreen()
            or not can_switch_guided(view, "guided")
            or getattr(view.window, "_running", False)
            or getattr(view.window, "_busy", False)
        ):
            return
        identity = id(hooks.settings)
        if identity in _ONBOARDING:
            return
        _ONBOARDING.add(identity)
        try:
            open_learning(view, hooks, first_run=True)
        finally:
            _ONBOARDING.discard(identity)

    def shown(event: wx.ShowEvent) -> None:
        if event.GetEventObject() is view.window and event.IsShown():
            after_window_focus(show_once)
        event.Skip()

    view.window.Bind(wx.EVT_SHOW, shown)
    if view.window.IsShownOnScreen():
        after_window_focus(show_once)


def after_window_focus(show: Any) -> None:
    """Open the first-run chooser only after the task window has taken focus.

    EVT_SHOW fires inside ``Show()``, before the opener queues the window's own
    ``take_focus`` (``HostedAiMixin._show_ai_window``). Queued once, the chooser's
    modal loop ran that ``take_focus``, which activated the task window the
    modal had just disabled: the chooser was on screen, the foreground was a
    disabled frame, no control had focus and Escape did nothing (seen live in
    QUILL Lite, 2026-12-27). Queued twice, the window takes focus first and the
    chooser then opens over it and keeps the keyboard.
    """
    wx.CallAfter(wx.CallAfter, show)
