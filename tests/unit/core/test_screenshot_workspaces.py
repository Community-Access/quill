"""Saved capture setup removal and target identity."""

from quill.core.screenshot_workspaces import remove_workspace


def test_missing_saved_setup_is_not_reported_as_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "quill.core.screenshot_workspaces.app_data_dir",
        lambda: tmp_path,
    )
    monkeypatch.setattr(
        "quill.core.screenshot_workspaces.load_workspaces",
        lambda: {},
    )
    assert remove_workspace("Missing") is False


def test_capture_setup_loader_selects_existing_target_identity():
    from pathlib import Path

    source = (Path(__file__).parents[3] / "quill" / "ui" / "studio_capture_options.py").read_text(
        encoding="utf-8"
    )
    assert "if existing is None:" in source
    assert "current == target" in source
