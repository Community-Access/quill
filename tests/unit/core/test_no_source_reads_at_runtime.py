"""No shipped code may need a quill module's ``.py`` source on disk (GATE-NOSRC).

Neither shipped layout has it any more (2026-12-28). The installed runtime
loads every module from its PYZ archive and no longer carries the 6,547 loose
copies; the portable loads them from ``_quillpack.zip``. Both keep ``__file__``
naming the loose path, so a data read beside a module still works -- what
breaks is code that treats a module's *source file* as a file: globbing a
package for ``*.py``, reading ``something.py`` beside itself, running one by
path, ``inspect.getsource``. That code passes every test run from a checkout
and fails only for the listener.

This gate scans every runtime package for those shapes. A site that genuinely
needs one either has a fallback for an installed build or names a file both
layouts keep loose on purpose (``scripts/pack_portable_site.py`` KEEP_LOOSE and
``_loose_quill_sources`` in the runtime spec, held equal by
test_site_pack.py); each is listed below with its reason. The list may only
shrink.
"""

from __future__ import annotations

import ast
from pathlib import Path

_QUILL = Path(__file__).resolve().parents[3] / "quill"

#: Folders that never run in a shipped app (CI gates, developer tools) or that
#: are themselves loaded by path and ship loose (bundled Quillins).
_OUT_OF_SCOPE = ("tools", "devtools", "quillins_bundled")

#: path under quill/ -> why its source read is safe in both layouts.
ALLOWED: dict[str, str] = {
    "core/family_chords.py": (
        "scan_menu_chords walks the source for the gate and the snapshot tool; "
        "an installed build reads snapshot_chords instead"
    ),
    "core/quillville/builtin.py": (
        "reads apps/quillville.py only when release_catalog cannot answer, and "
        "returns FALLBACK_QUILLVILLE_VERSION when the file is not there"
    ),
    "core/read_aloud.py": "speech/dectalk_say.py is run by path and ships loose (KEEP_LOOSE)",
    "core/speech/yt_dlp_update.py": (
        "reads version.py of an engine-pack yt-dlp (a loose pip install); the "
        "bundled copy answers from its dist-info first"
    ),
    "core/quillins/host_worker.py": "loads a Quillin main by path; Quillins ship loose",
    "apps/beacon/scheme_register.py": "the source-checkout branch; frozen builds return earlier",
    "ui/table_studio_native.py": "loads a native .pyd by path, never a .py",
    "core/verbosity/preview.py": "'engine.py' is sample text in a preview scenario",
    "core/updater/feed_publish.py": "names of release scripts recorded in feed history",
    "core/release_catalog.py": (
        "version_parts reads the source constants only when the files are there "
        "(a checkout) and otherwise imports the version module"
    ),
    "core/editor_numbered_rows.py": "module paths used as labels for the family key scan",
}


def _hits(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value
            # A path or a glob naming a .py file; a bare ".py" is a file-type
            # table entry, not a read.
            if value.endswith(".py") and value != ".py" and " " not in value and len(value) < 120:
                found.append(f"line {node.lineno}: {value!r}")
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name in {"getsource", "getsourcefile", "getsourcelines", "run_path"}:
                found.append(f"line {node.lineno}: {name}()")
            if name == "spec_from_file_location":
                found.append(f"line {node.lineno}: spec_from_file_location()")
    return found


def _scan() -> dict[str, list[str]]:
    results: dict[str, list[str]] = {}
    for path in sorted(_QUILL.rglob("*.py")):
        rel = path.relative_to(_QUILL).as_posix()
        if rel.split("/")[0] in _OUT_OF_SCOPE or "__pycache__" in rel:
            continue
        hits = _hits(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        if hits:
            results[rel] = hits
    return results


def test_no_new_code_needs_a_modules_source_on_disk() -> None:
    found = _scan()
    new = {rel: hits for rel, hits in found.items() if rel not in ALLOWED}
    assert not new, (
        "Code that needs a module's .py source on disk, which neither the installed "
        "runtime nor the packed portable ships:\n"
        + "\n".join(f"  quill/{rel}: {', '.join(hits)}" for rel, hits in new.items())
        + "\nRead data next to the module instead, or keep the file loose in both "
        "layouts and allow it here with the reason."
    )


def test_the_allowlist_only_shrinks() -> None:
    found = _scan()
    gone = sorted(rel for rel in ALLOWED if rel not in found)
    assert not gone, f"No longer reads source; remove from ALLOWED: {gone}"
