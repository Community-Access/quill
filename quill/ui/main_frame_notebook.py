"""Notebook (Workspace) UI layer — NotebookUIMixin (§10.4 Milestone 2).

Mixin added to ``MainFrame``'s MRO.  Every method reaches ``wx``, the frame,
and sibling helpers via ``self``; no module-level ``wx`` import is needed here.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.notebook_store import (
    NotebookFormatError,
    create_notebook,
    create_notebook_from_folder,
    load_notebook,
    save_notebook,
)
from quill.ui.background_route import run_off_ui_thread
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size, scale_factor
from quill.ui.editor_splitters import entries_sash
from quill.ui.notebook_navigator_page import _NotebookNode, build_notebook_nodes


def notebook_heading_sources(nb: object) -> list[tuple[str, str]]:
    """Each entry's title and stored path, read from *nb* on the UI thread."""
    sources: list[tuple[str, str]] = []
    for entry in getattr(nb, "entries", []):
        path_str = getattr(entry, "path", "")
        sources.append((getattr(entry, "title", None) or path_str, path_str))
    return sources


def scan_notebook_headings(
    sources: list[tuple[str, str, Path | None]], problems: list[str] | None = None
) -> list[_NotebookNode]:
    """Read every entry file and return the heading tree. Safe on a worker thread.

    One parent node per entry file; child nodes are the headings found inside
    that file. An entry with no path (it points outside the notebook, #4711
    B05) is never read, and one that cannot be read is skipped; the sentence
    naming both is appended to *problems* for the caller to say.
    """
    from quill.core.notebook_entries import problems_sentence

    nodes: list[_NotebookNode] = []
    outside: list[str] = []
    unreadable: list[str] = []
    for title, path_str, full_path in sources:
        if full_path is None:
            outside.append(str(title))
            continue
        children: list[_NotebookNode] = []
        try:
            text = full_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            unreadable.append(str(title))
            continue
        pos = 0
        for line in text.splitlines(keepends=True):
            stripped = line.rstrip("\r\n")
            if stripped.startswith("#"):
                children.append(
                    _NotebookNode(
                        label=stripped.lstrip("#").strip(),
                        preview=stripped,
                        payload=(str(full_path), pos),
                        action_label="Jump to Heading",
                        children=[],
                    )
                )
            pos += len(line)
        if children:
            nodes.append(
                _NotebookNode(
                    label=title,
                    preview=path_str,
                    payload=(str(full_path), 0),
                    action_label="Open Entry",
                    children=children,
                )
            )
    if problems is not None and (sentence := problems_sentence(outside, unreadable)):
        problems.append(sentence)
    return nodes


def read_notebook_headings(
    nb: object, sources: list[tuple[str, str]]
) -> tuple[list[_NotebookNode], str]:
    """The heading tree of *nb*'s own entry files, and what was left out.

    Runs on a worker: finding each file (only those inside the notebook's
    folder, #4711 B05) and reading it both touch the disk.
    """
    from quill.core.notebook_entries import owned_entry_path

    problems: list[str] = []
    owned = [(title, path, owned_entry_path(nb, path)) for title, path in sources]
    nodes = scan_notebook_headings(owned, problems)
    return nodes, " ".join(problems)


