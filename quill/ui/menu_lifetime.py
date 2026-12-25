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
        if (
            not isinstance(getattr(host, "_menu_id_refs", None), list)
            or not hasattr(host.frame, "GetMenuBar")
            # Already inside a generation (the shell wraps every app's build,
            # and Radio and Cast wrap theirs too): one generation, not two, or
            # the inner one's IDs would be dropped when the outer one finished.
            or getattr(host, "_building_menu_ids", None) is not None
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
                host.__dict__.pop("_menu_command_cache", None)  # new rows, new map
                _unbind(frame, old, current + host._menu_id_refs)
                # SetMenuBar detaches the previous bar. Some ports delete it too.
                if previous and previous is not frame.GetMenuBar():
                    previous.Destroy()

    return replace


def command_for_menu_id(host: Any, menu_id: object) -> str | None:
    """The command a menu row runs, from a map built once per bar (#2737).

    Every menu click used to rebuild the whole command-to-ID map (well over a
    thousand entries, through some twenty mixin overrides) and invert it, only
    to look up one number. The inverse is now kept for as long as the bar it
    describes: ``rebuilt_menu_bar`` starts a new ``_bar_menu_ids`` list for each
    bar, so a different list means different rows and the map is rebuilt. A
    host with no bar generation (a bare test double) is never cached.
    """
    generation = host.__dict__.get("_bar_menu_ids")
    cached = host.__dict__.get("_menu_command_cache")
    if cached is None or generation is None or cached[0] is not generation:
        mapping = {row: command for command, row in host._command_to_menu_id_map().items()}
        if generation is None:
            return mapping.get(menu_id)
        cached = (generation, mapping)
        host._menu_command_cache = cached
    found: str | None = cached[1].get(menu_id)
    return found


def menu_generation(build: Callable[[Any], None]) -> Callable[[Any], None]:
    """Run an app's whole bar build as one generation (the shell applies it).

    Every ID the build allocates is reserved exactly as long as the bar that
    uses it, whether a row pinned it or only held it in a local; the previous
    bar is destroyed and its handlers unbound once the new one is attached.
    Without this, each rebuild (a keymap edit, Simple and Advanced, a Quillin
    reload) kept the old generation forever: about 50 IDs a time in
    QuillVille, 85 in Quill Weather, from a pool of 30,000 per process.
    """
    if getattr(build, "_quill_menu_generation", False):
        return build

    @rebuilt_menu_bar
    def generation(host: Any) -> None:
        import wx

        with retaining_new_ids(host, wx):
            build(host)

    @wraps(build)
    def run(host: Any) -> None:
        host.__dict__.setdefault("_menu_id_refs", [])
        generation(host)

    run._quill_menu_generation = True  # type: ignore[attr-defined]
    return run


def replace_menu_bar(frame: Any, bar: Any) -> None:
    """Attach *bar* and destroy the bar it replaces.

    ``SetMenuBar`` only detaches the previous bar: wx leaves it, every native
    menu in it and every automatic ID its rows hold, alive until the process
    ends (measured: ten rows, ten IDs, every replacement).
    """
    current = getattr(frame, "GetMenuBar", None)
    previous = current() if callable(current) else None
    frame.SetMenuBar(bar)
    if not previous or previous is bar or previous is frame.GetMenuBar():
        return
    # The old rows' frame bindings go first, while their numbers are still
    # reserved: once the bar is destroyed wx may hand a number to a new row,
    # and a binding left behind would answer it with the old command.
    import wx

    live = set(_row_ids(bar))
    for key in set(_row_ids(previous)) - live:
        for event in (wx.EVT_MENU, wx.EVT_UPDATE_UI):
            for _ in range(8):  # one binding per call; a row rarely has two
                if not frame.Unbind(event, id=key):
                    break
    previous.Destroy()


def _row_ids(bar: Any) -> list[int]:
    """Every row's ID in *bar*, submenus included (separators have none worth unbinding)."""
    menus = [bar.GetMenu(index) for index in range(bar.GetMenuCount())]
    ids: list[int] = []
    for menu in menus:
        for item in menu.GetMenuItems():
            child = item.GetSubMenu()
            if child is not None:
                menus.append(child)
            elif not item.IsSeparator():
                ids.append(int(item.GetId()))
    return ids


def pin_window(window: Any, *refs: object) -> None:
    """A window built per use owns its rows: release them when it is destroyed.

    Pinning a peer window's rows on the app (``_keep_menu_ids``) kept every
    window's IDs until the app exited, one set per opening.
    """
    held = getattr(window, "_quill_window_refs", None)
    if not isinstance(held, list):
        held = []
        window._quill_window_refs = held
        import wx

        own = window.GetId()

        def released(event: Any) -> None:
            # By ID: a dying window's event object is a fresh wrapper, never
            # ``is window``, and a child's destroy can reach this handler too.
            event.Skip()
            if event.GetId() == own:
                held.clear()

        window.Bind(wx.EVT_WINDOW_DESTROY, released)
    held.extend(ref for ref in refs if ref is not None)


def release_with_frame(host: Any) -> None:
    """Give back every ID *host* reserved for its frame when that frame is destroyed.

    The host object can outlive its window (a cycle through a bound handler
    keeps it until a collection that may never come), and its reservations
    with it: 295 Player windows in one process emptied the pool (2026-12-24).
    """
    frame = getattr(host, "frame", None)
    bind = getattr(frame, "Bind", None)
    if not callable(bind):
        return
    import wx

    own = frame.GetId()

    def released(event: Any) -> None:
        event.Skip()
        if event.GetId() == own:  # the frame itself, not a child (see pin_window)
            for name in ("_menu_id_refs", "_bar_menu_ids"):
                refs = host.__dict__.get(name)
                if isinstance(refs, list):
                    refs.clear()

    bind(wx.EVT_WINDOW_DESTROY, released)


class MenuLifetimeMixin:
    """The app shell's menu IDs: one generation per bar, all freed with the frame.

    Every subclass's ``_build_menu_bar`` is wrapped in :func:`menu_generation`,
    so a rebuild -- a keymap edit, Simple and Advanced, a Quillin reload --
    releases the bar it replaces, its IDs and its frame bindings, instead of
    keeping every generation until wx runs out ("Out of window IDs" on exit,
    QuillVille and Quill Weather, 2026-12-24).
    """

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        build = getattr(cls, "_build_menu_bar", None)
        if callable(build):
            cls._build_menu_bar = menu_generation(build)  # type: ignore[attr-defined]

    def _init_menu_lifetime(self) -> None:
        """Start the frame's reservation list; it is emptied when the frame is destroyed."""
        self._menu_id_refs: list[object] = []
        release_with_frame(self)

    def _keep_menu_ids(self, *refs: object) -> None:
        """Reserve each ID as long as its binding, including during a bar replacement."""
        keep_ids(self, refs)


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
