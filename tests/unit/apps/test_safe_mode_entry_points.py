"""#2458: app entry points use the one Safe Mode contract.

``--safe-mode`` or ``QUILL_SAFE_MODE == "1"`` -- never the truthiness of the raw
environment string, which made ``QUILL_SAFE_MODE=0`` turn Safe Mode on.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import quill.apps as apps_pkg

_RAW = re.compile(r"bool\(\s*os\.environ\.get\(\s*[\"']QUILL_SAFE_MODE[\"']\s*\)\s*\)")
_APPS_DIR = Path(apps_pkg.__file__).parent


@pytest.mark.parametrize("name", ["converter", "inkwell", "player", "weather", "transcribe"])
def test_entry_point_uses_the_shared_safe_mode_helper(name: str) -> None:
    source = (_APPS_DIR / f"{name}.py").read_text(encoding="utf-8")
    assert "should_enable_safe_mode(sys.argv[1:], os.environ)" in source


def test_no_app_reads_the_raw_environment_string() -> None:
    offenders = [p.name for p in _APPS_DIR.glob("*.py") if _RAW.search(p.read_text("utf-8"))]
    assert offenders == []


@pytest.mark.parametrize(
    ("argv", "env", "expected"),
    [
        ([], {"QUILL_SAFE_MODE": "0"}, False),
        (["--safe-mode"], {}, True),
        ([], {"QUILL_SAFE_MODE": "1"}, True),
    ],
)
def test_helper_contract(argv, env, expected) -> None:
    from quill.stability.safe_mode import should_enable_safe_mode

    assert should_enable_safe_mode(argv, env) is expected
