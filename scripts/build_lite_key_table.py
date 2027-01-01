"""Regenerate the key table in QUILL Lite's user guide from the command table.

The guide's key list has to be the keys that are actually bound. A guide that
names a key the app does not bind sends somebody to press nothing -- and for a
screen-reader user that is not a moment of confusion, it is a minute of
hunting a menu to find out whether the key or the reader is at fault.

``tests/unit/core/lite/test_lite_docs.py`` already asserts that every bound key
and every command name appears in the guide. This script is the other half:
rather than being told what is missing and hand-patching a Markdown table,
regenerate the block between ``<!-- keys:start -->`` and ``<!-- keys:end -->``
from :data:`quill.core.lite.commands.COMMANDS`, which is the same list the menu
bar is built from. There is then no third place for the two to disagree.

Run after changing the command table::

    python scripts/build_lite_key_table.py          # rewrite the guide
    python scripts/build_lite_key_table.py --check  # fail if it has drifted

The prose outside the markers is authored and is never touched.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from quill.core.app_launcher import is_app_released  # noqa: E402
from quill.core.lite.commands import COMMANDS, plain_label, split_menu  # noqa: E402
from quill.core.lite.keymap import DEFAULT_ALIASES  # noqa: E402

#: The guide is a contents page plus chapter files (quill/core/user_guide_files.py);
#: the table lives in the Keyboard reference chapter, a level 1 page whose
#: menus are level 2 headings and whose submenus are level 3.
GUIDE = REPO_ROOT / "standalone" / "quilllite" / "docs" / "guide"
GUIDE = GUIDE / "lite-guide-keyboard-reference.md"

_START = "<!-- keys:start -->"
_END = "<!-- keys:end -->"

#: Keys the table cannot carry, because they are built per window from however
#: many documents or recent files there happen to be.
_PER_WINDOW = [
    ("**Alt+1** to **Alt+9**", "Go to that numbered document"),
    ("**Alt+Shift+1** to **Alt+Shift+8**", "Reopen that recent file"),
]

_PREAMBLE = """
These are the keys QUILL Lite comes with. If you have changed one, **Ctrl+F1**
shows the keys you really have.
"""

_POSTAMBLE = """
Two of these read differently on a keyboard than in a table: **Ctrl+Shift+>**
and **Ctrl+Shift+<** are the keys your fingers know, and they are listed above
as `Ctrl+Shift+.` and `Ctrl+Shift+,` because that is the same physical key.
"""

#: The heading over the second-chord table, and the sentence that explains it.
#: These are real bindings that are in no menu label, so a table built only from
#: the menu rows would be telling somebody their whole keyboard and leaving six
#: keys out of it.
_ALIAS_PREAMBLE = """
## Second keys

A few commands answer to two keys. The menu shows one of them, and the other
works as well. Changing the first in the Keyboard Manager leaves the second
alone.
"""

#: The heading over the commands a key table would otherwise never mention.
_NO_KEY_PREAMBLE = """
## Commands with no key

