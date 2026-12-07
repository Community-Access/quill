"""Behaviour of the shared path, archive and file-name safety helper (#3847)."""

from __future__ import annotations

import io
import tarfile
import zipfile
from pathlib import Path

import pytest

from quill.core.safe_paths import (
    UnsafeArchiveError,
    UnsafePathError,
    is_device_name,
    resolve_within,
    safe_extract_tar,
    safe_extract_zip,
    safe_filename,
    safe_join,
    unique_name,
    unique_path,
)


@pytest.mark.parametrize("name", ["CON", "con.txt", "NUL.tar.gz", "com1", "LPT9.", "aux .x"])
def test_device_names(name: str) -> None:
    assert is_device_name(name)


@pytest.mark.parametrize("name", ["console.txt", "a.con", "comx", "com10"])
def test_not_device_names(name: str) -> None:
    assert not is_device_name(name)


def test_safe_filename_cleans() -> None:
    assert safe_filename("a/b\\c:d*e.txt") == "a_b_c_d_e.txt"
    assert safe_filename("name.txt. ") == "name.txt"
    assert safe_filename("NUL") == "file"
    assert safe_filename("NUL.txt") == "_NUL.txt"
    assert safe_filename("...", fallback="x") == "x"
    assert safe_filename("a\x00b\nc.md") == "a_b_c.md"
    assert ":" not in safe_filename("file.txt:stream")
    long = safe_filename("x" * 500 + ".mp3")
    assert len(long) <= 120
    assert long.endswith(".mp3")


@pytest.mark.parametrize(
    "bad",
    [
        "../x",
        "a/../../x",
        "..\\x",
        "/etc/passwd",
        "C:\\x",
        "C:x",
        "\\\\host\\share\\a",
        "//host/share/a",
        "a.txt:stream",
        "NUL.txt",
        "a/CON/b",
        "",
        "   ",
        "a\x00b",
        "trail.",
    ],
)
def test_safe_join_refuses(tmp_path: Path, bad: str) -> None:
    with pytest.raises(UnsafePathError):
        safe_join(tmp_path, bad)
    assert resolve_within(tmp_path, bad) is None


def test_safe_join_accepts(tmp_path: Path) -> None:
    assert safe_join(tmp_path, "a/b.txt") == tmp_path / "a" / "b.txt"
    assert safe_join(tmp_path, "./a\\b.txt") == tmp_path / "a" / "b.txt"
    assert resolve_within(tmp_path, "x.smil") == tmp_path / "x.smil"


def test_safe_join_refuses_link_out(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    base = tmp_path / "base"
    base.mkdir()
    link = base / "link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    with pytest.raises(UnsafePathError):
        safe_join(base, "link/x.txt")


def test_unique_name() -> None:
    assert unique_name("a.txt", []) == "a.txt"
    assert unique_name("a.txt", ["A.TXT"]) == "a (2).txt"
    assert unique_name("a.txt", ["a.txt", "a (2).txt"]) == "a (3).txt"


def test_unique_path(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("x")
    assert unique_path(tmp_path, "a.md").name == "a (2).md"
    assert unique_path(tmp_path, "b.md").name == "b.md"


def _zip(entries: dict[str, bytes], *, compress: int = zipfile.ZIP_DEFLATED) -> zipfile.ZipFile:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compress) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return zipfile.ZipFile(io.BytesIO(buf.getvalue()))


def test_extract_zip_ok(tmp_path: Path) -> None:
    out = safe_extract_zip(_zip({"a.txt": b"hi", "d/b.txt": b"yo"}), tmp_path / "o")
    assert sorted(p.name for p in out) == ["a.txt", "b.txt"]
    assert (tmp_path / "o" / "d" / "b.txt").read_bytes() == b"yo"


@pytest.mark.parametrize(
    "name",
    ["../evil.txt", "/abs.txt", "C:/x.txt", "a/../../x", "CON.txt", "x.txt:s", "\\\\h\\s\\a"],
)
def test_extract_zip_refuses_names(tmp_path: Path, name: str) -> None:
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(_zip({"ok.txt": b"1", name: b"x"}), tmp_path / "o")
    assert not (tmp_path / "o" / "ok.txt").exists()  # nothing written on refusal


def test_extract_zip_bomb_ratio(tmp_path: Path) -> None:
    zf = _zip({"big.bin": b"\0" * (50 * 1024 * 1024)})
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(zf, tmp_path / "o")


def test_extract_zip_total_and_count(tmp_path: Path) -> None:
    zf = _zip({"a": b"x" * 100, "b": b"y" * 100})
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(zf, tmp_path / "o", max_total=150)
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(zf, tmp_path / "o2", max_files=1)


def test_extract_zip_case_collision(tmp_path: Path) -> None:
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(_zip({"A.txt": b"1", "a.txt": b"2"}), tmp_path / "o")


def test_extract_zip_symlink_member(tmp_path: Path) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("link")
        info.external_attr = 0o120777 << 16
        zf.writestr(info, "/etc/passwd")
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(zipfile.ZipFile(io.BytesIO(buf.getvalue())), tmp_path / "o")


def test_extract_zip_lying_header(tmp_path: Path) -> None:
    zf = _zip({"a.txt": b"x" * 5000}, compress=zipfile.ZIP_STORED)
    zf.infolist()[0].file_size = 10  # header understates the real size
    with pytest.raises(UnsafeArchiveError):
        safe_extract_zip(zf, tmp_path / "o")


def test_extract_zip_selected_members(tmp_path: Path) -> None:
    zf = _zip({"a.txt": b"1", "../b.txt": b"2"})
    out = safe_extract_zip(zf, tmp_path / "o", members=["a.txt"])
    assert [p.name for p in out] == ["a.txt"]


def _tar(entries: dict[str, bytes], extra: list[tarfile.TarInfo] | None = None) -> tarfile.TarFile:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, data in entries.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
        for ti in extra or []:
            tf.addfile(ti)
    return tarfile.open(fileobj=io.BytesIO(buf.getvalue()))


def test_extract_tar_ok_and_refusals(tmp_path: Path) -> None:
    out = safe_extract_tar(_tar({"a/b.txt": b"hi"}), tmp_path / "o")
    assert out == [tmp_path / "o" / "a" / "b.txt"]
    with pytest.raises(UnsafeArchiveError):
        safe_extract_tar(_tar({"../x": b"1"}), tmp_path / "o2")
    sym = tarfile.TarInfo("l")
    sym.type = tarfile.SYMTYPE
    sym.linkname = "/etc/passwd"
    with pytest.raises(UnsafeArchiveError):
        safe_extract_tar(_tar({}, [sym]), tmp_path / "o3")
    with pytest.raises(UnsafeArchiveError):
        safe_extract_tar(_tar({"a": b"x" * 100}), tmp_path / "o4", max_total=10)
