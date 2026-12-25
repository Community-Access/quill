from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import paths
from quill.core.commands import CommandRegistry
from quill.core.features import (
    FEATURE_DEFINITIONS,
    FEATURE_STATE_OFF,
    FEATURE_STATE_ON,
    FEATURE_STATE_QUIET,
    PROFILE_ACCESSIBILITY_PROFESSIONAL,
    PROFILE_DEFINITIONS,
    PROFILE_DEVELOPER_POWER_TEXT,
    PROFILE_ESSENTIAL,
    PROFILE_FULL_QUILL,
    FeatureManager,
    export_feature_profile_file,
    feature_for_command,
    find_feature,
    import_feature_profile_file,
)


@pytest.fixture(autouse=True)
def feature_data_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    data_dir = fake_home / "quill-data"
    monkeypatch.setattr(paths, "_DEV_BUILD", True)
    monkeypatch.setattr(paths.Path, "home", classmethod(lambda cls: fake_home))
    monkeypatch.setenv("QUILL_DATA_DIR", str(data_dir))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("QUILL_PORTABLE_ROOT", raising=False)
    return data_dir


def test_feature_mapping_infers_command_groups() -> None:
    assert feature_for_command("edit.find") == "core.search"
    assert feature_for_command("edit.replace") == "core.search"
    assert feature_for_command("edit.replace_all") == "core.search.regex"
    assert feature_for_command("tools.read_aloud_start_pause") == "core.read_aloud"
    assert feature_for_command("tools.watch_folder_toggle") == "core.watch_folder"
    assert feature_for_command("tools.watch_folder_settings") == "core.watch_folder"
    assert feature_for_command("tools.watch_folder_status") == "core.watch_folder"
    assert feature_for_command("whisperer.model_manager") == "core.bw_transcription"
    assert feature_for_command("whisperer.model_status") == "core.bw_transcription"
    assert feature_for_command("whisperer.model_recommend") == "core.bw_transcription"
    assert feature_for_command("whisperer.check_faster_whisper") == "core.bw_transcription"
    assert feature_for_command("whisperer.provider_center") == "core.bw_providers"
    assert feature_for_command("whisperer.provider_status") == "core.bw_providers"
    assert feature_for_command("whisperer.provider_recommend") == "core.bw_providers"
    assert feature_for_command("whisperer.provider_select") == "core.bw_providers"
    assert feature_for_command("whisperer.readiness_check") == "core.bw_insights"
    assert feature_for_command("whisperer.capability_matrix") == "core.bw_insights"
    assert feature_for_command("whisperer.download_queue") == "core.bw_insights"
    assert feature_for_command("tools.announcement_backend") == "core.accessibility"
    assert feature_for_command("tools.announcement_trace_toggle") == "core.accessibility"
    assert feature_for_command("format.insert_table") == "core.format"
    # Key-press Word Prediction is in every profile (intellisense plan, decision 1).
    assert feature_for_command("edit.word_prediction") == "core.edit"
    assert feature_for_command("help.open_logs_folder") == "core.help"
    assert feature_for_command("help.open_diagnostics_folder") == "core.help"
    assert feature_for_command("tools.yaml_structure_editor") == "core.format"
    assert feature_for_command("tools.ai_assistant") == "future.ai"
    assert feature_for_command("tools.ai_rewrite_selection") == "future.ai"
    assert feature_for_command("tools.ai_summarize_selection") == "future.ai"
    assert feature_for_command("tools.ai_continue_writing") == "future.ai"
    assert feature_for_command("tools.ai_fix_grammar") == "future.ai"
    assert feature_for_command("tools.run_python") == "future.ai"


def test_feature_mapping_returns_nested_feature_id() -> None:
    """Regression for #346: feature_for_command must pass through the nested
    feature id that the COMMAND_FEATURE_MAP declares verbatim. Downstream
    consumers (find_feature / FeatureManager) match against the literal id
    in FEATURE_DEFINITIONS, so a nested id with an internal dot must
    survive the round-trip without truncation."""
    # The typescript-console command maps to a sub-feature of developer_console.
    nested = feature_for_command("tools.open_typescript_console")
    assert nested == "core.developer_console.typescript"

    # find_feature must resolve the nested id back to its own definition
    # (not the parent core.developer_console).
    feature = find_feature(nested)
    assert feature is not None
    assert feature.id == "core.developer_console.typescript"
    assert "typescript" in feature.name.lower()
    # The nested feature must declare its parent dependency so a state
    # change propagates correctly.
    assert "core.developer_console" in feature.dependencies


def test_feature_manager_respects_profile_state() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    assert manager.state_for("core.file") == FEATURE_STATE_ON
    assert manager.state_for("core.search.regex") == FEATURE_STATE_OFF
    assert manager.state_for("future.ai") == FEATURE_STATE_QUIET


