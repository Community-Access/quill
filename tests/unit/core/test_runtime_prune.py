"""Installing a runtime over an older one removes what the older one left behind.

Inno copies a runtime payload over the slot and never deletes, so the 6,547
loose ``.py`` copies the 2026-12-28 runtime stopped shipping would otherwise
stay on every machine that updates. :mod:`quill.core.runtime_prune` deletes,
under ``_internal`` only, every file the new runtime's manifest does not name.
These tests pin what it removes, what it must never touch (tools, root files,
user data, what the runtime writes into itself) and when it refuses outright.
"""

from __future__ import annotations

from pathlib import Path

from quill.core import runtime_cli, runtime_prune


def _runtime(root: Path, files: list[str]) -> Path:
    """A runtime slot shipping *files* under _internal, plus the root pieces."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "QuillVilleRuntime.exe").write_bytes(b"MZ")
    (root / "quillville-runtime.json").write_text('{"python": "3.14.8", "build": "x"}')
    for rel in files:
        path = root / "_internal" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("new")
    return root


_SHIPPED = [f"quill/data/f{i}.json" for i in range(600)] + ["wx/_core.pyd", "python314.dll"]


def test_files_the_new_build_does_not_ship_are_removed(tmp_path: Path) -> None:
    slot = _runtime(tmp_path / "Runtime" / "3.14", _SHIPPED)
    assert runtime_prune.write_manifest(slot) == len(_SHIPPED)
    # What the old runtime left: the loose copies of PYZ modules.
    for rel in ("quill/core/paths.py", "quill/ui/main_frame.py", "yt_dlp/extractor/x.py"):
        path = slot / "_internal" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("old")

    result = runtime_prune.prune_stale(slot)

    assert (result.removed, result.failed, result.refused) == (3, 0, "")
    assert not (slot / "_internal" / "quill" / "core").exists()  # emptied, so removed
    assert not (slot / "_internal" / "yt_dlp").exists()
    assert all((slot / "_internal" / rel).is_file() for rel in _SHIPPED)


def test_never_outside_internal_and_never_what_the_runtime_writes(tmp_path: Path) -> None:
    slot = _runtime(tmp_path / "Runtime" / "3.14", _SHIPPED)
    runtime_prune.write_manifest(slot)
    kept = [
        slot / "tools" / "ffmpeg" / "ffmpeg.exe",  # another app's media tool
        slot / "quill-optilab.exe",  # Radio's adapter, at the root
        slot / "_internal" / "comtypes" / "gen" / "_00020430.py",  # generated COM wrapper
        slot / "_internal" / "win32com" / "gen_py" / "x.py",
        slot / "_internal" / "quill" / "__pycache__" / "a.cpython-314.pyc",
        tmp_path / "Quill" / "settings.json",  # user data is never in a slot
    ]
    for path in kept:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("keep")
    empty_on_purpose = slot / "_internal" / "shipped-empty"
    empty_on_purpose.mkdir()

    result = runtime_prune.prune_stale(slot)

    assert result.removed == 0
    assert all(path.is_file() for path in kept)
    assert empty_on_purpose.is_dir()


def test_it_refuses_without_a_believable_manifest(tmp_path: Path) -> None:
    slot = _runtime(tmp_path / "slot", _SHIPPED)
    stray = slot / "_internal" / "stray.py"
    stray.write_text("x")
    assert runtime_prune.prune_stale(slot).refused  # no manifest at all
    (slot / runtime_prune.MANIFEST_NAME).write_text("# quillville-runtime-files 1\nwx/_core.pyd\n")
    assert runtime_prune.prune_stale(slot).refused  # far too small: damaged
    (slot / runtime_prune.MANIFEST_NAME).write_text("garbage\n" * 1000)
    assert runtime_prune.prune_stale(slot).refused  # wrong header
    assert stray.is_file()


def test_it_refuses_a_folder_that_is_not_a_runtime(tmp_path: Path) -> None:
    folder = tmp_path / "Documents"
    (folder / "_internal").mkdir(parents=True)
    (folder / "_internal" / "letter.docx").write_text("mine")
    lines = ["# quillville-runtime-files 1"] + [f"x{i}" for i in range(600)]
    (folder / runtime_prune.MANIFEST_NAME).write_text("\n".join(lines))
    assert runtime_prune.prune_stale(folder).refused
    assert (folder / "_internal" / "letter.docx").is_file()


def test_the_cli_never_fails_the_install(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert runtime_cli.main(["prune-stale", str(tmp_path / "nowhere")]) == 0
    assert "nothing removed" in capsys.readouterr().out
    slot = _runtime(tmp_path / "slot", _SHIPPED)
    runtime_prune.write_manifest(slot)
    (slot / "_internal" / "old.py").write_text("old")
    assert runtime_cli.main(["prune-stale", f'"{slot}"']) == 0
    assert "removed 1" in capsys.readouterr().out
    assert runtime_cli.main(["prune-stale"]) == 2


def test_the_installer_prunes_only_after_laying_the_runtime_down() -> None:
    text = (Path(__file__).resolve().parents[3] / "installer" / "shared-runtime.iss").read_text(
        encoding="utf-8"
    )
    run = text[text.index("[Run]") : text.index("[Code]")]
    line = next(entry for entry in run.split("\nFilename:") if "prune-stale" in entry)
    assert "Check: RuntimeNeedsInstall" in line
    assert run.index("runtime_cli register") < run.index("prune-stale")
    build = (
        Path(__file__).resolve().parents[3] / "standalone" / "runtime" / "build_runtime.ps1"
    ).read_text(encoding="utf-8")
    # Written after every prune of the dist, so it lists exactly what ships.
    assert build.index("write_manifest") > build.index("prune_enchant_payload.py")
