"""Real staging, hashes, discovery, status and retry with in-memory responses only."""

from __future__ import annotations

import hashlib
import json
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import download, model_download_work, paths
from quill.core.release_assets import DownloadCancelled
from quill.core.speech import phonon_language_packs as packs
from quill.core.speech import phonon_tts as engine
from quill.core.work_progress import KIND_MODEL_DOWNLOAD, STOPPED
from quill.core.work_progress_store import WorkStore


@pytest.fixture
def english(tmp_path, monkeypatch):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(model_download_work, "work_root", lambda: tmp_path)
    monkeypatch.setattr(engine, "_candidate_dirs", lambda: [packs.pack_dir()])
    monkeypatch.setattr(engine, "cpu_supported", lambda: True)
    monkeypatch.setattr(engine, "ptts_importable", lambda: True)
    pins = json.loads(packs._manifest_path().read_bytes())
    values = {name: name.encode() for name in packs._pins()}
    rows = [
        json.dumps({"name": f"English {i:02}", "filename": name})
        for i, name in enumerate(pins["voices"])
    ]
    rows.append(json.dumps({"name": "Unlisted", "filename": "voices/unlisted.safetensors"}))
    values["voices.jsonl"] = "\n".join(rows).encode()
    for file, data in values.items():
        group = pins if file == "voices.jsonl" else pins["voices" if "/" in file else "model"]
        group[file] = hashlib.sha256(data).hexdigest()
    manifest = tmp_path / "pins.json"
    manifest.write_text(json.dumps(pins), encoding="utf-8")
    monkeypatch.setattr(packs, "_manifest_path", lambda: manifest)
    requests = []

    def respond(request, timeout):
        assert timeout == 30
        url = request.full_url
        requests.append(url)
        assert not request.has_header("Authorization")
        assert url.startswith("https://huggingface.co/gradium/")
        assert "/main/" not in url
        name = url.split("/resolve/")[1].split("/", 1)[1]
        expected = packs._VOICES if name.startswith("voices") else packs._MODEL
        assert url == f"https://huggingface.co/{expected}/{name}"
        assert not engine.phonon_model_ready()
        data = values[name]
        response = BytesIO(data)
        response.headers = {"Content-Length": str(len(data))}
        return response

    monkeypatch.setattr(download, "_https_only_opener", lambda: SimpleNamespace(open=respond))
    return SimpleNamespace(values=values, requests=requests, manifest=manifest)


def _get(cancelled=lambda: False):
    return packs.download_pack(progress=lambda *_: None, cancelled=cancelled)


def test_production_manifest_ships_only_pins_and_the_engine():
    pins = packs._pins()
    assert len(pins) == 43
    assert (
        pins["model.q8.gguf"] == "a7d9aad2cd6dc66473f24a08bc6d2939030ef4d751ef82349361fbef3272dbae"
    )
    assert len([name for name in pins if name.startswith("voices/")]) == 37
    runtime = Path("standalone/runtime")
    inventory = json.loads((runtime / "runtime-inventory.json").read_bytes())["_internal"]
    assert "ptts" in inventory
    assert "phonon-models" not in inventory
    spec = (runtime / "quillville-runtime.spec").read_text(encoding="utf-8")
    assert "phonon_model_pins.json" in spec
    assert 'collect_all("ptts"' in spec  # a prefix: include_py_files=False follows
    assert "phonon-31m-en" not in spec
    assert "--only phonon" not in (runtime / "build_runtime.ps1").read_text(encoding="utf-8")


def test_download_publishes_only_pinned_english_and_reuses_it(english):
    assert engine.phonon_status() == "model"
    result = _get()
    assert result == packs.pack_dir()
    assert len(english.requests) == 43
    assert engine.phonon_status() == "ready"
    assert (result / "MODEL-CARD.md").read_bytes() == b"README.md"
    voices = engine.list_phonon_voices()
    assert [v.name for v in voices] == ["Default", *(f"English {i:02}" for i in range(37))]
    assert not list(result.rglob("*.part"))
    assert _get() == result
    assert len(english.requests) == 43


@pytest.mark.parametrize("what", ["model.q8.gguf", "voices.jsonl", "voice"])
def test_hash_mismatch_deletes_bad_file_and_can_retry(english, what):
    if what == "voice":
        what = next(file for file in english.values if file.startswith("voices/"))
    valid = english.values[what]
    english.values[what] = b"tampered"
    with pytest.raises(packs.PackDownloadError, match="integrity check and was deleted"):
        _get()
    assert not packs.pack_dir().exists()
    assert not list(packs.pack_dir().parent.rglob("*.part"))
    assert not list(packs.pack_dir().parent.glob(".phonon-*"))
    english.values[what] = valid
    assert _get().is_dir()


