"""What a PyInstaller build of quill must still ship as loose ``.py`` files.

Imported by the specs that freeze quill (``standalone/runtime/quillville-runtime.spec``
and ``standalone/cast/quill-cast.spec``). Both collect quill with
``include_py_files=False`` (2026-12-28): collect_all's default copies every
module's ``.py`` into ``_internal`` as DATA as well as compiling it into the PYZ,
and the frozen importer only ever loads the PYZ copy, so the loose copies ran
nothing and were most of every install's files. What is still read or run BY
PATH is added back from here, so the two builds cannot disagree about it.
"""

from __future__ import annotations

import os

#: Run as a script by path (quill.core.read_aloud starts the DECtalk worker).
BY_PATH = (os.path.join("core", "speech", "dectalk_say.py"),)


def loose_quill_sources(
    checkout_root: str, skip_dirs: tuple[str, ...] = ()
) -> list[tuple[str, str]]:
    """``(source, dest folder)`` for every quill ``.py`` that must stay loose.

    The bundled Quillins (their folders are not packages: the Quillin host loads
    each main by file location), anything else that is not importable, and
    :data:`BY_PATH`. Everything importable is served from the PYZ.
    """
    root = os.path.join(checkout_root, "quill")
    top = os.path.normcase(os.path.dirname(root))
    by_path = {os.path.normpath(rel) for rel in BY_PATH}
    found: list[tuple[str, str]] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip_dirs and d != "build"]
        rel_dir = os.path.relpath(current, root)
        for name in files:
            if not name.endswith(".py"):
                continue
            rel = os.path.normpath(os.path.join(rel_dir, name))
            importable = name[:-3].isidentifier()
            folder = current
            while importable and os.path.normcase(folder) != top:
                if not os.path.isfile(os.path.join(folder, "__init__.py")):
                    importable = False
                elif not os.path.basename(folder).isidentifier():
                    importable = False
                folder = os.path.dirname(folder)
            if rel in by_path or not importable:
                dest = os.path.normpath(os.path.join("quill", os.path.dirname(rel)))
                found.append((os.path.join(current, name), dest))
    return found
