"""#2643: the feature loader never saves over a ``features.json`` it could not read.

``FeatureManager.load`` used the lenient ``read_json``: a file held for a moment
by a backup agent, or a damaged one, loaded as the defaults and the next
``save()`` replaced the user's profile with them. ``"false"`` in the file also
read as True, and a profile import that could not open its file said the file
was not a profile.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import paths, storage
from quill.core.feature_store import (
    FeatureProfileReadError,
    FeatureStoreUnavailableError,
    profile_import_failure,
)
from quill.core.features import (
    PROFILE_ESSENTIAL,
    PROFILE_FULL_QUILL,
    FeatureManager,
    features_path,
    import_feature_profile_file,
)


@pytest.fixture(autouse=True)
def feature_data_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    data_dir = fake_home / "quill-data"
    monkeypatch.setattr(paths, "_DEV_BUILD", True)
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.setenv("QUILL_DATA_DIR", str(data_dir))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("QUILL_PORTABLE_ROOT", raising=False)
    return data_dir


def _locked_read(target: Path | None):  # noqa: ANN202 - a Path.read_text stand-in
    real_read_text = Path.read_text

    def _read(self: Path, *args: object, **kwargs: object) -> str:
        if target is None or self == target:
            raise PermissionError(13, "The process cannot access the file")
        return real_read_text(self, *args, **kwargs)  # type: ignore[arg-type]

    return _read


def test_locked_features_file_loads_defaults_and_refuses_to_save(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    FeatureManager(active_profile_id=PROFILE_FULL_QUILL).save()
    original = features_path().read_text(encoding="utf-8")

    with monkeypatch.context() as patch:
        patch.setattr(storage.Path, "read_text", _locked_read(features_path()))
        manager = FeatureManager.load()

    assert manager.active_profile_id == PROFILE_ESSENTIAL
    with pytest.raises(FeatureStoreUnavailableError) as raised:
        manager.save()
    assert isinstance(raised.value, OSError)
    assert raised.value.code == "QUILL-CORE-FEATURES-STORE-UNAVAILABLE"
    assert features_path().read_text(encoding="utf-8") == original


def test_damaged_features_file_is_kept_aside_and_defaults_can_save() -> None:
    path = features_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    damaged = '{"active_profile_id": "' + PROFILE_FULL_QUILL + '", '
    path.write_text(damaged, encoding="utf-8")

    manager = FeatureManager.load()
    manager.save()

    assert path.with_name("features.json.bad-1").read_text(encoding="utf-8") == damaged
    assert json.loads(path.read_text(encoding="utf-8"))["active_profile_id"] == PROFILE_ESSENTIAL


def test_a_readable_file_still_loads_and_saves() -> None:
    FeatureManager(active_profile_id=PROFILE_FULL_QUILL).save()

    manager = FeatureManager.load()
    manager.save()

    assert manager.active_profile_id == PROFILE_FULL_QUILL


@pytest.mark.parametrize(
    ("stored", "expected"),
    [("false", False), ("False", False), ("true", True), (False, False), (0, False), ("x", True)],
)
def test_show_quiet_features_string_false_is_false(stored: object, expected: bool) -> None:
    path = features_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"show_quiet_features": stored}), encoding="utf-8")

    assert FeatureManager.load().show_quiet_features is expected

    target = FeatureManager()
    target.import_profile_data({"schema_version": 1, "show_quiet_features": stored})
    assert target.show_quiet_features is expected


def test_profile_import_io_failure_says_so(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "locked.qpf"
    path.write_text("{}", encoding="utf-8")

    with monkeypatch.context() as patch:
        patch.setattr(storage.Path, "read_text", _locked_read(path))
        with pytest.raises(FeatureProfileReadError) as raised:
            import_feature_profile_file(FeatureManager(), path)

    assert isinstance(raised.value, OSError)
    assert profile_import_failure(raised.value, path.name) == (
        "Could not open locked.qpf: the file could not be read. "
        "Check that it is not open in another program, then try again."
    )


def test_profile_import_format_failure_keeps_its_wording(tmp_path: Path) -> None:
    garbage = tmp_path / "garbage.qpf"
    garbage.write_text("not a profile", encoding="utf-8")

    with pytest.raises(ValueError) as bad:
        import_feature_profile_file(FeatureManager(), garbage)

    assert profile_import_failure(bad.value, garbage.name) == (
        "Could not read a feature profile from garbage.qpf"
    )