These have no key of their own. Open the menu, or press **Ctrl+Shift+P** and
type part of the name. You can give any of them a key in the **Keyboard
Manager** (**Ctrl+Alt+Shift+Space**). Some are there only when their area is on
in **Customize Features**.
"""


def _menu_path(menu: str) -> str:
    """``&Tools|&AI|Accounts and &Usage`` as a reader says it: Tools > AI > ..."""
    return " > ".join(plain_label(part) for part in menu.split("|"))


def render() -> str:
    """The whole block between the markers, ready to drop in."""
    lines: list[str] = [_PREAMBLE.strip(), ""]
    # Grouped by menu path rather than by run of adjacent rows. The Tools menu
    # is the reason: its rows are interrupted by the Spelling submenu and then
    # resume, so a generator that started a new heading every time the path
    # changed printed "### Tools" twice, with five rows stranded under the
    # second one. Somebody hunting Quiet Mode found the first table, did not
    # find it there, and had no reason to suppose there was a second table of
    # the same name further down.
    order: list[str] = []
    grouped: dict[str, list[tuple[str, str]]] = {}
    keyless: list[tuple[str, str]] = []
    for menu, label, key, handler, kind in COMMANDS:
        # "sub" rows are submenu titles: no key of their own, and the submenu
        # they name gets its own heading from the rows that do carry keys.
        if kind in {"sep", "sub"}:
            continue
        # A row with no key (Release Channel, rules 4 and 9) is reached from its
        # menu; it goes in the list after the keys.
        if not key:
            if handler == "cmd_open_studio" and not is_app_released("studio"):
                continue  # not on the menu yet, as in command_areas.visible_commands
            keyless.append((plain_label(label), _menu_path(menu)))
            continue
        if menu not in grouped:
            order.append(menu)
            grouped[menu] = []
        grouped[menu].append((key, plain_label(label)))
    # A submenu sits one heading level below its menu, so heading navigation
    # walks the same tree the menu bar does: "## Edit", then "### Matches"
    # inside it. Each menu comes first, then its submenus, whatever order the
    # rows happen to be declared in.
    parents: list[str] = []
    for menu in order:
        parent, _child = split_menu(menu)
        if parent not in parents:
            parents.append(parent)
    for parent in parents:
        if lines and lines[-1] != "":
            lines.append("")  # a heading needs air above it, in Markdown and by ear
        lines += [f"## {plain_label(parent)}", ""]
        if parent in grouped:
            lines += ["| Key | Command |", "|---|---|"]
            lines += [f"| **{key}** | {label} |" for key, label in grouped[parent]]
        else:
            lines.append("Everything in this menu is in the submenus below.")
        for menu in order:
            menu_parent, child = split_menu(menu)
            if menu_parent != parent or not child:
                continue
            *above, name = menu.split("|")
            where = _menu_path("|".join(above))
            lines += ["", f"### {plain_label(name)} (in {where})", ""]
            lines += ["| Key | Command |", "|---|---|"]
            lines += [f"| **{key}** | {label} |" for key, label in grouped[menu]]
    lines += ["", "## Numbered documents and recent files", "", "| Key | Command |", "|---|---|"]
    lines += [f"| {key} | {what} |" for key, what in _PER_WINDOW]
    # The aliases are bound, and they appear in no menu label -- so a table
    # built only from the menu rows tells somebody their whole keyboard and
    # leaves six working keys out of it.
    titles = {
        handler: (plain_label(label), key)
        for _menu, label, key, handler, kind in COMMANDS
        if kind not in {"sep", "sub"} and handler
    }
    lines += ["", _ALIAS_PREAMBLE.strip(), ""]
    lines += ["| Second key | Command | The key the menu shows |", "|---|---|---|"]
    for handler, alias in DEFAULT_ALIASES.items():
        name, primary = titles.get(handler, (handler, ""))
        lines.append(f"| **{alias}** | {name} | **{primary}** |")
    lines += ["", _POSTAMBLE.strip(), ""]
    lines += [_NO_KEY_PREAMBLE.strip(), "", "| Command | Menu |", "|---|---|"]
    lines += [f"| {name} | {path} |" for name, path in keyless]
    lines.append("")
    return "\n".join(lines)


def rebuilt(text: str) -> str:
    """*text* with the block between the markers replaced."""
    if _START not in text or _END not in text:
        raise SystemExit(f"{GUIDE} has no {_START} / {_END} markers to write between.")
    head, rest = text.split(_START, 1)
    _stale, tail = rest.split(_END, 1)
    return f"{head}{_START}\n\n{render()}\n{_END}{tail}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero if the guide's table is not what the command table renders",
    )
    args = parser.parse_args()

    text = GUIDE.read_text(encoding="utf-8")
    updated = rebuilt(text)
    if args.check:
        if updated != text:
            print(f"{GUIDE} is out of date. Run: python scripts/build_lite_key_table.py")
            return 1
        print(f"{GUIDE} key table is current.")
        return 0
    if updated == text:
        print(f"{GUIDE} key table already current.")
        return 0
    # Keep the guide's own line endings. read_text() turns CRLF into LF, so
    # writing ``updated`` back as-is rewrote every line of a CRLF guide.
    crlf = b"\r\n" in GUIDE.read_bytes()
    GUIDE.write_text(updated, encoding="utf-8", newline="\r\n" if crlf else "")
    print(f"Rewrote the key table in {GUIDE}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
