"""Keep a wx ID reserved for exactly as long as its command can fire (#4468).

A menu event carries an integer. Keeping just that integer lets wx hand the
same number to a different command. Keeping every WindowIDRef on the frame
instead exhausts the process-wide pool in a long-lived tray app.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from functools import wraps
from typing import Any


def pin_menu(menu: Any, *refs: object) -> None:
    """A popup owns its bindings. Keep the references on that menu, never on the frame."""
    held = getattr(menu, "_quill_menu_refs", None)
    if not isinstance(held, list):
        held = []
        menu._quill_menu_refs = held
    held.extend(refs)


def destroy_menu(menu: Any) -> None:
    """Release popup reservations only after wx has destroyed all menu bindings."""
    menus = [menu]
    for parent in menus:
        for item in parent.GetMenuItems():
            child = item.GetSubMenu()
            if child is not None:
                menus.append(child)
    menu.Destroy()
    for item in menus:
        if hasattr(item, "_quill_menu_refs"):
            item._quill_menu_refs = []


def keep_ids(host: Any, refs: Iterable[object]) -> None:
    """Collect rebuildable rows separately from commands installed once at startup."""
    pending = getattr(host, "_building_menu_ids", None)
    target = pending if pending is not None else host.__dict__.setdefault("_menu_id_refs", [])
    held = {id(ref) for ref in target}
    for ref in refs:
        if ref is not None and id(ref) not in held:
            held.add(id(ref))
            target.append(ref)


@contextmanager
def retaining_new_ids(host: Any, wx: Any) -> Iterator[None]:
    """Reserve every ID a menu build allocates, even one held only in a local.

    A row built with ``item_id = wx.NewIdRef()`` and a frame binding loses its
    reservation when the build returns, and wx may then hand the number to a
    different command. While ``rebuilt_menu_bar`` is collecting a generation,
    each reference is added to it, so it lives exactly as long as the bar.
    """
    original = wx.NewIdRef

    def new_id_ref(*args: Any, **kwargs: Any) -> Any:
        ref = original(*args, **kwargs)
        keep_ids(host, [ref])
        return ref

    wx.NewIdRef = new_id_ref
    try:
        yield
    finally:
        wx.NewIdRef = original


#: Rows the editor lists in two menus (Import / Convert, Watch Folder). A wx ID
#: names one row, so each listing owns its ID and both bind the same handler;
#: otherwise enabling or checking one would move the other.
EDITOR_TWICE_LISTED_IDS = (
    "_id_import_convert",
    "_id_import_convert_tools",
    "_id_watch_folder_toggle",
    "_id_watch_folder_settings",
    "_id_watch_folder_status",
    "_id_watch_folder_toggle_whisperer",
    "_id_watch_folder_settings_whisperer",
    "_id_watch_folder_status_whisperer",
)


def allocate_ids(host: Any, wx: Any, names: Iterable[str]) -> None:
    """Give *host* a fresh reference under each attribute name."""
    for name in names:
        setattr(host, name, wx.NewIdRef())


def _unbind(frame: Any, retiring: list[Any], live: list[Any]) -> None:
    """Disconnect only the previous owner's IDs, while their numbers are still reserved."""
    import wx

    keep = {int(ref) for ref in live}
    for key in {int(ref) for ref in retiring} - keep:
        if key == wx.ID_ANY:
            continue
        frame.Unbind(wx.EVT_MENU, id=key)
        frame.Unbind(wx.EVT_UPDATE_UI, id=key)


