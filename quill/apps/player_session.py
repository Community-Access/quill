"""Local, bounded listening-session checkpoint for standalone Player."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from quill.core.media.player_playlist import item_path
from quill.core.storage import read_json, write_json_atomic

MODES = ("paused", "play", "fresh")
LABELS = ("Restore last session (paused)", "Restore and resume playback", "Start fresh")
KEY = "startup_session"
MAX_ROWS = 2000


def _path() -> Path:
    from quill.core.paths import app_data_dir

    return app_data_dir() / "player-last-session.json"


def _local(raw: object) -> Path | None:
    if not isinstance(raw, str) or not raw or len(raw) > 4096 or "://" in raw:
        return None
    if raw.startswith(("//", "\\\\")):
        return None
    path = Path(raw)
    if not path.is_absolute():
        return None
    if os.name == "nt":
        import ctypes

        # No background access to network-backed or unavailable drive mappings.
        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3, 5):
            return None
    return path


def _safe_file(path: Path) -> bool:
    # Walk from the root so a link/junction is rejected before probing descendants.
    for component in reversed((path, *path.parents)):
        if component.is_symlink() or (os.name == "nt" and component.is_junction()):
            return False
    return path.is_file()


def _identity(path: Path) -> list[int]:
    if not _safe_file(path):
        raise OSError("not a direct local file")
    info = path.stat()
    return [info.st_size, info.st_mtime_ns]


def startup_mode() -> str:
    from quill.apps.player_transport import deck_pref

    mode = deck_pref(KEY)
    return mode if mode in MODES else "paused"


def _stopped_snapshot(host: Any) -> dict[str, Any] | None:
    """A queue with no loaded track; never replace an in-flight active session."""
    from quill.core.media.player_explorer import local_path
    from quill.core.windows_media import PLAYER_AUDIO_TYPES

    rows = host._playlist
    if host._playlist_index != -1 or host._book_path is not None:
        return None
    if len(rows) > MAX_ROWS or (not rows and not getattr(host, "_queue_only_checkpoint", False)):
        return None
    saved = []
    for title, payload in rows:
        path = local_path(item_path((title, payload)))
        if (
            path is None
            or not path.is_file()
            or path.suffix.lower() not in PLAYER_AUDIO_TYPES
            or payload[0] != "track"
        ):
            return None
        offset = payload[1][1]
        if type(offset) is not int or not 0 <= offset < 2**53:
            return None
        saved.append([str(title)[:1024], str(path), offset])
    order = list(host._play_queue().order)
    if any(type(row) is not int for row in order) or sorted(order) != list(range(len(saved))):
        return None
    return {"version": 2, "kind": "stopped_queue", "rows": saved, "order": order}


def _snapshot(host: Any) -> dict[str, Any] | None:
    if not host._player.has_media():
        return _stopped_snapshot(host)
    rows = host._playlist
    index = host._playlist_index
    if not 0 < len(rows) <= MAX_ROWS:
        return None
    if not 0 <= index < len(rows):
        index = next(
            (i for i, row in enumerate(rows) if _local(item_path(row)) == host._book_path), -1
        )
    if index < 0:
        return None
    current = _local(item_path(rows[index]))
    if current is None or current != host._book_path:
        return None
    saved_rows = []
    for title, payload in rows:
        path = _local(item_path((title, payload)))
        if path is None or payload[0] != "track":
            return None
        saved_rows.append([str(title)[:1024], str(path), int(payload[1][1])])
    length = host._player.length_ms()
    position = max(0, int(host._player.playhead_ms()))
    if length <= 0:
        return None
    if position >= length:
        position = 0
    order = list(host._play_queue().order)
    source = getattr(host, "_playlist_arrangement_path", None)
    source = _local(str(source)) if source else None
    return {
        "version": 1,
        "rows": saved_rows,
        "index": index,
        "identity": _identity(current),
        "position_ms": position,
        "whole_book": bool(host._whole_book),
        "order": order,
        "source": str(source) if source else "",
        "nodes": [
            [str(title)[:1024], list(payload), int(depth)]
            for title, payload, depth in host._chapter_nodes[:MAX_ROWS]
            if payload[0] == "seek" or (payload[0] == "track" and _local(payload[1][0]))
        ],
    }


def save_session(host: Any) -> bool:
    if getattr(host, "_safe_mode", False) or getattr(host, "_session_forgotten", False):
        return False
    try:
        saved = _snapshot(host)
        if saved is not None:
            write_json_atomic(_path(), saved)
            host._queue_only_checkpoint = saved["version"] == 2
            return True
    except (ValueError, TypeError, OSError):
        # A removed drive or bad file must not prevent closing.
        pass
    return False


def checkpoint_on_track_change(host: Any) -> None:
    """The status tick observes the first fully loaded track, without polling the disk."""
    if not host._player.has_media() or getattr(host, "_safe_mode", False):
        return
    rows = host._playlist
    index = host._playlist_index
    row = rows[index] if 0 <= index < len(rows) else None
    marker = (str(host._book_path), index, id(rows), row)
    if marker == getattr(host, "_session_track_marker", None):
        return
    host._session_track_marker = marker
    if row is not None and any(_local(item_path(item)) is None for item in rows):
        # A remote listening session is deliberately not resumable. Do not restore
        # an older, unrelated local session on the next launch.
        try:
            _path().unlink(missing_ok=True)
        except OSError:
            pass
        return
    save_session(host)


def checkpoint(host: Any) -> None:
    host._save_resume()
    save_session(host)


def forget_session(host: Any, _event: Any = None) -> None:
    try:
        _path().unlink(missing_ok=True)
    except OSError:
        host._announce("Could not forget the last listening session.")
        return
    host._session_forgotten = True
    host._announce("Last listening session forgotten. File positions are unchanged.")


def _validate(raw: Any) -> tuple[list[Any], int, int, list[int], bool, Path | None]:
    if not isinstance(raw, dict) or raw.get("version") != 1:
        raise ValueError("session is not readable")
    rows = raw.get("rows")
    index = raw.get("index")
    position = raw.get("position_ms")
    if (
        not isinstance(rows, list)
        or not 0 < len(rows) <= MAX_ROWS
        or type(index) is not int
        or not 0 <= index < len(rows)
        or type(position) is not int
        or not 0 <= position < 2**53
    ):
        raise ValueError("invalid session")
    items = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("invalid item")
        title, name, offset = row
        path = _local(name)
        if (
            not isinstance(title, str)
            or path is None
            or type(offset) is not int
            or offset < 0
            or not _safe_file(path)
        ):
            raise ValueError("a media file is missing or unavailable")
        items.append((title, ("track", (str(path), offset))))
    current = Path(item_path(items[index]))
    if raw.get("identity") != _identity(current):
        raise ValueError("the last track has changed")
    order = raw.get("order")
    if (
        not isinstance(order, list)
        or any(type(row) is not int for row in order)
        or sorted(order) != list(range(len(items)))
    ):
        order = list(range(len(items)))
    return items, index, position, order, bool(raw.get("whole_book")), _local(raw.get("source"))


def _restore_stopped_queue(host: Any, raw: dict[str, Any]) -> bool:
    """Restore only the stopped queue, even if startup/Continue asks for autoplay."""
    from quill.core.media.player_explorer import local_path
    from quill.core.windows_media import PLAYER_AUDIO_TYPES

    rows, order = raw.get("rows"), raw.get("order")
    if (
        raw.get("kind") != "stopped_queue"
        or not isinstance(rows, list)
        or len(rows) > MAX_ROWS
        or not isinstance(order, list)
        or len(order) != len(rows)
        or any(type(row) is not int for row in order)
        or sorted(order) != list(range(len(rows)))
    ):
        raise ValueError("invalid stopped queue")
    items = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("invalid queued item")
        title, filename, offset = row
        path = local_path(filename) if isinstance(filename, str) else None
        if (
            not isinstance(title, str)
            or len(title) > 1024
            or path is None
            or not path.is_file()
            or path.suffix.lower() not in PLAYER_AUDIO_TYPES
            or type(offset) is not int
            or not 0 <= offset < 2**53
        ):
            raise ValueError("a queued file is missing or unavailable")
        items.append((title, ("track", (str(path), offset))))
    if not items or host._player.has_media():
        return False
    host._book_path = None
    host._book_key = ""
    host._chapters = []
    host._chapter_nodes = []
    host._replace_playlist(items, whole_book=False, current=-1)
    host._play_queue().order = order
    host._explorer_local_paths = {item_path(item) for item in items}
    host._continue_row = -1
    host._session_forgotten = False
    host._queue_only_checkpoint = True
    host._now_playing.SetValue("")
    host._sync_chapter_buttons()
    host._refresh_chapters()
    host._refresh_bookmarks()
    host._set_status(f"Restored {len(items)} queued items, stopped. Choose a playlist row to play.")
    return True


def restore_session(host: Any, *, autoplay: bool = False) -> bool:
    if getattr(host, "_safe_mode", False):
        return False
    path = _path()
    if not path.exists():
        return False
    try:
        if path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError("session exceeds size limit")
        raw = read_json(path, None)
        if isinstance(raw, dict) and raw.get("version") == 2:
            return _restore_stopped_queue(host, raw)
        items, index, position, order, whole_book, source = _validate(raw)
    except (ValueError, OSError):
        host._set_status(
            "Last session unavailable. Open its file or playlist again, or Forget Last Session."
        )
        host._announce(
            "Last listening session unavailable. Open its file or playlist again, or forget it."
        )
        return False
    current = Path(item_path(items[index]))
    chapters = host._read_chapters(current)
    if not host._player.load(str(current), chapters, resume_ms=position, autoplay=autoplay):
        host._announce("Could not restore the last listening session. Open the file again.")
        return False
    host._book_path = current
    host._book_key = str(source or current)
    host._chapters = chapters
    nodes = []
    stored_nodes = raw.get("nodes")
    queue_paths = {item_path(item) for item in items}
    for node in stored_nodes[:MAX_ROWS] if isinstance(stored_nodes, list) else []:
        if not isinstance(node, list) or len(node) != 3:
            continue
        title, payload, depth = node
        if not isinstance(title, str) or type(depth) is not int or not 1 <= depth <= 32:
            continue
        if not isinstance(payload, list) or len(payload) != 2:
            continue
        kind, value = payload
        if kind == "seek" and type(value) is int and value >= 0:
            nodes.append((title, ("seek", value), depth))
        elif kind == "track" and isinstance(value, list) and len(value) == 2:
            target = _local(value[0])
            if target and type(value[1]) is int and value[1] >= 0:
                # Only audio in this previously validated queue may be navigated.
                if str(target) in queue_paths:
                    nodes.append((title, ("track", (str(target), value[1])), depth))
    host._chapter_nodes = nodes or [(c.title, ("seek", int(c.start_ms)), 1) for c in chapters]
    host._replace_playlist(items, whole_book=whole_book, current=index)
    host._play_queue().order = order
    if source and _safe_file(source):
        host._remember_playlist_source(source)
    host._now_playing.SetValue(items[index][0])
    host._sync_chapter_buttons()
    host._refresh_chapters()
    host._refresh_bookmarks()
    host._session_forgotten = False
    from quill.core.media import format_spoken

    chapter = next((c.title for c in reversed(chapters) if c.start_ms <= position), "")
    detail = f", chapter {chapter}" if chapter else ""
    host._set_status(f"Restoring {items[index][0]}{detail} at {format_spoken(position)}.")
    return True


def continue_session(host: Any, _event: Any = None) -> None:
    if host._player.has_media():
        host._player.play()
        host._announce("Continuing current media.")
        return
    if not restore_session(host, autoplay=True):
        host._announce("Open a file or playlist to continue listening.")


def build_page(_host: Any, page: Any, sizer: Any) -> Any:
    import wx

    from quill.apps.player_transport import save_deck_pref

    label = wx.StaticText(page, label="When Player &starts:")
    choice = wx.Choice(page, choices=list(LABELS))
    from quill.ui.spoken_name import set_spoken_name

    choice.SetName("When Player starts")
    set_spoken_name(choice, "When Player starts")
    choice.SetHelpText(
        "Restore paused, resume playing automatically, or start fresh. "
        "Only local files are restored. A saved queue with no loaded track always stays stopped."
    )
    choice.SetSelection(MODES.index(startup_mode()))
    sizer.Add(label, 0, wx.ALL, 8)
    sizer.Add(choice, 0, wx.EXPAND | wx.ALL, 8)
    from quill.apps.player_transport import deck_pref

    classic = wx.CheckBox(page, label="Start in Classic &Keyboard Mode")
    classic.SetValue(deck_pref("classic_startup") == "on")
    classic.SetHelpText(
        "Opt in to the keyboard-only startup view. Ctrl+Alt+Shift+F6 restores normal layout. "
        "Safe Mode always starts normally."
    )
    sizer.Add(classic, 0, wx.ALL, 8)

    def save() -> None:
        save_deck_pref(KEY, MODES[choice.GetSelection()])
        save_deck_pref("classic_startup", "on" if classic.GetValue() else "off")

    return save


def register_preferences() -> None:
    from quill.apps.player_preference_pages import PlayerCategory, add_category

    add_category(
        PlayerCategory("Startup", "Startup: restore your last local listening session.", build_page)
    )


class PlayerSessionMixin:
    """Chapter and resume helpers shared by session restoration and opening a book."""

    _chapters: list

    def _welcome_back(self, resume_ms: int) -> str:
        """A spoken welcome-back recap: chapter (if known) + where you left off."""
        from quill.core.media import format_spoken

        where = format_spoken(resume_ms)
        chapter = self._chapter_title_at(resume_ms)
        if chapter:
            return f"Welcome back. {chapter}, resuming at {where}."
        return f"Welcome back. Resuming at {where}."

    def _chapter_title_at(self, ms: int) -> str:
        """The title of the chapter containing ``ms``, or '' when unknown."""
        best = ""
        for chapter in self._chapters:
            if getattr(chapter, "start_ms", 0) <= ms:
                best = getattr(chapter, "title", "") or best
            else:
                break
        return best

    @staticmethod
    def _read_chapters(path: Path) -> list:
        """Best-effort chapter extraction (ID3 / M4B); empty on any failure."""
        try:
            from quill.core.speech.audiobook import read_chapters

            return read_chapters(path)
        except Exception:  # noqa: BLE001 - a book without readable chapters still plays
            return []
