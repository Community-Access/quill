"""Quill Converter's Auphonic lifecycle: create, upload, start, wait, download.

The acting half of Process with Auphonic (the plan is
:mod:`quill.core.publish.auphonic_plan`). One :class:`Runner` sends a batch:
separate productions strictly one after another, or one multitrack production
whose tracks are uploaded in queue order. Every phase can be stopped, and the
words for each outcome say what really happened -- in particular whether
Auphonic had already started a production, because a started production keeps
going (and keeps using credits) whatever QUILL does next, and must never be
sent twice by a blind retry.

Once Auphonic has accepted a production its minimal record is written to the
pending-work file *before* waiting begins, so closing the app, a lost
connection or Stop leaves something to resume; the record is removed only
when the result is saved, or when Auphonic reports that it failed.

Every network call is the shared client's (:mod:`quill.core.publish.auphonic`,
one reviewed egress site), passed in as *client* so tests use a fake. Runs on a
worker thread; reports through the callbacks it is given. wx-free.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic_video as video
from quill.core.publish.auphonic import AuphonicCancelled, AuphonicCreditError, AuphonicError
from quill.core.publish.auphonic_credit import check_credit, seconds_for
from quill.core.publish.auphonic_history import record_outcome, record_sent
from quill.core.publish.auphonic_options import COVER_FIELD
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    SEPARATE,
    AuphonicChoices,
    PendingProduction,
    SourceDetails,
    add_pending,
    production_body,
    programme_lines,
    remove_pending,
    track_ids,
    tracks_choose_settings,
    uploads_for,
)
from quill.core.publish.auphonic_report import report_words
from quill.core.publish.auphonic_results import ResultsPlace, folder_name
from quill.core.publish.auphonic_safety import RecordWatch, refusal
from quill.core.publish.auphonic_sync import parse_sync
from quill.core.publish.auphonic_track_zip import (
    AuphonicTrackZipError,
    is_tracks_zip,
    unpack_tracks,
)

SAVED = "saved"
FAILED = "failed"
STOPPED = "stopped"  # stopped before Auphonic started it: nothing processed
WAITING = "waiting"  # started at Auphonic, not fetched yet: resumable
NOT_SENT = "not sent"

_WAITING_DOOR = "Convert > Auphonic Work Waiting fetches it later"
#: Share of one item's progress each phase stands for.
_UPLOAD_SHARE, _PROCESS_SHARE = 0.4, 0.4


@dataclass(slots=True)
class Outcome:
    """What happened to one file (or one multitrack production)."""

    name: str
    state: str
    message: str
    files: list[Path] = field(default_factory=list)
    left_out: int = 0
    uuid: str = ""  # the Auphonic production, once there is one (Production History)
    #: Auphonic refused for want of credits: the rest of the queue would be
    #: refused too, so the run stops sending instead of uploading into it.
    out_of_credit: bool = False
    report: list[str] = field(default_factory=list)  # the production report, kept in history


@dataclass(slots=True)
class RunResult:
    """Every outcome of one run, in order."""

    outcomes: list[Outcome] = field(default_factory=list)

    def count(self, state: str) -> int:
        return sum(1 for item in self.outcomes if item.state == state)

    @property
    def saved_files(self) -> int:
        return sum(len(item.files) for item in self.outcomes)

    def summary(self) -> str:
        """One spoken sentence (two at most) for the whole run."""
        if len(self.outcomes) == 1:
            return self.outcomes[0].message
        total = len(self.outcomes)
        parts = [f"{self.count(SAVED)} of {total} saved"]
        for state, words in (
            (FAILED, "failed"),
            (WAITING, "still at Auphonic"),
            (STOPPED, "stopped"),
            (NOT_SENT, "not sent"),
        ):
            if self.count(state):
                parts.append(f"{self.count(state)} {words}")
        return f"Auphonic: {', '.join(parts)}."

    def report_lines(self) -> list[str]:
        labels = {
            SAVED: "Saved",
            FAILED: "FAILED",
            STOPPED: "Stopped",
            WAITING: "Still at Auphonic",
            NOT_SENT: "Not sent",
        }
        lines: list[str] = []
        for item in self.outcomes:
            lines.append(f"{labels.get(item.state, item.state)}: {item.name}")
            lines.append(f"  {item.message}")
            lines += [f"  File: {path}" for path in item.files]
        return lines


def _default_client() -> ModuleType:
    from quill.core.publish import auphonic

    return auphonic


def _default_balance(token: str) -> float | None:
    from quill.core.publish.auphonic_account import credit_balance

    return credit_balance(token)


@dataclass(slots=True)
class Runner:
    """Sends a batch, or resumes pending work. See the module docstring."""

    token: str
    store: Path
    client: Any = None
    on_progress: Callable[[str, float], None] = lambda _text, _fraction: None
    on_outcome: Callable[[Outcome, int, int], None] | None = None
    is_cancelled: Callable[[], bool] = lambda: False
    sleep: Callable[[float], None] | None = None
    clock: Callable[[], float] | None = None
    poll_seconds: float = 10.0
    timeout_seconds: float = 4 * 3600.0
    #: Production History's file; every started production and its outcome
    #: is recorded there when it is given (post-MVP, auphonic_history).
    history: Path | None = None
    #: Ask Auphonic for the balance before each upload and stop short of an
    #: upload it would refuse (#2180). Off for tests that script no account.
    check_credits: bool = False
    #: Credits left in hours (``None`` = not said); the account module's read when omitted.
    read_balance: Callable[[str], float | None] = _default_balance
    #: Length of a file in seconds (``None`` = unknown); ffprobe when omitted.
    measure: Callable[[Path], float | None] | None = None
    #: Reads a finished or failed production's report: ``fn(token, uuid) -> ProductionReport``.
    #: ``None`` (the default) asks for none; the app sets it, tests that script no report leave it.
    report_fetch: Callable[[str, str], Any] | None = None
    #: Where a person fetches a result later, said when one is left behind.
    waiting_door: str = _WAITING_DOOR
    #: Told once per run, in words, when a pending or history record cannot be saved.
    on_warning: Callable[[str], None] | None = None
    #: The most one upload may be, in bytes; ``None`` is the video module's own ceiling.
    upload_limit: int | None = None
    #: Where results are saved (the person's choice); the Converter's own rule when omitted.
    place: ResultsPlace = field(default_factory=ResultsPlace)
    _last: tuple[str, int] = ("", -1)
    _watch: RecordWatch = field(default_factory=RecordWatch)

    def __post_init__(self) -> None:
        import time

        self._watch.on_warning = self.on_warning
        if self.client is None:
            self.client = _default_client()
        if self.sleep is None:
            self.sleep = time.sleep
        if self.clock is None:
            self.clock = time.monotonic

    # -- sending -------------------------------------------------------------------

    def send(
        self,
        choices: AuphonicChoices,
        eligible: list[Path],
        dest: Path,
        *,
        details: Callable[[Path], SourceDetails | None] = lambda _path: None,
    ) -> RunResult:
        """Send *eligible* as *choices* says; results go under *dest*."""
        result = RunResult()
        self._watch.reset()
        if choices.mode == MULTITRACK:
            title = choices.title.strip()
            # The multitrack editor's order, names and settings (#2200), else one
            # track per queued file, named after it.
            plan = choices.tracks
            files = list(choices.track_files) or eligible
            # Before anything is uploaded: a bad folder found later costs credit.
            if eligible and (bad := self.place.problems(dest, files[:1])):
                self._record(result, Outcome(title, NOT_SENT, refusal(bad[files[0]])), 0, 1)
                return result
            ids = plan.ids if plan is not None else track_ids(files)
            chosen = plan if tracks_choose_settings(plan) else None
            outcome = self._credit_stop(title, files, multitrack=True) or self._submit(
                choices,
                name=title,
                title=title,
                body=production_body(choices, title=title, tracks=ids, track_plan=chosen),
                uploads=uploads_for(choices, list(zip(ids, files, strict=True))),
                folder=self.place.folder(dest, files[0] if files else None, title),
                place=(0, 1),
            )
            self._record(result, outcome, 0, 1)
            return result
        total = len(eligible)
        out_of_credit = False
        unsavable = self.place.problems(dest, eligible)  # every folder, before any upload
        for index, path in enumerate(eligible):
            if path in unsavable:
                outcome = Outcome(path.name, NOT_SENT, refusal(unsavable[path]))
            elif self.is_cancelled():
                outcome = Outcome(
                    path.name, NOT_SENT, f"{path.name} was not sent: you stopped first."
                )
            elif out_of_credit:
                outcome = Outcome(
                    path.name,
                    NOT_SENT,
                    f"{path.name} was not sent: Auphonic had no credits left for the file before.",
                )
            elif blocked := self._credit_stop(path.name, [path], multitrack=False):
                outcome = blocked
            else:
                found = details(path)
                title = (found.title if found is not None else "") or path.stem
                outcome = self._submit(
                    choices,
                    name=path.name,
                    title=title,
                    body=production_body(choices, title=title, details=found),
                    uploads=uploads_for(choices, [("input_file", path)]),
                    folder=self.place.folder(dest, path, path.stem),
                    place=(index, total),
                )
            out_of_credit = out_of_credit or outcome.out_of_credit
            self._record(result, outcome, index, total)
        return result

    def resume(self, records: list[PendingProduction]) -> RunResult:
        """Wait for and download each pending production, one at a time."""
        result = RunResult()
        self._watch.reset()
        for index, record in enumerate(records):
            if self.is_cancelled():
                outcome = Outcome(
                    record.title, WAITING, f"{record.title} was not checked: you stopped first."
                )
            else:
                outcome = self._finish(record, (index, len(records)))
            self._record(result, outcome, index, len(records))
        return result

    def _credit_stop(self, name: str, files: list[Path], *, multitrack: bool) -> Outcome | None:
        """A NOT_SENT outcome when the balance cannot cover *files*, else ``None``.

        An unreadable balance is unknown, not zero: it never blocks.
        """
        if not self.check_credits:
            return None
        try:
            balance: float | None = self.read_balance(self.token)
        except AuphonicError:
            balance = None
        measure = self.measure
        estimate = (
            seconds_for(files, multitrack=multitrack, measure=measure)
            if measure is not None
            else seconds_for(files, multitrack=multitrack)
        )
        verdict = check_credit(balance, estimate, name=name)
        if verdict.enough:
            return None
        return Outcome(name, NOT_SENT, verdict.message, out_of_credit=True)

    def _record(self, result: RunResult, outcome: Outcome, index: int, total: int) -> None:
        result.outcomes.append(outcome)
        if self.report_fetch is not None and outcome.uuid and outcome.state in (SAVED, FAILED):
            outcome.report = report_words(self.report_fetch, self.token, outcome.uuid)
        if self.history is not None and outcome.uuid:
            try:
                record_outcome(
                    self.history,
                    outcome.uuid,
                    outcome.state,
                    outcome.message,
                    outcome.files,
                    outcome.report,
                )
            except OSError as error:
                self._watch.failed(error)  # the history line keeps its last state
        if self.on_outcome is not None:
            self.on_outcome(outcome, index, total)

    # -- one production ------------------------------------------------------------

    def _submit(
        self,
        choices: AuphonicChoices,
        *,
        name: str,
        title: str,
        body: dict[str, object],
        uploads: list[tuple[str, Path]],
        folder: Path,
        place: tuple[int, int],
    ) -> Outcome:
        sent = [path for _field, path in uploads]
        if refused := video.size_refusal(sent, limit=self.upload_limit):  # it may have grown
            return Outcome(name, NOT_SENT, f"{refused} Nothing was uploaded.")
        unstarted = (
            "The production was never started, so it used no credits; your Auphonic "
            f"account may list it, unstarted, as {title}."
        )
        self._progress(f"Sending {name}{_of(place)} to Auphonic", place, 0.0)
        try:
            production = self.client.create_production(self.token, body)
        except AuphonicCreditError as error:
            return _no_credit(name, error, "Nothing was uploaded, so nothing was used.")
        except AuphonicError as error:
            return Outcome(
                name, FAILED, f"Auphonic did not accept {name}: {said(error)} Nothing was uploaded."
            )
        for number, (field_name, path) in enumerate(uploads):

            def on_bytes(sent: int, size: int, _n: int = number, _p: Path = path) -> None:
                share = (_n + (sent / size if size else 0.0)) / len(uploads)
                pct = int(sent * 100 / size) if size else 0
                text = f"Uploading {_p.name}{_of(place)}: {pct} percent"
                self._progress(text, place, share * _UPLOAD_SHARE)

            try:
                self.client.upload_input(
                    self.token,
                    production,
                    path,
                    field_name=field_name,
                    on_bytes=on_bytes,
                    is_cancelled=self.is_cancelled,
                )
            except AuphonicCancelled:
                return Outcome(name, STOPPED, f"Stopped while uploading {path.name}. {unstarted}")
            except AuphonicCreditError as error:
                return _no_credit(name, error, unstarted)
            except (AuphonicError, OSError) as error:
                return Outcome(
                    name, FAILED, f"Uploading {path.name} failed: {said(error)} {unstarted}"
                )
        if self.is_cancelled():
            return Outcome(name, STOPPED, f"Stopped before {name} started. {unstarted}")
        sounds = [path for field_name, path in uploads if field_name != COVER_FIELD]
        record = PendingProduction(
            uuid=production,
            mode=MULTITRACK if len(sounds) > 1 or choices.mode == MULTITRACK else SEPARATE,
            title=title,
            inputs=[path.name for path in sounds],
            preset_label=choices.preset_label or "your account's default preset",
            out_dir=str(folder),
            programme=programme_lines(choices),
            kind=video.kind_of(choices.videos, sounds[0]),
        )
        try:
            self.client.start_created(self.token, production)
        except AuphonicCreditError as error:
            return _no_credit(name, error, unstarted)
        except AuphonicError as error:
            self._history_sent(record)  # Refresh from Auphonic can settle what happened
            return Outcome(
                name,
                FAILED,
                f"Auphonic did not confirm that {name} started: {said(error)} It may have started "
                "anyway, so check your Auphonic account before sending it again.",
                uuid=production,
            )
        try:
            add_pending(self.store, record)
        except OSError as error:
            self._watch.failed(error)  # the run goes on; only a later Resume is lost
        self._history_sent(record)
        return self._finish(record, place, name=name)

    def _history_sent(self, record: PendingProduction) -> None:
        if self.history is not None:
            try:
                record_sent(self.history, record)
            except OSError as error:
                self._watch.failed(error)  # the run goes on; only the history line is lost

    def _finish(
        self, record: PendingProduction, place: tuple[int, int], *, name: str = ""
    ) -> Outcome:
        """Wait for a started production, then save its files; the outcome names it."""
        outcome = self._await(record, place, name=name)
        outcome.uuid = record.uuid
        return outcome

    def _await(
        self, record: PendingProduction, place: tuple[int, int], *, name: str = ""
    ) -> Outcome:
        """Wait for a started production, then save its sound files."""
        assert self.clock is not None and self.sleep is not None
        name = name or record.title
        deadline = self.clock() + self.timeout_seconds
        failures = 0
        while True:
            if self.is_cancelled():
                return Outcome(
                    name,
                    WAITING,
                    f"Stopped waiting for {name}. Auphonic keeps processing it in your "
                    f"account; {self.waiting_door}.",
                )
            try:
                status = self.client.production_status(self.token, record.uuid)
                failures = 0
            except AuphonicError as error:
                failures += 1
                if failures >= 3:
                    return Outcome(
                        name,
                        WAITING,
                        f"Lost touch with Auphonic while it processed {name}: {said(error)} It had "
                        f"already started and may still finish; {self.waiting_door}.",
                    )
                self._pause()
                continue
            if status.failed:
                self._forget(record)
                why = getattr(status, "error_message", "")  # status_string says only "Error"
                reason = (why or status.status_string or "it reported an error").rstrip(".!")
                return Outcome(name, FAILED, f"Auphonic could not process {name}: {reason}.")
            if status.done:
                break
            state = status.status_string or "waiting its turn"
            self._progress(
                f"Auphonic is processing {name}{_of(place)}: {state}", place, _UPLOAD_SHARE
            )
            if self.clock() > deadline:
                hours = self.timeout_seconds / 3600
                return Outcome(
                    name,
                    WAITING,
                    f"Auphonic was still processing {name} after {hours:g} hours. "
                    f"{self.waiting_door}.",
                )
            self._pause()
        return self._download(record, status, place, name)

    def _download(
        self, record: PendingProduction, status: Any, place: tuple[int, int], name: str
    ) -> Outcome:
        kept, left_out, what = video.results(self.client, status, record.kind)
        left = _left_out(left_out)
        if not kept.output_files:
            self._forget(record)
            return Outcome(
                name, FAILED, f"Auphonic finished {name} but returned no {what} file to save.{left}"
            )
        folder = Path(record.out_dir)
        base = _UPLOAD_SHARE + _PROCESS_SHARE

        def on_bytes(filename: str, got: int, size: int) -> None:
            pct = int(got * 100 / size) if size else 0
            share = base + (1 - base) * (got / size if size else 0.0)
            self._progress(f"Downloading {filename}{_of(place)}: {pct} percent", place, share)

        try:
            files = self.client.download_results(
                self.token, kept, folder, on_bytes=on_bytes, is_cancelled=self.is_cancelled
            )
        except AuphonicCancelled:
            return Outcome(
                name,
                WAITING,
                f"Stopped while downloading {name}; no partial file was kept. The result "
                f"stays in your Auphonic account; {self.waiting_door}.",
            )
        except (AuphonicError, OSError) as error:
            return Outcome(
                name,
                WAITING,
                f"Downloading {name} failed: {said(error)} The result stays in your Auphonic "
                f"account; {self.waiting_door}.",
            )
        notes = _save_shownotes(folder, name, status)
        if notes is not None:
            files = [*files, notes]
        files, unpacked = _unpack_track_zips(files)
        self._forget(record)
        noun = "file" if len(files) == 1 else "files"
        timing = ""
        if record.mode == MULTITRACK:
            timing = parse_sync(
                getattr(status, "statistics", {}), getattr(status, "warnings", [])
            ).words()
        return Outcome(
            name,
            SAVED,
            f"{name}: {len(files)} {noun} saved in {folder}.{left}"
            + (f" {unpacked}" if unpacked else "")
            + (f" {timing}" if timing else ""),
            files=list(files),
            left_out=left_out,
        )

    # -- helpers ------------------------------------------------------------------------

    def _forget(self, record: PendingProduction) -> None:
        try:
            remove_pending(self.store, record.uuid)
        except OSError:
            pass

    def _pause(self) -> None:
        """Wait one polling interval, a second at a time, so Stop is prompt."""
        assert self.sleep is not None
        waited = 0.0
        while waited < self.poll_seconds and not self.is_cancelled():
            step = min(1.0, self.poll_seconds - waited)
            self.sleep(step)
            waited += step

    def _progress(self, text: str, place: tuple[int, int], within: float) -> None:
        index, total = place
        overall = (index + min(max(within, 0.0), 1.0)) / max(total, 1)
        key = (text, int(overall * 1000))
        if key == self._last:
            return  # a block-by-block upload would otherwise flood the UI thread
        self._last = key
        self.on_progress(text, overall)


def _save_shownotes(folder: Path, name: str, status: Any) -> Path | None:
    """Write Auphonic's generated show notes beside the audio; never overwrite.

    They arrive in the production's details, not as a file, so they are saved
    as ``<name> show notes.txt``. Nothing is written when there are none.
    """
    from quill.core.publish import auphonic_options as options
    from quill.core.publish.auphonic import _unused_path

    text = options.shownotes_text(
        name, getattr(status, "shownotes", {}), getattr(status, "chapters", [])
    )
    if not text:
        return None
    try:
        target = _unused_path(folder / f"{options_safe(name)} show notes.txt")
        target.write_text(text, encoding="utf-8")
    except (OSError, ValueError):
        return None  # the sound files are what matter; the report still lists them
    return target


def _unpack_track_zips(files: list[Path]) -> tuple[list[Path], str]:
    """Unpack any tracks zip among *files*; ``(files, sentence)``.

    A zip that cannot be unpacked safely is kept as downloaded and the sentence
    says why; the result is still saved, so this never fails the production.
    """
    out: list[Path] = []
    notes: list[str] = []
    for path in files:
        if not is_tracks_zip(path):
            out.append(path)
            continue
        try:
            folder, tracks = unpack_tracks(path)
        except AuphonicTrackZipError as error:
            out.append(path)
            notes.append(f"{said(error)} The zip is saved as it came, so you can open it yourself.")
            continue
        out.extend(tracks)
        count = len(tracks)
        notes.append(f"{count} processed track{'s' if count != 1 else ''} unpacked into {folder}.")
    return out, " ".join(notes)


def options_safe(name: str) -> str:
    return folder_name(name)


def _no_credit(name: str, error: BaseException, tail: str) -> Outcome:
    """The outcome when Auphonic refused for want of credits."""
    return Outcome(
        name,
        FAILED,
        f"Auphonic has no credits left for {name}: {said(error)} {tail} The rest of the "
        "queue is not being sent.",
        out_of_credit=True,
    )


def said(error: BaseException) -> str:
    """*error* as a plain sentence: no error code, always ending in a stop."""
    text = (Exception.__str__(error) if isinstance(error, CodedError) else str(error)).strip()
    text = text or type(error).__name__
    return text if text.endswith((".", "!", "?")) else text + "."


def _of(place: tuple[int, int]) -> str:
    index, total = place
    return f", {index + 1} of {total}" if total > 1 else ""


def _left_out(count: int) -> str:
    if not count:
        return ""
    if count == 1:
        return " 1 other file Auphonic made, such as a report or an image, was not downloaded."
    return f" {count} other files Auphonic made, such as reports or images, were not downloaded."
