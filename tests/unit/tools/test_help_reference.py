"""GATE-HELPREF: docs/f1-help-reference.md is generated, never hand-written.

The document renders every app's authored F1 content -- window purposes and
control help sentences -- from the same sources the apps read at runtime.
The only way for it to lie is to skip regeneration; this closes that.
"""

from __future__ import annotations

from quill.tools import build_help_reference


def test_the_committed_reference_matches_the_authored_help() -> None:
    committed = (
        build_help_reference.OUTPUT_PATH.read_text(encoding="utf-8")
        if build_help_reference.OUTPUT_PATH.exists()
        else ""
    )
    assert committed == build_help_reference.generate(), (
        "docs/f1-help-reference.md has drifted from the surface_help "
        "catalogues / SetHelpText calls. Regenerate with: "
        "python -m quill.tools.build_help_reference --write"
    )


def test_every_configured_app_appears() -> None:
    text = build_help_reference.OUTPUT_PATH.read_text(encoding="utf-8")
    for config in build_help_reference.APPS:
        assert f"## {config.display}" in text, (
            f"{config.display} missing from the F1 help reference -- its "
            "catalogue failed to import or was renamed"
        )


def test_the_extraction_actually_extracts() -> None:
    """A broken SetHelpText scan would render an empty (passing) document."""
    text = build_help_reference.generate()
    assert text.count("### Every authored control help sentence") >= 6
    assert text.count("**") > 50, "window purposes missing"


#: Which audit gates each published app. The reference and the audit must scan
#: the same modules: when they did not, the Release Channel, Tutorials and
#: Converter dialog sentences were gated but never published (2026-10-04).
_AUDITS = {
    "Quill Radio": "radio",
    "QUILL Cast": "cast",
    "QUILL Player": "player",
    "QUILL Studio": "studio",
    "Quill Inkwell": "inkwell",
    "QUILL Transcribe": "transcribe",
    "QuillVille": "quillville",
    "Quill Weather": "weather",
    "QUILL Scan": "scan",
    "Quill Converter": "converter",
    "Quill Beacon": "beacon",
    "QUILL Capture": "capture",
    "QuillPress": "quillpress",
    "WordPress and Forms (QuillPress)": "wordpress",
    "QUILL Social": "social",
    "QUILL Lite": "lite",
    "GitHub Workbench (Quill GitHub)": "github",
}


def test_the_reference_scans_what_each_audit_scans() -> None:
    import importlib

    assert {config.display for config in build_help_reference.APPS} == set(_AUDITS)
    for config in build_help_reference.APPS:
        audit = importlib.import_module(f"quill.tools.{_AUDITS[config.display]}_help_audit")
        assert config.scan_dirs == tuple(audit._SCAN_DIRS), config.display
        assert config.scan_globs == tuple(audit._SCAN_GLOBS), (
            f"{config.display}: build_help_reference.APPS scans {config.scan_globs}, "
            f"its audit scans {tuple(audit._SCAN_GLOBS)}. Keep them in step, or a "
            "gated sentence is never published (or a published one never gated)."
        )


def test_native_agent_factory_help_uses_actual_inline_report_text() -> None:
    source = build_help_reference._REPO_ROOT / "quill/ui/agent_workbench_panel.py"
    entries = build_help_reference._authored_help(source)
    assert (
        "AgentWorkbenchPanel",
        "self.changes",
        "Recorded file and hunk review decisions. Enter reads; no writes.",
    ) in entries
    assert (
        "AgentWorkbenchPanel",
        "self.problems",
        "Actual check results only. Enter jumps when authorized and known.",
    ) in entries


def test_native_readers_include_guided_when_supervised_host_is_available() -> None:
    text = build_help_reference.generate()
    assert "Turns, categories and records." in text
    assert "Compact whole-word rows." in text
    assert "Enter or Alt F2 opens read-only review." in text
    assert "Read-only live Markdown conversation document." in text
    # Guided is now registered by actual supervised-capable hosts; its help
    # is discoverable, without implying it is available for every provider.
    guided = build_help_reference._REPO_ROOT / "quill/ui/agent_guided_panel.py"
    assert build_help_reference._authored_help(guided)
    assert "AgentGuidedPanel" in text
    assert "Read the answer in plain words." in text


def test_held_agent_reference_filters_uses_actual_release_policy() -> None:
    from quill.core.ai import agent_release_scope
    from quill.core.ai.agent_voice_turns import automatic_voice_released

    # Never remove future controls from native help coverage. Only publish
    # the released experience, using the very same release decisions.
    assert not automatic_voice_released()
    assert not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE)
    assert not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE)
    source = build_help_reference._REPO_ROOT / "quill/ui/agent_guided_panel.py"
    assert any(
        entry[1] == "self.restore_button" for entry in build_help_reference._authored_help(source)
    )
    text = build_help_reference.generate()
    for path in (
        "quill/ui/agent_voice_conversation_host.py",
        "quill/ui/agent_release_send_host.py",
        "quill/ui/agent_fork_draft_frame.py",
        "quill/ui/agent_text_relay_dialog.py",
        "quill/ui/independent_fork_review.py",
    ):
        assert path not in text
    for title in (
        "Start local voice conversation",
        "Voice conversation silence",
        "Send ordinary text on release",
        "Compare Two Independent Fork Replies",
        "Send Last Answer to Another Agent",
    ):
        assert f"**{title}.**" not in text
    assert "Read the answer in plain words." in text
    source = build_help_reference._REPO_ROOT / "quill/ui/agent_answer_list_panel.py"
    assert "F reviews fork context locally" in source.read_text(encoding="utf-8")
