"""#4711 B11: optional AI packs -- a refusal changes nothing.

The owner's ruling: when an optional AI package is refused -- Safe Mode, an SDK
that is missing or fails to import, or an install the user did not run or that
failed -- no setting is written and the chosen engine stays exactly as it was.
These tests pin three things with fakes only (no SDK, no pip, no network):

* (a) in Safe Mode the availability probes (the Hub's engine list included)
  never look up or import an SDK, and an install is refused before it starts;
* (b) on every kind of refusal ``settings.json`` and the engine-preference file
  are byte-for-byte unchanged and the selected engine is unchanged;
* (c) probing a pack touches only the SDK modules that pack declares, and
  start-up activation only puts declared pack folders on ``sys.path``.
"""

from __future__ import annotations

import importlib
import importlib.machinery
import importlib.util
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from quill.ai_packs import all_packs
from quill.core.ai import sdk_install
from quill.core.ai.engines import build_engine_registry
from quill.core.ai.quick_switch import list_targets, preferred_harness_id, set_active

PACKS = {pack.id: pack for pack in all_packs()}
SDK_MODULES = {name for pack in PACKS.values() for name in pack.sdk_modules}
INSTALLABLE = sorted(sdk_install.PACK_INSTALLS)
# The working configuration a refusal must leave alone: Native was chosen.
WORKING_ENGINE = "native"


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """An isolated app data folder holding a real settings file and engine choice."""
    from quill.core.ai.quick_switch import save_preferred_harness_id
    from quill.core.settings import Settings, save_settings

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(sys, "argv", ["quill"])
    save_settings(Settings())
    save_preferred_harness_id(WORKING_ENGINE)
    assert (tmp_path / "settings.json").is_file()
    yield tmp_path


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        name: (root / name).read_bytes()
        for name in ("settings.json", "ai/active-harness.json")
        if (root / name).is_file()
    }


