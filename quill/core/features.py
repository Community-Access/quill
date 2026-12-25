from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.feature_catalog import FEATURE_ALIASES, FEATURE_DEFINITIONS, FeatureDefinition
from quill.core.feature_command_map import (
    COMMAND_FEATURE_MAP,
    DEVELOPER_COMMAND_PREFIXES,
    DEVELOPER_COMMANDS,
)
from quill.core.feature_store import (
    coerce_bool,
    read_features_store,
    read_profile_file,
    refused_save,
)
from quill.core.i18n import LazyStr, lazy_gettext
from quill.core.paths import app_data_dir
from quill.core.storage import write_json_atomic

FEATURE_STATE_ON = "on"
FEATURE_STATE_QUIET = "quiet"
FEATURE_STATE_OFF = "off"

PROFILE_ESSENTIAL = "essential"
PROFILE_WRITER = "writer"
PROFILE_AUTHOR_STUDENT = "author_or_student"
PROFILE_DEVELOPER_POWER_TEXT = "developer_power_text"
PROFILE_ACCESSIBILITY_PROFESSIONAL = "accessibility_professional"
PROFILE_FULL_QUILL = "full_quill"
PROFILE_QUILLLITE = "quilllite"

#: What the QUILL Lite profile takes away, written as a subtraction so a feature
#: added to QUILL later is *on* here until somebody decides otherwise -- the same
#: direction QUILL Lite's own profiles are written in, and the safe one: a new
#: feature silently missing is a bug nobody can see, while a new feature
#: unexpectedly present is one press of Customize Features away.
#:
#: **Off, not hidden.** Everything here is reachable from Customize Features and
#: from the command palette; what the profile changes is what the menus show.
#: Somebody who chose "the small one" and then wants one thing back should be
#: able to find it, and a hidden feature cannot be found by looking.
#:
#: The list is what QUILL Lite genuinely does not have: the AI surfaces, the
#: companion apps, extensions, remote and publishing paths, the notebook, and
#: the reading and dictation stack. Editing, files, spelling, formatting,
#: navigation, the clipboard, recovery and help all stay, because QUILL Lite has
#: every one of them.
#: ``core.bundled_quillins`` is deliberately NOT here: it is ``locked_on``,
#: because the bundled extensions carry commands QUILL itself relies on. What
#: QUILL Lite does not have is the Quillins *menu*, which is
#: ``future.quillins_menu`` and is off below.
_QUILLLITE_OFF: tuple[str, ...] = (
    "core.analysis",
    "core.braille",
    "core.bw_insights",
    "core.bw_providers",
    "core.bw_transcription",
    "core.bw_whisperer",
    "core.developer_console",
    "core.developer_console.typescript",
    "core.dictation",
    "core.emmet",
    "core.forms",
    "core.forms_payments",
    "core.github_remote",
    "core.glow",
    "core.hygiene",
    "core.intellisense",
    "core.library",
    "core.macros",
    "core.markdown_profiles",
    "core.notebook",
    "core.notes",
    "core.ocr",
    "core.podcasts",
    "core.radio",
    "core.read_aloud",
    "core.remote",
    "core.shell",
    "core.third_party_plugins",
    "core.voice_commands",
    "core.watch_folder",
    "core.wordpress",
    "future.ai",
    "future.ai_menu_top_level",
    "future.cleanup",
    "future.quillins_menu",
    "future.spotify",
    "future.youtube_oauth",
)


@dataclass(slots=True)
class FeatureProfile:
    id: str
    name: str | LazyStr
    description: str | LazyStr
    states: dict[str, str] = field(default_factory=dict)
    #: Settings the profile's NAME promises, applied when it is activated.
    #:
    #: QUILL Lite's profiles have carried these since they shipped, and for a
    #: reason worth repeating here: a profile named after another program is a
    #: statement about what the thing you type in *is*, not merely about which
    #: menus exist. A "Notepad" profile that removed the Format menu and still
    #: made a rich text document on Ctrl+N would keep the letter of its name and
    #: break its promise -- and the user would find out one document later, at
    #: the Save As dialog, offering a format they thought they had turned off.
    #: Empty for every profile that is a statement about menus alone.
    settings: tuple[tuple[str, object], ...] = ()


