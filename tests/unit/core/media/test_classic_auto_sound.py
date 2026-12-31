"""Classic auto-load is an explicit gate around existing remembered sound."""

from quill.apps.player_sound import PlayerSoundMixin
from quill.core.media.sound_memory import SoundSetup


class Host(PlayerSoundMixin):
    _classic_active = True
    _classic_start_requested = False
    _whole_book = False
    _book_key = "/music/old.mp3"
    _book_path = "/music/new.mp3"
    _effects_panel = object()

    def __init__(self):
        self.applied = []
        self.messages = []
        self._sound_loaded_key = None
        self._sound_usual = None

    def _sound_memory(self):
        return self

    def remembered(self, scopes):
        return (*scopes[0], SoundSetup(preset="rock"))

    def _show_setup(self, setup):
        self.applied.append(setup)

    def _current_setup(self):
        return SoundSetup()

    def _apply_sound(self):
        pass

    def _say(self, _kind, text):
        self.messages.append(text)

    def _announce(self, text):
        self.messages.append(text)


def test_classic_opt_in_and_normal_mode_unchanged(monkeypatch):
    import quill.apps.player_transport as prefs

    monkeypatch.setattr(prefs, "deck_pref", lambda _key: "")
    monkeypatch.setattr(prefs, "save_deck_pref", lambda *_args: None)
    host = Host()
    assert not host._sound_auto_allowed()
    host._sound_item_changed()
    assert host.applied == []
    assert host._sound_scopes()[0][1].endswith("new.mp3")
    host._classic_toggle_auto_presets()
    assert host._sound_auto_allowed()
    assert host.applied[-1].preset == "rock"
    host._classic_toggle_auto_presets()
    assert not host._sound_auto_allowed()
    assert host.applied[-1].preset == "rock"  # toggle itself does not change audio
    host._sound_item_changed()
    assert host.applied[-1].preset == "flat"  # next item without auto uses usual
    host._classic_active = False
    assert host._sound_auto_allowed()
    assert host._sound_scopes()[0][1].endswith("old.mp3")
