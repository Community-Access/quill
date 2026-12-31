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
    assert "--hidden-import olefile" in BUILD


def test_every_required_quill_file_is_one_the_build_adds_and_exists():
    # Release candidate 2 had no Check AI Description sample picture: the
    # verifier did not ask for it, so nothing noticed --add-data never named it
    # (final testing, 2026-12-09). A required file under quill/ must be inside
    # a folder the build adds, and must exist in the tree to be added.
    added = [
        target.replace("\\", "/")
        for target in re.findall(r'--add-data "\$root\\[^;]+;([^"]+)"', BUILD)
    ]
    required = [path for path in _verifier().REQUIRED if path.startswith("quill/")]
    assert "quill/data/ai_check/shapes.png" in required
    for path in required:
        assert any(path.startswith(folder + "/") for folder in added), path
        assert (ROOT / path).is_file(), path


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
        "quill/data/ai_check/shapes.png",
        "zxingcpp/zxingcpp.pyd",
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
    line = next(line for line in BUILD.splitlines() if "tar.exe" in line)
    # The folder, not its contents: a "\*" here spills the files loose on extraction.
    assert line.rstrip().endswith('-C "$app\\dist" QuillScan')
    assert "QuillScan\\*" not in line


def test_the_portable_zip_uses_forward_slashes_under_either_powershell():
    """Compress-Archive under Windows PowerShell 5.1 wrote every entry with
    backslashes, which 7-Zip unpacks as flat files (2026-12-08). Windows' own
    tar, by full path (Git's GNU tar is often first on PATH and cannot write a
    ZIP), writes forward slashes."""
    code = [line for line in BUILD.splitlines() if not line.lstrip().startswith("#")]
    assert not any("Compress-Archive" in line for line in code)
    assert any('"$env:SystemRoot\\System32\\tar.exe" -a -c -f' in line for line in code)


def test_no_portable_build_in_the_family_zips_with_compress_archive():
    """Every app's portable ZIP is made by Windows' tar (2026-12-08): eleven more
    build scripts carried Scan's bug, whose ZIPs unzip flat under 7-Zip."""
    root = Path(__file__).resolve().parents[3] / "standalone"
    offenders = []
    for script in sorted(root.glob("*/scripts/*.ps1")):
        for number, line in enumerate(script.read_text(encoding="utf-8-sig").splitlines(), 1):
            if "Compress-Archive" in line and not line.lstrip().startswith("#"):
                offenders.append(f"{script.parent.parent.name}:{number}")
    assert offenders == []


def test_pinned_ffmpeg_fetch_uses_the_environment_with_truststore():
    # The host Python on a clean Windows runner lacks the TLS dependency.
    pins = next(line for line in BUILD.splitlines() if "-m pip install" in line)
    # Installed into the folder the isolated build steps see ($site), never a venv.
    assert "--target $site" in pins
    assert "truststore==" in pins
    assert "olefile==0.47" in pins
    package_source = next(
        line for line in BUILD.splitlines() if '$builder -c "import tomllib' in line
    )
    # olefile and python-bidi come in through the ocr group; regex through the
    # base dependencies (test_build_environment_installs_what_the_picture_code_imports).
    assert "print(*e['ocr']" in package_source
    assert "x.startswith('regex')" in package_source
    fetch = next(line for line in BUILD.splitlines() if "--only ffmpeg" in line)
    assert fetch.strip() == r'& $builder "$root\scripts\fetch_build_deps.py" --only ffmpeg'
    assert BUILD.index(pins) < BUILD.index(fetch) < BUILD.index("sign-build")


def _top_level_third_party(start: str) -> set[str]:
    """Third-party names imported at module level by ``start`` and every quill
    module it reaches the same way (what an import of ``start`` needs)."""
    import ast
    import sys

    seen: set[Path] = set()
    stack = [ROOT / start]
    needed: set[str] = set()
    while stack:
        path = stack.pop()
        if path in seen:
            continue
        seen.add(path)
        for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if top == "quill":
                    base = ROOT / name.replace(".", "/")
                    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
                        if candidate.exists():
                            stack.append(candidate)
                            break
                elif top not in sys.stdlib_module_names:
                    needed.add(top)
    return needed


def test_build_environment_installs_what_the_picture_code_imports():
    """The frozen app died at startup with ``No module named 'regex'``: the
    editor lists regex in pyproject, but Scan builds its own environment from
    named pins plus a few pyproject groups, and nothing named regex. Every
    third-party module the picture-copy chain imports at module level must be
    one that environment installs. Pillow is imported as PIL."""
    install = next(line for line in BUILD.splitlines() if "-m pip install" in line)
    packages = next(line for line in BUILD.splitlines() if line.lstrip().startswith("$packages ="))
    installed = {m.lower() for m in re.findall(r'"([A-Za-z][\w.-]*)(?:[=<>~!]|")', install)}
    installed |= {"pil"} if "pillow" in installed else set()
    # The wheel and the pyproject-derived list are the other two sources.
    if "x.startswith('regex')" in packages:
        installed.add("regex")
    needed = _top_level_third_party("quill/io/picture_clean_copy.py")
    assert "regex" in needed  # the import that broke it, still in the chain
    assert {name for name in needed if name.lower() not in installed} == set()


def test_scan_version_identity_and_versioned_notes_agree():
    from quill.apps.scan_version import BUILD as build_number
    from quill.apps.scan_version import VERSION

    app = ROOT / "standalone" / "quillscan"
    installer = (app / "installer" / "quill-scan.iss").read_text(encoding="utf-8")
    assert f'#define ScanVersion "{VERSION}"' in installer
    assert f'#define ScanBuild "{build_number}"' in installer
    readme = (app / "README.md").read_text(encoding="utf-8")
    assert f"QUILL Scan {VERSION}" in readme
    local = app / "docs" / f"whats-new-{VERSION}.md"
    canonical = ROOT / "docs" / "release" / "whats-new" / f"whats-new-quillscan-{VERSION}.md"
    assert local.read_bytes() == canonical.read_bytes()