PROFILE_DEFINITIONS: dict[str, FeatureProfile] = {
    PROFILE_ESSENTIAL: FeatureProfile(
        id=PROFILE_ESSENTIAL,
        name=lazy_gettext("Essential"),
        description=lazy_gettext("Core editing, file, and navigation features."),
        states={
            "core.app": FEATURE_STATE_ON,
            "core.editor": FEATURE_STATE_ON,
            "core.file": FEATURE_STATE_ON,
            "core.edit": FEATURE_STATE_ON,
            # Abbreviations is available (not locked, not hidden) so its enable
            # toggle is discoverable in the command palette. The expansion
            # *behaviour* still defaults off via settings.abbreviation_expansion,
            # so users are not surprised by auto-expansion until they opt in.
            "core.abbreviations": FEATURE_STATE_ON,
            "core.notes": FEATURE_STATE_OFF,
            "core.search": FEATURE_STATE_ON,
            "core.search.regex": FEATURE_STATE_OFF,
            "core.format": FEATURE_STATE_QUIET,
            "core.macros": FEATURE_STATE_OFF,
            "core.links": FEATURE_STATE_QUIET,
            "core.navigate": FEATURE_STATE_ON,
            "core.window": FEATURE_STATE_ON,
            "core.view": FEATURE_STATE_ON,
            "core.spellcheck": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_QUIET,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_QUIET,
            "core.analysis": FEATURE_STATE_QUIET,
            "core.trust": FEATURE_STATE_ON,
            "core.accessibility": FEATURE_STATE_ON,
            "core.notifications": FEATURE_STATE_ON,
            "core.updates": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_QUIET,
            "core.help": FEATURE_STATE_ON,
            "core.palette": FEATURE_STATE_ON,
            "core.profile": FEATURE_STATE_ON,
            "core.recovery": FEATURE_STATE_ON,
            "core.ocr": FEATURE_STATE_QUIET,
            "core.intellisense": FEATURE_STATE_OFF,
            "core.markdown_profiles": FEATURE_STATE_QUIET,
            "core.text_encoding": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_OFF,
            "future.ai": FEATURE_STATE_QUIET,
            # WordPress is on in every profile but this one (wordpress.md 15).
            "core.wordpress": FEATURE_STATE_OFF,
            # Forms too, as QUILL Lite's smallest profiles leave them out (17a.10).
            "core.forms": FEATURE_STATE_OFF,
            # Payments ride on Forms and WordPress, both off here.
            "core.forms_payments": FEATURE_STATE_OFF,
        },
    ),
    PROFILE_WRITER: FeatureProfile(
        id=PROFILE_WRITER,
        name=lazy_gettext("Casual Writer"),
        description=lazy_gettext(
            "A focused 'just write' setup — everyday writing, formatting, and "
            "printing, without the power surfaces. AI, GLOW review, remote files, "
            "document analysis, watch folders, notebooks, and developer tools are "
            "off (turn any on from Profiles and Features). For papers, citations, "
            "and a table of contents, try the Author or Student profile instead."
        ),
        states={
            # #890: an unlisted feature defaults to ON (see state_for), so a true
            # "just write, format, print, send" identity has to name every power
            # surface it wants OFF -- otherwise GLOW, remote files, the developer
            # console, notebooks, and more are silently on. Accessibility I/O
            # (read aloud, voice commands, dictation, OCR, and braille, which is
            # left at its ON default) stays available on purpose: "just write"
            # must never mean "less accessible."
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_ON,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_QUIET,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_QUIET,
            "core.ocr": FEATURE_STATE_QUIET,
            "core.markdown_profiles": FEATURE_STATE_QUIET,
            "core.text_encoding": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
            # Explicitly off: not part of "write, format, print, send". Each stays
            # individually re-enableable from Profiles and Features / the palette.
            "core.watch_folder": FEATURE_STATE_OFF,
            "core.analysis": FEATURE_STATE_OFF,
            "core.glow": FEATURE_STATE_OFF,
            "core.remote": FEATURE_STATE_OFF,
            "core.github_remote": FEATURE_STATE_OFF,
            "core.developer_console": FEATURE_STATE_OFF,
            "core.developer_console.typescript": FEATURE_STATE_OFF,
            "core.emmet": FEATURE_STATE_OFF,
            "core.intellisense": FEATURE_STATE_OFF,
            "core.notebook": FEATURE_STATE_OFF,
            "future.ai": FEATURE_STATE_OFF,
            "future.ai_menu_top_level": FEATURE_STATE_OFF,
        },
    ),
    PROFILE_AUTHOR_STUDENT: FeatureProfile(
        id=PROFILE_AUTHOR_STUDENT,
        name=lazy_gettext("Author or Student"),
        description=lazy_gettext(
            "Long-form writing with a table of contents, footnotes, and "
            "MLA / Chicago / APA citations — for papers, theses, and class "
            "assignments. Choose your citation style from Preferences > "
            "Profiles and Features."
        ),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_ON,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_ON,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_QUIET,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_QUIET,
            "core.ocr": FEATURE_STATE_QUIET,
            "core.intellisense": FEATURE_STATE_QUIET,
            "core.markdown_profiles": FEATURE_STATE_ON,
            "core.text_encoding": FEATURE_STATE_ON,
            "future.cleanup": FEATURE_STATE_QUIET,
            "future.ai": FEATURE_STATE_QUIET,
        },
    ),
    "reader_and_student": FeatureProfile(
        id="reader_and_student",
        name=lazy_gettext("Reader and Student"),
        description=lazy_gettext("Reading, highlights, references, and light writing workflows."),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_QUIET,
            "core.macros": FEATURE_STATE_OFF,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_ON,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_ON,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_QUIET,
            "core.ocr": FEATURE_STATE_QUIET,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_OFF,
        },
    ),
    "office_and_admin": FeatureProfile(
        id="office_and_admin",
        name=lazy_gettext("Office and Admin"),
        description=lazy_gettext("Reliable file work, sessions, cleanup, and printing."),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_ON,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_QUIET,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_ON,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_ON,
            "core.ocr": FEATURE_STATE_QUIET,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
        },
    ),
    PROFILE_DEVELOPER_POWER_TEXT: FeatureProfile(
        id=PROFILE_DEVELOPER_POWER_TEXT,
        # Renamed from "Developer and Power Text" (code.md 6.4); the id stays,
        # because it is what people's saved settings name.
        name=lazy_gettext("Developer"),
        description=lazy_gettext(
            "Tools for writing code: project tasks with an AI, running commands "
            "and tests, and undo for every change an AI makes, with local Git "
            "and the Developer Console. Also regular expressions, cleanup, "
            "inspection and document analysis."
        ),
        states={
            # The only profile, with Full Quill, that turns coding on.
            "core.developer": FEATURE_STATE_ON,
            "core.search.regex": FEATURE_STATE_ON,
            "core.format": FEATURE_STATE_ON,
            "core.macros": FEATURE_STATE_ON,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_QUIET,
            "core.watch_folder": FEATURE_STATE_QUIET,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_ON,
            "core.keymap": FEATURE_STATE_ON,
            "core.ocr": FEATURE_STATE_ON,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
        },
    ),
    "low_vision": FeatureProfile(
        id="low_vision",
        name=lazy_gettext("Low Vision"),
        description=lazy_gettext(
            "Higher contrast, larger reading aids, and friendly inspection tools."
        ),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_ON,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_ON,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_ON,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_QUIET,
            "core.ocr": FEATURE_STATE_ON,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
        },
    ),
    "braille_screen_reader_power_user": FeatureProfile(
        id="braille_screen_reader_power_user",
        name=lazy_gettext("Braille and Screen Reader Power User"),
        description=lazy_gettext(
            "Screen-reader-friendly navigation with advanced text tools surfaced calmly."
        ),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_QUIET,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_ON,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_ON,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_ON,
            "core.ocr": FEATURE_STATE_ON,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
        },
    ),
    PROFILE_ACCESSIBILITY_PROFESSIONAL: FeatureProfile(
        id=PROFILE_ACCESSIBILITY_PROFESSIONAL,
        name=lazy_gettext("Accessibility Professional"),
        description=lazy_gettext("Reading, inspection, trust, and accessibility diagnostics."),
        states={
            "core.search.regex": FEATURE_STATE_QUIET,
            "core.format": FEATURE_STATE_QUIET,
            "core.macros": FEATURE_STATE_QUIET,
            "core.links": FEATURE_STATE_ON,
            "core.read_aloud": FEATURE_STATE_ON,
            "core.voice_commands": FEATURE_STATE_ON,
            "core.watch_folder": FEATURE_STATE_ON,
            "core.analysis": FEATURE_STATE_ON,
            "core.shell": FEATURE_STATE_QUIET,
            "core.keymap": FEATURE_STATE_ON,
            "core.ocr": FEATURE_STATE_ON,
            "core.intellisense": FEATURE_STATE_QUIET,
            "future.cleanup": FEATURE_STATE_QUIET,
        },
    ),
    PROFILE_FULL_QUILL: FeatureProfile(
        id=PROFILE_FULL_QUILL,
        name=lazy_gettext("Full Quill"),
        description=lazy_gettext("Everything visible, including advanced and experimental paths."),
        states={feature_id: FEATURE_STATE_ON for feature_id in FEATURE_DEFINITIONS},
    ),
    PROFILE_QUILLLITE: FeatureProfile(
        id=PROFILE_QUILLLITE,
        name=lazy_gettext("QUILL Lite"),
        description=lazy_gettext(
            "QUILL with QUILL Lite's nine menus and nothing else: a plain-text "
            "editor with rich text, spelling, the line tools and the clipboard, "
            "and none of the writing environment around them."
        ),
        states=dict.fromkeys(_QUILLLITE_OFF, FEATURE_STATE_OFF),
        # The half a list of menus cannot say: QUILL Lite makes a plain text
        # document on Ctrl+N, so this profile does too (bad.md P2.4).
        settings=(("default_new_document_format", "txt"),),
    ),
}


