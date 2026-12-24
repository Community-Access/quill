"""F1 anywhere, in every Quill app: focused control + window purpose.

Quill Radio built this experience first (2026-08-23) and the family inherited
it the same day: press F1 on any control, in any window, and a help window
opens carrying the control under focus first and then the purpose of the
surface you are standing in (control first since 2026-12-23: F1 is asked
about the control, so its answer is heard first) -- one read-only,
multi-line text field a screen reader reads in a single pass, the same
:class:`quill.ui.context_help.ContextHelpDialog` QUILL's editor shows.

The answer composes from three layers, each with a graceful floor:

1. **The window's purpose** -- resolved by the app's registered
   ``purpose_for_title`` callable (Radio's authored, gated catalogue in
   :mod:`quill.core.radio.surface_help`). Where that answers only a generic
   paragraph, the window's own ``SetHelpText`` is the purpose; failing that,
   :data:`quill.core.control_help.GENERIC_PURPOSE`.
2. **The control's own help** -- ``SetHelpText`` where authored, else its
   accessible name, which across this family is usually a teaching sentence.
3. **How to drive its kind** -- one role sentence per wx class, from
   :func:`quill.core.control_help.role_usage`.

The help window shows layers 2 and 3 first and the window's purpose last,
under "In this window:" (``context_help._compose_help_text``).

A list or tree can add one more paragraph, about its **selected row** right
now (FUX-10, :func:`set_selection_help`): what Enter does on this row, and what
is greyed for it and why. It is asked only when F1 is pressed.

**Wiring is central.** :func:`activate` registers a handler with
``dialog_contract.set_context_help_handler``; the contract's two show paths
bind F1 on every window they open, which -- by the existing dialog gate -- is
every window. ``AppShellFrame`` activates for all the standalone apps, so a
new app on the shell answers F1 on day one, help strings or not. Main frames
(which no show path wraps) bind directly via :func:`install`.

One load-bearing line: ``SetHelpText`` is a **no-op** until a
``wx.HelpProvider`` exists (measured: without one, ``GetHelpText`` answers
""). :func:`ensure_help_provider` installs ``wx.SimpleHelpProvider``, turning
every help text already written across the family from dead code into live
help.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core import control_help

#: wx default window names that identify nothing -- never worth showing.
#: Measured with wxPython (``GetName()`` of an unnamed control), not guessed:
#: a name missing here becomes the F1 heading, so the reader says
#: "searchCtrl" where it should fall back to the role sentence (#2731).
#: Generic windows (panel, splitter) also answer their name from
#: ``GetLabel()``, so :func:`_clean_label` filters through this set too.
_DEFAULT_WX_NAMES = frozenset({
    "button",
    "check",
    "choice",
    "comboBox",
    "datectrl",
    "dialog",
    "frame",
    "gauge",
    "groupBox",
    "listBox",
    "listCtrl",
    "notebook",
    "panel",
    "radioBox",
    "radioButton",
    "scrolledpanel",
    "searchCtrl",
    "slider",
    "spinButton",
    "splitterWindow",
    "staticBitmap",
    "staticLine",
    "staticText",
    "text",
    "treeCtrl",
    "wxSpinCtrl",
    "wxSpinCtrlDouble",
})

#: The app's window-purpose resolver (title -> paragraph). Registered by
#: :func:`activate`; the generic fallback keeps F1 honest before an app has
#: authored its catalogue.
_purpose_resolver: Callable[[str], str] | None = None

#: Windows whose F1 answer also offers a guide of their own: (does this title
#: belong to it, the button's label, what the button opens). The GitHub windows
#: register the GitHub Guide here (:mod:`quill.ui.guide_opener`), so their own
#: code needs no F1 change.
_guide_routes: list[tuple[Callable[[str], bool], str, Callable[[], None]]] = []


def register_guide_route(
    matches: Callable[[str], bool], label: str, opener: Callable[[], None]
) -> None:
    """Offer *label* (opening *opener*) in F1 for every window *matches* accepts.

    A later registration for the same label replaces the earlier one, so an
    app that registers at startup twice does not get two buttons.
    """
    _guide_routes[:] = [route for route in _guide_routes if route[1] != label]
    _guide_routes.append((matches, label, opener))


def guide_route_for(title: str) -> tuple[str, Callable[[], None]] | None:
    """(label, opener) of the guide F1 offers for a window titled *title*."""
    for matches, label, opener in _guide_routes:
        try:
            if matches(title):
                return label, opener
        except Exception:  # noqa: BLE001 - a bad predicate must not kill F1
            continue
    return None


#: The attribute a list or tree carries when F1 should also describe its
#: selected row (FUX-10). Set by :func:`set_selection_help`.
_SELECTION_HELP = "_quill_selection_help"


def set_selection_help(control: Any, describe: Callable[[], str]) -> None:
    """F1 on *control* also says what its selected row is, right now.

    *describe* runs only when F1 is pressed, never on selection, so arrowing
    the list computes and says nothing new (GATE-13). It answers "" when the
    list's own help already covers the row.
    """
    setattr(control, _SELECTION_HELP, describe)


def selection_help_of(control: Any) -> str:
    """What *control*'s registered describer says about its selection, or ""."""
    describe = getattr(control, _SELECTION_HELP, None)
    if not callable(describe):
        return ""
    try:
        text = describe()
    except Exception:  # noqa: BLE001 - a describer bug must not kill F1
        return ""
    return text.strip() if isinstance(text, str) else ""


