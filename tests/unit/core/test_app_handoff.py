"""Handing a file to a family app that is already running (Capture's Edit in Studio)."""

from __future__ import annotations

from pathlib import Path

from quill.core import app_handoff


def test_open_argument_reads_the_file_after_the_flag():
    assert app_handoff.open_argument(["--safe-mode", "--open", "C:/a.m4a"]) == Path("C:/a.m4a")
    assert app_handoff.open_argument(["--open"]) is None
    assert app_handoff.open_argument([]) is None


def test_a_posted_file_is_taken_once_in_order(tmp_path):
    first, second = tmp_path / "one.m4a", tmp_path / "two.mp4"
    assert app_handoff.post("studio", first, base=tmp_path)
    assert app_handoff.post("studio", second, base=tmp_path)
    assert app_handoff.take("studio", base=tmp_path) == [first.resolve(), second.resolve()]
    assert app_handoff.take("studio", base=tmp_path) == []
    assert not list(app_handoff.handoff_dir("studio", tmp_path).glob("*.tmp"))


def test_each_app_has_its_own_requests(tmp_path):
    app_handoff.post("studio", tmp_path / "x.m4a", base=tmp_path)
    assert app_handoff.take("capture", base=tmp_path) == []


def test_a_handover_that_cannot_be_written_says_so(tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("not a folder")
    assert not app_handoff.post("studio", tmp_path / "x.m4a", base=blocked)


def test_open_arguments_reads_every_file_in_order():
    argv = ["--open", "C:/a.png", "--safe-mode", "--open", "C:/b.png", "--open"]
    assert app_handoff.open_arguments(argv) == [Path("C:/a.png"), Path("C:/b.png")]
    assert app_handoff.open_arguments([]) == []


def test_posts_in_the_same_tick_keep_their_order(tmp_path, monkeypatch):
    monkeypatch.setattr(app_handoff.time, "time_ns", lambda: 5)
    names = [tmp_path / f"{n}.png" for n in ("z", "a", "m")]
    for path in names:
        assert app_handoff.post("studio", path, base=tmp_path)
    assert app_handoff.take("studio", base=tmp_path) == [p.resolve() for p in names]
