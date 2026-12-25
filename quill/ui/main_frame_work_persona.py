"""Work Persona commands for MainFrame (#896) — a named bundle that ties a
feature profile, a default working folder, favorite files, and (optionally)
a keymap profile together into one launch.

Extracted into a mixin (CQ-1). ``WorkPersonaMixin`` relies on ``self.features``,
``self.frame``, ``self.open_file``, ``self._announce``, ``self._set_status``,
and ``self._show_modal_dialog`` staying on ``MainFrame``, exactly like the
other command mixins.
"""

from __future__ import annotations

import os
from pathlib import Path

from quill.core.work_persona import WorkPersona, WorkPersonaStore

#: Where the user's own shortcuts go before a persona's keymap replaces them.
PERSONA_KEYMAP_BACKUP = "keymap-before-persona.json"


class WorkPersonaMixin:
    """Launch and manage named Work Persona bundles."""

    def _persona_store(self) -> WorkPersonaStore:
        if not hasattr(self, "_work_persona_store"):
            from quill.core import paths

            self._work_persona_store = WorkPersonaStore(paths.app_data_dir())
        return self._work_persona_store

    def apply_persona(self, persona: WorkPersona) -> None:
        """Apply *persona*: feature profile, working folder, favorites, keymap."""
        applied: list[str] = []

        try:
            self.features.switch_profile(persona.technical_profile)
            applied.append("feature profile")
        except KeyError:
            pass
        if "feature profile" in applied:
            refresh = getattr(self, "_refresh_profile_feature_runtime", None)
            if callable(refresh):
                refresh()

        if persona.working_folder and Path(persona.working_folder).is_dir():
            try:
                os.chdir(persona.working_folder)
                applied.append("working folder")
            except OSError:
                pass

        if persona.keymap_profile:
            try:
                outcome = self._apply_persona_keymap(persona)
            except Exception:  # noqa: BLE001 - an unknown keymap profile must not crash launch
                outcome = ""
            if outcome:
                applied.append(outcome)

        opened = 0
        for file_str in persona.favorite_files:
            path = Path(file_str)
            if path.is_file():
                self.open_file(path)
                opened += 1
        if opened:
            applied.append(f"{opened} favorite file{'s' if opened != 1 else ''}")

        summary = ", ".join(applied) if applied else "nothing (empty persona)"
        self._set_status(f"Applied persona '{persona.name}': {summary}.")

    def _apply_persona_keymap(self, persona: WorkPersona) -> str:
        """Switch to the persona's keymap without losing the user's own (#4691 row 15).

        ``save_keymap`` replaces keymap.json, and it used to be called without a
        word: every shortcut the user had set by hand was gone the first time a
        persona named a keymap. Now a keymap that is already in use is left
        alone, shortcuts the user changed are asked about first, and what they
        had is written beside keymap.json before it is replaced, so Import
        Keymap can bring it back. Returns what to say; "" when nothing changed.
        """
        from quill.core.keymap import (
            DEFAULT_KEYMAP,
            export_keymap,
            keymap_path,
            load_keymap,
            load_keymap_profile,
            save_keymap,
        )

        target = load_keymap_profile(persona.keymap_profile)
        current = load_keymap()
        if current == target:
            return ""
        saved_as = ""
        if current != DEFAULT_KEYMAP:
            wx = self._wx
            backup = keymap_path().with_name(PERSONA_KEYMAP_BACKUP)
            answer = self._show_message_box(
                f'The persona "{persona.name}" uses the {persona.keymap_profile} keymap. '
                "Applying it replaces the keyboard shortcuts you have set. They will "
                f"be saved first as {backup.name} in your QUILL data folder, and "
                "Import Keymap brings them back. Replace your shortcuts?",
                "Apply Work Persona",
                wx.ICON_QUESTION | wx.YES_NO | wx.NO_DEFAULT,
            )
            if answer != wx.YES:
                return "keymap left as it was"
            export_keymap(backup, current)
            saved_as = f"; your shortcuts were saved as {backup.name}"
        save_keymap(target)
        return f"keymap (takes effect next restart{saved_as})"

    def apply_persona_by_name(self, name: str) -> bool:
        """Apply the stored persona named *name*. Returns False if not found."""
        persona = self._persona_store().get(name)
        if persona is None:
            self._set_status(f"Work Persona '{name}' was not found.")
            return False
        self.apply_persona(persona)
        return True

    def open_work_personas(self) -> None:
        from quill.ui.work_persona_dialog import WorkPersonaDialog

        dlg = WorkPersonaDialog(
            self.frame,
            self._persona_store(),
            announce_cb=self._announce,
            apply_cb=self.apply_persona,
        )
        dlg.show()
        dlg.close()
