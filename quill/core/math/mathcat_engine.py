"""ctypes binding to MathCAT (daisy/MathCATForC) — real math speech.

MathCAT converts MathML into natural-language speech (and Nemeth/UEB
braille, not yet wired here). This binds the prebuilt ``libmathcat_c.dll``
via plain ``ctypes`` against its C-string API — no PyO3, no Rust build
needed at all, since MathCATForC already publishes prebuilt Windows
binaries. Optional: :mod:`quill.core.math.speech` falls back to
:mod:`quill.core.math.navigator`'s template-based reading when this engine
is not installed.

The underlying C API is process-global mutable state (``SetMathML`` sets
"the" current equation for the whole process, not a per-call object), so
every call here is serialized behind a lock rather than being safely
reentrant.

Memory: every MathCAT function that returns a string hands back a pointer
*it* allocated, which must be freed with ``FreeMathCATString`` — but only
using that *exact* pointer. Declaring a function's ``restype`` as
``ctypes.c_char_p`` makes ctypes copy the C string into a new Python
``bytes`` object and discard the original pointer, so freeing "it"
afterwards frees memory Rust's allocator never allocated (a real heap
corruption, confirmed by hand: STATUS_HEAP_CORRUPTION when this module
first got this wrong). Every string-returning function is therefore
declared ``c_void_p`` here; :func:`_read_and_free` casts that same address
to read it, then frees that same address.

Trust (#4714 row 35): this loads native code into QUILL's own process from a
folder the user's account can write to, so the download being verified once is
not enough. Before the DLL is loaded it must be the one QUILL installs
(:data:`TRUSTED_DLL_IDENTITIES`), and the things it depends on are taken from
Windows' own folder only -- never from beside it, the working folder or the
search path. A file that fails is not loaded and nothing is loaded in its
place: :class:`MathCatUntrusted` says so, the built-in reading is used, and
Optional Components reports it.
"""

from __future__ import annotations

import ctypes
import os
import sys
import threading
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.pe_identity import content_sha256

DLL_NAME = "libmathcat_c.dll"

#: What ``libmathcat_c.dll`` must be: the SHA-256 of the file with any
#: Authenticode signature left out (:mod:`quill.core.pe_identity`), so the
#: download and the copy a signed Offline Edition ships are the same thing.
#: One entry per engine version QUILL has published; add the new one when the
#: ``mathcat`` pin in :mod:`quill.core.release_assets` moves.
TRUSTED_DLL_IDENTITIES: frozenset[str] = frozenset({
    # daisy/MathCATForC v0.7.6-beta.5, 64-bit Windows (mathcat-pack.zip 5ce409c8...).
    "31b2bf3446f4686d8c7bf20f882124104a8de56dd3b99d88161beacb1ea6666b",
})

UNTRUSTED_MESSAGE = (
    "The MathCAT math speech engine on this computer is not the file QUILL "
    "installs, so QUILL did not load it and is using its built-in reading. "
    "Download the MathCAT math speech engine again to replace it."
)

#: ``LOAD_LIBRARY_SEARCH_SYSTEM32``: what the DLL imports comes from Windows.
_SYSTEM_ONLY = 0x00000800


class MathCatUnavailable(CodedError):
    """Raised when the MathCAT engine pack is not installed."""

    code = "QUILL-MATH-MATHCAT-UNAVAILABLE"


class MathCatUntrusted(MathCatUnavailable):
    """The engine file is present but is not the one QUILL installs; not loaded."""

    code = "QUILL-MATH-MATHCAT-UNVERIFIED"


class MathCatError(CodedError):
    """Raised when MathCAT itself reports an error via ``GetError()``."""

    code = "QUILL-MATH-MATHCAT-FAILED"


_lock = threading.Lock()
_dll: ctypes.CDLL | None = None
#: The last file checked and what it turned out to be, so a 4 MB hash is paid
#: once per file rather than once per equation.
_checked: tuple[tuple[str, int, int], bool] | None = None


def pack_dir() -> Path:
    """The folder the MathCAT engine pack (DLL + Rules data) lives in.

    Prefers the Offline Edition's bundled copy under ``{app}/tools/mathcat``
    (present when QUILL_APP_ROOT is set and the pack is staged there), falling
    back to the on-demand download location in the app-data engine-packs root.
    """
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if app_root:
        bundled = Path(app_root) / "tools" / "mathcat"
        if (bundled / DLL_NAME).is_file() or (bundled / "Rules").is_dir():
            return bundled
    from quill.core.speech.engine_install import engine_packs_dir

    return engine_packs_dir() / "mathcat"


