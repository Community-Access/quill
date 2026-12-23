"""Check the Family: a plain-text report of every installed app, for support.

``quillville-hub.md`` section 10. Per installed app: whether its launcher is
present, its version, and whether it is registered with the shared runtime --
as readable lines that can be copied into an email to support. Nothing in it
is a secret: folders and versions only, never a setting's value.

Pure: the caller resolves the computer (:mod:`.local`) and passes it in.
wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.local import LocalInstall

__all__ = ["AppHealth", "app_health", "health_report"]

#: Apps that run on the shared QuillVille Runtime (everything but QUILL itself,
#: QUILL Scan and QUILL Capture, which carry their own Python).
_OWN_RUNTIME = frozenset({"quill", "quillscan", "capture"})


@dataclass(frozen=True, slots=True)
class AppHealth:
    """One installed app's check, and whether anything is wrong."""

    app_key: str
    name: str
    lines: tuple[str, ...]
    problems: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.problems


def app_health(app: AppEntry, local: LocalInstall) -> AppHealth:
    """The check for one app (installed or not)."""
    lines: list[str] = []
    problems: list[str] = []
    kinds = {
        "installed": "installed",
        "portable": "portable copy",
        "registered": "registered with the runtime, folder not found",
        "none": "not installed",
    }
    lines.append(f"How it is here: {kinds[local.kind]}")
    if local.folder is not None:
        lines.append(f"Folder: {local.folder}")
    lines.append(f"Version: {local.version or 'unknown'}")
    if local.kind in ("installed", "portable"):
        if local.launcher is not None:
            lines.append(f"Launcher: present ({local.launcher.name})")
        else:
            lines.append(f"Launcher: missing (looked for {', '.join(app.launcher_names)})")
            problems.append(f"{app.name}'s launcher is missing. Repair it.")
    elif local.kind == "registered":
        problems.append(f"{app.name} is registered but its folder was not found. Reinstall it.")
    if local.kind == "installed" and app.key not in _OWN_RUNTIME:
        if local.runtime_registered:
            lines.append("Shared runtime: registered")
        else:
            lines.append("Shared runtime: not registered")
            problems.append(
                f"{app.name} is not registered with the shared runtime. Open it once, or repair it."
            )
    elif app.key in _OWN_RUNTIME:
        lines.append("Shared runtime: not used (carries its own)")
    if local.uninstall is not None:
        lines.append(
            f"Installed for: {'this user' if local.uninstall.hive == 'HKCU' else 'everyone'}"
        )
    running = {True: "yes", False: "no", None: "cannot tell"}[local.running]
    lines.append(f"Running: {running}")
    return AppHealth(app.key, app.name, tuple(lines), tuple(problems))


def health_report(
    apps: Sequence[AppEntry],
    locals_by_key: Mapping[str, LocalInstall],
    *,
    quillville_version: str,
    generated_at: str = "",
    include_not_installed: bool = False,
) -> str:
    """The whole report, as text ready to copy (blank line between apps)."""
    checked: list[AppHealth] = []
    for app in apps:
        local = locals_by_key.get(app.key) or LocalInstall(app.key, "none")
        if local.kind == "none" and not include_not_installed:
            continue
        checked.append(app_health(app, local))
    header = [f"QuillVille {quillville_version}: Check the Family"]
    if generated_at:
        header.append(f"Checked: {generated_at}")
    problems = [problem for item in checked for problem in item.problems]
    if not checked:
        header.append("No QUILL apps are installed on this computer.")
    elif problems:
        count = len(problems)
        header.append(f"{count} {'problem' if count == 1 else 'problems'} found.")
    else:
        header.append(f"{len(checked)} apps checked; nothing is wrong.")
    blocks = ["\n".join(header)]
    for item in checked:
        blocks.append("\n".join([item.name, *(f"  {line}" for line in item.lines)]))
    if problems:
        blocks.append("\n".join(["What to do:", *(f"  {problem}" for problem in problems)]))
    return "\n\n".join(blocks) + "\n"
