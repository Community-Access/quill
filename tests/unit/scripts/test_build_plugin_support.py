"""The plugin support zip: pinned, repeatable, and what the portable Player runs."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import pytest

from scripts import build_plugin_support as build

ROOT = Path(__file__).resolve().parents[3]


def _wheel(folder: Path, name: str, files: dict[str, str]) -> Path:
    path = folder / name
    with zipfile.ZipFile(path, "w") as target:
        for member, text in files.items():
            target.writestr(member, text)
    return path


def test_the_list_is_for_the_python_the_portable_player_carries() -> None:
    text = (ROOT / "standalone/studio/scripts/build_portable.py").read_text(encoding="utf-8")
    found = re.search(r'EMBEDDED_PYTHON_VERSION = "(\d+\.\d+)\.', text)
    assert found is not None
    packages = json.loads(build.MANIFEST.read_text(encoding="utf-8"))["packages"]
    assert [package["python"] for package in packages] == [found.group(1)]


def test_the_versions_are_the_pinned_ones() -> None:
    pins = build.pinned(("pedalboard", "av"))
    assert [pin.split("==")[0] for pin in pins] == ["pedalboard", "av"]
    note = json.loads(build.MANIFEST.read_text(encoding="utf-8"))["note"]
    assert all(pin.replace("==", " ") in note for pin in pins)


def test_the_same_wheels_give_the_same_zip(tmp_path: Path) -> None:
    one = _wheel(tmp_path, "a-1-py3-none-any.whl", {"a/__init__.py": "1", "a/b.py": "2"})
    two = _wheel(tmp_path, "b-1-py3-none-any.whl", {"b/__init__.py": "3"})
    first = build.build_zip([one, two], tmp_path / "x" / "first.zip").read_bytes()
    second = build.build_zip([two, one], tmp_path / "x" / "second.zip").read_bytes()
    assert first == second


def test_two_wheels_may_not_overwrite_each_other(tmp_path: Path) -> None:
    one = _wheel(tmp_path, "a-1-py3-none-any.whl", {"same.py": "1"})
    two = _wheel(tmp_path, "b-1-py3-none-any.whl", {"same.py": "2"})
    with pytest.raises(SystemExit, match="same.py"):
        build.build_zip([one, two], tmp_path / "out.zip")