def test_casual_writer_is_a_focused_just_write_profile() -> None:
    """#890: Casual Writer turns off power/AI/review/remote/developer surfaces
    (an unlisted feature defaults to ON, so each must be named), while keeping
    the write/format/print/send core -- and all screen-reader I/O -- available."""
    from quill.core.features import PROFILE_WRITER

    manager = FeatureManager(active_profile_id=PROFILE_WRITER)

    # Explicitly off: not part of "write, format, print, send".
    for off_feature in (
        "future.ai",
        "future.ai_menu_top_level",
        "core.glow",
        "core.remote",
        "core.github_remote",
        "core.developer_console",
        "core.emmet",
        "core.watch_folder",
        "core.analysis",
        "core.notebook",
    ):
        assert manager.state_for(off_feature) == FEATURE_STATE_OFF, off_feature

    # Core writing stays on.
    assert manager.state_for("core.editor") == FEATURE_STATE_ON
    assert manager.state_for("core.file") == FEATURE_STATE_ON
    assert manager.state_for("core.format") == FEATURE_STATE_ON

    # "Just write" must not mean "less accessible": screen-reader I/O stays.
    assert manager.state_for("core.voice_commands") == FEATURE_STATE_ON
    assert manager.state_for("core.braille") == FEATURE_STATE_ON  # ON by default, not stripped
    assert manager.state_for("core.read_aloud") != FEATURE_STATE_OFF
    assert manager.state_for("core.dictation") != FEATURE_STATE_OFF


def test_feature_manager_can_switch_profiles() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    preview = manager.change_profile_preview(PROFILE_DEVELOPER_POWER_TEXT)
    assert "Developer" in preview
    comparison = manager.compare_profiles(PROFILE_ESSENTIAL, PROFILE_DEVELOPER_POWER_TEXT)
    assert "Comparing Essential to Developer" in comparison
    manager.switch_profile(PROFILE_DEVELOPER_POWER_TEXT)
    assert manager.active_profile_id == PROFILE_DEVELOPER_POWER_TEXT


def test_change_profile_preview_reports_same_profile() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)

    preview = manager.change_profile_preview(PROFILE_ESSENTIAL)

    assert preview.startswith("Essential is already active.")
    assert "No switch was made because this profile is already in use." in preview


def test_feature_manager_undo_and_reset_profile() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    manager.switch_profile(PROFILE_DEVELOPER_POWER_TEXT)
    assert manager.undo_last_profile_change() is True
    assert manager.active_profile_id == PROFILE_ESSENTIAL
    manager.reset_to_essential_profile()
    assert manager.active_profile_id == PROFILE_ESSENTIAL


def test_feature_manager_finds_feature_by_alias() -> None:
    feature = find_feature("regex")
    assert feature is not None
    assert feature.id == "core.search.regex"


def test_no_ambiguous_feature_aliases() -> None:
    """Every id/name/alias must resolve to exactly one feature.

    A term claimed by two definitions makes ``find_feature`` order-dependent
    (last wins) and logs a warning on import; this guards against reintroducing
    such a collision (e.g. "abbreviation" / "text expansion" once mapped to both
    core.edit and core.abbreviations/core.emmet)."""
    from quill.core.feature_catalog import FEATURE_DEFINITIONS

    owners: dict[str, list[str]] = {}
    for feature in FEATURE_DEFINITIONS.values():
        for term in (feature.id, feature.name, *feature.aliases):
            owners.setdefault(term.lower(), []).append(feature.id)
    clashes = {term: ids for term, ids in owners.items() if len(set(ids)) > 1}
    assert not clashes, f"Ambiguous feature aliases (term -> feature ids): {clashes}"


def test_abbreviation_terms_resolve_to_the_abbreviations_feature() -> None:
    # Typed text expansion terms belong to the dedicated feature, not core.edit
    # (generic editing) or core.emmet (HTML/CSS markup expansion).
    for term in ("abbreviation", "abbreviations", "text expansion", "abbreviation expansion"):
        feature = find_feature(term)
        assert feature is not None and feature.id == "core.abbreviations", term
    # Emmet keeps its markup-specific terms.
    emmet = find_feature("emmet")
    assert emmet is not None and emmet.id == "core.emmet"


def test_feature_registry_includes_shipped_profiles() -> None:
    assert PROFILE_ESSENTIAL in PROFILE_DEFINITIONS
    assert PROFILE_DEVELOPER_POWER_TEXT in PROFILE_DEFINITIONS
    assert PROFILE_ACCESSIBILITY_PROFESSIONAL in PROFILE_DEFINITIONS
    assert PROFILE_FULL_QUILL in PROFILE_DEFINITIONS
    assert "reader_and_student" in PROFILE_DEFINITIONS
    assert "office_and_admin" in PROFILE_DEFINITIONS
    assert "low_vision" in PROFILE_DEFINITIONS
    assert "braille_screen_reader_power_user" in PROFILE_DEFINITIONS


def test_intellisense_feature_is_in_registry() -> None:
    assert "core.intellisense" in PROFILE_DEFINITIONS[PROFILE_FULL_QUILL].states


def test_old_publishing_flags_are_retired_in_favour_of_wordpress() -> None:
    # core.wordpress replaced future.publishing and future.publishing_read
    # (wordpress.md 15); neither may come back in a profile.
    for retired in ("future.publishing", "future.publishing_read"):
        assert retired not in FEATURE_DEFINITIONS
        for profile in PROFILE_DEFINITIONS.values():
            assert retired not in profile.states, profile.id


