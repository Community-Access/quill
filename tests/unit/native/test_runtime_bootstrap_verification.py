"""The launcher's runtime self-heal verifies the installer before it runs it (#2310).

The code is C (``quill/native/launcher/runtime_bootstrap.c``) and Windows-only, and
this machine has no MSVC toolchain, so the C change is pinned lexically -- the
order of the steps, the verification calls, the cancel path -- the way the rest
of ``tests/unit/native`` pins launcher behaviour. How it was verified: reviewed
against the Win32 documentation (WinVerifyTrust, BCrypt, IBindStatusCallback) and
covered by these source-order assertions; a compiled run needs the Windows CI
launcher job (``test_launcher_compiled.py`` builds it when a toolchain exists).
The build-script half (what gets compiled in) is exercised for real.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

_DIR = Path(__file__).resolve().parents[3] / "quill" / "native" / "launcher"
_C = (_DIR / "runtime_bootstrap.c").read_text(encoding="utf-8")
_H = (_DIR / "runtime_bootstrap.h").read_text(encoding="utf-8")
_LAUNCHER = (_DIR / "launcher.c").read_text(encoding="utf-8")


def _entry() -> str:
    return _C[
        _C.rindex("int ql_bootstrap_runtime(const char *display_name, const char *runtime_url,\n") :
    ]


def test_the_installer_is_verified_before_it_is_run() -> None:
    entry = _entry()
    download = entry.index("URLDownloadToFileW(")
    sha = entry.index("ql_sha256_of_handle(")
    signed = entry.index("ql_signed_by(")
    run = entry.index("ShellExecuteExW(")
    assert download < sha < run
    assert download < signed < run
    # The run is reachable only through the verified branch.
    assert re.search(
        r"if \(!verified\) \{[^}]*DeleteFileW\(dest\);[^}]*return QL_BOOTSTRAP_REPORTED;",
        entry,
        re.S,
    )
    assert entry.index("if (!verified)") < run


def test_a_build_with_nothing_to_verify_against_never_downloads() -> None:
    entry = _entry()
    guard = entry.index("ql_runtime_verifiable(allowed_sha256, publisher)")
    assert guard < entry.index("MessageBoxA(NULL, prompt")
    assert guard < entry.index("URLDownloadToFileW(")


def test_the_digest_and_the_signature_are_the_real_checks() -> None:
    assert "BCryptCreateHash" in _C and "BCRYPT_SHA256_ALGORITHM" in _C
    assert "WinVerifyTrust(" in _C and "WINTRUST_ACTION_GENERIC_VERIFY_V2" in _C
    assert "CertGetNameStringW" in _C  # the signer must be the compiled publisher
    assert "_strnicmp(p, hex, 64)" in _C  # whole digest, not a prefix


def test_the_file_is_unique_per_user_and_held_until_it_runs() -> None:
    assert (
        "QuillVille-Runtime-Setup.exe"
        not in _C.split(
            "int ql_bootstrap_runtime(const char *display_name, const char *runtime_url,\n"
        )[1]
    )
    assert "GetTempFileNameW" in _C and "CREATE_NEW" in _C
    assert "LOCALAPPDATA" in _C
    entry = _entry()
    # Opened share-read only before verifying, closed only after the run.
    assert "FILE_SHARE_READ, NULL," in entry
    assert entry.index("CreateFileW(dest, GENERIC_READ, FILE_SHARE_READ") < entry.index(
        "ShellExecuteExW("
    )
    assert entry.rindex("CloseHandle(lock);") > entry.index("WaitForSingleObject(")
    assert "DeleteUrlCacheEntryW(wurl)" in entry  # no stale cached object


def test_the_progress_window_can_be_cancelled_and_times_out() -> None:
    assert "m == WM_CLOSE" in _C and "InterlockedExchange(&p->cancelled, 1)" in _C
    assert "IsDialogMessageW(" in _C  # Escape reaches IDCANCEL
    assert 'L"Cancel"' in _C and "BS_DEFPUSHBUTTON" in _C
    assert re.search(r"cancelled\) return E_ABORT;", _C)
    assert "QL_DOWNLOAD_DEADLINE_MS" in _C and "GetTickCount64() - cb->started" in _C
    # The old "ignore the close button" behaviour is gone.
    assert "Ignore the close button" not in _C


def test_the_url_conversion_result_is_checked() -> None:
    assert re.search(
        r"if \(MultiByteToWideChar\(CP_UTF8, 0, runtime_url, -1, wurl, 2048\) <= 0\)", _C
    )


def test_the_signature_and_caller_agree() -> None:
    assert "const char *allowed_sha256, const char *publisher" in _H
    assert "PRODUCT_RUNTIME_SHA256, PRODUCT_RUNTIME_PUBLISHER" in _LAUNCHER
    # Still the shape test_launch_failure.py looks for.
    assert "ql_bootstrap_runtime(PRODUCT_DISPLAY_NAME" in _LAUNCHER
    template = (_DIR / "product.h.in").read_text(encoding="utf-8")
    assert "@PRODUCT_RUNTIME_SHA256@" in template and "@PRODUCT_RUNTIME_PUBLISHER@" in template
    cmake = (_DIR / "CMakeLists.txt").read_text(encoding="utf-8")
    for lib in ("bcrypt", "wintrust", "crypt32", "wininet"):
        assert f"\n        {lib}\n" in cmake


# -- the build script half runs for real -------------------------------------------


def _script():
    import importlib.util

    path = Path(__file__).resolve().parents[3] / "scripts" / "build_native_launcher.py"
    spec = importlib.util.spec_from_file_location("build_native_launcher_under_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


def test_the_build_compiles_in_the_digests_and_publisher(monkeypatch) -> None:
    mod = _script()
    one, two = "A" * 64, "b" * 64
    monkeypatch.setenv("QUILL_RUNTIME_SHA256", f"{one}; {two}")
    monkeypatch.setenv("QUILL_RUNTIME_PUBLISHER", "Jeff Bishop")
    product = next(iter(mod.PRODUCTS.values()))
    args = mod.configure_args(
        "cmake", product, Path("build"), version="1.0.0", runtime_url=mod.DEFAULT_RUNTIME_URL
    )
    assert f"-DPRODUCT_RUNTIME_SHA256={'a' * 64};{two}" in args
    assert "-DPRODUCT_RUNTIME_PUBLISHER=Jeff Bishop" in args


def test_the_build_is_fail_closed_when_nothing_is_configured(monkeypatch) -> None:
    mod = _script()
    monkeypatch.delenv("QUILL_RUNTIME_SHA256", raising=False)
    monkeypatch.delenv("QUILL_RUNTIME_PUBLISHER", raising=False)
    product = next(iter(mod.PRODUCTS.values()))
    args = mod.configure_args(
        "cmake", product, Path("build"), version="1.0.0", runtime_url=mod.DEFAULT_RUNTIME_URL
    )
    assert "-DPRODUCT_RUNTIME_SHA256=" in args and "-DPRODUCT_RUNTIME_PUBLISHER=" in args


def test_a_malformed_digest_stops_the_build(monkeypatch) -> None:
    mod = _script()
    monkeypatch.setenv("QUILL_RUNTIME_SHA256", "not-a-digest")
    with pytest.raises(SystemExit):
        mod.runtime_sha256()
