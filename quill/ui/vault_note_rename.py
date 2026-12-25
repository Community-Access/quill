"""Rename Note: the note, the links that named it, and the tabs that have them open.

Moved out of ``main_frame_vault.py`` for #4691 row 13. The rename rewrites
other notes on disk -- every note that links to this one by its old title --
and it used to do that without looking at what was open:

* **A linking note open with unsaved edits** was rewritten underneath its tab.
  The tab still held the old text; its next save put the old link back, and
  reloading it instead threw the unsaved edits away.
* **A failure half way** left some notes pointing at a name that did not
  exist, and said only "Rename failed".
* **Line endings**: every note it touched came back with CRLF endings whatever
  it had before, and a CRLF note's ``# Title`` heading was never retitled.
* **The renamed note's own tab** was left bound to the old, deleted path, and
  a second tab was opened beside it.

Now:

* a linking note with unsaved changes in an open tab stops the rename before
  anything is written, and is named, so the user can save or close it;
* every file is read before any is written, each write is atomic, and a
  failure puts back whatever was already written -- or, where that cannot be
  done, names exactly which notes keep their updated links;
* the bytes that were not part of a link are left as they were;
* open tabs of rewritten notes are shown the new text, and the renamed note
  stays in its own tab, under its new name.

The file work (:func:`rename_note_files`) needs no window and is tested on
throwaway folders; :func:`rename_note` is the part that talks to the frame.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.core.error_codes import user_facing_message
from quill.core.storage import write_text_atomic
from quill.core.vault.refactor import (
    plan_note_rename,
    rename_link_count,
    retarget_links,
    retitle_heading,
)

__all__ = ["RenameResult", "notes_open_with_unsaved_changes", "rename_note", "rename_note_files"]


@dataclass(slots=True)
class RenameResult:
    """What a rename did to the files."""

    ok: bool
    #: The sentence to say when it failed; "" on success.
    problem: str = ""
    links: int = 0
    notes: int = 0
    #: Notes whose links were rewritten (success), by path.
    rewritten: list[Path] = field(default_factory=list)


def _read(path: Path) -> str:
    """The file's text with its own line endings, exactly as it is on disk."""
    with path.open(encoding="utf-8", newline="") as stream:
        return stream.read()


def _names(paths: list[Path]) -> str:
    return ", ".join(path.name for path in paths)


def rename_note_files(
    root: Path,
    rel: str,
    new_path: Path,
    old_title: str,
    new_title: str,
    linking: list[str],
) -> RenameResult:
    """Rename the note at ``root / rel`` and retarget the links in *linking*.

    All or nothing, as far as the disk allows: nothing is written until every
    file has been read, and a failed write is followed by putting back what
    was already written. The result says which it was.
    """
    old_path = root / rel
    planned: list[tuple[Path, str, str]] = []  # (file, as it was, as it will be)
    links = 0
    try:
        for note in linking:
            if note == rel:
                continue
            source = root / note
            before = _read(source)
            after, count = retarget_links(before, old_title, new_title)
            if count:
                planned.append((source, before, after))
                links += count
        own_before = _read(old_path)
        own_after, own_links = retarget_links(own_before, old_title, new_title)
        own_after = retitle_heading(own_after, old_title, new_title)
    except (OSError, UnicodeDecodeError) as error:
        return RenameResult(
            False, f"Rename failed: {user_facing_message(error).rstrip('.')}. Nothing was changed."
        )
    links += own_links
    written: list[tuple[Path, str]] = []
    try:
        for source, before, after in planned:
            write_text_atomic(source, after, newline="")
            written.append((source, before))
        if own_after != own_before:
            write_text_atomic(old_path, own_after, newline="")
            written.append((old_path, own_before))
        if str(new_path) != str(old_path):
            os.replace(old_path, new_path)  # also how a change of letter case is made
    except OSError as error:
        stuck: list[Path] = []
        for source, before in reversed(written):
            try:
                write_text_atomic(source, before, newline="")
            except OSError:
                stuck.append(source)
        reason = user_facing_message(error).rstrip(".")
        if stuck:
            return RenameResult(
                False,
                f"Rename failed: {reason}. The note keeps its old name, but these notes "
                f"were already changed and could not be put back: {_names(stuck)}.",
            )
        return RenameResult(False, f"Rename failed: {reason}. Nothing was changed.")
    return RenameResult(
        True,
        links=links,
        notes=len(planned) + (1 if own_links else 0),
        rewritten=[source for source, _before, _after in planned],
    )


