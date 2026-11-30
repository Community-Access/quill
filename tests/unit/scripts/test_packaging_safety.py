"""Packaging and uninstaller safety, pinned as static checks over the text.

Inno Setup and PowerShell cannot be run in CI, so these read the generator, the
committed ``installer/quill.iss``, the build scripts and the workflows and fail
when one of the following regressions comes back:

* the uninstaller deleting a user-chosen data folder wholesale (#2651);
* ``-Sign`` set after the build policy cleared it (#2653);
* a staged payload folder never passed to ``sign-build`` (#2656);
* a CI exclusion hiding a test (#2659), a workflow with no ``permissions``;
* control characters in a build script (#2507).

The staging tests (#2663) are behavioural: they run the stagers.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

import scripts.build_windows_distribution as bwd

REPO = Path(__file__).resolve().parents[3]
ISS = REPO / "installer" / "quill.iss"
BUILD_SCRIPTS = sorted(REPO.glob("standalone/*/scripts/build_release.ps1"))


def _text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def _uninstall_step(script: str) -> str:
    start = script.index("procedure CurUninstallStepChanged")
    return script[start:]


# ---------------------------------------------------------------- #2651


@pytest.mark.parametrize(
    "script",
    [
        pytest.param(_text(ISS), id="committed quill.iss"),
        pytest.param(
            "\n".join(bwd.build_inno_setup_script("1.0.0").splitlines()),
            id="generator output",
        ),
    ],
)
def test_uninstaller_never_deltrees_the_custom_data_folder(script: str) -> None:
    step = _uninstall_step(script)
    assert "DelTree(CustomDir" not in step
    assert "RemoveQuillOwnedEntries(CustomDir)" in step
    # The folder is named in the prompt and the prompt says what stays.
    assert "the folder and anything else in it stay" in step


@pytest.mark.parametrize(
    "script",
    [
        pytest.param(_text(ISS), id="committed quill.iss"),
        pytest.param(bwd.build_inno_setup_script("1.0.0"), id="generator output"),
    ],
)
def test_uninstaller_reads_the_pointer_file_as_utf8(script: str) -> None:
    start = script.index("function ReadCustomDataDir")
    body = script[start : script.index("function RemoveQuillOwnedEntries")]
    # write_json_atomic writes UTF-8 with ensure_ascii=False; String(Raw) would
    # decode it with the ANSI code page and miss a path with an accented letter.
    assert ":= String(Raw)" not in body
    assert "Utf8ToString(Raw)" in body
    assert "MultiByteToWideChar(65001" in script


def test_owned_names_are_plain_top_level_entries() -> None:
    names = bwd.QUILL_OWNED_DATA_NAMES
    assert names, "the list of what QUILL owns must not be empty"
    assert len(set(names)) == len(names)
    for name in names:
        # Never a path, a wildcard, a drive, or a parent reference: each entry
        # is joined onto the user's folder and deleted.
        assert name and name not in {".", ".."}
        assert not re.search(r'[\\/*?:|"<>]', name), name
    # The files QUILL's own data layer writes first are on the list.
    assert {"settings.json", "keymap.json", "storage-mode.json", "autosave"} <= set(names)


def test_committed_installer_carries_every_owned_name() -> None:
    script = _text(ISS)
    start = script.index("function RemoveQuillOwnedEntries")
    body = script[start : script.index("function NormalizedDir")]
    listed = re.search(r"Names := '([^']*)'", body)
    assert listed is not None
    assert tuple(listed.group(1).split("|")) == bwd.QUILL_OWNED_DATA_NAMES


# ---------------------------------------------------------------- #2653


@pytest.mark.parametrize("path", BUILD_SCRIPTS, ids=lambda p: p.parent.parent.name)
def test_sign_switch_is_applied_before_the_signing_policy(path: Path) -> None:
    text = _text(path)
    switch = text.index('if ($Sign) { $env:QUILL_SIGN = "1" }')
    policy = text.index("Resolve-QuillSigning -QuillRepo")
    assert switch < policy, (
        f"{path.parent.parent.name}: -Sign is set after Resolve-QuillSigning, which "
        "undoes the Dev/Beta decision and hands Inno /DSign"
    )


# ---------------------------------------------------------------- #2656


@pytest.mark.parametrize("path", BUILD_SCRIPTS, ids=lambda p: p.parent.parent.name)
def test_staged_dictation_python_is_signed_with_the_payload(path: Path) -> None:
    text = _text(path)
    if "$dictationPython" not in text:
        pytest.skip("this installer does not stage the sherpa-onnx package")
    sign_lines = [line for line in text.splitlines() if " sign-build " in line]
    assert sign_lines
    assert any("$dictationPython" in line for line in sign_lines), (
        f"{path.parent.parent.name}: build\\dictation-python ships in the installer "
        "but is never passed to sign-build"
    )


# ---------------------------------------------------------------- #2659 / #2509


def test_ci_does_not_hide_test_net_tls() -> None:
    for name in ("pr-ci.yml", "windows-release.yml"):
        text = _text(REPO / ".github" / "workflows" / name)
        assert "test_net_tls.py" not in text, name


def test_net_tls_has_no_package_wide_scan() -> None:
    # The slow scans live in test_tls_one_check.py; keeping them out of this
    # file is what lets CI run it.
    text = _text(REPO / "tests" / "unit" / "core" / "test_net_tls.py")
    assert "rglob" not in text


def test_every_workflow_declares_permissions() -> None:
    allowed_without = {"copilot-setup-steps.yml"}  # sets it per job
    for path in sorted((REPO / ".github" / "workflows").glob("*.yml")):
        if path.name in allowed_without:
            continue
        assert re.search(r"(?m)^\s*permissions:", _text(path)), (
            f"{path.name} has no permissions block (the repository default token is write)"
        )


# ---------------------------------------------------------------- #2507


def test_build_scripts_hold_no_control_characters() -> None:
    bad: list[str] = []
    files = [
        *REPO.glob("scripts/**/*.ps1"),
        *REPO.glob("scripts/**/*.iss"),
        *REPO.glob("standalone/**/*.ps1"),
        *REPO.glob("standalone/**/*.iss"),
        ISS,
    ]
    for path in sorted(set(files)):
        if "node_modules" in path.parts:
            continue
        data = path.read_bytes()
        found = {hex(b) for b in data if b < 0x20 and b not in (0x09, 0x0A, 0x0D)}
        # A bare CR (not part of CRLF) is a mangled backslash-r, not a line end.
        if re.search(rb"\r(?!\n)", data):
            found.add("lone CR")
        if found:
            bad.append(f"{path.relative_to(REPO).as_posix()}: {sorted(found)}")
    assert not bad, "control characters in build scripts: " + "; ".join(bad)


# ---------------------------------------------------------------- #2663


def _fake_pip(wheels: list[str], *, fail_after: int | None = None):
    calls = {"n": 0}

    def run(command, *, check):
        target = Path(command[command.index("--dest") + 1])
        for wheel in wheels:
            (target / wheel).write_bytes(b"w")
            calls["n"] += 1
            if fail_after is not None and calls["n"] >= fail_after:
                raise RuntimeError("pip download failed part way")

    return run, calls


def test_a_failed_wheelhouse_is_not_reused_by_the_next_build(monkeypatch, tmp_path: Path) -> None:
    portable = tmp_path / "portable"
    run, _ = _fake_pip(["a-1-py3-none-any.whl", "b-1-py3-none-any.whl"], fail_after=1)
    monkeypatch.setattr(bwd.subprocess, "run", run)
    with pytest.raises(RuntimeError):
        bwd._stage_pip_wheelhouse(portable, tmp_path / "python.exe", "vosk", ("vosk",))
    target = portable / "wheels" / "vosk"
    assert list(target.glob("*.whl")), "the first wheel is left behind, as in the report"
    assert not (target / bwd.STAGE_COMPLETE_MARKER).exists()

    # The next build must download again rather than say "already staged".
    run2, calls2 = _fake_pip(["a-1-py3-none-any.whl", "b-1-py3-none-any.whl"])
    monkeypatch.setattr(bwd.subprocess, "run", run2)
    assert bwd._stage_pip_wheelhouse(portable, tmp_path / "python.exe", "vosk", ("vosk",))
    assert calls2["n"] == 2
    assert (target / bwd.STAGE_COMPLETE_MARKER).is_file()

    # Now it is complete, so a third build reuses it.
    monkeypatch.setattr(bwd.subprocess, "run", lambda *a, **k: pytest.fail("should reuse"))
    assert bwd._stage_pip_wheelhouse(portable, tmp_path / "python.exe", "vosk", ("vosk",))


def test_vosk_model_without_the_marker_is_not_staged(tmp_path: Path) -> None:
    half = tmp_path / "model"
    (half / "vosk-model-x" / "conf").mkdir(parents=True)
    assert bwd._vosk_model_staged(half) is False
    (half / bwd.STAGE_COMPLETE_MARKER).write_text("complete\n", encoding="utf-8")
    assert bwd._vosk_model_staged(half) is True


def _vosk_zip_bytes(path: Path) -> bytes:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("vosk-model-x/conf/model.conf", "x")
        zf.writestr("vosk-model-x/am/final.mdl", "x")
    return path.read_bytes()


def test_vosk_interrupted_extraction_is_replaced_not_reused(monkeypatch, tmp_path: Path) -> None:
    from quill.core.speech.catalog import VOSK_RECOMMENDED_MODEL_ID, vosk_model_by_id

    info = vosk_model_by_id(VOSK_RECOMMENDED_MODEL_ID)
    assert info is not None
    data = _vosk_zip_bytes(tmp_path / "m.zip")

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return data

    monkeypatch.setattr(bwd.urllib.request, "urlopen", lambda *a, **k: _Response())
    expected = (info.md5 or "").lower()
    monkeypatch.setattr(
        bwd.hashlib, "md5", lambda payload: SimpleNamespace(hexdigest=lambda: expected)
    )

    portable = tmp_path / "portable"
    target = portable / "speech-models-bundled" / "vosk" / VOSK_RECOMMENDED_MODEL_ID
    # An interrupted earlier build: conf/ extracted, the rest missing, no marker.
    (target / "vosk-model-x" / "conf").mkdir(parents=True)
    assert bwd._vosk_model_staged(target) is False

    assert bwd._stage_vosk_model(portable) is True
    assert (target / "vosk-model-x" / "am" / "final.mdl").is_file()
    assert (target / bwd.STAGE_COMPLETE_MARKER).is_file()
    assert not (target.parent / f"{VOSK_RECOMMENDED_MODEL_ID}.partial").exists()
