"""Generate the keybinding reference from the keymap itself (GATE-KEYREF).

EdSharp generates ``Hotkeys.md`` from the same table its Key Describer and
menus read: one table, three consumers, and the documentation cannot drift
because nobody writes it. Imported for QUILL 2026-08-27:
``docs/keyboard-reference.md`` is generated from
:data:`quill.core.keymap.DEFAULT_KEYMAP` and
:data:`quill.core.app_keymaps.APP_KEYMAPS` -- the single source of truth for
what is *bound* -- with command titles harvested from the registration
tables the running apps use. A binding added, moved or removed without
regenerating fails the drift gate (``tests/unit/tools/test_keymap_reference.py``).

This documents the **default** keymap; the live, per-user truth is still
Help > Open Keyboard Reference in-app, which renders whatever is actually
bound after customisation. The two agree on day one by construction.

Regenerate::

    python -m quill.tools.build_keymap_reference --write

Check (what the gate runs)::

    python -m quill.tools.build_keymap_reference --check
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.keymap import DEFAULT_ALIASES, DEFAULT_KEYMAP
from quill.core.keymap_format import format_binding_for_display

_REPO_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_PATH = _REPO_ROOT / "docs" / "keyboard-reference.md"

#: Where ``register("id", "Title", ...)`` calls and ``("id", "Title",
#: handler)`` tuples name the commands: the whole UI tree, because command
#: registration is spread across the main-frame mixins by design (GATE-11).
_TITLE_SOURCE_DIRS = ("quill/ui",)

#: Single files outside those directories that name commands the same way: the
#: WordPress rows, whose titles both editors' menus read (wordpress/menu.py).
_TITLE_SOURCE_FILES = (
    "quill/core/wordpress/menu.py",
    "quill/apps/social/ui/ai.py",
    "quill/apps/quillville_menus.py",
    "quill/apps/converter_menu.py",  # Inspect Compared Frames in Studio (#4154)
    "quill/apps/podcasts_menu_transcript.py",  # Cast transcript display and naming
    "quill/apps/podcasts_file_commands.py",  # Cast's Copy Files and Start from the Beginning
    "quill/apps/radio_receiver_menu.py",  # Radio Receivers and the Receiver Dial
    "quill/apps/radio_menu_bar.py",  # Radio's Station menu, including Victor export
    "quill/apps/studio_auphonic.py",  # Studio's Process with Auphonic in Quill Converter
    "quill/apps/radio_help_docs.py",  # Help > Key Card (app.key_card, #2217)
    "quill/apps/weather_family.py",  # Weather's Back Up and Restore Family Settings
    "quill/apps/inkwell_family.py",  # Inkwell's Back Up and Restore Family Settings
)

_APP_DISPLAY = {
    "social": "QUILL Social",
    "radio": "Quill Radio",
    "cast": "QUILL Cast",
    "transcribe": "QUILL Transcribe",
    "quillville": "QuillVille",
    "weather": "Quill Weather",
    "converter": "Quill Converter",
    "player": "QUILL Player",
    "inkwell": "Quill Inkwell",
    "beacon": "QuillBeacon",
    "scan": "QUILL Scan",
    "capture": "QUILL Capture",
    "quillpress": "QuillPress",
    "github_workbench": "Quill GitHub: the GitHub Workbench",
    "wordpress_workbench": "QuillPress: the WordPress Workbench",
}


def _workbench_titles() -> dict[str, str]:
    """Both Workbench windows' rows, titled as their menu bars show them."""
    from quill.core.github.workbench_window_menu import WINDOW_MENU
    from quill.core.wordpress.workbench_window_menu import WINDOW_MENU as WORDPRESS_MENU
    from quill.core.workbench.menus import rows

    titles = {
        row.command_id: _clean_menu_label(row.label)
        for menu in (WINDOW_MENU, WORDPRESS_MENU)
        for _menu, row in rows(menu)
    }
    titles.update({
        "github.workbench.filter_alias": "Filter... (second key)",
        "github.workbench.inbox_home": "Inbox (second key)",
        "github.workbench.refresh_alias": "Refresh (second key)",
        "github.workbench.remove": "Remove, safely (in the list)",
        "github.workbench.cancel_run": "Cancel Run... (Ctrl+Break, in the list)",
    })
    return titles


