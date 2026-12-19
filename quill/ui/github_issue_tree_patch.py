"""Keep the native parent alive while children load, change or collapse."""


def patch(view, rows, cells, landing):
    if not view.rows or not rows or not all(hasattr(r, "path") for r in view.rows):
        return False
    old = {row.path: i for i, row in enumerate(view.rows)}
    wanted = {row.path for row in rows}
    if len(old) != len(view.rows) or len(wanted) != len(rows):
        return False
    shared = [r.path for r in rows if r.path in old]
    if [key for key in old if key in wanted] != shared:
        return False
    from quill.core.workbench.list_place import row_identities

    native = view.control
    focused = view.focused_index()
    reader = view.rows[focused].path if focused >= 0 else None
    previous_items = view.items
    previous_cells = view.cells
    deferred = view.deferred
    view.deferred = None
    for path, index in reversed(old.items()):
        if path not in wanted:
            native.Delete(previous_items[index])
    items = {}
    last = {}
    view.items = []
    view.rows, view.cells, view.keys = rows, cells, row_identities(rows)
    view.structure = [(r.depth, r.has_children) for r in rows]
    view.marked.intersection_update(view.keys)
    parents = []
    for index, row in enumerate(rows):
        key = row.path
        parent = items.get(row.ancestors, native.GetRootItem())
        label = view.label(cells[index])
        if key in old:
            before = old[key]
            item = previous_items[before]
            if previous_cells[before] != cells[index] or before == deferred:
                if key == reader:
                    view.deferred = index
                else:
                    native.SetItemText(item, label)
        elif row.ancestors in last:
            item = native.InsertItem(parent, last[row.ancestors], label)
        else:
            item = native.PrependItem(parent, label)
        if key not in old or old[key] != index:
            native.SetItemData(item, index)
        if key not in old or native.ItemHasChildren(item) != row.has_children:
            native.SetItemHasChildren(item, row.has_children)
        if row.ancestors and row.ancestors not in last:
            parents.append(parent)
        items[key] = item
        last[row.ancestors] = item
        view.items.append(item)
    for parent in parents:
        if not native.IsExpanded(parent):
            native.Expand(parent)
    if reader not in wanted:
        view.focus_index(landing)
    return True
