"""What Quill Converter, the Media Player and Quill Inkwell can be set to do.

The declarative half of *Find a setting* for the three apps that had no
Preferences window until qc.md X-01 (see :mod:`quill.core.settings_finder`).
Every row is a setting that already exists -- nothing here invents one -- with
the exact label a person sees, the words they might use for it instead, and,
when it does not live in Preferences itself, the place it does.

Rows with an empty ``area`` are drawn in the app's Preferences window under
the same ``key``; ``tests/unit/core/test_app_settings_index.py`` holds every
Preferences row and these rows to each other, so a setting cannot be added to
one and forgotten in the other. Rows with an ``area`` live elsewhere, and
choosing one closes Preferences and carries focus there.

No ``wx``: this is data, and a test can read all of it without a window.
"""

from __future__ import annotations

from quill.core.media.deck_settings import SPOKEN_KINDS
from quill.core.settings_finder import SettingEntry

__all__ = ["CONVERTER_SETTINGS", "INKWELL_SETTINGS", "PLAYER_SETTINGS", "entries_for"]

_MAIN = "the main window"
_ADVANCED = "the main window's Advanced Options"
_EFFECTS = "the Custom Effects window"

#: AI Task Notifications... (#2559): the same button in every app's Preferences.
_AI_TASKS = SettingEntry(
    "ai.task_notify",
    "AI Task Notifications",
    description="Whether a Windows notification tells you when an AI task needs "
    "your answer, stops or finishes while the app is in the background. Off by default.",
    aliases=("notify", "notification", "toast", "AI", "task", "agent", "finished"),
)

CONVERTER_SETTINGS: tuple[SettingEntry, ...] = (
    # --- Preferences itself ----------------------------------------------------
    SettingEntry(
        "app.sounds",
        "App Sounds Play On",
        description="Where this app's own sounds play, or None to turn them off. "
        "Alt+Shift+M turns them off and on.",
        aliases=("sounds", "earcons", "sound card", "mute sounds", "quiet"),
    ),
    _AI_TASKS,
    SettingEntry(
        "converter.open_folder_when_done",
        "Open the output folder when a conversion finishes",
        description="Also Convert > Open Output Folder When Done, Ctrl+Shift+W.",
        aliases=("explorer", "show results", "when done", "finished"),
    ),
    SettingEntry(
        "converter.show_advanced",
        "Show Advanced Options in the main window",
        description="Also View > Advanced Options, Ctrl+Alt+V.",
        aliases=("advanced", "encoder", "more options", "hide"),
    ),
    SettingEntry(
        "converter.auphonic_beta",
        "Auphonic (beta)",
        description="Off unless checked. Shows Process with Auphonic and its other "
        "rows in the Convert menu; unchecked hides them and keeps your token and history.",
        aliases=("auphonic", "beta", "post-production", "online processing", "cloud"),
    ),
    # --- the main window -------------------------------------------------------
    SettingEntry(
        "converter.format",
        "Convert to",
        _MAIN,
        "The format every queued file becomes.",
        ("format", "output format", "mp3", "wav", "flac", "m4b", "aac", "ogg", "video"),
    ),
    SettingEntry(
        "converter.preset",
        "Preset",
        _MAIN,
        "Quality settings chosen for a purpose.",
        ("quality", "profile", "audiobook", "speech", "music"),
    ),
    SettingEntry(
        "converter.effect",
        "Effects",
        _MAIN,
        "What to do to the sound on the way through.",
        ("recipe", "noise", "hum", "loudness", "podcast", "acx", "clean up", "dialogue"),
    ),
    SettingEntry(
        "converter.chapters",
        "Chapter marks",
        _MAIN,
        "Where the converted files' chapter marks come from.",
        ("chapters", "cue", "pauses", "split"),
    ),
    SettingEntry(
        "converter.dest_dir",
        "Output folder",
        _MAIN,
        "Where the converted files are written.",
        ("destination", "save to", "where", "directory", "location"),
    ),
    # --- Advanced Options ------------------------------------------------------
    SettingEntry(
        "converter.adv_bitrate",
        "Bit rate (size and quality)",
        _ADVANCED,
        "The bit rate for compressed formats.",
        ("bitrate", "kbps", "file size"),
    ),
    SettingEntry(
        "converter.adv_rate",
        "Sample rate",
        _ADVANCED,
        "Resample every file to this rate.",
        ("hz", "khz", "resample", "44100", "48000"),
    ),
    SettingEntry(
        "converter.adv_channels",
        "Channels",
        _ADVANCED,
        "Mono or stereo.",
        ("mono", "stereo"),
    ),
    SettingEntry(
        "converter.adv_depth",
        "Bit depth",
        _ADVANCED,
        "16, 24 or 32-bit float for lossless formats.",
        ("16-bit", "24-bit", "32-bit", "float"),
    ),
    SettingEntry(
        "converter.on_existing",
        "If a file already exists",
        _ADVANCED,
        "Number the new file, skip it, or replace the old one.",
        ("overwrite", "replace", "skip", "rename", "conflict", "collision", "duplicate"),
    ),
    SettingEntry(
        "converter.adv_polish",
        "Broadcast polish",
        _ADVANCED,
        "The OptiLab Core processing engine.",
        ("optilab", "leveler", "limiter", "stream polish"),
    ),
    SettingEntry(
        "converter.recurse",
        "Look in subfolders too",
        _ADVANCED,
        "Convert the files in a queued folder's subfolders as well.",
        ("recursive", "subfolders", "folder layout"),
    ),
    # --- Custom Effects --------------------------------------------------------
    SettingEntry(
        "converter.custom_effects",
        "Custom effects",
        _EFFECTS,
        "Every effect on one page.",
        ("equalizer", "bass", "treble", "de-ess", "compression", "gain", "speed", "fade"),
    ),
    SettingEntry(
        "converter.trim",
        "Keep only part of each file",
        _EFFECTS,
        "Where each converted file starts and ends.",
        ("trim", "cut", "start", "end", "clip"),
    ),
)