def test_feature_profile_import_and_export_roundtrip() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_DEVELOPER_POWER_TEXT)
    payload = manager.export_profile_data()
    payload["overrides"] = {"future.cleanup": "quiet", "core.profile": "off"}
    payload["schema_version"] = 1

    warnings = manager.import_profile_data(json.loads(json.dumps(payload)))

    assert warnings == []
    assert manager.active_profile_id == PROFILE_DEVELOPER_POWER_TEXT
    assert manager.state_for("future.cleanup") == FEATURE_STATE_QUIET
    assert manager.state_for("core.profile") == FEATURE_STATE_ON


def test_feature_profile_file_export_import_roundtrip(tmp_path: Path) -> None:
    source = FeatureManager(active_profile_id=PROFILE_DEVELOPER_POWER_TEXT)
    source.overrides = {"future.cleanup": "quiet"}
    path = tmp_path / "team.qpf"

    export_feature_profile_file(source, path)
    assert path.exists()

    target = FeatureManager()
    warnings = import_feature_profile_file(target, path)

    assert warnings == []
    assert target.active_profile_id == PROFILE_DEVELOPER_POWER_TEXT
    assert target.state_for("future.cleanup") == FEATURE_STATE_QUIET


def test_feature_profile_file_import_rejects_garbage(tmp_path: Path) -> None:
    path = tmp_path / "broken.qpf"
    path.write_text("not a profile", encoding="utf-8")

    target = FeatureManager()
    with pytest.raises(ValueError):
        import_feature_profile_file(target, path)


def test_feature_dependency_enforcement_turns_on_required_features() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    manager.overrides["core.search"] = FEATURE_STATE_OFF
    affected = manager.enable_feature("core.search.regex")

    assert "core.search" in affected
    assert manager.state_for("core.search") == FEATURE_STATE_ON
    assert manager.state_for("core.search.regex") == FEATURE_STATE_ON


def test_feature_dependency_enforcement_turns_off_dependents() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    affected = manager.disable_feature("core.search")

    assert "core.search" in affected
    assert "core.search.regex" in affected
    assert manager.state_for("core.search") == FEATURE_STATE_OFF
    assert manager.state_for("core.search.regex") == FEATURE_STATE_OFF


def test_set_feature_enabled_toggles_and_announces() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    manager.overrides["core.search"] = FEATURE_STATE_OFF

    affected = manager.set_feature_enabled("core.search.regex", True)
    assert "core.search" in affected
    assert manager.is_enabled("core.search.regex") is True
    announcement = manager.describe_feature_toggle("core.search.regex", True, affected)
    assert announcement.startswith("Turned on")
    assert "it needs" in announcement

    affected_off = manager.set_feature_enabled("core.search", False)
    assert "core.search" in affected_off
    assert "core.search.regex" in affected_off
    assert manager.is_enabled("core.search.regex") is False
    off_announcement = manager.describe_feature_toggle("core.search", False, affected_off)
    assert off_announcement.startswith("Turned off")
    assert "that need it" in off_announcement


def test_describe_feature_toggle_handles_no_change_and_solo() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)

    # Enabling an already-on feature reports no change.
    affected = manager.set_feature_enabled("core.search", True)
    assert affected == []
    assert manager.describe_feature_toggle("core.search", True, affected).endswith("is already on.")

    # A toggle that affects only the feature itself omits the dependency clause.
    solo = manager.describe_feature_toggle("core.search.regex", True, ["core.search.regex"])
    assert "(" not in solo
    assert solo.startswith("Turned on")


def test_feature_health_report_includes_coverage() -> None:
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None)
    registry.register("tools.read_aloud_start_pause", "Read Aloud", lambda: None)

    report = FeatureManager(active_profile_id=PROFILE_ACCESSIBILITY_PROFESSIONAL).health_report(
        registry.list()
    )

    assert "Feature profile health check" in report
    assert "No coverage problems found." in report or "Commands without a feature mapping" in report


def test_feature_with_off_dependency_stays_off_even_if_self_on() -> None:
    # FLAG-1: a dependent feature is effectively off when any feature in its
    # dependency chain is off, regardless of how the dependency was disabled.
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    # core.bw_providers -> core.bw_transcription -> core.dictation -> core.editor
    manager.overrides["core.dictation"] = FEATURE_STATE_OFF

    assert manager.state_for("core.bw_providers") == FEATURE_STATE_ON
    assert manager.is_enabled("core.bw_providers") is False
    assert manager.is_visible("core.bw_providers") is False
    assert manager.is_enabled("core.bw_transcription") is False


def test_visible_commands_hide_features_with_unmet_dependencies() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    registry = CommandRegistry()
    registry.register("tools.dictation_start", "Dictate", lambda: None, feature_id="core.dictation")
    registry.register(
        "whisperer.model_manager", "Models", lambda: None, feature_id="core.bw_transcription"
    )
    registry.register("edit.find", "Find", lambda: None, feature_id="core.search")

    manager.overrides["core.dictation"] = FEATURE_STATE_OFF
    visible_ids = {command.id for command in manager.visible_commands(registry.list())}

    assert "edit.find" in visible_ids
    assert "tools.dictation_start" not in visible_ids
    assert "whisperer.model_manager" not in visible_ids


