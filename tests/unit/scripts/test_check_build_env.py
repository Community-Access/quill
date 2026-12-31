"""The build-environment preflight for the shared QuillVille Runtime.

``quillville-runtime.spec`` builds with ``collect_all("quill")``, so PyInstaller
bundles whatever is importable in the builder's virtualenv. Two silent failures
came from that -- wxPython drifting below the ``==4.3.1`` pin in ``[ui]``, and
``vosk``/``soundfile``/``hf_xet`` going missing so the runtime shipped without
offline dictation. Both builds exited 0. These cover the check that now runs
before the build so a drift fails loudly instead.
"""

from __future__ import annotations

import re
import subprocess
import tomllib
from pathlib import Path

import pytest

from scripts import check_build_env
from scripts.check_build_env import (
    URLLIB3_FORK_CHAIN,
    _expand,
    check,
    is_urllib3_fork,
    quill_source_problem,
    urllib3_fork_problem,
)

_PYPROJECT = Path("pyproject.toml")
_BUILD_RUNTIME = Path("standalone/runtime/build_runtime.ps1")
_RUNTIME_SPEC = Path("standalone/runtime/quillville-runtime.spec")


@pytest.fixture(autouse=True)
def _genuine_urllib3(monkeypatch: pytest.MonkeyPatch) -> None:
    """The check() tests are about pyproject, not about this machine's urllib3."""
    monkeypatch.setattr(check_build_env, "urllib3_fork_problem", lambda python=None: None)


def _optional() -> dict[str, list[str]]:
    return tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))["project"]["optional-dependencies"]


def test_runtime_group_exists_and_only_names_real_extras() -> None:
    """A typo here would silently check nothing."""
    optional = _optional()
    assert "runtime" in optional, "pyproject has no [runtime] group"
    for spec in optional["runtime"]:
        extra = spec.split("[", 1)[1].rstrip("]")
        assert extra in optional, f"[runtime] references unknown extra: {extra}"


def test_expand_follows_extra_references() -> None:
    optional = {
        "runtime": ["quill[ui]", "quill[audio]"],
        "ui": ["wxPython==4.3.1"],
        "audio": ["sound_lib>=0.83"],
    }
    names = sorted(r.name for r in _expand("runtime", optional, set()))
    assert names == ["sound_lib", "wxPython"]


def test_expand_survives_a_reference_cycle() -> None:
    """A self-referential group must not hang the build."""
    optional = {"a": ["quill[b]"], "b": ["quill[a]", "certifi>=2026.1.1"]}
    names = [r.name for r in _expand("a", optional, set())]
    assert names == ["certifi"]


def test_a_missing_package_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("scripts.check_build_env._installed", lambda python: {})
    problems = check(["runtime"], None)
    assert problems, "an empty environment must not pass"
    assert any("MISSING" in p for p in problems)


def test_a_version_below_the_pin_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """The exact drift that shipped wxWidgets 3.2.9 instead of 3.3.3."""
    from scripts.check_build_env import _installed

    drifted = {**_installed(None), "wxpython": "4.2.5"}
    monkeypatch.setattr("scripts.check_build_env._installed", lambda python: drifted)
    problems = check(["runtime"], None)
    assert any("wxPython" in p and "4.2.5" in p for p in problems), problems


def test_a_satisfied_environment_reports_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    optional = _optional()
    requirements = _expand("runtime", optional, set())
    satisfying = {}
    for requirement in requirements:
        # ~= too: PyWinRT runtime and projection constraints use compatible-release pins.
        pinned = [s for s in requirement.specifier if s.operator in ("==", ">=", "~=")]
        version = pinned[0].version if pinned else "99.0.0"
        satisfying[requirement.name.lower().replace("_", "-")] = version
    monkeypatch.setattr("scripts.check_build_env._installed", lambda python: satisfying)
    assert check(["runtime"], None) == []


