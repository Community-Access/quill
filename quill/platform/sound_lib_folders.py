"""Name sound_lib's DLL folders for it, so a launch skips its slow search."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any


def name_sound_lib_folders() -> None:
    """Tell sound_lib where its own DLLs are, before it goes looking.

    Left alone it finds its folder by reading the source of every function on
    the call stack, twice, which costs a launch several tenths of a second. The
    answer is always the ``lib`` folder beside its package. Anything unexpected
    leaves sound_lib to its own search.
    """
    name = "sound_lib.external.paths"
    if name in sys.modules or getattr(sys, "frozen", False):
        return
    spec = importlib.util.find_spec("sound_lib")
    for place in (spec.submodule_search_locations or ()) if spec else ():
        lib = Path(place) / "lib"
        if (lib / "x64").is_dir():
            paths = ModuleType(name)
            paths.__dict__.update(x86_path=str(lib / "x86"), x64_path=str(lib / "x64"))
            sys.modules[name] = paths
            return


def open_output() -> Any:
    """Open sound_lib's output. Raises whatever sound_lib does when it cannot."""
    name_sound_lib_folders()
    from sound_lib.output import Output  # type: ignore[import-untyped]

    return Output()