def rebuilt_menu_bar(build: Callable[[Any], None]) -> Callable[[Any], None]:
    """Replace the bar's reservation set as a unit, including rows from shared helpers.

    Both generations are live during construction. On failure before SetMenuBar
    the old commands still work. On success retire only the detached bar and
    its frame bindings. A shared, once-bound command keeps its own ID.
    """

    @wraps(build)
    def replace(host: Any) -> None:
        if not isinstance(getattr(host, "_menu_id_refs", None), list) or not hasattr(
            host.frame, "GetMenuBar"
        ):
            build(host)
            return
        frame = host.frame
        previous = frame.GetMenuBar()
        old = getattr(host, "_bar_menu_ids", [])
        current: list[Any] = []
        prior_state = host.__dict__.copy()
        windows = getattr(host, "_windows", None)
        window_maps = [
            (mapping, mapping.copy())
            for name in ("_window_menus", "_window_targets")
            if isinstance((mapping := getattr(windows, name, None)), dict)
        ]
        get_accelerators = getattr(frame, "GetAcceleratorTable", None)
        accelerators = get_accelerators() if callable(get_accelerators) else None
        prior_bind = frame.__dict__.get("Bind")
        original_bind = frame.Bind
        installed: list[tuple[Any, Any, tuple[Any, ...], dict[str, Any]]] = []

        def bind(event: Any, handler: Any, *args: Any, **kwargs: Any) -> Any:
            result = original_bind(event, handler, *args, **kwargs)
            installed.append((event, handler, args, kwargs))
            return result

        frame.Bind = bind
        host._building_menu_ids = current
        complete = False
        try:
            build(host)
            complete = True
        finally:
            if prior_bind is None:
                del frame.Bind
            else:
                frame.Bind = prior_bind
            if not complete and previous is frame.GetMenuBar():
                for event, handler, args, kwargs in reversed(installed):
                    frame.Unbind(event, *args, handler=handler, **kwargs)
                for mapping, prior in window_maps:
                    mapping.clear()
                    mapping.update(prior)
                if accelerators is not None:
                    frame.SetAcceleratorTable(accelerators)
                host.__dict__.clear()
                host.__dict__.update(prior_state)
            else:
                host._building_menu_ids = None
                host._bar_menu_ids = current
                _unbind(frame, old, current + host._menu_id_refs)
                # SetMenuBar detaches the previous bar. Some ports delete it too.
                if previous and previous is not frame.GetMenuBar():
                    previous.Destroy()

    return replace


def clear_recent_rows(menu: Any, wx: Any) -> None:
    """Remove menu bindings before their IDs can be handed to a new station."""
    for item_id in getattr(menu, "_quill_menu_refs", ()):
        menu.Unbind(wx.EVT_MENU, id=int(item_id))
    for item in list(menu.GetMenuItems()):
        menu.Delete(item)
    menu._quill_menu_refs = []


def popup_id(menu: Any, wx: Any) -> Any:
    """Reserve a row added by a helper that returns before PopupMenu is called."""
    ref = wx.NewIdRef()
    pin_menu(menu, ref)
    return ref


def show_status_actions(bar: Any, spec: Any, hide: Callable[[], Any]) -> None:
    """Keep the cell's own shortcuts and the frame alive while a status popup is open."""
    wx = bar._wx
    menu = wx.Menu()
    try:
        activate_id = popup_id(menu, wx)
        menu.Append(activate_id, "Activate")
        menu.Bind(wx.EVT_MENU, lambda _e: bar._activate(spec), id=activate_id)
        if spec.build_menu is not None:
            menu.AppendSeparator()
            spec.build_menu(menu)
        menu.AppendSeparator()
        hide_id = popup_id(menu, wx)
        menu.Append(hide_id, "Hide Status Bar")
        menu.Bind(wx.EVT_MENU, lambda _e: hide(), id=hide_id)
        target = next((c.button for c in bar._cells if c.spec.key == spec.key), None)
        (target or bar._panel).PopupMenu(menu)
    finally:
        destroy_menu(menu)


def build_editor_menu(host: Any, body: Callable[[], None]) -> None:
    """Run the editor's bar build as one generation (R3).

    Every ID the build allocates is reserved for as long as the bar that uses it,
    the old bar's handlers are unbound once the new one is in place, and a build
    that fails leaves the previous bar and its handlers working.
    """
    host.__dict__.setdefault("_menu_id_refs", [])

    @rebuilt_menu_bar
    def generation(owner: Any) -> None:
        with retaining_new_ids(owner, owner._wx):
            body()

    generation(host)