def ensure_help_provider(wx: Any = None) -> None:
    """Install ``wx.SimpleHelpProvider`` once, so ``SetHelpText`` stores text.

    Without a provider every ``SetHelpText`` in the app silently stores
    nothing and ``GetHelpText`` answers "" -- measured, not assumed. Idempotent
    and safe to call before any window exists.
    """
    if wx is None:
        import wx as wx_module

        wx = wx_module
    if wx.HelpProvider.Get() is None:
        wx.HelpProvider.Set(_quiet_provider(wx))


#: The provider object, kept alive here as well as by wx.
_PROVIDER: Any = None


def _quiet_provider(wx: Any) -> Any:
    """A ``SimpleHelpProvider`` that stores help text and never pops it up.

    wx answers its own help event (Windows sends one for F1) by showing the
    focused control's -- or its window's -- help text in an HTML Help popup.
    Every F1 here is already answered by the family help window
    (:func:`show_help`), so the popup was a second answer on top of the first,
    and it took the keyboard focus: the nightly UIA run found focus on a
    popup holding Progress Settings' help text instead of in the help window.
    ``ShowHelp`` reporting the event handled is what stops wx showing it.
    """
    global _PROVIDER

    class _QuietHelpProvider(wx.SimpleHelpProvider):  # type: ignore[misc, name-defined]
        def ShowHelp(self, window: Any) -> bool:  # noqa: N802 - wx's name
            return True

        def ShowHelpAtPoint(self, window: Any, point: Any, origin: Any) -> bool:  # noqa: N802
            return True

    try:
        _PROVIDER = _QuietHelpProvider()
    except Exception:  # noqa: BLE001 - a stand-in wx: the plain provider
        _PROVIDER = wx.SimpleHelpProvider()
    return _PROVIDER


def purpose_for_title(title: str) -> str:
    """The registered app's purpose for *title*, never empty."""
    shared = shared_release_purpose(title)
    if shared:
        return shared
    if _purpose_resolver is not None:
        try:
            purpose = _purpose_resolver(title)
            if purpose:
                return purpose
        except Exception:  # noqa: BLE001 - a resolver bug must not kill F1
            pass
    return control_help.GENERIC_PURPOSE


def is_generic_purpose(purpose: str) -> bool:
    """True when *purpose* is a floor paragraph rather than an authored one.

    Either the family floor (:data:`control_help.GENERIC_PURPOSE`) or the
    registered resolver's own ``GENERIC_PURPOSE`` ("A QuillPress window. Tab
    moves..."), found on the module the resolver lives in.
    """
    if purpose == control_help.GENERIC_PURPOSE:
        return True
    import sys

    module = sys.modules.get(str(getattr(_purpose_resolver, "__module__", "") or ""))
    return purpose == getattr(module, "GENERIC_PURPOSE", None)


def _window_help(top: Any) -> str:
    """The help text a window set on itself (``self.SetHelpText(purpose)``), or ""."""
    get_help = getattr(top, "GetHelpText", None)
    text = get_help() if callable(get_help) else ""
    return text.strip() if isinstance(text, str) else ""


def shared_release_purpose(title: str) -> str:
    """The release-channel dialog purpose, independent of the host app."""
    from quill.core.updater.profiles import PROFILES
    from quill.core.updater.wording import window_titles

    for profile in PROFILES.values():
        purpose = window_titles(profile.display_name).get(title, "")
        if purpose:
            return purpose
    return ""


def _top_level_of(window: Any, wx: Any) -> Any:
    """The frame or dialog *window* ultimately lives on (or *window* itself)."""
    current = window
    while current is not None:
        if isinstance(current, (wx.Frame, wx.Dialog)):
            return current
        parent = getattr(current, "GetParent", None)
        current = parent() if callable(parent) else None
    return window


def _clean_label(control: Any) -> str:
    """The control's visible label, minus mnemonics and menu-style suffixes."""
    get_label = getattr(control, "GetLabel", None)
    label = get_label() if callable(get_label) else ""
    if not isinstance(label, str) or label in _DEFAULT_WX_NAMES:
        return ""
    return label.replace("&", "").split("\t")[0].strip()


def _accessible_name(control: Any) -> str:
    from quill.ui.accessible_group import radio_box_of

    # A GroupedRadioBox's choices are named by the box, as a wx.RadioBox was.
    control = radio_box_of(control) or control
    get_name = getattr(control, "GetName", None)
    name = get_name() if callable(get_name) else ""
    if not isinstance(name, str) or name in _DEFAULT_WX_NAMES:
        return ""
    return name.strip()


