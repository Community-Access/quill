"""Generate the family-wide F1 help reference (GATE-HELPREF).

Every Quill app answers F1 with an authored window purpose and per-control
help. That content lives where it runs -- ``surface_help`` catalogues and
inline ``SetHelpText`` calls -- and this tool renders all of it into one
reviewable, searchable document: ``docs/f1-help-reference.md``. Like the
keyboard reference and ``CONTROL_REFERENCE.md`` (the QUILL editor's own
F1 topics), it is generated, so it cannot drift from what the apps
actually say: the drift gate (``tests/unit/tools/test_help_reference.py``)
fails when the catalogues or the authored help change without a rebuild.

Per app it documents:

* every window title and its authored purpose (exact and prefix entries);
* every authored control help sentence, grouped by module and window
  class, with the control expression it is attached to;
* the audit's coverage counts, straight from the committed inventory.

Regenerate::

    python -m quill.tools.build_help_reference --write
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_PATH = _REPO_ROOT / "docs" / "f1-help-reference.md"


@dataclass(frozen=True)
class AppConfig:
    display: str
    catalogue_module: str
    scan_dirs: tuple[str, ...]
    scan_globs: tuple[str, ...]
    inventory: str  # fixture filename, "" when the app predates the audits


APPS: tuple[AppConfig, ...] = (
    AppConfig(
        "Quill Radio",
        "quill.core.radio.surface_help",
        ("quill/ui/radio", "quill/ui/lineups"),  # Lineups is shared with Cast
        # The shared Tutorials and Release Channel windows are gated once, in
        # Radio's audit, so their sentences are published once, here.
        (
            "quill/apps/radio*.py",
            "quill/ui/tutorials_window.py",
            "quill/ui/tutorials_contents.py",
            "quill/ui/updates/*.py",
            "quill/ui/audiobookshelf_*.py",  # shared with Player, gated in Radio's audit
        ),
        "radio_help_inventory.json",
    ),
    AppConfig(
        "QUILL Cast",
        "quill.core.podcasts.surface_help",
        ("quill/ui/podcasts", "quill/ui/lineups"),
        ("quill/apps/podcasts*.py", "quill/ui/media/checked_chapters_dialog.py"),
        "cast_help_inventory.json",
    ),
    AppConfig(
        "QUILL Player",
        "quill.core.media.surface_help",
        ("quill/ui/media",),
        ("quill/apps/player*.py",),
        "player_help_inventory.json",
    ),
    AppConfig(
        "QUILL Studio",
        "quill.core.audio_studio.surface_help",
        ("quill/ui/audio_studio",),
        (
            "quill/apps/studio.py",
            "quill/apps/studio_capture.py",
            "quill/ui/voice_browser_dialog.py",
            "quill/ui/studio_capture_*.py",
            "quill/apps/studio_demo*.py",
            "quill/ui/studio_demo_*.py",
            "quill/ui/studio_mixer.py",
            "quill/apps/studio_picture_video.py",
            "quill/ui/studio_picture_video.py",
            "quill/ui/studio_video_question.py",
            "quill/ui/studio_picture_maker.py",
            "quill/ui/studio_picture_alt.py",
            "quill/apps/studio_picture_maker.py",
            "quill/ui/studio_go_live.py",
            "quill/ui/studio_stream_call.py",
            "quill/ui/studio_live_status.py",
            "quill/apps/studio_streaming.py",
        ),
        "studio_help_inventory.json",
    ),
    AppConfig(
        "Quill Inkwell",
        "quill.core.inkwell_surface_help",
        (),
        # The Template Builder is shared code QUILL can open too, but Inkwell's
        # abbreviation manager is its home; keep in step with inkwell_help_audit.
        (
            "quill/apps/inkwell*.py",
            "quill/ui/template_builder_*.py",
            "quill/ui/abbreviation_librar*_dialog.py",
        ),
        "inkwell_help_inventory.json",
    ),
    AppConfig(
        "QUILL Transcribe",
        "quill.core.transcribe.surface_help",
        (),
        ("quill/apps/transcribe*.py",),
        "transcribe_help_inventory.json",
    ),
    AppConfig(
        "QuillVille",
        "quill.core.quillville.surface_help",
        (),
        ("quill/apps/quillville*.py",),
        "quillville_help_inventory.json",
    ),
    AppConfig(
        "Quill Weather",
        "quill.core.weather.surface_help",
        ("quill/ui/weather",),
        ("quill/apps/weather*.py",),
        "weather_help_inventory.json",
    ),
    AppConfig(
        "QUILL Scan",
        "quill.io.scanning.surface_help",
        (),
        ("quill/apps/scan*.py",),
        "scan_help_inventory.json",
    ),
    AppConfig(
        "Quill Converter",
        "quill.core.converter_surface_help",
        (),
        (
            "quill/apps/converter*.py",
            "quill/ui/converter_dialogs.py",
            "quill/ui/picture_share_review.py",
            "quill/ui/reviewed_picture_alt.py",
            "quill/ui/reviewed_picture_revision.py",
            "quill/ui/converter_auphonic_dialog.py",
            "quill/ui/converter_auphonic_output.py",
            "quill/ui/converter_auphonic_options_dialog.py",
            "quill/ui/converter_auphonic_channel_split.py",
            "quill/ui/converter_auphonic_local_preview.py",
            "quill/ui/converter_auphonic_tracks_dialog.py",
            "quill/ui/converter_auphonic_presets_dialog.py",
            "quill/ui/converter_auphonic_audition_dialog.py",
            "quill/ui/converter_auphonic_consent_dialog.py",
            "quill/ui/converter_auphonic_history_dialog.py",
        ),
        "converter_help_inventory.json",
    ),
    AppConfig(
        "Quill Beacon",
        "quill.apps.beacon.surface_help",
        ("quill/apps/beacon",),
        (),
        "beacon_help_inventory.json",
    ),
    AppConfig(
        "QUILL Capture",
        "quill.core.capture_surface_help",
        (),
        # Keep in step with capture_help_audit._SCAN_GLOBS.
        ("quill/apps/capture*.py", "quill/ui/capture_*.py"),
        "capture_help_inventory.json",
    ),
    AppConfig(
        "QuillPress",
        "quill.core.quillpress_surface_help",
        (),
        # Keep in step with quillpress_help_audit._SCAN_GLOBS.
        ("quill/apps/quillpress*.py", "quill/ui/wordpress_press_*.py"),
        "quillpress_help_inventory.json",
    ),
    AppConfig(
        "WordPress and Forms (QuillPress)",
        "quill.core.wordpress.surface_help",
        (),
        # Keep in step with wordpress_help_audit._SCAN_GLOBS.
        (
            "quill/ui/wordpress_[!p]*.py",
            "quill/ui/wordpress_p[!r]*.py",
            "quill/ui/forms_*.py",
        ),
        "wordpress_help_inventory.json",
    ),
    AppConfig(
        "QUILL Social",
        "quill.apps.social.surface_help",
        ("quill/apps/social/ui",),
        (),
        "social_help_inventory.json",
    ),
    AppConfig(
        "GitHub Workbench (Quill GitHub)",
        "quill.core.github.workbench_help",
        (),
        ("quill/ui/github_*.py", "quill/ui/workbench_*.py"),
        "github_help_inventory.json",
    ),
    AppConfig(
        "QUILL Lite",
        "quill.core.lite_surface_help",
        (),
        # The Spelling Announcements dialog moved to quill/ui in 2026-09 so
        # QUILL could open the same window on the same chord (bad.md P1.14).
        # It stays in this scope deliberately: the move took twelve authored
        # help sentences straight out of the reference and out of every gate
        # that watches them, which is precisely the rot GATE-REACH exists to
        # stop. The audit follows the surface, not the folder.
        # The hosted-AI windows moved the same way, and for a stronger reason:
        # QUILL opens them too now -- they are its *default* AI -- so they could
        # not stay in a QuillLite-only module. Keep in step with
        # lite_help_audit._SCAN_GLOBS.
        (
            "quill/apps/lite*.py",
            "quill/ui/editor_audio_progress.py",
            "quill/ui/spelling_voice_dialog.py",
            "quill/ui/hosted_ai*.py",
            "quill/ui/project_*.py",
            "quill/ui/text_editor_prefs.py",
            "quill/ui/text_editor_commands.py",
            "quill/ui/windows_dictation_*.py",
            "quill/ui/dictation_lists_dialog.py",
            "quill/ui/dictation_more_dialog.py",
            "quill/ui/dictation_models_dialog.py",
            "quill/ui/dictation_model_advice.py",
            "quill/ui/transcribe_local_models.py",
            "quill/ui/dictation_transcribe_cloud.py",
            "quill/ui/speech_providers_dialog.py",
            "quill/ui/dictation_transcribe_dialog.py",
            "quill/ui/transcribe_find_speakers.py",
            "quill/ui/dictation_review_frame.py",
            "quill/ui/recent_documents_dialog.py",
            "quill/ui/ai_diff_review_dialog.py",
            "quill/ui/prompt_library_dialog.py",
            "quill/ui/prompt_edit_dialog.py",
            "quill/ui/autocorrect_entries_dialog.py",
            "quill/ui/agent_window.py",
            "quill/ui/agent_answer_list_panel.py",
            "quill/ui/agent_terminal_panel.py",
            "quill/ui/agent_workbench_panel.py",
            "quill/ui/agent_context_controls.py",
            "quill/ui/agent_look_chooser.py",
            "quill/ui/agent_outline_panel.py",
            "quill/ui/agent_document_panel.py",
            "quill/ui/agent_changes_panel.py",
            "quill/ui/agent_braille_panel.py",
            "quill/ui/agent_guided_panel.py",
            "quill/ui/agent_live_task_search.py",
            "quill/ui/agent_learning_dialog.py",
            "quill/ui/agent_practice_dialog.py",
            "quill/ui/agent_practice_reader.py",
            "quill/ui/agent_voice_controls.py",
            "quill/ui/agent_voice_layout.py",
            "quill/ui/agent_voice_alias_dialog.py",
            "quill/ui/agent_voice_conversation_host.py",
            "quill/ui/agent_release_send_host.py",
            "quill/ui/agent_brief_host.py",
            "quill/ui/agent_text_relay_dialog.py",
            "quill/ui/agent_fork_draft_frame.py",
            "quill/ui/independent_fork_review.py",
            "quill/ui/ai_prompt_box.py",
            "quill/ui/agent_window_replies.py",
            "quill/ui/paste_file.py",
            "quill/ui/replace_jobs*.py",
            "quill/ui/fill_in_dialog.py",
            "quill/ui/abbreviation_edit_more.py",
            "quill/ui/abbreviation_groups_dialog.py",
            "quill/ui/abbreviation_import_dialog.py",
            "quill/ui/abbreviation_programs_dialog.py",
            "quill/ui/writefreely_*.py",
            "quill/ui/micropub_*.py",
            "quill/ui/ghost_*.py",
            "quill/ui/blog_publish_*.py",
        ),
        "lite_help_inventory.json",
    ),
)

_FIXTURES = _REPO_ROOT / "tests" / "unit" / "ui" / "fixtures"

#: Help sentences for controls a public build does not show yet: the YouTube
#: account actions behind ``future.youtube_oauth``, held back until Google
#: approves the sign-in (docs/design/googlepermissions.md). The help stays at
#: the construction site, where the audits see it; only this published
#: reference leaves it out, so it never describes a control nobody can find.
#: ``(path, receiver)``, with ``"*"`` for every control in the file.
HELD_BACK: frozenset[tuple[str, str]] = frozenset({
    ("quill/ui/radio/youtube_comments_write.py", "*"),
    ("quill/ui/radio/youtube_live_chat_window.py", "self._send_box"),
    ("quill/ui/radio/youtube_live_chat_window.py", "self._send_button"),
})


def _held_back(rel: str, receiver: str) -> bool:
    if (rel, "*") in HELD_BACK or (rel, receiver) in HELD_BACK:
        return True
    # Keep every future native control in the actual accessibility audits;
    # like the held YouTube actions above, do not publish it to users until
    # its real release gate permits the surface.
    from quill.core.ai import agent_release_scope
    from quill.core.ai.agent_voice_turns import automatic_voice_released

    if not automatic_voice_released() and rel in (
        "quill/ui/agent_voice_conversation_host.py",
        "quill/ui/agent_release_send_host.py",
    ):
        return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        if rel in (
            "quill/ui/agent_text_relay_dialog.py",
            "quill/ui/agent_fork_draft_frame.py",
            "quill/ui/independent_fork_review.py",
        ):
            return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE):
        if rel == "quill/ui/agent_guided_panel.py" and receiver == "self.restore_button":
            return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.PR_REPAIR):
        if rel == "quill/ui/pr_repair_review.py":
            return True
    return False


def _held_title(title: str) -> bool:
    from quill.core.ai import agent_release_scope
    from quill.core.ai.agent_voice_turns import automatic_voice_released

    if not automatic_voice_released() and title in (
        "Start local voice conversation",
        "Voice conversation silence",
        "Send ordinary text on release",
    ):
        return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        if title in (
            "Forked AI Conversation",
            "Compare Two Independent Fork Replies",
            "Send Last Answer to Another Agent",
        ):
            return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.RESTORE):
        if title == "Review Restore Readiness":
            return True
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.PR_REPAIR):
        if title == "Review Local Repair Setup":
            return True
    return False


def _scan_paths(config: AppConfig) -> list[Path]:
    paths: list[Path] = []
    for rel in config.scan_dirs:
        paths.extend(sorted((_REPO_ROOT / rel).glob("*.py")))
    for pattern in config.scan_globs:
        paths.extend(sorted(_REPO_ROOT.glob(pattern)))
    return paths


def _authored_help(path: Path) -> list[tuple[str, str, str]]:
    """``(window_class, control_expr, help_text)`` per SetHelpText literal."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    parents: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    out: list[tuple[str, str, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "SetHelpText"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            receiver = ast.unparse(node.func.value)
            help_text = node.args[0].value
        elif (
            path.name.startswith("agent_")
            and isinstance(node.func, ast.Name)
            and node.func.id == "_report"
            and len(node.args) >= 3
            and isinstance(node.args[2], ast.Constant)
            and isinstance(node.args[2].value, str)
            and isinstance(assignment := parents.get(node), ast.Assign)
            and len(assignment.targets) == 1
        ):
            # Native agent report controls share one labelled factory. Its
            # third argument is the actual SetHelpText value; preserve it in
            # the reference without copying the literal into a second call.
            receiver = ast.unparse(assignment.targets[0])
            help_text = node.args[2].value
        else:
            continue
        scope: ast.AST | None = node
        window = ""
        while scope is not None:
            if isinstance(scope, ast.ClassDef):
                window = scope.name
                break
            scope = parents.get(scope)
        out.append((window or "(module level)", receiver, help_text))
    return out


