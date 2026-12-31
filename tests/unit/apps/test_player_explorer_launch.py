"""The real Player entry point retains launch safety on every dispatch route."""

from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("primary", [True, False])
def test_main_orders_startup_and_preserves_explorer_request(monkeypatch, tmp_path, primary):
    import sys

    from quill.apps import player
    from quill.core import components, data_location, ipc, paths
    from quill.core.media import player_explorer
    from quill.platform.windows import dpi_awareness
    from quill.stability import logging_config, safe_mode

    calls = []
    targets = [str(tmp_path / "first.mp3"), str(tmp_path / "second.flac")]
    request = player_explorer.Request("queue", tuple(targets))
    monkeypatch.setattr(sys, "argv", ["Player", player_explorer.FLAG, "queue", "--", *targets])
    monkeypatch.setenv("QUILL_SAFE_MODE", "0")
    monkeypatch.setattr(data_location, "apply_pending_at_launch", lambda: calls.append("data"))
    original_safe = safe_mode.should_enable_safe_mode

    def enable_safe(argv, env):
        calls.append("safe")
        return original_safe(argv, env)

    monkeypatch.setattr(safe_mode, "should_enable_safe_mode", enable_safe)

    def claim(**_kwargs):
        calls.append("claim")
        return primary

    monkeypatch.setattr(ipc, "try_claim_primary_instance", claim)

    def enqueue(path, **kwargs):
        assert player_explorer.decode(path) == request
        assert kwargs == {"action": player_explorer.IPC_ACTION, "slot": "player"}
        calls.append("enqueue")

    monkeypatch.setattr(ipc, "enqueue_open_request", enqueue)
    monkeypatch.setattr(ipc, "release_primary_instance", lambda **_kw: calls.append("release"))
    monkeypatch.setattr(components, "register_running_app", lambda *_a: calls.append("register"))
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)

    def logging(_path):
        calls.append("logging")
        return SimpleNamespace(stop=lambda: calls.append("stop"))

    monkeypatch.setattr(logging_config, "configure_logging", logging)
    monkeypatch.setattr(dpi_awareness, "enable_dpi_awareness", lambda: calls.append("dpi"))

    def app_factory():
        calls.append("app")
        return SimpleNamespace(MainLoop=lambda: calls.append("loop"))

    monkeypatch.setattr(player.wx, "App", app_factory)

    def frame_factory(**kwargs):
        assert kwargs == {"safe_mode": False, "initial_paths": [], "explorer_request": request}
        calls.append("frame")
        return SimpleNamespace(
            frame=SimpleNamespace(
                Show=lambda: calls.append("show"), Raise=lambda: calls.append("raise")
            ),
            _focus_initial_control=lambda: calls.append("focus"),
        )

    monkeypatch.setattr(player, "QuillMediaPlayerFrame", frame_factory)
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch)
    assert player.main() == 0
    if primary:
        assert calls == [
            "data",
            "safe",
            "claim",
            "register",
            "logging",
            "dpi",
            "app",
            "frame",
            "show",
            "raise",
            "focus",
            "loop",
            "release",
            "stop",
        ]
    else:
        assert calls == ["data", "safe", "claim", "enqueue"]


def test_bad_explicit_verb_does_not_claim_instance(monkeypatch):
    import sys

    from quill.apps import player
    from quill.core import data_location, ipc

    monkeypatch.setattr(sys, "argv", ["Player", "--player-explorer", "bogus", "--", "file.mp3"])
    calls = []
    monkeypatch.setattr(data_location, "apply_pending_at_launch", lambda: calls.append("data"))
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda **_kw: pytest.fail("claim"))
    assert player.main() == 2
    assert calls == ["data"]