def _help_text_of(control: Any, top: Any) -> str:
    """The nearest authored help text at or above *control* (up to *top*)."""
    current = control
    while current is not None:
        get_help = getattr(current, "GetHelpText", None)
        text = get_help() if callable(get_help) else ""
        if isinstance(text, str) and text.strip():
            return text.strip()
        if current is top:
            return ""
        parent = getattr(current, "GetParent", None)
        current = parent() if callable(parent) else None
    return ""


def _heading_from(label: str, name: str) -> str:
    """A short heading for the help window's title bar.

    This family's accessible names are whole teaching sentences ("Station
    sources; expand one to browse..."); the heading takes the first clause and
    the body keeps the full sentence, so the title stays speakable at a
    glance.
    """
    text = label or name or "This control"
    for separator in (";", " -- ", ". "):
        if separator in text:
            text = text.split(separator, 1)[0]
            break
    return text.strip().rstrip(".") or "This control"


def topics_for(window: Any, wx: Any = None) -> tuple[Any, Any]:
    """The ``(surface_topic, control_topic)`` pair F1 shows for *window*.

    Pure composition over live widget state, split from the dialog so a test
    can assert the words without running a modal loop. Never returns an empty
    control topic: name, help and role compose so something true is always
    said.
    """
    if wx is None:
        import wx as wx_module

        wx = wx_module
    from quill.core.help import HelpTopic

    focused = wx.Window.FindFocus()
    top = _top_level_of(focused if focused is not None else window, wx)
    get_title = getattr(top, "GetTitle", None)
    title = (get_title() if callable(get_title) else "") or "This window"
    purpose = purpose_for_title(title)
    # The safety net (2026-12-23): a window no catalogue knows, but which says
    # what it is for on itself -- the shared WordPress dialogs take their
    # purpose from the caller and set it there -- answers with that, not the
    # generic paragraph. An authored purpose is never replaced.
    own = _window_help(top) if is_generic_purpose(purpose) else ""
    surface_topic = HelpTopic(id="", title=title, body=own or purpose)

    if focused is None:
        control_topic = HelpTopic(
            id="",
            title="No control focused",
            body="Move focus to a control and press F1 for help on that item.",
        )
        return surface_topic, control_topic

    label = _clean_label(focused)
    name = _accessible_name(focused)
    heading = _heading_from(label, name)
    help_text = _help_text_of(focused, top)
    if own and help_text == own:
        help_text = ""  # inherited from the window: already said as its purpose
    body = control_help.compose_control_body(
        accessible_name="" if name == heading else name,
        help_text=help_text,
        usage=control_help.role_usage(type(focused).__name__),
        selection=selection_help_of(focused),
    )
    control_topic = HelpTopic(id="", title=heading, body=body)
    return surface_topic, control_topic


def show_help(window: Any) -> None:
    """F1: show the context-help window for wherever focus is in *window*.

    Reuses QUILL's :class:`ContextHelpDialog` -- the same multi-line,
    read-only text field, focused on open so a screen reader reads the whole
    answer in one pass -- shown through the dialog contract like every other
    modal. Never raises: a help window that crashes the app answers the
    question nobody asked.
    """
    try:
        import wx

        from quill.ui.context_help import ContextHelpDialog
        from quill.ui.dialog_contract import show_modal_dialog

        ensure_help_provider(wx)
        surface_topic, control_topic = topics_for(window, wx)
        top = _top_level_of(wx.Window.FindFocus() or window, wx)
        route = guide_route_for(str(surface_topic.title))
        label, opener = route if route is not None else ("", None)
        dlg = ContextHelpDialog(
            top,
            dialog_topic=surface_topic,
            ctrl_topic=control_topic,
            user_guide_opener=(lambda _section=None: opener()) if opener else None,
            guide_label=label,
        )
        try:
            show_modal_dialog(dlg, "Context Help")
        finally:
            dlg.Destroy()
    except Exception:  # noqa: BLE001 - help must never take the window down
        return


def activate(purpose_for_title_fn: Callable[[str], str] | None = None) -> None:
    """Turn F1 help on for the whole app (call once at startup).

    Installs the help provider (making every ``SetHelpText`` live), remembers
    the app's window-purpose resolver (or keeps the generic fallback), and
    registers :func:`show_help` with the dialog contract, whose two show
    paths bind F1 on every surface that opens. New dialogs inherit F1 by
    construction: the dialog gate already forces them through those paths.
    """
    global _purpose_resolver
    from quill.ui import dialog_contract

    if purpose_for_title_fn is not None:
        _purpose_resolver = purpose_for_title_fn
    ensure_help_provider()
    dialog_contract.set_context_help_handler(show_help)


def install(window: Any, wx: Any = None) -> None:
    """Bind F1 on *window* directly (for a main frame, which no show path
    wraps). Every other key falls through untouched."""
    if wx is None:
        import wx as wx_module

        wx = wx_module

    def _on_char_hook(event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_F1 and not event.HasAnyModifiers():
            show_help(window)
            return
        event.Skip()

    window.Bind(wx.EVT_CHAR_HOOK, _on_char_hook)
