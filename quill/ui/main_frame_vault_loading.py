"""Loading and re-indexing the vault without holding the UI thread (#4706 row 14).

A vault is a folder of notes; scanning it reads every one, and the link index is
built from all of them. Both used to happen inside whichever command first
needed the vault, and the whole index was rebuilt inside every save of a note --
so a large vault, or one on a slow or synced drive, froze the editor in silence,
which a screen reader cannot tell from a crash.

What moved to the frame's task manager:

* **The first scan.** A vault command that finds the vault not yet loaded starts
  the scan, says "Scanning vault...", and returns; when the scan arrives the
  command runs, exactly as it would have. If the user has since moved to another
  document the command is dropped rather than opening a dialog about a note they
  have left.
* **The re-index after a save.** The saved note is re-read and the index rebuilt
  on a worker, from the vault as it stood; saves made while one is running are
  folded into the next, so ten quick saves cost two rebuilds, not ten. The result
  is installed only if the vault it was built from is still the one in use.
* **The re-index after QUILL itself writes notes** (a new note, a rename, a new
  daily note), which used to rescan the whole folder before opening the note.

A host with no task manager (a frame built by hand in a test) does each of these
inline, so every command still does what it says.

``VaultMixin`` (``main_frame_vault.py``) inherits this class; the commands stay
there. Host contract: ``settings``, ``document``, ``_set_status``, ``_announce``
and, when present, ``_task_manager``.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from quill.ui.background_route import run_off_ui_thread

__all__ = [
    "VaultLoadingMixin",
    "reindex_notes",
    "relative_note_path",
    "scan_and_index",
    "vault_command",
]

_ANY_DOCUMENT = object()


def relative_note_path(vault_root: Path | None, doc_path: Path | None) -> str | None:
    """Return ``doc_path`` relative to ``vault_root`` as POSIX, or None if outside."""
    if vault_root is None or doc_path is None:
        return None
    try:
        return doc_path.resolve().relative_to(vault_root.resolve()).as_posix()
    except (ValueError, OSError):
        return None


def scan_and_index(root: Path) -> tuple[Any, Any, Any]:
    """Scan *root* and build its resolver and link index. Safe on a worker thread."""
    from quill.core.vault import build_index, build_resolver, scan_vault

    vault = scan_vault(root)
    resolver = build_resolver(vault)
    return vault, resolver, build_index(vault, resolver)


def reindex_notes(vault: Any, rel_paths: Sequence[str]) -> tuple[Any, Any, Any]:
    """Re-read *rel_paths* into a copy of *vault* and rebuild its index, once.

    A path that can no longer be read is a note that is gone (deleted or
    renamed away). Safe on a worker thread: the input vault is not changed.
    """
    from quill.core.vault import build_index, build_resolver
    from quill.core.vault.vault import apply_note_change

    for rel in rel_paths:
        try:
            text: str | None = (vault.root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            text = None
        vault = apply_note_change(vault, rel, text)
    resolver = build_resolver(vault)
    return vault, resolver, build_index(vault, resolver)


def vault_command(method: Callable[..., Any]) -> Callable[..., Any]:
    """Run a vault command once the vault is loaded, without waiting on the UI thread."""

    @functools.wraps(method)
    def run(self: Any, *args: Any, **kwargs: Any) -> Any:
        if self._vault_load_then(lambda: method(self, *args, **kwargs)):
            return None  # the scan is running; the command follows it
        return method(self, *args, **kwargs)

    return run


class VaultLoadingMixin:
    """Owns ``_vault``, ``_vault_resolver`` and ``_vault_index`` and how they are filled."""

    def _vault_root_path(self) -> Path | None:
        root = str(getattr(self.settings, "vault_root", "") or "").strip()  # type: ignore[attr-defined]
        return Path(root) if root and Path(root).is_dir() else None

    def _ensure_vault(self) -> Any:
        """Return the loaded vault, loading it here (blocking) if it is not.

        Commands go through :func:`vault_command`, which loads on a worker
        first; this blocking path is what is left for a host with no task
        manager and for a command that was reached some other way.
        """
        if getattr(self, "_vault", None) is not None:
            return self._vault
        root = self._vault_root_path()
        if root is None:
            return None
        self._set_status("Scanning vault...")  # type: ignore[attr-defined]
        try:
            self._vault_install(scan_and_index(root))
        except OSError as error:
            # Walking/reading the tree can fail (permissions, disappearing
            # network folder); a broken scan must not crash the UI or leave a
            # half-built cache behind (#788 review).
            self._vault_forget()
            self._set_status(f"Could not scan the vault: {error}")  # type: ignore[attr-defined]
            return None
        return self._vault

    def _vault_install(self, loaded: tuple[Any, Any, Any]) -> None:
        self._vault, self._vault_resolver, self._vault_index = loaded

    def _vault_forget(self) -> None:
        self._vault = None
        self._vault_resolver = None
        self._vault_index = None

    # -- the first scan -------------------------------------------------

    def _vault_load_then(
        self,
        then: Callable[[], Any] | None,
        *,
        any_document: bool = False,
        failed_status: str = "",
    ) -> bool:
        """Start (or join) a background scan and run *then* after it.

        Returns False when there is nothing to wait for -- the vault is loaded,
        no vault folder is set, or there is no task manager -- and the caller
        carries on as it always did. The newest waiting command wins: asking
        for backlinks and then for tags while the scan runs opens tags.
        """
        if getattr(self, "_vault", None) is not None:
            return False
        root = self._vault_root_path()
        if root is None or getattr(self, "_task_manager", None) is None:
            return False
        if then is not None:
            asked_in = _ANY_DOCUMENT if any_document else getattr(self, "document", None)
            self._vault_waiting = (then, asked_in, failed_status)
        if getattr(self, "_vault_loading_root", None) == root:
            if then is not None:
                self._set_status("Still scanning the vault...")  # type: ignore[attr-defined]
            return True
        self._vault_loading_root = root
        self._set_status("Scanning vault...")  # type: ignore[attr-defined]
        run_off_ui_thread(
            self,
            "vault-scan",
            lambda: scan_and_index(root),
            lambda loaded: self._vault_scanned(root, loaded),
            lambda error: self._vault_scan_failed(root, error),
        )
        return True

    def _vault_scan_is_current(self, root: Path) -> bool:
        """False for a scan of a folder the user has since replaced with another."""
        if getattr(self, "_vault_loading_root", None) != root:
            return False
        self._vault_loading_root = None
        return self._vault_root_path() == root

    def _vault_scanned(self, root: Path, loaded: tuple[Any, Any, Any]) -> None:
        if not self._vault_scan_is_current(root):
            return
        self._vault_install(loaded)
        waiting = getattr(self, "_vault_waiting", None)
        self._vault_waiting = None
        # Notes saved while the scan was reading may have been read too early.
        self._vault_reindex_pump()
        if waiting is not None:
            then, asked_in, _failed_status = waiting
            if asked_in is _ANY_DOCUMENT or asked_in is getattr(self, "document", None):
                then()
                return
        self._set_status(f"Vault scanned: {len(self._vault.notes)} notes.")  # type: ignore[attr-defined]

    def _vault_scan_failed(self, root: Path, error: BaseException) -> None:
        if not self._vault_scan_is_current(root):
            return
        self._vault_forget()
        waiting = getattr(self, "_vault_waiting", None)
        self._vault_waiting = None
        self._vault_reindex_pending = []
        failed_status = waiting[2] if waiting is not None else ""
        self._set_status(failed_status or f"Could not scan the vault: {error}")  # type: ignore[attr-defined]

    def _vault_open_folder(self, folder: str) -> None:
        """Open Vault, after the folder was chosen and remembered: scan, then say what is there."""
        self._vault_forget()
        self._vault_waiting = None
        self._vault_reindex_pending = []

        def opened() -> None:
            notes = len(self._vault.notes)
            links = sum(len(targets) for targets in self._vault_index.forward.values())
            self._announce(f"Vault {Path(folder).name}: {notes} notes, {links} links.")  # type: ignore[attr-defined]

        if self._vault_load_then(
            opened, any_document=True, failed_status="Could not open the vault"
        ):
            return
        if self._ensure_vault() is None:
            self._set_status("Could not open the vault")  # type: ignore[attr-defined]
            return
        opened()

    def _vault_for_preview(self) -> Any:
        """The vault if it is loaded; otherwise start loading it and return None.

        The preview renders the note as written this once and is refreshed when
        the scan arrives, instead of holding every keystroke's preview pass
        behind a folder scan.
        """
        if getattr(self, "_vault", None) is not None:
            return self._vault
        refresh = getattr(self, "_refresh_side_preview", None)
        waiting = getattr(self, "_vault_waiting", None)
        then = refresh if callable(refresh) and waiting is None else None
        if self._vault_load_then(then):
            return None
        return self._ensure_vault()

    # -- re-indexing changed notes --------------------------------------

    def _vault_on_document_saved(self, path: Path | None) -> None:
        """Re-index one saved note, off the UI thread.

        Runs only when a vault is loaded (or loading) and ``path`` is inside
        it. Silent and best-effort -- never interferes with the save itself,
        and never makes the save wait for the index.
        """
        if not isinstance(path, Path):
            return
        self._vault_notes_changed([path])

    def _vault_notes_changed(self, paths: Sequence[Path]) -> None:
        """Queue notes QUILL wrote, removed or saved for one background re-index."""
        root = self._vault_root_path()
        loading = root is not None and getattr(self, "_vault_loading_root", None) == root
        if root is None or (getattr(self, "_vault", None) is None and not loading):
            return  # not loaded: the next scan reads everything anyway
        pending = self.__dict__.setdefault("_vault_reindex_pending", [])
        for path in paths:
            rel = relative_note_path(root, path)
            if rel is not None and rel not in pending:
                pending.append(rel)
        self._vault_reindex_pump()

    def _vault_reindex_pump(self) -> None:
        vault = getattr(self, "_vault", None)
        pending = getattr(self, "_vault_reindex_pending", None)
        if vault is None or not pending or getattr(self, "_vault_reindexing", False):
            return
        rels = list(pending)
        self._vault_reindex_pending = []
        self._vault_reindexing = True

        def done(loaded: tuple[Any, Any, Any]) -> None:
            self._vault_reindexing = False
            if getattr(self, "_vault", None) is vault:  # else: reopened meanwhile
                self._vault_install(loaded)
            self._vault_reindex_pump()

        def failed(_error: BaseException) -> None:
            self._vault_reindexing = False
            self._vault_reindex_pump()

        run_off_ui_thread(self, "vault-reindex", lambda: reindex_notes(vault, rels), done, failed)