def notes_open_with_unsaved_changes(
    frame: Any, root: Path, linking: list[str], rel: str
) -> list[Path]:
    """The linking notes that are open in a tab holding unsaved changes."""
    blocked: list[Path] = []
    tabs = getattr(frame, "_document_tabs", [])
    for note in linking:
        if note == rel:
            continue
        index = frame._find_tab_index(root / note)
        if 0 <= index < len(tabs) and getattr(tabs[index].document, "modified", False):
            blocked.append(root / note)
    return blocked


def _show_rewritten_notes(frame: Any, rewritten: list[Path]) -> None:
    """Open tabs of rewritten notes take the text now on disk.

    Only unmodified tabs reach here (a modified one stopped the rename), so
    there is nothing in them to lose; the caret stays where it was.
    """
    from quill.io.text import read_text_document

    for path in rewritten:
        index = frame._find_tab_index(path)
        if index < 0:
            continue
        tab = frame._document_tabs[index]
        try:
            text = read_text_document(path).text
        except Exception:  # noqa: BLE001 - the tab keeps what it shows; Save will ask
            continue
        editor = tab.editor
        caret = editor.GetInsertionPoint()
        tab.document.set_text(text)
        editor.ChangeValue(text)
        editor.SetInsertionPoint(max(0, min(caret, editor.GetLastPosition())))
        tab.document.modified = False
        frame._remember_disk_baseline(tab)


def _reindex_after_rename(
    frame: Any, old_path: Path, new_path: Path, rewritten: list[Path]
) -> None:
    """Bring the vault's index up to date without reading the folder on the UI thread.

    Rename Note used to forget the vault and scan the whole folder again before
    it said "Renamed", which on a large or synced vault was a silent freeze.
    Only the notes the rename touched are read again now, on a worker, through
    the frame's own re-index queue.
    """
    if os.path.normcase(str(old_path)) == os.path.normcase(str(new_path)):
        # Only the letter case changed, and on Windows the old spelling still
        # opens the file, so re-reading it would keep the note under both
        # names. Scan the folder again instead, also on a worker.
        frame._vault_forget()
        if not frame._vault_load_then(None, any_document=True):
            frame._ensure_vault()  # a host with no task manager
        return
    frame._vault_notes_changed([old_path, new_path, *rewritten])


def rename_note(frame: Any, root: Path, rel: str, old_title: str, new_title: str) -> None:
    """Everything Rename Note does once it has a new title."""
    wx = frame._wx
    safe = "".join(ch for ch in new_title if ch not in '<>:"/\\|?*').strip()
    if not safe:
        frame._set_status("That name cannot be used for a file")
        return
    old_path = root / rel
    new_path = old_path.with_name(f"{safe}.md")
    if new_path.exists() and new_path != old_path:
        frame._set_status(f'A note named "{safe}" already exists')
        return
    edits = plan_note_rename(frame._vault, old_title, new_title)
    linking = [edit.path for edit in edits]
    blocked = notes_open_with_unsaved_changes(frame, root, linking, rel)
    if blocked:
        many = len(blocked) != 1
        frame._set_status(
            f"Rename stopped: {_names(blocked)} {'have' if many else 'has'} unsaved changes "
            f"and {'link' if many else 'links'} to this note. Save or close "
            f"{'them' if many else 'it'}, then rename again. Nothing was changed."
        )
        return
    count, notes = rename_link_count(edits)
    detail = f" and update {count} link(s) in {notes} note(s)" if count else ""
    if (
        frame._show_message_box(
            f"Rename “{old_title}” to “{new_title}”{detail}?",
            "Rename Note",
            wx.YES_NO | wx.ICON_QUESTION,
        )
        != wx.YES
    ):
        frame._set_status("Rename cancelled")
        return
    document = frame.document  # the note being renamed: rel was taken from it
    if document.modified:
        frame.save_file()  # so the on-disk note matches the editor before the move
        if document.modified:
            frame._set_status("Rename stopped: this note could not be saved first.")
            return
    result = rename_note_files(root, rel, new_path, old_title, new_title, linking)
    if not result.ok:
        frame._set_status(result.problem)
        return
    _show_rewritten_notes(frame, result.rewritten)
    # The renamed note stays in its own tab: the same edit the file got, made
    # in the editor as one undoable step, and the tab now names the new file.
    if frame.document is document:
        before = str(frame.editor.GetValue())
        after = retitle_heading(
            retarget_links(before, old_title, new_title)[0], old_title, new_title
        )
        if after != before:
            frame._replace_document_text(after)
            document.set_text(after)
        document.path = new_path
        document.modified = False
        frame._remember_disk_baseline(frame._active_tab())
        frame._stop_external_change_watcher()
        frame._start_external_change_watcher()
        frame._record_recent(new_path)
        frame._refresh_title()
    _reindex_after_rename(frame, old_path, new_path, result.rewritten)
    frame._announce(
        f"Renamed to {new_title}. Updated {result.links} link(s) in {result.notes} note(s)."
    )