def _enter_safe_mode(monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    if source == "argument":
        monkeypatch.setattr(sys, "argv", ["quill", "--safe-mode"])
    else:
        monkeypatch.setenv("QUILL_SAFE_MODE", "1")


def _forbid_sdk_lookups(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Fail on any find_spec or import of a pack SDK; other imports pass through."""
    touched: list[str] = []
    real_find_spec = importlib.util.find_spec
    real_import = importlib.import_module

    def find_spec(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            touched.append(name)
            raise AssertionError(f"Safe Mode looked up the {name} SDK")
        return real_find_spec(name, *args, **kwargs)  # type: ignore[arg-type]

    def import_module(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            touched.append(name)
            raise AssertionError(f"Safe Mode imported the {name} SDK")
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(importlib, "import_module", import_module)
    return touched


def _no_runner(*_args: object, **_kwargs: object) -> object:
    raise AssertionError("the installer must not run")


# -- (a) Safe Mode probes import nothing ---------------------------------------


@pytest.mark.parametrize("source", ["argument", "environment"])
def test_safe_mode_engine_list_never_looks_up_an_sdk(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    _enter_safe_mode(monkeypatch, source)
    touched = _forbid_sdk_lookups(monkeypatch)

    targets = {t.harness_id: t for t in list_targets(build_engine_registry())}

    assert touched == []
    for pack_id in PACKS:
        assert targets[pack_id].available is False
        assert "Safe Mode" in (targets[pack_id].reason or "")
        # Building the transport is the one step that imports for real; a
        # refused pack never reaches it.
        assert PACKS[pack_id].capabilities() is not None
    assert touched == []


@pytest.mark.parametrize("source", ["argument", "environment"])
@pytest.mark.parametrize("pack_id", INSTALLABLE)
def test_safe_mode_refuses_an_install_before_it_starts(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, source: str, pack_id: str
) -> None:
    _enter_safe_mode(monkeypatch, source)
    before = _snapshot(data_dir)

    with pytest.raises(sdk_install.PackInstallError, match="Safe Mode"):
        sdk_install.install_pack(pack_id, runner=_no_runner)

    assert not sdk_install.ai_packs_dir().exists()
    assert _snapshot(data_dir) == before


# -- (b) every refusal leaves the configuration byte-for-byte alone -----------


def _missing_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ai_packs import copilot

    real_find_spec = importlib.util.find_spec

    def find_spec(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            return None
        return real_find_spec(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(copilot, "resolve_runtime_path", lambda: None)


def _sdk_fails_to_import(monkeypatch: pytest.MonkeyPatch) -> None:
    """The interrupted-install shape: the spec is on disk, the import breaks."""
    from quill.ai_packs import copilot

    real_find_spec = importlib.util.find_spec
    real_import = importlib.import_module

    def find_spec(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            return importlib.machinery.ModuleSpec(name, None)
        return real_find_spec(name, *args, **kwargs)  # type: ignore[arg-type]

    def import_module(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            raise ImportError(f"{name} is half installed")
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(importlib, "import_module", import_module)
    monkeypatch.setattr(copilot, "resolve_runtime_path", lambda: Path("copilot-runtime"))


REFUSALS = {
    "safe_mode_argument": lambda mp: _enter_safe_mode(mp, "argument"),
    "safe_mode_environment": lambda mp: _enter_safe_mode(mp, "environment"),
    "missing_sdk": _missing_sdk,
    "failed_import": _sdk_fails_to_import,
}


@pytest.mark.parametrize("refusal", sorted(REFUSALS))
@pytest.mark.parametrize("pack_id", sorted(PACKS))
def test_choosing_a_refused_pack_changes_nothing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, refusal: str, pack_id: str
) -> None:
    before = _snapshot(data_dir)
    REFUSALS[refusal](monkeypatch)
    registry = build_engine_registry()

    target = set_active(registry, pack_id)

    assert target.available is False
    assert _snapshot(data_dir) == before
    assert preferred_harness_id() == WORKING_ENGINE
    assert registry.resolve(preferred_harness_id()).id == WORKING_ENGINE


@pytest.mark.parametrize("pack_id", INSTALLABLE)
def test_a_failed_or_declined_install_changes_nothing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, pack_id: str
) -> None:
    # Declining is simply not running the install, which leaves the pack missing;
    # a failed install must end in the same place.
    _missing_sdk(monkeypatch)
    before = _snapshot(data_dir)

    class _Failed:
        returncode = 1
        stderr = "ERROR: no matching distribution"
        stdout = ""

    with pytest.raises(sdk_install.PackInstallError):
        sdk_install.install_pack(
            pack_id,
            runner=lambda *_a, **_k: _Failed(),
            dest_dir=data_dir / "scratch-install",
            python_executable="python",
        )
    set_active(build_engine_registry(), pack_id)

    assert _snapshot(data_dir) == before
    assert preferred_harness_id() == WORKING_ENGINE


# -- (c) loading stays inside each pack's declared capability ------------------


@pytest.mark.parametrize("pack_id", sorted(PACKS))
def test_probing_a_pack_touches_only_its_declared_sdk(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, pack_id: str
) -> None:
    from quill.ai_packs import copilot

    looked_up: list[str] = []
    real_find_spec = importlib.util.find_spec

    def find_spec(name: str, *args: object, **kwargs: object) -> object:
        if name.split(".")[0] in SDK_MODULES:
            looked_up.append(name)
            return None
        return real_find_spec(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(copilot, "resolve_runtime_path", lambda: Path("copilot-runtime"))
    pack = PACKS[pack_id]

    pack.is_available()

    assert looked_up == list(pack.sdk_modules)


def test_startup_activation_adds_only_declared_pack_folders(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", list(sys.path))
    root = sdk_install.ai_packs_dir()
    declared = root / INSTALLABLE[0]
    rogue = root / "not_a_pack"
    for folder in (declared, rogue):
        folder.mkdir(parents=True)
        (folder / "marker.py").write_text("", encoding="utf-8")

    sdk_install.activate_ai_packs()

    assert str(declared) in sys.path
    assert str(rogue) not in sys.path