#: Section headings for the editor table, by command-id prefix, in the order
#: they should appear. Anything unmatched lands in "Everything else".
_EDITOR_SECTIONS: tuple[tuple[str, str], ...] = (
    ("file.", "Files"),
    ("edit.", "Editing"),
    ("format.", "Formatting"),
    ("navigate.", "Navigation"),
    ("view.", "View"),
    ("speech.", "Speech"),
    ("braille.", "Braille"),
    ("tools.", "Tools"),
    ("ai.", "AI"),
    ("window.", "Windows and Tabs"),
    ("app.", "Application"),
    ("help.", "Help"),
)


def harvest_titles() -> dict[str, str]:
    """Command id -> spoken title, from the registration tables."""
    titles: dict[str, str] = {}
    paths: list[Path] = []
    for rel in _TITLE_SOURCE_DIRS:
        # The editor's own modules first: a command id has one title here, and
        # where an app's menu words it differently (Studio's "Ask..."), the
        # editor table must still say what the editor's menu says.
        found = (_REPO_ROOT / rel).rglob("*.py")
        paths.extend(sorted(found, key=lambda path: (not path.name.startswith("main_frame"), path)))
    paths.extend(_REPO_ROOT / rel for rel in _TITLE_SOURCE_FILES)
    for path in paths:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            # commands.register("id", "Title", handler, ...)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("register", "try_register")
                and len(node.args) >= 2
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                titles.setdefault(node.args[0].value, node.args[1].value)
            # self._menu_label(_("&Label..."), "command.id") -- the menu is
            # where many commands carry their only human name.
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_menu_label"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                label = _string_of(node.args[0])
                if label:
                    titles.setdefault(node.args[1].value, _clean_menu_label(label))
            # ("id", "Title", handler) palette rows, and ("&Label", "id", ...)
            # app-menu rows.
            elif (
                isinstance(node, ast.Tuple)
                and len(node.elts) >= 2
                and isinstance(node.elts[0], ast.Constant)
                and isinstance(node.elts[0].value, str)
                and isinstance(node.elts[1], ast.Constant)
                and isinstance(node.elts[1].value, str)
            ):
                first, second = node.elts[0].value, node.elts[1].value
                if _looks_like_id(first) and not _looks_like_id(second):
                    titles.setdefault(first, _clean_menu_label(second))
                elif _looks_like_id(second) and not _looks_like_id(first):
                    titles.setdefault(second, _clean_menu_label(first))
    return titles


