"""The rules behind where Auphonic results go and how large an upload may be.

:mod:`quill.core.publish.auphonic_results`, on its own: no window, no network,
no file larger than a few bytes.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic_results as results
from quill.core.publish import auphonic_video
from quill.core.publish.auphonic_history import HistoryEntry, merge_remote
from quill.core.publish.auphonic_results import BESIDE, CONVERTER, CUSTOM, ResultsPlace

GIB = 1024 * 1024 * 1024


def test_the_limit_is_whole_gigabytes_from_one_to_sixty_four() -> None:
    assert (results.MIN_LIMIT_GB, results.DEFAULT_LIMIT_GB, results.MAX_LIMIT_GB) == (1, 8, 64)
    assert results.clamp_limit_gb(8) == 8.0 and results.clamp_limit_gb(2.6) == 3.0
    assert results.clamp_limit_gb(0) == 1.0 and results.clamp_limit_gb(1e9) == 64.0
    for nonsense in (None, "8", True, float("nan"), float("inf"), [8]):
        assert results.clamp_limit_gb(nonsense) == 8.0


def test_the_default_limit_is_the_video_modules_own_constant(monkeypatch) -> None:
    assert results.limit_bytes(8.0) == auphonic_video.UPLOAD_LIMIT_BYTES == 8 * GIB
    assert results.limit_bytes(1) == GIB and results.limit_bytes(999) == 64 * GIB
    monkeypatch.setattr(auphonic_video, "UPLOAD_LIMIT_BYTES", 5)
    assert results.limit_bytes(8.0) == 5  # read when asked: the two cannot drift
    assert results.limit_bytes(16) == 16 * GIB


def test_a_limit_given_to_the_guards_is_the_one_they_use(tmp_path) -> None:
    assert auphonic_video.too_large(GIB + 1, limit=GIB).startswith("it is 1.0 GB")
    assert auphonic_video.too_large(GIB, limit=GIB) == ""
    assert auphonic_video.too_large(GIB + 1) == ""  # the default 8 GB
    small = tmp_path / "a.mp4"
    small.write_bytes(b"123456")
    assert "a.mp4 was not uploaded" in auphonic_video.size_refusal([small], limit=5)
    assert auphonic_video.size_refusal([small], limit=6) == ""


@pytest.mark.parametrize(
    ("typed", "number"),
    [("16", 16.0), (" 16 GB ", 16.0), ("2,5", 2.5), ("3 gigabytes", 3.0), ("-4", -4.0)],
)
def test_what_was_typed_is_read_as_a_number(typed: str, number: float) -> None:
    assert results.typed_gigabytes(typed) == number


def test_what_is_not_a_number_is_not_guessed() -> None:
    for typed in ("", "lots", "8 MB", "nan", "inf", "1e999"):
        assert results.typed_gigabytes(typed) is None


def test_each_rule_names_its_folder(tmp_path) -> None:
    dest, source = tmp_path / "Converted", tmp_path / "src" / "talk.wav"
    chosen = tmp_path / "chosen"
    assert ResultsPlace().folder(dest, source, "talk") == dest / "talk"
    assert ResultsPlace().checked(dest, source) == dest
    beside = ResultsPlace(BESIDE)
    assert beside.folder(dest, source, "talk") == beside.checked(dest, source) == source.parent
    assert beside.folder(dest, None, "talk") == dest / "talk"  # nothing to be beside
    custom = ResultsPlace(CUSTOM, str(chosen))
    assert custom.folder(dest, source, "talk") == custom.checked(dest, None) == chosen
    assert custom.root(dest, [source]) == chosen and beside.root(dest, [source]) == source.parent
    assert ResultsPlace().root(dest, []) == dest


def test_a_custom_choice_without_a_usable_folder_is_the_converters_rule(tmp_path) -> None:
    for folder in ("", "   ", "relative/folder"):
        place = ResultsPlace(CUSTOM, folder)
        assert place.rule == CONVERTER
        assert place.folder(tmp_path, tmp_path / "a.wav", "a") == tmp_path / "a"
    assert ResultsPlace("nonsense").rule == CONVERTER
    assert results.result_mode("beside") == BESIDE and results.result_mode(None) == CONVERTER


def test_problems_asks_each_folder_once_and_leaves_nothing_behind(tmp_path) -> None:
    good = tmp_path / "good"
    good.mkdir()
    blocked = tmp_path / "blocked"
    blocked.write_bytes(b"a file")
    sources = [good / "a.wav", good / "b.wav"]
    assert ResultsPlace(BESIDE).problems(tmp_path / "out", sources) == {}
    assert list(good.iterdir()) == [] and not (tmp_path / "out").exists()
    found = ResultsPlace(CUSTOM, str(blocked)).problems(tmp_path / "out", sources)
    assert set(found) == set(sources) and all(str(blocked) in why for why in found.values())
    assert not (tmp_path / "out").exists()


def test_the_folder_offered_after_a_fetch() -> None:
    a, b = str(Path("C:/out/a")), str(Path("C:/out/b"))
    assert results.open_folder([a], nested=True) == Path("C:/out")
    assert results.open_folder([a], nested=False) == Path("C:/out/a")
    assert results.open_folder([a, b], nested=False) == Path("C:/out")
    assert results.open_folder([a, a], nested=False) == Path("C:/out/a")
    assert results.open_folder([], nested=True) == Path.home()


def test_an_account_production_takes_the_chosen_folder(tmp_path) -> None:
    class Row:
        uuid, title, status, status_string, created = "A1", "Talk: one", 3, "Done", ""

    entries: list[HistoryEntry] = []
    merge_remote(entries, [Row()], tmp_path, ResultsPlace(CUSTOM, str(tmp_path / "chosen")))
    assert entries[0].out_dir == str(tmp_path / "chosen")
    plain: list[HistoryEntry] = []
    merge_remote(plain, [Row()], tmp_path)
    assert plain[0].out_dir == str(tmp_path / "Talk one")
