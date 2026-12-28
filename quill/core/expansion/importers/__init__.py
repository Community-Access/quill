"""Bring a library from another expander into Inkwell.

Each importer reads one program's export and returns an
:class:`~.model.ImportReport`: entries written in Inkwell's own template
syntax, and every entry it left out with a plain-language reason. Importers
read data and nothing else -- they never run code from the file, never follow
a reference to another file or address, and refuse a file that is too large
or holds too many entries (:data:`~.model.MAX_FILE_BYTES`,
:data:`~.model.MAX_ENTRIES`).

:mod:`.plan` previews an import against the library, applies it into a named
group and undoes it in one step; :mod:`.registry` lists the importers for a
menu and picks the right one for a file.

Pure and wx-free; nothing here touches the network.
"""

from __future__ import annotations

from quill.core.expansion.importers.autocorrect import (
    AutoCorrectItem,
    AutoCorrectSource,
    AutoCorrectUnavailableError,
    import_autocorrect,
)
from quill.core.expansion.importers.model import (
    MAX_ENTRIES,
    MAX_EXPANSION_CHARS,
    MAX_FILE_BYTES,
    ImportedEntry,
    ImportRefusedError,
    ImportReport,
    SkipKind,
    SkippedItem,
)
from quill.core.expansion.importers.plan import (
    ApplyResult,
    Conflict,
    ConflictPolicy,
    ImportPlan,
    ImportRecord,
    apply_plan,
    changed_since_import,
    plan_import,
    undo_import,
)
from quill.core.expansion.importers.registry import (
    IMPORTERS,
    ImporterInfo,
    detect,
    import_bytes,
    import_file,
    importer,
    menu_entries,
)

__all__ = [
    "IMPORTERS",
    "MAX_ENTRIES",
    "MAX_EXPANSION_CHARS",
    "MAX_FILE_BYTES",
    "ApplyResult",
    "AutoCorrectItem",
    "AutoCorrectSource",
    "AutoCorrectUnavailableError",
    "Conflict",
    "ConflictPolicy",
    "ImportPlan",
    "ImportRecord",
    "ImportRefusedError",
    "ImportReport",
    "ImportedEntry",
    "ImporterInfo",
    "SkipKind",
    "SkippedItem",
    "apply_plan",
    "changed_since_import",
    "detect",
    "import_autocorrect",
    "import_bytes",
    "import_file",
    "importer",
    "menu_entries",
    "plan_import",
    "undo_import",
]