def _catalogue(config: AppConfig) -> tuple[dict[str, str], dict[str, str]]:
    module = importlib.import_module(config.catalogue_module)
    purposes = dict(getattr(module, "PURPOSES", {}))
    prefixes = dict(getattr(module, "PREFIX_PURPOSES", {}))
    return purposes, prefixes


def _inventory_counts(config: AppConfig) -> dict[str, int]:
    path = _FIXTURES / config.inventory
    if not config.inventory or not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    for status in data.values():
        counts[status] = counts.get(status, 0) + 1
    return counts


def generate() -> str:
    lines: list[str] = [
        "<!-- AUTO-GENERATED FILE. Do not hand-edit.",
        "    Generated by quill/tools/build_help_reference.py from each app's",
        "    surface_help catalogue and inline SetHelpText calls.",
        "    To update: python -m quill.tools.build_help_reference --write -->",
        "",
        "# The Quill family F1 help reference",
        "",
        "Press F1 anywhere, in any Quill app, and a help window opens with two",
        "answers: what the window you are in is *for*, and what the control",
        "under focus wants. This document is the complete authored content of",
        "that released experience -- window purposes and control help",
        "sentences, per app -- generated from the same catalogues and",
        "`SetHelpText` calls the apps read at runtime, so it cannot drift.",
        "Held future controls remain audited but are omitted from this public reference.",
        "",
        "Controls without an authored sentence still answer F1: the engine",
        "composes their accessible name (in this family, usually a teaching",
        "sentence of its own) with a how-to-drive-it line for the control's",
        "kind. Coverage is enforced per app by the help-audit gates; the",
        "counts below come from the committed inventories.",
        "",
        "The QUILL editor's own F1 topics (492 of them) are documented",
        "separately in [CONTROL_REFERENCE.md](CONTROL_REFERENCE.md), generated",
        "from `topics.json` by `quill/tools/build_docs.py`.",
        "",
    ]
    for config in APPS:
        try:
            purposes, prefixes = _catalogue(config)
        except (ImportError, AttributeError):
            continue
        lines.append(f"## {config.display}")
        lines.append("")
        counts = _inventory_counts(config)
        if counts:
            total = sum(counts.values())
            parts = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
            lines.append(f"Control coverage: {total} audited sites ({parts}).")
            lines.append("")
        lines.append("### Every window, and what it is for")
        lines.append("")
        for title in sorted(purposes):
            if _held_title(title):
                continue
            lines.append(f"**{title}.** {purposes[title]}")
            lines.append("")
        for prefix in sorted(prefixes):
            if _held_title(prefix):
                continue
            lines.append(f'**Windows titled "{prefix}...".** {prefixes[prefix]}')
            lines.append("")
        sections = getattr(
            importlib.import_module(config.catalogue_module), "REFERENCE_SECTIONS", ()
        )
        for heading, entries in sections:
            lines.append(f"### {heading}")
            lines.append("")
            for name, text in entries:
                lines.append(f"**{name}.** {text}")
                lines.append("")
        authored: list[tuple[str, str, str, str]] = []
        for path in _scan_paths(config):
            rel = path.relative_to(_REPO_ROOT).as_posix()
            for window, receiver, text in _authored_help(path):
                if not _held_back(rel, receiver):
                    authored.append((rel, window, receiver, text))
        if authored:
            lines.append("### Every authored control help sentence")
            lines.append("")
            current = ""
            for rel, window, receiver, text in authored:
                heading = f"{rel} -- {window}"
                if heading != current:
                    current = heading
                    lines.append(f"#### {window} (`{rel}`)")
                    lines.append("")
                lines.append(f"- `{receiver}`: {text}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    fresh = generate()
    if args.write:
        OUTPUT_PATH.write_text(fresh, encoding="utf-8", newline="\n")
        print(f"wrote {OUTPUT_PATH.relative_to(_REPO_ROOT)}")
        return 0
    committed = OUTPUT_PATH.read_text(encoding="utf-8") if OUTPUT_PATH.exists() else ""
    if committed != fresh:
        print(
            "docs/f1-help-reference.md has drifted. Regenerate with: "
            "python -m quill.tools.build_help_reference --write"
        )
        return 1
    print("f1-help-reference.md matches the authored help.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