class NotebookUIMixin:
    """Menu handlers and helpers for Notebook (Workspace) commands."""

    # ------------------------------------------------------------------
    # File menu commands
    # ------------------------------------------------------------------

    def new_notebook(self) -> None:
        wx = self._wx
        with wx.TextEntryDialog(
            self.frame,
            "Notebook name:",
            "New Notebook",
            value="My Notebook",
        ) as dlg:
            if self._show_modal_dialog(dlg, "New Notebook") != wx.ID_OK:
                return
            name = dlg.GetValue().strip()
        if not name:
            return
        with wx.FileDialog(
            self.frame,
            "Save notebook as",
            wildcard="QUILL Notebooks (*.quillnotebook)|*.quillnotebook",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dlg:
            if self._show_modal_dialog(dlg, "Save Notebook As") != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
        try:
            nb = create_notebook(name, path=path)
        except OSError as exc:
            self._show_message_box(
                f"Could not create notebook:\n{exc}",
                "New Notebook",
                wx.OK | wx.ICON_ERROR,
            )
            return
        self._active_notebook = nb
        if hasattr(self, "_entries_panel"):
            self._entries_panel.load(nb)
        self._set_status(f'Notebook "{nb.name}" created.')
        self._refresh_statusbar()

    def new_notebook_from_folder(self) -> None:
        wx = self._wx
        with wx.DirDialog(
            self.frame,
            "Choose folder to import",
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        ) as dlg:
            if self._show_modal_dialog(dlg, "Choose Folder") != wx.ID_OK:
                return
            folder = Path(dlg.GetPath())
        name = folder.name
        with wx.TextEntryDialog(
            self.frame,
            "Notebook name:",
            "New Notebook from Folder",
            value=name,
        ) as dlg:
            if self._show_modal_dialog(dlg, "New Notebook from Folder") != wx.ID_OK:
                return
            name = dlg.GetValue().strip() or name
        # #1345: the folder's name goes to a *native* save panel here. On macOS
        # an emoji-leading name was implicated in a crash inside that panel's
        # activation, so the suggestion is sanitized; the notebook keeps the
        # name the user typed.
        from quill.core.paths import safe_dialog_filename

        with wx.FileDialog(
            self.frame,
            "Save notebook as",
            wildcard="QUILL Notebooks (*.quillnotebook)|*.quillnotebook",
            defaultFile=safe_dialog_filename(name, suffix=".quillnotebook", fallback="Notebook"),
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dlg:
            if self._show_modal_dialog(dlg, "Save Notebook As") != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
        try:
            nb = create_notebook_from_folder(folder, path=path, name=name)
        except OSError as exc:
            self._show_message_box(
                f"Could not create notebook:\n{exc}",
                "New Notebook from Folder",
                wx.OK | wx.ICON_ERROR,
            )
            return
        self._active_notebook = nb
        if hasattr(self, "_entries_panel"):
            self._entries_panel.load(nb)
        count = len(nb.entries)
        self._set_status(f'Notebook "{nb.name}" created with {count} entries.')
        self._refresh_statusbar()

    def open_notebook(self) -> None:
        wx = self._wx
        with wx.FileDialog(
            self.frame,
            "Open notebook",
            wildcard="QUILL Notebooks (*.quillnotebook)|*.quillnotebook",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if self._show_modal_dialog(dlg, "Open Notebook") != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
        try:
            nb = load_notebook(path)
        except NotebookFormatError as exc:
            self._show_message_box(
                f"Could not open notebook:\n{exc}",
                "Open Notebook",
                wx.OK | wx.ICON_ERROR,
            )
            return
        except OSError as exc:
            self._show_message_box(
                f"Could not read notebook file:\n{exc}",
                "Open Notebook",
                wx.OK | wx.ICON_ERROR,
            )
            return
        self._active_notebook = nb
        if hasattr(self, "_entries_panel"):
            self._entries_panel.load(nb)
        # A dropped entry is said, not hidden. The loader keeps a damaged
        # notebook open rather than refusing it (#1499), and the difference
        # between "this notebook has 39 chapters" and "one of your 40 could not
        # be read" is one nobody can see in a list they have never counted.
        dropped = getattr(nb, "unreadable_entries", 0)
        message = f'Notebook "{nb.name}" opened ({len(nb.entries)} entries).'
        if dropped:
            noun = "entry" if dropped == 1 else "entries"
            message += f" {dropped} {noun} could not be read and were left out."
        self._set_status(message)
        self._refresh_statusbar()

    def notebook_save_snapshot(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.",
                "Save Version",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        active_id = None
        tab_idx = getattr(self, "_active_tab_index", -1)
        tabs = getattr(self, "_document_tabs", [])
        if 0 <= tab_idx < len(tabs):
            doc = getattr(tabs[tab_idx], "document", None)
            doc_path = getattr(doc, "path", None) if doc is not None else None
            root_dir = getattr(nb, "root_dir", None)
            if doc_path is not None and root_dir:
                try:
                    rel = str(Path(doc_path).relative_to(root_dir))
                    entry = nb.entry_by_path(rel)
                    if entry:
                        active_id = entry.id
                except ValueError:
                    pass
        open_ids = [e.id for e in getattr(nb, "entries", [])]
        with wx.TextEntryDialog(
            self.frame,
            "Version name:",
            "Save Version",
            value=f"Version {len(getattr(nb, 'snapshots', [])) + 1}",
        ) as dlg:
            if self._show_modal_dialog(dlg, "Save Version") != wx.ID_OK:
                return
            snap_name = dlg.GetValue().strip()
        if not snap_name:
            return
        nb.save_snapshot(snap_name, open_ids, active_id)
        nb_path = getattr(nb, "path", None)
        if nb_path is not None:
            try:
                save_notebook(nb, nb_path)
            except OSError as exc:
                self._show_message_box(
                    f"Version saved in memory but could not write to disk:\n{exc}",
                    "Save Version",
                    wx.OK | wx.ICON_WARNING,
                )
                return
        self._set_status(f'Version "{snap_name}" saved.')

    def manage_notebook_snapshots(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.",
                "Manage Versions",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        dialog = wx.Dialog(self.frame, title="Manage Versions", size=dip_size(self.frame, 520, 420))
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(wx.StaticText(dialog, label="Versions:"), 0, wx.ALL, 8)
        listbox = wx.ListBox(dialog, style=wx.LB_SINGLE)
        set_accessible_name(listbox, "Versions")
        snapshots = getattr(nb, "snapshots", [])
        for snap in snapshots:
            created = getattr(snap, "created", "")[:10]
            listbox.Append(f"{snap.name}  ({created})", snap.id)
        if not snapshots:
            # A silently empty list gives a screen-reader user no explanation --
            # a placeholder row (kept focusable, unlike main_frame_sessions.py's
            # disabled-item pattern, so the text is actually announced) plus
            # disabled Rename/Delete matches the "(No open documents in
            # workspace)" precedent elsewhere in this codebase.
            listbox.Append("(No versions saved yet)", None)
        outer.Add(listbox, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_rename = wx.Button(dialog, label="Re&name")
        btn_delete = wx.Button(dialog, label="&Delete")
        btn_close = wx.Button(dialog, wx.ID_CLOSE, label="&Close")
        if not snapshots:
            btn_rename.Enable(False)
            btn_delete.Enable(False)
        btn_sizer.Add(btn_rename, 0, wx.RIGHT, 4)
        btn_sizer.Add(btn_delete, 0, wx.RIGHT, 4)
        btn_sizer.Add(btn_close, 0)
        outer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 8)
        dialog.SetSizer(outer)
        apply_modal_ids(dialog, affirmative_id=wx.ID_CLOSE, escape_id=wx.ID_CLOSE)

        def _save_nb() -> bool:
            """Write the notebook; say so (never swallow it) when that fails."""
            nb_path = getattr(nb, "path", None)
            if nb_path is None:
                return True
            try:
                save_notebook(nb, nb_path)
            except OSError as exc:
                message = f"Could not save the notebook: {exc}"
                self._set_status(message)
                self._show_message_box(message, "Manage Versions", wx.OK | wx.ICON_WARNING)
                return False
            return True

        def on_rename(_event: object) -> None:
            idx = listbox.GetSelection()
            if idx == wx.NOT_FOUND:
                return
            snap_id = listbox.GetClientData(idx)
            snap = nb.snapshot_by_id(snap_id)
            if snap is None:
                return
            with wx.TextEntryDialog(
                dialog, "New version name:", "Rename Version", value=snap.name
            ) as name_dlg:
                if self._show_modal_dialog(name_dlg, "Rename Version") != wx.ID_OK:
                    return
                new_name = name_dlg.GetValue().strip()
            if new_name and new_name != snap.name:
                old_name = snap.name
                snap.name = new_name
                created = getattr(snap, "created", "")[:10]
                if not _save_nb():
                    snap.name = old_name  # the file still has the old name
                    return
                listbox.SetString(idx, f"{snap.name}  ({created})")
                listbox.SetSelection(idx)
                self._set_status(f'Renamed to "{new_name}".')

        def on_delete(_event: object) -> None:
            idx = listbox.GetSelection()
            if idx == wx.NOT_FOUND:
                return
            snap_id = listbox.GetClientData(idx)
            snap = nb.snapshot_by_id(snap_id)
            if snap is None:
                return
            name = snap.name
            answer = self._show_message_box(
                f'Delete the version "{name}"? This cannot be undone.',
                "Delete Version",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            if answer != wx.YES:
                return
            position = nb.snapshots.index(snap)
            if not nb.remove_snapshot(snap_id):
                return
            if not _save_nb():
                nb.snapshots.insert(position, snap)  # the file still has it
                return
            listbox.Delete(idx)
            if listbox.GetCount() == 0:
                listbox.Append("(No versions saved yet)", None)
                btn_rename.Enable(False)
                btn_delete.Enable(False)
            listbox.SetSelection(min(idx, listbox.GetCount() - 1))
            self._set_status(f'Deleted version "{name}".')

        btn_rename.Bind(wx.EVT_BUTTON, on_rename)
        btn_delete.Bind(wx.EVT_BUTTON, on_delete)
        btn_close.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_CLOSE))
        try:
            self._show_modal_dialog(dialog, "Manage Versions")
        finally:
            dialog.Destroy()

    # ------------------------------------------------------------------
    # View menu
    # ------------------------------------------------------------------

    def toggle_entries_panel(self) -> None:
        splitter = getattr(self, "_main_splitter", None)
        entries_panel = getattr(self, "_entries_panel", None)
        if splitter is None or entries_panel is None:
            return
        if getattr(self, "_entries_panel_visible", False):
            position = splitter.GetSashPosition()
            if position > 0:
                self._entries_width_dip = position / scale_factor(splitter)
            splitter.Unsplit(entries_panel.panel)
            self._entries_panel_visible = False
        else:
            sash = entries_sash(splitter, getattr(self, "_entries_width_dip", None))
            splitter.SplitVertically(entries_panel.panel, self._documents_panel, sash)
            self._entries_panel_visible = True
            nb = getattr(self, "_active_notebook", None)
            if nb is not None:
                entries_panel.load(nb)
        menu_bar = self.frame.GetMenuBar()
        if menu_bar is not None and hasattr(self, "_id_toggle_entries_panel"):
            menu_bar.Check(int(self._id_toggle_entries_panel), self._entries_panel_visible)

    # ------------------------------------------------------------------
    # Navigate menu
    # ------------------------------------------------------------------

    def go_to_entry_in_notebook(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.  Use File > Open Notebook to open one.",
                "Go to Entry",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        if not getattr(nb, "entries", []):
            self._set_status("The notebook has no entries.")
            return
        nodes = build_notebook_nodes(nb)
        payload = self._show_tree_navigator(
            title="Go to Entry in Notebook",
            root_label=getattr(nb, "name", "Notebook"),
            nodes=nodes,
        )
        if payload is None:
            return
        # payload may be a NotebookEntry (leaf) or the first entry in a group node
        path_str = getattr(payload, "path", None)
        if path_str is None:
            return
        root_dir = getattr(nb, "root_dir", None)
        full_path = (Path(root_dir) / path_str) if root_dir else Path(path_str)
        if full_path.exists():
            self.open_file(full_path)
        else:
            self._set_status(f"Entry file not found: {path_str}")

    def go_to_heading_in_notebook(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.",
                "Go to Heading in Notebook",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        # Every entry file is read to find its headings: on a big notebook, or
        # one on a slow drive, that froze the window in silence (#4706 row 19).
        # The reading runs on a worker; the tree opens when it is done.
        if getattr(self, "_notebook_heading_scan", None) is nb:
            self._set_status("Still reading the notebook's headings.")
            return
        self._notebook_heading_scan = nb
        sources = notebook_heading_sources(nb)
        self._set_status("Reading the notebook's headings...")
        run_off_ui_thread(
            self,
            "notebook-headings",
            lambda: read_notebook_headings(nb, sources),
            lambda found: self._notebook_headings_ready(nb, *found),
            lambda error: self._notebook_headings_failed(nb, error),
        )

    def _notebook_headings_failed(self, nb: object, error: BaseException) -> None:
        if getattr(self, "_notebook_heading_scan", None) is nb:
            self._notebook_heading_scan = None
        if getattr(self, "_active_notebook", None) is nb:
            self._set_status(f"Could not read the notebook's headings: {error}")

    def _notebook_headings_ready(
        self, nb: object, nodes: list[_NotebookNode], problems: str = ""
    ) -> None:
        wx = self._wx
        if getattr(self, "_notebook_heading_scan", None) is nb:
            self._notebook_heading_scan = None
        if getattr(self, "_active_notebook", None) is not nb:
            return  # closed or replaced while its entries were being read
        if not nodes:
            self._set_status(f"No headings found in notebook entries. {problems}".strip())
            return
        if problems:
            self._set_status(problems)  # said before the list opens, not lost behind it
        payload = self._show_tree_navigator(
            title="Headings in Notebook",
            root_label=getattr(nb, "name", "Notebook"),
            nodes=nodes,
        )
        if payload is None:
            return
        file_path, char_pos = payload
        p = Path(file_path)
        if not p.exists():
            self._set_status(f"Entry file not found: {p.name}")
            return
        self.open_file(p)
        if char_pos > 0:
            wx.CallAfter(self._jump_to, char_pos, "Jumped to heading")

    def go_to_bookmark_in_notebook(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.",
                "Go to Bookmark in Notebook",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        bookmarks = getattr(self, "_bookmarks", {})
        if not bookmarks:
            self._set_status("No bookmarks set in the current document.")
            return
        self.go_to_bookmark()

    def go_to_sticky_note_in_notebook(self) -> None:
        wx = self._wx
        nb = getattr(self, "_active_notebook", None)
        if nb is None:
            self._show_message_box(
                "No notebook is open.",
                "Go to Sticky Note in Notebook",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        self.manage_sticky_notes()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _build_notebook_heading_nodes(self, nb: object) -> list[_NotebookNode]:
        """Scan the notebook's own entry files and return a heading tree (blocking).

        What was refused or could not be read is kept in
        ``_notebook_heading_problems`` (#4711 B05).
        """
        nodes, problems = read_notebook_headings(nb, notebook_heading_sources(nb))
        self._notebook_heading_problems = problems
        return nodes
