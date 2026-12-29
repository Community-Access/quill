"""The shared player's labels change with the audio, not with the timer."""

from types import SimpleNamespace

from quill.ui.radio.player_panel_controls import update_button, update_mute


class Button:
    label = ""
    name = ""
    enabled = True
    help = ""

    def __init__(self) -> None:
        self.events = []

    def GetLabel(self):
        return self.label

    def SetLabel(self, value):
        self.label = value
        self.events.append("label")

    def GetName(self):
        return self.name

    def SetName(self, value):
        self.name = value
        self.events.append("name")

    def IsEnabled(self):
        return self.enabled

    def Enable(self, value):
        self.enabled = value
        self.events.append("enabled")

    def GetHelpText(self):
        return self.help

    def SetHelpText(self, value):
        self.help = value
        self.events.append("help")


def test_stationary_transport_does_not_rewrite_a_control():
    button = Button()
    kwargs = dict(label="&Stop", name="Stop (Ctrl+.)", enabled=True, help_text="Ends playback.")
    update_button(button, **kwargs)
    assert button.events == ["label", "name", "help"]
    button.events.clear()
    for _ in range(10):
        update_button(button, **kwargs)
    assert button.events == []


def test_mute_has_short_current_label_in_both_hosts():
    button = Button()
    radio = SimpleNamespace(_radio_controller=SimpleNamespace(state=SimpleNamespace(muted=False)))
    cast = SimpleNamespace(_podcast_controller=SimpleNamespace(muted=True))
    update_mute(button, radio, "Silences or restores audio.")
    assert button.label == "&Mute"
    assert button.name == "Mute (Ctrl+Shift+O)"
    update_mute(button, cast, "Silences or restores audio.")
    assert button.label == "Un&mute"
    assert button.name == "Unmute (Ctrl+Shift+O)"
    button.events.clear()
    update_mute(button, cast, "Silences or restores audio.")
    assert button.events == []


def test_favorite_button_refuses_guarded_rows_but_preserves_ordinary_stations():
    from quill.core.radio.models import RadioStation
    from quill.core.radio.public_audio_session import SOURCE
    from quill.ui.radio.player_panel_controls import can_favorite

    ordinary = RadioStation("Local choice", "https://radio.example.org/live")
    followed = RadioStation(
        "Public collection row",
        "https://radio.example.org/live",
        source="Followed playlist",
        playlist_source_url="https://collection.example.org/list.m3u",
    )
    capability = RadioStation("Temporary local session", "http://127.0.0.1/stream", source=SOURCE)
    assert can_favorite(ordinary)
    assert not can_favorite(None)
    assert not can_favorite(followed)
    assert not can_favorite(capability)
