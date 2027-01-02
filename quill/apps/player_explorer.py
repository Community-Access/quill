"""Player-owned launch handling and UI for Explorer requests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media import player_explorer as model
from quill.core.media.player_playlist import item_path


def _folder_choice(host: Any, group: model.Group) -> list | Path | None:
    if not group.playlists:
        return group.audio
    from quill.apps.player_explorer_prefs import folder_mode

    mode = folder_mode()
    if mode == "audio" and group.audio:
        return group.audio
    if mode == "playlist" and len(group.playlists) == 1:
        return group.playlists[0]
    import wx

    from quill.ui.dialog_contract import _install_context_help

    choices = (["Folder audio, in natural order"] if group.audio else []) + [
        f"Playlist: {p.relative_to(group.folder)}" for p in group.playlists
    ]
    with wx.SingleChoiceDialog(  # dialog_button_contract: exempt
        host.frame,
        "Choose folder audio or a playlist. The two are not combined.",
        f"Choose audio from {group.folder.name}",
        choices,
    ) as dialog:
        dialog.SetHelpText(
            "Choose one playlist or folder audio. Escape cancels the entire request."
        )
        _install_context_help(dialog)
        if dialog.ShowModal() != wx.ID_OK:
            return None
        index = dialog.GetSelection()
    if group.audio and index == 0:
        return group.audio
    index -= int(bool(group.audio))
    return group.playlists[index] if 0 <= index < len(group.playlists) else None


def _scan_task(host: Any, work: Any, done: Any, fail: Any) -> None:
    """Run the disk work in the existing task manager with a cancellable native dialog."""
    import wx

    from quill.ui.dialog_contract import _install_context_help

    dialog = wx.ProgressDialog(
        "Preparing Explorer selection",
        "Checking local audio files...",
        maximum=100,
        parent=host.frame,
        style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME,
    )
    dialog.SetHelpText("Checking local audio. Cancel leaves playback and the playlist unchanged.")
    _install_context_help(dialog)
    timer = wx.Timer(dialog)
    active = True
    task = None

    def close() -> bool:
        nonlocal active
        if not active:
            return False
        active = False
        timer.Stop()
        dialog.Destroy()
        return True

    def pulse(_event: Any) -> None:
        if active and not dialog.Pulse()[0]:
            if task is not None:
                host._task_manager.cancel(task.operation_id)
            if close():
                fail(InterruptedError())

    def success(_op: str, value: Any) -> None:
        if close():
            done(value)

    def failure(_op: str, error: BaseException) -> None:
        if close():
            fail(error)

    dialog.Bind(wx.EVT_TIMER, pulse, timer)
    try:
        task = host._task_manager.submit(
            "player-explorer-scan",
            lambda cancellation_token, **_kw: work(cancellation_token.is_cancelled),
            on_success=success,
            on_failure=failure,
            timeout_seconds=45,
        )
        timer.Start(200)
    except RuntimeError as error:
        if close():
            fail(error)


def _resolve(selections: list, skipped: int, cancelled: Any) -> tuple[list, int]:
    result = []
    for item in selections:
        if cancelled():
            raise InterruptedError
        if isinstance(item, Path):
            rows, ignored = model.playlist(item, cancelled)
            skipped += ignored
            result.extend(rows)
        elif isinstance(item, list):
            result.extend(item)
        else:
            result.append(item)
        if len(result) > model.MAX_ROWS:
            raise model.SelectionLimitError("Selection exceeds the item limit")
    checked = []
    for item in result:
        if cancelled():
            raise InterruptedError
        path = model.local_path(item_path(item))
        if path is None or not path.is_file():
            skipped += 1
        else:
            checked.append(item)
    return checked, skipped


def guard_payload(host: Any, payload: tuple) -> bool:
    """Do not later follow a replaced link from a previously checked Explorer item."""
    location = item_path(("", payload))
    if location not in getattr(host, "_explorer_local_paths", set()):
        return True
    path = model.local_path(location)
    return path is not None and path.is_file()


def _adopt(host: Any, action: str, items: list, skipped: int) -> None:
    if not items:
        host._announce(
            f"No supported local audio found. {skipped} item(s) left out. Nothing changed."
        )
        return
    if action == "playlist":
        raise ValueError("Playlist export requires a reviewed destination")
    if action in ("play", "play-tree"):
        # Check/load the first new file before replacing the existing queue.
        first = model.local_path(item_path(items[0]))
        if first is None or not first.is_file():
            host._announce("First audio file is no longer available. Nothing changed.")
            return
        host._save_resume()
        chapters = host._read_chapters(first)
        # Your place in the file comes back, as it does with File > Open (Ctrl+O).
        from quill.core.paths import app_data_dir
        from quill.core.speech.listening_positions import load_position_ms

        resume = load_position_ms(app_data_dir(), first)
        if not host._player.load(str(first), chapters, resume_ms=resume, autoplay=True):
            host._announce(
                "Could not start the selected audio. The previous playlist was retained."
            )
            return
        host._replace_playlist(items, whole_book=False, current=0)
        host._explorer_local_paths = {item_path(item) for item in items}
        host._play_queue().order = list(range(len(items)))
        host._play_queue().stop_after_current = False
        host._continue_row = -1
        host._session_forgotten = False
        host._book_path, host._book_key = first, str(first)
        host._chapters = chapters
        host._chapter_nodes = [(c.title, ("seek", int(c.start_ms)), 1) for c in chapters]
        host._now_playing.SetValue(items[0][0])
        host._remember_played(items[0][0], str(first))
        host._sync_chapter_buttons()
        host._refresh_chapters()
        host._refresh_bookmarks()
        host._set_status(f"Playing {items[0][0]}")
        verb = "Started"
    else:
        existing = list(host._playlist)
        current = host._playlist_index
        if len(existing) + len(items) > model.MAX_ROWS:
            host._announce("Queue would exceed the item limit. Nothing changed.")
            return
        order = list(host._play_queue().order)
        at = current + 1 if action == "next" and 0 <= current < len(existing) else len(existing)
        new = existing[:at] + items + existing[at:]

        def remap(row):
            return row + len(items) if row >= at else row

        revised = [remap(row) for row in order]
        where = (
            revised.index(current) + 1 if action == "next" and current in revised else len(revised)
        )
        revised[where:where] = range(at, at + len(items))
        host._edit_playlist(new, current, "Explorer selection")
        selected = getattr(host, "_explorer_local_paths", set())
        selected = selected.intersection(item_path(item) for item in existing)
        host._explorer_local_paths = selected | {item_path(item) for item in items}
        host._play_queue().order = revised
        continuation = getattr(host, "_continue_row", -1)
        if continuation >= 0:
            host._continue_row = at if action == "next" and current >= 0 else remap(continuation)
        verb = "Queued"
        # A cold queue must survive closing or a second launch, without a
        # loaded media item being invented. Active/in-flight sessions keep
        # their existing checkpoint path.
        player = getattr(host, "_player", None)
        if current == -1 and getattr(host, "_book_path", None) is None and player is not None:
            from quill.apps import player_session

            if not player.has_media():
                host._session_forgotten = False
                host._queue_only_checkpoint = True
                if not player_session.save_session(host):
                    host._announce(
                        f"Queued {len(items)} item(s). {skipped} left out. "
                        "The queue could not be saved for next time."
                    )
                    return
    host._announce(f"{verb} {len(items)} item(s). {skipped} left out.")


def _enqueue(host: Any, work: model.Request | tuple[str, ...]) -> None:
    pending = getattr(host, "_explorer_pending", [])
    if len(pending) >= 16:
        host._announce("Too many Explorer requests. Try this selection again.")
        return
    pending.append(work)
    host._explorer_pending = pending
    host._announce("Explorer selection queued for review.")


def ordinary(host: Any, arguments: list[str]) -> None:
    """Do not let an ordinary Open With launch interleave a modal batch review."""
    if getattr(host, "_explorer_busy", False):
        _enqueue(host, tuple(arguments))
        return
    host._open_launch_arguments(arguments)


def _complete(host: Any) -> None:
    pending = getattr(host, "_explorer_pending", [])
    if not pending:
        host._explorer_busy = False
        return
    import wx

    def next_request() -> None:
        work = pending.pop(0)
        if isinstance(work, model.Request):
            host._explorer_busy = False
            accept(host, work)
        else:
            try:
                host._open_launch_arguments(list(work))
            finally:
                _complete(host)

    wx.CallAfter(next_request)


def accept(host: Any, request: model.Request) -> None:
    if getattr(host, "_safe_mode", False):
        host._announce("Explorer actions are unavailable in safe mode.")
        return
    if getattr(host, "_explorer_busy", False):
        _enqueue(host, request)
        return
    host._explorer_busy = True

    def fail(error: BaseException) -> None:
        if isinstance(error, InterruptedError):
            host._announce("Explorer selection cancelled. Nothing changed.")
        elif isinstance(error, model.SelectionLimitError):
            host._announce(f"{error}. Nothing changed.")
        else:
            host._announce("Could not prepare the selected audio. Nothing changed.")
        _complete(host)

    def planned(plan: model.Plan) -> None:
        selections = []
        skipped = plan.skipped
        for item in plan.selections:
            if isinstance(item, model.Group):
                chosen = _folder_choice(host, item)
                if chosen is None:
                    fail(InterruptedError())
                    return
                selections.append(chosen)
                skipped += item.skipped
            else:
                selections.append(item)

        def resolved(value: tuple[list, int]) -> None:
            if request.action == "playlist":
                from quill.apps.player_explorer_playlist import save_selection

                try:
                    save_selection(host, *value, _complete)
                except Exception as error:  # noqa: BLE001 - retire the batch on a UI failure
                    fail(error)
                return
            try:
                _adopt(host, request.action, *value)
            finally:
                _complete(host)

        _scan_task(host, lambda cancelled: _resolve(selections, skipped, cancelled), resolved, fail)

    _scan_task(host, lambda cancelled: model.inspect(request, cancelled), planned, fail)
