"""Builders and a fake computer for QuillVille's core tests (imported by name)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.local import LocalEnvironment, UninstallEntry

#: A stand-in program: enough of a PE header for "is this a program?".
PROGRAM = b"MZ" + b"\0" * 62


def write_portable_zip(
    dest: Path, programs: tuple[str, ...] = ("QuillRadio/QuillRadio.exe",)
) -> Path:
    """A real (tiny) portable zip at *dest*: *programs*, plus a page that is not one."""
    import zipfile

    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w") as archive:
        for name in programs:
            archive.writestr(name, PROGRAM)
        archive.writestr("QuillRadio/docs/readme.txt", "not a program")
    return dest


def app_row(key: str = "radio", **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "key": key,
        "name": f"Quill {key.title()}",
        "summary": f"The {key} app.",
        "description": "",
        "tasks": [f"use {key}"],
        "category": "Listen",
        "order": 20,
        "lit": True,
        "asset_prefix": f"Quill-{key.title()}",
        "tag_key": key,
        "launcher_exe": f"Quill{key.title()}.exe",
        "launcher_aliases": [],
        "portable_dir": f"Quill{key.title()}",
        "uninstall_display_name": f"Quill {key.title()}",
        "ipc_slot": key,
        "user_guide_url": "https://community-access.github.io/quill/docs/x.html",
        "min_quillville": "1.0.0",
        "module": f"quill.apps.{key}",
        "supports_start_with_windows": False,
    }
    row.update(overrides)
    return row


def catalogue_payload(*rows: dict[str, Any], **header: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema": 1,
        "generated_at": "2026-12-09T00:00:00Z",
        "min_quillville": "1.0.0",
        "apps": [copy.deepcopy(row) for row in rows] or [app_row()],
        "news": [],
    }
    payload.update(header)
    return payload


def entry(**values: Any) -> AppEntry:
    from quill.core.quillville.catalog import parse_catalogue

    return parse_catalogue(catalogue_payload(app_row(**values) if values else app_row())).apps[0]


class FakeComputer:
    """A computer made of sets: files, folders, Uninstall entries, held slots."""

    def __init__(self, quillville_dir: Path | None = None) -> None:
        self.files: set[Path] = set()
        self.dirs: set[Path] = set()
        self.entries: list[UninstallEntry] = []
        self.registrations: set[str] = set()
        self.held_slots: dict[str, bool | None] = {}
        self.held_mutexes: dict[str, bool | None] = {}
        self.markers: dict[Path, str] = {}
        self.quillville_dir = quillville_dir
        self.frozen = True
        self.portable = False

    def add_file(self, path: Path) -> Path:
        self.files.add(path)
        self.dirs.add(path.parent)
        return path

    def env(self) -> LocalEnvironment:
        return LocalEnvironment(
            uninstall_entries=lambda: list(self.entries),
            runtime_registrations=lambda: frozenset(self.registrations),
            quillville_dir=self.quillville_dir,
            frozen=self.frozen,
            portable=self.portable,
            probe_slot=lambda slot: self.held_slots.get(slot, False),
            probe_mutex=lambda name: self.held_mutexes.get(name),
            is_file=lambda path: path in self.files,
            is_dir=lambda path: path in self.dirs,
            read_version_marker=lambda path: self.markers.get(path, ""),
        )