def _what_it_says(help_text: str) -> str:
    """The first sentence after a spoken kind's label: what that switch keeps."""
    text = help_text.split(": ", 1)[-1].split(". ")[0].rstrip(".")
    return text[:1].upper() + text[1:] + "."


_AUDIO_TAB = "the Audio tab of the main window"
_TRANSPORT = "the player controls in the main window"
_EFFECTS_TAB = "the Effects tab of the main window"
_OUTPUT = "the Audio Output Device window"

PLAYER_SETTINGS: tuple[SettingEntry, ...] = (
    # --- Preferences itself: this session only ----------------------------------
    SettingEntry(
        "player.compact",
        "Compact mode",
        description="Hide everything but the player controls. Also View, Ctrl+Alt+K.",
        aliases=("small", "minimal", "hide"),
    ),
    SettingEntry(
        "player.magical",
        "Magical mode",
        description="Also View, Ctrl+Shift+G.",
        aliases=("magic",),
    ),
    SettingEntry(
        "player.on_top",
        "Always on top",
        description="Keep the window above others. Also View, Ctrl+Shift+T.",
        aliases=("stay on top", "float", "topmost"),
    ),
    SettingEntry(
        "player.sleep",
        "Sleep timer",
        description="Pause after a while, or at the end of the chapter. Also Play.",
        aliases=("sleep", "stop after", "bedtime", "end of chapter"),
    ),
    # --- Preferences itself: saved -----------------------------------------------
    SettingEntry(
        "app.sounds",
        "App Sounds Play On",
        description="Where this app's own sounds play, or None to turn them off. "
        "Alt+Shift+M turns them off and on.",
        aliases=("sounds", "earcons", "sound card", "mute sounds", "quiet"),
    ),
    SettingEntry(
        "player.output_device",
        "Audio Output Device",
        description="Which sound card the book plays out of. Also Sound, Ctrl+Shift+K.",
        aliases=("speakers", "headphones", "sound card", "device"),
    ),
    # --- Preferences itself: the Deck (quill/core/media/deck_settings.py) -------
    SettingEntry(
        "player.seek_step",
        "Left and Right seek",
        description="How far Left and Right move along the track.",
        aliases=("seek", "skip", "step", "arrows", "left", "right", "rewind", "forward"),
    ),
    SettingEntry(
        "player.long_jump",
        "Ctrl+Left and Ctrl+Right jump",
        description="How far the long jump goes, back or forward.",
        aliases=("jump", "long jump", "skip", "minutes", "ctrl+left", "ctrl+right"),
    ),
    SettingEntry(
        "player.volume_step",
        "Up and Down change the volume by",
        description="How much each press of Up or Down changes the volume.",
        aliases=("volume", "step", "louder", "quieter", "up", "down"),
    ),
    # --- Preferences itself: the Volume box (quill/core/media/default_volume.py)
    SettingEntry(
        "player.default_volume",
        "Default volume",
        description="The level Ctrl+0 goes back to. Ctrl+Alt+Shift+Home keeps the volume you have.",
        aliases=("volume", "default", "usual level", "my volume", "ctrl+0", "return"),
    ),
    SettingEntry(
        "player.start_at_default_volume",
        "Start at my default volume",
        description="Open the Player at your default volume rather than 100 percent.",
        aliases=("volume", "default", "startup", "start", "launch", "open"),
    ),
    SettingEntry(
        "player.review_seconds",
        "Shift+R reviews the last",
        description="How much of the end of the chapter or track Shift+R plays.",
        aliases=("review", "end", "shift+r", "last seconds", "outro"),
    ),
    SettingEntry(
        "player.crossfade",
        "Crossfade between tracks",
        description="The ending track fades out and the next fades in.",
        aliases=("crossfade", "fade", "gapless", "transition", "mix"),
    ),
    SettingEntry(
        "player.crossfade_seconds",
        "Crossfade length",
        description="How long the fade out and the fade in each take.",
        aliases=("crossfade", "fade", "seconds", "length"),
    ),
    SettingEntry(
        "player.crossfade_manual",
        "Crossfade when I skip with B or Z too",
        description="A track you skip to fades in as well.",
        aliases=("crossfade", "skip", "next", "previous", "manual"),
    ),
    *(
        SettingEntry(
            f"player.say_{spoken.kind}",
            spoken.label,
            description=_what_it_says(spoken.help_text),
            aliases=("speak", "say", "announce", "quiet", "silent", spoken.kind),
        )
        for spoken in SPOKEN_KINDS
    ),
    SettingEntry(
        "player.media_keys",
        "Use the keyboard's media keys",
        description="Play/Pause, Stop, Next and Previous control the Player from "
        "any window, the tray included.",
        aliases=("media keys", "play pause key", "keyboard", "global", "hotkeys", "tray"),
    ),
    SettingEntry(
        "player.close_action",
        "When closing the window",
        description="Exit, Minimize to Tray, or Ask every time: what Alt+F4 does.",
        aliases=("close", "alt+f4", "tray", "minimize", "exit", "keep playing"),
    ),
    SettingEntry(
        "player.now_playing_card",
        "Show what is playing in Windows",
        description="The title on the volume flyout and the lock screen.",
        aliases=("smtc", "now playing", "lock screen", "volume flyout", "media controls"),
    ),
    SettingEntry(
        "player.stop_fade_seconds",
        "Fade out when stopping with Shift+V",
        description="How long Shift+V fades out before it stops, as in Winamp.",
        aliases=("fade", "fade out", "shift+v", "stop", "winamp"),
    ),
    SettingEntry(
        "player.fade_on_stop",
        "Plain V fades out too",
        description="V fades out like Shift+V before it stops.",
        aliases=("fade", "fade out", "stop", "v key"),
    ),
    SettingEntry(
        "player.winamp_keys",
        "Use Winamp's keys wherever they differ",
        description="Every key in the Winamp Keys box, Winamp's way.",
        aliases=("winamp", "keys", "shortcuts", "classic"),
    ),
    SettingEntry(
        "player.winamp_ctrl_z",
        "Ctrl+Z",
        description="Undo, or start of the playlist as in Winamp (Undo moves to Alt+Backspace).",
        aliases=("winamp", "undo", "start of playlist", "first track"),
    ),
    SettingEntry(
        "player.winamp_ctrl_b",
        "Ctrl+B",
        description="Add Bookmark, or end of the playlist as in Winamp "
        "(Add Bookmark moves to Ctrl+Alt+B).",
        aliases=("winamp", "bookmark", "end of playlist", "last track"),
    ),
    SettingEntry(
        "player.winamp_ctrl_o",
        "Ctrl+O in the Playlist",
        description="Open File, or Open Playlist as in Winamp's playlist editor.",
        aliases=("winamp", "open playlist", "open file"),
    ),
    SettingEntry(
        "player.winamp_ctrl_s",
        "Ctrl+S on the Audio page",
        description="Save Playlist, or the equalizer preset as in Winamp's equalizer.",
        aliases=("winamp", "equalizer", "preset", "save"),
    ),
    SettingEntry(
        "player.winamp_ctrl_a",
        "Ctrl+A outside the Playlist",
        description="Select All, or Always on Top as in Winamp.",
        aliases=("winamp", "always on top", "select all"),
    ),
    # --- the main window ---------------------------------------------------------
    SettingEntry(
        "player.speed",
        "Playback speed",
        _TRANSPORT,
        "How fast the book plays.",
        ("speed", "rate", "faster", "slower", "tempo"),
    ),
    SettingEntry(
        "player.volume",
        "Volume",
        _TRANSPORT,
        "How loud the book plays.",
        ("loud", "quiet", "level"),
    ),
    SettingEntry(
        "player.eq_preset",
        "Equalizer preset",
        _AUDIO_TAB,
        "A ready-made shape for the ten band sliders.",
        ("equalizer", "eq", "voice", "bass", "treble", "night", "podcast"),
    ),
    SettingEntry(
        "player.eq_bands",
        "Equalizer bands",
        _AUDIO_TAB,
        "Ten sliders, each a band's gain in decibels.",
        ("hz", "khz", "decibels", "gain", "sliders"),
    ),
    SettingEntry(
        "player.boost",
        "Volume boost",
        _AUDIO_TAB,
        "Extra gain for a quiet recording.",
        ("louder", "gain", "quiet recording", "db"),
    ),
    SettingEntry(
        "player.normalize",
        "Normalize loudness",
        _AUDIO_TAB,
        "Even out loud and quiet parts.",
        ("loudness", "level", "even out"),
    ),
    SettingEntry(
        "player.skip_silence",
        "Skip silence",
        _AUDIO_TAB,
        "Pass over long pauses.",
        ("silence", "pauses", "gaps"),
    ),
    SettingEntry(
        "player.effects",
        "Sound effects",
        _EFFECTS_TAB,
        "Night mode, voice clarity, the compressor, noise and the rest, in words.",
        ("effects", "night mode", "voice clarity", "compressor", "noise", "pitch", "bass"),
    ),
    _AI_TASKS,
)

