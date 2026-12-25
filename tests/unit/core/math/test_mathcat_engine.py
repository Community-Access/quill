"""ctypes binding to the optional MathCAT engine pack.

Most of this suite runs regardless of whether the engine pack is installed
(the unavailable-degradation path); the handful of tests that need real
MathCAT output are skipped unless a real engine pack is present at the
actual app-data location (i.e. the user has downloaded it through the app),
matching the existing pandoc/latex2mathml gating convention in this repo.
"""

from __future__ import annotations

import pytest

from quill.core.math import mathcat_engine


def _real_engine_available() -> bool:
    return mathcat_engine.is_available()


def test_is_available_false_when_pack_missing(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: tmp_path / "nowhere")
    assert mathcat_engine.is_available() is False


def test_is_available_false_when_dll_present_but_no_rules(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pack = tmp_path / "mathcat"
    pack.mkdir()
    (pack / "libmathcat_c.dll").write_bytes(b"not a real dll")
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: pack)
    assert mathcat_engine.is_available() is False


def test_is_available_true_when_both_present(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    pack = tmp_path / "mathcat"
    (pack / "Rules").mkdir(parents=True)
    (pack / "libmathcat_c.dll").write_bytes(b"not a real dll")
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: pack)
    assert mathcat_engine.is_available() is True


def test_load_raises_unavailable_when_pack_missing(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: tmp_path / "nowhere")
    monkeypatch.setattr(mathcat_engine, "_dll", None)
    with pytest.raises(mathcat_engine.MathCatUnavailable):
        mathcat_engine._load()


def test_mathml_to_speech_raises_unavailable_when_pack_missing(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: tmp_path / "nowhere")
    monkeypatch.setattr(mathcat_engine, "_dll", None)
    with pytest.raises(mathcat_engine.MathCatUnavailable):
        mathcat_engine.mathml_to_speech("<math><mi>x</mi></math>")


@pytest.mark.skipif(not _real_engine_available(), reason="MathCAT engine pack not installed")
def test_real_engine_reports_a_version() -> None:
    version = mathcat_engine.get_version()
    assert version
    assert "." in version


@pytest.mark.skipif(not _real_engine_available(), reason="MathCAT engine pack not installed")
def test_real_engine_speaks_pythagorean_theorem() -> None:
    mathml = (
        '<math xmlns="http://www.w3.org/1998/Math/MathML">'
        "<mrow><msup><mi>a</mi><mn>2</mn></msup><mo>+</mo>"
        "<msup><mi>b</mi><mn>2</mn></msup><mo>=</mo>"
        "<msup><mi>c</mi><mn>2</mn></msup></mrow></math>"
    )
    speech = mathcat_engine.mathml_to_speech(mathml)
    assert "squared" in speech


# --- the trusted boundary (#4714 row 35) ---------------------------------------


@pytest.fixture
def planted_pack(tmp_path, monkeypatch: pytest.MonkeyPatch):
    """An engine pack whose DLL is not the one QUILL installs, and a record of loads."""
    pack = tmp_path / "mathcat"
    (pack / "Rules").mkdir(parents=True)
    (pack / mathcat_engine.DLL_NAME).write_bytes(b"MZ planted by somebody else")
    loaded: list[object] = []
    monkeypatch.setattr(mathcat_engine, "pack_dir", lambda: pack)
    monkeypatch.setattr(mathcat_engine, "_dll", None)
    monkeypatch.setattr(mathcat_engine, "_checked", None)
    monkeypatch.setattr(mathcat_engine, "_open_library", lambda path: loaded.append(path))
    monkeypatch.setattr(
        mathcat_engine.ctypes, "CDLL", lambda *a, **k: loaded.append(a), raising=True
    )
    return pack, loaded


def test_a_dll_that_is_not_quills_is_never_loaded(planted_pack) -> None:
    _pack, loaded = planted_pack
    assert mathcat_engine.is_available() is True  # present, which is the danger
    with pytest.raises(mathcat_engine.MathCatUntrusted) as caught:
        mathcat_engine.mathml_to_speech("<math><mi>x</mi></math>")
    assert caught.value.code == "QUILL-MATH-MATHCAT-UNVERIFIED"
    assert "did not load it" in str(caught.value)
    with pytest.raises(mathcat_engine.MathCatUntrusted):
        mathcat_engine.get_version()
    assert loaded == []
    assert mathcat_engine.verification_problem() == mathcat_engine.UNTRUSTED_MESSAGE


def test_no_other_copy_is_looked_for_when_the_bundled_one_fails(
    planted_pack, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A refused bundled copy must not fall through to a second location."""
    _pack, loaded = planted_pack
    seen: list[str] = []
    real = mathcat_engine._is_trusted

    def watching(path):
        seen.append(str(path))
        return real(path)

    monkeypatch.setattr(mathcat_engine, "_is_trusted", watching)
    with pytest.raises(mathcat_engine.MathCatUntrusted):
        mathcat_engine._load()
    assert len(seen) == 1
    assert loaded == []


def test_the_engine_quill_installs_is_loaded_with_windows_only_dependencies(
    planted_pack, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sys

    from quill.core.pe_identity import content_sha256

    pack, _loaded = planted_pack
    dll_path = pack / mathcat_engine.DLL_NAME
    monkeypatch.setattr(
        mathcat_engine, "TRUSTED_DLL_IDENTITIES", frozenset({content_sha256(dll_path)})
    )
    assert mathcat_engine.verification_problem() == ""
    calls: list[tuple[tuple, dict]] = []

    class _Stop(Exception):
        pass

    def fake_cdll(*args, **kwargs):
        calls.append((args, kwargs))
        raise _Stop

    monkeypatch.setattr(mathcat_engine.ctypes, "CDLL", fake_cdll)
    monkeypatch.setattr(mathcat_engine, "_open_library", _real_open_library)
    monkeypatch.setattr(sys, "platform", "win32")
    with pytest.raises(_Stop):
        mathcat_engine._load()
    ((args, kwargs),) = calls
    assert args == (str(dll_path),)
    # LOAD_LIBRARY_SEARCH_SYSTEM32 alone: nothing beside the DLL, in the working
    # folder or on PATH can be picked up as one of its dependencies.
    assert kwargs == {"winmode": 0x800}


_real_open_library = mathcat_engine._open_library


def test_a_changed_file_is_checked_again(planted_pack, monkeypatch: pytest.MonkeyPatch) -> None:
    """The check is remembered per file, not for ever: a swap after it is seen."""
    import os

    from quill.core.pe_identity import content_sha256

    pack, _loaded = planted_pack
    dll_path = pack / mathcat_engine.DLL_NAME
    monkeypatch.setattr(
        mathcat_engine, "TRUSTED_DLL_IDENTITIES", frozenset({content_sha256(dll_path)})
    )
    assert mathcat_engine.verification_problem() == ""
    dll_path.write_bytes(b"MZ swapped after the first check!!")
    stat = dll_path.stat()
    os.utime(dll_path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 2_000_000_000))
    assert mathcat_engine.verification_problem() == mathcat_engine.UNTRUSTED_MESSAGE


def test_the_published_engine_is_the_pinned_one() -> None:
    """The pin and the pinned download name the same engine version."""
    from quill.core.release_assets import ASSETS

    assert ASSETS["mathcat"].version == "v0.7.6-beta.5"
    assert ASSETS["mathcat"].sha256.startswith("5ce409c8")
    assert len(mathcat_engine.TRUSTED_DLL_IDENTITIES) == 1