def test_interrupted_transfer_never_publishes_partial_pack(english):
    with pytest.raises(DownloadCancelled):
        _get(cancelled=lambda: len(english.requests) > 6)
    assert engine.phonon_status() == "model"
    assert not list(packs.pack_dir().parent.glob(".phonon-*"))
    assert _get().is_dir()


def test_stop_at_last_file_keeps_previous_folder(english):
    dest = packs.pack_dir()
    dest.mkdir(parents=True)
    previous = dest / "settings.txt"
    previous.write_bytes(b"old")
    with pytest.raises(DownloadCancelled):
        _get(cancelled=lambda: len(english.requests) == 43)
    assert previous.read_bytes() == b"old"
    assert _get().is_dir()
    assert list(dest.parent.glob("en.incomplete-*/settings.txt"))[0].read_bytes() == b"old"


@pytest.mark.parametrize("reason", ["Safe Mode", "AVX2", "engine"])
def test_no_download_when_blocked(english, monkeypatch, reason):
    if reason == "Safe Mode":
        monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    elif reason == "AVX2":
        monkeypatch.setattr(engine, "cpu_supported", lambda: False)
    else:
        monkeypatch.setattr(engine, "ptts_importable", lambda: False)
        # With neither engine nor voices installed the browser must not
        # advertise a model download that the worker is going to refuse.
        assert engine.phonon_status() == "engine"
    with pytest.raises(packs.PackDownloadError, match=reason):
        _get()
    assert english.requests == []


def test_broken_pin_list_never_becomes_a_url(english):
    data = json.loads(english.manifest.read_bytes())
    name, digest = data["voices"].popitem()
    data["voices"]["voices/../../escape.safetensors"] = digest
    english.manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(packs.PackDownloadError, match="list is missing or damaged"):
        _get()
    assert not english.requests


@pytest.mark.parametrize("source", ["app_root", "frozen"])
def test_old_bundle_suppresses_download(tmp_path, monkeypatch, source):
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path / "empty-profile")
    monkeypatch.setattr(engine, "cpu_supported", lambda: True)
    monkeypatch.setattr(engine, "ptts_importable", lambda: True)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setattr(packs, "_fetch", lambda *_: pytest.fail("downloaded an installed pack"))
    bundle = tmp_path / "old" / "phonon-models" / "en"
    bundle.mkdir(parents=True)
    for name in engine._REQUIRED:
        (bundle / name).write_bytes(b"old")
    if source == "app_root":
        monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "old"))
    else:
        monkeypatch.setattr(engine.sys, "_MEIPASS", str(tmp_path / "old"), raising=False)
    assert engine.phonon_status() == "ready"
    assert _get() == bundle
    assert not packs.pack_dir().exists()


def test_running_in_another_app_is_recognised(english, tmp_path):
    work = WorkStore(tmp_path).begin(
        KIND_MODEL_DOWNLOAD, packs.PACK_NAME, extra={"model_id": packs.PACK_ID}
    )
    assert engine.phonon_status() == "downloading"
    assert "Phonon is downloading" in engine.unavailable_message(engine.phonon_status())
    work.finish(STOPPED)
    assert engine.phonon_status() == "model"


def test_ptts_never_receives_unknown_or_incomplete_local_voice(english, monkeypatch, tmp_path):
    root = _get()
    monkeypatch.setattr(engine, "_get_cached_phonon", lambda *_: pytest.fail("reached ptts"))
    from quill.core.read_aloud import PhononUnavailableError

    with pytest.raises(PhononUnavailableError, match="missing"):
        engine.synthesize_with_phonon("Test", tmp_path / "out.wav", voice="No such voice")
    (root / "voices.jsonl").unlink()
    with pytest.raises(PhononUnavailableError, match="one-time"):
        engine.synthesize_with_phonon("Test", tmp_path / "out.wav")
    assert not (tmp_path / "out.wav").exists()


def test_interrupted_publication_restores_older_incomplete_folder(english, monkeypatch):
    root = packs.pack_dir()
    root.mkdir(parents=True)
    settings = root / "custom.txt"
    settings.write_bytes(b"keep")
    monkeypatch.setattr(Path, "replace", lambda *_: (_ for _ in ()).throw(OSError("busy")))
    with pytest.raises(packs.PackDownloadError, match="free space"):
        _get()
    assert settings.read_bytes() == b"keep"
    assert not list(root.parent.glob(".phonon-*"))
