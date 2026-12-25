"""Menus and Navigation (wordpress.md 9.9): the drag-and-drop parts, as lists.

A mixin of :class:`~quill.ui.wordpress_commands.WordPressCommands`, gathered
by :class:`~quill.ui.wordpress_admin_commands.WordPressAdminCommands`.

Menus and Navigation blocks share one window: :mod:`quill.core.wordpress.navigation`
loads either into the same tree and writes each back its own way. Each row
reads "Sessions, page, level 1, 3 of 7".
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Any

from quill.core.counted import plural
from quill.core.wordpress import navigation as nav
from quill.core.wordpress import site as wp
from quill.core.wordpress.menu_layout import keep_shape, put_shape
from quill.ui import wordpress_dialogs as dlg
from quill.ui.wordpress_confirmed import redraw
from quill.ui.wordpress_menu_steps import MenuSteps, Record
from quill.ui.wordpress_menu_twin import took_add, took_remove, twin
from quill.ui.wordpress_widget_commands import WordPressWidgetCommands

if TYPE_CHECKING:
    from quill.core.wordpress import sites as st


class _MenuData:
    """What the Menus window needs, read in one background task."""

    def __init__(self, api: Any, page_id: int) -> None:
        self.menus = nav.load_menus(api)
        self.locations = nav.load_locations(api)
        self.pages = _titles(api, "wp/v2/pages")
        self.posts = _titles(api, "wp/v2/posts")
        self.categories = [(t.id, t.name) for t in wp.list_terms(api, "category")]
        self.page_title = dict(self.pages).get(page_id, "") if page_id else ""


def _titles(api: Any, route: str) -> list[tuple[int, str]]:
    params: dict[str, object] = {"status": "publish", "_fields": "id,title"}
    return [
        (int(r.get("id", 0)), wp.rendered(r.get("title")) or "(untitled)")
        for r in api.iter_collection(route, params)
    ]


def _holder(location: nav.Location, menu: nav.Menu) -> str:
    if location.menu == menu.id:
        return "this menu"
    return "another menu" if location.menu else "empty"


class WordPressMenuCommands(WordPressWidgetCommands):  # widgets split out (GATE-11)
    # ------------------------------------------------------------------ #
    # Menus and Navigation

    def cmd_menus(
        self,
        page_id: int = 0,
        *,
        menu_id: int = 0,
        profile: st.SiteProfile | None = None,
        record: Record | None = None,
    ) -> None:
        """The Menus window. With *page_id*, first add that page to a menu the person picks.

        With *menu_id* (and the Workbench's *profile*), it opens that menu straight away:
        the Workbench's Arrange Items... on a menu row comes here to move items, and
        passes *record*, so each change is a step in its Change History (item 20).
        """
        if not page_id and not menu_id and self.workbench_door("wordpress.menus"):
            return  # the developer flag sends this door to the WordPress Workbench
        profile = profile or self.admin_site("Menus")
        if profile is None:
            return
        self.admin_load(
            profile,
            f"reading menus on {profile.name}",
            "menus",
            lambda api, _account: _MenuData(api, page_id),
            lambda api, _account, data: self._menus_ready(
                profile, api, data, page_id, menu_id, record
            ),
        )

    def _menus_ready(
        self,
        profile: st.SiteProfile,
        api: Any,
        data: _MenuData,
        page_id: int,
        menu_id: int,
        record: Record | None = None,
    ) -> None:
        if not data.menus:
            self.host.announce(
                f"{profile.name} has no menus or Navigation blocks yet. Make the first one in "
                "the site's editor; QUILL then lists and changes it here."
            )
            return
        # Menu History keeps each classic menu as read here, so a change can be undone (9.16).
        remember = getattr(self, "remember_menus", None)
        if remember is not None:
            remember(profile, data.menus)
        menu = next((m for m in data.menus if m.id == menu_id), None)
        if menu is None and len(data.menus) == 1:
            menu = data.menus[0]
        if menu is None:
            title = data.page_title or "this page"
            index = dlg.ask_choice(
                self.host.parent,
                self.host.show_modal,
                title="Add to Menu" if page_id else "Menus",
                prompt="&Menu:",
                rows=[m.spoken() for m in data.menus],
                help_text=(
                    f"Which menu to add {title} to."
                    if page_id
                    else "Which menu or Navigation block to open."
                ),
            )
            if index is None:
                return
            menu = data.menus[index]
        if page_id:
            node = nav.MenuNode(data.page_title or f"Page {page_id}", "page", page_id)
            self.site_job(
                "adding to the menu",
                lambda: nav.add_item(api, menu, node),
                lambda _n: f"{node.title} added to {menu.name} on {profile.name}, at the end.",
            )
        self._show_menu(profile, api, data, menu, record)

    def _show_menu(
        self,
        profile: st.SiteProfile,
        api: Any,
        data: _MenuData,
        menu: nav.Menu,
        record: Record | None = None,
    ) -> None:
        steps = MenuSteps(api, menu, record)  # Undo here, and in the Workbench (item 20)
        holder: dict[str, Any] = {}

        def rows() -> list[str]:
            return [r.spoken() for r in nav.rows(menu.nodes)]

        def change(doing: str, work: Any, said: str, landed: Any = None, shape: Any = None) -> None:
            """A change to the menu that the window shows once the site has it.

            Refused, the tree goes back to *shape* (how it stood before) and the
            window says so, and nothing is recorded for Undo (#4702 C110).
            """
            from quill.ui.wordpress_commands import failure_sentence

            before = shape if shape is not None else keep_shape(menu.nodes)

            def done(_result: object) -> None:
                if landed is not None:
                    landed()
                redraw(holder, rows)
                self.host.announce(said)

            def failed(exc: BaseException) -> None:
                menu.nodes = put_shape(before)
                redraw(holder, rows)
                self.host.announce(
                    f"{failure_sentence(exc)} {menu.name} is shown as it was before. If the "
                    "site kept part of the change, the next change you save here sets it right."
                )

            self.host.run_task(f"WordPress: {doing}", work, done, failed)

        def at(index: int | None) -> nav.MenuNode | None:
            found = nav.rows(menu.nodes)
            return found[index].node if index is not None and index < len(found) else None

        def details(index: int) -> str:
            node = at(index)
            if node is None:
                return ""
            if node.kind == "other":
                return (
                    f"{node.title}. QUILL keeps this block as it is; change it in the site editor."
                )
            where = node.url or (f"{node.kind} {node.object_id}" if node.object_id else "")
            return f"Name: {node.title}\nKind: {nav.KIND_NAMES.get(node.kind)}\nGoes to: {where}"

        def add(node: nav.MenuNode, name: str) -> None:
            # The worker changes and sends a twin; the shown tree gains the item
            # on this thread, once the site has it (#4712 row 7).
            trial, _none = twin(menu)
            sent = copy.copy(node)
            change(
                f"adding to {menu.name}",
                lambda: nav.add_item(api, trial, sent),
                f"{name} added to {menu.name}, at the end.",
                landed=lambda: took_add(menu, node, sent),
            )

        def adder(kind: str, choices: list[tuple[int, str]]) -> Any:
            def run(_index: int | None) -> object:
                if not choices:
                    self.host.announce(f"{profile.name} has no published {kind}s to add.")
                    return None
                picked = dlg.ask_choice(
                    self.host.parent,
                    self.host.show_modal,
                    title=f"Add {kind.title()} to {menu.name}",
                    prompt=f"&{kind.title()}:",
                    rows=[name for _i, name in choices],
                    help_text=f"The {kind} to add. It goes at the end; move it after.",
                )
                if picked is None:
                    return None
                object_id, name = choices[picked]
                node = nav.MenuNode(name, kind, object_id)
                add(node, name)
                return None

            return run

        def add_link(_index: int | None) -> object:
            url = dlg.ask_text(
                self.host.parent,
                self.host.show_modal,
                title=f"Add Link to {menu.name}",
                prompt="&Address:",
                help_text="The web address the menu item goes to, for example https://example.org.",
            )
            if not url or not url.strip():
                return None
            name = dlg.ask_text(
                self.host.parent,
                self.host.show_modal,
                title=f"Add Link to {menu.name}",
                prompt="&Name:",
                help_text="What the menu item says. Every item needs a name visitors can hear.",
            )
            if not name or not name.strip():
                self.host.announce("A menu item needs a name, so nothing was added.")
                return None
            node = nav.MenuNode(name.strip(), "link", url=url.strip())
            add(node, node.title)
            return None

        def rename(index: int | None) -> object:
            node = at(index)
            if node is None or node.kind == "other":
                return None
            name = dlg.ask_text(
                self.host.parent,
                self.host.show_modal,
                title="Rename Menu Item",
                prompt="&Name:",
                value=node.title,
                help_text="What the menu item says to visitors.",
            )
            if not name or not name.strip() or name.strip() == node.title:
                return None
            new, old = name.strip(), node.title

            def renaming() -> None:
                try:
                    nav.rename_item(api, menu, node, new)
                except BaseException:
                    node.title = old  # the site did not take it: the name it has stays
                    raise

            change(
                f"saving {menu.name}",
                renaming,
                f"Renamed to {new}.",
                landed=lambda: steps.renamed(node, old, new),
            )
            return None

        def mover(how: Any) -> Any:
            def run(index: int | None) -> object:
                node = at(index)
                if node is None:
                    return None
                before, shape = steps.kept(), keep_shape(menu.nodes)
                said = how(menu.nodes, node)
                if not said:
                    self.host.announce(f"{node.title} cannot move that way.")
                    return None
                # The row moves at once so the key can be pressed again; a refused
                # save puts it back and says so.
                change(
                    f"saving {menu.name}",
                    lambda: nav.save_menu(api, menu),
                    said,
                    landed=lambda: steps.moved(said, before),
                    shape=shape,
                )
                return rows()

            return run

        def remove(index: int | None) -> object:
            node = at(index)
            if node is None:
                return None
            moving = len(node.children)
            verb = "moves" if moving == 1 else "move"
            under = f" Its {plural(moving, 'item')} {verb} up into its place." if moving else ""
            if not dlg.confirm(
                self.host.parent,
                self.host.show_modal,
                title="Remove from Menu",
                message=(
                    f"Remove {node.title} from {menu.name} on {profile.name}? The page or link "
                    f"itself is not touched.{under}"
                ),
                yes_label=f"Remove {node.title}",
            ):
                return None
            before = steps.kept()
            trial, gone = twin(menu, node)
            if gone is None:
                return None

            def removed() -> None:
                took_remove(menu, node, trial)
                steps.removed(node, before)

            change(
                f"saving {menu.name}",
                lambda: nav.remove_item(api, trial, gone),
                f"{node.title} removed from {menu.name}.",
                landed=removed,
            )
            return None

        def undo(_index: int | None) -> object:
            # Off the UI thread, and the step is kept until the site has taken the
            # restore, so a failed Undo can be pressed again (#4709 row 18).
            said, restore = steps.newest()
            if restore is None:
                self.host.announce(said)
                return None
            shape = keep_shape(menu.nodes)
            done: list[str] = []

            def restoring() -> None:
                done.append(restore())

            def landed() -> None:
                steps.forget_newest()
                self.host.announce(done[-1])

            def refused(exc: BaseException) -> None:
                from quill.ui.wordpress_commands import failure_sentence

                menu.nodes = put_shape(shape)
                redraw(holder, rows)
                self.host.announce(
                    f"{failure_sentence(exc)} Nothing was undone; Undo is still there to try again."
                )

            self.host.run_task(
                "WordPress: undoing a menu change",
                restoring,
                lambda _r: (landed(), redraw(holder, rows)),
                refused,
            )
            return None

        def locations(_index: int | None) -> object:
            if not data.locations:
                self.host.announce(f"The theme on {profile.name} names no menu locations.")
                return None
            picked = dlg.ask_choice(
                self.host.parent,
                self.host.show_modal,
                title=f"Locations for {menu.name}",
                prompt="&Location:",
                rows=[f"{loc.name}, {_holder(loc, menu)}" for loc in data.locations],
                help_text=(
                    "Where the theme shows this menu. Choosing a location this menu is in takes "
                    "it out; choosing another puts it there."
                ),
            )
            if picked is None:
                return None
            chosen = data.locations[picked]
            slugs = [loc.slug for loc in data.locations if loc.menu == menu.id]
            leaving = chosen.slug in slugs
            slugs = [s for s in slugs if s != chosen.slug] if leaving else [*slugs, chosen.slug]

            def placed(_r: object) -> None:
                data.locations[picked] = nav.Location(
                    chosen.slug, chosen.name, 0 if leaving else menu.id
                )
                self.host.announce(
                    f"{menu.name} {'taken out of' if leaving else 'now shows in'} {chosen.name}."
                )

            self.background(  # type: ignore[attr-defined]
                "setting menu locations", lambda: nav.set_locations(api, menu, slugs), placed
            )
            return None

        def check(_index: int | None) -> object:
            def done(statuses: dict[int, str]) -> None:
                found = nav.problems(menu, statuses)
                if not found:
                    self.host.announce(f"{menu.name}: every item has a name and goes somewhere.")
                    return
                dlg.show_report(
                    self.host.parent,
                    self.host.show_modal,
                    title=f"Check {menu.name}",
                    text=f"{len(found)} problems in {menu.name}:\n\n" + "\n".join(found),
                    help_text="Menu items visitors cannot use: no name, or a dead link.",
                )

            self.background(  # type: ignore[attr-defined]
                f"checking {menu.name}", lambda: nav.target_statuses(api, menu), done
            )
            return None

        def other_menu(_index: int | None) -> object:
            others = [m for m in data.menus if m is not menu]
            if not others:
                self.host.announce(f"{menu.name} is the only menu on {profile.name}.")
                return None
            picked = dlg.ask_choice(
                self.host.parent,
                self.host.show_modal,
                title="Other Menu",
                prompt="&Menu:",
                rows=[m.spoken() for m in others],
                help_text="Which menu or Navigation block to open instead.",
            )
            if picked is None:
                return None
            chosen = others[picked]
            self.after_close(lambda: self._show_menu(profile, api, data, chosen))
            return dlg.CLOSE

        actions = [
            dlg.Action(
                "Add &Page...",
                "Add a page at the end of the menu.",
                adder("page", data.pages),
                needs_row=False,
            ),
            dlg.Action(
                "Add P&ost...",
                "Add a post at the end of the menu.",
                adder("post", data.posts),
                needs_row=False,
            ),
            dlg.Action(
                "Add &Category...",
                "Add a category's archive at the end of the menu.",
                adder("category", data.categories),
                needs_row=False,
            ),
            dlg.Action("Add &Link...", "Add a link to any web address.", add_link, needs_row=False),
            dlg.Action("&Rename...", "Change what the selected item says.", rename),
            dlg.Action(
                "Move &Up", "Move the selected item before the one above it.", mover(nav.move_up)
            ),
            dlg.Action(
                "Move Do&wn", "Move the selected item after the one below it.", mover(nav.move_down)
            ),
            dlg.Action(
                "Move &In", "Put the selected item under the one above it.", mover(nav.move_in)
            ),
            dlg.Action("Move Ou&t", "Move the selected item out one level.", mover(nav.move_out)),
            dlg.Action("Re&move...", "Take the selected item out of the menu.", remove),
            dlg.Action(
                "Un&do",
                "Undo the last change made in this window: a rename, a move or a removal.",
                undo,
                needs_row=False,
            ),
            dlg.Action(
                "C&heck Menu",
                "Find items with no name, and links to drafts or deleted pages.",
                check,
                needs_row=False,
            ),
            dlg.Action(
                "Other M&enu...", "Open another menu on this site.", other_menu, needs_row=False
            ),
        ]
        if menu.source == "classic":
            actions.insert(
                11,
                dlg.Action(
                    "Locatio&ns...",
                    "Choose where the theme shows this menu, such as the header or footer.",
                    locations,
                    needs_row=False,
                ),
            )
        kind = "menu" if menu.source == "classic" else "Navigation block"
        window = dlg.show_list_window(
            self.host.parent,
            self.host.show_modal,
            title=f"{menu.name}, {profile.name}",
            purpose=(
                f"The {kind} {menu.name} on {profile.name}, as a tree. Items under another "
                "item are a level deeper."
            ),
            list_label="Menu item&s:",
            list_help=(
                "Each item's name, what it goes to, its level, and its place among its neighbours."
            ),
            rows=rows(),
            window_holder=holder,
            details=details,
            actions=actions,
        )
        window.Destroy()
