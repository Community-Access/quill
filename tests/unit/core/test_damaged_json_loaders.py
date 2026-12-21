"""#2643: hand-edited or damaged files never crash a loader, and request
queues never lose an update.

The features.json slice is #4381; these are the other loaders and queues the
finding names. Fake data in temp folders only.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from quill.core import audio_enhance, autosave, braille_pack, bw_speech, diagnostics, file_lock
from quill.core import dictation_owner as owner
from quill.core.braille_worker import main as braille_worker_main
from quill.core.companion_install import resolve_companion_asset
from quill.core.demo_recording import DemoRecordingError
from quill.core.demo_recording_session import SESSION_FILE, SessionRecord, plan_from_dict
from quill.core.document import Document
from quill.core.file_lock import serialized_write

# -- dictation request queue --------------------------------------------------


def test_an_unhashable_command_is_skipped_not_a_crash(tmp_path: Path) -> None:
    lines = [
        {"command": ["stop"], "sender": "radio"},
        {"command": "stop", "sender": {"app": "radio"}},
        {"command": "stop", "sender": "radio"},
    ]
    (tmp_path / owner._REQUESTS_NAME).write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )
    assert owner.take_requests(folder=tmp_path) == [owner.Request("stop", "radio")]


def test_concurrent_senders_and_the_owner_lose_no_request(tmp_path: Path) -> None:
    senders, each = 4, 25
    taken: list[owner.Request] = []
    done = threading.Event()

    def take_loop() -> None:
        while not done.is_set():
            taken.extend(owner.take_requests(folder=tmp_path))
        taken.extend(owner.take_requests(folder=tmp_path))

    accepted: list[bool] = []

    def send_loop() -> None:
        for _ in range(each):
            # A sender is told when the queue was too busy; what it was told
            # "yes" to must never be lost. (Starved senders are legitimate on a
            # loaded runner, a silently dropped acknowledged one is the bug.)
            accepted.append(owner.send_request("toggle", sender="radio", folder=tmp_path))

    taker = threading.Thread(target=take_loop)
    taker.start()
    workers = [threading.Thread(target=send_loop) for _ in range(senders)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    done.set()
    taker.join()
    assert len(accepted) == senders * each
    assert len(taken) == sum(accepted)
    assert any(accepted)


def test_a_busy_queue_lock_refuses_the_send_and_leaves_the_queue_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner.send_request("toggle", sender="radio", folder=tmp_path)
    real = owner.guarded_write

    def busy(path: Path, **kwargs: object):  # noqa: ANN202
        assert kwargs.get("require_lock") is True
        raise TimeoutError("busy")

    monkeypatch.setattr(owner, "guarded_write", busy)
    assert owner.send_request("toggle", sender="radio", folder=tmp_path) is False
    assert owner.take_requests(folder=tmp_path) == []
    monkeypatch.setattr(owner, "guarded_write", real)
    assert len(owner.take_requests(folder=tmp_path)) == 1


def test_send_and_take_hold_the_queue_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    locked: list[Path] = []
    real = owner.guarded_write

    def recording(path: Path, **kwargs: object):  # noqa: ANN202
        locked.append(path)
        return real(path, **kwargs)

    monkeypatch.setattr(owner, "guarded_write", recording)
    assert owner.send_request("show", sender="cast", folder=tmp_path)
    assert owner.take_requests(folder=tmp_path) == [owner.Request("show", "cast")]
    queue = tmp_path / owner._REQUESTS_NAME
    assert locked == [queue, queue]


# -- demo recording session -----------------------------------------------------


def _session(work: Path, data: object) -> None:
    work.mkdir(parents=True, exist_ok=True)
    (work / SESSION_FILE).write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize(
    "data",
    [
        {"output": "x.mp4", "segments": [{"video_start": 1.0}]},  # truncated segment
        {"output": "x.mp4", "markers": 5},
        {"output": "x.mp4", "plan": [1, 2, 3]},
    ],
)
def test_a_damaged_session_is_a_coded_error(tmp_path: Path, data: object) -> None:
    work = tmp_path / ".quill-demo-1"
    _session(work, data)
    with pytest.raises(DemoRecordingError):
        SessionRecord.load(work)
    assert (work / SESSION_FILE).is_file()  # the user's pieces are untouched


@pytest.mark.parametrize(
    "data",
    [
        {"target_kind": "display", "bounds": [0, 0, 1, 1], "folder": "f"},  # no label
        {"target_kind": "display", "target_label": "x", "bounds": 7, "folder": "f"},
        {
            "target_kind": "display",
            "target_label": "x",
            "bounds": [0, 0, 1, 1],
            "folder": "f",
            "camera": [1, 2],
        },
    ],
)
def test_a_damaged_plan_is_a_coded_error(data: dict) -> None:
    with pytest.raises(DemoRecordingError):
        plan_from_dict(data)


# -- braille pack and worker ----------------------------------------------------


def test_a_pack_manifest_that_is_not_an_object_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "manifest.json").write_text("[1, 2]", encoding="utf-8")
    (tmp_path / "brf_profiles.json").write_text('{"profiles": 3}', encoding="utf-8")
    monkeypatch.setattr(braille_pack, "is_braille_pack_installed", lambda: True)
    monkeypatch.setattr(braille_pack, "_pack_file_candidates", lambda name: [tmp_path / name])
    assert braille_pack.braille_pack_version() == "unknown"
    assert braille_pack.get_brf_profiles() == []


def test_brf_profiles_keep_only_object_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "brf_profiles.json").write_text(
        '{"profiles": [{"id": "a"}, "junk", 4]}', encoding="utf-8"
    )
    monkeypatch.setattr(braille_pack, "_pack_file_candidates", lambda name: [tmp_path / name])
    assert braille_pack.get_brf_profiles() == [{"id": "a"}]


def test_the_braille_worker_answers_a_request_that_is_not_an_object(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert braille_worker_main("[1, 2]") == 1
    assert "error" in json.loads(capsys.readouterr().out)


# -- autosave -------------------------------------------------------------------


def test_a_locked_old_snapshot_does_not_fail_the_new_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(autosave, "app_data_dir", lambda: tmp_path)
    session = "12345678-1234-5678-1234-567812345678"
    document = Document(text="one")
    for _ in range(3):
        autosave.autosave_document(document, session, max_snapshots=2)

    real_unlink = Path.unlink

    def locked(self: Path, missing_ok: bool = False) -> None:
        if self.suffix == ".snap":
            raise PermissionError(13, "in use by another program")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", locked)
    document.text = "two"
    target = autosave.autosave_document(document, session, max_snapshots=2)
    assert target.read_text(encoding="utf-8") == "two"


# -- diagnostics ----------------------------------------------------------------


@pytest.fixture
def events_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "diagnostics" / "recent-actions.json"
    monkeypatch.setattr(diagnostics, "diagnostic_events_path", lambda: path)
    return path


def test_an_unreadable_events_file_is_not_overwritten(
    events_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events_path.parent.mkdir(parents=True)
    events_path.write_text('[{"timestamp": "t", "kind": "k", "name": "n"}]', encoding="utf-8")
    before = events_path.read_bytes()
    real_read_text = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == events_path:
            raise PermissionError(13, "in use by another program")
        return real_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locked)
    diagnostics.record_diagnostic_event("command", "save")
    assert events_path.read_bytes() == before


def test_a_damaged_events_file_is_kept_aside(events_path: Path) -> None:
    events_path.parent.mkdir(parents=True)
    events_path.write_text("[{not json", encoding="utf-8")
    diagnostics.record_diagnostic_event("command", "save")
    assert (events_path.parent / "recent-actions.json.bad-1").read_text(
        encoding="utf-8"
    ) == "[{not json"
    assert [e.name for e in diagnostics.load_diagnostic_events()] == ["save"]


def test_concurrent_event_records_are_all_kept(events_path: Path) -> None:
    def record(n: int) -> None:
        for i in range(10):
            diagnostics.record_diagnostic_event("command", f"t{n}-{i}")

    threads = [threading.Thread(target=record, args=(n,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(diagnostics.load_diagnostic_events(limit=100)) == 40


def test_a_busy_events_file_is_waited_for_beyond_the_default_lock_wait(
    events_path: Path,
) -> None:
    held = threading.Event()

    def hold() -> None:
        with serialized_write(events_path):
            held.set()
            time.sleep(file_lock.DEFAULT_LOCK_TIMEOUT_S + 0.4)

    holder = threading.Thread(target=hold)
    holder.start()
    assert held.wait(5)
    try:
        diagnostics.record_diagnostic_event("command", "waited")
    finally:
        holder.join()
    assert [e.name for e in diagnostics.load_diagnostic_events()] == ["waited"]


def test_a_momentary_read_refusal_does_not_lose_the_event(
    events_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events_path.parent.mkdir(parents=True)
    events_path.write_text('[{"timestamp": "t", "kind": "k", "name": "old"}]', encoding="utf-8")
    real_read_text = Path.read_text
    refusals = [2]

    def flaky(self: Path, *args: object, **kwargs: object) -> str:
        if self == events_path and refusals[0]:
            refusals[0] -= 1
            raise PermissionError(13, "in use by another program")
        return real_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", flaky)
    diagnostics.record_diagnostic_event("command", "new")
    assert [e.name for e in diagnostics.load_diagnostic_events()] == ["old", "new"]


def test_the_support_url_carries_no_name_or_email_and_fits() -> None:
    payload = diagnostics.build_bug_report_payload(
        current_document=None,
        happened="x" * 20_000,
        reporter_name="Pat Example",
        reporter_email="pat@example.invalid",
    )
    url = diagnostics.build_support_issue_url(
        payload, source_app="Quill", version="1.0.0", platform_label="Windows 11"
    )
    assert "Pat" not in url and "example.invalid" not in url
    assert len(url) <= diagnostics.SUPPORT_URL_MAX_CHARS
    happened = parse_qs(urlsplit(url).query)["happened"][0]
    assert happened.startswith("Issue details:\nxxx")
    assert happened.endswith("Paste the rest here.]")


# -- Whisperer model removal ----------------------------------------------------


def test_a_model_folder_that_could_not_be_removed_is_not_reported_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "model"
    folder.mkdir()
    spec = bw_speech.get_model("whisper-base")
    assert spec is not None
    monkeypatch.setattr(bw_speech, "model_path", lambda _spec: folder)
    monkeypatch.setattr(bw_speech.shutil, "rmtree", lambda *_a, **_k: None)  # a file is locked
    assert bw_speech.remove_model(spec) is False
    assert "Could not remove all of" in bw_speech.remove_model_status(spec)


# -- companion install ------------------------------------------------------------


def _releases(name: str) -> list[dict]:
    url = "https://example.invalid/Quill-Radio-Setup-1.0.0.exe"
    return [{"tag_name": "v1.0.0", "assets": [{"name": name, "browser_download_url": url}]}]


@pytest.mark.parametrize(
    "name", ["Quill-Radio-Setup-1\\..\\evil-Setup-1.exe", "Quill-Radio-Setup-1/../evil-Setup-1.exe"]
)
def test_an_asset_name_that_is_a_path_is_never_chosen(name: str) -> None:
    assert resolve_companion_asset("radio", _releases(name), portable=False) is None


def test_a_plain_asset_name_is_still_chosen() -> None:
    releases = _releases("Quill-Radio-Setup-1.0.0.exe")
    asset = resolve_companion_asset("radio", releases, portable=False)
    assert asset is not None and asset.filename == "Quill-Radio-Setup-1.0.0.exe"


# -- Sound Enhancements relay -------------------------------------------------------


class _Child:
    def __init__(self) -> None:
        self.alive = True
        self.waited = False

    def poll(self) -> int | None:
        return None if self.alive else 0

    def terminate(self) -> None:
        self.alive = False

    def kill(self) -> None:
        self.alive = False

    def wait(self, timeout: float | None = None) -> int:
        self.waited = True
        return 0


def test_stopping_the_exact_relay_waits_for_every_child() -> None:
    relay = audio_enhance.EnhanceRelay()
    encode, engine, decode = _Child(), _Child(), _Child()
    relay._process = encode  # type: ignore[assignment]
    relay._upstream = [engine, decode]  # type: ignore[list-item]
    relay.stop()
    assert all(child.waited and not child.alive for child in (encode, engine, decode))


class _Bytes:
    def __init__(self, payload: bytes) -> None:
        self._left = payload

    def read(self, size: int) -> bytes:
        chunk, self._left = self._left[:size], self._left[size:]
        return chunk


def test_the_relay_serves_only_its_token_path(monkeypatch: pytest.MonkeyPatch) -> None:
    process = _Child()
    process.stdout = _Bytes(b"enhanced")  # type: ignore[attr-defined]
    relay = audio_enhance.EnhanceRelay()
    try:
        url = relay._serve(process, [])  # type: ignore[arg-type]
        port = urlsplit(url).port
        assert url.endswith("/enhanced.mp3") and url != f"http://127.0.0.1:{port}/enhanced.mp3"
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/enhanced.mp3", timeout=5)
        assert refused.value.code == 404
        with urllib.request.urlopen(url, timeout=5) as response:
            assert response.read() == b"enhanced"
    finally:
        relay.stop()
