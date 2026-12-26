"""The runtime inventory gate: swept-content drift fails the build, named.

The 2026-08-15 installers shipped 81.8 MB of undeclared payload (pymupdf, a
second OpenBLAS, pydantic, curl_cffi...) because PyInstaller's Analysis sweeps
whatever the build interpreter can import, and nothing compared the result to a
declared expectation. These tests pin the comparison: an extra package fails,
a vanished one fails, a version bump does not, and a package present at two
versions at once is caught even though the name-set cannot see it.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_runtime_inventory.py"
_spec = importlib.util.spec_from_file_location("check_runtime_inventory", _SCRIPT)
assert _spec is not None and _spec.loader is not None
inv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inv)


def _make_dist(root: Path, internal: list[str], tools: list[str] = ("ffmpeg", "mpv")) -> Path:
    dist = root / "QuillVilleRuntime"
    (dist / "_internal").mkdir(parents=True)
    (dist / "QuillVilleRuntime.exe").write_bytes(b"MZ")
    (dist / "quillville-runtime.json").write_text("{}", encoding="utf-8")
    for name in internal:
        if name.endswith((".pyd", ".dll")):
            (dist / "_internal" / name).write_bytes(b"")
        elif name.endswith(".dist-info"):
            (dist / "_internal" / name).mkdir()
        else:
            (dist / "_internal" / name).mkdir()
    for name in tools:
        (dist / "tools" / name).mkdir(parents=True)
    return dist


def _run(argv: list[str]) -> int:
    old = sys.argv
    sys.argv = ["check_runtime_inventory.py", *argv]
    try:
        return inv.main()
    finally:
        sys.argv = old


# -- normalization ------------------------------------------------------------


def test_dist_info_normalizes_to_a_version_free_name() -> None:
    assert inv.normalize("numpy-2.5.2.dist-info") == "numpy"
    assert inv.normalize("yt_dlp-2026.7.4.dist-info") == "yt-dlp"


def test_interpreter_tags_are_stripped_so_a_python_bump_is_not_drift() -> None:
    assert inv.normalize("_brotli.cp313-win_amd64.pyd") == "_brotli"
    assert inv.normalize("_brotli.cp314-win_amd64.pyd") == "_brotli"


def test_plain_names_pass_through_casefolded() -> None:
    assert inv.normalize("Pythonwin") == "pythonwin"
    assert inv.normalize("python313.dll") == "python313.dll"


# -- the gate -----------------------------------------------------------------


def test_matching_dist_passes(tmp_path: Path) -> None:
    dist = _make_dist(tmp_path, ["wx", "numpy", "numpy-2.5.2.dist-info"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    assert _run([str(dist), "--manifest", str(manifest)]) == 0


def test_an_undeclared_swept_package_fails_named(tmp_path: Path, capsys) -> None:
    dist = _make_dist(tmp_path, ["wx"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    (dist / "_internal" / "pymupdf").mkdir()
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    assert "unexpected in _internal: pymupdf" in capsys.readouterr().out


def test_a_vanished_package_fails_named(tmp_path: Path, capsys) -> None:
    """The 2026-08-09 winrt OCR regression: shipped once, silently absent next."""
    dist = _make_dist(tmp_path, ["wx", "winrt"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    import shutil

    shutil.rmtree(dist / "_internal" / "winrt")
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    assert "missing from _internal: winrt" in capsys.readouterr().out


def test_a_version_bump_is_not_drift(tmp_path: Path) -> None:
    dist = _make_dist(tmp_path, ["numpy", "numpy-2.5.2.dist-info"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    (dist / "_internal" / "numpy-2.5.2.dist-info").rename(
        dist / "_internal" / "numpy-2.6.0.dist-info"
    )
    assert _run([str(dist), "--manifest", str(manifest)]) == 0


def test_a_package_at_two_versions_at_once_fails(tmp_path: Path, capsys) -> None:
    """The doubled-OpenBLAS shape: two dist-infos, one name, twice the DLLs."""
    dist = _make_dist(tmp_path, ["numpy", "numpy-2.5.1.dist-info", "numpy-2.5.2.dist-info"])
    manifest = tmp_path / "inventory.json"
    (dist / "_internal" / "numpy-2.5.1.dist-info").rename(dist / "_internal" / "hold")
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    (dist / "_internal" / "hold").rename(dist / "_internal" / "numpy-2.5.1.dist-info")
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    assert "duplicated: numpy" in capsys.readouterr().out


def test_optional_entries_may_be_absent_or_present(tmp_path: Path) -> None:
    """OptiLab is best-effort: staged only when a C++ toolchain exists."""
    dist = _make_dist(tmp_path, ["wx"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["optional"] = ["quill-optilab.exe"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert _run([str(dist), "--manifest", str(manifest)]) == 0  # absent: fine
    (dist / "quill-optilab.exe").write_bytes(b"MZ")
    assert _run([str(dist), "--manifest", str(manifest)]) == 0  # present: fine


def test_rebaseline_preserves_the_optional_list(tmp_path: Path) -> None:
    dist = _make_dist(tmp_path, ["wx"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["optional"] = ["quill-optilab.exe"]
    manifest.write_text(json.dumps(data), encoding="utf-8")
    (dist / "quill-optilab.exe").write_bytes(b"MZ")
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    rewritten = json.loads(manifest.read_text(encoding="utf-8"))
    assert rewritten["optional"] == ["quill-optilab.exe"]
    assert "quill-optilab.exe" not in rewritten["root"]


def test_a_non_dist_directory_is_refused(tmp_path: Path) -> None:
    assert _run([str(tmp_path), "--manifest", str(tmp_path / "m.json")]) == 2


def test_missing_manifest_says_how_to_create_one(tmp_path: Path, capsys) -> None:
    dist = _make_dist(tmp_path, ["wx"])
    assert _run([str(dist), "--manifest", str(tmp_path / "none.json")]) == 2
    assert "--write" in capsys.readouterr().err


@pytest.mark.parametrize("app", ["radio", "quilllite", "converter", "player"])
def test_portable_inventories_require_declared_base_dependencies(app: str) -> None:
    root = _SCRIPT.parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    manifest = json.loads(
        (root / "standalone" / app / "portable-inventory.json").read_text(encoding="utf-8")
    )
    required = {
        canonicalize_name(name)
        for name in manifest["site-packages"]
        if name not in manifest.get("optional", [])
    }
    windows = {"sys_platform": "win32", "os_name": "nt", "platform_system": "Windows"}
    for dependency in project["dependencies"]:
        requirement = Requirement(dependency)
        if requirement.marker is None or requirement.marker.evaluate(windows):
            assert canonicalize_name(requirement.name) in required, (
                f"{app} portable inventory must require the base dependency {requirement.name}"
            )


@pytest.mark.parametrize("app", ["radio", "converter"])
def test_youtube_portable_inventories_require_colorlogs_windows_dependency(app: str) -> None:
    manifest = json.loads(
        (_SCRIPT.parents[1] / "standalone" / app / "portable-inventory.json").read_text(
            encoding="utf-8"
        )
    )
    assert "colorlog" in manifest["site-packages"]
    assert "colorama" in manifest["site-packages"]
    assert "colorama" not in manifest.get("optional", [])


# -- the runtime's tools ------------------------------------------------------

_RUNTIME = _SCRIPT.parents[1] / "standalone" / "runtime"


def test_a_missing_tool_says_how_to_restage_it(tmp_path: Path, capsys) -> None:
    """A runtime built before wp-playground-cli joined the build (defect G)."""
    dist = _make_dist(tmp_path, ["wx"], tools=["nodejs", "wp-playground-cli"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    (dist / "tools" / "wp-playground-cli").rmdir()
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    out = capsys.readouterr().out
    assert "missing from tools: wp-playground-cli" in out
    assert "stage_runtime_tools.ps1" in out


def test_codex_without_its_code_mode_helper_fails(tmp_path: Path, capsys) -> None:
    dist = _make_dist(tmp_path, ["wx"], tools=["codex"])
    codex = dist / "tools" / "codex"
    for name in inv.REQUIRED_TOOL_FILES["codex"]:
        (codex / name).write_bytes(b"x")
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    assert _run([str(dist), "--manifest", str(manifest)]) == 0
    (codex / "codex-code-mode-host.exe").unlink()
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    out = capsys.readouterr().out
    assert "missing file: tools/codex/codex-code-mode-host.exe" in out
    assert "stage_runtime_tools.ps1" in out


def test_the_code_mode_helper_is_required_everywhere_codex_is_staged() -> None:
    assert "codex-code-mode-host.exe" in inv.REQUIRED_TOOL_FILES["codex"]
    root = _SCRIPT.parents[1]
    for path in (
        "scripts/StageMediaTools.ps1",
        "installer/shared-runtime.iss",
        "standalone/studio/scripts/build_portable.py",
        "scripts/build_fingerprint.py",
    ):
        assert "codex-code-mode-host.exe" in (root / path).read_text(encoding="utf-8"), path


def test_a_missing_package_does_not_mention_restaging_tools(tmp_path: Path, capsys) -> None:
    dist = _make_dist(tmp_path, ["wx", "winrt"])
    manifest = tmp_path / "inventory.json"
    assert _run([str(dist), "--manifest", str(manifest), "--write"]) == 0
    (dist / "_internal" / "winrt").rmdir()
    assert _run([str(dist), "--manifest", str(manifest)]) == 1
    assert "stage_runtime_tools.ps1" not in capsys.readouterr().out


def test_the_runtime_build_stages_every_declared_tool() -> None:
    """stage_runtime_tools.ps1 stages exactly the tools the inventory expects."""
    declared = json.loads((_RUNTIME / "runtime-inventory.json").read_text(encoding="utf-8"))
    script = (_RUNTIME / "stage_runtime_tools.ps1").read_text(encoding="utf-8")
    line = next(ln for ln in script.splitlines() if ln.startswith("$tools = @("))
    staged = [part.strip().strip('"') for part in line.split("(", 1)[1].rstrip(")").split(",")]
    assert sorted(staged) == sorted(declared["tools"])
    build = (_RUNTIME / "build_runtime.ps1").read_text(encoding="utf-8")
    assert "stage_runtime_tools.ps1" in build
    assert "-SkipInventoryCheck" in build


@pytest.mark.parametrize(
    "staged",
    ["tools/FFmpeg", "tools/mpv", "tools/deno", "quill-optilab.exe", "speech-models-bundled"],
)
def test_base_installer_rejects_staged_app_payload_without_removing_it(
    tmp_path: Path, capsys, staged: str
) -> None:
    dist = _make_dist(tmp_path, ["wx"], tools=["shared-tool"])
    manifest = tmp_path / "manifest.json"
    args = [str(dist), "--manifest", str(manifest)]
    assert _run([*args, "--write"]) == 0
    declared = json.loads(manifest.read_text("utf-8"))
    declared["optional"] = [Path(staged).name.casefold()]
    manifest.write_text(json.dumps(declared), encoding="utf-8")
    assert _run([*args, "--base-installer"]) == 0

    member = dist / staged
    if not member.suffix:
        member = member / "fixture.dat"
    member.parent.mkdir(exist_ok=True, parents=True)
    member.write_bytes(b"staged for the app")
    assert _run(args) == 0
    assert _run([*args, "--base-installer"]) == 1
    assert Path(staged).name.casefold() in capsys.readouterr().out.casefold()
    assert member.read_bytes() == b"staged for the app"


def test_base_runtime_checks_staged_tools_before_packaging() -> None:
    root = _SCRIPT.parents[1]
    script = (root / "standalone/runtime/build_runtime_installer.ps1").read_text("utf-8")
    gate = script.index('check_runtime_inventory.py") $dist --base-installer')
    assert script.index("check_runtime_freshness.py") < gate < script.index("Resolve-QuillSigning")
    assert "if ($LASTEXITCODE -ne 0)" in script[gate : script.index("Resolve-QuillSigning")]
    assert gate < script.index("& $Iscc ")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell entry point")
def test_windows_repair_builder_stops_before_compiling_a_staged_runtime(tmp_path: Path) -> None:
    import shutil
    import subprocess

    runtime = tmp_path / "standalone" / "runtime"
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    runtime.mkdir(parents=True)
    dist = _make_dist(runtime / "dist", ["wx"], tools=["ffmpeg"])
    wrapper = runtime / "build_runtime_installer.ps1"
    shutil.copyfile(_SCRIPT.parents[1] / "standalone/runtime" / wrapper.name, wrapper)
    shutil.copyfile(_SCRIPT, scripts / _SCRIPT.name)
    # Run only the preflight with synthetic input. No compiler, signing or
    # publication support exists in this disposable checkout.
    (scripts / "BuildEnv.ps1").write_text(
        "function Resolve-QuillRepo { param($Preferred) $Preferred }\n"
        "function Resolve-QuillPython { param($Preferred, $QuillRepo) $Preferred }\n"
        "function Resolve-QuillIscc { param($Preferred) 'unused.exe' }\n"
        "function Resolve-QuillSigning { throw 'unexpected signing' }\n",
        encoding="utf-8",
    )
    (scripts / "check_runtime_freshness.py").write_text(
        "print('synthetic freshness input')", encoding="utf-8"
    )
    run = subprocess.run(
        ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(wrapper), "-Python", sys.executable],
        cwd=tmp_path,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert run.returncode != 0
    assert b"Base runtime contains app components: ffmpeg" in run.stdout
    assert b"unexpected signing" not in run.stderr
    assert (dist / "tools/ffmpeg").is_dir()
