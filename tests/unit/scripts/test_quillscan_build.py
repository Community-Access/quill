"""QUILL Scan's build: what the frozen folder must hold, and how the ZIP is laid out.

The first signed 1.0.0 build had no screen-reader speech. ``--collect-all`` was
given ``prismatoid``, the name Prism installs under, not ``prism``, the name it
imports as. PyInstaller skips a name it cannot resolve without an error, so the
build passed, the window opened, and every announcement went nowhere.
"""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "standalone" / "quillscan" / "scripts"
BUILD = (SCRIPTS / "build_release.ps1").read_text(encoding="utf-8")


def _verifier():
    spec = importlib.util.spec_from_file_location(
        "verify_frozen_payload", SCRIPTS / "verify_frozen_payload.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_collected_name_is_one_python_can_import():
    collected = re.findall(r"--collect-(?:all|submodules) (\S+)", BUILD)
    assert "prism" in collected
    # Install names that differ from the import name: collecting these copies nothing.
    assert not {"prismatoid", "pneuma-pagescan", "pneuma_pagescan"} & set(collected)


def test_the_build_checks_the_frozen_folder_before_it_packs_it():
    check = BUILD.index("verify_frozen_payload.py")
    assert BUILD.index("-m PyInstaller") < check < BUILD.index("Compress-Archive")
    assert check < BUILD.index("sign-build")


def test_a_folder_without_speech_or_scanning_fails_the_check(tmp_path):
    verifier = _verifier()
    internal = tmp_path / "_internal"
    present = (
        "pagescan/_native.pyd",
        "wx/_core.cp314-win_amd64.pyd",
        "_cffi_backend.cp314-win_amd64.pyd",
        "quill/assets/sound_packs/ink/manifest.json",
        "quill/assets/sound_packs/ink/scan_camera_shutter.wav",
        "quill/assets/sound_packs/ink/scan_camera_locked.wav",
        "_sounddevice_data/portaudio-binaries/libportaudio64bit.dll",
    )
    for relative in present:
        (internal / relative).parent.mkdir(parents=True, exist_ok=True)
        (internal / relative).write_bytes(b"x")
    problems = verifier.missing(tmp_path)
    assert len(problems) == 2 and all("prism/_native" in line for line in problems)
    assert verifier.main(["verify", str(tmp_path)]) == 1
    for relative in ("prism/_native/prism.dll", "prism/_native/_prism_cffi.pyd"):
        (internal / relative).parent.mkdir(parents=True, exist_ok=True)
        (internal / relative).write_bytes(b"x")
    assert verifier.missing(tmp_path) == []
    assert verifier.main(["verify", str(tmp_path)]) == 0


def test_the_portable_zip_holds_one_quillscan_folder():
    line = next(line for line in BUILD.splitlines() if "Compress-Archive" in line)
    # The folder, not its contents: a "\*" here spills the files loose on extraction.
    assert '-Path "$app\\dist\\QuillScan"' in line
    assert "QuillScan\\*" not in line
