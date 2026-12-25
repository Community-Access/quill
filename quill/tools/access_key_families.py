"""GATE-14 across files: one window built by a class and its mixins.

``check_access_keys`` reads one module at a time, and scopes a class that is
not a ``wx.Dialog`` / ``wx.Frame`` **per method**, because such a class
usually builds a different window in each method. That left one shape of
window unseen: a frame whose controls are added by **mixins in other
modules**. The AI task window is that shape (``AgentWindow`` and about ten
mixins), and on 2026-12-25 two lanes each added a button to it from a
different mixin: "Allowed for This Tas&k..." beside "Spo&ken progress", and
"A&nswer Question" beside "Tur&n Status". Each module was clean on its own,
the gate said so, and neither key of either pair pressed anything.

This pass joins a window class to the mixins it inherits, across modules:

* A **window class** is a ``Dialog`` / ``Frame`` subclass, as in the
  per-module pass. Its family is every class it inherits from that is defined
  in the scanned folders, to any depth, so a subclass window
  (``ProjectTaskWindow(AgentWindow)``) answers for its parent's controls too.
* A window ancestor contributes every label in it. A **mixin** contributes
  only the methods that add controls to the window it is mixed into: a method
  that itself opens a window (it constructs or calls something named
  ``...Dialog`` or ``...Frame``, or shows a modal) is building a different
  window, and stays in the per-method scope it always had.
* A mixin method that builds a **menu** is left out too: a menu item's letter
  works only inside the open menu, and menus have their own gate.
* A class named in :data:`MANY_WINDOW_HOSTS` is skipped: an app's main frame
  inherits dozens of mixins that each build their own dialogs, and joining
  them would invent collisions between controls that never share a screen.
  Their own controls are menus, which have their own gate.

Collisions already reported inside one class by the per-module pass are not
repeated here: only pairs whose two labels come from **different classes**
are this pass's to report.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

from quill.tools.access_key_labels import _index, _labeled_constructions, _learn_helpers

__all__ = ["MANY_WINDOW_HOSTS", "FamilyCollision", "family_collisions"]

#: Window classes whose mixins build other windows, by class name -> reason.
MANY_WINDOW_HOSTS: dict[str, str] = {
    "MainFrame": "the editor's main frame: its mixins each build their own dialogs",
}


@dataclass(frozen=True)
class FamilyCollision:
    window: str
    path: str
    line: int
    label: str
    other_path: str
    other_line: int
    other_label: str
    letter: str

    def __str__(self) -> str:
        return (
            f"{self.window}: {self.label!r} ({self.path}:{self.line}) and "
            f"{self.other_label!r} ({self.other_path}:{self.other_line}) both claim "
            f"Alt+{self.letter}, in one window built by a class and its mixins"
        )


@dataclass
class _Class:
    name: str
    rel: str
    bases: tuple[str, ...]
    is_window: bool
    #: Every label in the class, and those in methods that open no window.
    all_sites: list[tuple[int, str, str]] = field(default_factory=list)
    own_window_sites: list[tuple[int, str, str]] = field(default_factory=list)


def _base_name(base: ast.expr) -> str:
    if isinstance(base, ast.Attribute):
        return base.attr
    return str(getattr(base, "id", "") or "")


def _is_window_base(name: str) -> bool:
    return "Dialog" in name or "Frame" in name


def _opens_a_window(method: ast.AST) -> bool:
    """Whether *method* builds a window or a menu of its own, not its host's controls."""
    for node in ast.walk(method):
        named = getattr(node, "id", None) or getattr(node, "attr", None) or getattr(node, "arg", "")
        if isinstance(named, str) and "menu" in named.lower():
            return True  # a menu's letters work inside the open menu only
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if not isinstance(name, str):
            continue
        if _is_window_base(name) or name in {"ShowModal", "_show_modal_dialog"}:
            return True
    return False


def _classes_in(source: str, rel: str) -> list[_Class]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    index = _index(tree)
    helpers = _learn_helpers(index.functions)
    found: list[_Class] = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases = tuple(name for name in map(_base_name, node.bases) if name)
        entry = _Class(node.name, rel, bases, any(_is_window_base(b) for b in bases))
        for method in node.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            sites = _labeled_constructions(method, helpers, index.tables, node.name)
            entry.all_sites.extend(sites)
            if not _opens_a_window(method):
                entry.own_window_sites.extend(sites)
        found.append(entry)
    return found


def family_collisions(sources: dict[str, str]) -> list[FamilyCollision]:
    """Cross-class collisions in windows built from *sources* (``rel -> text``)."""
    by_name: dict[str, list[_Class]] = {}
    for rel in sorted(sources):
        for entry in _classes_in(sources[rel], rel):
            by_name.setdefault(entry.name, []).append(entry)

    def is_window(entry: _Class, seen: frozenset[str] = frozenset()) -> bool:
        if entry.is_window:
            return True
        return any(
            is_window(parent, seen | {entry.name})
            for base in entry.bases
            if base not in seen
            for parent in by_name.get(base, [])[:1]
        )

    def family(entry: _Class) -> list[_Class]:
        members: list[_Class] = []
        seen: set[str] = set()
        stack = [entry]
        while stack:
            current = stack.pop(0)
            if current.name in seen:
                continue
            seen.add(current.name)
            members.append(current)
            for base in current.bases:
                candidates = by_name.get(base, [])
                if len(candidates) == 1:  # an ambiguous name joins nothing
                    stack.append(candidates[0])
        return members

    collisions: list[FamilyCollision] = []
    reported: set[tuple[str, int, str, int]] = set()
    for name in sorted(by_name):
        for entry in by_name[name]:
            if not is_window(entry) or entry.name in MANY_WINDOW_HOSTS:
                continue
            members = family(entry)
            if any(member.name in MANY_WINDOW_HOSTS for member in members):
                continue
            first: dict[str, tuple[_Class, int, str]] = {}
            for member in members:
                sites = member.all_sites if is_window(member) else member.own_window_sites
                for line, label, letter in sites:
                    if "&" not in label:
                        continue
                    claim = first.get(letter)
                    if claim is None:
                        first[letter] = (member, line, label)
                        continue
                    owner, other_line, other_label = claim
                    if owner is member or other_label == label:
                        continue  # inside one class: the per-module pass's finding
                    key = (member.rel, line, owner.rel, other_line)
                    if key in reported:
                        continue  # a subclass window repeats its parent's pair
                    reported.add(key)
                    collisions.append(
                        FamilyCollision(
                            entry.name,
                            member.rel,
                            line,
                            label,
                            owner.rel,
                            other_line,
                            other_label,
                            letter,
                        )
                    )
    return collisions


def scan(root: Path, scan_dirs: tuple[str, ...]) -> list[FamilyCollision]:
    sources: dict[str, str] = {}
    for rel_dir in scan_dirs:
        folder = root / rel_dir
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*.py")):
            text = path.read_text(encoding="utf-8", errors="replace")
            if "&" in text or "class " in text:
                sources[path.relative_to(root).as_posix()] = text
    return family_collisions(sources)
