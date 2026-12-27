"""Task-owned explicit file context and project run preferences.

Only the existing Send path may transmit a reviewed attachment payload.
Pins are local draft preferences, not permission. Settings are never commands.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from typing import Any

import wx

from quill.core.ai.project import Project, ProjectError
from quill.core.ai.project_context import ProjectFileIndex, build_project_file_index
from quill.core.ai.project_context_draft import PreparedProjectContext, ProjectContextDraft
from quill.core.ai.project_run_choices import ProjectRunChoice, detect_project_commands
from quill.core.ai.project_run_settings import ProjectRunSettingsStore
from quill.ui.agent_context_controls import (
    AgentContextControls,
    pick_project_file,
    review_prepared_context,
)
from quill.ui.context_preview_dialog import confirm_context_share
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.dpi import dip
from quill.ui.project_run_settings_dialog import edit_project_run_settings


class ProjectTaskContextOwner:
    def __init__(
        self,
        window: Any,
        project: Project,
        current: Callable[[], Project | None],
        data_dir: Path,
    ) -> None:
        self.window = window
        self.project = project
        self.current = current
        self.draft = ProjectContextDraft(project)
        self.store = ProjectRunSettingsStore(data_dir, project)
        self._announce = window._hooks.announce
        self._loading = False
        parent = window.instruction.GetParent()
        self.controls = AgentContextControls(parent, self.draft, request_file=self.request_file)
        sizer = parent.GetSizer()
        sizer.Insert(sizer.GetItemCount() - 1, self.controls, 0, wx.EXPAND | wx.ALL, dip(parent, 4))
        button = wx.Button(self.controls, label="Project test and build commands...")
        button.SetHelpText(
            "Review or save this project's test and build command preferences. Nothing runs."
        )
        button.Bind(wx.EVT_BUTTON, lambda _event: self.run_settings())
        self.controls.actions.Add(button, 0, wx.LEFT, dip(self.controls, 4))
        parent.Layout()

    def _valid(self) -> bool:
        current = self.current()
        return bool(self.window and current is not None and current.key == self.project.key)

    def _worker(self, work: Callable[[], Any], receive: Callable[[Any], None]) -> None:
        if self._loading or not self._valid():
            return
        self._loading = True

        def done(result: Any = None, *, failed: bool = False) -> None:
            self._loading = False
            if not self._valid():
                return
            if failed:
                self._announce("Could not read the project choices. Nothing was sent.")
            else:
                receive(result)

        def run() -> None:
            try:
                result = work()
            except (ProjectError, OSError, ValueError, RuntimeError):
                wx.CallAfter(done, failed=True)
            else:
                wx.CallAfter(done, result)

        try:
            Thread(target=run, name="project-context-choices", daemon=True).start()
        except RuntimeError:
            done(failed=True)

    def request_file(self) -> None:
        self._worker(lambda: build_project_file_index(self.project), self._choose_file)

    def _choose_file(self, index: ProjectFileIndex) -> None:
        if not self.window.IsActive():
            self._announce("Project file choices are ready. Choose Add file again when ready.")
            return
        relative = pick_project_file(self.window, index)
        if relative is None or not self._valid():
            return
        try:
            self.draft.add_file(self.project, relative)
        except (ProjectError, OSError, ValueError, RuntimeError) as error:
            self._announce(str(error))
            return
        self.controls.refresh()

    def run_settings(self) -> None:
        self._worker(lambda: detect_project_commands(self.project), self._edit_settings)

    def _edit_settings(self, choices: tuple[ProjectRunChoice, ...]) -> None:
        if self.window.IsActive():
            edit_project_run_settings(self.window, self.store, choices, announce=self._announce)

    def review(self, raw: str) -> PreparedProjectContext | None:
        if not self._valid() or self.window._running or self.window._plan_review_waiting():
            self._announce(
                "Finish this turn or plan review before sharing attached context. "
                "Your draft is kept."
            )
            return None
        try:
            prepared = self.draft.prepare(self.project)
        except (ProjectError, OSError, ValueError, RuntimeError) as error:
            self._announce(str(error))
            return None
        controller = SimpleNamespace(frame=self.window, _show_modal_dialog=show_modal_dialog)
        reviewed = review_prepared_context(
            self.draft,
            self.project,
            prepared,
            lambda preview: confirm_context_share(controller, preview),
        )
        if (
            reviewed is None
            or not self._valid()
            or self.window._running
            or self.window._plan_review_waiting()
            or self.window.instruction.GetValue() != raw
        ):
            return None
        return reviewed

    def submitted(self, prepared: PreparedProjectContext) -> None:
        if self._valid() and self.draft.submitted(self.project, prepared):
            self.controls.refresh()
