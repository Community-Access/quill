"""Durable, source-preserving Scan watch-folder staging.

The watch service's profiles and manager supply configuration and lifecycle.
Its JSON queue cannot be the authority here: it logs persistence failures and
signs the source *after* an action. SQLite instead records each observed source
version and a private, atomically published copy before offering it to Scan.

``ready`` means staged, not imported or saved. The UI must keep the staged copy
until its destination document is durably saved. It may then acknowledge the
item. A crash between saving a document and acknowledging it can cause a repeat
offer: the UI must reconcile item IDs with its own durable document metadata.
No callback in this module touches GUI state.
"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import sqlite3
import stat
import threading
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from quill.core.storage import write_json_atomic
from quill.core.watch_profile_store import WatchProfileStore
from quill.core.watch_profiles import POST_LEAVE, WatchManager, WatchProfile
from quill.core.watch_queue import file_signature
from quill.core.watch_service import WatchService
from quill.io.scanning.inbox import KES_SUFFIX, PDF_SUFFIX, PICTURE_SUFFIXES

SEPARATE_DOCUMENT = "separate_document"
CURRENT_SESSION = "current_session"
MANUAL_DELIVERY_PAUSED = "Manual delivery requested; automatic delivery is paused for this item."
_MODES = {SEPARATE_DOCUMENT, CURRENT_SESSION}
_SUFFIXES = (*PICTURE_SUFFIXES, PDF_SUFFIX, KES_SUFFIX)
_ACTION = "scan_stage"


@dataclass(frozen=True, slots=True)
class StagedScan:
    item_id: str
    source_path: Path
    profile_id: str
    mode: str
    state: str
    staged_path: Path | None
    attempts: int
    message: str


def _signature(path: Path) -> tuple[int, int, int, int, int]:
    st = path.stat()
    if not stat.S_ISREG(st.st_mode):
        raise OSError("Source is not a regular file")
    size, modified = file_signature(path)
    if (size, modified) != (st.st_size, st.st_mtime_ns):
        raise OSError("Source changed while inspecting it")
    return (size, modified, st.st_ctime_ns, st.st_dev, st.st_ino)


def _signature_text(path: Path) -> str:
    return json.dumps(_signature(path), separators=(",", ":"))


def _files(profile: WatchProfile) -> Iterator[Path]:
    root = Path(profile.folder_path)

    def failed(error: OSError) -> None:
        raise error

    for folder, dirs, names in os.walk(root, onerror=failed, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(folder) / name).is_symlink()]
        for name in sorted(names, key=str.casefold):
            path = Path(folder) / name
            if path.suffix.lower() not in _SUFFIXES or path.is_symlink():
                continue
            yield path
        if not profile.include_subfolders:
            break
    if not root.is_dir():
        raise OSError(f"Watch folder is unavailable: {root}")


class _ScanManager(WatchManager):
    """Use core manager lifecycle with Scan's own discovery and baseline."""

    def __init__(self, backend: WatchedFolders) -> None:
        super().__init__(backend.service.queue)
        self._backend = backend

    def _poll_loop(self, profile: WatchProfile, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            try:
                self._backend.poll_profile(profile)
                self._clear_error(profile.profile_id)
            except Exception as error:
                self._record_error(profile.profile_id, error)
                self._backend._events.put(("watch_error", profile.profile_id))
            stop_event.wait(self.poll_seconds_for(profile))

    def stop(self, *, wait_seconds: float = 5.0) -> None:
        # Core's bounded join is unsuitable before closing the staging database.
        _ = wait_seconds
        with self._lock:
            events = list(self._stop_events.values())
            threads = list(self._threads.values())
            self._stop_events.clear()
            self._threads.clear()
            self._running = False
        for event in events:
            event.set()
        for thread in threads:
            thread.join()


class WatchedFolders:
    """One local owner of Scan watch profiles, staging, and delivery state.

    The data directory must be private to this instance and outside watched
    folders. Keep it across launches. A process lock rejects a second owner.
    Polling requires the same source signature on two observations, separated
    by ``settle_seconds``; no heuristic can prove a sync client is finished.
    Lifecycle and profile operations can block on filesystem I/O, including
    an indefinitely stalled network share. Call them outside the UI thread;
    resources and the process lock remain held until stop/close completes.
    Do not start a second owner while shutdown is pending.
    """

    def __init__(self, data_dir: Path, *, settle_seconds: float = 2.0) -> None:
        self.data_dir = Path(data_dir).expanduser().resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock_file = (self.data_dir / "scan-watch.lock").open("a+b")
        try:
            if self._lock_file.seek(0, os.SEEK_END) == 0:
                self._lock_file.write(b"\0")
                self._lock_file.flush()
            self._lock_file.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self._lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(  # type: ignore[attr-defined]
                    self._lock_file.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB,  # type: ignore[attr-defined]
                )
        except OSError:
            self._lock_file.close()
            raise RuntimeError("Scan watch data is already in use") from None
        try:
            profile_path = self.data_dir / "watch" / "watch-profiles.json"
            expected_profiles: list[WatchProfile] = []
            if profile_path.exists():
                data = json.loads(profile_path.read_text(encoding="utf-8"))
                if not isinstance(data, dict) or not isinstance(data.get("profiles"), list):
                    raise ValueError("Invalid Scan watch profile store")
                entries = data["profiles"]
                if any(
                    not isinstance(entry, dict)
                    or not isinstance(entry.get("profile_id"), str)
                    or not entry["profile_id"]
                    for entry in entries
                ):
                    raise ValueError("Invalid Scan watch profile record")
                if len({entry["profile_id"] for entry in entries}) != len(entries):
                    raise ValueError("Duplicate Scan watch profile ID")
                expected_profiles = [WatchProfile.from_dict(entry) for entry in entries]
            self.service = WatchService(data_dir=self.data_dir)
            if self.service.profiles() != expected_profiles:
                raise OSError("Could not verify the Scan watch profile store")
            self._mutex = threading.RLock()
            self._lifecycle_lock = threading.RLock()
            self._staging_lock = threading.Lock()
            self._forced_pause = False
            self._events: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()
            self._observed: dict[tuple[str, str], tuple[str, float]] = {}
            self._settle = max(0.0, float(settle_seconds))
            self._stage_dir = self.data_dir / "staged"
            self._stage_dir.mkdir(exist_ok=True)
            database_path = self.data_dir / "scan-watch.sqlite3"
            if profile_path.exists() and not database_path.exists():
                raise OSError("Scan watch state is missing; refusing to restart monitoring")
            self._db = sqlite3.connect(database_path, check_same_thread=False)
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.executescript("""
                CREATE TABLE IF NOT EXISTS baselines (profile_id TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, source TEXT NOT NULL, signature TEXT NOT NULL,
                    profile_id TEXT NOT NULL, mode TEXT NOT NULL, state TEXT NOT NULL,
                    staged TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0,
                    message TEXT NOT NULL DEFAULT '', not_before REAL NOT NULL DEFAULT 0,
                    UNIQUE(source, signature)
                );
            """)
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                with self._db:
                    self._db.execute(
                        "CREATE TABLE watch_control (id INTEGER PRIMARY KEY CHECK(id=1),"
                        " paused INTEGER NOT NULL CHECK(paused IN (0,1)))"
                    )
                    self._db.execute("INSERT INTO watch_control VALUES(1,0)")
                    self._db.execute("CREATE TABLE removed_profiles (profile_id TEXT PRIMARY KEY)")
                    self._db.execute("PRAGMA user_version=1")
            elif version != 1:
                raise ValueError(f"Unsupported Scan watch state version: {version}")
            self._paused_locked()
            self._db.execute("SELECT profile_id FROM removed_profiles LIMIT 1").fetchone()
            with self._db:
                self._db.execute("UPDATE jobs SET state='queued' WHERE state='staging'")
            self.manager = _ScanManager(self)
            self._stop = threading.Event()
            self._wake = threading.Event()
            self._thread: threading.Thread | None = None
            self._closed = False
            self.last_error = ""
        except BaseException:
            if hasattr(self, "_db"):
                self._db.close()
            self._lock_file.close()
            raise

    def add_folder(
        self,
        folder: Path,
        *,
        mode: str = SEPARATE_DOCUMENT,
        process_existing: bool = False,
        include_subfolders: bool = False,
        poll_interval_seconds: int = 5,
        auto_output: Path | None = None,
        auto_current: bool = False,
    ) -> WatchProfile:
        """Snapshot existing files and persist a Scan profile while stopped.

        A snapshot enumerates and signs files sequentially, not at a single
        filesystem instant. An inspection failure aborts profile creation.
        """
        with self._lifecycle_lock:
            return self._add_folder(
                folder,
                mode=mode,
                process_existing=process_existing,
                include_subfolders=include_subfolders,
                poll_interval_seconds=poll_interval_seconds,
                auto_output=auto_output,
                auto_current=auto_current,
            )

    def _add_folder(
        self,
        folder: Path,
        *,
        mode: str,
        process_existing: bool,
        include_subfolders: bool,
        poll_interval_seconds: int,
        auto_output: Path | None,
        auto_current: bool,
    ) -> WatchProfile:
        if self._closed:
            raise RuntimeError("Scan watch is closed")
        if self.manager.is_running:
            raise RuntimeError("Stop watching before changing folders")
        if mode not in _MODES:
            raise ValueError("Unknown Scan destination mode")
        root = Path(folder).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f"Watch folder is unavailable: {root}")
        if self.data_dir == root or self.data_dir.is_relative_to(root):
            raise ValueError("Scan watch data must be outside watched folders")
        auto_dir = None
        if auto_output is not None:
            if mode != SEPARATE_DOCUMENT:
                raise ValueError("Automatic delivery requires separate documents")
            auto_dir = Path(auto_output).expanduser().resolve()
            if not auto_dir.is_dir():
                raise ValueError(f"Automatic output folder is unavailable: {auto_dir}")
            if auto_dir == root or auto_dir.is_relative_to(root):
                raise ValueError("Automatic output must be outside the watched folder")
            if auto_dir == self.data_dir or auto_dir.is_relative_to(self.data_dir):
                raise ValueError("Automatic output must be outside Scan watch data")
        for existing in self.profiles():
            other = Path(existing.folder_path).resolve()
            if root == other or root.is_relative_to(other) or other.is_relative_to(root):
                raise ValueError("Overlapping Scan watch folders are not supported")
            if auto_dir is not None and (auto_dir == other or auto_dir.is_relative_to(other)):
                raise ValueError("Automatic output must be outside all watched folders")
            existing_output = existing.action_options.get("auto_output")
            if isinstance(existing_output, str):
                other_output = Path(existing_output).resolve()
                if other_output == root or other_output.is_relative_to(root):
                    raise ValueError("A watch folder cannot contain an automatic output folder")
        if auto_current and mode != CURRENT_SESSION:
            raise ValueError("Automatic current-session delivery needs Current session")
        profile = WatchProfile(
            profile_id=uuid.uuid4().hex,
            name=root.name or str(root),
            enabled=True,
            folder_path=str(root),
            include_subfolders=include_subfolders,
            process_existing=process_existing,
            suffixes=_SUFFIXES,
            min_age_seconds=0,
            poll_interval_seconds=poll_interval_seconds,
            action_id=_ACTION,
            action_options={
                "mode": mode,
                **({"auto_output": str(auto_dir)} if auto_dir is not None else {}),
                **({"auto_current": True} if auto_current else {}),
            },
            post_action=POST_LEAVE,
        ).normalized()
        baseline = (
            [(str(path.resolve()), _signature_text(path)) for path in _files(profile)]
            if not process_existing
            else []
        )
        with self._mutex, self._db:
            for source, signature in baseline:
                self._db.execute(
                    "INSERT OR IGNORE INTO jobs(id,source,signature,profile_id,mode,state)"
                    " VALUES(?,?,?,?,?,'ignored')",
                    (uuid.uuid4().hex, source, signature, profile.profile_id, mode),
                )
            self._db.execute("INSERT INTO baselines VALUES(?)", (profile.profile_id,))
            profile = self.service.add_profile(profile)
            # The core store logs write errors instead of raising.
            path = self.data_dir / "watch" / "watch-profiles.json"
            try:
                stored = json.loads(path.read_text(encoding="utf-8"))["profiles"]
                if not any(item.get("profile_id") == profile.profile_id for item in stored):
                    raise ValueError("profile missing")
            except (OSError, ValueError, KeyError, TypeError) as error:
                self.service.store.delete(profile.profile_id)
                raise OSError("Could not persist Scan watch profile") from error
        return profile

    def profiles(self) -> list[WatchProfile]:
        with self._mutex:
            removed = {
                row[0] for row in self._db.execute("SELECT profile_id FROM removed_profiles")
            }
            return [p for p in self.service.profiles() if p.profile_id not in removed]

    def automatic_output(self, profile: WatchProfile) -> Path:
        """Recheck a configured destination before each automatic delivery."""
        value = profile.action_options.get("auto_output")
        if (
            not isinstance(value, str)
            or not value
            or profile.action_options.get("mode") != (SEPARATE_DOCUMENT)
        ):
            raise ValueError("Invalid automatic Scan output folder")
        path = Path(value)
        if not path.is_absolute():
            raise ValueError("Automatic output must be an absolute path")
        output = path.resolve()
        if not output.is_dir():
            raise ValueError(f"Automatic output folder is unavailable: {output}")
        if output == self.data_dir or output.is_relative_to(self.data_dir):
            raise ValueError("Automatic output must be outside Scan watch data")
        for watched in self.profiles():
            root = Path(watched.folder_path).resolve()
            if output == root or output.is_relative_to(root):
                raise ValueError("Automatic output must be outside all watched folders")
        return output

    def _paused_locked(self) -> bool:
        row = self._db.execute("SELECT paused FROM watch_control WHERE id=1").fetchone()
        if row is None or type(row[0]) is not int or row[0] not in (0, 1):
            raise ValueError("Invalid Scan watch pause state; monitoring is disabled")
        return bool(row[0])

    @property
    def is_paused(self) -> bool:
        """Whether the durable pause, or a failed pause write, blocks intake."""
        with self._mutex:
            return self._forced_pause or self._paused_locked()

    def _set_paused_locked(self, paused: bool) -> None:
        with self._db:
            result = self._db.execute(
                "UPDATE watch_control SET paused=? WHERE id=1", (int(paused),)
            )
            if result.rowcount != 1:
                raise ValueError("Scan watch pause state is missing")
        if self._paused_locked() != paused:
            raise OSError("Could not verify Scan watch pause state")

    def pause(self) -> None:
        """Persist a pause and stop intake; an already-copying item may finish.

        A failed state write still stops this instance and raises. The caller
        must report that pause could not be made durable before exiting.
        """
        with self._lifecycle_lock:
            if self._closed:
                raise RuntimeError("Scan watch is closed")
            try:
                with self._mutex:
                    self._forced_pause = True
                    self._set_paused_locked(True)
                    self._forced_pause = False
            finally:
                self._stop_locked()

    def resume(self) -> list[str]:
        """Explicitly resume monitoring; on startup failure remain paused."""
        with self._lifecycle_lock:
            if self._closed:
                raise RuntimeError("Scan watch is closed")
            self._validate_profiles(self.profiles())
            with self._mutex:
                self._forced_pause = True
                try:
                    self._set_paused_locked(False)
                except BaseException:
                    # A failed verification may follow a successful commit.
                    self._set_paused_locked(True)
                    self._forced_pause = False
                    raise
                self._forced_pause = False
            try:
                return self._start_locked()
            except BaseException:
                self._stop_locked()
                with self._mutex:
                    self._forced_pause = True
                    self._set_paused_locked(True)
                    self._forced_pause = False
                raise

    def remove_folder(self, profile_id: str) -> bool:
        """Remove a stopped profile without deleting any queued or staged data.

        Removal is journaled before updating the profile file. If that update
        fails, the tombstone still prevents monitoring; retry this method to
        finish removing the stale profile record.
        """
        with self._lifecycle_lock:
            if self._closed:
                raise RuntimeError("Scan watch is closed")
            if self.manager.is_running:
                raise RuntimeError("Stop watching before removing folders")
            with self._mutex:
                removed = self._db.execute(
                    "SELECT 1 FROM removed_profiles WHERE profile_id=?", (profile_id,)
                ).fetchone()
                existing = self.service.store.get(profile_id)
                if existing is None and not removed:
                    return False
                if not removed:
                    with self._db:
                        self._db.execute(
                            "INSERT INTO removed_profiles(profile_id) VALUES(?)", (profile_id,)
                        )
                    if not self._db.execute(
                        "SELECT 1 FROM removed_profiles WHERE profile_id=?", (profile_id,)
                    ).fetchone():
                        raise OSError("Could not verify Scan watch profile removal")
                path = self.data_dir / "watch" / "watch-profiles.json"
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if not isinstance(data, dict) or not isinstance(data.get("profiles"), list):
                        raise ValueError("Invalid profile store")
                    profiles = data["profiles"]
                    if any(not isinstance(entry, dict) for entry in profiles):
                        raise ValueError("Invalid profile record")
                    remaining = [
                        entry for entry in profiles if entry.get("profile_id") != profile_id
                    ]
                    if len(remaining) != len(profiles):
                        data["profiles"] = remaining
                        write_json_atomic(path, data)
                    stored = json.loads(path.read_text(encoding="utf-8"))
                    if stored != data:
                        raise ValueError("Profile store verification failed")
                    reloaded = WatchProfileStore(storage_path=path)
                    expected = [WatchProfile.from_dict(entry) for entry in remaining]
                    if reloaded.profiles() != expected:
                        raise ValueError("Profile reload verification failed")
                    self.service.store = reloaded
                except (OSError, ValueError, TypeError, KeyError) as error:
                    raise OSError(
                        "Profile removal is recorded, but the profile file could not be "
                        "updated; retry removal"
                    ) from error
                self._observed = {
                    key: value for key, value in self._observed.items() if key[0] != profile_id
                }
                return True

    def start(self) -> list[str]:
        """Start explicitly unless the persisted pause is active."""
        with self._lifecycle_lock:
            return self._start_locked()

    @staticmethod
    def _validate_profiles(profiles: list[WatchProfile]) -> None:
        for profile in profiles:
            if profile.action_id != _ACTION or profile.post_action != POST_LEAVE:
                raise ValueError("Invalid Scan watch profile")
            if profile.action_options.get("mode") not in _MODES:
                raise ValueError("Invalid Scan destination mode")
            auto_output = profile.action_options.get("auto_output")
            if auto_output is not None and (
                not isinstance(auto_output, str)
                or not auto_output
                or not Path(auto_output).is_absolute()
                or profile.action_options.get("mode") != SEPARATE_DOCUMENT
            ):
                raise ValueError("Invalid automatic Scan output folder")
            auto_current = profile.action_options.get("auto_current", False)
            if type(auto_current) is not bool or (
                auto_current and profile.action_options.get("mode") != CURRENT_SESSION
            ):
                raise ValueError("Invalid automatic current-session setting")
            problems = profile.validate()
            if profile.enabled and problems:
                raise ValueError("; ".join(problems))

    def _start_locked(self) -> list[str]:
        if self._closed:
            raise RuntimeError("Scan watch is closed")
        if self.is_paused:
            return []
        if self.manager.is_running:
            return list(self.manager.active_profile_ids())
        profiles = self.profiles()
        self._validate_profiles(profiles)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="scan-watch-staging", daemon=True)
        self._thread.start()
        try:
            started = self.manager.start(profiles)
            if set(started) != {profile.profile_id for profile in profiles if profile.enabled}:
                raise OSError("One or more Scan watch folders could not be started")
            return started
        except BaseException:
            self._stop.set()
            self._wake.set()
            self.manager.stop()
            self._thread.join()
            self._thread = None
            raise

    def stop(self) -> None:
        """Stop this instance without changing the persistent pause."""
        with self._lifecycle_lock:
            self._stop_locked()

    def _stop_locked(self) -> None:
        self.manager.stop()
        self._stop.set()
        self._wake.set()
        if self._thread is not None:
            self._thread.join()
            self._thread = None

    def close(self) -> None:
        with self._lifecycle_lock:
            if not self._closed:
                self._stop_locked()
                with self._staging_lock, self._mutex:
                    self._db.close()
                    self._lock_file.close()
                    self._closed = True

    def __enter__(self) -> WatchedFolders:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def poll_profile(self, profile: WatchProfile) -> None:
        """One discovery pass; also useful for deterministic tests."""
        with self._mutex:
            if self._profile_blocked_locked(profile.profile_id):
                return
        paths = list(_files(profile))
        mode = str(profile.action_options["mode"])
        with self._mutex:
            if self._profile_blocked_locked(profile.profile_id):
                return
            initialized = self._db.execute(
                "SELECT 1 FROM baselines WHERE profile_id=?", (profile.profile_id,)
            ).fetchone()
            if not initialized:
                # Legacy profiles and a crash between the profile-file write
                # and SQLite commit have no reliable snapshot. Offer all files
                # rather than silently discarding potentially new arrivals.
                with self._db:
                    self._db.execute("INSERT INTO baselines VALUES(?)", (profile.profile_id,))
        now = time.monotonic()
        for path in paths:
            source = str(path.resolve())
            try:
                signature = _signature_text(path)
                if _signature(path)[0] <= 0:
                    continue
            except OSError:
                continue
            key = (profile.profile_id, source)
            with self._mutex:
                if self._profile_blocked_locked(profile.profile_id):
                    return
                old = self._observed.get(key)
                if old is None or old[0] != signature:
                    self._observed[key] = (signature, now)
                    continue
                if now - old[1] < self._settle:
                    continue
                item_id = uuid.uuid4().hex
                with self._db:
                    result = self._db.execute(
                        "INSERT OR IGNORE INTO jobs(id,source,signature,profile_id,mode,state)"
                        " VALUES(?,?,?,?,?,'queued')",
                        (item_id, source, signature, profile.profile_id, mode),
                    )
                if result.rowcount:
                    self._events.put(("queued", item_id))
                    self._wake.set()

    def _profile_blocked_locked(self, profile_id: str) -> bool:
        return (
            self._forced_pause
            or self._paused_locked()
            or self._db.execute(
                "SELECT 1 FROM removed_profiles WHERE profile_id=?", (profile_id,)
            ).fetchone()
            is not None
        )

    def stage_once(self) -> bool:
        """Claim and stage one queued job. No GUI/session import is performed."""
        with self._staging_lock:
            if self._closed:
                raise RuntimeError("Scan watch is closed")
            return self._stage_once()

    def _stage_once(self) -> bool:
        with self._mutex:
            if self._forced_pause or self._paused_locked():
                return False
            row = self._db.execute(
                "SELECT id,source,signature FROM jobs WHERE state='queued' AND not_before<=?"
                " ORDER BY rowid LIMIT 1",
                (time.time(),),
            ).fetchone()
            if row is None:
                return False
            item_id, source, signature = row
            with self._db:
                self._db.execute(
                    "UPDATE jobs SET state='staging', attempts=attempts+1 WHERE id=?", (item_id,)
                )
        destination = self._stage_dir / (item_id + Path(source).suffix.lower())
        temporary = self._stage_dir / (item_id + ".partial")
        try:
            if not destination.exists():
                if _signature_text(Path(source)) != signature:
                    raise OSError("Source changed or disappeared before staging")
                with open(source, "rb") as src, temporary.open("wb") as target:
                    before = os.fstat(src.fileno())
                    shutil.copyfileobj(src, target, length=1024 * 1024)
                    target.flush()
                    os.fsync(target.fileno())
                    after = os.fstat(src.fileno())
                expected = json.loads(signature)
                # Windows can report a different creation/change timestamp via
                # fstat than path.stat; compare handle identity without ctime.
                if (before.st_size, before.st_mtime_ns, before.st_dev, before.st_ino) != (
                    expected[0],
                    expected[1],
                    expected[3],
                    expected[4],
                ):
                    raise OSError("Source changed before copying")
                if (
                    before.st_size,
                    before.st_mtime_ns,
                    before.st_ctime_ns,
                    before.st_dev,
                    before.st_ino,
                ) != (
                    after.st_size,
                    after.st_mtime_ns,
                    after.st_ctime_ns,
                    after.st_dev,
                    after.st_ino,
                ) or _signature_text(Path(source)) != signature:
                    raise OSError("Source changed during copying")
                os.replace(temporary, destination)
            with self._mutex, self._db:
                self._db.execute(
                    "UPDATE jobs SET state='ready',staged=?,message='' WHERE id=?",
                    (str(destination), item_id),
                )
            self._events.put(("ready", item_id))
        except (OSError, ValueError) as error:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            with self._mutex, self._db:
                attempts = self._db.execute(
                    "SELECT attempts FROM jobs WHERE id=?", (item_id,)
                ).fetchone()[0]
                state = "failed" if attempts >= 3 else "queued"
                self._db.execute(
                    "UPDATE jobs SET state=?,message=?,not_before=? WHERE id=?",
                    (state, str(error), time.time() + min(60, 2**attempts), item_id),
                )
            self._events.put((state, item_id))
        return True

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                if self.stage_once():
                    continue
            except Exception as error:
                self.last_error = f"{type(error).__name__}: {error}"
                self._events.put(("backend_error", self.last_error))
            self._wake.wait(0.5)
            self._wake.clear()

    def items(self, state: str | None = None) -> list[StagedScan]:
        with self._mutex:
            sql = "SELECT id,source,profile_id,mode,state,staged,attempts,message FROM jobs"
            rows = self._db.execute(
                sql + (" WHERE state=?" if state else "") + " ORDER BY rowid",
                (state,) if state else (),
            ).fetchall()
        return [
            StagedScan(a, Path(b), c, d, e, Path(f) if f else None, g, h)
            for a, b, c, d, e, f, g, h in rows
        ]

    def retry(self, item_id: str) -> bool:
        with self._mutex, self._db:
            result = self._db.execute(
                "UPDATE jobs SET state='queued',attempts=0,not_before=0,message=''"
                " WHERE id=? AND state='failed'",
                (item_id,),
            )
        if result.rowcount:
            self._wake.set()
        return bool(result.rowcount)

    def acknowledge(self, item_id: str) -> bool:
        """Mark a ready item saved by the caller; retain its staged bytes."""
        with self._mutex, self._db:
            result = self._db.execute(
                "UPDATE jobs SET state='acknowledged',message='' WHERE id=? AND state='ready'",
                (item_id,),
            )
        return bool(result.rowcount)

    def remove_saved_copy(self, item_id: str) -> bool:
        """Remove only the private staged copy of an acknowledged item.

        Keep the queue record and source signature so monitoring does not
        rediscover an unchanged source. A missing copy is safe to reconcile.
        """
        if not re.fullmatch(r"[0-9a-f]{32}", item_id):
            raise ValueError("Invalid watch item ID")
        with self._mutex:
            row = self._db.execute(
                "SELECT source, staged FROM jobs WHERE id=? AND state='acknowledged'",
                (item_id,),
            ).fetchone()
            if row is None or not row[1]:
                return False
            expected = self._stage_dir / (item_id + Path(row[0]).suffix.lower())
            if Path(row[1]) != expected or expected.is_symlink():
                raise OSError("Staged copy path is invalid; no file was removed")
            expected.unlink(missing_ok=True)
            with self._db:
                updated = self._db.execute(
                    "UPDATE jobs SET staged='',message='' "
                    "WHERE id=? AND state='acknowledged' AND staged=?",
                    (item_id, row[1]),
                )
                if updated.rowcount != 1:
                    raise OSError("Could not record staged-copy removal")
            return True

    def report_import_failure(self, item_id: str, message: str) -> bool:
        """Record a failed/cancelled GUI import without discarding its staged input.

        A failed import may have inserted some pages. It stays ready, but the
        caller must reconcile or undo those pages before trying it again.
        """
        with self._mutex, self._db:
            result = self._db.execute(
                "UPDATE jobs SET message=? WHERE id=? AND state='ready'",
                (message.strip() or "Import failed or was cancelled.", item_id),
            )
        if result.rowcount:
            self._events.put(("import_failed", item_id))
        return bool(result.rowcount)

    def retry_delivery(self, item_id: str) -> bool:
        """Explicitly permit a failed automatic delivery to be attempted again."""
        with self._mutex, self._db:
            result = self._db.execute(
                "UPDATE jobs SET message='' WHERE id=? AND state='ready' "
                "AND (message LIKE 'Automatic delivery failed:%' OR message=?)",
                (item_id, MANUAL_DELIVERY_PAUSED),
            )
        return bool(result.rowcount)

    def events(self) -> list[tuple[str, str]]:
        """Drain thread-safe notifications; query items for authoritative state."""
        events = []
        while True:
            try:
                events.append(self._events.get_nowait())
            except queue.Empty:
                return events


__all__ = ["CURRENT_SESSION", "SEPARATE_DOCUMENT", "StagedScan", "WatchedFolders"]
