"""Access-key uniqueness gate (GATE-14): one letter, one control, per window.

EdSharp's ``checkAccessKeysUnique`` imported (2026-08-27): within one window,
every ampersand mnemonic must be claimed by at most one control. Two controls
sharing a letter means Alt+letter reaches one of them unreliably -- on
Windows a duplicated mnemonic cycles focus instead of pressing, so the
button the user expected to fire silently does not -- and nothing announces
the loss. The first sweep found 128 collisions across 76 windows
('&Cancel' beside '&Clear Finished', '&Save' beside '&Secret:'), every one
invisible until a keyboard user pays for it.

Scoping, and why it is shaped this way:

* A ``wx.Dialog`` / ``wx.Frame`` subclass is treated as **one window**, all
  methods together -- the overwhelming convention is one class, one window,
  and builder helpers split across methods still target the same window.
* Any other class (a mixin, ``MainFrame``) is scoped **per method** -- such
  classes build many windows, one per method, and class-wide grouping would
  invent collisions between controls that never share a screen.
* Labels are read from ``label="..."`` keywords and the positional label
  argument of ``Button``, ``ToggleButton``, ``CheckBox``, ``RadioButton``
  and ``StaticText`` constructions, **including** a label wrapped in a
  translation call -- ``label=_("&Save")`` and ``label=str(_("&Save"))``
  count exactly as ``label="&Save"`` does. ``&&`` is a literal ampersand,
  not a mnemonic. Dynamic labels are invisible here, as everywhere
  source-level.

  The translation unwrap arrived on 2026-09-21 and it was not a refinement:
  without it a module that translates its labels was invisible control by
  control, so whole windows reported clean while carrying duplicates. Nine
  collisions surfaced the moment it landed, five of them in one window.

* Common label-first builders and second-argument button helpers count,
  including standalone dialogs with nested field builders.

* **Label tables and helpers** count too, since 2026-12-23. A label read
  from a literal tuple or list the window loops over --
  ``for label, handler, help in (("&Retry failed staging", ...), ...):
  wx.Button(self, label=label)``, tuple unpacking, ``enumerate``, a
  comprehension, or a module / class constant assigned once -- is attributed
  to the loop's control, line by line. So is a label handed to a **helper**
  defined in the same file (``self._tag_field(grid, _("&Genre:"), ...)``):
  the scan learns which parameter of each function reaches a control's label
  (to a fixed point, so helper-calls-helper works), keyed by the class that
  defines it, because one module often has several ``_row`` methods with
  different signatures. The blind spot was not hypothetical: Scan's watch
  folder dialog built three buttons from a table, all three claimed Alt+R,
  and this gate said every window was clean. Closing it found eighteen more.
  Still invisible: labels computed at run time, and helpers imported from
  another module that are not listed in ``_IMPORTED_HELPERS``.

* Also invisible: a **wizard page and the wizard's own chrome** share one
  top-level window, so a page control and the ``&Next >`` button really do
  compete, while the gate scopes them to different classes. That is not
  theoretical -- the Audio Studio's Voices page claimed ``N`` for "Remove
  language", Alt+N cycled instead of pressing Next, and the wizard could not
  be advanced past step 3 from the keyboard at all. It is why that label is
  now ``R&emove language`` and ``&Engine:`` is ``Eng&ine:``. Both pages_documents.py
  and chapter_workbench.py sit exactly on their GATE-11 budgets, so neither
  could carry the comment; this is where it lives.

* A window whose controls are added by **mixins in other modules** is joined
  to them by ``quill.tools.access_key_families`` (2026-12-25), which this
  gate runs as its second pass. Until then the AI task window, a frame and
  about ten mixins, was read one module at a time: two lanes each added a
  control from a different mixin, Alt+K and Alt+N were each claimed twice,
  and this gate said every window was clean.

The EdSharp companion rule is worth honouring while fixing: **OK, Cancel and
Close need no access key at all** -- Enter and Escape already serve them
(the dialog contract binds both), and every letter they give up resolves a
collision somewhere else in the window.

And when a window genuinely runs out, the loser gets **no** mnemonic rather
than a duplicate: a duplicate advertises a key that cycles instead of pressing
and nothing announces the loss, while silence is merely silent and Tab still
arrives. Two controls are in that state today -- the AI task window's
**Turn Status** (``agent_window_narration.py``; T, U, R, N, S and A all have
a better claim there, and Alt+Shift+8 presses it) and
``chapter_workbench.py``'s **Split at playhead**, in a window with
twenty-two mnemonic-bearing controls where every letter of that label is
claimed by a better claim (S by Save, P by Publish, A by Save As, L by
"Propose AI titles", H by the chapter list, and D/E/T by the controls that
moved to resolve their own collisions). Its label carries a one-line comment
pointing here; the file sits exactly on its GATE-11 budget, which is why the
reasoning lives in this docstring instead of at the site.

Run directly::

    python -m quill.tools.check_access_keys

or via pytest (``tests/unit/tools/test_access_keys.py``). Exit code is
non-zero when any collision is found.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

from quill.tools import access_key_families
from quill.tools.access_key_labels import (  # noqa: F401 - mnemonic_of, _label_of re-exported
    _index,
    _label_of,
    _labeled_constructions,
    _learn_helpers,
    mnemonic_of,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]

_SCAN_DIRS = ("quill/ui", "quill/apps", "quill/devtools")

#: Reviewed exceptions: ``"<path>::<scope>"`` -> reason. A scope is
#: ``ClassName`` for window classes and ``ClassName.method`` for builder
#: methods. Use only when two same-letter controls genuinely never share a
#: window and the scoping above cannot see it.
_ALLOWLIST: dict[str, str] = {}


@dataclass(frozen=True)
class Collision:
    path: str
    scope: str
    line: int
    label: str
    other_label: str
    other_line: int
    letter: str

    def __str__(self) -> str:
        return (
            f"{self.path}::{self.scope}:{self.line}: {self.label!r} and "
            f"{self.other_label!r} (line {self.other_line}) both claim "
            f"Alt+{self.letter}"
        )


def _is_window_class(cls: ast.ClassDef) -> bool:
    """True when *cls* subclasses a Dialog/Frame (one class, one window)."""
    for base in cls.bases:
        name = base.attr if isinstance(base, ast.Attribute) else getattr(base, "id", "")
        if isinstance(name, str) and ("Dialog" in name or "Frame" in name):
            return True
    return False


def _collisions_in_scope(
    rel: str, scope_name: str, sites: list[tuple[int, str, str]]
) -> list[Collision]:
    first_claim: dict[str, tuple[int, str]] = {}
    collisions: list[Collision] = []
    for line, label, letter in sites:
        if letter in first_claim:
            other_line, other_label = first_claim[letter]
            if other_label != label:  # identical repeated labels: one control, re-created
                collisions.append(
                    Collision(rel, scope_name, line, label, other_label, other_line, letter)
                )
        else:
            first_claim[letter] = (line, label)
    return collisions


def check_source(source: str, rel: str = "<source>") -> list[Collision]:
    """Collisions in one module's *source* (the unit the tests drive)."""
    if "&" not in source:  # no string in it can plant a mnemonic
        return []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    index = _index(tree)
    helpers = _learn_helpers(index.functions)
    tables = index.tables

    def sites(scope: ast.AST, owner: str = "") -> list[tuple[int, str, str]]:
        return _labeled_constructions(scope, helpers, tables, owner)

    collisions: list[Collision] = []
    for builder in tree.body:
        if (
            isinstance(builder, ast.FunctionDef)
            and any(
                isinstance(node, ast.Call)
                and getattr(node.func, "id", "")
                in {"_add_field", "_add_detail_field", "labelled", "label", "_add"}
                for node in ast.walk(builder)
            )
            and any(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "Dialog"
                for node in ast.walk(builder)
            )
        ):
            collisions.extend(_collisions_in_scope(rel, builder.name, sites(builder)))
    for cls in ast.walk(tree):
        if not isinstance(cls, ast.ClassDef):
            continue
        if _is_window_class(cls):
            scope_name = cls.name
            if f"{rel}::{scope_name}" in _ALLOWLIST:
                continue
            collisions.extend(_collisions_in_scope(rel, scope_name, sites(cls, cls.name)))
        else:
            for method in cls.body:
                if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                scope_name = f"{cls.name}.{method.name}"
                if f"{rel}::{scope_name}" in _ALLOWLIST:
                    continue
                collisions.extend(_collisions_in_scope(rel, scope_name, sites(method, cls.name)))
    return collisions


def _check_file(path: Path) -> list[Collision]:
    rel = path.relative_to(_REPO_ROOT).as_posix()
    return check_source(path.read_text(encoding="utf-8", errors="replace"), rel)


def scan() -> list[Collision]:
    collisions: list[Collision] = []
    for rel_dir in _SCAN_DIRS:
        root = _REPO_ROOT / rel_dir
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.py")):
            collisions.extend(_check_file(path))
    return collisions


def scan_families() -> list[access_key_families.FamilyCollision]:
    """The second pass: one window built by a class and its mixins, across modules."""
    return access_key_families.scan(_REPO_ROOT, _SCAN_DIRS)


def main() -> int:
    collisions: list[object] = [*scan(), *scan_families()]
    if collisions:
        print("Access-key gate (GATE-14) collisions:")
        for collision in collisions:
            print(f"  {collision}")
        print(
            f"\n{len(collisions)} collision(s). Give each control in a window "
            "its own Alt letter; OK, Cancel and Close need none at all "
            "(Enter and Escape already serve them)."
        )
        return 1
    print("GATE-14: every window's access keys are unique.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
