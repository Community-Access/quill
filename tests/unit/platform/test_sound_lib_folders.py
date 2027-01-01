"""Naming sound_lib's folders for it must give exactly the folders it would find."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

pytest.importorskip("sound_lib.external.paths", exc_type=ImportError)

_ASK = "from sound_lib.external import paths as p; print(p.x86_path); print(p.x64_path)"
_NAME = "from quill.platform.sound_lib_folders import name_sound_lib_folders as n; n(); "


def _folders(code: str) -> list[str]:
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    return [os.path.normcase(os.path.realpath(line)) for line in out.stdout.splitlines()]


def test_the_named_folders_are_the_ones_sound_lib_finds() -> None:
    named = _folders(_NAME + _ASK)
    assert len(named) == 2
    assert named == _folders(_ASK)