def test_enabled_feature_with_all_dependencies_on_is_visible() -> None:
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)

    assert manager.is_enabled("core.navigate") is True
    assert manager.is_visible("core.navigate") is True


def test_voice_commands_is_unlocked_and_visible() -> None:
    # Hey QUILL Phase 1: core.voice_commands is surfaced (push-to-talk over the
    # offline speech stack). The runtime double-gate lives in
    # voice_commands_available (off by default via settings, off in Safe Mode).
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)

    assert manager.is_enabled("core.voice_commands") is True
    assert manager.is_visible("core.voice_commands") is True


def test_bits_whisperer_master_flag_is_locked_off() -> None:
    # QUILL Whisperer is deferred to QUILL 2.0; the master `core.bw_whisperer`
    # flag is locked off for 1.0, which hard-disables it and every bw_* feature
    # that depends on it, regardless of the active profile or any override.
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)

    assert manager.state_for("core.bw_whisperer") == FEATURE_STATE_OFF
    assert manager.is_enabled("core.bw_whisperer") is False
    assert manager.is_enabled("core.bw_transcription") is False
    assert manager.is_enabled("core.bw_providers") is False
    assert manager.is_visible("core.bw_transcription") is False

    # A locked-off flag cannot be turned on by a user override either.
    manager.overrides["core.bw_whisperer"] = FEATURE_STATE_ON
    assert manager.is_enabled("core.bw_whisperer") is False


def test_every_feature_id_referenced_in_main_frame_is_defined() -> None:
    # FLAG-2: every feature_id wired to a command surface must be a registered
    # FeatureDefinition, so no command is left orphaned to an unknown feature.
    import re
    from pathlib import Path

    from quill.core.features import FEATURE_DEFINITIONS

    # Command registration (the feature_id wiring) lives in
    # main_frame_commands.py (extracted from main_frame.py, CQ-1).
    source = (
        Path("quill/ui/main_frame.py").read_text(encoding="utf-8")
        + "\n"
        + Path("quill/ui/main_frame_commands.py").read_text(encoding="utf-8")
    )
    referenced = set(re.findall(r'feature_id="([^"]+)"', source))

    assert referenced, "expected main_frame to wire feature ids to commands"
    missing = sorted(fid for fid in referenced if fid not in FEATURE_DEFINITIONS)
    assert missing == [], f"command feature ids missing from FEATURE_DEFINITIONS: {missing}"


# -- unreleased (developer-build-only) features -----------------------------
# The editor-embedded Podcasts manager is built, but its companion app (Quill
# Cast) has not shipped, so a public 1.0.0 build must not surface it. The gate
# is the same one the companion apps use (``QUILL_DEV_BUILD=1``, via
# ``app_launcher.is_dev_build``); these tests pin both halves of it. The env
# var -- not ``paths._DEV_BUILD``, which the session-wide conftest fixture
# forces True -- is what the gate reads, so monkeypatching it is enough.


def _public_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)


def _developer_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")


def test_unreleased_features_are_the_ones_deliberately_held_back() -> None:
    from quill.core.feature_catalog import FEATURE_DEFINITIONS, UNRELEASED_FEATURE_IDS

    # Three editor features are held back from the public build, reachable only in
    # a developer build: the podcast manager (waits on the Quill Cast app), the
    # embedded Internet Radio (moved to the standalone Quill Radio app), and the
    # Book Library (moving to QUILL Social). The fourth is the companion apps'
    # top-level Quillins menu, hidden until the extension story is public --
    # the host still runs, so this hides a menu, not a capability. The fifth,
    # Connect YouTube Account (OAuth), waits on a different external gate: this
    # build's Google OAuth consent screen must pass Google's own verification
    # (or the signer be listed as a test user) before sign-in works for anyone.
    #
    # Four more left QUILL on 2026-12-25 (owner decision): everything GitHub
    # belongs to Quill GitHub, and WordPress, Forms and Form Payments belong to
    # QuillPress. Each app grants its own to itself (grant_product_features).
    assert UNRELEASED_FEATURE_IDS == frozenset({
        "core.podcasts",
        "core.radio",
        "core.library",
        "future.quillins_menu",
        "future.youtube_oauth",
        "core.github_remote",
        "core.wordpress",
        "core.forms",
        "core.forms_payments",
    })
    assert FEATURE_DEFINITIONS["core.podcasts"].released is False
    assert FEATURE_DEFINITIONS["core.radio"].released is False
    assert FEATURE_DEFINITIONS["core.library"].released is False
    assert FEATURE_DEFINITIONS["future.quillins_menu"].released is False
    assert FEATURE_DEFINITIONS["future.youtube_oauth"].released is False


