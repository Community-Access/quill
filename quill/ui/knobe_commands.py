"""The KNOBE rows of QUILL's File menu, declared as first-party commands (#4155).

Called from the power-tools manifest (``main_frame_power_tools_menu``).
Document Provenance is in the File menu's ``file_ops`` group; the authoring pair
is the ``file_export`` group, at the end of File > Export, because the File menu
itself has no free letter left (two more rows there cost Print Studio, Header
and Footer and Documents in My Scribe Account their Alt letters).
Handlers resolve by convention (``power.export_knobe`` -> ``export_knobe`` on
``main_frame_knobe.KnobeProvenanceMixin``).

* **Document Provenance** -- reading, in both editors.
* **Export as KNOBE** and **Save as KNOBE Adaptation** -- authoring, QUILL only
  in the first release, as the issue plans it. QUILL Lite may follow; it may
  never lead.

No chord: each is an occasional, deliberate act (rule 9); the reason is in the
family gate. In File > Export they are KNOBE File (K) and KNOBE Adaptation
(A), both free there.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["add_knobe_commands"]


def add_knobe_commands(add: Callable[..., Any]) -> None:
    """Declare the three rows through the manifest's ``add_command``."""
    add(
        id="power.document_provenance",
        title="Document Provenance",
        top_level="File",
        group="file_ops",
        label="Docu&ment Provenance...",
        separator_before=True,
    )
    add(
        id="power.export_knobe",
        title="Export as KNOBE",
        top_level="File",
        group="file_export",
        label="&KNOBE File...",
        separator_before=True,
    )
    add(
        id="power.save_knobe_adaptation",
        title="Save as KNOBE Adaptation",
        top_level="File",
        group="file_export",
        label="KNOBE &Adaptation...",
        separator_before=False,
    )
