"""Guard the CI retry allowlist (tests/flaky_allowlist.txt).

The retry is a convenience for a few reviewed timing races. It must not become
a place for tests to hide, so the list is capped, every entry carries a reason,
and an entry that names a test that no longer exists is a failure rather than
dead weight.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.flaky_retry import ALLOWLIST_PATH, MAX_ENTRIES, load_entries, matches

ROOT = Path(__file__).resolve().parents[2]
_DEF = re.compile(r"^\s*(?:async\s+)?def (test_\w+)\s*\(", re.MULTILINE)


def test_the_allowlist_stays_short() -> None:
    assert len(load_entries()) <= MAX_ENTRIES


def test_every_entry_has_a_reason() -> None:
    bare = [e.node_id for e in load_entries() if len(e.reason) < 10]
    assert not bare, f"entries with no reason comment: {bare}"


def test_every_entry_is_well_formed_and_unique() -> None:
    entries = load_entries()
    assert len({e.node_id for e in entries}) == len(entries)
    for entry in entries:
        assert re.fullmatch(r"tests/[\w/.]+\.py::test_\w+", entry.node_id), entry


def test_every_entry_names_a_test_that_exists() -> None:
    missing = []
    for entry in load_entries():
        path, _, name = entry.node_id.partition("::")
        source = ROOT / path
        if not source.is_file() or name not in _DEF.findall(source.read_text(encoding="utf-8")):
            missing.append(entry.node_id)
    assert not missing, f"allowlist names tests that no longer exist: {missing}"


def test_the_matcher_covers_parametrized_variants_only() -> None:
    assert matches("tests/a.py::test_x", "tests/a.py::test_x")
    assert matches("tests/a.py::test_x[1]", "tests/a.py::test_x")
    assert not matches("tests/a.py::test_xy", "tests/a.py::test_x")


def test_the_retry_plugin_is_installed() -> None:
    assert importlib.util.find_spec("pytest_rerunfailures") is not None, (
        "install the dev extra: pip install -e .[dev] (pytest-rerunfailures)"
    )


def test_only_listed_tests_are_retried(tmp_path: Path) -> None:
    """End to end in a scratch suite: a listed test gets one retry, a stranger none."""
    import os

    (tmp_path / "test_sample.py").write_text(
        "import pytest\n"
        "calls = {'listed': 0, 'other': 0}\n"
        "def test_listed():\n"
        "    calls['listed'] += 1\n"
        "    assert calls['listed'] > 1\n"
        "def test_other():\n"
        "    calls['other'] += 1\n"
        "    assert calls['other'] > 1\n",
        encoding="utf-8",
    )
    (tmp_path / "conftest.py").write_text(
        "import pytest\n"
        "def pytest_collection_modifyitems(items):\n"
        "    from tests.flaky_retry import matches\n"
        "    for item in items:\n"
        "        if matches(item.nodeid, 'test_sample.py::test_listed'):\n"
        "            item.add_marker(pytest.mark.flaky(reruns=1))\n",
        encoding="utf-8",
    )
    env = {k: v for k, v in os.environ.items() if k != "QUILL_TEST_SHARD"}
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "-p",
            "no:randomly",
            str(tmp_path),
            "--rootdir",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
        timeout=120,
        check=False,
    )
    out = result.stdout
    assert "1 failed" in out and "1 passed" in out and "1 rerun" in out, out
    assert "test_other" in out.split("short test summary")[-1], out
    assert ALLOWLIST_PATH.exists()
    pytest.importorskip("pytest_rerunfailures")
