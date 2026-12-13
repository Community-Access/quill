from __future__ import annotations

from types import SimpleNamespace

from quill.core import family_preferences as family
from quill.ui import family_sharing


def test_radio_preferences_route_adopted_history_through_ui_save(monkeypatch, tmp_path) -> None:
    saved: list[str] = []
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    cast = SimpleNamespace(action_feedback="speech")
    family.set_sharing(tmp_path, "cast", True, cast)
    history = SimpleNamespace(share_family_prefs=True, action_feedback="sound")
    host = SimpleNamespace(
        _save_radio_history=lambda: saved.append(history.action_feedback),
        _announce=lambda _message: None,
    )

    family_sharing.after_preferences(host, "radio", history, {"share_family_prefs": True})

    assert saved == ["speech"]
    assert family.is_sharing(tmp_path, "radio")