def test_the_copilot_sdk_1x_beside_2x_fails_the_build(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both install the same top-level ``copilot`` package, so a build bundles a mix.

    That is why the committed runtime inventory still names github-copilot-sdk:
    the requirement check asked only for what was needed and never for what
    should be gone.
    """
    optional = _optional()
    satisfying = {}
    for requirement in _expand("runtime", optional, set()):
        pinned = [s for s in requirement.specifier if s.operator in ("==", ">=", "~=")]
        satisfying[requirement.name.lower().replace("_", "-")] = (
            pinned[0].version if pinned else "99.0.0"
        )
    assert satisfying.get("microsoft-copilot-sdk") == "2.0.1"
    legacy = {**satisfying, "github-copilot-sdk": "1.0.28"}
    monkeypatch.setattr("scripts.check_build_env._installed", lambda python: legacy)
    problems = check(["runtime"], None)
    assert problems == [
        "github-copilot-sdk: installed 1.0.28, must be removed (the Copilot SDK 1.x, "
        "superseded by microsoft-copilot-sdk 2.0.1; both install the same 'copilot' package)"
    ]


def test_an_unknown_group_is_an_error() -> None:
    with pytest.raises(SystemExit, match="No such dependency group"):
        check(["not-a-real-group"], None)


def test_the_runtime_build_runs_the_check() -> None:
    """The preflight is worthless if the build does not call it."""
    script = _BUILD_RUNTIME.read_text(encoding="utf-8")
    assert "check_build_env.py" in script, "build_runtime.ps1 does not run the preflight"
    assert "--groups runtime" in script, "the preflight is not checking the runtime group"


def _fake_clone(root: Path) -> Path:
    package = root / "quill"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    return root


def test_a_clone_whose_quill_is_imported_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _fake_clone(tmp_path / "clone")
    monkeypatch.setenv("PYTHONPATH", str(clone))
    assert quill_source_problem(clone, None) is None


def test_another_clones_quill_fails_the_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The 2026-12-14 Cast demo build: the worktree was built, the editable
    # install's clone was packaged.
    built = _fake_clone(tmp_path / "built")
    other = _fake_clone(tmp_path / "other")
    monkeypatch.setenv("PYTHONPATH", str(other))
    problem = quill_source_problem(built, None)
    assert problem is not None
    assert "not the clone being built" in problem


def test_the_check_ignores_the_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # `python -c` puts the working directory first on sys.path; a check run from
    # the clone's root must not pass merely by finding ./quill there.
    built = _fake_clone(tmp_path / "built")
    other = _fake_clone(tmp_path / "other")
    monkeypatch.setenv("PYTHONPATH", str(other))
    monkeypatch.chdir(built)
    assert quill_source_problem(built, None) is not None


# -- the caldav -> niquests -> urllib3-future chain (2026-12-23) ---------------
# Quill Weather's signed build failed the runtime inventory gate on jh2 and qh3,
# swept from a build machine with caldav installed. Excluding them is right only
# while the frozen urllib3 is the real one: urllib3-future's .pth overwrites it,
# and the fork cannot reach an HTTP/2 server without jh2.


def _spec_excludes() -> set[str]:
    text = _RUNTIME_SPEC.read_text(encoding="utf-8")
    block = text.split("excludes=[", 1)[1].split("\n    ],", 1)[0]
    return set(re.findall(r'^\s*"([^"]+)",', block, re.M))


def test_the_runtime_spec_excludes_the_whole_undeclared_chain() -> None:
    missing = set(URLLIB3_FORK_CHAIN) - _spec_excludes()
    assert not missing, f"quillville-runtime.spec no longer excludes {sorted(missing)}"


def test_the_chain_is_not_declared_or_imported_by_quill() -> None:
    """If something starts needing one of these, declare it and drop the exclude."""
    pyproject = _PYPROJECT.read_text(encoding="utf-8").lower()
    for name in URLLIB3_FORK_CHAIN:
        assert f'"{name.replace("_", "-")}' not in pyproject, name
    # git grep, not a Python walk of quill/: the walk takes over a minute here.
    pattern = rf"^\s*(import|from)\s+({'|'.join(URLLIB3_FORK_CHAIN)})\b"
    found = subprocess.run(
        ["git", "grep", "-n", "-E", pattern, "--", "quill/*.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert found.returncode == 1, found.stdout or found.stderr


def test_the_spec_refuses_a_forked_urllib3_before_it_collects_anything() -> None:
    text = _RUNTIME_SPEC.read_text(encoding="utf-8")
    collect = text.index('quill_datas, quill_binaries, quill_hidden = collect_all("quill"')
    guard = text.index("urllib3_fork_problem()")
    assert guard < collect
    assert "raise SystemExit" in text[guard:collect]


def test_urllib3_future_overwriting_urllib3_is_recognised(tmp_path: Path) -> None:
    real = tmp_path / "real" / "urllib3"
    (real / "contrib").mkdir(parents=True)
    (real / "__init__.py").write_text("", encoding="utf-8")
    assert not is_urllib3_fork(real)
    synced = tmp_path / "synced" / "urllib3"
    synced.mkdir(parents=True)
    (synced / ".u3f_sync").write_text("__version__ = '2.25.911'", encoding="utf-8")
    assert is_urllib3_fork(synced)
    hface = tmp_path / "hface" / "urllib3"
    (hface / "contrib" / "hface").mkdir(parents=True)
    assert is_urllib3_fork(hface)


def test_a_forked_urllib3_fails_the_preflight_with_the_fix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import importlib.util

    fake = tmp_path / "urllib3"
    fake.mkdir()
    (fake / "__init__.py").write_text("", encoding="utf-8")
    (fake / ".u3f_sync").write_text("", encoding="utf-8")
    real_find_spec = importlib.util.find_spec

    def find_spec(name, *args, **kwargs):
        if name == "urllib3":
            return importlib.util.spec_from_file_location("urllib3", fake / "__init__.py")
        return real_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    problem = urllib3_fork_problem()
    assert problem is not None
    assert "urllib3-future" in problem and "URLLIB3_NO_OVERRIDE=1" in problem
    assert "uninstall" not in problem
    (fake / ".u3f_sync").unlink()
    assert urllib3_fork_problem() is None


def test_wx_pin_matches_requirements_lock_and_installed_runtime() -> None:
    """Catch a release with an unintended wx version or inconsistent pin."""
    from packaging.requirements import Requirement

    wx_pin = next(Requirement(spec) for spec in _optional()["ui"] if spec.startswith("wxPython"))
    expected = next(iter(wx_pin.specifier))
    assert expected.operator == "=="
    requirement = next(
        Requirement(line)
        for line in Path("requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.startswith("wxPython")
    )
    assert requirement.specifier == wx_pin.specifier
    lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
    locked = next(package for package in lock["package"] if package["name"] == "wxpython")
    assert locked["version"] == expected.version
    # Keep the lock for every supported 64-bit desktop platform on 3.14.
    wheels = [wheel["url"] for wheel in locked["wheels"]]
    for suffix in (
        "win_amd64.whl",
        "win_arm64.whl",
        "macosx_10_15_x86_64.whl",
        "macosx_11_0_arm64.whl",
    ):
        assert any("cp314-cp314-" in wheel and wheel.endswith(suffix) for wheel in wheels), suffix
    wx = pytest.importorskip("wx")
    assert wx.__version__ == expected.version
    if expected.version == "4.4.0":
        assert "wxWidgets 3.4.0" in wx.version()
    assert hasattr(wx.Window, "SetAccessibleName")
