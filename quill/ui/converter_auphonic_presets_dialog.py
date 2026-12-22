"""Process with Auphonic's presets window: fields one by one, multitrack presets, Save as Preset.

**Presets and Audition** opens from a button in Process with Auphonic. Nothing
is contacted when it opens. It holds:

* **The fields**, a plain list of every setting a person can take over from the
  preset (loudness, peak limit, leveler, compression, voice filtering and its
  method, noise, reverb, breath), each saying whose value it is. For the
  selected one, "This field is"
  chooses between the preset's value (the default; nothing is sent), a value you
  set, or off, and Value picks it from the field's own list. Every other field
  stays the preset's. The decisions are all
  :mod:`quill.core.publish.auphonic_fields`.
* **Read Preset Settings**, one explicit request that fetches what the chosen
  preset saves, so the list can say "replacing the preset's -16 LUFS" instead of
  guessing.
* **Apply Multitrack Preset**, which matches the preset's saved track names to
  the tracks about to be sent, previews the match (a renamed track is named, not
  discovered afterwards) and applies it only on Yes.
* **Save as Preset**, the only way Quill writes to the Auphonic account beyond a
  production: a name, create or update, and a consent screen whose default is No.
  There is no way to delete a preset.
* **Audition**, which opens :mod:`quill.ui.converter_auphonic_audition_dialog`.

Access keys are unique within each window (GATE-14); OK and Cancel carry none.
Every control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.publish import auphonic_preset_model as preset_model
from quill.core.publish import auphonic_preset_save as preset_save
from quill.core.publish.auphonic_fields import (
    FIELDS as FIELD_TABLE,
)
from quill.core.publish.auphonic_fields import (
    OFF,
    SET,
    USE_PRESET,
    FieldChoice,
    FieldPlan,
)
from quill.core.publish.auphonic_plan import (
    CUSTOM,
    FIELDS,
    MULTITRACK,
    QUICK_CLEANUP,
    AuphonicChoices,
    problem,
    track_ids,
    tracks_choose_settings,
)
from quill.core.publish.auphonic_plan import (
    USE_PRESET as PRESET_PROCESSING,
)
from quill.ui import converter_auphonic_studio_voice as studio_voice
from quill.ui.accessible_names import set_accessible_name
from quill.ui.converter_auphonic_actions import start_read_preset, start_save_preset
from quill.ui.converter_auphonic_consent_dialog import SAVE_TITLE, SavePresetDialog, consent
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

PRESETS_TITLE = "Auphonic Presets and Fields"
SAVE_CONSENT_TITLE = "Save Preset to Auphonic?"

_SOURCE_WORDS = {
    USE_PRESET: "Use the preset's value",
    SET: "Set it myself",
    OFF: "Turn it off",
}


class AuphonicPresetsDialog(wx.Dialog):
    """Fields one by one, multitrack presets and Save as Preset. :meth:`choices` reads it back."""

    def __init__(
        self,
        parent: Any,
        *,
        choices: AuphonicChoices,
        files: list[Path],
        token: str,
        account: str,
        announce: Callable[[str], None],
        refuse: Callable[[str], None],
        show_modal: Callable[[wx.Dialog, str], int] | None,
        audition: Callable[[Any, AuphonicChoices, list[Path], str, str], None] | None = None,
        read: Callable[[str, str, Callable[[Any, str], None]], None] = start_read_preset,
        save: Callable[[str, Any, Callable[[Any, str], None]], None] = start_save_preset,
    ) -> None:
        super().__init__(
            parent,
            title=PRESETS_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_presets",
        )
        self._choices = choices
        self._files = files
        self._token = token
        self._account = account
        self._announce = announce
        self._refuse = refuse
        self._show_modal = show_modal
        self._audition = audition
        self._read = read
        self._save = save
        self._plan = choices.fields
        self._detail: dict[str, Any] | None = None
        self._algorithms: dict[str, object] | None = None
        self._saved: Any = None
        self._busy = False
        self._keys: list[str] = []
        self._source_keys: list[str] = []
        multitrack = choices.mode == MULTITRACK
        root = wx.BoxSizer(wx.VERTICAL)

        root.Add(wx.StaticText(self, label="Preset in &use:"), 0, wx.ALL, 8)
        self._preset = wx.TextCtrl(
            self,
            value=choices.preset_label or "Your account's default preset",
            style=wx.TE_READONLY,
        )
        set_accessible_name(self._preset, "Preset in use")
        self._preset.SetHelpText(
            "The preset chosen in Process with Auphonic. Everything below is laid over "
            "it. Read-only here; change it back in Process with Auphonic."
        )
        root.Add(self._preset, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self._read_btn = wx.Button(self, label="&Read Preset Settings")
        self._read_btn.SetHelpText(
            "Asks Auphonic what the chosen preset saves, so each field below can say what "
            "your choice replaces. One request; nothing is uploaded or changed."
        )
        root.Add(self._read_btn, 0, wx.ALL, 8)

        root.Add(wx.StaticText(self, label="&Fields:"), 0, wx.LEFT, 8)
        self._list = wx.ListBox(self, size=dip_size(self, 560, 180))
        set_accessible_name(self._list, "Fields")
        self._list.SetHelpText(
            "Every setting you can take over from the preset, and whose value it is now. "
            "A field left as the preset's sends nothing, so Auphonic applies the preset's "
            "own value. Choose one, then set how it is decided below."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(self, label="Th&is field:"), 0, wx.LEFT | wx.TOP, 8)
        self._source = wx.Choice(self)
        set_accessible_name(self._source, "This field")
        self._source.SetHelpText(
            "Whose value the selected field uses: the preset's own (nothing is sent), one "
            "you set yourself, or off where the field can be turned off."
        )
        root.Add(self._source, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self, label="&Value:"), 0, wx.LEFT | wx.TOP, 8)
        self._value = wx.Choice(self)
        set_accessible_name(self._value, "Value")
        self._value.SetHelpText(
            "The value for the selected field when you set it yourself, from the choices "
            "Auphonic offers for it."
        )
        root.Add(self._value, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self._apply_btn = wx.Button(self, label="Appl&y Multitrack Preset...")
        self._apply_btn.SetHelpText(
            "Multitrack only, after Read Preset Settings. Matches the preset's saved "
            "track names to your tracks, shows which match and which do not, and applies "
            "the saved settings only if you say yes."
        )
        self._save_btn = wx.Button(self, label="&Save as Preset...")
        self._save_btn.SetHelpText(
            "Saves these choices as a preset in your Auphonic account, as a new preset or "
            "an update. Asks first, and says exactly what is stored. Quill never deletes a "
            "preset."
        )
        self._audition_btn = wx.Button(self, label="&Audition...")
        self._audition_btn.SetHelpText(
            "Hears the first three minutes with these settings as a separate production "
            "that uses Auphonic credit. Asks first, with its own confirmation."
        )
        for button in (self._apply_btn, self._save_btn, self._audition_btn):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)

        pick_label = wx.StaticText(self, label="Audition fi&le:")
        self._pick = wx.Choice(self, choices=[path.name for path in files])
        if files:
            self._pick.SetSelection(0)
        set_accessible_name(self._pick, "File to audition")
        self._pick.SetHelpText(
            "Separate productions only: which file the audition uses. A multitrack "
            "audition uses every track."
        )
        pick_row = wx.BoxSizer(wx.HORIZONTAL)
        pick_row.Add(pick_label, 0, wx.ALIGN_CENTER_VERTICAL)
        pick_row.Add(self._pick, 1, wx.LEFT, 6)
        root.Add(pick_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Use These Settings",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        for button_id, help_text in (
            (
                wx.ID_OK,
                "Keeps these field choices for this submission and sets Processing to the "
                "preset with your changes.",
            ),
            (wx.ID_CANCEL, "Closes without changing anything."),
        ):
            button = self.FindWindow(button_id)
            if button is not None:
                button.SetHelpText(help_text)
        self.SetSizerAndFit(root)

        self._pick.Enable(not multitrack)
        self._read_btn.Bind(wx.EVT_BUTTON, lambda _e: self.read_preset())
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._show_field())
        self._source.Bind(wx.EVT_CHOICE, lambda _e: self._source_changed())
        self._value.Bind(wx.EVT_CHOICE, lambda _e: self._value_changed())
        self._apply_btn.Bind(wx.EVT_BUTTON, lambda _e: self.apply_multitrack())
        self._save_btn.Bind(wx.EVT_BUTTON, lambda _e: self.save_preset())
        self._audition_btn.Bind(wx.EVT_BUTTON, lambda _e: self.run_audition())
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self._refresh()
        self._list.SetSelection(0)
        self._show_field()
        self._sync()
        self._list.SetFocus()

    # -- state ---------------------------------------------------------------------------

    def _sync(self) -> None:
        multitrack = self._choices.mode == MULTITRACK
        self._apply_btn.Enable(
            multitrack and preset_model.from_detail("", self._detail or {}) is not None
        )
        self._read_btn.Enable(bool(self._choices.preset_uuid))
        self._audition_btn.Enable(self._audition is not None)

    def _refresh(self) -> None:
        lines = self._plan.describe(self._algorithms)
        selected = self._list.GetSelection()
        self._list.Set(lines)
        self._keys = [item.key for item in FIELD_TABLE]
        if selected != wx.NOT_FOUND:
            self._list.SetSelection(selected)

    def _current_key(self) -> str:
        index = max(0, self._list.GetSelection())
        return self._keys[index]

    def _show_field(self) -> None:
        item = next(i for i in FIELD_TABLE if i.key == self._current_key())
        choice = self._plan.choice(item.key)
        sources = [USE_PRESET, SET] + ([OFF] if item.off is not None else [])
        self._source.Set([_SOURCE_WORDS[s] for s in sources])
        self._source.SetSelection(sources.index(choice.source))
        self._source_keys = sources
        self._value.Set([words for _v, words in item.values])
        values = [v for v, _w in item.values]
        self._value.SetSelection(values.index(choice.value) if choice.value in values else 0)
        self._value.Enable(choice.source == SET and len(values) > 1)

    def _source_changed(self) -> None:
        item = next(i for i in FIELD_TABLE if i.key == self._current_key())
        source = self._source_keys[max(0, self._source.GetSelection())]
        values = [v for v, _w in item.values]
        value = values[max(0, self._value.GetSelection())] if source == SET else None
        self._take(item.key, FieldChoice(source, value))

    def _take(self, key: str, choice: FieldChoice) -> None:
        """Keep *choice* for field *key* -- after asking, when it is Studio Voice (beta)."""
        if studio_voice.allowed(self, self._show_modal, self._announce, self._plan, key, choice):
            self._plan = self._plan.with_choice(key, choice)
            self._value.Enable(choice.source == SET and self._value.GetCount() > 1)
        else:
            self._show_field()  # a No puts the two boxes back as they were
        self._refresh()

    def _value_changed(self) -> None:
        item = next(i for i in FIELD_TABLE if i.key == self._current_key())
        if self._plan.choice(item.key).source != SET:
            return
        values = [v for v, _w in item.values]
        self._take(item.key, FieldChoice(SET, values[max(0, self._value.GetSelection())]))

    def plan(self) -> FieldPlan:
        return self._plan

    def saved_preset(self) -> Any:
        """The preset a Save as Preset created or updated this time, or ``None``."""
        return self._saved

    def choices(self) -> AuphonicChoices:
        """The choices with the field plan (and any applied multitrack plan) in them."""
        out = replace(self._choices, fields=self._plan)
        if not self._plan.is_default:
            return replace(out, processing=FIELDS)
        if out.processing == FIELDS:
            return replace(out, processing=PRESET_PROCESSING)
        return out

    def _on_ok(self, event: Any) -> None:
        """OK stays here, saying why, while these choices cannot be sent."""
        reason = problem(self.choices(), self._files)
        if reason:
            self._refuse(reason)
            return
        event.Skip()

    # -- Read Preset Settings -----------------------------------------------------------------

    def read_preset(self) -> None:
        """One request: what the chosen preset saves. No upload, nothing changed."""
        if not self._choices.preset_uuid:
            self._refuse(
                "Choose one of your presets in Process with Auphonic first. Your account's "
                "default preset cannot be read from here."
            )
            return
        if self._busy:
            self._announce("Still reading the preset.")
            return
        self._busy = True
        self._announce("Reading the preset's settings.")
        self._read(self._token, self._choices.preset_uuid, self.preset_read)

    def preset_read(self, detail: Any, error: str) -> None:
        """The read's answer, on the UI thread (also called directly by tests)."""
        if not self:  # the window closed while Auphonic answered
            return
        self._busy = False
        if error or not isinstance(detail, dict):
            self._refuse(f"The preset could not be read: {error or 'no answer'}")
            return
        from quill.core.publish.auphonic_presets import preset_algorithms

        self._detail = detail
        self._algorithms = preset_algorithms(detail)
        self._refresh()
        self._sync()
        multi = preset_model.from_detail(self._choices.preset_uuid, detail)
        kind = (
            f"a multitrack preset with settings for {', '.join(multi.names) or 'no tracks'}"
            if multi is not None
            else "a single-track preset"
        )
        self._announce(
            f"Read the preset's settings. It is {kind}. The field list now says what yours replace."
        )

    # -- Apply Multitrack Preset ----------------------------------------------------------------

    def _track_names(self) -> list[str]:
        c = self._choices
        if c.tracks is not None:
            return c.tracks.ids
        return track_ids(list(c.track_files) or list(self._files))

    def apply_multitrack(self) -> None:
        """Preview how the preset's track names match, then apply on Yes."""
        saved = preset_model.from_detail(self._choices.preset_uuid, self._detail or {})
        if saved is None:
            self._refuse("Read a multitrack preset first.")
            return
        names = self._track_names()
        match = preset_model.match_tracks(saved, names)
        lines = preset_model.match_words(saved, match)
        merged = preset_model.apply_preset(saved, self._choices.tracks, names)
        if bad := merged.problems():
            self._refuse(bad[0])
            return
        clears = tracks_choose_settings(merged) and (
            self._choices.processing != PRESET_PROCESSING or not self._plan.is_default
        )
        if clears:
            lines.append(
                "Per-track settings cannot be combined with Quick cleanup, Custom processing "
                "or field choices, so those would be cleared."
            )
        from quill.ui.dialog_contract import show_message_box

        answer = show_message_box(
            "\n".join(lines) + "\n\nApply the preset's saved settings to these tracks?",
            "Apply Multitrack Preset",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer != wx.YES:
            self._announce("The preset was not applied.")
            return
        base = replace(self._choices, tracks=merged)
        if clears:
            self._plan = FieldPlan()
            base = replace(base, processing=PRESET_PROCESSING, fields=FieldPlan())
        self._choices = base
        self._refresh()
        self._announce(
            f"Applied the preset to {len(match.matched)} of {len(names)} tracks."
            + (f" {len(match.unmatched)} kept their own settings." if match.unmatched else "")
        )

    # -- Save as Preset -------------------------------------------------------------------------

    def save_preset(self) -> None:
        """Name it, see exactly what is stored, consent (default No), then one request."""
        if self._busy:
            self._announce("Still working on the last request.")
            return
        can_update = bool(self._choices.preset_uuid) and self._detail is not None
        update_name = self._choices.preset_label or "the chosen preset"
        ask = SavePresetDialog(
            self,
            name=self._choices.preset_label if can_update else self._suggested_name(),
            can_update=can_update,
            update_name=update_name,
        )
        try:
            if (
                self._show_modal is None or self._show_modal(ask, SAVE_TITLE) != wx.ID_OK
            ):  # dialog_button_contract: exempt
                return
            name, updating = ask.name(), ask.updating()
        finally:
            ask.Destroy()
        try:
            request = preset_save.plan_save(
                self.choices(),
                self._files,
                name=name,
                update_uuid=self._choices.preset_uuid if updating else "",
                detail=self._detail if updating else None,
            )
        except preset_save.AuphonicPresetSaveError as error:
            self._refuse(str(error))
            return
        agreed = consent(
            self,
            self._show_modal,
            title=SAVE_CONSENT_TITLE,
            text=preset_save.consent_text(
                request, account=self._account, multitrack=self._choices.mode == MULTITRACK
            ),
            ok_label="Save to Account",
            ok_help="Writes this preset to your Auphonic account now.",
            cancel_help="Saves nothing and goes back.",
            name="converter.auphonic_save_consent",
            body_help=(
                "Exactly what will be written to your Auphonic account, read-only: the "
                "preset's name, what it holds and what it never holds. Nothing has been "
                "sent yet."
            ),
        )
        if not agreed:
            self._announce("Nothing was saved to Auphonic.")
            return
        self._busy = True
        self._announce("Saving the preset to your Auphonic account.")
        self._save(self._token, request, self.preset_saved)

    def _suggested_name(self) -> str:
        c = self._choices
        return (c.title or "My preset").strip() if c.mode == MULTITRACK else "My preset"

    def preset_saved(self, preset: Any, error: str) -> None:
        """The save's answer, on the UI thread (also called directly by tests)."""
        if not self:
            return
        self._busy = False
        if error or preset is None:
            self._refuse(f"The preset was not saved: {error or 'no answer'}")
            return
        self._saved = preset
        self._announce(
            f"Saved the preset {preset.name} to your Auphonic account. Check Account and "
            "Load Presets in Process with Auphonic to see it in the list."
        )

    # -- Audition ---------------------------------------------------------------------------------

    def run_audition(self) -> None:
        """Hand the current choices to the audition window (its own consent follows)."""
        if self._audition is None:
            return
        choices = self.choices()
        if choices.mode == MULTITRACK:
            files = list(choices.track_files) or list(self._files)
        else:
            index = max(0, self._pick.GetSelection())
            files = [self._files[index]] if self._files else []
        self._audition(self, choices, files, self._token, self._account)


def edit_presets(
    parent: Any,
    *,
    choices: AuphonicChoices,
    files: list[Path],
    token: str,
    account: str,
    show_modal: Callable[[wx.Dialog, str], int] | None,
    refuse: Callable[[str], None],
    announce: Callable[[str], None],
    audition: Callable[[Any, AuphonicChoices, list[Path], str, str], None] | None = None,
) -> tuple[AuphonicChoices, Any]:
    """Show the presets window over *parent*; ``(choices, saved_preset_or_None)``.

    The choices come back changed only on OK (Use These Settings); Cancel returns
    *choices* as they were. A preset saved from the window stays saved either way
    -- it is already in the account -- so the second item is returned regardless.
    """
    dialog = AuphonicPresetsDialog(
        parent,
        choices=choices,
        files=files,
        token=token,
        account=account,
        announce=announce,
        refuse=refuse,
        show_modal=show_modal,
        audition=audition,
    )
    try:
        shown = show_modal(dialog, PRESETS_TITLE) if show_modal is not None else wx.ID_CANCEL
        result = (
            dialog.choices() if shown == wx.ID_OK else choices
        )  # dialog_button_contract: exempt
        return result, dialog.saved_preset()
    finally:
        dialog.Destroy()


def run_presets(main: Any) -> None:
    """The Presets and Audition button of Process with Auphonic, for *main* (its dialog).

    Opens the presets window over the current choices, takes the answer back
    into the dialog (including the Processing choice) and offers a preset saved
    from there in the list. Kept here so the dialog it serves does not grow.
    """
    from quill.ui.converter_auphonic_audition_dialog import audition

    def run_audition(parent: Any, choices: Any, files: Any, token: str, account: str) -> None:
        audition(
            parent,
            choices=choices,
            files=files,
            token=token,
            account=account,
            show_modal=main._show_modal,
            refuse=main._refuse,
            announce=main._announce,
        )

    before = main.choices()
    choices, saved = edit_presets(
        main,
        choices=before,
        files=list(before.track_files) or main._files,
        token=main.token(),
        account=main._account,
        show_modal=main._show_modal,
        refuse=main._refuse,
        announce=main._announce,
        audition=run_audition,
    )
    main._extras = choices
    main._processing.SetSelection(
        {QUICK_CLEANUP: 1, CUSTOM: 2, FIELDS: 3}.get(choices.processing, 0)
    )
    if saved is not None:  # a preset made from there is in the account: offer it here too
        main._presets.append(saved)
        main._fill_presets(main._presets, before.preset_uuid, before.preset_label)
    main._sync()
