"""Generate each app's one-page key card from its keys (#2217, GATE-KEYCARD).

A key card is the short, printable summary of an app's most-used keys,
grouped by task, that Help > Key Card opens. It is generated, never written:

- **which** keys go on a card is curated data, not code:
  ``quill/tools/key_cards.json`` lists, for each app, its task groups and the
  rows in each. A row names a command by its id (``"radio.play_pause"``) or a
  menu row by its label (``"Play/Pause"``); nothing in the data says what key
  it is on.
- **the key** comes from where the app gets it: an id from
  :data:`quill.core.app_keymaps.APP_KEYMAPS` (the table
  ``docs/keyboard-reference.md`` is built from, by
  :mod:`quill.tools.build_keymap_reference`), a label from the literal
  ``"&Label\\tKey"`` the app's own menu modules append. A row whose command or
  label no longer exists fails the build rather than printing a stale key.

So a key that moves moves on the card at the next ``--write``, and the drift
gate (``tests/unit/tools/test_key_cards.py``) fails until it does. The card is
also checked against each app's *real* menu bar, row by row, by the app's
GATE-DOCMENU test (QUILL Scan's is in ``tests/unit/apps/test_key_card_menus.py``),
because a key card is a document that names a command beside its key --
exactly the claim that gate reads.

The rule for what is "most used", recorded here so a curator can apply it:
the keys a first session needs (open, play, stop, the volume), then each
task's everyday keys in the order its menu lists them, then the Help rows
(the user guide and this card). Never more than :data:`MAX_KEYS` keys, so the
card stays one page; everything else is in the full keyboard reference the
card links to.

Regenerate the Markdown::

    python -m quill.tools.build_key_cards --write

Check (what the gate runs)::

    python -m quill.tools.build_key_cards --check

Render the HTML and EPUB beside each card with the repo's Pandoc pipeline::

    python -m quill.tools.build_key_cards --render

List the keys a curator can choose from for one app::

    python -m quill.tools.build_key_cards --list radio
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = Path(__file__).resolve().with_name("key_cards.json")

#: A card is one page: this many keys, at most.
MAX_KEYS = 40

#: The file every app's card is written to, inside its ``standalone`` docs.
CARD_NAME = "key-card.md"

#: The family keyboard reference on the website, for apps without their own.
SITE_KEYBOARD_REFERENCE = "https://community-access.github.io/quill/docs/keyboard-reference.html"


#: A key as a menu row writes it: "Ctrl+Shift+O", "F5", "X", "Delete".
_KEY = re.compile(
    r"(?:(?:Ctrl|Alt|Shift|Win)\+)*"
    r"(?:[A-Z0-9]|F\d{1,2}|[.,;'/\[\]=`-]|Enter|Space|Delete|Insert|Home|End|Tab"
    r"|Escape|Back|PageUp|PageDown|Up|Down|Left|Right|Pause)"
)


class KeyCardError(ValueError):
    """The curated data names a row the app no longer has."""


@dataclass(frozen=True)
class CardRow:
    key: str
    action: str


@dataclass(frozen=True)
class AppCard:
    app: str
    name: str
    folder: str
    intro: str
    groups: tuple[tuple[str, tuple[CardRow, ...]], ...]
    reference: str
    reference_label: str

    @property
    def path(self) -> Path:
        return _REPO_ROOT / "standalone" / self.folder / "docs" / CARD_NAME


def load_data() -> dict[str, dict]:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return {key: value for key, value in data.items() if not key.startswith("_")}


def _clean(label: str) -> str:
    title = label.split("\t", 1)[0].replace("&&", "\0").replace("&", "").replace("\0", "&")
    title = title.replace("…", "...").strip()
    while title.endswith("."):
        title = title[:-1].rstrip()
    return title


def _module_paths(patterns: list[str]) -> list[Path]:
    paths: list[Path] = []
    for pattern in patterns:
        found = sorted(_REPO_ROOT.glob(pattern))
        if not found:
            raise KeyCardError(f"no module matches {pattern!r}")
        paths.extend(path for path in found if path not in paths)
    return paths


def literal_menu_keys(paths: list[Path]) -> dict[str, set[str]]:
    """Menu label (cleaned) -> the keys literal ``"&Label\\tKey"`` strings give it."""
    found: dict[str, set[str]] = {}
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            # ("&Play", "X", "play", ""): a table row whose label and key are
            # joined with a tab at run time (QUILL Player's transport).
            if (
                isinstance(node, ast.Tuple)
                and len(node.elts) >= 2
                and all(
                    isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts[:2]
                )
                and "&" in node.elts[0].value  # type: ignore[attr-defined]
                and _KEY.fullmatch(node.elts[1].value)  # type: ignore[attr-defined]
            ):
                label, key = node.elts[0].value, node.elts[1].value  # type: ignore[attr-defined]
                found.setdefault(_clean(label), set()).add(key)
                continue
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            text = node.value
            if text.count("\t") != 1 or "\n" in text:
                continue
            label, key = text.split("\t")
            key = key.strip()
            if not label.strip() or not key or " " in key.strip():
                continue
            found.setdefault(_clean(label), set()).add(key)
    return found


#: "Weather: Weather Now...": a palette title's app prefix, not the menu's words.
_PALETTE_PREFIX = re.compile(r"^[A-Z][A-Za-z ]{1,20}: ")


def _command_titles(paths: list[Path]) -> dict[str, str]:
    """Command id -> the words the app's own menu gives it.

    Read from the app's modules only, in the shapes its rows are written in:
    ``label("&Go to Position...", "podcasts.go_to_position")``,
    ``self._menu_label(_("&Browse..."), "radio.browse")`` and table rows
    ``("studio.capture", "&Capture screen...", handler)``. A label with an
    access letter is a menu row's and wins over one without (a palette title).
    """
    from quill.tools.build_keymap_reference import _looks_like_id, _string_of

    found: dict[str, tuple[bool, str]] = {}

    def offer(command_id: str, label: str) -> None:
        if not label.strip() or _looks_like_id(label):
            return
        menu_row = "&" in label
        if command_id not in found or (menu_row and not found[command_id][0]):
            found[command_id] = (menu_row, label)

    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                parts = list(node.args)
            elif isinstance(node, ast.Tuple):
                parts = list(node.elts)
            else:
                continue
            strings = [_string_of(part) for part in parts[:3]]
            for at, text in enumerate(strings):
                if not _looks_like_id(text):
                    continue
                for other in (at - 1, at + 1):
                    if 0 <= other < len(strings) and strings[other]:
                        offer(text, strings[other])
                        break
    titles = {}
    for command_id, (menu_row, label) in found.items():
        title = _clean(label)
        if not menu_row:
            title = _PALETTE_PREFIX.sub("", title)
        titles[command_id] = title
    return titles


def _DEFAULT_KEYMAP() -> dict[str, str]:  # noqa: N802 - reads like the table it returns
    """The family defaults an app shell falls back to (``AppShell._binding_for``)."""
    from quill.core.keymap import DEFAULT_KEYMAP

    return DEFAULT_KEYMAP


def _key_source(dotted: str) -> Callable[[str], str] | None:
    """``"module:function"``: where an app that keeps its own key table says a key.

    QUILL Transcribe's shared rows show :func:`quill.core.transcribe.parity.menu_key`,
    not ``APP_KEYMAPS``; the card asks the same function the menu does.
    """
    if not dotted:
        return None
    module, _, name = dotted.partition(":")
    function: Callable[[str], str] = getattr(importlib.import_module(module), name)
    return function


def _is_command_id(entry: str) -> bool:
    return "." in entry and " " not in entry and entry == entry.lower() and "/" not in entry


def build_card(app: str, spec: dict) -> AppCard:
    from quill.core.app_keymaps import APP_KEYMAPS

    paths = _module_paths(spec["modules"])
    keymap = APP_KEYMAPS.get(spec.get("keymap", app), {})
    menu_keys = literal_menu_keys(paths)
    titles = _command_titles(paths)
    key_source = _key_source(spec.get("key_source", ""))
    groups: list[tuple[str, tuple[CardRow, ...]]] = []
    seen: set[str] = set()
    problems: list[str] = []
    for group in spec["groups"]:
        rows: list[CardRow] = []
        for row in group["rows"]:
            # A row is a command id or a menu label, or {"row": ..., "as": ...}
            # when the menu words a keymap command differently from its
            # palette title ("Play" for radio.play_pause). "as" renames the
            # action only; the key still comes from the app, and GATE-DOCMENU
            # still checks the name against the real menu row.
            entry, shown = (row["row"], row["as"]) if isinstance(row, dict) else (row, "")
            if _is_command_id(entry):
                key = (
                    (key_source(entry) if key_source else "")
                    or keymap.get(entry, "")
                    or _DEFAULT_KEYMAP().get(entry, "")
                )
                if not key:
                    problems.append(f"{app}: {entry} has no key in APP_KEYMAPS[{app!r}]")
                    continue
                action = shown or titles.get(entry, "")
                if not action:
                    problems.append(f"{app}: no menu title found for {entry}")
                    continue
            else:
                # "Play=X": a label two menu rows share ("Play" in the Play
                # menu and in the playlist's), narrowed to the one on X. The
                # key must still be one the app's own modules give that label.
                entry, _, wanted = entry.partition("=")
                keys = menu_keys.get(_clean(entry), set())
                if wanted:
                    keys = {key for key in keys if key == wanted}
                if len(keys) != 1:
                    problems.append(
                        f"{app}: menu row {entry!r} has "
                        + (f"several keys {sorted(keys)}" if keys else "no literal key")
                    )
                    continue
                key, action = next(iter(keys)), _clean(entry)
            if key.lower() in seen:
                problems.append(f"{app}: {key} is on the card twice")
            seen.add(key.lower())
            rows.append(CardRow(key, shown or action))
        groups.append((group["title"], tuple(rows)))
    if problems:
        raise KeyCardError("\n".join(problems))
    if len(seen) > MAX_KEYS:
        raise KeyCardError(f"{app}: {len(seen)} keys; a card holds at most {MAX_KEYS}")
    reference = spec.get("reference", "")
    return AppCard(
        app=app,
        name=spec["name"],
        folder=spec["folder"],
        intro=spec["intro"],
        groups=tuple(groups),
        reference=reference or SITE_KEYBOARD_REFERENCE,
        reference_label=spec.get("reference_label", "the family keyboard reference"),
    )


def cards() -> list[AppCard]:
    return [build_card(app, spec) for app, spec in load_data().items()]


def render_markdown(card: AppCard) -> str:
    count = sum(len(rows) for _title, rows in card.groups)
    lines = [
        "<!-- AUTO-GENERATED FILE. Do not hand-edit.",
        "    Generated by quill/tools/build_key_cards.py from quill/tools/key_cards.json",
        "    and the app's own keys. To update: python -m quill.tools.build_key_cards --write -->",
        "",
        f"# {card.name} Key Card",
        "",
        card.intro,
        "",
        f"These are the {count} keys you will use most, grouped by task. Every key here",
        "is a default: if you change a key in the app, the app's menus show your own.",
        "Press F1 on any control to hear what it does, and Alt to reach the menus.",
        "",
    ]
    for title, rows in card.groups:
        lines.extend([f"## {title}", "", "| Key | Action |", "| --- | --- |"])
        lines.extend(f"| **{row.key}** | {row.action} |" for row in rows)
        lines.append("")
    lines.extend([
        "## More keys",
        "",
        f"Every other key is in the [{card.name} user guide](userguide.html) and in",
        f"[{card.reference_label}]({card.reference}).",
        "",
    ])
    return "\n".join(lines)


def drifted() -> list[Path]:
    """Every card whose committed Markdown differs from what the data makes."""
    stale = []
    for card in cards():
        committed = card.path.read_text(encoding="utf-8") if card.path.is_file() else ""
        if committed != render_markdown(card):
            stale.append(card.path)
    return stale


def _render(card: AppCard) -> None:
    render_document(card.path)


def render_document(source: Path) -> None:
    """HTML and EPUB beside *source*, exactly as the docs pipeline renders them."""
    import os
    import subprocess

    sys.path.insert(0, str(_REPO_ROOT / "scripts"))
    import release_readiness  # type: ignore[import-not-found]

    pandoc = release_readiness._resolve_pandoc()
    template = _REPO_ROOT / "docs" / "pandoc" / "quill-accessible.html5"
    title = release_readiness._page_title(source)
    subprocess.run(
        [pandoc, str(source), "-f", "gfm+smart", "-t", "html5", "-s", "--template",
         str(template), "--metadata", f"pagetitle={title}", "-o",
         str(source.with_suffix(".html"))],
        check=True, cwd=_REPO_ROOT,
    )  # fmt: skip
    identifier = release_readiness._epub_identifier(source.relative_to(_REPO_ROOT))
    subprocess.run(
        [pandoc, str(source), "-f", "gfm+smart", "-t", "epub3", "--metadata",
         f"identifier={identifier}", "-o", str(source.with_suffix(".epub"))],
        check=True, cwd=_REPO_ROOT,
        env={**os.environ, "SOURCE_DATE_EPOCH": release_readiness.EPUB_SOURCE_DATE_EPOCH},
    )  # fmt: skip


def _list(app: str) -> int:
    from quill.core.app_keymaps import APP_KEYMAPS

    spec = load_data().get(app)
    if spec is None:
        print(f"no app {app!r} in {DATA_PATH.name}")
        return 2
    paths = _module_paths(spec["modules"])
    keymap = APP_KEYMAPS.get(spec.get("keymap", app), {})
    titles = _command_titles(paths) if keymap else {}
    for command_id, key in keymap.items():
        print(f"{key:24} {command_id:40} {titles.get(command_id, '?')}")
    for label, keys in sorted(literal_menu_keys(paths).items()):
        print(f"{'/'.join(sorted(keys)):24} {'(menu)':40} {label}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="regenerate every card")
    group.add_argument("--check", action="store_true", help="fail if a card has drifted")
    group.add_argument("--render", action="store_true", help="render HTML and EPUB too")
    group.add_argument("--list", metavar="APP", help="list the keys an app's card can use")
    args = parser.parse_args(argv)

    if args.list:
        return _list(args.list)
    if args.check:
        stale = drifted()
        for path in stale:
            print(f"  stale: {path.relative_to(_REPO_ROOT).as_posix()}")
        if stale:
            print(
                "Key cards have drifted. Regenerate: python -m quill.tools.build_key_cards --write"
            )
            return 1
        print("Every key card matches its app's keys.")
        return 0
    for card in cards():
        fresh = render_markdown(card)
        if not card.path.is_file() or card.path.read_text(encoding="utf-8") != fresh:
            card.path.write_text(fresh, encoding="utf-8", newline="\n")
            print(f"wrote {card.path.relative_to(_REPO_ROOT).as_posix()}")
        if args.render:
            _render(card)
            print(f"rendered {card.path.with_suffix('.html').relative_to(_REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
