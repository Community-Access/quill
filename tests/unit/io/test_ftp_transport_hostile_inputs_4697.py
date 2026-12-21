"""FTP listing: DOS-format lines, pre-1970 dates, unreadable vs empty (#4697 row 67)."""

from __future__ import annotations

import ftplib
import time

import pytest

from quill.core.remote_sites import RemoteSite
from quill.io import ftp_transport
from quill.io.ftp_transport import _ListingParser, _parse_mlsd_time
from quill.io.remote_transport import RemoteTransportError


class _ListingFtp:
    """Just enough of ``ftplib.FTP`` for ``list_dir``."""

    def __init__(self, lines: list[str], error: BaseException | None = None) -> None:
        self._lines = lines
        self._error = error

    def retrlines(self, _cmd: str, callback) -> None:  # type: ignore[no-untyped-def]
        for line in self._lines:
            callback(line)
        if self._error is not None:
            raise self._error


def _transport(fake: _ListingFtp) -> ftp_transport.FtpTransport:
    site = RemoteSite(id="t", name="t", protocol="ftp", host="example.test")
    transport = ftp_transport.FtpTransport(site, password="")
    transport._conn = fake  # type: ignore[assignment]
    return transport


def test_dos_listing_lines_are_parsed() -> None:
    payload = (
        "12-31-19  10:15AM       <DIR>          My Folder\n"
        "01-02-03  09:00PM                 1234 report final.txt\n"
        "07-04-1999  00:30                   7 old.txt\n"
    )
    entries = _ListingParser.parse(payload)
    assert [(e.name, e.is_dir, e.size) for e in entries] == [
        ("My Folder", True, 0),
        ("report final.txt", False, 1234),
        ("old.txt", False, 7),
    ]
    stamp = time.localtime(entries[1].modified)
    assert (stamp.tm_year, stamp.tm_mon, stamp.tm_mday, stamp.tm_hour) == (2003, 1, 2, 21)
    assert time.localtime(entries[0].modified).tm_year == 2019


def test_dos_listing_skips_dot_entries() -> None:
    payload = "12-31-19  10:15AM  <DIR>  .\n12-31-19  10:15AM  <DIR>  ..\n"
    assert _ListingParser.parse(payload) == []
    assert not _ListingParser.unrecognised(payload)


def test_pre_1970_date_is_unknown_rather_than_an_overflow() -> None:
    # Windows' mktime raises OverflowError before the epoch; elsewhere it is negative.
    assert isinstance(_parse_mlsd_time("Jan", "01", "1960"), float)
    entries = _ListingParser.parse("-rw-r--r--   1 a b  10 Jan 01 1960 old.txt")
    assert [e.name for e in entries] == ["old.txt"]


def test_pre_1970_overflow_is_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    def overflow(_tuple: object) -> float:
        raise OverflowError("mktime argument out of range")

    monkeypatch.setattr(ftp_transport.time, "mktime", overflow)
    assert _parse_mlsd_time("Jan", "01", "1960") == 0.0
    entries = _ListingParser.parse("01-01-60  12:00AM  5 ancient.txt")
    assert [(e.name, e.modified) for e in entries] == [("ancient.txt", 0.0)]


def test_an_empty_folder_lists_empty() -> None:
    assert _transport(_ListingFtp([])).list_dir("/") == []
    assert _transport(_ListingFtp(["total 0"])).list_dir("/") == []


def test_an_unreadable_listing_is_not_an_empty_folder() -> None:
    transport = _transport(_ListingFtp(["?? something this parser has never seen"]))
    with pytest.raises(RemoteTransportError, match="cannot read"):
        transport.list_dir("/")


def test_a_dropped_listing_is_unavailable_not_empty() -> None:
    for error in (
        ftplib.error_temp("425 Can't open data connection"),
        OSError("reset"),
        EOFError(),
    ):
        transport = _transport(_ListingFtp([], error=error))
        with pytest.raises(RemoteTransportError, match="unavailable"):
            transport.list_dir("/")
