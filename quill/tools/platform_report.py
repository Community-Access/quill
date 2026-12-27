"""One scorecard over every gate QUILL already runs (polish.md P5.4).

The repo's quality culture is a dozen ratchet gates — module budgets, banned
patterns, egress audit, error codes, dialog inventory, docs artifacts, the
runtime inventory — each excellent alone and each invisible until it fails.
This tool runs them all and emits a single accessible Markdown scorecard, so
"the platform's footing" is an instrument you can read (and trend in CI)
rather than folklore. It exists because 2026-08-17's review found a gate that
was written, tested, and never wired in: a visible roster makes a silent gate
conspicuous.

Usage::

    python -m quill.tools.platform_report            # scorecard to stdout
    python -m quill.tools.platform_report --out platform-report.md

Exit code is non-zero when any gate fails, so CI can consume it directly.
Heavy externally-dependent steps (pip-audit, pandoc rendering) belong to
release_readiness and are deliberately not duplicated here — this is the
fast, offline, every-commit view.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True, slots=True)
class Gate:
    """One gate: a name, what it protects, and how to run it."""

    name: str
    protects: str
    argv: tuple[str, ...]


#: The roster. Adding a gate to the codebase and not listing it here is the
#: "written but never wired" failure this tool exists to make conspicuous —
#: test_platform_report cross-checks this list against quill/tools.
GATES: tuple[Gate, ...] = (
    Gate(
        "banned-patterns",
        "UI-thread and dialog-contract invariants (incl. GATE-40 threads)",
        (sys.executable, "-m", "quill.tools.check_banned_patterns"),
    ),
    Gate(
        "sound-event-coverage",
        "GATE-SOUND: every declared earcon has a call site somewhere",
        (sys.executable, "-m", "quill.tools.sound_event_audit", "--own-only"),
    ),
    Gate(
        "module-size-budget",
        "GATE-11: module line-count ratchet",
        (sys.executable, "-m", "quill.tools.module_size_budget"),
    ),
    Gate(
        "network-egress",
        "every outbound call site is inventoried and reviewed",
        (sys.executable, "-m", "quill.tools.network_egress_cli"),
    ),
    Gate(
        "error-codes",
        "GATE-EC: every custom exception is coded",
        (sys.executable, "-m", "quill.tools.error_code_audit"),
    ),
    Gate(
        "dialog-inventory",
        "every modal goes through the hardened path",
        (sys.executable, "-m", "quill.tools.dialog_inventory"),
    ),
    Gate(
        "menu-id-lifetime",
        "GATE-WXID: popups own their rows; a replaced menu bar is destroyed",
        (sys.executable, "-m", "quill.tools.menu_id_lifetime_audit"),
    ),
    Gate(
        "dialog-buttons",
        "Close/Cancel buttons are bound (modeless-safe)",
        (sys.executable, "-m", "quill.tools.dialog_button_contract"),
    ),
    Gate(
        "docs-artifacts",
        "changed Markdown ships regenerated HTML/EPUB",
        (sys.executable, "scripts/check_docs_artifacts.py"),
    ),
    Gate(
        "runtime-inventory",
        "the shared runtime contains exactly what is declared",
        (
            sys.executable,
            "scripts/check_runtime_inventory.py",
            "standalone/runtime/dist/QuillVilleRuntime",
        ),
    ),
    Gate(
        "release-catalog",
        "one monorepo catalogue owns every app, version, feed and build entry",
        (sys.executable, "-m", "quill.tools.release_catalog_audit"),
    ),
    Gate(
        "quillin-lint",
        "bundled Quillins meet the extension standards",
        (sys.executable, "-m", "quill.tools.quillin_lint", "quill/quillins_bundled", "--strict"),
    ),
    Gate(
        "quillin-hotkeys",
        "GATE-QHK: no Quillin claims a chord the core keymap owns",
        (sys.executable, "-m", "quill.tools.quillin_hotkey_audit"),
    ),
    Gate(
        "agent-standards",
        "bundled agents meet the agent standards",
        (sys.executable, "-m", "quill.tools.agent_lint", "quill/core/ai/agents", "--strict"),
    ),
    # The eleven below were surfaced by this tool's own roster cross-check on
    # its first run — each ran green standalone but none had a shared surface.
    Gate(
        "accessible-names",
        "controls carry accessible names",
        (sys.executable, "-m", "quill.tools.accessible_name_audit"),
    ),
    Gate(
        "control-labels",
        "GATE-CTLLABEL: a control's name comes from the static text before it",
        (sys.executable, "-m", "quill.tools.check_control_labels"),
    ),
    Gate(
        "radio-help",
        "GATE-RADIO-HELP: every radio surface and control answers F1",
        (sys.executable, "-m", "quill.tools.radio_help_audit"),
    ),
    Gate(
        "cast-help",
        "GATE-CAST-HELP: every Cast surface and control answers F1",
        (sys.executable, "-m", "quill.tools.cast_help_audit"),
    ),
    Gate(
        "cast-words",
        "GATE-CAST-WORDS: QUILL Cast says podcast, follow, unheard and find",
        (sys.executable, "-m", "quill.tools.cast_words_audit"),
    ),
    Gate(
        "cast-silent",
        "GATE-CAST-SILENT: every QUILL Cast status line and failure is said",
        (sys.executable, "-m", "quill.tools.check_cast_silence"),
    ),
    Gate(
        "player-help",
        "GATE-PLAYER-HELP: every Media Player surface and control answers F1",
        (sys.executable, "-m", "quill.tools.player_help_audit"),
    ),
    Gate(
        "studio-help",
        "GATE-STUDIO-HELP: every Audio Studio surface and control answers F1",
        (sys.executable, "-m", "quill.tools.studio_help_audit"),
    ),
    Gate(
        "inkwell-help",
        "GATE-INKWELL-HELP: every Inkwell surface and control answers F1",
        (sys.executable, "-m", "quill.tools.inkwell_help_audit"),
    ),
    Gate(
        "transcribe-help",
        "GATE-TRANSCRIBE-HELP: every QUILL Transcribe surface and control answers F1",
        (sys.executable, "-m", "quill.tools.transcribe_help_audit"),
    ),
    Gate(
        "quillville-help",
        "GATE-QUILLVILLE-HELP: every QuillVille surface and control answers F1",
        (sys.executable, "-m", "quill.tools.quillville_help_audit"),
    ),
    Gate(
        "weather-help",
        "GATE-WEATHER-HELP: every Weather surface and control answers F1",
        (sys.executable, "-m", "quill.tools.weather_help_audit"),
    ),
    Gate(
        "scan-help",
        "GATE-SCAN-HELP: every QUILL Scan surface and control answers F1",
        (sys.executable, "-m", "quill.tools.scan_help_audit"),
    ),
    Gate(
        "converter-help",
        "GATE-CONVERTER-HELP: every Converter surface and control answers F1",
        (sys.executable, "-m", "quill.tools.converter_help_audit"),
    ),
    Gate(
        "beacon-help",
        "GATE-BEACON-HELP: every Beacon surface and control answers F1",
        (sys.executable, "-m", "quill.tools.beacon_help_audit"),
    ),
    Gate(
        "capture-help",
        "GATE-CAPTURE-HELP: every QUILL Capture surface and control answers F1",
        (sys.executable, "-m", "quill.tools.capture_help_audit"),
    ),
    Gate(
        "quillpress-help",
        "GATE-QUILLPRESS-HELP: every QuillPress surface and control answers F1",
        (sys.executable, "-m", "quill.tools.quillpress_help_audit"),
    ),
    Gate(
        "wordpress-help",
        "GATE-WORDPRESS-HELP: every shared WordPress and Forms window and control answers F1",
        (sys.executable, "-m", "quill.tools.wordpress_help_audit"),
    ),
    Gate(
        "github-context-menus",
        "GitHub tree actions, permissions, keyboard help and menu reference",
        (sys.executable, "-m", "quill.tools.github_context_menu_audit"),
    ),
    Gate(
        "social-help",
        "Every Social dialog has a purpose and its controls answer F1",
        (sys.executable, "-m", "quill.tools.social_help_audit"),
    ),
    Gate(
        "github-help",
        "GATE-GITHUB-HELP: every GitHub window, control, node, row and option answers F1",
        (sys.executable, "-m", "quill.tools.github_help_audit"),
    ),
    Gate(
        "lite-help",
        "GATE-LITE-HELP: every QUILL Lite surface and control answers F1",
        (sys.executable, "-m", "quill.tools.lite_help_audit"),
    ),
    Gate(
        "lite-command-coverage",
        "GATE-LITE-COVER: every QUILL Lite command has a behavioural test or a recorded debt",
        (sys.executable, "-m", "quill.tools.lite_command_coverage"),
    ),
    Gate(
        "over-announce",
        "GATE-13: nothing announces what the screen reader already says",
        (sys.executable, "-m", "quill.tools.check_over_announce"),
    ),
    Gate(
        "connection-caps",
        "GATE-CAPS: no AI request reaches a connection that cannot do it",
        (sys.executable, "-m", "quill.tools.connection_caps_audit"),
    ),
    Gate(
        "braille-parity",
        "GATE-BRAILLE: what QUILL speaks also reaches a braille display",
        (sys.executable, "-m", "quill.tools.braille_parity_audit"),
    ),
    Gate(
        "access-keys",
        "GATE-14: one Alt letter, one control, per window",
        (sys.executable, "-m", "quill.tools.check_access_keys"),
    ),
    Gate(
        "group-captions",
        "GATE-GROUP: a check box or radio button in a group says which group it is",
        (sys.executable, "-m", "quill.tools.group_caption_audit"),
    ),
    Gate(
        "static-box-parents",
        "GATE-BOXPARENT: a control in a static box sizer is a child of its box",
        (sys.executable, "-m", "quill.tools.static_box_parent_audit"),
    ),
    Gate(
        "menubar-mnemonics",
        "GATE-15: no window control shares an Alt letter with its menu bar",
        (sys.executable, "-m", "quill.tools.check_menubar_mnemonics"),
    ),
    Gate(
        "settings-documented",
        "GATE-SETDOC: every setting is documented or classified",
        (sys.executable, "-m", "quill.tools.settings_doc_audit"),
    ),
    Gate(
        "keymap-reference",
        "GATE-KEYREF: docs/keyboard-reference.md matches the keymap",
        (sys.executable, "-m", "quill.tools.build_keymap_reference", "--check"),
    ),
    Gate(
        "key-cards",
        "GATE-KEYCARD: every app's key card matches its keys (#2217)",
        (sys.executable, "-m", "quill.tools.build_key_cards", "--check"),
    ),
    Gate(
        "f1-help-reference",
        "GATE-HELPREF: docs/f1-help-reference.md matches the authored help",
        (sys.executable, "-m", "quill.tools.build_help_reference", "--check"),
    ),
    Gate(
        "third-party-notices",
        "GATE-NOTICES: every notices file matches the catalogue, which covers every build",
        (sys.executable, "-m", "quill.tools.build_third_party_notices", "--check"),
    ),
    Gate(
        "tutorial-reference",
        "GATE-TUTDOC: the tutorial book matches the lessons the app teaches",
        (sys.executable, "-m", "quill.tools.build_tutorials_reference"),
    ),
    Gate(
        "surface-reachability",
        "GATE-REACH: a surface a listener cannot reach is not shipped",
        (sys.executable, "-m", "quill.tools.surface_reachability_audit"),
    ),
    Gate(
        "bulk-count",
        "GATE-BULK-COUNT: a verb that touches many rows says how many",
        (sys.executable, "-m", "quill.tools.bulk_count_audit"),
    ),
    Gate(
        "announce-gap",
        "user-visible outcomes are announced",
        (sys.executable, "-m", "quill.tools.check_announce_gap"),
    ),
    Gate(
        "copy-tray-binding",
        "tray copy bindings stay consistent",
        (sys.executable, "-m", "quill.tools.check_copy_tray_binding"),
    ),
    Gate(
        "dialog-zorder",
        "labels precede fields in tab order",
        (sys.executable, "-m", "quill.tools.check_dialog_zorder"),
    ),
    Gate(
        "feature-tags",
        "feature flags are declared and tagged",
        (sys.executable, "-m", "quill.tools.check_feature_tags"),
    ),
    Gate(
        "help-coverage",
        "shipped features have help coverage",
        # --strict, since 2026-09-23. Without it the gate printed WARNING and
        # exited 0, so 47 commands answered F1 with "No help available" while
        # the scorecard read 42 of 42 -- a gap that can only be found by
        # running the tool by hand, which is the shape of defect a gate exists
        # to prevent. Every command has authored help now, so the ratchet holds.
        (sys.executable, "-m", "quill.tools.check_help_coverage", "--strict"),
    ),
    Gate(
        "listbox-activation",
        "list rows activate from the keyboard",
        (sys.executable, "-m", "quill.tools.check_listbox_activation"),
    ),
    Gate(
        "publishing-providers",
        "publishing providers meet their contract",
        (sys.executable, "-m", "quill.tools.check_publishing_providers"),
    ),
    Gate(
        "translation",
        "i18n catalogs parse and stay in sync",
        (sys.executable, "-m", "quill.tools.check_translation"),
    ),
    Gate(
        "method-contracts",
        "mixin host-method contracts hold",
        (sys.executable, "-m", "quill.tools.method_contract_audit"),
    ),
    Gate(
        "binding-labels",
        "menu labels match their bindings",
        (sys.executable, "-m", "quill.tools._check_binding_label_consistency"),
    ),
    Gate(
        "settings-vocabulary",
        "the two editors do not name one idea two things",
        (sys.executable, "-m", "quill.tools.settings_vocabulary_audit"),
    ),
    Gate(
        "wordpress-combinations",
        "WP-R-030: every WordPress route argument a filter, every property a field",
        (sys.executable, "-m", "quill.tools.wordpress_combination_audit"),
    ),
    Gate(
        "wordpress-coverage",
        "WordPress PRD 12: every route on the test site has a home or a reason",
        (sys.executable, "-m", "quill.tools.wordpress_coverage_audit"),
    ),
    Gate(
        "github-api-coverage",
        "GATE-GITHUB-COVER: every GitHub API operation has a home or a reason; "
        "planned only shrinks",
        (sys.executable, "-m", "quill.tools.github_api_coverage_audit"),
    ),
    Gate(
        "release-feeds",
        "GATE-FEED: signed v2 update feeds; warns 14 days before one expires",
        (sys.executable, "-m", "quill.tools.release_feed_audit"),
    ),
    Gate(
        "plain-notes",
        "GATE-PLAINNOTES: published release notes and news are plain text, never "
        "Markdown, \\r or U+FFFD (docs/release/RELEASE.md)",
        (sys.executable, "-m", "quill.tools.plain_notes_audit"),
    ),
    Gate(
        "upgrade-paths",
        "GATE-UPGRADE: every shipped build's frozen update reader still accepts and "
        "ranks the next release today's tools publish (docs/release/upgrade-path-contract.md)",
        (
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "tests/unit/release/test_upgrade_paths.py",
        ),
    ),
    Gate(
        "backup-inventory",
        "GATE-BACKUP: every name an app keeps in a data folder is backed up or left out "
        "with a written reason (quill/core/quillville/backup_inventory*.py)",
        (sys.executable, "-m", "quill.tools.backup_inventory_audit"),
    ),
    Gate(
        "data-formats",
        "GATE-DATAFMT: a saved shape changes only with a bumped version or a review",
        (sys.executable, "-m", "quill.tools.data_format_audit"),
    ),
    Gate(
        "command-catalogue",
        "GATE-CATALOGUE: every command is catalogued or classified; no row breaks a rule",
        (sys.executable, "-m", "quill.tools.command_catalogue_audit"),
    ),
    Gate(
        "fixed-pixels",
        "GATE-DPI: no window size in raw pixels now every app is DPI aware",
        (sys.executable, "-m", "quill.tools.fixed_pixel_audit"),
    ),
    Gate(
        "reading-check",
        "the guides at about ninth grade, and tutorials within their promised time (EdSharp)",
        (sys.executable, "-m", "quill.tools.reading_check"),
    ),
)


@dataclass(frozen=True, slots=True)
class GateResult:
    gate: Gate
    passed: bool
    seconds: float
    detail: str  # last output line on failure, "" on success
    skipped: bool = False
    #: Passed, but printed "Warning:" lines worth reading (a feed near expiry).
    warning: bool = False


def run_gate(gate: Gate) -> GateResult:
    """Run one gate; a gate whose subject is absent (e.g. no runtime dist on a
    fresh clone) reports as skipped rather than failed."""
    if gate.name == "runtime-inventory":
        dist = _REPO_ROOT / "standalone" / "runtime" / "dist" / "QuillVilleRuntime"
        if not dist.is_dir():
            return GateResult(gate, True, 0.0, "no runtime dist built here", skipped=True)
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            list(gate.argv),
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )
    except Exception as exc:  # noqa: BLE001 - a gate that cannot run is a failure
        return GateResult(gate, False, time.perf_counter() - started, str(exc))
    elapsed = time.perf_counter() - started
    if proc.returncode == 0:
        warnings = [ln for ln in proc.stdout.splitlines() if ln.startswith("Warning:")]
        if warnings:
            return GateResult(gate, True, elapsed, " ".join(warnings), warning=True)
        return GateResult(gate, True, elapsed, "")
    tail = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
    return GateResult(gate, False, elapsed, tail[-1] if tail else f"exit {proc.returncode}")


def render_markdown(results: list[GateResult]) -> str:
    """The scorecard, accessible-first: a real table, states as words."""
    failed = [r for r in results if not r.passed]
    lines = [
        "# QUILL platform scorecard",
        "",
        f"**{len(results) - len(failed)} of {len(results)} gates passing.**"
        + (" All green." if not failed else f" **{len(failed)} FAILING.**"),
        "",
        "| Gate | Protects | State | Time |",
        "|---|---|---|---|",
    ]
    for r in results:
        state = "skipped" if r.skipped else ("pass" if r.passed else "**FAIL**")
        if r.passed and r.warning:
            state = "pass, with a warning"
        lines.append(f"| {r.gate.name} | {r.gate.protects} | {state} | {r.seconds:.1f}s |")
    if failed:
        lines += ["", "## Failures", ""]
        lines += [f"- **{r.gate.name}**: {r.detail}" for r in failed]
    warned = [r for r in results if r.passed and r.warning]
    if warned:
        lines += ["", "## Warnings", ""]
        lines += [f"- **{r.gate.name}**: {r.detail}" for r in warned]
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("--out", type=Path, default=None, help="also write the scorecard here")
    args = parser.parse_args()
    results = [run_gate(gate) for gate in GATES]
    report = render_markdown(results)
    print(report)
    if args.out is not None:
        args.out.write_text(report, encoding="utf-8")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
