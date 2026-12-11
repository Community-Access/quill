"""Broadcast live, shared by QUILL Studio and QUILL Capture: set up, check, go live, mute, stop.

One implementation, two apps (CLAUDE.md: a second implementation is how the
family drifts). Each app mixes :class:`BroadcastLiveMixin` into its window and
answers a handful of ``_broadcast_*`` hooks -- its name, its settings file,
where screen readers are, how it keeps the computer awake -- and everything
else is here: the Go Live window, the check across every server, the passwords
in Windows Credential Manager (one per server and mount, shared between the
apps, so a server set up in Studio is ready in Capture), the live window, the
saved copy and its list of titles.

Settings are remembered in the app's own JSON file without any password.
Going live takes the shared microphone lock when the microphone is in the
stream, keeps the computer awake and turns on Do Not Disturb for the length of
the show, and restores both afterwards.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import wx

#: The protected-jobs key a live show holds, so closing the app asks first.
ON_AIR_JOB = "Broadcasting live"

__all__ = ["ON_AIR_JOB", "BroadcastLiveMixin"]


class BroadcastLiveMixin:
    """The Broadcast live commands. The host supplies the ``_broadcast_*`` hooks."""

    #: Said in "Studio is already going live." and used for the microphone lock.
    _broadcast_app_name = "Studio"
    #: Settings file in the app data folder.
    _broadcast_file = "studio-streams.json"
    #: Said when FFmpeg cannot be found.
    _broadcast_needs_ffmpeg = "Broadcasting needs FFmpeg, which was not found."

    # -- hooks (each app overrides what differs) ------------------------------------------

    def _broadcast_readers(self) -> list[tuple[str, int]]:
        """Running screen readers as ``(exe name, process id)``, most likely first."""
        from quill.platform.windows.process_loopback import READER_PROCESSES

        found: dict[str, int] = {}
        try:
            import psutil

            for process in psutil.process_iter(["pid", "name"]):
                name = str(process.info.get("name") or "").lower()
                if name in READER_PROCESSES and name not in found:
                    found[name] = int(process.info["pid"])
        except Exception:  # noqa: BLE001 - no reader list is still a usable window
            pass
        order = ("jfw.exe", "nvda.exe", "narrator.exe")
        rank = {name: index for index, name in enumerate(order)}
        return sorted(found.items(), key=lambda item: rank.get(item[0], len(order)))

    def _broadcast_ffmpeg(self) -> str:
        from quill.core.speech.ffmpeg import find_ffmpeg

        return find_ffmpeg() or ""

    def _broadcast_folder(self) -> Path:
        from quill.core.paths import app_data_dir

        return app_data_dir() / "broadcasts"

    def _broadcast_lifetime(self) -> Any:
        return None

    def _broadcast_release(self, lock: Any) -> None:
        if lock:
            try:
                lock.release()
            except Exception:  # noqa: BLE001 - a lock file we cannot remove times out
                pass

    def _broadcast_quiet(self, on: bool) -> None:
        """Keep the computer awake and notifications quiet for the length of the show."""
        from quill.platform.windows.focus_guard import DoNotDisturb, KeepAwake

        if on:
            from quill.core.paths import app_data_dir

            self._broadcast_awake = KeepAwake()
            if not self._broadcast_awake.acquire():
                self._broadcast_status("Windows did not keep the computer awake.")
            self._broadcast_dnd = DoNotDisturb(app_data_dir())
            problem = self._broadcast_dnd.start()
            if problem:
                self._announce(problem)  # type: ignore[attr-defined]
            return
        awake, self._broadcast_awake = getattr(self, "_broadcast_awake", None), None
        if awake is not None:
            awake.release()
        dnd, self._broadcast_dnd = getattr(self, "_broadcast_dnd", None), None
        if dnd is not None:
            dnd.stop()

    def _broadcast_status(self, text: str) -> None:
        """Put a sentence in the status bar without speaking it."""
        setter = getattr(self, "_set_status", None)
        if setter is not None:
            setter(text)

    def _broadcast_settled(self, sentence: str, *, status: str = "") -> None:
        self._announce(sentence)  # type: ignore[attr-defined]
        if status:
            self._broadcast_status(status)

    def _broadcast_refusal(self) -> str:
        """Why the app cannot go live right now, or ``""``."""
        return ""

    def _broadcast_changed(self) -> None:
        """Going live or stopping changed what else is available."""

    def _broadcast_parent(self) -> Any:
        return self.frame  # type: ignore[attr-defined]

    def _broadcast_call(self, current: Any, sound: dict) -> Any:
        """Studio's Stream a call guide; ``None`` hides the button."""
        return None

    _broadcast_has_call = False

    # -- sources the stream can carry ----------------------------------------------------

    def _stream_choices(self, saved) -> tuple[list, dict]:
        """``(StreamSource rows, source_id -> SoundSource)`` for this moment."""
        from quill.core.demo_recording import SoundSource
        from quill.core.streaming import StreamSource

        kept = {s.source_id: s for s in saved}
        sound: dict = {}
        rows = []

        def add(source: SoundSource, *, reader: bool = False) -> None:
            before = kept.get(source.source_id)
            rows.append(
                StreamSource(
                    source.source_id,
                    source.label,
                    on=bool(before and before.on and not reader),
                    level_db=before.level_db if before else 0.0,
                    is_screen_reader=reader,
                )
            )
            sound[source.source_id] = source

        add(SoundSource("microphone", "Microphone", "microphone", enabled=True))
        readers = self._broadcast_readers()
        reader_name, reader_pid = readers[0] if readers else ("", 0)
        add(
            SoundSource(
                "system",
                "System sound, without the screen reader" if reader_pid else "System sound",
                "system",
                enabled=True,
                exclude_process_id=reader_pid,
                exclude_name=reader_name,
            )
        )
        if reader_pid:
            add(
                SoundSource(
                    "screen_reader",
                    "Screen reader speech",
                    "screen-reader",
                    enabled=True,
                    process_id=reader_pid,
                    process_name=reader_name,
                ),
                reader=True,
            )
        try:
            from quill.platform.windows.audio_sessions import list_sessions

            for session in list_sessions():
                if session.process_id in (0, os.getpid(), reader_pid) or session.system_sounds:
                    continue
                if f"app-{session.name.lower()}" in sound:
                    # One row per program: two processes of one exe (browser or
                    # chat helpers) shared an id, so one was captured twice and
                    # the other never.
                    continue
                add(
                    SoundSource(
                        "application",
                        f"{session.name.removesuffix('.exe')} sound",
                        f"app-{session.name.lower()}",
                        enabled=True,
                        process_id=session.process_id,
                        process_name=session.name,
                    )
                )
        except Exception:  # noqa: BLE001 - programs are optional; the basics remain
            pass
        return rows, sound

    # -- settings and passwords ------------------------------------------------------------

    def _stream_settings(self):
        from quill.core.paths import app_data_dir
        from quill.core.storage import read_json
        from quill.core.streaming import StreamSettings, settings_from_dict

        data = read_json(app_data_dir() / self._broadcast_file, {})
        try:
            return settings_from_dict(data) if isinstance(data, dict) and data else StreamSettings()
        except (TypeError, ValueError):
            return StreamSettings()

    @staticmethod
    def _stream_password(settings) -> str:
        from quill.core.streaming import credential_name
        from quill.platform.windows.credential_manager import load_generic_credential

        try:
            stored = load_generic_credential(credential_name(settings))
        except Exception:  # noqa: BLE001 - no stored password is a Stop, not a crash
            return ""
        return stored.secret if stored else ""

    @classmethod
    def _stream_passwords(cls, settings) -> dict[str, str]:
        """Stored passwords for every other server, by Credential Manager name."""
        from quill.core.streaming import credential_name
        from quill.core.streaming_targets import target_for

        found: dict[str, str] = {}
        for destination in settings.destinations:
            target = target_for(settings, destination)
            secret = cls._stream_password(target)
            if secret:
                found[credential_name(target)] = secret
        return found

    @staticmethod
    def _save_stream_passwords(settings, password: str, passwords: Mapping[str, str]) -> str:
        """Remember every server's password; the first problem, or ``""``."""
        from quill.core.streaming import credential_name
        from quill.core.streaming_targets import targets
        from quill.platform.windows.credential_manager import save_generic_credential

        problem = ""
        for index, target in enumerate(targets(settings)):
            name = credential_name(target)
            secret = password if index == 0 else passwords.get(name, "")
            if not secret:
                continue
            try:
                save_generic_credential(name, secret, user_name=target.user)
            except Exception as error:  # noqa: BLE001 - going live still works this once
                problem = problem or str(error)
        return problem

    # -- the window ------------------------------------------------------------------------

    def broadcast_live(self) -> None:
        if getattr(self, "_live", None) is not None:
            self.show_live_window()
            return
        if getattr(self, "_live_starting", False):
            self._announce(f"{self._broadcast_app_name} is already going live.")  # type: ignore[attr-defined]
            return
        refusal = self._broadcast_refusal()
        if refusal:
            self._announce(refusal)  # type: ignore[attr-defined]
            return
        ffmpeg = self._broadcast_ffmpeg()
        if not ffmpeg:
            self._announce(self._broadcast_needs_ffmpeg)  # type: ignore[attr-defined]
            return
        from dataclasses import replace

        from quill.ui.studio_go_live import GoLiveDialog

        saved = self._stream_settings()
        rows, sound = self._stream_choices(saved.sources)
        settings = replace(saved, sources=tuple(rows))
        if not settings.archive_folder:
            settings = replace(settings, archive_folder=str(self._broadcast_folder()))
        holder: dict[str, Any] = {}

        def extra() -> dict[str, str]:
            dialog = holder.get("dialog")
            return dict(dialog.extra_passwords) if dialog is not None else {}

        dialog = GoLiveDialog(
            self._broadcast_parent(),
            settings,
            self._stream_password(settings),
            check=lambda s, p, done: self._check_stream(s, p, done, extra()),
            test=lambda s, p: self._test_stream(s, p, ffmpeg, extra()),
            stream_call=(
                (lambda current: self._broadcast_call(current, sound))
                if self._broadcast_has_call
                else None
            ),
            confirm=lambda text, title: (
                self._show_message_box(text, title, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING)  # type: ignore[attr-defined]
                in (wx.YES, wx.ID_YES)
            ),
            extra_passwords=self._stream_passwords(settings),
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
        )
        holder["dialog"] = dialog
        try:
            if self._show_modal_dialog(dialog, "Broadcast live") != wx.ID_OK or not dialog.checked:  # type: ignore[attr-defined]
                return
            settings, password = dialog.checked
            passwords = dict(dialog.extra_passwords)
        finally:
            dialog.Destroy()
        self._start_stream(settings, password, sound, ffmpeg, passwords)

    def _check_stream(self, settings, password, done, passwords=None) -> None:
        from quill.core.streaming import can_start_stream, credential_name
        from quill.core.streaming_targets import preflight_targets, summary_targets

        every = {credential_name(settings): password, **dict(passwords or {})}
        findings = preflight_targets(settings, every)
        done(summary_targets(settings, findings), can_start_stream(findings))

    def _test_stream(self, settings, password, ffmpeg, passwords=None) -> None:
        from quill.core.streaming import credential_name
        from quill.core.streaming_targets import describe_target, targets

        every = targets(settings)
        keys = dict(passwords or {})
        self._announce(  # type: ignore[attr-defined]
            "Testing the connection." if len(every) == 1 else f"Testing {len(every)} servers."
        )

        def work(**_kwargs):
            from quill.platform.windows.live_stream import test_connection

            if len(every) == 1:
                return test_connection(settings, password, ffmpeg)
            lines = []
            for index, target in enumerate(every):
                secret = password if index == 0 else keys.get(credential_name(target), "")
                problem = (
                    test_connection(target, secret, ffmpeg) if secret else "No password is stored."
                )
                lines.append(f"{describe_target(target, index)}: {problem or 'accepted.'}")
            return " ".join(lines)

        def said(_task, problem) -> None:
            if len(every) == 1:
                self._announce(problem or "The server accepted the test. Nobody heard it.")  # type: ignore[attr-defined]
            else:
                self._announce(f"{problem} Nobody heard the tests.")  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Test a stream connection",
            work,
            on_success=said,
            on_failure=lambda _t, error: self._announce(f"The test could not run: {error}"),  # type: ignore[attr-defined]
            ui_lifetime=self._broadcast_lifetime(),
        )

    # -- live ------------------------------------------------------------------------------

    def _start_stream(self, settings, password, sound, ffmpeg, passwords=None) -> None:
        from dataclasses import replace

        from quill.core import storage
        from quill.core.demo_recording import unique_path
        from quill.core.paths import app_data_dir
        from quill.core.reported_save import save_reported
        from quill.core.streaming import settings_to_dict
        from quill.core.streaming_targets import archive_name
        from quill.platform.windows.live_stream import LiveStream

        passwords = dict(passwords or {})
        problem = self._save_stream_passwords(settings, password, passwords)
        if problem:
            self._announce(f"The password could not be remembered: {problem}")  # type: ignore[attr-defined]
        # Going live still works this once; a failed save is said in Activity.
        path, document = app_data_dir() / self._broadcast_file, settings_to_dict(settings)
        save_reported(
            f"QUILL {self._broadcast_app_name}'s streaming settings",
            path,
            lambda: storage.write_json_atomic(path, document),
        )
        levels = {s.source_id: s.level_db for s in settings.enabled()}
        chosen = [
            replace(sound[s.source_id], level_db=levels.get(s.source_id, 0.0))
            for s in settings.enabled()
            if s.source_id in sound
        ]
        lock = None
        if any(source.kind == "microphone" for source in chosen):
            from quill.core.demo_recording import MICROPHONE_KEY
            from quill.core.dictation_owner import MicrophoneLock

            lock = MicrophoneLock(self._broadcast_app_name.lower(), key=MICROPHONE_KEY)
            refusal = lock.take()
            if refusal:
                self._announce(refusal)  # type: ignore[attr-defined]
                return
        archive = ""
        try:
            if settings.archive:
                name = archive_name(settings, datetime.now())
                folder = Path(settings.archive_folder)
                archive = str(unique_path(folder / name)) if "%" not in name else str(folder / name)
                folder.mkdir(parents=True, exist_ok=True)
            stream = LiveStream(
                settings,
                password,
                ffmpeg=ffmpeg,
                sources=chosen,
                on_event=lambda text, failure: wx.CallAfter(self._stream_event, text, failure),
                archive_path=archive,
                studio_pid=os.getpid(),
                passwords=passwords,
            )
        except Exception as error:  # noqa: BLE001 - never leave the microphone held
            self._broadcast_release(lock)
            self._announce(f"Could not go live: {error}")  # type: ignore[attr-defined]
            return
        self._broadcast_settled("Going live.")
        self._live_starting = True
        self._broadcast_changed()

        def work(**_kwargs):
            try:
                stream.start()
            except BaseException:
                stream.stop()  # here, not on the UI thread: it can wait 17 seconds
                raise

        def live(_task, _result):
            from quill.ui.studio_live_status import LiveStatusFrame

            self._live_starting = False
            self._live, self._live_lock = stream, lock
            jobs = getattr(self, "_protected_background_jobs", None)
            if jobs is not None:
                jobs[ON_AIR_JOB] = ON_AIR_JOB
            self._broadcast_quiet(True)
            self._live_status = LiveStatusFrame(
                status=stream.status_line,
                update_title=self._update_stream_title,
                mute=self.mute_broadcast,
                stop=self.stop_broadcast,
            )
            self._live_status.ShowWithoutActivating()
            self._broadcast_changed()
            # "On air." comes from the stream itself, once the server has taken
            # two seconds of audio (BCAST-027): a connection alone is not a show.

        def failed(_task, error):
            self._live_starting = False
            self._broadcast_release(lock)
            self._announce(f"Could not go live: {error}")  # type: ignore[attr-defined]
            self._broadcast_changed()

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Go live",
            work,
            on_success=live,
            on_failure=failed,
            ui_lifetime=self._broadcast_lifetime(),
        )

    def _stream_event(self, text: str, failure: bool) -> None:
        from quill.platform.windows.live_stream_air import BACK_ON_AIR, ON_AIR

        self._broadcast_status(text)
        # GATE-13: a title read from the now-playing file is the status bar's,
        # not speech; failures, and the moment the show is really on air, speak.
        if failure or text.endswith((ON_AIR, BACK_ON_AIR)) or not getattr(self, "_live", None):
            self._announce(text)  # type: ignore[attr-defined]

    def _update_stream_title(self, title: str) -> None:
        from quill.core.streaming_targets import clean_title

        stream = getattr(self, "_live", None)
        title = clean_title(title or "")
        if stream is None or not title:
            return

        def work(**_kwargs):
            return stream.update_title(title)

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Update the stream title",
            work,
            on_success=lambda _t, problem: self._announce(problem or "Title updated."),  # type: ignore[attr-defined]
            ui_lifetime=self._broadcast_lifetime(),
        )

    def show_live_window(self) -> None:
        status = getattr(self, "_live_status", None)
        if status:
            status.Show()
            status.Raise()
        else:
            self._announce("Nothing is being broadcast.")  # type: ignore[attr-defined]

    def mute_broadcast(self) -> None:
        stream = getattr(self, "_live", None)
        if stream is None:
            self._announce("Nothing is being broadcast.")  # type: ignore[attr-defined]
            return
        muted = not stream.mixer.public_muted
        stream.set_public_muted(muted)
        status = getattr(self, "_live_status", None)
        if status:
            status.set_muted(muted)
        self._broadcast_settled(
            "Everything public is muted." if muted else "Public sound is back on."
        )

    def stop_broadcast(self) -> None:
        stream = getattr(self, "_live", None)
        if stream is None:
            self._announce("Nothing is being broadcast.")  # type: ignore[attr-defined]
            return
        self._live = None
        jobs = getattr(self, "_protected_background_jobs", None)
        if jobs is not None:
            jobs.pop(ON_AIR_JOB, None)
        status, self._live_status = getattr(self, "_live_status", None), None
        if status:
            status.finish()
        lock, self._live_lock = getattr(self, "_live_lock", None), None

        def work(**_kwargs):
            stream.stop()

        def done(_task, _result):
            self._broadcast_release(lock)
            self._broadcast_quiet(False)
            self._broadcast_changed()
            self._said_ended(stream)

        self._task_manager.submit(  # type: ignore[attr-defined]
            "Stop broadcasting",
            work,
            on_success=done,
            on_failure=done,
            ui_lifetime=self._broadcast_lifetime(),
        )

    def _said_ended(self, stream: Any) -> None:
        """UX-013: the state first, the place only in the status bar and Activity."""
        archive = stream.archive_path
        saved: Callable[[], list[str]] | None = getattr(stream, "saved_files", None)
        files = saved() if saved is not None else ([archive] if archive else [])
        files = files or ([archive] if archive and "%" not in archive else [])
        if not archive:
            self._broadcast_settled("Broadcast ended.")
            return
        parts = len(files)
        sentence = "Broadcast ended. " + (
            f"The copy was saved in {parts} parts." if parts > 1 else "A copy was saved."
        )
        first = files[0] if files else archive
        self._broadcast_settled(sentence, status=f"Broadcast ended. Saved copy: {first}")
        from quill.core.action_feedback import place_of
        from quill.ui.outcome_report import keep_outcome

        what = (
            f"Broadcast ended. Copy saved as {place_of(first)}."
            if parts <= 1
            else f"Broadcast ended. Copy saved in {parts} parts, starting with {place_of(first)}."
        )
        keep_outcome("Broadcast", what, path=first)  # FUX-04: stays findable, Open Folder

    def _stream_shutdown(self) -> None:
        """On exit while on air: the status window and its timer go too (or the
        app never exits), and the microphone lock is handed back."""
        stream = getattr(self, "_live", None)
        if stream is None:
            return
        self._live = None
        jobs = getattr(self, "_protected_background_jobs", None)
        if jobs is not None:
            jobs.pop(ON_AIR_JOB, None)
        status, self._live_status = getattr(self, "_live_status", None), None
        if status:
            status.finish()
        try:
            stream.stop()
        finally:
            self._broadcast_release(getattr(self, "_live_lock", None))
            self._live_lock = None
            self._broadcast_quiet(False)
