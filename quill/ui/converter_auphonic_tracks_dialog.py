"""Process with Auphonic's multitrack editor: the tracks, their settings, the final mix.

**Multitrack Tracks** opens from a button in Process with Auphonic and lists
the tracks in mix order, in a plain list (never checkboxes): Move Up and Move
Down (also Alt+Up and Alt+Down), Rename, Remove and Add Files, with a Track
Settings window for the selected tracks and a Final Mix window for the whole
mix. Below the list a read-only text says, in plain words, what will be sent:
every track, in order, with what it will get, and what stops the mix from being
sent yet. Nothing is contacted from here; OK keeps the work for this
submission.

**Track Settings** shows the *first* selected track's values, and only the
controls that were changed are applied to every selected track (see
:meth:`quill.core.publish.auphonic_track_edit.TrackEditor.apply_changes`), so
editing three tracks at once never flattens two of them to the first one's.

**Final Mix Settings** holds what belongs to the whole mix: loudness
normalization, how loudness is measured, the target, the peak limit, dual mono
and whether the tracks already start together.

All the logic is :mod:`quill.core.publish.auphonic_track_edit`; this is the
window. Access keys are unique within each window (GATE-14); OK and Cancel carry
none. Every control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.publish import auphonic_tracks as tracks_mod
from quill.core.publish.auphonic_plan import ACCEPTED_EXTENSIONS, check_inputs
from quill.core.publish.auphonic_track_edit import (
    FIELDS,
    NOT_CHOSEN,
    Field,
    TrackEditor,
    parse_offset,
)
from quill.core.publish.auphonic_tracks import MasterSettings
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

TRACKS_TITLE = "Multitrack Tracks"
SETTINGS_TITLE = "Track Settings"
MIX_TITLE = "Final Mix Settings"


def _label(parent: wx.Window, root: wx.BoxSizer, label: str) -> None:
    """The label goes in first, so it comes before its control in tab order."""
    root.Add(wx.StaticText(parent, label=label), 0, wx.LEFT | wx.TOP, 8)


def _place(root: wx.BoxSizer, control: wx.Window) -> None:
    root.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)


def _choice(
    parent: wx.Window,
    root: wx.BoxSizer,
    label: str,
    name: str,
    table: Sequence[tuple[object, str]],
    value: object,
    help_text: str,
) -> wx.Choice:
    """A labelled choice whose first entry is "not chosen"; ``.keys`` holds the values."""
    _label(parent, root, label)
    control = wx.Choice(parent, choices=[NOT_CHOSEN] + [words for _key, words in table])
    keys: list[object] = [None] + [key for key, _words in table]
    control.SetSelection(keys.index(value) if value in keys else 0)
    control.keys = keys  # type: ignore[attr-defined]
    control.start = control.GetSelection()  # type: ignore[attr-defined]
    set_accessible_name(control, name)
    control.SetHelpText(help_text)
    _place(root, control)
    return control


def _value(control: wx.Choice) -> object:
    keys = control.keys  # type: ignore[attr-defined]
    return keys[max(0, control.GetSelection())]


def _changed(control: wx.Choice) -> bool:
    return bool(control.GetSelection() != control.start)  # type: ignore[attr-defined]


def _ok_cancel(dialog: wx.Dialog, root: wx.BoxSizer, ok_help: str) -> None:
    root.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
    for button_id, text in (
        (wx.ID_OK, ok_help),
        (wx.ID_CANCEL, "Closes without changing anything."),
    ):
        button = dialog.FindWindow(button_id)
        if button is not None:
            button.SetHelpText(text)


class AuphonicTrackSettingsDialog(wx.Dialog):
    """The settings of the selected tracks. :meth:`changes` is only what was changed."""

    def __init__(self, parent: Any, *, names: Sequence[str], shown: dict[str, object]) -> None:
        super().__init__(
            parent,
            title=SETTINGS_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_track_settings",
        )
        root = wx.BoxSizer(wx.VERTICAL)
        count = len(names)
        if count == 1:
            intro = f"Settings for {names[0]}. A choice left as Not chosen is not sent."
        else:
            intro = (
                f"Settings for {count} tracks. The values shown are those of {names[0]}, "
                "the first one selected. Only the settings you change are applied to all "
                f"{count} tracks; the others keep each track's own value."
            )
        root.Add(wx.StaticText(self, label=intro), 0, wx.ALL, 8)
        self._controls: dict[str, wx.Window] = {}
        for item in FIELDS:
            if item.choices is None:
                self._controls[item.key] = self._offset_row(root, item, shown.get(item.key))
            else:
                self._controls[item.key] = _choice(
                    self,
                    root,
                    item.label,
                    item.name,
                    item.choices,
                    shown.get(item.key),
                    item.help,
                )
        _ok_cancel(
            self,
            root,
            "Applies the settings you changed to the selected tracks.",
        )
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(root)
        first = self._controls[FIELDS[0].key]
        first.SetFocus()

    def _offset_row(self, root: wx.BoxSizer, item: Field, value: object) -> wx.TextCtrl:
        _label(self, root, item.label)
        text = "" if value is None else f"{float(value):g}"  # type: ignore[arg-type]
        control = wx.TextCtrl(self, value=text)
        control.start = text  # type: ignore[attr-defined]
        set_accessible_name(control, item.name)
        control.SetHelpText(item.help)
        _place(root, control)
        return control

    def changes(self) -> dict[str, object]:
        """Field key -> new value, for the controls that were changed. ``ValueError`` if bad."""
        found: dict[str, object] = {}
        for item in FIELDS:
            control = self._controls[item.key]
            if item.choices is None:
                text = control.GetValue()  # type: ignore[attr-defined]
                if text.strip() != control.start.strip():  # type: ignore[attr-defined]
                    found[item.key] = parse_offset(text)
            elif _changed(control):  # type: ignore[arg-type]
                found[item.key] = _value(control)  # type: ignore[arg-type]
        return found


_TRISTATE: tuple[tuple[object, str], ...] = ((True, "Yes"), (False, "No"))


class AuphonicMixDialog(wx.Dialog):
    """The final mix's own settings. :meth:`master` reads them back."""

    def __init__(self, parent: Any, master: MasterSettings) -> None:
        super().__init__(
            parent,
            title=MIX_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_mix",
        )
        root = wx.BoxSizer(wx.VERTICAL)
        self._leveler = _choice(
            self,
            root,
            "&Even out the levels:",
            "Even out the levels",
            _TRISTATE,
            master.leveler,
            "Whether Auphonic evens out the loudness of the whole mix over time.",
        )
        self._normalize = _choice(
            self,
            root,
            "&Normalize loudness:",
            "Normalize loudness",
            _TRISTATE,
            master.normalize,
            "Whether Auphonic brings the finished mix to one target loudness. The "
            "choices below only apply while this is on or not chosen.",
        )
        self._method = _choice(
            self,
            root,
            "Loudness &measurement:",
            "Loudness measurement",
            tracks_mod.LOUDNESS_METHODS,
            master.loudness_method,
            "How loudness is measured: program loudness for the whole recording, "
            "dialogue loudness for the speech only, or RMS for audiobook rules.",
        )
        self._target = _choice(
            self,
            root,
            "Loudness &target:",
            "Loudness target",
            tuple((v, f"{v} LUFS") for v in tracks_mod.LOUDNESS_TARGET_VALUES),
            master.loudness_target,
            "The loudness the finished mix is brought to. Minus 16 LUFS is common "
            "for podcasts and minus 23 for broadcast.",
        )
        self._peak = _choice(
            self,
            root,
            "&Peak limit:",
            "Peak limit",
            tuple(
                (v, "Chosen by Auphonic" if v == 99.0 else f"{v:g} dBTP")
                for v in tracks_mod.MAX_PEAKS
            ),
            master.max_peak,
            "The highest level any peak of the finished mix may reach, in decibels "
            "true peak. Lower is safer for later compression.",
        )
        self._dual = _choice(
            self,
            root,
            "&Dual mono:",
            "Dual mono",
            _TRISTATE,
            master.dual_mono,
            "Treat mono tracks as if they were played from both speakers, so their "
            "loudness is measured the way listeners hear it.",
        )
        self._sync = _choice(
            self,
            root,
            "Track ti&ming:",
            "Track timing",
            (
                (False, "The tracks already start together"),
                (True, "Ask Auphonic to line the tracks up (Sync Tracks)"),
            ),
            master.sync_tracks,
            "Tracks must share a start. Choose the first when they were recorded "
            "together; choose the second only when they have to be lined up, which "
            "needs about a minute of sound the tracks share.",
        )
        _ok_cancel(self, root, "Keeps these mix settings for this submission.")
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(root)
        self._leveler.SetFocus()

    def master(self) -> MasterSettings:
        return MasterSettings(
            leveler=_value(self._leveler),  # type: ignore[arg-type]
            normalize=_value(self._normalize),  # type: ignore[arg-type]
            loudness_target=_value(self._target),  # type: ignore[arg-type]
            loudness_method=_value(self._method),  # type: ignore[arg-type]
            max_peak=_value(self._peak),  # type: ignore[arg-type]
            dual_mono=_value(self._dual),  # type: ignore[arg-type]
            sync_tracks=_value(self._sync),  # type: ignore[arg-type]
        )