DEFAULT_PROFILE_ID = PROFILE_ESSENTIAL


def features_path() -> Path:
    return app_data_dir() / "features.json"


QPF_EXTENSION = ".qpf"

#: The only ``schema_version`` :meth:`FeatureManager.import_profile_data` reads.
PROFILE_SCHEMA_VERSION = 1


class FeatureProfileImportError(CodedError, ValueError):
    """A feature profile document that cannot be imported (#3039).

    A ``ValueError`` so the import command's existing ``except`` clause turns
    it into "Could not read a feature profile" rather than a crash.
    """

    code = "QUILL-CORE-FEATURES-BAD-PROFILE"


def export_feature_profile_file(manager: FeatureManager, path: Path) -> None:
    """Write a manager's profile and feature-flag state to a ``.qpf`` file.

    The on-disk shape is the versioned mapping produced by
    :meth:`FeatureManager.export_profile_data`, so a power user or
    administrator can pre-tune which features are on before first run.
    """

    write_json_atomic(path, manager.export_profile_data())


def import_feature_profile_file(manager: FeatureManager, path: Path) -> list[str]:
    """Apply a ``.qpf`` profile file to ``manager`` and persist the result.

    Returns a list of human-readable warnings for anything that was ignored
    (for example an unknown profile id). Raises ``ValueError`` when the file is
    missing, empty, or not a supported profile document.
    """

    return manager.import_profile_data(read_profile_file(path))