def test_podcasts_is_locked_off_in_a_public_build(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_build(monkeypatch)
    for profile_id in PROFILE_DEFINITIONS:
        manager = FeatureManager(active_profile_id=profile_id)
        assert manager.state_for("core.podcasts") == FEATURE_STATE_OFF, profile_id
        assert manager.is_enabled("core.podcasts") is False, profile_id
        assert manager.is_visible("core.podcasts") is False, profile_id


def test_podcasts_cannot_be_enabled_by_a_user_in_a_public_build(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    manager.enable_feature("core.podcasts")
    assert manager.is_enabled("core.podcasts") is False
    # A hand-edited override in features.json is no way past the gate either.
    manager.overrides["core.podcasts"] = FEATURE_STATE_ON
    assert manager.state_for("core.podcasts") == FEATURE_STATE_OFF
    assert manager.is_enabled("core.podcasts") is False


def test_podcasts_is_hidden_from_manage_individual_features(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # MainFrame.open_individual_feature_toggles lists every definition that is
    # neither locked on nor locked off; the build gate must drop Podcasts from
    # that list exactly as a ``locked_off`` feature is dropped.
    from quill.core.feature_catalog import FEATURE_DEFINITIONS

    _public_build(monkeypatch)
    toggleable = {
        feature_id
        for feature_id, definition in FEATURE_DEFINITIONS.items()
        if not definition.locked_on and not definition.is_locked_off
    }
    assert "core.podcasts" not in toggleable
    assert "core.radio" not in toggleable  # now gated out of the public editor
    assert "core.library" not in toggleable  # gated too, moving to QUILL Social

    _developer_build(monkeypatch)
    toggleable_dev = {
        feature_id
        for feature_id, definition in FEATURE_DEFINITIONS.items()
        if not definition.locked_on and not definition.is_locked_off
    }
    assert "core.podcasts" in toggleable_dev
    assert "core.radio" in toggleable_dev  # a developer build keeps embedded radio
    assert "core.library" in toggleable_dev  # ...and the Book Library


def test_internet_radio_is_locked_off_in_a_public_build(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_build(monkeypatch)
    for profile_id in PROFILE_DEFINITIONS:
        manager = FeatureManager(active_profile_id=profile_id)
        assert manager.state_for("core.radio") == FEATURE_STATE_OFF, profile_id
        assert manager.is_enabled("core.radio") is False, profile_id
        assert manager.is_visible("core.radio") is False, profile_id


def test_internet_radio_is_available_in_a_developer_build(monkeypatch: pytest.MonkeyPatch) -> None:
    _developer_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    assert manager.is_enabled("core.radio") is True
    # A developer build keeps the Book Library too.
    assert manager.is_enabled("core.library") is True


def test_developer_build_restores_podcasts(monkeypatch: pytest.MonkeyPatch) -> None:
    _developer_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    # Podcasts is not listed in the Essential profile, and an unlisted feature
    # defaults to ON -- the behaviour a developer build keeps.
    assert manager.state_for("core.podcasts") == FEATURE_STATE_ON
    assert manager.is_enabled("core.podcasts") is True
    assert manager.is_visible("core.podcasts") is True


def test_book_library_is_locked_off_in_a_public_build(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_build(monkeypatch)
    for profile_id in PROFILE_DEFINITIONS:
        manager = FeatureManager(active_profile_id=profile_id)
        assert manager.state_for("core.library") == FEATURE_STATE_OFF, profile_id
        assert manager.is_enabled("core.library") is False, profile_id
        assert manager.is_visible("core.library") is False, profile_id


def test_podcast_commands_are_not_visible_in_the_palette(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_build(monkeypatch)
    registry = CommandRegistry()
    registry.register(
        "podcasts.open_manager",
        "Podcasts: Open Manager...",
        lambda: None,
        feature_id="core.podcasts",
    )
    registry.register(
        "radio.browse",
        "Radio: Browse Stations...",
        lambda: None,
        feature_id="core.radio",
    )
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    visible = {command.id for command in registry.list(manager)}
    assert "podcasts.open_manager" not in visible
    assert "radio.browse" not in visible  # Internet Radio is gated out of the editor too


# -- the standalone apps and the release gate -------------------------------
# The gate above keeps unreleased features out of public *QUILL* builds. The
# companion app that IS the feature must escape it, or a public Quill Radio
# ships with no recording scheduler, no wake task, and an empty palette --
# exactly what the 3.0.0 release candidate did until caught. ``grant_product_features`` is
# the sanctioned escape: in-memory, never persisted, safety locks untouched.


def test_a_product_grant_enables_a_locked_off_feature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    assert manager.is_enabled("core.radio") is False
    manager.grant_product_features({"core.radio"})
    assert manager.is_enabled("core.radio") is True
    assert manager.is_visible("core.radio") is True
    # The grant is this process's, not the editor's: nothing else opens up.
    assert manager.is_enabled("core.podcasts") is False


def test_a_product_grant_is_never_persisted(
    feature_data_env: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager()
    manager.grant_product_features({"core.radio"})
    manager.save()
    reloaded = FeatureManager.load()
    assert "core.radio" not in reloaded.unlocked_feature_ids
    assert reloaded.is_enabled("core.radio") is False


def test_the_radio_and_cast_apps_grant_their_own_feature() -> None:
    """The wiring half: each standalone app claims the feature it is built
    around, right after the shell comes up. Source-pinned (constructing the
    frames needs a display); the enforcement half is the grant tests above."""
    for module, feature_id in (
        ("quill/apps/radio.py", "core.radio"),
        ("quill/apps/podcasts.py", "core.podcasts"),
    ):
        source = (Path(__file__).parents[3] / module).read_text(encoding="utf-8")
        assert f'grant_product_features({{"{feature_id}"}})' in source, module


# -- #3038: preview, compare and enable report EFFECTIVE states --------------
# Preview and Compare used to fall back to "on" for every feature a profile
# does not list, ignoring default_off, locked_off and the release gate, so a
# public build's preview promised Internet Radio, Podcasts and the Whisperer.
# And enable_feature wrote an override for a locked-off feature and reported it
# as turned on while state_for kept it off.


def _preview_sections(preview: str) -> dict[str, set[str]]:
    sections: dict[str, set[str]] = {"Turned on": set(), "Made quiet": set(), "Turned off": set()}
    current: str | None = None
    for line in preview.splitlines():
        if line.endswith(":") and line[:-1] in sections:
            current = line[:-1]
        elif line.startswith("- ") and current is not None:
            sections[current].add(line[2:])
        elif not line.strip():
            current = None
    return sections


def _effective_states(manager: FeatureManager) -> dict[str, str]:
    return {feature_id: manager.state_for(feature_id) for feature_id in FEATURE_DEFINITIONS}


def _actual_changes(manager: FeatureManager, target_profile_id: str) -> dict[str, set[str]]:
    before = _effective_states(manager)
    applied = FeatureManager(
        active_profile_id=manager.active_profile_id,
        overrides=dict(manager.overrides),
        unlocked_feature_ids=manager.unlocked_feature_ids,
    )
    applied.switch_profile(target_profile_id)
    after = _effective_states(applied)
    label = {
        FEATURE_STATE_ON: "Turned on",
        FEATURE_STATE_QUIET: "Made quiet",
        FEATURE_STATE_OFF: "Turned off",
    }
    changes: dict[str, set[str]] = {"Turned on": set(), "Made quiet": set(), "Turned off": set()}
    for feature_id, state in after.items():
        if state != before[feature_id]:
            changes[label[state]].add(FEATURE_DEFINITIONS[feature_id].name)
    return changes


@pytest.mark.parametrize("dev_build", [False, True], ids=["public", "developer"])
def test_change_profile_preview_matches_what_switching_actually_changes(
    monkeypatch: pytest.MonkeyPatch, dev_build: bool
) -> None:
    if dev_build:
        _developer_build(monkeypatch)
    else:
        _public_build(monkeypatch)
    for source_id in PROFILE_DEFINITIONS:
        for target_id in PROFILE_DEFINITIONS:
            if source_id == target_id:
                continue
            manager = FeatureManager(active_profile_id=source_id)
            expected = _actual_changes(manager, target_id)
            preview = manager.change_profile_preview(target_id)
            assert _preview_sections(preview) == expected, (source_id, target_id)


def test_change_profile_preview_accounts_for_overrides_the_switch_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    manager.overrides["core.search.regex"] = FEATURE_STATE_ON
    preview = manager.change_profile_preview(PROFILE_FULL_QUILL)
    assert _preview_sections(preview) == _actual_changes(manager, PROFILE_FULL_QUILL)


def test_preview_never_promises_default_off_or_locked_off_features(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.features import PROFILE_WRITER

    _public_build(monkeypatch)
    to_writer = _preview_sections(
        FeatureManager(active_profile_id=PROFILE_ESSENTIAL).change_profile_preview(PROFILE_WRITER)
    )
    assert "Developer Tools" not in to_writer["Turned on"]
    to_full = _preview_sections(
        FeatureManager(active_profile_id=PROFILE_ESSENTIAL).change_profile_preview(
            PROFILE_FULL_QUILL
        )
    )
    for feature_id in ("core.bw_whisperer", "core.third_party_plugins", "core.radio"):
        assert FEATURE_DEFINITIONS[feature_id].name not in to_full["Turned on"], feature_id


def test_compare_profiles_reports_effective_states(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_build(monkeypatch)
    for source_id in PROFILE_DEFINITIONS:
        for target_id in PROFILE_DEFINITIONS:
            if source_id == target_id:
                continue
            source = _effective_states(FeatureManager(active_profile_id=source_id))
            target = _effective_states(FeatureManager(active_profile_id=target_id))
            expected = {
                f"- {FEATURE_DEFINITIONS[fid].name}: {source[fid]} -> {target[fid]}"
                for fid in FEATURE_DEFINITIONS
                if source[fid] != target[fid]
            }
            comparison = FeatureManager().compare_profiles(source_id, target_id)
            listed = {line for line in comparison.splitlines() if line.startswith("- ")}
            assert listed == expected, (source_id, target_id)


@pytest.mark.parametrize(
    "feature_id",
    ["core.radio", "core.podcasts", "core.bw_whisperer", "core.bw_transcription"],
)
def test_enabling_a_locked_off_feature_is_refused_not_reported_as_success(
    monkeypatch: pytest.MonkeyPatch, feature_id: str
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)

    affected = manager.set_feature_enabled(feature_id, True)

    assert affected == []
    assert manager.overrides == {}
    assert manager.is_enabled(feature_id) is False
    announcement = manager.describe_feature_toggle(feature_id, True, affected)
    assert not announcement.startswith("Turned on")
    assert "is already on" not in announcement
    assert "not available" in announcement


def test_an_unlocked_feature_can_still_be_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_ESSENTIAL)
    manager.grant_product_features({"core.radio"})
    assert manager.set_feature_enabled("core.radio", True) == []
    assert manager.is_enabled("core.radio") is True
    assert manager.describe_feature_toggle("core.radio", True, []).endswith("is already on.")


# -- #3039: a bad profile schema version is refused before anything changes --
# ``int(raw.get("schema_version", 0))`` raised TypeError for null or a list and
# OverflowError for 1e999, neither of which the import caller catches; and the
# health report raised KeyError for a command with a mistyped feature id.

_BAD_SCHEMA_VERSIONS: list[object] = [
    None,
    [],
    {},
    "1",
    "one",
    1.0,
    float("inf"),
    True,
    0,
    2,
    99,
]


@pytest.mark.parametrize("version", _BAD_SCHEMA_VERSIONS, ids=repr)
def test_import_profile_data_rejects_bad_schema_versions_without_mutating(
    feature_data_env: Path, version: object
) -> None:
    from quill.core.error_codes import CodedError
    from quill.core.features import FeatureProfileImportError, features_path

    manager = FeatureManager(active_profile_id=PROFILE_DEVELOPER_POWER_TEXT)
    manager.overrides = {"future.cleanup": FEATURE_STATE_QUIET}
    manager.save()
    saved = features_path().read_bytes()
    before = manager.export_profile_data()

    payload = {
        "schema_version": version,
        "active_profile_id": PROFILE_FULL_QUILL,
        "overrides": {"core.search": "off"},
        "show_quiet_features": False,
    }
    with pytest.raises(FeatureProfileImportError) as caught:
        manager.import_profile_data(payload)

    assert isinstance(caught.value, ValueError)  # the UI's except clause catches it
    assert isinstance(caught.value, CodedError)
    assert manager.export_profile_data() == before
    assert features_path().read_bytes() == saved


def test_import_profile_data_rejects_a_missing_schema_version(feature_data_env: Path) -> None:
    from quill.core.features import FeatureProfileImportError, features_path

    manager = FeatureManager()
    with pytest.raises(FeatureProfileImportError):
        manager.import_profile_data({"active_profile_id": PROFILE_FULL_QUILL})
    assert manager.active_profile_id == PROFILE_ESSENTIAL
    assert not features_path().exists()


def test_a_newer_schema_version_says_so() -> None:
    from quill.core.features import FeatureProfileImportError

    with pytest.raises(FeatureProfileImportError, match="newer"):
        FeatureManager().import_profile_data({"schema_version": 2})


@pytest.mark.parametrize("text", ['{"schema_version": null}', '{"schema_version": 1e999}'])
def test_import_profile_file_with_bad_version_leaves_files_untouched(
    feature_data_env: Path, tmp_path: Path, text: str
) -> None:
    from quill.core.features import features_path

    manager = FeatureManager(active_profile_id=PROFILE_DEVELOPER_POWER_TEXT)
    manager.save()
    saved = features_path().read_bytes()
    source = tmp_path / "bad.qpf"
    source.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError):
        import_feature_profile_file(manager, source)

    assert manager.active_profile_id == PROFILE_DEVELOPER_POWER_TEXT
    assert features_path().read_bytes() == saved
    assert source.read_text(encoding="utf-8") == text


def test_a_valid_import_still_applies_and_saves(feature_data_env: Path, tmp_path: Path) -> None:
    from quill.core.features import features_path

    source = tmp_path / "good.qpf"
    source.write_text(
        json.dumps({
            "schema_version": 1,
            "active_profile_id": PROFILE_FULL_QUILL,
            "overrides": {"core.search": "off"},
            "show_quiet_features": False,
        }),
        encoding="utf-8",
    )
    manager = FeatureManager()
    assert import_feature_profile_file(manager, source) == []
    assert manager.active_profile_id == PROFILE_FULL_QUILL
    assert manager.state_for("core.search") == FEATURE_STATE_OFF
    assert manager.show_quiet_features is False
    saved = json.loads(features_path().read_text(encoding="utf-8"))
    assert saved["active_profile_id"] == PROFILE_FULL_QUILL


def test_health_report_lists_unknown_feature_ids_instead_of_crashing() -> None:
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None)
    registry.register("custom.typo", "Typo", lambda: None, feature_id="core.no_such_feature")

    report = FeatureManager().health_report(registry.list())

    assert "Commands with an unknown feature ID: 1" in report
    assert "- custom.typo (core.no_such_feature)" in report
    assert "No coverage problems found." not in report


def test_every_built_in_profile_names_only_defined_features() -> None:
    # #3045 (carried in #4718): nine profiles named future.character_inspector,
    # which no FeatureDefinition declares, so the state was stored and could
    # never mean anything. A profile entry must name a feature that exists.
    from quill.core.feature_catalog import FEATURE_ALIASES, FEATURE_DEFINITIONS
    from quill.core.features import PROFILE_DEFINITIONS

    undefined = {
        profile_id: sorted(
            name
            for name in profile.states
            if name not in FEATURE_DEFINITIONS and name not in FEATURE_ALIASES
        )
        for profile_id, profile in PROFILE_DEFINITIONS.items()
    }
    assert {pid: names for pid, names in undefined.items() if names} == {}


def test_the_retired_duplicate_cancel_token_module_is_gone() -> None:
    # #3045: quill.core.events.CancelToken had no importer; the shared
    # primitive is stability.task_manager.CancellationToken.
    import importlib.util

    assert importlib.util.find_spec("quill.core.events") is None


# -- GitHub, WordPress and Forms left QUILL (owner decision, 2026-12-25) ------

_PULLED_OUT = ("core.github_remote", "core.wordpress", "core.forms", "core.forms_payments")


@pytest.mark.parametrize("feature_id", _PULLED_OUT)
def test_a_pulled_out_feature_is_off_in_every_profile_of_a_public_build(
    feature_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.feature_catalog import FEATURE_DEFINITIONS

    assert FEATURE_DEFINITIONS[feature_id].released is False
    _public_build(monkeypatch)
    for profile_id in PROFILE_DEFINITIONS:
        manager = FeatureManager(active_profile_id=profile_id)
        assert manager.is_enabled(feature_id) is False, profile_id
        assert manager.is_visible(feature_id) is False, profile_id
        assert manager.is_withheld(feature_id) is True, profile_id
        assert manager.enable_feature(feature_id) == [], profile_id
        manager.overrides[feature_id] = FEATURE_STATE_ON
        assert manager.state_for(feature_id) == FEATURE_STATE_OFF, profile_id


@pytest.mark.parametrize("feature_id", _PULLED_OUT)
def test_a_developer_build_still_has_the_pulled_out_feature(
    feature_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    _developer_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    assert manager.is_enabled(feature_id) is True
    assert manager.is_withheld(feature_id) is False


def test_every_github_wordpress_and_forms_command_maps_to_a_pulled_out_feature() -> None:
    """A command that fell through to ``core.app`` would stay in the palette."""
    from quill.core.features import feature_for_command
    from quill.core.forms.menu import all_rows as forms_rows
    from quill.core.github import workbench_menu as table
    from quill.core.wordpress.menu import all_rows as wordpress_rows

    github = {
        *table.command_ids(),
        *table.command_ids(table.NORMAL_REMOTE_ROWS),
        *table.command_ids(table.MOVED_OUT_ROWS),
        "sync.sync_folder",
        "help.github_guide",
        "github.anything_added_later",
    }
    for command_id in sorted(github):
        expected = "core.developer" if command_id.startswith("localgit.") else "core.github_remote"
        assert feature_for_command(command_id) == expected, command_id
    for _path, row in wordpress_rows():
        assert feature_for_command(row[0]) == "core.wordpress", row[0]
    for _path, row in forms_rows():
        assert feature_for_command(row[0]) in _PULLED_OUT, row[0]


def test_an_id_the_catalogue_does_not_define_is_not_withheld(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A Quillin's own feature id must not be refused by the build gate."""
    _public_build(monkeypatch)
    manager = FeatureManager()
    assert manager.is_withheld("quillin.somebody.feature") is False
    assert manager.is_withheld("core.editor") is False
    assert manager.is_withheld("core.radio") is True
    # Form Payments is withheld through what it depends on, too.
    assert manager.is_withheld("core.forms_payments") is True


def test_a_product_grant_opens_the_feature_whatever_the_profile_says(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Quill GitHub and QuillPress read the features.json QUILL writes."""
    for build in (_public_build, _developer_build):
        build(monkeypatch)
        for profile_id in PROFILE_DEFINITIONS:
            manager = FeatureManager(active_profile_id=profile_id)
            manager.overrides["core.wordpress"] = FEATURE_STATE_OFF
            manager.grant_product_features({"core.github_remote", "core.remote"})
            manager.grant_product_features({"core.wordpress", "core.forms", "core.forms_payments"})
            for feature_id in (*_PULLED_OUT, "core.remote"):
                assert manager.is_visible(feature_id) is True, (profile_id, feature_id)
                assert manager.is_withheld(feature_id) is False, (profile_id, feature_id)
            # The grant opens what it names and nothing else.
            if build is _public_build:
                assert manager.is_enabled("core.radio") is False


def test_the_quill_lite_profile_leaves_forms_out(monkeypatch: pytest.MonkeyPatch) -> None:
    """QUILL Lite has no Forms, so the profile that makes QUILL like it has none."""
    from quill.core.features import PROFILE_QUILLLITE

    _developer_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_QUILLLITE)
    for feature_id in _PULLED_OUT:
        assert manager.is_enabled(feature_id) is False, feature_id


def test_why_dont_i_see_it_does_not_blame_the_profile_for_a_withheld_feature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _public_build(monkeypatch)
    manager = FeatureManager(active_profile_id=PROFILE_FULL_QUILL)
    report = manager.describe_feature("wordpress")
    assert "This feature is not part of this version of QUILL." in report
    assert "profile." not in report.splitlines()[-1]
    _developer_build(monkeypatch)
    assert "not part of this version" not in manager.describe_feature("wordpress")