def _string_of(node: ast.expr) -> str:
    """The literal inside ``"x"`` or ``_("x")``, else ""."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_"
        and len(node.args) == 1
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ):
        return node.args[0].value
    return ""


def _looks_like_id(value: str) -> bool:
    return "." in value and " " not in value and "&" not in value and value == value.lower()


def _clean_menu_label(label: str) -> str:
    return label.replace("&", "").split("\t")[0].strip()


def _title_for(command_id: str, titles: dict[str, str]) -> str:
    title = titles.get(command_id)
    if title:
        return title
    # Fallback for loop-registered families (copy_to_tray_1..12 and kin)
    # whose titles are f-strings the harvest cannot see: readable words from
    # the id itself, which for these families is exactly the runtime title.
    tail = command_id.split(".", 1)[-1].replace("_", " ")
    return tail.capitalize()


def _table(rows: list[tuple[str, str, str]]) -> list[str]:
    lines = ["| Key | Command | Command id |", "| --- | --- | --- |"]
    for binding, title, command_id in rows:
        shown = binding or "(unbound by default)"
        lines.append(f"| {shown} | {title} | `{command_id}` |")
    return lines


def _in_public_editor(command_id: str) -> bool:
    """Whether the public QUILL editor has *command_id* at all.

    A command of an unreleased feature is not in it: GitHub, WordPress and
    Forms moved to Quill GitHub and QuillPress on 2026-12-25, and their keys
    are listed under those apps below, not under the editor.
    """
    from quill.core.feature_catalog import FEATURE_DEFINITIONS
    from quill.core.features import feature_for_command

    definition = FEATURE_DEFINITIONS.get(feature_for_command(command_id))
    return definition is None or definition.released


def _editor_rows(titles: dict[str, str]) -> list[tuple[str, list[tuple[str, str, str]]]]:
    grouped: dict[str, list[tuple[str, str, str]]] = {label: [] for _, label in _EDITOR_SECTIONS}
    grouped["Everything else"] = []
    for command_id, binding in DEFAULT_KEYMAP.items():
        if not _in_public_editor(command_id):
            continue
        label = next(
            (name for prefix, name in _EDITOR_SECTIONS if command_id.startswith(prefix)),
            "Everything else",
        )
        display = format_binding_for_display(binding)
        # A command with a shipped second chord shows both, because a reference
        # that lists one of two working keys is a reference somebody checks and
        # then does not believe. See keymap.DEFAULT_ALIASES.
        alias = DEFAULT_ALIASES.get(command_id, "")
        if alias:
            display = f"{display} or {format_binding_for_display(alias)}"
        grouped[label].append((display, _title_for(command_id, titles), command_id))
    for rows in grouped.values():
        rows.sort(key=lambda row: (row[0], row[2]))
    return [(label, rows) for label, rows in grouped.items() if rows]


def _agent_window_menu_rows(native_keys: dict[str, str]) -> list[str]:
    """The task window's own View and Task menus: each row's letter, and its chord.

    Read from ``quill/core/ai/agent_window_menu.py``, the labels the window
    builds, so a moved letter moves here too.
    """
    from quill.core.ai import agent_window_menu as menu
    from quill.core.ai.agent_looks import LOOKS

    chords = {
        menu.AGENT_LOOK: native_keys["LOOK_KEY"],
        menu.ACCESSIBLE_VIEW: native_keys["ACCESSIBLE_KEY"],
        menu.ACCESSIBILITY_HELP: native_keys["HELP_KEY"],
    }
    held = {
        menu.START_VOICE_CONVERSATION,
        menu.PAUSE_VOICE_CONVERSATION,
        menu.END_VOICE_CONVERSATION,
        menu.RELEASE_SEND,
    }

    def row(label: str, where: str = "") -> str:
        index = label.find("&")
        letter = label[index + 1].upper() if index >= 0 else ""
        name = label.replace("&", "")
        return f"| {where}{name} | {letter} | {chords.get(label, 'None')} |"

    practice = ", ".join(
        f"{label.replace('&', '').removeprefix('Practice ').rstrip('.')} "
        f"({label[label.find('&') + 1].upper()})"
        for label in menu.practice_labels(look.label for look in LOOKS)
    )
    return [
        "### The task window's own menus",
        "",
        "Press F10, then Down Arrow to open View (Right Arrow first for Task), then "
        "the row's letter. The two menus themselves have no letter, because Alt+V "
        "and Alt+T are the window's Agent Activity and Stop buttons. A row appears "
        "only where the window offers it: Go to Originating Editor in a document "
        "task, the voice rows where local voice is supported, Return to Open Idle "
        "Task and Minimize Task in a task opened from an editor, and Task where "
        "Plan First is offered.",
        "",
        "| Row | Letter | Key |",
        "| --- | --- | --- |",
        *(row(label, "View > ") for label in menu.VIEW_ROWS if label not in held),
        *(row(label, "Task > ") for label in (menu.PLAN_FIRST, menu.REVIEW_PLAN)),
        "",
        f"Practice an Agent Look's own rows: {practice}.",
        "",
    ]


def generate() -> str:
    titles = {**harvest_titles(), **_workbench_titles()}
    for command in tuple(titles):
        if command in {
            "podcasts.time_" + mode
            for mode in ("none", "headings", "turn", "paragraph", "interval")
        }:
            titles[command] = "Timestamps: " + titles[command]
    lines: list[str] = [
        "<!-- AUTO-GENERATED FILE. Do not hand-edit.",
        "    Generated by quill/tools/build_keymap_reference.py from",
        "    quill.core.keymap.DEFAULT_KEYMAP and quill.core.app_keymaps.APP_KEYMAPS.",
        "    To update: python -m quill.tools.build_keymap_reference --write -->",
        "",
        "# QUILL Keyboard Reference (default bindings)",
        "",
        "Generated from the keymap the apps actually load, so this document",
        "cannot drift from the code. Bindings shown as `QUILL Key + <key>` are",
        "chords: press Ctrl+Shift+Grave, release, then the second key. Every",
        "binding here is a *default* -- the in-app reference (Help > Open",
        "Keyboard Reference) always shows your own customised keymap.",
        "",
        "Editor commands with default bindings: "
        f"{sum(1 for command_id in DEFAULT_KEYMAP if _in_public_editor(command_id))}.",
        "",
        "## The QUILL editor",
        "",
    ]
    for label, rows in _editor_rows(titles):
        lines.append(f"### {label}")
        lines.append("")
        lines.extend(_table(rows))
        lines.append("")
    # Social owns a rebindable keymap. Read the same defaults as its menu.
    from quill.apps.social.keymap import AI_KEYS

    for app_id, keymap in {**APP_KEYMAPS, "social": AI_KEYS}.items():
        app_name = _APP_DISPLAY.get(app_id, app_id.title())
        lines.append(f"## {app_name} (app keys)")
        lines.append("")
        lines.append(
            "App keys, not editor keys: these apply inside the app named "
            "above and never inside the QUILL editor."
        )
        lines.append("")
        from quill.core.app_keymaps_ai import AGENT_TASK_TITLES
        from quill.core.app_keymaps_family import FAMILY_BACKUP_TITLES

        rows = [
            (
                format_binding_for_display(binding),
                AGENT_TASK_TITLES.get(app_id, "")
                if command_id == "tools.hosted_ai_task" and app_id in AGENT_TASK_TITLES
                else FAMILY_BACKUP_TITLES.get(command_id) or _title_for(command_id, titles),
                command_id,
            )
            for command_id, binding in keymap.items()
        ]
        rows.sort(key=lambda row: (row[0], row[2]))
        lines.extend(_table(rows))
        lines.append("")
        if app_id == "cast":
            lines.extend([
                "Place-specific Arrange controls are menu-only to avoid stealing existing "
                "row and text-input shortcuts. In View > Arrange, or Shift+F10 > Arrange, "
                "choose **Place View Details**, **Place Columns**, **Place Row Speech** or "
                "**Speak in Column Order**. The named layout, archive/restore, hide/restore, "
                "and context-pin commands are also menu-only. View > My Commands is the "
                "personal command menu. F1 explains the focused control.",
                "",
            ])
    # Native agent windows have their own scoped key handling, separate
    # from the editors' persisted global keymap. Read the literal chooser
    # and local help keys from the actual implementation without importing wx.
    source = _REPO_ROOT / "quill/ui/native_agent_views.py"
    native_keys: dict[str, str] = {}
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id in ("LOOK_KEY", "ACCESSIBLE_KEY", "HELP_KEY")
                    and isinstance(node.value.value, str)
                ):
                    native_keys[target.id] = node.value.value
    lines.extend([
        "## Native agent windows (QUILL and QUILL Lite)",
        "",
        "These are scoped to an actual native task or AI Conversation window, "
        "not new editor bindings. A customized binding can take precedence; "
        "F10 reaches the agent window's own menu. F1 gives the focused control's "
        "help. Use the labeled native controls if a key is unavailable.",
        "",
        "| Key | Where / action |",
        "| --- | --- |",
        f"| {native_keys['LOOK_KEY']} | Agent Look chooser; Escape cancels. |",
        f"| {native_keys['ACCESSIBLE_KEY']} | Accessible View for the current reading area. |",
        f"| {native_keys['HELP_KEY']} | Contextual Accessibility Help. |",
        "| Arrows, Tab, Enter | Answer List: rows and review/composer; the chosen "
        "Tab preference controls Enter. |",
        "| C, B, Q, D, R, F | Answer List Messages: copy, code, waiting question, "
        "changes, unsent quote, local read-only fork context. |",
        "| Shift+Tab, Tab | Answer List review: selected row, composer. |",
        "| F6 / Shift+F6 | Workbench panes when available. |",
        "| Shift+Up, Escape | Terminal: output from prompt, return to prompt. |",
        "| Ctrl+R, Up/Down | Terminal history search; recall on a single-line "
        "prompt with no selection. |",
        "| Tab, /help | Terminal unique local completion, actual available local "
        "commands; otherwise normal Tab. |",
        "| Up/Down, Left/Right, Q, Enter | Outline: browse, collapse/expand, next "
        "waiting question, read selected item. |",
        "| H / Shift+H, Enter | Document: next/previous heading, formatted read-only review. |",
        "| Arrows, Enter | Changes and Braille-first: select row and inspect, not apply. |",
        "| Tab, Shift+Tab | Guided: move between available answer controls, where supported. |",
        "| Alt+S, Alt+T, Alt+M, Alt+N | Task window: Send, Stop, Resume, Answer "
        "Question, when enabled. |",
        "| Tab, Space or F10 Task menu | Plan First checkbox when offered. |",
        "| Alt+P, Alt+N | Review Plan: editable plan and optional planning note. |",
        "| Alt+S, Alt+D, Alt+K, Alt+L/Escape | Review Plan: Approve and Start, "
        "Approve Don't Start, Keep Planning, Answer Later. |",
        "| Alt+O, Alt+D, Alt+L/Escape | Native approval: Allow once, Don't allow, Answer later. |",
        "| Alt+T | Native approval: Allow for this task only when offered; not Guided. |",
        "| Alt+U | Project task: existing eligible Undo Last Turn, not atomic restoration. |",
        "| Ctrl+F9 | Optional local reviewed agent dictation from the composer, if "
        "the key is free; manual Send. |",
        "",
        "Full QUILL's editor leader, Ctrl+Shift+Grave then E, Shift+W, Shift+U or J, "
        "opens Agent Activity, Answer Waiting Request, Turn Status or Find in Saved "
        "Conversations. In Lite use Tools, then AI (Alt+T, A), then V, W, N or F; "
        "G returns to the same agent, M finds open-task messages, and O reads "
        "Originating Agent Status. The last three are menu-only in Full QUILL. "
        "In the agent window, Minimize Task (Keep Running) keeps that same native "
        "task; it does not detach it or create another composer.",
        "",
    ])
    lines.extend(_agent_window_menu_rows(native_keys))
    from quill.core.transcription.reader_keys import READER_KEYS

    lines.extend([
        "## Read-only transcript reader",
        "",
        "These shortcuts apply while the read-only transcript has focus. "
        "Press Escape to leave Key Describer, then to clear a speaker filter.",
        "",
        "| Key | Command | What it does |",
        "| --- | --- | --- |",
    ])
    for reader_key in READER_KEYS:
        if reader_key.key:
            title = reader_key.label.replace("&", "").rstrip(".")
            lines.append(f"| {reader_key.key} | {title} | {reader_key.help} |")
    lines.append("")
    from quill.core.inkwell_tools.prefix import PREFIX_COMMANDS

    lines.extend([
        "## Quill Inkwell key letters",
        "",
        "The Inkwell key is optional and has no key until you choose one in "
        "Preferences, Keys. Press it, then one of these within three seconds, in "
        "any program. F1 also lists them, Escape cancels, and pressing the Inkwell "
        "key twice types the key itself. These are the defaults; each can be "
        "changed on the same page.",
        "",
        "| Key after the Inkwell key | Command |",
        "| --- | --- |",
    ])
    lines.extend(f"| {command.key} | {command.title} |" for command in PREFIX_COMMANDS)
    lines.append("")
    lines.extend([
        "## Studio still-picture commands (development build)",
        "",
        "In the Capture menu or command palette, choose **Open picture in Inspector**, "
        "**Review temporary desktop screenshot** or **Inspect a video frame**. In Picture Maker, "
        "arrow through Versions, then Tab to Inspect or Compare. In Inspector, Tab to Suggest "
        "alt text. Ctrl+A and Ctrl+C copy the focused text field. F1 opens contextual help.",
    ])
    lines.extend([
        "",
        "In the development build, **Revise this copy** opens a separate approval for an "
        "image-guided edit. Choose a source in Versions, type instructions and Tab to Revise "
        "this copy. The response becomes a new version. Windows screen-reader verification "
        "remains pending.",
    ])
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="regenerate the reference")
    group.add_argument("--check", action="store_true", help="fail if the reference has drifted")
    args = parser.parse_args(argv)

    fresh = generate()
    if args.write:
        OUTPUT_PATH.write_text(fresh, encoding="utf-8", newline="\n")
        print(f"wrote {OUTPUT_PATH.relative_to(_REPO_ROOT)}")
        return 0
    committed = OUTPUT_PATH.read_text(encoding="utf-8") if OUTPUT_PATH.exists() else ""
    if committed != fresh:
        print(
            "docs/keyboard-reference.md has drifted from the keymap. "
            "Regenerate with: python -m quill.tools.build_keymap_reference --write"
        )
        return 1
    print("keyboard-reference.md matches the keymap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