def is_available() -> bool:
    """Return True when the engine pack (DLL + Rules data) is present on disk."""
    pack = pack_dir()
    return (pack / DLL_NAME).is_file() and (pack / "Rules").is_dir()


def _is_trusted(dll_path: Path) -> bool:
    global _checked
    try:
        stat = dll_path.stat()
        key = (str(dll_path), stat.st_size, stat.st_mtime_ns)
        if _checked is not None and _checked[0] == key:
            return _checked[1]
        trusted = content_sha256(dll_path) in TRUSTED_DLL_IDENTITIES
    except OSError:
        return False  # a file that cannot be read cannot be vouched for
    _checked = (key, trusted)
    return trusted


def verification_problem() -> str:
    """Why the installed engine will not be loaded, or ``""``.

    ``""`` also when no engine is installed: that is "not installed", which
    :func:`is_available` already answers, not a failed check.
    """
    if not is_available():
        return ""
    return "" if _is_trusted(pack_dir() / DLL_NAME) else UNTRUSTED_MESSAGE


def self_test() -> tuple[bool, str]:
    """For Optional Components' Test: present is not the same as trusted, so it
    says when the engine file is not QUILL's and is not being loaded."""
    problem = verification_problem()
    if problem:
        return False, problem
    return True, "Installed, and the engine file is the one QUILL installs."


def _open_library(dll_path: Path) -> ctypes.CDLL:
    """Load the verified DLL; its own imports resolve from Windows only."""
    if sys.platform == "win32":
        return ctypes.CDLL(str(dll_path), winmode=_SYSTEM_ONLY)
    return ctypes.CDLL(str(dll_path))


def _read_and_free(dll: ctypes.CDLL, raw_ptr: int | None) -> str:
    """Decode the string at *raw_ptr* and free that exact address.

    ``raw_ptr`` must come from a function declared ``restype = ctypes.c_void_p``
    — never from one declared ``c_char_p``, which would have already copied the
    string and discarded the address that needs freeing.
    """
    if not raw_ptr:
        return ""
    text = ctypes.cast(raw_ptr, ctypes.c_char_p).value or b""
    dll.FreeMathCATString(ctypes.c_void_p(raw_ptr))
    return text.decode("utf-8", "replace")


def _load() -> ctypes.CDLL:
    global _dll
    if _dll is not None:
        return _dll
    pack = pack_dir()
    dll_path = pack / DLL_NAME
    rules_path = pack / "Rules"
    if not dll_path.is_file() or not rules_path.is_dir():
        raise MathCatUnavailable("MathCAT engine pack is not installed.")
    if not _is_trusted(dll_path):
        # Not loaded, and nothing else is looked for in its place.
        raise MathCatUntrusted(UNTRUSTED_MESSAGE)

    dll = _open_library(dll_path)
    dll.GetError.restype = ctypes.c_void_p
    dll.FreeMathCATString.argtypes = [ctypes.c_void_p]
    dll.SetRulesDir.argtypes = [ctypes.c_char_p]
    dll.SetRulesDir.restype = ctypes.c_void_p
    dll.SetMathML.argtypes = [ctypes.c_char_p]
    dll.SetMathML.restype = ctypes.c_void_p
    dll.GetSpokenText.restype = ctypes.c_void_p
    dll.GetMathCATVersion.restype = ctypes.c_void_p
    dll.SetPreference.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    dll.SetPreference.restype = ctypes.c_void_p

    result = _read_and_free(dll, dll.SetRulesDir(str(rules_path).encode("utf-8")))
    if result != "Ok":
        error = _read_and_free(dll, dll.GetError())
        raise MathCatError(f"SetRulesDir failed: {error}")
    _dll = dll
    return dll


def _check_error(dll: ctypes.CDLL) -> None:
    error = _read_and_free(dll, dll.GetError())
    if error:
        raise MathCatError(error)


def get_version() -> str:
    """Return the loaded MathCAT engine's version string, e.g. ``"0.7.6-beta.5"``."""
    with _lock:
        dll = _load()
        version = _read_and_free(dll, dll.GetMathCATVersion())
        _check_error(dll)
        return version


def mathml_to_speech(mathml: str) -> str:
    """Return MathCAT's natural-language spoken-text rendering of *mathml*.

    Raises :class:`MathCatUnavailable` if the engine pack is not installed,
    or :class:`MathCatError` if MathCAT reports a conversion error.
    """
    with _lock:
        dll = _load()
        set_result = _read_and_free(dll, dll.SetMathML(mathml.encode("utf-8")))
        _check_error(dll)
        if not set_result:
            raise MathCatError("MathCAT rejected the MathML (no result, no error reported).")
        speech = _read_and_free(dll, dll.GetSpokenText())
        _check_error(dll)
        return speech
