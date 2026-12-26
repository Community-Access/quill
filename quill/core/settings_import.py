"""Importing a portable settings file onto the settings this machine already has.

A portable ``.qsf`` is somebody's preferences, possibly from another computer.
Two things follow, both from #4704:

- **Row 15.** The import must not reset what the file does not carry. Before,
  the imported object replaced the running one whole, so every machine-local
  setting and every setting added since the file was written went back to its
  default. :func:`import_onto_current` keeps this machine's values for those.
- **Row 16.** A file must never choose which program this machine runs. The
  Read Aloud engine paths are machine-local (:data:`PROGRAM_PATH_SETTINGS`,
  folded into ``settings_registry.LOCAL_SETTINGS``), so they are neither
  exported nor imported; a shared file pointing DECtalk, eSpeak or Piper at a
  program of its choosing is ignored.

No ``wx``; strict-typed.
"""

from __future__ import annotations

from dataclasses import fields, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.settings import Settings
    from quill.core.settings_portable import PortabilityReport

__all__ = ["AGENT_MACHINE_SETTINGS", "PROGRAM_PATH_SETTINGS", "import_onto_current"]

#: Installed voice IDs and the current machine's onboarding decision never travel.
AGENT_MACHINE_SETTINGS = frozenset({"agent_local_voice_choices", "agent_first_run_seen"})

#: Settings naming a program QUILL starts. Trusted only when set on this machine.
PROGRAM_PATH_SETTINGS: frozenset[str] = frozenset({
    "read_aloud_dectalk_executable",
    "read_aloud_espeak_executable",
    "read_aloud_piper_executable",
})


def import_onto_current(raw: object, current: Settings) -> tuple[Settings, PortabilityReport]:
    """Read portable *raw* onto *current*, keeping what the file does not carry.

    A file for another app (``report.foreign_app``) changes nothing at all.
    """
    from quill.core.settings_registry import (
        LOCAL_SETTINGS,
        import_portable_settings_with_report,
    )

    imported, report = import_portable_settings_with_report(raw)
    if report.foreign_app or not report.carried:
        return current, report
    names = {spec.name for spec in fields(current)}
    keep = (LOCAL_SETTINGS | frozenset(report.added_since)) & names
    merged = replace(imported, **{name: getattr(current, name) for name in keep})
    return merged, replace(report, kept_current=True)
