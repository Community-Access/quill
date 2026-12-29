"""Quill Inkwell's own preferences (the abbreviations themselves are shared).

Kept deliberately small. The abbreviation library lives in QUILL's
``abbreviations.json`` and is shared by every app in the family; this file only
records how the system-wide expander should behave on this machine.

Persisted with the usual atomic write, wx-free and strict-typed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, fields
from pathlib import Path

from quill.core.settings_portable import (
    PortabilityReport,
    portable_export,
    portable_import,
)

_SETTINGS_FILE = "inkwell.json"

#: What a bare ${time} types (see InkwellSettings.plain_time_style).
PLAIN_TIME_STYLES: tuple[str, ...] = ("as_before", "12-hour", "24-hour", "windows")

#: How the expansion reaches the focused application.
INJECTION_MODES: tuple[str, ...] = ("type", "paste")

#: The family's four ways an outcome is reported (quill.core.action_feedback).
FEEDBACK_MODES: tuple[str, ...] = ("sound", "speech", "both", "silent")

#: The opt-in switches, every one off until somebody turns it on.
_OFF_SWITCHES: tuple[str, ...] = (
    "learn_mode",
    "near_miss_alert",
    "near_miss_speak",
    "autocorrect_everywhere",
    "spelling_alert",
    "typing_suggestions",
)

#: Where suggestions from your typing learn (IW-SUG-4): everywhere except the
#: listed programs, or only in them.
SUGGESTION_PROGRAM_MODES: tuple[str, ...] = ("except", "only")


@dataclass(slots=True)
class InkwellSettings:
    #: Master switch for system-wide expansion. When off, Inkwell still manages
    #: abbreviations; it just never types into other applications.
    expansion_enabled: bool = True
    #: "type" sends keystrokes and never touches the clipboard (the default);
    #: "paste" borrows the clipboard, pastes, and restores it -- only for the
    #: few targets that drop synthetic keystrokes.
    injection_mode: str = "type"
    #: Extra executables (lower-case basenames) where expansion never fires, on
    #: top of the built-in password-manager list.
    excluded_processes: list[str] = field(default_factory=list)
    #: Executables that need the clipboard route because they drop synthetic
    #: keystrokes. Per application, so one stubborn program does not force every
    #: other one to have its clipboard borrowed.
    paste_processes: list[str] = field(default_factory=list)
    #: Speak a short confirmation after each expansion, on top of whatever the
    #: individual entry asks for. Off by default: the expanded text is already
    #: in the application, and the screen reader usually says it.
    announce_expansions: bool = False
    #: Play the expansion sound after each expansion. Separate from
    #: ``announce_expansions`` (2026-12-28), so the spoken confirmation and the
    #: sound are chosen apart; an entry whose sound is "inherit" follows this.
    play_expansion_sound: bool = True
    #: Learn mode (IW-SR-5): a typed trigger says what it would do and expands
    #: nothing, so a big or subscribed library can be learned safely.
    learn_mode: bool = False
    #: Near misses (IW-SR-6): a tone when a word is one letter away from a
    #: trigger ("sgi" for "sig"); the Expand Word key then expands the entry.
    near_miss_alert: bool = False
    #: With :attr:`near_miss_alert`, also say "Did you mean sig?".
    near_miss_speak: bool = False
    #: AutoCorrect everywhere (IW-SPELL-2): the shared Common typos list, and
    #: your own corrections, fixed in every program. Off on a new install.
    autocorrect_everywhere: bool = False
    #: Live spelling alert (IW-SPELL-3): a tone when a finished word is
    #: misspelled, in any program. Off by default.
    spelling_alert: bool = False
    #: Suggestions from your typing (IW-SUG): notice phrases typed often and
    #: offer each as an abbreviation. Opt-in only: off until somebody says Yes
    #: to the plain explanation, and turning it off deletes what was learned.
    typing_suggestions: bool = False
    #: "except" learns everywhere but :attr:`suggestion_programs`; "only"
    #: learns only in them (IW-SUG-4).
    suggestion_programs_mode: str = "except"
    #: Program file names (lower case) for :attr:`suggestion_programs_mode`.
    suggestion_programs: list[str] = field(default_factory=list)
    #: How an outcome that worked is reported: "sound", "speech", "both" or
    #: "silent" (the family's :mod:`quill.core.action_feedback`, IW-SR-7).
    #: "both" by default, so nothing anybody hears today is taken away. A
    #: failure is spoken whatever this says.
    action_feedback: str = "both"
    start_in_tray: bool = False
    close_to_tray: bool = True
    #: Show/hide the Inkwell window from anywhere. None until the listener
    #: chooses one (File > Show and Hide Key): Ctrl+Alt+Shift+I until
    #: 2026-10-05, which is a menu key in both editors (core/family_chords.py).
    tray_hotkey: str = ""
    #: Open Quick Insert from anywhere, so a "manual" entry is always reachable.
    #: None until the listener chooses one (File > Quick Insert Key):
    #: Ctrl+Alt+Shift+K until 2026-10-05, a menu key elsewhere in the family.
    quick_insert_hotkey: str = ""
    #: Expand the word just typed, without waiting for a trigger character --
    #: the system-wide twin of QUILL's Expand Abbreviation command. Works
    #: mid-word and at the end of a line. None until chosen (File > Expand Word
    #: Key): Ctrl+Alt+Shift+X until 2026-10-05, Quill Radio's Export My Setup.
    expand_now_hotkey: str = ""
    #: Test Expansion Here from anywhere (IW-SR-1): types a test sentence into
    #: the focused field and says whether it arrived intact. None until chosen.
    test_expansion_hotkey: str = ""
    #: "Is Inkwell running?" from anywhere (IW-TXT-3). None until chosen.
    state_hotkey: str = ""
    #: Copy the path of the item focused in File Explorer, and copy the web
    #: address of the browser in front (IW-SEL-4). None until chosen.
    copy_path_hotkey: str = ""
    copy_address_hotkey: str = ""
    #: What a bare ${time} (and the time in a bare ${datetime}) types, in
    #: abbreviations and snippets alike: "as_before" (an abbreviation's
    #: 09:05 AM, a snippet's 14:30, so nothing anyone wrote changes),
    #: "12-hour" (2:30 PM), "24-hour" (14:30) or "windows" (the Windows short
    #: time). ${time:12-hour} and ${time:24-hour} choose one clock per entry.
    plain_time_style: str = "as_before"
    #: The Preferences page open when it last closed, so it opens there again.
    #: A convenience, not a setting: nothing else reads it.
    preferences_category: str = ""
    #: Set when the file on disk came from a newer build. Not persisted: it is
    #: a fact about *this* load, and saving would be the thing it prevents.
    read_only: bool = False

    def take_system_keys(self, data_dir: Path, *, ran_before: bool) -> tuple[str, str]:
        """``(show/hide key to register, sentence to say once)`` at launch, for
        all three of Inkwell's system-wide keys.

        A key still on its old default moves to none and is saved; a key the
        listener chose is kept. With no settings file at all nothing was ever
        changed, so somebody who has run Inkwell before (*ran_before*) had all
        three old defaults; somebody new is told nothing. Either way the file
        is written, so the sentence is said once.
        """
        from quill.core.family_chords import migrate_show_hide_key
        from quill.core.lite.keymap import chord_identity

        moved: list[str] = []
        if not settings_path(data_dir).exists():
            if ran_before:
                moved = [_SHOW_HIDE, *(label for _old, label in _RETIRED_HOTKEYS.values())]
            # Loading with no file filled the old defaults in (_read_fields):
            # they move to none here, for a newcomer as for somebody told so.
            # Kept, they were saved and registered system-wide on first run.
            for name in _RETIRED_HOTKEYS:
                setattr(self, name, "")
            save_settings(data_dir, self)
            return self.tray_hotkey, retired_keys_notice(moved)
        chord, tell = migrate_show_hide_key("inkwell", self.tray_hotkey, existing_user=True)
        if tell:
            self.tray_hotkey = chord
            moved.append(_SHOW_HIDE)
        for name, (old, label) in _RETIRED_HOTKEYS.items():
            value = str(getattr(self, name)).strip()
            if value and chord_identity(value) == chord_identity(old):
                setattr(self, name, "")
                moved.append(label)
        if moved:
            save_settings(data_dir, self)
        return self.tray_hotkey, retired_keys_notice(moved)


_SHOW_HIDE = "show and hide"

#: The two keys Inkwell registered system-wide until 2026-10-05, each a menu key
#: elsewhere in the family, and the name each is called by now. A saved key
#: equal to its old default moves to none, and the listener is told once.
_RETIRED_HOTKEYS: dict[str, tuple[str, str]] = {
    "quick_insert_hotkey": ("Ctrl+Alt+Shift+K", "Quick Insert"),
    "expand_now_hotkey": ("Ctrl+Alt+Shift+X", "Expand Word"),
}

#: ``{field: old default}``.
RETIRED_HOTKEY_DEFAULTS: dict[str, str] = {
    name: old for name, (old, _label) in _RETIRED_HOTKEYS.items()
}


def retired_keys_notice(moved: list[str]) -> str:
    """What somebody whose keys were on the old defaults is told, once.

    The show-and-hide key alone keeps the family's own sentence, word for word.
    """
    from quill.core.family_chords import retired_key_notice

    if not moved:
        return ""
    if moved == [_SHOW_HIDE]:
        return retired_key_notice("inkwell")
    if len(moved) == 1:
        return (
            f"Quill Inkwell's {moved[0]} key is now off by default so it no longer "
            "blocks other apps' shortcuts. To choose one, press Ctrl+Comma for "
            "Preferences and go to the Keys page."
        )
    names = ", ".join(moved[:-1]) + " and " + moved[-1]
    return (
        f"Quill Inkwell's {names} keys are now off by default so they no longer "
        "block other apps' shortcuts. To choose them, press Ctrl+Comma for "
        "Preferences and go to the Keys page."
    )


#: Bumped when a field changes meaning (never merely when one is added --
#: every field defaults, so an added one needs no migration).
SCHEMA_VERSION = 1


def settings_path(data_dir: Path) -> Path:
    return data_dir / _SETTINGS_FILE


def load_settings(data_dir: Path) -> InkwellSettings:
    from quill.core.settings_recovery import keep_damaged, read_json_keeping

    path = settings_path(data_dir)
    raw = read_json_keeping(path, app="Quill Inkwell")
    if not isinstance(raw, dict):
        apply_time_style(InkwellSettings())
        return InkwellSettings()
    version = _schema_version(raw)
    try:
        settings = _read_fields(raw)
    except (TypeError, ValueError, OverflowError):
        keep_damaged(path, app="Quill Inkwell")
        apply_time_style(InkwellSettings())
        return InkwellSettings()
    apply_time_style(settings)
    if version is None:
        # Unreadable rather than newer (plan.md, settings review): this used to
        # raise while the window was being built. The fields are read, the file
        # is kept beside itself, and the app says so once it is up.
        keep_damaged(path, app="Quill Inkwell")
    elif version > SCHEMA_VERSION:
        # A file from a *newer* build is read for what this build understands
        # and never written back over: an older Inkwell that saved would drop
        # every field it had never heard of, silently.
        settings.read_only = True
    return settings


def apply_time_style(settings: InkwellSettings) -> None:
    """Make *settings*' plain time style the one this process's expansions use."""
    from quill.core.expansion.dates import set_plain_time_style

    set_plain_time_style(settings.plain_time_style)


def _schema_version(raw: dict) -> int | None:
    """The file's schema version; ``None`` when it is there and unusable."""
    value = raw.get("schema_version", SCHEMA_VERSION)
    if value is None or value == "" or value == 0:
        return SCHEMA_VERSION  # unstamped, as the oldest builds wrote it
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _read_fields(raw: dict) -> InkwellSettings:
    """Every field this build knows, defaulted individually.

    Field by field rather than wholesale, so a file missing a key (an older
    build) and a file with an unknown one (a newer build) both load without a
    migration step -- which is the versioned contract's whole point.
    """
    settings = InkwellSettings()
    settings.expansion_enabled = bool(raw.get("expansion_enabled", True))
    mode = str(raw.get("injection_mode", "type"))
    settings.injection_mode = mode if mode in INJECTION_MODES else "type"
    excluded = raw.get("excluded_processes", [])
    if isinstance(excluded, list):
        settings.excluded_processes = [str(p).strip().lower() for p in excluded if str(p).strip()]
    paste_list = raw.get("paste_processes", [])
    if isinstance(paste_list, list):
        settings.paste_processes = [str(p).strip().lower() for p in paste_list if str(p).strip()]
    settings.announce_expansions = bool(raw.get("announce_expansions", False))
    settings.start_in_tray = bool(raw.get("start_in_tray", False))
    settings.close_to_tray = bool(raw.get("close_to_tray", True))
    settings.tray_hotkey = str(raw.get("tray_hotkey", ""))
    # A file without these keys came from a build that registered the old
    # defaults, so that is what it had; take_system_keys moves them to none.
    for name, old in RETIRED_HOTKEY_DEFAULTS.items():
        setattr(settings, name, str(raw.get(name, old)))
    settings.test_expansion_hotkey = str(raw.get("test_expansion_hotkey", "") or "")
    settings.state_hotkey = str(raw.get("state_hotkey", "") or "")
    settings.play_expansion_sound = bool(raw.get("play_expansion_sound", True))
    settings.copy_path_hotkey = str(raw.get("copy_path_hotkey", "") or "")
    settings.copy_address_hotkey = str(raw.get("copy_address_hotkey", "") or "")
    for name in _OFF_SWITCHES:
        setattr(settings, name, bool(raw.get(name, False)))
    learn_mode = str(raw.get("suggestion_programs_mode", "except") or "except")
    settings.suggestion_programs_mode = (
        learn_mode if learn_mode in SUGGESTION_PROGRAM_MODES else "except"
    )
    learn_in = raw.get("suggestion_programs", [])
    if isinstance(learn_in, list):
        settings.suggestion_programs = [str(p).strip().lower() for p in learn_in if str(p).strip()]
    feedback = str(raw.get("action_feedback", "both") or "both")
    settings.action_feedback = feedback if feedback in FEEDBACK_MODES else "both"
    settings.preferences_category = str(raw.get("preferences_category", "") or "")
    style = str(raw.get("plain_time_style", "as_before") or "as_before")
    settings.plain_time_style = style if style in PLAIN_TIME_STYLES else "as_before"
    return settings


