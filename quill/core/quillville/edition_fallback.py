"""When the portable edition cannot be had, offer the installer -- and ask first.

qv2.md, "No fallback": a person on the portable edition pressed Install, the
portable zip of Perspective Meetings was refused ("the download could not be
verified"), and QuillVille stopped there, although the app's installer was
signed and would have installed. Now, for a **fresh install** whose edition is
portable, when the portable download was refused or is not published and the
same app has an installer, QuillVille asks one plain question
(:func:`refused_question`, :func:`missing_question`). The person chooses; No
leaves everything as it was. Nothing else is ever run without that Yes, and
the installer is checked exactly like any other download before it runs.

An installed copy is never switched from portable to installer here: its
update keeps its own edition.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.fetch import AppRelease, app_releases, latest_release
from quill.core.quillville.install_trust import not_verified_sentence
from quill.core.quillville.local import LocalEnvironment, LocalInstall

__all__ = ["installer_instead", "missing_question", "refused_question", "was_refused"]


def installer_instead(
    app: AppEntry,
    apps: Sequence[AppEntry],
    payload: object,
    local: LocalInstall,
    local_env: LocalEnvironment,
    *,
    include_prereleases: bool = False,
) -> AppRelease | None:
    """The installer to offer in place of *app*'s portable edition, or None.

    None unless *app* is not installed yet and would take the portable edition
    (:func:`quill.core.quillville.actions.release_edition_portable`).
    """
    from quill.core.quillville.actions import release_edition_portable

    if local.installed or not release_edition_portable(local, local_env):
        return None
    installers = app_releases(app, apps, payload, portable=False)
    return latest_release(installers, include_prereleases=include_prereleases)


def was_refused(name: str, message: str) -> bool:
    """True when an install's *message* is the signature refusal for *name*."""
    return message.startswith(not_verified_sentence(name, "installed"))


def refused_question(name: str) -> str:
    """The question asked after the portable download was refused."""
    return (
        f"The portable edition of {name} could not be verified, so nothing was changed; "
        f"install {name} with its installer instead?"
    )


def missing_question(name: str) -> str:
    """The question asked when no portable edition of *name* is published."""
    return f"{name} has no portable edition to download; install it with its installer instead?"