def pick_track_files(parent: wx.Window) -> list[Path]:
    """Sound files chosen in the system's file picker, or ``[]``."""
    patterns = ";".join(f"*{extension}" for extension in sorted(ACCEPTED_EXTENSIONS))
    with wx.FileDialog(
        parent,
        "Add tracks",
        wildcard=f"Sound files ({patterns})|{patterns}",
        style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
    ) as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return []
        return [Path(path) for path in picker.GetPaths()]


class AuphonicTracksDialog(wx.Dialog):
    """The track list and its commands. :meth:`editor` reads the result back."""

    def __init__(
        self,
        parent: Any,
        editor: TrackEditor,
        *,
        announce: Callable[[str], None] = lambda _text: None,
        refuse: Callable[[str], None] = lambda _text: None,
        show_modal: Callable[[wx.Dialog, str], int] | None = None,
        pick_files: Callable[[wx.Window], list[Path]] = pick_track_files,
        ask_name: Callable[[wx.Window, str], str | None] | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=TRACKS_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_tracks",
        )
        self._editor = editor
        self._announce = announce
        self._refuse = refuse
        self._show_modal = show_modal
        self._pick_files = pick_files
        self._ask_name = ask_name or self._prompt_name
        root = wx.BoxSizer(wx.VERTICAL)

        root.Add(wx.StaticText(self, label="&Tracks, in mix order:"), 0, wx.ALL, 8)
        self._list = wx.ListBox(self, style=wx.LB_EXTENDED, size=dip_size(self, 560, 150))
        set_accessible_name(self._list, "Tracks, in mix order")
        self._list.SetHelpText(
            "The tracks of the mix, in the order they are sent, each with its name and "
            "what it will get. Select one or several: Control+Arrow and Control+Space "
            "select more than one. Alt+Up and Alt+Down move the selected tracks, and "
            "Delete takes them out of the mix. Your files are never changed."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self._up = wx.Button(self, label="Move &Up")
        self._up.SetHelpText(
            "Moves the selected tracks one place earlier in the mix. Alt+Up does the "
            "same from the list."
        )
        self._down = wx.Button(self, label="Move &Down")
        self._down.SetHelpText(
            "Moves the selected tracks one place later in the mix. Alt+Down does the "
            "same from the list."
        )
        self._rename = wx.Button(self, label="&Rename...")
        self._rename.SetHelpText(
            "Gives the selected track another name. The name labels the track at "
            "Auphonic and in the summary; the file keeps its own name."
        )
        self._remove = wx.Button(self, label="Remo&ve")
        self._remove.SetHelpText(
            "Takes the selected tracks out of the mix. The files stay where they are "
            "and in the queue; Add Files puts one back."
        )
        self._add = wx.Button(self, label="&Add Files...")
        self._add.SetHelpText(
            "Chooses more sound files to add as the last tracks of the mix. Nothing "
            "is sent from here."
        )
        for button in (self._up, self._down, self._rename, self._remove, self._add):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self._settings = wx.Button(self, label="Track &Settings...")
        self._settings.SetHelpText(
            "Opens the settings of the selected tracks: role in the mix, gain, "
            "compression, leveler, denoising, pan, speech or music and start offset. "
            "With several tracks selected, only what you change is applied to all."
        )
        self._mix = wx.Button(self, label="Final &Mix Settings...")
        self._mix.SetHelpText(
            "Opens the settings of the whole mix: loudness target and measurement, "
            "peak limit, dual mono and whether the tracks already start together."
        )
        self._local = wx.Button(self, label="Mix &Locally...")
        self._local.SetHelpText(
            "Mixes these tracks on this computer with ffmpeg, with the settings shown "
            "here. No Auphonic account, no upload and no credit, and it works offline. "
            "It is not Auphonic's result: the same settings sound different."
        )
        row.Add(self._settings, 0, wx.RIGHT, 6)
        row.Add(self._mix, 0, wx.RIGHT, 6)
        row.Add(self._local, 0)
        root.Add(row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        root.Add(wx.StaticText(self, label="Summary of the mi&x:"), 0, wx.LEFT, 8)
        self._summary = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 560, 170),
        )
        set_accessible_name(self._summary, "Summary of the mix")
        self._summary.SetHelpText(
            "In plain words, what will be sent: every track in order with its settings, "
            "the final mix, and anything that stops it from being sent yet. Read-only; "
            "it changes as you edit."
        )
        root.Add(self._summary, 1, wx.EXPAND | wx.ALL, 8)

        _ok_cancel(
            self,
            root,
            "Keeps these tracks and settings for this submission. Nothing is sent yet.",
        )
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(root)

        self._up.Bind(wx.EVT_BUTTON, lambda _e: self.move_selected(-1))
        self._down.Bind(wx.EVT_BUTTON, lambda _e: self.move_selected(1))
        self._rename.Bind(wx.EVT_BUTTON, lambda _e: self.rename_selected())
        self._remove.Bind(wx.EVT_BUTTON, lambda _e: self.remove_selected())
        self._add.Bind(wx.EVT_BUTTON, lambda _e: self.add_files())
        self._settings.Bind(wx.EVT_BUTTON, lambda _e: self.edit_settings())
        self._mix.Bind(wx.EVT_BUTTON, lambda _e: self.edit_mix())
        self._local.Bind(wx.EVT_BUTTON, lambda _e: self.mix_locally())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_key)
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._sync())
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self._reload([0] if len(editor) else [])
        self._list.SetFocus()

    # -- state -----------------------------------------------------------------------

    def editor(self) -> TrackEditor:
        return self._editor

    def selection(self) -> list[int]:
        return [int(i) for i in self._list.GetSelections()]

    def _reload(self, select: Sequence[int]) -> None:
        self._list.Set(self._editor.labels())
        for index in select:
            if 0 <= index < len(self._editor):
                self._list.SetSelection(index)
        self._summary.SetValue(self._editor.summary())
        self._sync()

    def _sync(self) -> None:
        chosen = self.selection()
        count = len(self._editor)
        has = bool(chosen)
        self._up.Enable(has and chosen[0] > 0)
        self._down.Enable(has and chosen[-1] < count - 1)
        self._rename.Enable(len(chosen) == 1)
        self._remove.Enable(has)
        self._settings.Enable(has)

    # -- the list commands -----------------------------------------------------------

    def _on_key(self, event: Any) -> None:
        code = event.GetKeyCode()
        if event.AltDown() and not event.ControlDown() and code in (wx.WXK_UP, wx.WXK_DOWN):
            self.move_selected(-1 if code == wx.WXK_UP else 1)
            return
        if code == wx.WXK_DELETE and not event.HasModifiers():
            self.remove_selected()
            return
        event.Skip()

    def move_selected(self, delta: int) -> None:
        chosen = self.selection()
        if not chosen:
            return
        names = [self._editor.plans[i].track_id for i in chosen]
        moved = self._editor.move(chosen, delta)
        if moved == sorted(chosen):
            self._announce("Already at the " + ("start." if delta < 0 else "end."))
            return
        self._reload(moved)
        total = len(self._editor)
        if len(names) == 1:
            self._announce(f"{names[0]} moved to position {moved[0] + 1} of {total}.")
        else:
            self._announce(f"{len(names)} tracks moved {'up' if delta < 0 else 'down'}.")

    def rename_selected(self) -> None:
        chosen = self.selection()
        if len(chosen) != 1:
            return
        index = chosen[0]
        current = self._editor.plans[index].track_id
        wanted = self._ask_name(self, current)
        if wanted is None or wanted.strip() == current:
            return
        why = self._editor.rename(index, wanted)
        if why:
            self._refuse(why)
            return
        self._reload([index])
        self._announce(f"Renamed to {self._editor.plans[index].track_id}.")

    def remove_selected(self) -> None:
        chosen = self.selection()
        if not chosen:
            return
        names = self._editor.remove(chosen)
        self._reload([min(chosen[0], len(self._editor) - 1)])
        left = len(self._editor)
        what = names[0] if len(names) == 1 else f"{len(names)} tracks"
        self._announce(f"Removed {what} from the mix. {left} track{'s' if left != 1 else ''} left.")

    def add_files(self) -> None:
        picked = self._pick_files(self)
        if not picked:
            return
        eligible, skipped = check_inputs(picked)
        if skipped:
            self._refuse(
                "These cannot be added:\n"
                + "\n".join(f"{s.path.name}: {s.reason}." for s in skipped)
            )
        added = self._editor.add(eligible)
        if not added:
            return
        self._reload([len(self._editor) - 1])
        self._announce(f"Added {len(added)} track{'s' if len(added) != 1 else ''}.")

    # -- the settings windows --------------------------------------------------------

    def edit_settings(self) -> None:
        chosen = self.selection()
        if not chosen:
            return
        names = [self._editor.plans[i].track_id for i in chosen]
        dialog = AuphonicTrackSettingsDialog(
            self, names=names, shown=self._editor.shown_values(chosen)
        )
        try:
            shown = self._run(dialog, SETTINGS_TITLE)
            if shown != wx.ID_OK:
                return
            try:
                changes = dialog.changes()
            except ValueError as error:
                self._refuse(str(error))
                return
        finally:
            dialog.Destroy()
        if not changes:
            self._announce("Nothing was changed.")
            return
        count = self._editor.apply_changes(chosen, changes)
        self._reload(chosen)
        self._announce(f"Settings applied to {count} track{'s' if count != 1 else ''}.")

    def edit_mix(self) -> None:
        dialog = AuphonicMixDialog(self, self._editor.master)
        try:
            if self._run(dialog, MIX_TITLE) != wx.ID_OK:
                return
            master = dialog.master()
        finally:
            dialog.Destroy()
        self._editor.master = master
        self._reload(self.selection())
        self._announce("Final mix settings kept.")

    def mix_locally(self) -> None:
        """Mix Locally (#2200): the same tracks, mixed here with ffmpeg and no account."""
        from quill.ui.converter_local_mix_dialog import run_local_mix

        run_local_mix(
            self,
            self._editor,
            show_modal=self._show_modal,
            refuse=self._refuse,
            announce=self._announce,
        )

    def _run(self, dialog: wx.Dialog, title: str) -> int:
        if self._show_modal is None:
            return wx.ID_CANCEL
        return int(self._show_modal(dialog, title))  # dialog_button_contract: exempt

    def _prompt_name(self, parent: wx.Window, current: str) -> str | None:
        """A new track name from the system's text prompt, or ``None``."""
        ask = wx.TextEntryDialog(parent, "New name for this track:", "Rename Track", current)
        try:
            ask.SetHelpText("Type the track's new name. The file itself keeps its name.")
            if self._run(ask, "Rename Track") != wx.ID_OK:
                return None
            return str(ask.GetValue())
        finally:
            ask.Destroy()

    def _on_ok(self, event: Any) -> None:
        """OK stays here, saying why, while the mix cannot be sent."""
        problems = self._editor.problems()
        if problems:
            self._refuse(problems[0])
            return
        event.Skip()


def edit_tracks(
    parent: Any,
    files: Sequence[Path],
    current: Any,
    show_modal: Any,
    refuse: Callable[[str], None],
    announce: Callable[[str], None],
) -> Any:
    """Show Multitrack Tracks over *parent*; *current* (choices) updated on OK.

    *current* is an :class:`~quill.core.publish.auphonic_plan.AuphonicChoices`;
    the result is the same, carrying the edited track files and plan.
    """
    source = list(current.track_files) or list(files)
    editor = TrackEditor.from_files(source, plan=current.tracks, plan_paths=current.track_files)
    dialog = AuphonicTracksDialog(
        parent, editor, announce=announce, refuse=refuse, show_modal=show_modal
    )
    try:
        shown = show_modal(dialog, TRACKS_TITLE) if show_modal is not None else wx.ID_CANCEL
        if shown != wx.ID_OK:  # dialog_button_contract: exempt
            return current
        done = dialog.editor()
    finally:
        dialog.Destroy()
    return replace(current, tracks=done.plan(), track_files=tuple(done.paths))
