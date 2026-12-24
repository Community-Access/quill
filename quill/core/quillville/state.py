"""One state and one sentence for each row of the app list.

``quillville-hub.md`` section 5: each row resolves to exactly one of *Not
installed*, *Installed*, *Update available*, *Running*, *Working* or *Needs a
newer QuillVille*, plus the sentence the Status column shows. Pure: the
caller has already read the computer (:mod:`.local`) and the releases
(:mod:`.fetch`); nothing here looks at either.

Precedence, highest first:

1. **Working** -- an install, update, repair or uninstall of this app is in
   progress (the caller knows; it started it).
2. **Needs a newer QuillVille** -- not installed, and its ``min_quillville``
   is newer than this QuillVille: listed, but the action says "Update
   QuillVille to install this app" rather than offering a broken button.
3. **Running** -- its single-instance guard is held. An update, if any, is
   still said in the sentence and flagged in :attr:`AppStatus.update_available`.
4. **Update available** -- installed, and the newest release is newer.
5. **Installed**.
6. **Not installed**.

"Nothing it shows is a guess" (section 2): a version that could not be
checked is said to be unchecked, and an app whose running state cannot be
read is not called running.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.fetch import AppRelease
from quill.core.quillville.local import LocalInstall

__all__ = [
    "AppState",
    "AppStatus",
    "PrimaryAction",
    "resolve_state",
]


class AppState(StrEnum):
    """The one state a row is in."""

    NOT_INSTALLED = "not_installed"
    INSTALLED = "installed"
    UPDATE_AVAILABLE = "update_available"
    RUNNING = "running"
    WORKING = "working"
    NEEDS_NEWER_QUILLVILLE = "needs_newer_quillville"

    @property
    def label(self) -> str:
        """What the Status column calls it, alone."""
        return _LABELS[self]


_LABELS: dict[AppState, str] = {
    AppState.NOT_INSTALLED: "Not installed",
    AppState.INSTALLED: "Installed",
    AppState.UPDATE_AVAILABLE: "Update available",
    AppState.RUNNING: "Running",
    AppState.WORKING: "Working",
    AppState.NEEDS_NEWER_QUILLVILLE: "Needs a newer QuillVille",
}

#: The button the row's state calls for (section 8: Open, Install or Update).
PrimaryAction = Literal["open", "install", "update", "update_quillville", "none"]


@dataclass(frozen=True, slots=True)
class AppStatus:
    """A row's state, its sentence, and what can be done with it."""

    app_key: str
    state: AppState
    #: One sentence for the Status column and the description pane.
    status: str
    installed_version: str = ""
    #: The newest release offered to this edition; "" when unknown or none.
    available_version: str = ""
    update_available: bool = False
    #: True / False when read; None when the app's guard cannot be read.
    running: bool | None = None
    primary_action: PrimaryAction = "none"
    can_open: bool = False
    can_install: bool = False
    can_update: bool = False
    can_repair: bool = False
    can_uninstall: bool = False


def resolve_state(
    app: AppEntry,
    local: LocalInstall,
    latest: AppRelease | None,
    *,
    needs_newer_quillville: bool = False,
    releases_checked: bool = True,
    working: str = "",
    source_mode: bool = False,
) -> AppStatus:
    """The row for *app* (pure).

    * *latest* -- the newest release for this edition (:func:`.fetch.latest_release`).
    * *needs_newer_quillville* -- :func:`.catalog.needs_newer_quillville`.
    * *releases_checked* -- False when the releases listing could not be read:
      then nothing is said to be up to date.
    * *working* -- a short gerund for an action in progress ("installing"),
      "" when none.
    * *source_mode* -- QuillVille runs from a source checkout, where every
      app opens with ``python -m``.
    """
    installed = local.installed
    version = local.version
    available = latest.version if latest is not None else ""
    from quill.core.versioning import is_newer

    newer = bool(installed and available and (not version or is_newer(version, available)))
    can_open = local.launcher is not None or (source_mode and bool(app.module))
    can_update = newer and not needs_newer_quillville
    # Before the releases are read, Install is still offered: it reads them first
    # (QuillVille 1.0.0+1 dimmed it until F5, after a restart inside the interval).
    can_install = (
        not installed
        and not needs_newer_quillville
        and (latest is not None or not releases_checked)
    )
    can_uninstall = local.kind in ("installed", "portable")
    can_repair = local.kind == "installed" and latest is not None and not needs_newer_quillville

    def make(state: AppState, sentence: str, action: PrimaryAction) -> AppStatus:
        return AppStatus(
            app.key,
            state,
            sentence,
            installed_version=version,
            available_version=available,
            update_available=newer,
            running=local.running,
            primary_action=action,
            can_open=can_open,
            can_install=can_install,
            can_update=can_update,
            can_repair=can_repair,
            can_uninstall=can_uninstall,
        )

    if working:
        return make(AppState.WORKING, f"Working: {working}.", "none")

    if not installed and needs_newer_quillville:
        return make(
            AppState.NEEDS_NEWER_QUILLVILLE,
            "Needs a newer QuillVille. Update QuillVille to install this app.",
            "update_quillville",
        )

    version_text = f", version {version}" if version else ""
    update_text = ""
    if newer:
        update_text = (
            f" Version {available} is available; update QuillVille to install it."
            if needs_newer_quillville
            else f" Version {available} is available."
        )

    if local.running is True:
        return make(
            AppState.RUNNING,
            f"Running{version_text}.{update_text}",
            "open" if can_open else "none",
        )

    if not installed:
        if latest is not None:
            sentence = f"Not installed. Version {available} is available."
            action: PrimaryAction = "install"
        elif not releases_checked:
            sentence = "Not installed. Install checks for its newest version first."
            action = "open" if can_open else "install"
        else:
            sentence = "Not installed. No download is published for this edition yet."
            action = "open" if can_open else "none"
        return make(AppState.NOT_INSTALLED, sentence, action)

    if newer and not needs_newer_quillville:
        from_text = f"{version} to {available}" if version else f"version {available}"
        return make(AppState.UPDATE_AVAILABLE, f"Update available: {from_text}.", "update")

    if local.kind == "registered":
        sentence = (
            f"Installed{version_text}, but its program could not be found. Try Repair or reinstall."
        )
    elif newer:
        sentence = f"Installed{version_text}.{update_text}"
    elif not releases_checked:
        sentence = f"Installed{version_text}. Could not check for updates."
    elif latest is None:
        sentence = f"Installed{version_text}."
    else:
        sentence = f"Installed{version_text}, up to date."
    if local.launcher is None and local.kind != "registered" and not source_mode:
        sentence += " Its program was not found in its folder."
    return make(AppState.INSTALLED, sentence, "open" if can_open else "none")
