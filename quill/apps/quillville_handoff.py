"""The installs QuillVille hands to Windows, and what it says when it comes back.

An app's installer can carry a newer shared runtime, and QuillVille runs in
that runtime: then the installer has to close QuillVille to finish
(:mod:`quill.core.quillville.install_handoff` has the whole story). It runs
outside QuillVille's job, so it does finish, and its watcher opens QuillVille
again. This mixin keeps a record of each installer while it runs, and at the
next start reads what became of it:

* a finished installer is said in the sentence the action would have said,
  after one that explains why QuillVille closed;
* an install that was still waiting its turn (the welcome's Finish installs
  every checked app, one after another) is started again.

Every other install never needs any of this: QuillVille stays open, reports
the result itself and clears the record.
"""

from __future__ import annotations

import dataclasses
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import wx

__all__ = ["QuillVilleHandoffMixin"]

#: Said before the results, when QuillVille was closed by an installer.
_REOPENED = "QuillVille reopened: the installer updated the shared runtime QuillVille runs on."


class QuillVilleHandoffMixin:
    """Records of installers in flight. Mixed into ``QuillVilleFrame``."""

    def _recording_env(self, action: str, releases: Iterable[tuple[Any, Any]]) -> Any:
        """The action environment, with each known installer recorded while it runs.

        *releases* are ``(AppEntry, AppRelease)`` pairs; an installer whose file
        is one of theirs is recorded under its app.
        """
        from quill.core.quillville.install_handoff import (
            InstallRecord,
            clear_record,
            write_record,
        )

        base = self._services.action_env  # type: ignore[attr-defined]
        known = {release.asset_name: (app, release) for app, release in releases}
        run = base.run_installer

        def recorded(path: Path, how: Any) -> int | None:
            hit = known.get(path.name)
            if hit is None:
                return run(path, how)
            app, release = hit
            record = InstallRecord(
                app.key, app.name, release.version, action, path.name, time.time()
            )
            write_record(base.download_dir, record)
            try:
                return run(path, how)
            finally:
                clear_record(base.download_dir, app.key)

        return dataclasses.replace(base, run_installer=recorded)

    def _report_handed_off_installs(self) -> None:
        """At start (and when brought forward): what the last QuillVille's installers did."""
        if self._safe_mode:  # type: ignore[attr-defined]
            return
        from quill.core.quillville.install_handoff import outcome_sentence, read_outcomes

        outcomes = read_outcomes(self._services.action_env.download_dir)  # type: ignore[attr-defined]
        finished = [outcome for outcome in outcomes if outcome.code is not None]
        waiting = [
            outcome.record.key
            for outcome in outcomes
            if outcome.code is None and outcome.record.action == "install"
        ]
        if finished:
            folder = self._services.action_env.download_dir  # type: ignore[attr-defined]
            sentence = " ".join([_REOPENED, *(outcome_sentence(o, folder) for o in finished)])
            wx.CallLater(1500, self._say_once, sentence)  # type: ignore[attr-defined]
        if waiting:
            pending = self._pending_installs  # type: ignore[attr-defined]
            pending.extend(key for key in waiting if key not in pending)
            self.run_pending_installs()  # type: ignore[attr-defined]