def save_settings(data_dir: Path, settings: InkwellSettings, *, ticket: int | None = None) -> None:
    """Persist, stamped with the schema version (the versioned contract).

    Refuses when the loaded file came from a newer build: writing would drop
    every field this build does not know about. In snapshot order
    (:mod:`quill.core.ordered_save`): *ticket* is the one the preference saver
    took when it queued its snapshot, and a snapshot older than one already
    written is dropped, so a queued write never lands after a newer toggle.
    """
    from quill.core import storage
    from quill.core.ordered_save import ordered_write

    apply_time_style(settings)
    if settings.read_only:
        return
    path = settings_path(data_dir)

    document = _document(settings)
    # An older build's dictation settings ride along untouched until QUILL
    # Transcribe takes them over (legacy_dictation), so a save here never loses
    # them first.
    dictation, key = legacy_dictation(data_dir)
    if dictation:
        document["dictation"] = dictation
    if key:
        document["dictate_anywhere_hotkey"] = key
    ordered_write(path, lambda: storage.write_json_atomic(path, document), ticket=ticket)


def _document(settings: InkwellSettings) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "expansion_enabled": settings.expansion_enabled,
        "injection_mode": settings.injection_mode,
        "excluded_processes": settings.excluded_processes,
        "paste_processes": settings.paste_processes,
        "announce_expansions": settings.announce_expansions,
        "play_expansion_sound": settings.play_expansion_sound,
        **{name: bool(getattr(settings, name)) for name in _OFF_SWITCHES},
        "suggestion_programs_mode": settings.suggestion_programs_mode,
        "suggestion_programs": settings.suggestion_programs,
        "action_feedback": settings.action_feedback,
        "start_in_tray": settings.start_in_tray,
        "close_to_tray": settings.close_to_tray,
        "tray_hotkey": settings.tray_hotkey,
        "quick_insert_hotkey": settings.quick_insert_hotkey,
        "expand_now_hotkey": settings.expand_now_hotkey,
        "test_expansion_hotkey": settings.test_expansion_hotkey,
        "state_hotkey": settings.state_hotkey,
        "copy_path_hotkey": settings.copy_path_hotkey,
        "copy_address_hotkey": settings.copy_address_hotkey,
        "preferences_category": settings.preferences_category,
        "plain_time_style": settings.plain_time_style,
    }


