"""Media-player configuration defaults (``player.md`` Section 10).

The source of truth for every ``media_*`` setting and its default. Kept as a
plain, dependency-free mapping so it is unit-testable and can later be registered
into the searchable global settings registry (``quill/core/settings_specs.py``)
without changing these values. ``resolve`` merges a user settings mapping over the
defaults, ignoring anything that is not a known ``media_*`` key.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: Every player setting key -> its default value (see player.md Section 10.2).
MEDIA_DEFAULTS: dict[str, Any] = {
    # Playback
    "media_skip_back_seconds": 15,
    "media_skip_forward_seconds": 30,
    "media_default_speed": 1.0,
    "media_remember_speed_per_book": True,
    "media_smart_rewind": True,
    "media_resume_last_on_launch": False,
    "media_stop_at_end_of_chapter": False,
    "media_bookmark_on_pause": False,
    # Winamp's Shift+V: how long it fades out before stopping, and whether
    # plain V fades too (quill/apps/player_winamp_switches.py).
    "media_stop_fade_seconds": 2.0,
    "media_fade_on_stop": False,
    # Preferences > Winamp Keys: each key QUILL Player answers differently,
    # set to Winamp's way. All off: the Player's own way is the default.
    "media_winamp_ctrl_z": False,
    "media_winamp_ctrl_b": False,
    "media_winamp_ctrl_o": False,
    "media_winamp_ctrl_s": False,
    "media_winamp_ctrl_a": False,
    # Which sound card the player plays through ("" = whatever Windows gives
    # the app). An mpv/Windows Media device name from
    # quill.ui.audio.output_routing -- the same naming Quill Radio and QUILL
    # Cast save, so one device means the same thing in every app. Describes
    # THIS machine's hardware, so it is not something to carry to another.
    "media_output_device": "",
    "media_gapless": True,
    # Crossfading between tracks: the ending track fades out over its last
    # seconds and the next fades in (quill/core/media/deck_settings.py says
    # why it is not an overlap). Off unless chosen; manual skips are separate.
    "media_crossfade": False,
    "media_crossfade_seconds": 4,
    "media_crossfade_manual": False,
    # The Deck's steps (quill/core/media/deck_settings.py): Left and Right,
    # Ctrl+Left and Ctrl+Right, and Up and Down.
    "media_seek_step_seconds": 5,
    "media_long_jump_seconds": 300,
    "media_volume_step": 5,
    # The default volume (quill/core/media/default_volume.py): Ctrl+Alt+Shift+Home
    # keeps the level, Ctrl+0 goes back to it. -1 is none kept; the Player
    # opens at it only when the listener asks to.
    "media_default_volume": -1,
    "media_start_at_default_volume": False,
    # Shift+R reviews this many seconds before the end of the chapter or track.
    "media_review_seconds": 10,
    # Balance (-100 left to 100 right) and Mono, remembered: someone who
    # listens with one ear wants Mono on every time, not once.
    "media_balance": 0,
    "media_mono": False,
    # Every sound effect (quill/core/media/sound_effects.py) as one JSON value:
    # even loudness, compressor, night mode, voice clarity, noise, de-esser,
    # low-cut, crossfeed, width, swap, vocal reduction, pitch and bass. Effects
    # off is never kept. Per-item memory and named presets are in their own
    # file (quill/core/media/sound_memory.py).
    "media_sound_effects": "",
    # Play History (Ctrl+H): the last 50 items played, newest first, as JSON.
    "media_play_history": "",
    # What the Deck's keys say, kind by kind; every one starts on.
    "media_say_track": True,
    "media_say_play": True,
    "media_say_pause": True,
    "media_say_stop": True,
    "media_say_seek": True,
    "media_say_jump": True,
    "media_say_volume": True,
    "media_say_speed": True,
    "media_say_night": True,
    "media_say_effects": True,
    "media_say_sound_loaded": True,
    # Audio & DSP
    "media_backend": "auto",
    "media_default_eq_preset": "flat",
    "media_eq_scope": "global",
    "media_volume_boost_db": 0,
    "media_normalize": False,
    "media_skip_silence": False,
    # Chapters & navigation
    "media_announce_chapter": True,
    "media_chapter_chime": True,
    "media_daisy_default_level": "heading",
    "media_where_am_i_detail": "full",
    # Bookmarks
    "media_auto_bookmark_on_sleep": True,
    "media_send_bookmark_target": "document",
    "media_bookmark_export_format": "markdown",
    # Library
    "media_library_default_view": "in_progress",
    "media_auto_add_inbox": True,
    "media_mark_finished_threshold": 95,
    "media_series_autoadvance": False,
    # Announcements & sound
    # Minimal, Normal or Verbose (quill/core/media/player_verbosity.py).
    "media_verbosity": "normal",
    # When the Windows voice speaks: auto, always or never; which voice, and
    # SAPI's -10..10 rate (quill/platform/windows/self_voice.py).
    "media_self_voicing": "auto",
    "media_self_voice_id": "",
    "media_self_voice_rate": 0,
    "media_announce_value_changes": True,
    "media_position_ticks": False,
    "media_earcon_pack": "classic",
    # The braille status line, and its fields (quill/core/media/braille_status_line.py).
    "media_braille_status": True,
    "media_braille_status_fields": "state,position,speed,place",
    # Voice control
    "media_voice_control": False,
    # Sleep timer
    "media_sleep_default_minutes": 30,
    "media_sleep_fade_seconds": 5,
    "media_still_awake_prompt": True,
    # Now Playing & OS integration
    "media_smtc": True,
    "media_global_media_keys": True,
    "media_mini_player_home": "docked",
    "media_always_on_top": False,
    "media_show_album_art": True,
    "media_show_waveform": True,
    # Magical Mode
    "media_magical_mode": False,
    # Appearance
    "media_theme": "system",
    "media_reduced_motion": "follow_os",
    # Downloads & storage
    "media_keep_offline": True,
    # Privacy & network
    "media_position_sync": False,
}


def default_config() -> dict[str, Any]:
    """Return a fresh copy of the default player configuration."""
    return dict(MEDIA_DEFAULTS)


def resolve(settings: Mapping[str, Any]) -> dict[str, Any]:
    """Return the effective config: defaults overlaid with known ``media_*`` keys."""
    config = default_config()
    for key, value in settings.items():
        if key in MEDIA_DEFAULTS:
            config[key] = value
    return config


__all__ = ["MEDIA_DEFAULTS", "default_config", "resolve"]