def reset_feature_profile_store() -> None:
    manager = FeatureManager.load()
    manager.reset_to_essential_profile()


def feature_for_command(command_id: str) -> str:
    explicit = COMMAND_FEATURE_MAP
    if command_id in explicit:
        return explicit[command_id]
    if command_id.startswith(DEVELOPER_COMMAND_PREFIXES) or command_id in DEVELOPER_COMMANDS:
        return "core.developer"
    if command_id.startswith("tools.read_aloud"):
        return "core.read_aloud"
    if command_id.startswith("tools.shell"):
        return "core.shell"
    if command_id.startswith("tools."):
        return "core.help"
    if command_id.startswith("github."):
        return "core.github_remote"
    if command_id.startswith("wordpress."):
        return "core.wordpress"
    if command_id.startswith("forms."):
        return "core.forms"
    if command_id.startswith("format.") or command_id.startswith("edit.sort_"):
        return "core.format"
    if command_id.startswith("edit."):
        return "core.edit"
    if command_id.startswith("file."):
        return "core.file"
    if command_id.startswith("navigate."):
        return "core.navigate"
    if command_id.startswith("view."):
        return "core.view"
    if command_id.startswith("window."):
        return "core.window"
    if command_id.startswith("help."):
        return "core.help"
    return "core.app"


def transitive_dependencies(feature_id: str) -> frozenset[str]:
    """Every feature ``feature_id`` (transitively) depends on. Cycle-safe.

    Used by the remote kill switch so that locking a feature also locks
    everything that cannot work without it: a feature is effectively locked
    when it, or any feature in this set, is locked.
    """
    seen: set[str] = set()
    stack = [feature_id]
    while stack:
        current = stack.pop()
        definition = FEATURE_DEFINITIONS.get(current)
        if definition is None:
            continue
        for dependency in definition.dependencies:
            if dependency not in seen:
                seen.add(dependency)
                stack.append(dependency)
    return frozenset(seen)


def find_feature(feature_name: str) -> FeatureDefinition | None:
    key = feature_name.strip().lower()
    feature_id = FEATURE_ALIASES.get(key)
    if feature_id is not None:
        return FEATURE_DEFINITIONS.get(feature_id)
    for feature in FEATURE_DEFINITIONS.values():
        if key in feature.id.lower() or key in feature.name.lower():
            return feature
    return None


