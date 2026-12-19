"""Keyboard access to recent locations, saved views and handoffs."""

from __future__ import annotations

from typing import Any

from quill.core.github import handoffs
from quill.core.github.list_order import sort_store_key
from quill.core.workbench.menus import all_rows


def find_action(host: Any) -> None:
    from quill.ui.dialog_contract import show_modal_dialog
    from quill.ui.searchable_picker import choose_searchable_option

    found = {}
    for menu, row in all_rows(host.menu):
        if row.command_id.endswith(".navigation_tools") or not host.frame.can_run(row.command_id):
            continue
        label = f"{menu.title}, {row.label}".replace("&", "")
        if label in found:
            label += f" ({row.command_id})"
        found[label] = row.command_id
    if not found:
        host._say("Select another row to find available actions.")
        return
    choice = choose_searchable_option(
        host.frame._wx,
        host.frame.frame,
        show_modal_dialog,
        {},
        title="Find an Action",
        prompt="Words in the action name",
        dialog_label="Find an Action",
        initial_choices=list(found),
        search_callback=lambda query: [
            label
            for label in found
            if all(word in label.casefold() for word in query.casefold().split())
        ],
    )
    if choice and host.frame.can_run(found[choice]):
        host.frame.run(found[choice])


def _view(host: Any, save: bool) -> None:
    frame = host.frame
    node = frame.node(frame.current)
    if not node.loader:
        host._say("Choose a list before using saved views.")
        return
    account = host._account_key()
    key = str((frame.current.template, frame.current.key, frame.current.instance))
    columns = "workbench:" + node.loader
    order = sort_store_key(node.loader)
    if save:
        name = host._ask_text("Save View", "New name for these columns, sort and filter:")
        if name:
            settings = host._saved().columns
            handoffs.store_view(
                account,
                key,
                name,
                {
                    "columns": settings.get(columns, []),
                    "order": settings.get(order, []),
                    "sort": host.view_choice("sort"),
                    "filter": frame.filter.GetValue(),
                },
            )
            host._say(f"Saved view {name} on this computer.")
        return
    choices = handoffs.views(account, key)
    names = sorted(choices)
    if not names:
        host._say("Use Save View on this list first.")
        return
    index = host._choose("Open View", "Restore which view?", names)
    if index < 0:
        return
    data = choices[names[index]]
    for field in ("columns", "order"):
        if not isinstance(data.get(field), list) or not all(
            isinstance(v, str) for v in data[field]
        ):
            raise ValueError("Invalid view")
    host._store(columns, data["columns"])
    host._store(order, data["order"])
    host.view_choice("sort")
    host._view["sort"] = str(data.get("sort", ""))
    frame.filter.ChangeValue(str(data.get("filter", "")))
    from quill.core.workbench.filters import parse

    frame.query = parse(frame.filter.GetValue())
    frame._set_columns(node)
    frame.reload(report=True)


def _recent(host: Any) -> None:
    frame = host.frame
    places = list(
        dict.fromkeys(ref for ref in reversed(frame.history + frame.forward) if ref in frame._items)
    )
    if not places:
        host._say("Visit another list to add a recent location.")
        return
    labels = [f"{frame.node(ref).label} {ref.instance}".strip() for ref in places]
    index = host._choose("Recent Locations", "Return to which location?", labels)
    if index >= 0:
        frame.select(places[index])


def tools(host: Any, ref: Any, row: Any) -> None:
    options = [
        "Recent Locations",
        "Find an Action",
        "Save View",
        "Open View",
        "Choose Local Checkout",
        "Copy Handoff",
    ]
    index = host._choose("Navigation Tools", "Choose an action:", options)
    if index == 0:
        _recent(host)
    elif index == 1:
        find_action(host)
    elif index in (2, 3):
        try:
            _view(host, index == 2)
        except (ValueError, OSError):
            host._say("Check the saved view file or choose a different name.")
    elif index == 4:
        from quill.ui.workbench_frame import NodeRef

        repo = host._current_repository()
        location = NodeRef("repository", "local_checkout", repo)
        if location not in host.frame._items:
            host._say("Choose a repository in the Navigator first.")
            return
        root = host._ask_text(
            "Local Checkout", "Full path to an existing checkout for " + repo + ":"
        )
        if root:
            if not hasattr(host, "_checkout_roots"):
                host._checkout_roots = {}
            host._checkout_roots[repo] = root
            host.frame.select(location)
    elif index == 5:
        try:
            text = handoffs.handoff(
                host._current_repository(), host._row_url(row), str(getattr(row, "sha", "") or "")
            )
        except ValueError:
            host._say("Choose a row with a GitHub link in the current repository.")
            return
        if host._confirm(
            "Copy Handoff",
            "Copy this context to the clipboard without starting a workspace?\n\n" + text,
        ):
            host.frame.copy_text(text)
