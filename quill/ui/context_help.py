"""Context-sensitive help for QUILL (F1 = control help, Ctrl+F1 = user guide).

``ContextHelpMixin`` is mixed into ``MainFrame`` and any modal dialog that
wants F1 help. It tracks the last-focused control via ``EVT_CHILD_FOCUS``
(so F1 still works after the user opens a menu, which moves focus away from
the control), and shows a ``ContextHelpDialog`` with:

  1. The parent dialog's description (if the focused control lives inside a
     named dialog rather than the main frame).
  2. The specific help for the focused control.

Topic keys follow a convention that matches ``wx.Window.GetName()``:

- Main-frame controls: ``"main.<ctrl_name>"`` e.g. ``"main.search_text"``
- Preference panel controls: ``"prefs.<ctrl_name>"`` e.g. ``"prefs.theme"``
- Dialog controls: ``"<dialog_name>.<ctrl_name>"`` e.g. ``"ai.provider"``

The mixin reads topics through the global ``HelpRenderer`` (loaded once at
app start via ``ContextHelpMixin._init_context_help()``).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

import wx

from quill.core.help import HelpRenderer, HelpTopic
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading
from quill.ui.spoken_name import set_spoken_name

_log = logging.getLogger(__name__)

_renderer: HelpRenderer | None = None
_renderer_lock = threading.Lock()


def _get_renderer() -> HelpRenderer:
    global _renderer
    with _renderer_lock:
        if _renderer is None:
            _renderer = HelpRenderer.from_file()
    return _renderer


def warm_help_topics() -> bool:
    """Force ``HelpRenderer.from_file()`` to run once and cache the topics.

    Called from :meth:`MainFrame._run_deferred_startup_tasks` so the first
    ``F1`` / ``Shift+F1`` press is instant.  The first call to
    ``_get_renderer()`` reads ``topics.json`` synchronously and decodes all
    entries; on a cold machine + AV scan this can take several hundred
    milliseconds, which is enough to trip the ``wx`` heartbeat watchdog
    while a modal is open (#179).

    Returns ``True`` on success, ``False`` if the topics file is missing or
    corrupt.  Never raises — a corrupt ``topics.json`` must not break
    startup; the dialog will fall back to a "no help available" topic.
    """
    try:
        _get_renderer()
        return True
    except Exception:
        _log.exception(
            "warm_help_topics: HelpRenderer.from_file() failed; help will lazy-load on first F1"
        )
        return False


def _find_named_ancestor_dialog(ctrl: wx.Window) -> wx.Window | None:
    """Walk up the parent chain to find the nearest named dialog."""
    parent = ctrl.GetParent()
    while parent is not None:
        if isinstance(parent, wx.Dialog) and parent.GetName():
            return parent
        parent = parent.GetParent()
    return None


def describe_focused(ctrl: wx.Window | None) -> tuple[HelpTopic | None, HelpTopic]:
    """Return ``(dialog_topic_or_None, control_topic)`` for *ctrl*.

    The first element is the parent dialog's topic (for context); the second
    is the specific control's topic (or a generic fallback if none exists).
    """
    renderer = _get_renderer()

    if ctrl is None:
        return None, HelpTopic(
            id="",
            title="No control focused",
            body="Move focus to a control and press F1 for help on that item.",
        )

    from quill.ui.accessible_group import radio_box_of

    # A GroupedRadioBox's choices answer to the box's topic, as a wx.RadioBox did.
    ctrl_name = (radio_box_of(ctrl) or ctrl).GetName()

    dialog = _find_named_ancestor_dialog(ctrl)
    dialog_topic: HelpTopic | None = None
    if dialog is not None:
        dialog_name = dialog.GetName()
        topic_key = f"{dialog_name}.{ctrl_name}"
        dialog_topic = renderer.get(dialog_name)
        ctrl_topic = renderer.get_or_missing(topic_key)
    else:
        ctrl_topic = renderer.get_or_missing(ctrl_name)

    return dialog_topic, ctrl_topic


def _compose_help_text(dialog_topic: HelpTopic | None, ctrl_topic: HelpTopic) -> str:
    """Build the full text string that the help TextCtrl displays.

    Combining context and control help into ONE text block means the screen
    reader reads everything in a single pass when focus arrives on the
    TextCtrl at dialog open — no silent header elements above the fold.

    **The focused control comes first.** F1 is asked about the control the
    person is standing on, so that answer is the first thing heard; what the
    whole window is for follows, under "In this window:", for whoever reads
    on. Until 2026-12-23 the window led, and a listener heard a paragraph
    about the window before a word about the field and took F1 for generic.
    """
    lines: list[str] = []
    lines.append(ctrl_topic.title)
    lines.append("")
    lines.append(ctrl_topic.body)
    if ctrl_topic.keystrokes:
        lines.append("")
        lines.append("Keyboard shortcuts:")
        lines.extend(f"  {k}" for k in ctrl_topic.keystrokes)
    if ctrl_topic.see_also:
        lines.append("")
        lines.append(f"See also: {', '.join(ctrl_topic.see_also)}")
    if dialog_topic is not None:
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f"In this window: {dialog_topic.title}")
        lines.append(dialog_topic.body)
    return "\n".join(lines)


class ContextHelpDialog(wx.Dialog):
    """Modal dialog that shows context help for a single focused control.

    All content — the parent-dialog description (when present) and the
    control-specific help — is rendered into a single read-only TextCtrl
    that receives focus when the dialog opens.  This ensures a screen
    reader announces the complete text in one pass rather than silently
    skipping StaticText elements that precede the first focusable widget.

    Screen-reader experience on open:
      1. SR announces: "Help: <ctrl title>, dialog"
      2. Focus arrives on the TextCtrl
      3. SR reads: "<ctrl title>  <ctrl body>  Keyboard shortcuts: ...  ---
                    [In this window: <name>] <window desc>"
      4. Tab / Shift+Tab cycles to Close (and optional Open User Guide)
      5. Escape or Enter on Close dismisses
    """

    def __init__(
        self,
        parent: wx.Window,
        dialog_topic: HelpTopic | None,
        ctrl_topic: HelpTopic,
        user_guide_opener: Callable[..., None] | None = None,
        guide_label: str = "",
    ) -> None:
        # Title = "Help: <ctrl title>" so the SR announces context immediately.
        super().__init__(
            parent,
            title=f"Help: {ctrl_topic.title}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="context_help",
        )
        self._user_guide_opener = user_guide_opener
        # F1 inside the help must not stack a second help window describing the
        # read-only help field (#2730); the dialog_contract F1 hook skips it.
        self._quill_owns_f1 = True
        # A window with a guide of its own (the GitHub windows' GitHub Guide)
        # names it here; otherwise the button is the user guide's, when the
        # topic names a section of it.
        self._guide_label = guide_label if user_guide_opener is not None else ""
        self._ctrl_topic = ctrl_topic
        self._body_text = self._build_ui(dialog_topic, ctrl_topic)
        self.SetMinSize(dip_size(self, 440, 220))
        size_window_for_reading(self)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        # Explicitly focus the TextCtrl so the SR reads all content on open.
        self._body_text.SetFocus()

    def _build_ui(self, dialog_topic: HelpTopic | None, ctrl_topic: HelpTopic) -> wx.TextCtrl:
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        # Single TextCtrl containing dialog context + control help.
        # It is the FIRST focusable control so the SR reads it on dialog open.
        combined = _compose_help_text(dialog_topic, ctrl_topic)
        body_text = reading_field(panel, value=combined, name="Help text", rich=True, urls=True)
        set_spoken_name(body_text, "Help text")
        add_reading_field(sizer, body_text, border=12)

        btn_sizer = wx.StdDialogButtonSizer()
        close_btn = wx.Button(panel, wx.ID_OK, label="Close")
        close_btn.SetDefault()
        btn_sizer.AddButton(close_btn)

        guide_label = self._guide_label or (
            "Open User Guide" if ctrl_topic.user_guide_section else ""
        )
        if guide_label:
            guide_btn = wx.Button(panel, wx.ID_HELP, label=guide_label)
            btn_sizer.AddButton(guide_btn)
            guide_btn.Bind(wx.EVT_BUTTON, self._on_open_guide)

        btn_sizer.Realize()
        sizer.Add(btn_sizer, flag=wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, border=8)

        panel.SetSizer(sizer)
        close_btn.Bind(wx.EVT_BUTTON, lambda _: self.EndModal(wx.ID_OK))
        return body_text

    def _on_open_guide(self, _: wx.CommandEvent) -> None:
        self.EndModal(wx.ID_HELP)
        if self._user_guide_opener is not None:
            self._user_guide_opener(self._ctrl_topic.user_guide_section)


def quill_window_purpose(title: str) -> str:
    """QUILL's F1 closing paragraph for a window it shares with its siblings.

    QUILL's own dialogs answer F1 from ``topics.json``; the windows it opens
    from shared modules -- Release Channel, the hosted AI, Windows dictation,
    Spelling Announcements, the WordPress and Forms windows QuillPress shares --
    take their paragraph from the catalogue that already gates them, so QUILL
    does not keep a second copy to drift. Anything else answers ``""``, and F1
    falls back to the window's own help text, then to the generic paragraph.
    """
    from quill.core import lite_surface_help
    from quill.core.updater.profiles import PROFILES
    from quill.core.updater.wording import window_titles

    stripped = title.strip()
    channel = window_titles(PROFILES["quill"].display_name).get(stripped)
    if channel:
        return channel
    if stripped in lite_surface_help.SHARED_WITH_QUILL:
        return lite_surface_help.purpose_for_title(stripped)
    from quill.core.wordpress.surface_help import shared_purpose

    wordpress = shared_purpose(stripped)  # the WordPress and Forms windows QuillPress shares
    if wordpress:
        return wordpress
    from quill.core.windows_dictation.surface_help import PROGRESS_PREFIX_PURPOSES

    for prefix, purpose in PROGRESS_PREFIX_PURPOSES:  # "Progress - QUILL"
        if stripped.startswith(prefix):
            return purpose
    return ""


class ContextHelpMixin:
    """Mixin for MainFrame and dialogs that want F1 context help.

    Add to the MRO before wx.Frame / wx.Dialog and call
    ``_init_context_help()`` in ``__init__`` after the window is built.

    Binds ``EVT_CHILD_FOCUS`` so focus moves away when menus open do not
    clear the remembered last-focused control.

    For classes that are wx.Window subclasses, ``_help_frame`` returns
    ``self``.  MainFrame (which wraps a ``self.frame`` rather than
    inheriting from wx.Frame) overrides this property to return
    ``self.frame``.
    """

    @property
    def _help_frame(self) -> wx.Window:
        return self  # type: ignore[return-value]

    def _init_context_help(self) -> None:
        self._last_focused_ctrl: wx.Window | None = None
        self._help_frame.Bind(wx.EVT_CHILD_FOCUS, self._on_child_focus_for_help)
        # Family-wide F1 (2026-08-23): install the wx help provider --
        # SetHelpText silently stores NOTHING without one (measured), so every
        # help text ever written here was dead -- and register the shared
        # generic handler the dialog contract binds on every dialog it shows.
        # QUILL's own topic-based F1 keeps the main frame (bound above via the
        # menu path) and any dialog marked ``_quill_owns_f1`` (the Preferences
        # hub, the Command Palette); everything else gains F1 for free.
        from quill.ui import app_context_help

        app_context_help.activate(quill_window_purpose)

    def _on_child_focus_for_help(self, event: wx.ChildFocusEvent) -> None:
        win = event.GetWindow()
        if win is not None and not isinstance(win, (wx.Panel, wx.StaticBox)):
            self._last_focused_ctrl = win
        event.Skip()

    def _with_live_keystrokes(self, topic: HelpTopic) -> HelpTopic:
        """*topic* with the key it is bound to *now*, when it names a command.

        ``topics.json`` records the default key (a test keeps it equal to
        ``DEFAULT_KEYMAP``), but a person who rebinds a command must hear the
        key they chose, the same one the menu shows. Topics that are not
        commands keep their authored keystrokes.
        """
        commands = getattr(self, "commands", None)
        get = getattr(commands, "get", None)
        if not topic.id or not callable(get):
            return topic
        try:
            if get(topic.id) is None:
                return topic
            binding = commands.keybinding_for(topic.id)  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001 - help must never fail over a key label
            return topic
        from dataclasses import replace

        from quill.core.keymap_format import format_binding_for_display

        prefix = getattr(getattr(self, "settings", None), "quill_key_binding", None)
        live = [format_binding_for_display(binding, prefix=prefix)] if binding else []
        return replace(topic, keystrokes=live)

    def _open_guide_from_help(
        self, user_guide_opener: Callable[..., None] | None, section: str | None
    ) -> None:
        """Open the guide **once**, after the help window has gone (#3672).

        The dialog is given no opener of its own here: handed the same one, its
        button opened the guide and then this side opened it again on seeing
        ``ID_HELP`` -- two browser tabs and the outcome spoken twice. One side
        owns the launch, and it is this one because the help window is already
        destroyed, so the launch does not race a closing modal for focus.

        The opener reports its own outcome (QUILL's goes through
        ``_set_status``, which speaks and brailles). Only a launch that
        *raises* is reported here, on that same path, so a failure is a
        sentence rather than a silent return from F1.
        """
        if user_guide_opener is None:
            return
        try:
            user_guide_opener(section)
        except Exception as error:  # noqa: BLE001 - help must never fail unheard
            report = getattr(self, "_set_status", None)
            if callable(report):
                report(f"Could not open user guide: {error}")

    def show_control_help(self, user_guide_opener: Callable[..., None] | None = None) -> None:
        """Show the F1 context-help dialog for the currently focused control.

        Shows two sections:
        1. A description of the parent dialog (for orientation).
        2. Specific help for the focused control.
        """
        ctrl = wx.Window.FindFocus() or self._last_focused_ctrl  # type: ignore[attr-defined]
        dialog_topic, ctrl_topic = describe_focused(ctrl)
        ctrl_topic = self._with_live_keystrokes(ctrl_topic)
        dlg = ContextHelpDialog(
            self._help_frame,
            dialog_topic=dialog_topic,
            ctrl_topic=ctrl_topic,
        )
        result = self._show_modal_dialog(dlg, "Context Help")
        dlg.Destroy()
        if result == wx.ID_HELP:
            self._open_guide_from_help(user_guide_opener, ctrl_topic.user_guide_section)

    def show_topic_help(
        self, topic_id: str, user_guide_opener: Callable[..., None] | None = None
    ) -> None:
        """Show the context-help dialog for a specific topic id.

        Used when the focused control has no help-topic name of its own but maps
        to a known topic — e.g. F1 in the main document window resolving to the
        ``main.editor`` topic without giving the editor an unfriendly accessible
        name.
        """
        renderer = _get_renderer()
        ctrl_topic = renderer.get(topic_id) or renderer.get_or_missing(topic_id)
        ctrl_topic = self._with_live_keystrokes(ctrl_topic)
        dlg = ContextHelpDialog(
            self._help_frame,
            dialog_topic=None,
            ctrl_topic=ctrl_topic,
        )
        result = self._show_modal_dialog(dlg, "Context Help")
        dlg.Destroy()
        if result == wx.ID_HELP:
            self._open_guide_from_help(user_guide_opener, ctrl_topic.user_guide_section)
