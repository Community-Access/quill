"""Cast and Radio share files but keep independent preferences."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import app_features, app_sounds_store, family_preferences, paths, storage
from quill.core.file_lock import guarded_write
from quill.ui import app_sounds, family_sharing


def _save(root, store, app):
    if store == "features":
        app_features.save_app_features(root, app_features.AppFeatureSettings(app, {"tools"}))
    elif store == "sounds":
        app_sounds_store.save(root, app, app_sounds_store.AppSoundChoice("headphones"))
    else:
        family_preferences.set_sharing(root, app, True, SimpleNamespace(action_feedback="both"))


def _path(root, store):
    return (
        root
        / {
            "features": "app_area_features.json",
            "sounds": app_sounds_store.FILE_NAME,
            "shared": "family_preferences.json",
        }[store]
    )


@pytest.mark.parametrize("store", ["features", "sounds", "shared"])
def test_contention_does_not_write_unlocked_then_retry_keeps_both(tmp_path, store):
    path = _path(tmp_path, store)
    with guarded_write(path, require_lock=True):
        with pytest.raises(TimeoutError):
            _save(tmp_path, store, "cast")
        assert not path.exists()
    _save(tmp_path, store, "radio")
    _save(tmp_path, store, "cast")
    contents = json.loads(path.read_text(encoding="utf-8"))
    assert set(contents.get("apps", contents)) == {"radio", "cast"}


@pytest.mark.parametrize("store", ["features", "sounds", "shared"])
def test_transient_read_error_cannot_reset_another_app(tmp_path, monkeypatch, store):
    path = _path(tmp_path, store)
    _save(tmp_path, store, "radio")
    original = path.read_bytes()
    read = Path.read_text

    def locked(self, *args, **kwargs):
        if self == path:
            raise PermissionError("busy")
        return read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locked)
    with pytest.raises(storage.StoreUnreadableError):
        _save(tmp_path, store, "cast")
    assert path.read_bytes() == original


@pytest.mark.parametrize("store", ["features", "sounds", "shared"])
def test_unknown_settings_survive_a_save(tmp_path, store):
    path = _path(tmp_path, store)
    _save(tmp_path, store, "radio")
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["future"] = {"keep": True}
    if store == "shared":
        raw["values"]["future"] = "unknown"
    else:
        raw.get("apps", raw)["radio"]["future"] = "unknown"
    path.write_text(json.dumps(raw), encoding="utf-8")
    _save(tmp_path, store, "cast")
    _save(tmp_path, store, "radio")
    new = json.loads(path.read_text(encoding="utf-8"))
    assert new["future"] == {"keep": True}
    values = new["values"] if store == "shared" else new.get("apps", new)["radio"]
    assert values["future"] == "unknown"


@pytest.mark.parametrize("store", ["features", "sounds", "shared"])
def test_wrong_shape_preserved_at_original_location(tmp_path, store):
    path = _path(tmp_path, store)
    original = b'["other settings"]'
    path.write_bytes(original)
    with pytest.raises(storage.StoreUnreadableError):
        _save(tmp_path, store, "cast")
    assert path.read_bytes() == original


def test_audio_defaults_only_replace_damage_after_an_exact_copy(tmp_path):
    path = _path(tmp_path, "sounds")
    path.write_bytes(b"{unfinished")
    _save(tmp_path, "sounds", "cast")
    backups = list(tmp_path.glob("app_sounds.damaged-*.json"))
    assert len(backups) == 1 and backups[0].read_bytes() == b"{unfinished"
    path.write_bytes(b"{new damage")
    with pytest.raises(storage.StoreUnreadableError):
        _save(tmp_path, "sounds", "radio")
    assert path.read_bytes() == b"{new damage"


def test_radio_toggle_refuses_failed_save_without_confirming_sound_change(monkeypatch, tmp_path):
    from quill.ui import companion_cues

    host = SimpleNamespace(_app_sounds_id="radio", _announce=Mock())
    monkeypatch.setattr(app_sounds, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(app_sounds, "apply", Mock())
    monkeypatch.setattr(companion_cues, "post_cue", Mock())
    monkeypatch.setattr(storage, "write_json_atomic", Mock(side_effect=PermissionError()))
    app_sounds.toggle(host)
    host._announce.assert_called_once()
    assert "could not" in host._announce.call_args.args[0].lower()
    app_sounds.apply.assert_not_called()
    companion_cues.post_cue.assert_not_called()


def test_radio_preferences_reports_a_failed_join(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    host = SimpleNamespace(_announce=Mock())
    history = SimpleNamespace(share_family_prefs=True, action_feedback="both")
    path = _path(tmp_path, "shared")
    path.write_bytes(b'{"apps":[]}')
    family_sharing.after_preferences(host, "radio", history, {"share_family_prefs": True})
    assert "could not" in host._announce.call_args.args[0].lower()
    assert path.read_bytes() == b'{"apps":[]}'


@pytest.mark.parametrize("app", ["radio", "cast"])
@pytest.mark.parametrize("fail", [False, True])
def test_customize_features_uses_a_draft_until_saved(tmp_path, monkeypatch, app, fail):
    from quill.apps.podcasts_view_menu import CastViewMenuMixin
    from quill.ui import app_features_dialog

    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)

    def dialog(_frame, *, settings, **kwargs):
        settings.disabled.add("custom-area")
        return SimpleNamespace(show=lambda: True)

    monkeypatch.setattr(app_features_dialog, "AppFeaturesDialog", dialog)
    existing = app_features.AppFeatureSettings(app, {"earlier-area"})
    host = SimpleNamespace(
        frame=Mock(),
        _app_features=existing,
        _announce=Mock(),
        _cast_app_features=lambda: existing,
        _build_menu_bar=Mock(),
        _rebuild_places=Mock(),
        _visible_places=lambda: [],
        _current_place="inbox",
    )
    if fail:
        monkeypatch.setattr(storage, "write_json_atomic", Mock(side_effect=PermissionError()))
    if app == "radio":
        from quill.apps.radio import RadioAppFrame

        RadioAppFrame._open_app_features(host)
    else:
        CastViewMenuMixin._open_cast_app_features(host)
    if fail:
        assert host._app_features.disabled == {"earlier-area"}
        assert "could not" in host._announce.call_args.args[0].lower()
        host._build_menu_bar.assert_not_called()
    else:
        assert host._app_features.disabled == {"earlier-area", "custom-area"}
        assert app_features.load_app_features(tmp_path, app) == host._app_features


@pytest.mark.parametrize("store", ["features", "sounds", "shared"])
def test_simultaneous_app_saves_start_from_the_last_committed_record(tmp_path, monkeypatch, store):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    original = storage.write_json_atomic
    entered, proceed, second_started = Event(), Event(), Event()

    def pause_first(path, data):
        if not entered.is_set():
            entered.set()
            assert proceed.wait(5)
        original(path, data)

    def second():
        second_started.set()
        _save(tmp_path, store, "radio")

    monkeypatch.setattr(storage, "write_json_atomic", pause_first)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(_save, tmp_path, store, "cast")
        try:
            assert entered.wait(5)
            b = pool.submit(second)
            assert second_started.wait(5)
        finally:
            proceed.set()
        a.result()
        b.result()
    raw = json.loads(_path(tmp_path, store).read_text(encoding="utf-8"))
    assert set(raw.get("apps", raw)) == {"cast", "radio"}


def test_explicit_leave_does_not_treat_an_unreadable_membership_as_already_off(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    host = SimpleNamespace(_announce=Mock())
    history = SimpleNamespace(share_family_prefs=False)
    path = _path(tmp_path, "shared")
    path.write_bytes(b'{"apps":')
    family_sharing.after_preferences(host, "radio", history, {"share_family_prefs": False})
    assert "could not" in host._announce.call_args.args[0].lower()
    assert path.read_bytes() == b'{"apps":'