def _normalize_states(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    states: dict[str, str] = {}
    for feature_id, state in raw.items():
        if not isinstance(feature_id, str) or not isinstance(state, str):
            continue
        normalized_state = state.strip().lower()
        if normalized_state not in {FEATURE_STATE_ON, FEATURE_STATE_QUIET, FEATURE_STATE_OFF}:
            continue
        if feature_id not in FEATURE_DEFINITIONS:
            continue
        states[feature_id] = normalized_state
    return states


@dataclass(slots=True)
class FeatureManager:
    active_profile_id: str = DEFAULT_PROFILE_ID
    previous_profile_id: str | None = None
    overrides: dict[str, str] = field(default_factory=dict)
    show_quiet_features: bool = True
    #: Feature ids proven by a redeemed, signed unlock code
    #: (:mod:`quill.core.unlock_codes`). Populated at load time and refreshed
    #: after a successful redemption; an unlocked id escapes its definition's
    #: ``locked_off`` gate -- that override is the entire point of a code.
    unlocked_feature_ids: frozenset[str] = frozenset()
    #: What a companion app *is* (:meth:`grant_product_features`). On in that
    #: process whatever the profile says: the profile is the editor's, shared
    #: on disk, and a writer who turned remote files off in QUILL has not asked
    #: Quill GitHub to stop being GitHub.
    _product_feature_ids: frozenset[str] = field(
        default=frozenset(), init=False, repr=False, compare=False
    )
    #: features.json could not be read at load, so save() must not replace it (#2643).
    _store_unreadable: bool = field(default=False, init=False, repr=False, compare=False)

    @staticmethod
    def _load_unlocked_feature_ids() -> frozenset[str]:
        try:
            from quill.core.unlock_codes import UnlockCodeStore
        except Exception:  # noqa: BLE001 - the signing extra (PyNaCl) is optional
            return frozenset()
        try:
            return UnlockCodeStore.load().unlocked_feature_ids()
        except Exception:  # noqa: BLE001 - a bad store must never block startup
            return frozenset()

    @classmethod
    def load(cls, *, persistent: bool = True) -> FeatureManager:
        if not persistent:
            return cls()
        raw, savable = read_features_store(features_path())
        manager = cls._from_raw(raw)
        manager._store_unreadable = not savable
        return manager

    @classmethod
    def _from_raw(cls, raw: dict[str, Any]) -> FeatureManager:
        active_profile_id = str(raw.get("active_profile_id", DEFAULT_PROFILE_ID))
        if active_profile_id not in PROFILE_DEFINITIONS:
            active_profile_id = DEFAULT_PROFILE_ID
        previous_profile_id = str(raw.get("previous_profile_id", "")) or None
        if previous_profile_id not in PROFILE_DEFINITIONS:
            previous_profile_id = None
        overrides = _normalize_states(raw.get("overrides"))
        show_quiet_features = coerce_bool(raw.get("show_quiet_features"), True)
        return cls(
            active_profile_id=active_profile_id,
            previous_profile_id=previous_profile_id,
            overrides=overrides,
            show_quiet_features=show_quiet_features,
            unlocked_feature_ids=cls._load_unlocked_feature_ids(),
        )

    def grant_product_features(self, feature_ids: Iterable[str]) -> None:
        """Mark the features a companion app *is* as enabled in this process.

        The release gate (``FeatureDefinition.released=False``, #1340) exists
        to keep unreleased features out of public *QUILL* builds. A standalone
        app built around one of those features -- Quill Radio and
        ``core.radio`` -- must not gate itself off: doing so silently killed
        the recording scheduler, missed-recording reports, the wake task, and
        every palette command in public builds. In-memory only: ``save()``
        never persists this, and safety locks (``feature_lock``) still apply
        on top.

        Since 2026-12-25 the grant also outranks the profile, because Quill
        GitHub and QuillPress read the same ``features.json`` QUILL writes: a
        profile that turns GitHub or remote files off must not empty their
        palettes. Name a feature's dependencies in the grant where a profile
        can turn those off too.
        """
        granted = frozenset(feature_ids)
        self.unlocked_feature_ids = frozenset(self.unlocked_feature_ids | granted)
        self._product_feature_ids = frozenset(self._product_feature_ids | granted)

    def save(self) -> None:
        if self._store_unreadable:
            raise refused_save(features_path())
        write_json_atomic(
            features_path(),
            {
                "active_profile_id": self.active_profile_id,
                "previous_profile_id": self.previous_profile_id,
                "overrides": self.overrides,
                "show_quiet_features": self.show_quiet_features,
            },
            base=app_data_dir(),
        )

    @property
    def active_profile(self) -> FeatureProfile:
        return PROFILE_DEFINITIONS[self.active_profile_id]

    def dependency_chain(self, feature_id: str) -> tuple[str, ...]:
        dependency_ids: list[str] = []
        feature = FEATURE_DEFINITIONS.get(feature_id)
        if feature is None:
            return ()
        for dependency_id in feature.dependencies:
            dependency_ids.append(dependency_id)
            dependency_ids.extend(self.dependency_chain(dependency_id))
        seen: set[str] = set()
        ordered: list[str] = []
        for dependency_id in dependency_ids:
            if dependency_id in seen:
                continue
            seen.add(dependency_id)
            ordered.append(dependency_id)
        return tuple(ordered)

    def state_for(self, feature_id: str) -> str:
        return self._effective_state(feature_id, self.active_profile, self.overrides)

    def _effective_state(
        self, feature_id: str, profile: FeatureProfile, overrides: dict[str, str]
    ) -> str:
        """The state ``feature_id`` has under ``profile`` with ``overrides``.

        The one place the precedence lives (#3038): ``state_for`` asks it about
        the active profile, and Preview and Compare ask it about a profile that
        is not active yet -- so neither can promise a feature that the switch
        will leave off because it is default-off, locked off or unreleased.
        """
        definition = FEATURE_DEFINITIONS.get(feature_id)
        if definition is None:
            return FEATURE_STATE_OFF
        if definition.locked_on or feature_id in self._product_feature_ids:
            return FEATURE_STATE_ON
        if definition.is_locked_off:
            # ``is_locked_off`` covers both a permanently locked feature and one
            # that is merely unreleased in this build (see FeatureDefinition).
            # A redeemed, signature-verified unlock code is the one sanctioned
            # way past locked_off (Help > Redeem Unlock Code...).
            if feature_id in self.unlocked_feature_ids:
                return FEATURE_STATE_ON
            return FEATURE_STATE_OFF
        if feature_id in overrides:
            return overrides[feature_id]
        fallback = FEATURE_STATE_OFF if definition.default_off else FEATURE_STATE_ON
        return profile.states.get(feature_id, fallback)

    def is_available(self, feature_id: str) -> bool:
        """Whether a user could turn ``feature_id`` on in this build.

        False when the feature, or anything it depends on, is locked off (or
        unreleased) and no unlock code or product grant has opened it.
        """
        for candidate in (feature_id, *self.dependency_chain(feature_id)):
            definition = FEATURE_DEFINITIONS.get(candidate)
            if definition is None:
                return False
            if definition.is_locked_off and candidate not in self.unlocked_feature_ids:
                return False
        return True

    def is_withheld(self, feature_id: str) -> bool:
        """Whether this build holds ``feature_id`` back altogether.

        True when it, or anything it depends on, is locked off or unreleased
        and no unlock code or product grant has opened it. An id the catalogue
        does not define is not withheld: it is somebody else's, a Quillin's.
        """
        return feature_id in FEATURE_DEFINITIONS and not self.is_available(feature_id)

    def state_for_command(self, command_id: str) -> str:
        return self.state_for(feature_for_command(command_id))

    def is_enabled(self, feature_id: str) -> bool:
        if self.state_for(feature_id) == FEATURE_STATE_OFF:
            return False
        # FLAG-1: a feature whose dependency chain is not fully enabled stays
        # off, no matter how the dependency was turned off (profile or override).
        return all(
            self.state_for(dependency_id) != FEATURE_STATE_OFF
            for dependency_id in self.dependency_chain(feature_id)
        )

    def is_visible(self, feature_id: str) -> bool:
        if not self.is_enabled(feature_id):
            return False
        state = self.state_for(feature_id)
        return state == FEATURE_STATE_ON or (
            state == FEATURE_STATE_QUIET and self.show_quiet_features
        )

    def visible_commands(self, commands: list[Any]) -> list[Any]:
        return [command for command in commands if self.is_visible(command.feature_id)]

    def describe_feature(self, feature_name: str) -> str:
        feature = find_feature(feature_name)
        if feature is None:
            return f"No feature named {feature_name!r} was found."
        state = self.state_for(feature.id)
        profile = self.active_profile
        reason = "This feature is on."
        if state == FEATURE_STATE_QUIET:
            reason = "This feature is quiet in the current profile."
        elif state == FEATURE_STATE_OFF:
            reason = f"This feature is off in the {profile.name} profile."
        if self.is_withheld(feature.id):  # no profile turns it on: say so
            reason = "This feature is not part of this version of QUILL."
        return (
            f"Feature: {feature.name}\n"
            f"ID: {feature.id}\n"
            f"State: {state}\n"
            f"Profile: {profile.name}\n"
            f"Maturity: {feature.maturity}\n"
            f"Privacy: {feature.privacy}\n"
            f"{reason}"
        )

    def profile_summary(self) -> str:
        profile = self.active_profile
        return f"Profile: {profile.name}\n\n{profile.description}"

    def available_profiles(self) -> list[FeatureProfile]:
        return [PROFILE_DEFINITIONS[key] for key in PROFILE_DEFINITIONS]

    def change_profile_preview(self, target_profile_id: str) -> str:
        target = PROFILE_DEFINITIONS[target_profile_id]
        current = self.active_profile
        if target.id == current.id:
            return (
                f"{target.name} is already active.\n\n"
                "No switch was made because this profile is already in use."
            )
        turn_on: list[str] = []
        turn_quiet: list[str] = []
        turn_off: list[str] = []
        for feature_id, definition in FEATURE_DEFINITIONS.items():
            current_state = self.state_for(feature_id)
            # Switching clears overrides, so the target has none.
            target_state = self._effective_state(feature_id, target, {})
            if definition.locked_on:
                continue
            if current_state == target_state:
                continue
            if target_state == FEATURE_STATE_ON:
                turn_on.append(definition.name)
            elif target_state == FEATURE_STATE_QUIET:
                turn_quiet.append(definition.name)
            else:
                turn_off.append(definition.name)
        return (
            f"Switching from {current.name} to {target.name} will turn on "
            f"{len(turn_on)} features, make {len(turn_quiet)} features quiet, "
            f"and turn off {len(turn_off)} features.\n\n"
            + self._format_feature_lines("Turned on", turn_on)
            + self._format_feature_lines("Made quiet", turn_quiet)
            + self._format_feature_lines("Turned off", turn_off)
        ).rstrip()

    def compare_profiles(self, source_profile_id: str, target_profile_id: str) -> str:
        if source_profile_id not in PROFILE_DEFINITIONS:
            raise KeyError(source_profile_id)
        if target_profile_id not in PROFILE_DEFINITIONS:
            raise KeyError(target_profile_id)
        source = PROFILE_DEFINITIONS[source_profile_id]
        target = PROFILE_DEFINITIONS[target_profile_id]
        if source.id == target.id:
            return f"{source.name} and {target.name} are the same profile."
        changes: list[str] = []
        for feature_id, definition in FEATURE_DEFINITIONS.items():
            source_state = self._effective_state(feature_id, source, {})
            target_state = self._effective_state(feature_id, target, {})
            if definition.locked_on or source_state == target_state:
                continue
            changes.append(f"- {definition.name}: {source_state} -> {target_state}")
        if not changes:
            return f"{source.name} and {target.name} have the same effective feature states."
        return f"Comparing {source.name} to {target.name}\n\n" + "\n".join(changes)

    def enable_feature(self, feature_id: str) -> list[str]:
        if feature_id not in FEATURE_DEFINITIONS:
            raise KeyError(feature_id)
        if not self.is_available(feature_id):
            # #3038: an override cannot get past locked_off, so writing one
            # would only let the caller announce a change that never happened.
            return []
        affected: list[str] = []
        for dependency_id in self.dependency_chain(feature_id):
            if self.state_for(dependency_id) == FEATURE_STATE_ON:
                continue
            self.overrides[dependency_id] = FEATURE_STATE_ON
            affected.append(dependency_id)
        if (
            not FEATURE_DEFINITIONS[feature_id].locked_on
            and self.state_for(feature_id) != FEATURE_STATE_ON
        ):
            self.overrides[feature_id] = FEATURE_STATE_ON
            affected.append(feature_id)
        self.save()
        return affected

    def disable_feature(self, feature_id: str) -> list[str]:
        if feature_id not in FEATURE_DEFINITIONS:
            raise KeyError(feature_id)
        definition = FEATURE_DEFINITIONS[feature_id]
        if definition.locked_on:
            return []
        affected: list[str] = []
        for dependent_id, dependent in FEATURE_DEFINITIONS.items():
            if feature_id not in dependent.dependencies:
                continue
            if self.state_for(dependent_id) == FEATURE_STATE_OFF:
                continue
            self.overrides[dependent_id] = FEATURE_STATE_OFF
            affected.append(dependent_id)
        self.overrides[feature_id] = FEATURE_STATE_OFF
        affected.append(feature_id)
        self.save()
        return affected

    def set_feature_enabled(self, feature_id: str, enabled: bool) -> list[str]:
        """Turn a single feature on or off, resolving dependencies.

        Returns the feature ids whose effective state changed (including the
        target feature). Enabling a feature also enables what it needs;
        disabling one also turns off the features that depend on it.
        """
        if enabled:
            return self.enable_feature(feature_id)
        return self.disable_feature(feature_id)

    def describe_feature_toggle(
        self, feature_id: str, enabled: bool, affected: Sequence[str]
    ) -> str:
        """Build a screen-reader announcement for a single feature toggle.

        ``affected`` is the list returned by :meth:`set_feature_enabled` and
        is expected to include ``feature_id`` itself when a change occurred.
        """
        definition = FEATURE_DEFINITIONS.get(feature_id)
        name = definition.name if definition is not None else feature_id
        if not affected and enabled and not self.is_available(feature_id):
            return f"{name} is not available in this build. It stays off."
        if not affected:
            return f"{name} is already {'on' if enabled else 'off'}."
        others = [
            FEATURE_DEFINITIONS[other_id].name
            for other_id in affected
            if other_id != feature_id and other_id in FEATURE_DEFINITIONS
        ]
        verb = "Turned on" if enabled else "Turned off"
        if not others:
            return f"{verb} {name}."
        count = len(others)
        noun = "feature" if count == 1 else "features"
        relation = "it needs" if enabled else "that need it"
        return f"{verb} {name} (and {count} {noun} {relation}: {', '.join(others)})."

    def switch_profile(self, target_profile_id: str) -> None:
        if target_profile_id not in PROFILE_DEFINITIONS:
            raise KeyError(target_profile_id)
        self.previous_profile_id = self.active_profile_id
        self.active_profile_id = target_profile_id
        self.overrides = {}
        self.save()

    def undo_last_profile_change(self) -> bool:
        if self.previous_profile_id is None:
            return False
        target = self.previous_profile_id
        self.previous_profile_id = self.active_profile_id
        self.active_profile_id = target
        self.overrides = {}
        self.save()
        return True

    def reset_to_essential_profile(self) -> None:
        self.previous_profile_id = self.active_profile_id
        self.active_profile_id = DEFAULT_PROFILE_ID
        self.overrides = {}
        self.save()

    def export_profile_data(self) -> dict[str, object]:
        return {
            "schema_version": PROFILE_SCHEMA_VERSION,
            "active_profile_id": self.active_profile_id,
            "previous_profile_id": self.previous_profile_id,
            "overrides": self.overrides,
            "show_quiet_features": self.show_quiet_features,
        }

    def import_profile_data(self, raw: object) -> list[str]:
        if not isinstance(raw, dict):
            raise FeatureProfileImportError("Profile import must be a JSON object.")
        # Checked before anything is read into self or saved: a refused
        # document must leave the manager and features.json exactly as they were.
        version = raw.get("schema_version")
        # ``bool`` is an ``int`` subclass, and ``true`` is not a version.
        if not isinstance(version, int) or isinstance(version, bool):
            raise FeatureProfileImportError(
                "This is not a QUILL feature profile: "
                "its schema version is missing or not a number."
            )
        if version > PROFILE_SCHEMA_VERSION:
            raise FeatureProfileImportError(
                f"This feature profile was made by a newer QUILL (schema version {version}); "
                "update QUILL to import it."
            )
        if version != PROFILE_SCHEMA_VERSION:
            raise FeatureProfileImportError(f"Unsupported profile schema version {version}.")
        warnings: list[str] = []
        active_profile_id = str(raw.get("active_profile_id", DEFAULT_PROFILE_ID))
        if active_profile_id not in PROFILE_DEFINITIONS:
            warnings.append(f"Ignored unknown profile {active_profile_id!r}.")
            active_profile_id = DEFAULT_PROFILE_ID
        previous_profile_id = str(raw.get("previous_profile_id", "")) or None
        if previous_profile_id not in PROFILE_DEFINITIONS:
            previous_profile_id = None
        overrides = _normalize_states(raw.get("overrides"))
        show_quiet_features = coerce_bool(raw.get("show_quiet_features"), True)
        self.active_profile_id = active_profile_id
        self.previous_profile_id = previous_profile_id
        self.overrides = {
            feature_id: state
            for feature_id, state in overrides.items()
            if not FEATURE_DEFINITIONS[feature_id].locked_on
        }
        self.show_quiet_features = show_quiet_features
        self._enforce_dependencies()
        self.save()
        return warnings

    def _enforce_dependencies(self) -> None:
        for feature_id, state in list(self.overrides.items()):
            if state != FEATURE_STATE_ON:
                continue
            for dependency_id in self.dependency_chain(feature_id):
                if FEATURE_DEFINITIONS[dependency_id].locked_on:
                    continue
                self.overrides[dependency_id] = FEATURE_STATE_ON

    def health_report(self, commands: list[Any]) -> str:
        missing = [command.id for command in commands if not command.feature_id]
        # #3039: a mistyped feature id is exactly what a health check is for,
        # so it is reported rather than raised as a KeyError.
        unknown = [
            f"{command.id} ({command.feature_id})"
            for command in commands
            if command.feature_id and command.feature_id not in FEATURE_DEFINITIONS
        ]
        disabled_required = [
            command.id
            for command in commands
            if command.feature_id in FEATURE_DEFINITIONS
            and self.state_for(command.feature_id) == FEATURE_STATE_OFF
            and FEATURE_DEFINITIONS[command.feature_id].locked_on
        ]
        lines = [
            "Feature profile health check",
            f"Active profile: {self.active_profile.name}",
            f"Visible feature definitions: {len(FEATURE_DEFINITIONS)}",
            f"Commands without a feature mapping: {len(missing)}",
            f"Commands with an unknown feature ID: {len(unknown)}",
            f"Locked features disabled: {len(disabled_required)}",
        ]
        if missing:
            lines.append("")
            lines.append("Unmapped commands:")
            lines.extend(f"- {command_id}" for command_id in missing)
        if unknown:
            lines.append("")
            lines.append("Commands with an unknown feature ID:")
            lines.extend(f"- {entry}" for entry in unknown)
        if disabled_required:
            lines.append("")
            lines.append("Locked commands turned off:")
            lines.extend(f"- {command_id}" for command_id in disabled_required)
        if not missing and not unknown and not disabled_required:
            lines.append("")
            lines.append("No coverage problems found.")
        return "\n".join(lines)

    @staticmethod
    def _format_feature_lines(label: str, items: list[str]) -> str:
        if not items:
            return ""
        return f"{label}:\n" + "\n".join(f"- {item}" for item in items) + "\n\n"
