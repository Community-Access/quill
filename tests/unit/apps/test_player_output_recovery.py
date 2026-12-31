"""Player output recovery does not start or seek media on its own."""

from quill.apps.player_output_recovery import OutputRecovery


class Engine:
    def __init__(self):
        self.device = ""
        self.requests = []

    def audio_device(self):
        return self.device

    def request_audio_device(self, device, done):
        self.requests.append((device, done))

    def settle(self, index=-1, *, ok=True):
        device, done = self.requests[index]
        if ok:
            self.device = device
        done(ok)


def host(policy="pause", preferred="headset"):
    engine = Engine()
    messages = []
    transport = {"playing": True, "position": 45_123, "queue": ["a", "b"], "pauses": 0}

    def pause():
        transport["playing"] = False
        transport["pauses"] += 1

    recovery = OutputRecovery(
        preferred, engine=lambda: engine, pause=pause, announce=messages.append, policy=policy
    )
    return recovery, engine, messages, transport


def test_start_requires_actual_route_settlement():
    route, engine, _messages, _transport = host()
    assert not route.may_play()
    route.observe({"headset", "speakers"})
    assert not route.may_play()
    engine.settle()
    assert route.may_play()


def test_pause_on_loss_and_explicit_retry_preserve_queue_and_position():
    route, engine, messages, transport = host()
    route.observe({"headset", "speakers"})
    engine.settle()
    route.observe({"speakers"})
    route.observe({"speakers"})
    assert transport == {"playing": False, "position": 45_123, "queue": ["a", "b"], "pauses": 1}
    assert not route.may_play()
    route.observe({"headset", "speakers"})
    assert not route.may_play()
    assert len(engine.requests) == 1
    done = []
    route.select("headset", done.append)
    assert not route.may_play()
    engine.settle()
    assert done == [True] and route.may_play()
    assert not transport["playing"]
    assert sum("Playback paused because" in message for message in messages) == 1


def test_wait_restores_only_the_route_never_plays():
    route, engine, _messages, transport = host("wait")
    route.observe({"headset"})
    engine.settle()
    route.observe({"speakers"})
    assert route.state == "waiting"
    route.observe({"headset", "speakers"})
    assert not route.may_play()
    engine.settle()
    assert route.may_play() and not transport["playing"]


def test_fallback_requires_policy_and_settlement_no_automatic_resume():
    route, engine, _messages, transport = host("fallback")
    route.observe({"headset", "speakers"})
    engine.settle()
    route.observe({"speakers"}, default_available=True)
    assert engine.requests[-1][0] == "" and not route.may_play()
    engine.settle()
    assert route.may_play() and route.preferred == "headset" and route.active == ""
    assert not transport["playing"]
    route.observe({"headset", "speakers"})
    assert len(engine.requests) == 2


def test_failed_enumeration_does_not_authorize_fallback():
    route, engine, _messages, transport = host("fallback")
    route.observe({"headset"})
    engine.settle()
    route.observe(None)
    assert not route.may_play() and not transport["playing"]
    assert len(engine.requests) == 1


def test_new_selection_supersedes_late_result_and_failure_keeps_committed_choice():
    route, engine, _messages, _transport = host()
    done = []
    route.select("first", lambda ok: done.append(("first", ok)))
    route.select("second", lambda ok: done.append(("second", ok)))
    engine.settle(0)
    assert not route.may_play() and route.preferred == "headset"
    engine.settle(1, ok=False)
    assert done == [("second", False)] and route.preferred == "headset"
    assert not route.may_play()


def test_closed_route_drops_late_completion():
    route, engine, _messages, _transport = host()
    done = []
    route.select("other", done.append)
    route.close()
    engine.settle()
    assert done == [] and not route.may_play()


def test_default_is_system_managed_and_needs_no_artificial_device_gate():
    route, _engine, _messages, _transport = host(preferred="")
    assert route.may_play()
    route.observe(None)
    assert route.may_play()


def test_stale_probe_does_not_cancel_explicit_choice():
    route, engine, _messages, transport = host()
    old = route.probe_ticket()
    route.select("other", lambda _ok: None)
    engine.settle()
    route.observe({"headset"}, ticket=old)
    assert route.preferred == "other" and route.may_play()
    assert transport["pauses"] == 1


def test_windows_default_change_announced_once_and_never_starts_playing():
    route, _engine, messages, transport = host(preferred="")
    route.observe_default("endpoint-a")
    route.observe_default("endpoint-b")
    route.observe_default("endpoint-b")
    assert transport["pauses"] == 1 and not transport["playing"]
    assert messages == ["Windows default output changed. Press Play to continue."]
    assert route.may_play()


def test_pause_failure_never_requests_fallback():
    route, engine, messages, _transport = host("fallback")
    route.observe({"headset"})
    engine.settle()

    def refuse():
        raise OSError("engine went away")

    route._pause = refuse
    route.observe({"speakers"}, default_available=True)
    assert len(engine.requests) == 1 and not route.may_play()
    assert any("Could not pause playback safely" in message for message in messages)


def test_recovery_choice_uses_current_modal_help_and_explicit_selection(monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.apps import player_output_recovery as module
    from quill.ui import dialog_contract, modal_stack
    from quill.ui.media import output_device_apps

    parent = object()
    frame = object()
    heard, saves, help_texts, dialogs, defaults = [], [], [], [], []

    class Dialog:
        def __init__(self, actual_parent, _prompt, title, choices):
            assert actual_parent is parent and title == "Audio Output Recovery"
            assert len(choices) == 3

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def SetHelpText(self, message):
            help_texts.append(message)

        def SetSelection(self, index):
            defaults.append(index)

        def ShowModal(self):
            return wx.ID_OK

        def GetSelection(self):
            return 1

    monkeypatch.setattr(wx, "SingleChoiceDialog", Dialog)
    monkeypatch.setattr(
        modal_stack, "parent_window", lambda actual: parent if actual is frame else None
    )
    monkeypatch.setattr(dialog_contract, "_install_context_help", dialogs.append)
    monkeypatch.setattr(module, "saved_policy", lambda: "pause")
    monkeypatch.setattr(output_device_apps, "save_device_pref", lambda *args: saves.append(args))
    guard = SimpleNamespace(policy="pause")
    host = SimpleNamespace(
        frame=frame, _player=SimpleNamespace(output_recovery=guard), _announce=heard.append
    )
    module.choose_policy(host)
    assert defaults == [0] and dialogs and "never starts playback" in help_texts[0]
    assert guard.policy == "wait" and saves[-1][-1] == "wait"
    assert "Wait for the selected device" in heard[-1]
