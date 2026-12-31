"""Unit tests for scripts/code_signing.py (Authenticode signing helper).

These never touch the real signing service or a certificate: they exercise the
argv construction, the opt-in / fail-open contract, discovery ordering, and file
collection. The one live end-to-end signing path is a manual/CI concern
documented in docs/code-signing.md.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from scripts import code_signing as cs


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "QUILL_SIGN",
        "QUILL_SIGN_REQUIRED",
        "QUILL_SIGN_METADATA",
        "QUILL_SIGN_PATTERNS",
    ):
        monkeypatch.delenv(var, raising=False)


def _fake_config(tmp_path: Path) -> cs.SigningConfig:
    # Keep the fake toolchain out of any directory a test then walks for *.exe/
    # *.dll, so collect_files never mistakes signtool.exe/dlib.dll for payload.
    toolchain = tmp_path / "_toolchain"
    toolchain.mkdir(exist_ok=True)
    signtool = toolchain / "signtool.exe"
    dlib = toolchain / "dlib.dll"
    meta = toolchain / "metadata.json"
    for path in (signtool, dlib, meta):
        path.write_text("x", encoding="utf-8")
    return cs.SigningConfig(signtool=signtool, dlib=dlib, metadata=meta)


def test_env_flags(monkeypatch: pytest.MonkeyPatch, clean_env: None) -> None:
    assert not cs.signing_requested()
    assert not cs.signing_required()
    monkeypatch.setenv("QUILL_SIGN", "1")
    assert cs.signing_requested()
    monkeypatch.setenv("QUILL_SIGN_REQUIRED", "TRUE")
    assert cs.signing_required()
    monkeypatch.setenv("QUILL_SIGN", "no")
    assert not cs.signing_requested()


def test_default_patterns_override(monkeypatch: pytest.MonkeyPatch, clean_env: None) -> None:
    assert cs.default_patterns() == cs.DEFAULT_SIGN_PATTERNS
    monkeypatch.setenv("QUILL_SIGN_PATTERNS", "*.exe; *.dll ,*.pyd")
    assert cs.default_patterns() == ("*.exe", "*.dll", "*.pyd")
    monkeypatch.setenv("QUILL_SIGN_PATTERNS", "   ")
    assert cs.default_patterns() == cs.DEFAULT_SIGN_PATTERNS


def test_sign_command_shape(tmp_path: Path) -> None:
    config = _fake_config(tmp_path)
    target = tmp_path / "a.exe"
    target.write_text("x", encoding="utf-8")
    command = cs._sign_command(config, [target])
    # signtool first, then the digest + timestamp + dlib/metadata switches, files last.
    assert command[0] == str(config.signtool)
    assert command[1] == "sign"
    assert command[command.index("/fd") + 1] == "SHA256"
    assert command[command.index("/td") + 1] == "SHA256"
    assert command[command.index("/tr") + 1] == config.timestamp_url
    assert command[command.index("/dlib") + 1] == str(config.dlib)
    assert command[command.index("/dmdf") + 1] == str(config.metadata)
    assert command[-1] == str(target)


def test_collect_files_matches_patterns(tmp_path: Path) -> None:
    (tmp_path / "app.exe").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "lib.dll").write_text("x", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    (tmp_path / "ext.pyd").write_text("x", encoding="utf-8")
    default = cs.collect_files(tmp_path)
    assert {p.name for p in default} == {"app.exe", "lib.dll"}
    widened = cs.collect_files(tmp_path, ("*.exe", "*.dll", "*.pyd"))
    assert {p.name for p in widened} == {"app.exe", "lib.dll", "ext.pyd"}


def test_sign_paths_skips_when_not_requested(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    called = False

    def _boom(*_a: object, **_k: object) -> cs.SigningConfig:
        nonlocal called
        called = True
        raise AssertionError("resolve_config must not run when signing is off")

    monkeypatch.setattr(cs, "resolve_config", _boom)
    assert cs.sign_paths([tmp_path / "a.exe"]) == []
    assert not called


def test_sign_paths_fail_open(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_SIGN", "1")

    def _fail() -> cs.SigningConfig:
        raise cs.SigningError("signtool not found")

    monkeypatch.setattr(cs, "resolve_config", _fail)
    monkeypatch.setattr(cs, "azure_credential_available", lambda: False)
    # Fail-open: no exception, returns nothing signed.
    assert cs.sign_paths([tmp_path], label="test") == []


def test_sign_paths_fail_closed_when_required(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_SIGN", "1")
    monkeypatch.setenv("QUILL_SIGN_REQUIRED", "1")

    def _fail() -> cs.SigningConfig:
        raise cs.SigningError("signtool not found")

    monkeypatch.setattr(cs, "resolve_config", _fail)
    with pytest.raises(cs.SigningError):
        cs.sign_paths([tmp_path], label="test")


def test_sign_paths_require_forces_on(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    # require=True must force signing on even without QUILL_SIGN, and then fail
    # closed on a resolve error.
    def _fail() -> cs.SigningError:
        raise cs.SigningError("nope")

    monkeypatch.setattr(cs, "resolve_config", _fail)
    with pytest.raises(cs.SigningError):
        cs.sign_paths([tmp_path], require=True)


def test_sign_paths_signs_collected_files(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_SIGN", "1")
    config = _fake_config(tmp_path)
    monkeypatch.setattr(cs, "resolve_config", lambda: config)
    payload = tmp_path / "payload"
    payload.mkdir()
    (payload / "app.exe").write_text("x", encoding="utf-8")
    (payload / "lib.dll").write_text("x", encoding="utf-8")
    (payload / "skip.txt").write_text("x", encoding="utf-8")

    seen: list[Path] = []
    monkeypatch.setattr(cs, "sign_files", lambda files, cfg: seen.extend(files) or list(files))
    signed = cs.sign_paths([payload], label="test")
    assert {p.name for p in signed} == {"app.exe", "lib.dll"}
    assert {p.name for p in seen} == {"app.exe", "lib.dll"}


def test_version_key_orders_sdk_builds() -> None:
    assert cs._version_key("10.0.26100.0") > cs._version_key("10.0.22621.0")
    assert cs._version_key("10.0.22621.0") > cs._version_key("10.0.19041.0")


def _fake_pe(cert_rva: int, cert_size: int, total: int = 320) -> bytearray:
    """A minimal PE32+ header buffer with a Certificate Table directory entry."""
    import struct

    data = bytearray(total)
    data[0:2] = b"MZ"
    e_lfanew = 0x80
    struct.pack_into("<I", data, 0x3C, e_lfanew)
    data[e_lfanew : e_lfanew + 4] = b"PE\x00\x00"
    opt = e_lfanew + 24
    struct.pack_into("<H", data, opt, 0x20B)  # PE32+
    cert = opt + 112 + 4 * 8
    struct.pack_into("<II", data, cert, cert_rva, cert_size)
    return data


def _cert_entry(data: bytes) -> tuple[int, int]:
    import struct

    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    opt = e_lfanew + 24
    cert = opt + 112 + 4 * 8
    return struct.unpack_from("<II", data, cert)


def test_sanitize_zeros_a_dangling_cert_directory(tmp_path: Path) -> None:
    # rva points past EOF (the rcedit-stamped-launcher case) -> zeroed.
    exe = tmp_path / "quill.exe"
    exe.write_bytes(bytes(_fake_pe(cert_rva=90112, cert_size=14048, total=320)))
    cs._sanitize_pe_for_signing(exe)
    assert _cert_entry(exe.read_bytes()) == (0, 0)


def test_sanitize_leaves_an_in_file_cert_directory_untouched(tmp_path: Path) -> None:
    # A genuine, in-bounds signature is left for signtool to replace.
    exe = tmp_path / "signed.dll"
    exe.write_bytes(bytes(_fake_pe(cert_rva=200, cert_size=50, total=320)))
    cs._sanitize_pe_for_signing(exe)
    assert _cert_entry(exe.read_bytes()) == (200, 50)


def test_sanitize_ignores_non_pe_files(tmp_path: Path) -> None:
    plain = tmp_path / "notes.txt"
    plain.write_text("hello", encoding="utf-8")
    cs._sanitize_pe_for_signing(plain)  # must not raise
    assert plain.read_text(encoding="utf-8") == "hello"


def test_collect_files_never_returns_vendor_signed_tools(tmp_path: Path) -> None:
    """Copilot's native runtime and OpenAI's app-server ship exactly as signed."""
    vendor = (
        "tools/copilot/runtime.node",
        "tools/codex/codex-app-server.exe",
        "tools/codex/codex-code-mode-host.exe",
    )
    for rel in vendor:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x", encoding="utf-8")
    (tmp_path / "tools" / "ffmpeg").mkdir(parents=True)
    (tmp_path / "tools" / "ffmpeg" / "ffmpeg.exe").write_text("x", encoding="utf-8")
    (tmp_path / "QuillVilleRuntime.exe").write_text("x", encoding="utf-8")
    names = {p.name for p in cs.collect_files(tmp_path)}
    assert names == {"ffmpeg.exe", "QuillVilleRuntime.exe"}
    # Even a pattern list that reaches .node addons (PE DLLs) leaves the bundle alone.
    wide = {p.name for p in cs.collect_files(tmp_path, ("*.exe", "*.dll", "*.node"))}
    assert wide == {"ffmpeg.exe", "QuillVilleRuntime.exe"}


def test_is_vendor_signed_matches_only_the_vendor_tool_dirs() -> None:
    assert cs.is_vendor_signed(Path("dist/R/tools/copilot/runtime.node"))
    assert cs.is_vendor_signed(Path("dist/R/TOOLS/Codex/codex-app-server.exe"))
    # OpenAI's code-mode helper sits in the same folder and is left alone too.
    assert cs.is_vendor_signed(Path("dist/R/tools/codex/codex-code-mode-host.exe"))
    assert not cs.is_vendor_signed(Path("dist/R/tools/deno/deno.exe"))
    assert not cs.is_vendor_signed(Path("dist/R/copilot/copilot.exe"))


def test_sign_paths_skips_an_explicit_vendor_signed_file(
    monkeypatch: pytest.MonkeyPatch, clean_env: None, tmp_path: Path
) -> None:
    exe = tmp_path / "tools" / "codex" / "codex-app-server.exe"
    exe.parent.mkdir(parents=True)
    exe.write_text("x", encoding="utf-8")
    monkeypatch.setenv("QUILL_SIGN", "1")
    monkeypatch.setattr(cs, "signing_refused", lambda *a, **k: False)
    monkeypatch.setattr(cs, "resolve_config", lambda: _fake_config(tmp_path))
    signed: list[Path] = []
    monkeypatch.setattr(cs, "sign_files", lambda files, config: signed.extend(files) or files)
    assert cs.sign_paths([exe], label="t") == []
    assert signed == []


# -- which Azure login signs ---------------------------------------------------


@pytest.fixture
def fake_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(cs.Path, "home", lambda: home)
    monkeypatch.delenv("AZURE_CONFIG_DIR", raising=False)
    return home


def _sign_in(folder: Path) -> Path:
    folder.mkdir()
    (folder / "azureProfile.json").write_text("{}", encoding="utf-8")
    return folder


def test_signing_login_is_the_normal_one_without_a_signing_folder(fake_home: Path) -> None:
    assert cs.signing_login_dir() is None
    assert "AZURE_CONFIG_DIR" not in cs._signing_env()
    # A folder nobody has signed in to must not hide a working normal login.
    (fake_home / ".azure-signing").mkdir()
    assert cs.signing_login_dir() is None


def test_signing_login_folder_is_used_when_signed_in(fake_home: Path) -> None:
    login = _sign_in(fake_home / ".azure-signing")
    assert cs.signing_login_dir() == login


def test_azure_config_dir_wins_over_the_signing_folder(
    monkeypatch: pytest.MonkeyPatch, fake_home: Path, tmp_path: Path
) -> None:
    _sign_in(fake_home / ".azure-signing")
    monkeypatch.setenv("AZURE_CONFIG_DIR", str(tmp_path / "chosen"))
    assert cs.signing_login_dir() == tmp_path / "chosen"
    assert cs._signing_env()["AZURE_CONFIG_DIR"] == str(tmp_path / "chosen")


def test_signtool_and_az_both_get_the_signing_login(
    monkeypatch: pytest.MonkeyPatch, fake_home: Path, tmp_path: Path
) -> None:
    login = _sign_in(fake_home / ".azure-signing")
    seen: list[str | None] = []

    def fake_run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        seen.append(kwargs["env"].get("AZURE_CONFIG_DIR"))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(cs.subprocess, "run", fake_run)
    monkeypatch.setattr(cs.shutil, "which", lambda name: name)
    exe = tmp_path / "app.exe"
    exe.write_text("x", encoding="utf-8")
    cs.sign_files([exe], _fake_config(tmp_path))
    assert cs.azure_credential_available()
    assert seen == [str(login), str(login)]