def legacy_dictation(data_dir: Path) -> tuple[dict[str, object], str]:
    """``(dictation settings, Dictate Anywhere key)`` an older Inkwell saved.

    Inkwell hosted Dictate Anywhere until 2026-12-28, when dictation moved
    wholly to QUILL Transcribe. Transcribe brings these over once
    (:func:`quill.core.transcribe.settings.take_from_inkwell`), so they are
    read straight from the file here: Inkwell itself no longer knows them.
    """
    import json

    try:
        raw = json.loads(settings_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, ""
    if not isinstance(raw, dict):
        return {}, ""
    dictation = raw.get("dictation", {})
    kept: dict[str, object] = {}
    if isinstance(dictation, dict):
        kept = {
            str(name): value
            for name, value in dictation.items()
            if str(name).startswith("windows_dictation_")
        }
    return kept, str(raw.get("dictate_anywhere_hotkey", "") or "")


#: Settings that describe *this machine* rather than how the app behaves, and so
#: are left out of a portable backup. The two process lists name programs
#: installed on this machine, so they do not travel; the hotkeys and the
#: expansion behaviour do (#1501).
LOCAL_SETTINGS: frozenset[str] = frozenset({
    "excluded_processes",
    "paste_processes",
    # Suggestions from your typing are turned on only by a Yes on this
    # computer (IW-SUG-1), so the switch never arrives in a portable file.
    "typing_suggestions",
    "suggestion_programs",
})


def export_portable(settings: InkwellSettings) -> tuple[dict[str, object], PortabilityReport]:
    """These settings as a portable file, and what was left behind."""
    return portable_export(settings, app="inkwell", local_fields=LOCAL_SETTINGS)


def import_portable(raw: object) -> tuple[dict[str, object], PortabilityReport]:
    """The settings in *raw* this build can use, and what was different."""
    known = frozenset(field.name for field in fields(InkwellSettings))
    return portable_import(raw, known=known, local_fields=LOCAL_SETTINGS)
