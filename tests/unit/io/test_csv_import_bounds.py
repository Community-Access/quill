"""Import / Convert of a CSV: predictable bounds and a handled error (#2857)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.io import office_text
from quill.io.docconvert import DocConvertError, _Deps, convert_born_digital
from quill.io.office_sheets import MAX_COLS, MAX_ROWS


def _no_markitdown(path: Path) -> str:
    raise ImportError("markitdown cannot import here")


def _convert(path: Path):
    return convert_born_digital(path, deps=_Deps(markitdown=_no_markitdown))


def test_small_csv_imports_as_a_table(tmp_path: Path) -> None:
    path = tmp_path / "small.csv"
    path.write_text("name,count\napples,3\n", encoding="utf-8")
    outcome = _convert(path)
    assert outcome.text.splitlines()[0] == "| name | count |"
    assert "| apples | 3 |" in outcome.text
    assert outcome.warnings == ()


def test_rows_past_the_cap_are_cut_with_a_note(tmp_path: Path) -> None:
    path = tmp_path / "long.csv"
    path.write_text("".join(f"r{i},x\n" for i in range(MAX_ROWS + 50)), encoding="utf-8")
    outcome = _convert(path)
    assert outcome.text.count("\n") == MAX_ROWS + 1  # rows plus the header rule
    assert f"r{MAX_ROWS - 1} " in outcome.text
    assert f"r{MAX_ROWS} " not in outcome.text
    assert any("only that much of it was read" in note for note in outcome.warnings)


def test_exactly_the_cap_is_not_reported_as_cut(tmp_path: Path) -> None:
    path = tmp_path / "exact.csv"
    path.write_text("".join(f"r{i}\n" for i in range(MAX_ROWS)), encoding="utf-8")
    assert _convert(path).warnings == ()


def test_columns_past_the_cap_are_cut_with_a_note(tmp_path: Path) -> None:
    path = tmp_path / "wide.csv"
    path.write_text(",".join(f"c{i}" for i in range(MAX_COLS + 5)) + "\n", encoding="utf-8")
    outcome = _convert(path)
    assert f"c{MAX_COLS - 1} " in outcome.text
    assert f"c{MAX_COLS} " not in outcome.text
    assert outcome.warnings


def test_oversized_field_is_a_sentence_not_a_raw_csv_error(tmp_path: Path) -> None:
    path = tmp_path / "blob.csv"
    path.write_text('id,blob\n1,"' + "x" * 200_000 + '"\n', encoding="utf-8")
    with pytest.raises(DocConvertError) as caught:
        _convert(path)
    message = str(caught.value)
    assert "blob.csv could not be read as CSV" in message
    assert "try once more" in message


def test_file_over_the_size_bound_is_refused_before_any_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(office_text, "MAX_CSV_BYTES", 100)
    path = tmp_path / "big.csv"
    path.write_text("a,b\n" * 100, encoding="utf-8")
    called: list[Path] = []

    def markitdown(found: Path) -> str:
        called.append(found)
        return "| a | b |\n"

    with pytest.raises(DocConvertError, match="big.csv is larger than"):
        convert_born_digital(path, deps=_Deps(markitdown=markitdown))
    assert called == []


def test_read_markup_text_keeps_its_string_contract(tmp_path: Path) -> None:
    path = tmp_path / "plain.csv"
    path.write_text("a,b\n", encoding="utf-8")
    assert office_text.read_markup_text(path) == "| a | b |\n| --- | --- |\n"