INKWELL_SETTINGS: tuple[SettingEntry, ...] = (
    SettingEntry(
        "app.sounds",
        "App Sounds Play On",
        description="Where this app's own sounds play, or None to turn them off. "
        "Alt+Shift+M turns them off and on.",
        aliases=("sounds", "earcons", "sound card", "mute sounds", "quiet"),
    ),
    _AI_TASKS,
    SettingEntry(
        "inkwell.expansion_enabled",
        "Expand abbreviations in other applications",
        description="The master switch. Also Abbreviations, Ctrl+Shift+E.",
        aliases=("pause", "on", "off", "enable", "disable", "system-wide"),
    ),
    SettingEntry(
        "inkwell.start_with_windows",
        "Start Quill Inkwell with Windows",
        description="On the General page.",
        aliases=("startup", "login", "sign in", "boot", "launch"),
    ),
    SettingEntry(
        "inkwell.start_minimized_at_startup",
        "Start minimized to the tray when Windows starts",
        description="On the General page. Not offered in a portable copy.",
        aliases=("startup", "login", "sign in", "tray", "hidden", "minimized"),
    ),
    SettingEntry(
        "inkwell.start_in_tray",
        "Start minimized to the tray",
        description="On the General page.",
        aliases=("tray", "hidden", "minimized", "notification area"),
    ),
    SettingEntry(
        "inkwell.close_to_tray",
        "Close button keeps Quill Inkwell running",
        description="Closing the window leaves expansion running. On the General page.",
        aliases=("close", "tray", "exit", "keep running"),
    ),
    SettingEntry(
        "inkwell.paste",
        "Offer a copy to paste instead of typing",
        description="Offer Copy Replacement or Cancel. On the Expansion page.",
        aliases=("paste", "clipboard", "typing", "injection", "keystrokes"),
    ),
    SettingEntry(
        "inkwell.plain_time_style",
        "Plain time code types",
        description="What a time code with no style types: as before, 12-hour, 24-hour "
        "or the Windows format. On the Expansion page.",
        aliases=("time", "clock", "12-hour", "24-hour", "time style", "AM PM"),
    ),
    SettingEntry(
        "inkwell.excluded_processes",
        "Excluded Applications",
        description="Programs where expansion never runs. Its own page.",
        aliases=("exclude", "block", "never", "programs", "password"),
    ),
    SettingEntry(
        "inkwell.announce_expansions",
        "Announce every expansion",
        description="Speak a short confirmation. On the Sound and Speech page.",
        aliases=("speak", "speech", "confirm", "say"),
    ),
    SettingEntry(
        "inkwell.play_expansion_sound",
        "Play a sound when text expands",
        description="A short, soft sound after each expansion. On the Sound and Speech page.",
        aliases=("sound", "beep", "tone", "click", "quiet", "earcon"),
    ),
    SettingEntry(
        "inkwell.tray_hotkey",
        "Show and hide key",
        description="Shows and hides Quill Inkwell from any program. On the Keys page.",
        aliases=("hotkey", "shortcut", "global key", "tray", "show", "hide"),
    ),
    SettingEntry(
        "inkwell.quick_insert_hotkey",
        "Quick Insert key",
        description="Opens Quick Insert from any program. On the Keys page.",
        aliases=("hotkey", "shortcut", "global key", "insert", "pick"),
    ),
    SettingEntry(
        "inkwell.expand_now_hotkey",
        "Expand Word key",
        description="Expands the word just typed, from any program. On the Keys page.",
        aliases=("hotkey", "shortcut", "global key", "expand now", "manual"),
    ),
    SettingEntry(
        "inkwell.test_expansion_hotkey",
        "Test Expansion key",
        description="Types a test sentence where you are and says whether it arrived "
        "intact. On the Keys page.",
        aliases=("hotkey", "shortcut", "global key", "test", "check", "arrived"),
    ),
    SettingEntry(
        "inkwell.state_hotkey",
        "Inkwell Running key",
        description="Says whether Quill Inkwell is running and expanding, from any "
        "program. On the Keys page.",
        aliases=("hotkey", "shortcut", "global key", "running", "state", "status"),
    ),
    SettingEntry(
        "inkwell.clipboard_history",
        "Keep a history of what I copy",
        description="The clipboard history, off until you turn it on. On the Clipboard page.",
        aliases=("clipboard", "history", "copy", "clips", "paste recent"),
    ),
    SettingEntry(
        "inkwell.clipboard_size",
        "Entries to keep",
        description="How many entries the clipboard history keeps. On the Clipboard page.",
        aliases=("clipboard", "history size", "limit", "how many"),
    ),
    SettingEntry(
        "inkwell.clipboard_keep_days",
        "Delete unpinned entries after this many days",
        description="How long clipboard entries are kept. On the Clipboard page.",
        aliases=("clipboard", "days", "age", "expire", "retention"),
    ),
    SettingEntry(
        "inkwell.clipboard_excluded",
        "Never keep copies from these programs",
        description="Programs whose copies the history never keeps. On the Clipboard page.",
        aliases=("clipboard", "exclude", "privacy", "programs", "password"),
    ),
    SettingEntry(
        "inkwell.clipboard_patterns",
        "Skip card numbers, one-time codes, long keys",
        description="Optional patterns the history skips. On the Clipboard page.",
        aliases=("clipboard", "credit card", "code", "token", "sensitive", "privacy"),
    ),
    SettingEntry(
        "inkwell.clipboard_separators",
        "Append mode and Combine separators",
        description="What joins copies in append mode and Combine. On the Clipboard page.",
        aliases=("clipboard", "append", "combine", "separator", "join"),
    ),
    SettingEntry(
        "inkwell.clipboard_clear_after_paste",
        "Clear the clipboard after Inkwell pastes",
        description="Clears the clipboard after a paste. On the Clipboard page.",
        aliases=("clipboard", "clear", "after paste", "privacy"),
    ),
    SettingEntry(
        "inkwell.clipman_path",
        "Clipman program",
        description="Where clipman.exe is, if Inkwell cannot find it. On the Clipboard page.",
        aliases=("clipman", "path", "location"),
    ),
    SettingEntry(
        "inkwell.clipboard_keys",
        "Clipboard keys",
        description="Paste recent, clip slot and other clipboard keys. On the Keys page.",
        aliases=("clipboard", "hotkey", "shortcut", "global key", "slot", "paste recent"),
    ),
)

_BY_APP = {
    "converter": CONVERTER_SETTINGS,
    "player": PLAYER_SETTINGS,
    "inkwell": INKWELL_SETTINGS,
}


def entries_for(app_key: str) -> tuple[SettingEntry, ...]:
    """The declared settings of *app_key* (``converter``, ``player``, ``inkwell``)."""
    return _BY_APP[app_key]
