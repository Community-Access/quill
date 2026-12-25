"""Verbosity preferences panel (verbosity §16, §17).

The embeddable top-level panel: a profile picker, the four-channel mix (with the
always-on Visual floor), validation-mode and mastery boxes, buttons that launch
the Preview Lab / History / Safe Mode / Library / Import-Export dialogs, and a
filterable verb table (master/detail) whose "Edit announcement..." opens the
token editor for the selected verb. Initial focus is the filter, where power
users start. Wires to the pure core (`profiles`, `registry`, `channels`); the
sub-dialogs are launched lazily with this panel's top-level window as parent.

Every launcher opens its dialog on the customizations as they stand and commits
what the dialog hands back (#4702 C102): the working copy is one
:class:`~quill.core.verbosity.working_state.VerbosityWorkingState`, each commit
goes through ``save_cb`` (which the host uses to write the file *and* put the
wording in force), and a cancelled dialog changes nothing and says nothing.

This is a ``wx.Panel`` for embedding in the Preferences hub (wired in sub-PR
1.5). It does not override ``AcceptsFocus`` (A11Y-TAB-1).
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.verbosity.channels import VISUAL_ALWAYS_ON_NAME, Channel
from quill.core.verbosity.history import AnnouncementHistory
from quill.core.verbosity.profiles import BUILTIN_PROFILES, DEFAULT_PROFILE, VerbosityProfile
from quill.core.verbosity.registry import VerbRegistry, default_registry
from quill.core.verbosity.storage import VerbosityCustomData
from quill.core.verbosity.working_state import VerbosityWorkingState
from quill.ui.accessible_group import GroupedRadioBox, describe_group
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["VerbosityPrefsPanel"]

_PROFILE_NAMES = ["Beginner", "Normal", "Expert", "Quiet"]
_VALIDATION_MODES = ["On button", "On focus", "Live"]


class VerbosityPrefsPanel(wx.Panel):
    """Embeddable verbosity preferences."""

    def __init__(
        self,
        parent: object,
        *,
        registry: VerbRegistry | None = None,
        announce_cb: Callable[[str], None] | None = None,
        custom: VerbosityCustomData | None = None,
        save_cb: Callable[[VerbosityCustomData], None] | None = None,
        history: AnnouncementHistory | None = None,
        profile: VerbosityProfile | None = None,
        profile_cb: Callable[[VerbosityProfile], None] | None = None,
        custom_disabled: bool = False,
        custom_disabled_cb: Callable[[bool], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._registry = registry or default_registry()
        self._announce = announce_cb or (lambda _m: None)
        self._verbs = self._registry.all()
        #: The customizations every sub-dialog reads and commits to.
        self._state = VerbosityWorkingState(custom)
        #: Persists (and puts in force) the working copy; may raise ``OSError``.
        self._save_cb = save_cb
        #: The live history when the host has one. Held for the panel's life
        #: either way: a new empty history per press showed nothing, every time.
        self._history = history if history is not None else AnnouncementHistory()
        self._profile_cb = profile_cb
        self._custom_disabled = custom_disabled
        self._custom_disabled_cb = custom_disabled_cb

        root = wx.BoxSizer(wx.VERTICAL)

        # Profile picker.
        self._profile = GroupedRadioBox(
            self, label="&Profile", choices=_PROFILE_NAMES, style=wx.RA_SPECIFY_COLS
        )
        self._profile.SetName("Verbosity profile")
        # The profile in force, not the factory one: opening on Normal while
        # Expert was live made the first thing the panel said untrue.
        current = profile.name if profile is not None else DEFAULT_PROFILE.name
        if current not in _PROFILE_NAMES:
            current = DEFAULT_PROFILE.name
        self._profile.SetSelection(_PROFILE_NAMES.index(current))
        root.Add(self._profile, 0, wx.EXPAND | wx.ALL, 8)

        # Channel mix. Visual is the always-on floor (checked + disabled).
        channel_box = wx.StaticBoxSizer(wx.HORIZONTAL, self, "Channels")
        self._channels: dict[str, wx.CheckBox] = {}
        # Spelled out, not f"&{name}": that gave Speech and Sound the same S
        # (which Safe Mode claimed a third time) and Visual the V Validation
        # owns, and an f-string is a label the access-key gate cannot read.
        # Visual carries none: it is always on, disabled, and a key that can
        # never press anything only takes a letter from a control that could.
        channel_labels = {
            "Speech": "&Speech",
            "Braille": "&Braille",
            "Sound": "So&und",
            "Visual": "Visual",
        }
        for name in ("Speech", "Braille", "Sound", "Visual"):
            cb = wx.CheckBox(channel_box.GetStaticBox(), label=channel_labels[name])
            describe_group(channel_box, cb)
            cb.SetValue(True)
            if name == "Visual":
                cb.Disable()
                cb.SetName(VISUAL_ALWAYS_ON_NAME)
            else:
                cb.SetName(f"{name} channel")
            self._channels[name] = cb
            channel_box.Add(cb, 0, wx.ALL, 6)
        root.Add(channel_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)

        # Validation mode + mastery.
        opts = wx.BoxSizer(wx.HORIZONTAL)
        opts.Add(
            wx.StaticText(self, label="&Validation:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6
        )
        self._validation = wx.Choice(self, choices=_VALIDATION_MODES)
        self._validation.SetName("Validation timing")
        self._validation.SetSelection(0)
        opts.Add(self._validation, 0, wx.RIGHT, 16)
        self._mastery = wx.CheckBox(self, label="Suggest &mastery step-downs")
        self._mastery.SetName("Mastery suggestions")
        self._mastery.SetValue(True)
        opts.Add(self._mastery, 0, wx.ALIGN_CENTER_VERTICAL)
        root.Add(opts, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

        # Tool buttons.
        tools = wx.BoxSizer(wx.HORIZONTAL)
        self._preview_btn = wx.Button(self, label="Preview &Lab...")
        self._history_btn = wx.Button(self, label="&History...")
        self._library_btn = wx.Button(self, label="&Templates...")
        self._safe_btn = wx.Button(self, label="S&afe Mode...")
        self._io_btn = wx.Button(self, label="Import / E&xport...")
        # Two siblings that were built, hardened and tested, and never given a
        # way in (list.md 12.3). The reachability gate found them on its first
        # run: seven of the nine verbosity dialogs opened from here and these
        # two opened from nowhere at all.
        # I, not P: P is the Profile group's (#4702 C103).
        self._qvp_btn = wx.Button(self, label="&Install Pack...")
        for b in (
            self._preview_btn,
            self._history_btn,
            self._library_btn,
            self._safe_btn,
            self._io_btn,
            self._qvp_btn,
        ):
            tools.Add(b, 0, wx.RIGHT, 6)
        root.Add(tools, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

        # Verb table: filter + master list + detail.
        root.Add(wx.StaticText(self, label="&Find a verb:"), 0, wx.LEFT | wx.TOP, 10)
        self._filter = wx.SearchCtrl(self)
        self._filter.SetName("Filter verbs")
        self._filter.SetHint("Filter by verb name or namespace")
        root.Add(self._filter, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 4)

        split = wx.BoxSizer(wx.HORIZONTAL)
        self._verb_list = wx.ListBox(self, style=wx.LB_SINGLE)
        self._verb_list.SetName("Verbs")
        set_spoken_name(self._verb_list, "Verbs")
        self._verb_list.SetMinSize(dip_size(self._verb_list, 220, 180))
        split.Add(self._verb_list, 1, wx.EXPAND | wx.RIGHT, 8)
        self._detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self._detail.SetName("Verb details")
        set_spoken_name(self._detail, "Verb details")
        self._detail.SetMinSize(dip_size(self._detail, 260, 180))
        split.Add(self._detail, 1, wx.EXPAND)
        root.Add(split, 1, wx.EXPAND | wx.ALL, 10)

        edit_row = wx.BoxSizer(wx.HORIZONTAL)
        self._edit_btn = wx.Button(self, label="&Edit announcement...")
        self._order_btn = wx.Button(self, label="Data &order...")
        # Beside the two per-verb editors, because that is what it is: the
        # chord editor overrides one verb's template for one chord.
        self._chord_btn = wx.Button(self, label="Per-&chord wording...")
        edit_row.Add(self._edit_btn, 0, wx.RIGHT, 6)
        edit_row.Add(self._order_btn, 0, wx.RIGHT, 6)
        edit_row.Add(self._chord_btn, 0)
        root.Add(edit_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self._status = wx.StaticText(self, label="")
        self._status.SetName("Verbosity status")
        root.Add(self._status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.SetSizer(root)

        self._profile.Bind(wx.EVT_RADIOBOX, lambda _e: self._on_profile())
        self._filter.Bind(wx.EVT_TEXT, lambda _e: self._repopulate())
        self._verb_list.Bind(wx.EVT_LISTBOX, lambda _e: self._on_verb())
        self._preview_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_preview())
        self._history_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_history())
        self._library_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_library())
        self._safe_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_safe_mode())
        self._io_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_import_export())
        self._edit_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_token_editor())
        self._order_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_data_order())
        self._chord_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_chord_editor())
        self._qvp_btn.Bind(wx.EVT_BUTTON, lambda _e: self._launch_qvp_install())

        self._repopulate()
        self._filter.SetFocus()  # power users come here first

    # -- state --------------------------------------------------------------

    @property
    def selected_profile(self):
        return BUILTIN_PROFILES[_PROFILE_NAMES[self._profile.GetSelection()]]

    def channel_mix(self) -> Channel:
        mix = Channel.VISUAL  # always-on floor
        if self._channels["Speech"].GetValue():
            mix |= Channel.SPEECH
        if self._channels["Braille"].GetValue():
            mix |= Channel.BRAILLE
        if self._channels["Sound"].GetValue():
            mix |= Channel.SOUND
        return mix

    @property
    def chord_overrides(self) -> dict[str, str]:
        """Per-chord template overrides, as they stand."""
        return self._state.chord_overrides

    @chord_overrides.setter
    def chord_overrides(self, overrides: dict[str, str]) -> None:
        self._state.set_chord_overrides(overrides)

    @property
    def custom(self) -> VerbosityCustomData:
        """The working customizations (what ``save_cb`` is handed)."""
        return self._state.data

    def _set_status(self, message: str, *, speak: bool = True) -> None:
        self._status.SetLabel(message)
        if message and speak:
            self._announce(message)

    def _commit(self, message: str, *, speak: bool = True) -> bool:
        """Persist the working copy, then report ``message`` -- or the failure.

        A failed save is always spoken, even for a commit that would otherwise
        be shown only: "it did not work" is never left to the status line.
        """
        if self._save_cb is not None:
            try:
                self._save_cb(self._state.data)
            except OSError as error:
                self._set_status(f"{message} Could not save it: {error}")
                return False
        self._set_status(message, speak=speak)
        self._on_verb()
        return True

    def _on_profile(self) -> None:
        profile = self.selected_profile
        if self._profile_cb is not None:
            self._profile_cb(profile)
        self._set_status(f"Profile {profile.name}. {profile.description}")

    def _filtered_verbs(self):
        needle = self._filter.GetValue().strip().lower()
        if not needle:
            return list(self._verbs)
        return [v for v in self._verbs if needle in v.id.lower() or needle in v.human_name.lower()]

    def _repopulate(self) -> None:
        self._visible = self._filtered_verbs()
        self._verb_list.Clear()
        for verb in self._visible:
            self._verb_list.Append(f"{verb.human_name}  ({verb.id})")
        if self._visible:
            self._verb_list.SetSelection(0)
            self._on_verb()
        else:
            self._detail.SetValue("")

    def _selected_verb(self):
        index = self._verb_list.GetSelection()
        if index < 0 or index >= len(self._visible):
            return None
        return self._visible[index]

    def _on_verb(self) -> None:
        verb = self._selected_verb()
        if verb is None:
            return
        tokens = ", ".join(f"{{{t.name}}}" for t in verb.supported_tokens) or "(none)"
        # What the user saved, when they saved something: the pane used to show
        # the built-in wording alone, so a saved edit looked like a lost one.
        yours = (
            f"yours: {self._state.template_for(verb)}\n"
            if self._state.has_custom_template(verb)
            else ""
        )
        order = self._state.order_for(verb)
        order_line = f"\nfield order: {', '.join(order.fields)}" if order is not None else ""
        self._detail.SetValue(
            f"{verb.human_name}\nid: {verb.id}\nfires when: {verb.firing_context}\n"
            f"severity: {verb.severity.value}\n{yours}default: {verb.default_template}\n"
            f"tokens: {tokens}{order_line}"
        )

    def _top_window(self) -> object:
        return self.GetTopLevelParent()

    # -- launchers (lazy imports to keep the panel light) -------------------

    def _chords_for(self, verb_id: str | None = None) -> dict[str, str]:
        """``{chord: verb id}`` with the live keymap folded in; one verb's if named."""
        from quill.core.keymap import load_keymap
        from quill.core.verbosity.chords import chord_verbs

        try:
            keymap = load_keymap()
        except OSError:
            # An unreadable keymap costs the rebindable chords, not the dialog.
            keymap = None
        pairs = chord_verbs(keymap, known_verbs={verb.id for verb in self._verbs})
        if verb_id is None:
            return pairs
        return {chord: verb for chord, verb in pairs.items() if verb == verb_id}

    def _launch_preview(self) -> None:
        from quill.core.verbosity.engine import VerbosityEngine
        from quill.ui.verbosity_preview_lab import VerbosityPreviewLabDialog

        # The wording as customized, unless Safe Mode has it switched off: a
        # preview of the built-ins would preview something the user will not hear.
        data = self._state.data
        engine = VerbosityEngine(
            self._registry,
            self.selected_profile,
            per_verb_templates=None if self._custom_disabled else dict(data.per_verb_overrides),
            per_chord_templates=None if self._custom_disabled else dict(data.per_chord_overrides),
        )
        VerbosityPreviewLabDialog(self._top_window(), engine, announce_cb=self._announce).show()

    def _launch_history(self) -> None:
        from quill.ui.verbosity_history import VerbosityHistoryDialog

        VerbosityHistoryDialog(self._top_window(), self._history, announce_cb=self._announce).show()

    def _launch_library(self) -> None:
        from quill.ui.verbosity_library import VerbosityLibraryDialog

        VerbosityLibraryDialog(
            self._top_window(),
            self._state.library,
            announce_cb=self._announce,
            install_qvp=self._launch_qvp_install,
        ).show()
        if self._state.sync_library():
            # Shown, not spoken: the library said each save, rename and delete
            # as it happened. Only a failure to keep them is news.
            self._commit("Saved templates updated.", speak=False)

    def _export_current(self) -> str | None:
        from quill.ui.verbosity_import_export import export_profile_with_picker

        return export_profile_with_picker(self._top_window(), self._current_profile())

    def _current_profile(self):
        return self._state.as_profile(self.selected_profile.name, self.channel_mix())

    def _launch_safe_mode(self) -> None:
        from quill.ui import verbosity_safe_mode as safe
        from quill.ui.verbosity_safe_mode import VerbositySafeModeDialog

        dialog = VerbositySafeModeDialog(
            self._top_window(),
            announce_cb=self._announce,
            export_cb=self._export_current,
            custom_disabled=self._custom_disabled,
        )
        dialog.show()
        action = dialog.action
        if action in (safe.ACTION_DISABLE_CUSTOM, safe.ACTION_ENABLE_CUSTOM):
            self._set_custom_disabled(action == safe.ACTION_DISABLE_CUSTOM)
        elif action == safe.ACTION_RESTORE_BUILTIN:
            self._commit(self._state.restore_builtin())
        elif action in (safe.ACTION_RESET_VERB, safe.ACTION_RESET_CHORD):
            verb = self._selected_verb()
            if verb is None:
                self._set_status("Select a verb first, then reset it.")
            elif action == safe.ACTION_RESET_VERB:
                self._commit(self._state.reset_verb(verb))
            else:
                self._commit(self._state.reset_chords_for(verb, self._chords_for(verb.id)))
        # ``None`` (closed) and ``export`` (already reported) change nothing.

    def _set_custom_disabled(self, disabled: bool) -> None:
        self._custom_disabled = disabled
        if self._custom_disabled_cb is not None:
            self._custom_disabled_cb(disabled)
        self._set_status(
            "Custom verbosity is off. Built-in announcements are in use until you turn it "
            "back on from Safe Mode."
            if disabled
            else "Custom verbosity is back on."
        )

    def _launch_import_export(self) -> None:
        from quill.ui.verbosity_import_export import VerbosityImportExportDialog

        dialog = VerbosityImportExportDialog(
            self._top_window(), self._current_profile(), announce_cb=self._announce
        )
        dialog.show()
        imported = dialog.imported
        if imported is None:
            return
        for name in ("Speech", "Braille", "Sound"):
            self._channels[name].SetValue(Channel[name.upper()] in imported.channels)
        if imported.base in _PROFILE_NAMES and imported.base != self.selected_profile.name:
            self._profile.SetSelection(_PROFILE_NAMES.index(imported.base))
            if self._profile_cb is not None:
                self._profile_cb(self.selected_profile)
        self._commit(self._state.adopt_profile(imported))

    def _launch_token_editor(self) -> None:
        verb = self._selected_verb()
        if verb is None:
            return
        from quill.ui.verbosity_token_editor import VerbosityTokenEditorDialog

        dialog = VerbosityTokenEditorDialog(
            self._top_window(),
            verb,
            template=self._state.template_for(verb),
            announce_cb=self._announce,
        )
        dialog.show()
        if dialog.template is not None:
            self._commit(self._state.set_template(verb, dialog.template))

    def _launch_chord_editor(self) -> None:
        """Reword a verb for one chord (verbosity §16).

        Not verb-scoped like the token editor beside it: the whole point of a
        per-chord override is that the *key* is the thing being distinguished,
        so the dialog opens on the full chord list with the live keymap folded
        in.
        """
        from quill.ui.verbosity_chord_editor import VerbosityChordEditorDialog

        # ``quill.core.verbosity.chords`` supplies the map (see ``_chords_for``).
        pairs = self._chords_for()
        if not pairs:
            self._set_status("No chord-fired verbs to reword.")
            return

        dialog = VerbosityChordEditorDialog(
            self._top_window(),
            pairs,
            overrides=self._state.chord_overrides,
            registry=self._registry,
            announce_cb=self._announce,
        )
        dialog.show()
        if dialog.overrides is not None:
            self._commit(self._state.set_chord_overrides(dialog.overrides))

    def _launch_qvp_install(self) -> None:
        """Install a ``.qvp.json`` verbosity pack (verbosity §21).

        The pack's accepted templates join the template library, and the ids
        installed so far are handed back in so a second install of the same
        pack is reported as the collision it is. Cancel installs nothing: the
        dialog keeps a preview result either way, so it is the *return code*
        that says the user pressed Install.
        """
        from quill.ui.verbosity_qvp_install import VerbosityQvpInstallDialog

        dialog = VerbosityQvpInstallDialog(
            self._top_window(),
            installed_template_ids=self._state.installed_pack_ids,
            announce_cb=self._announce,
        )
        if dialog.show() != wx.ID_OK or dialog.result is None:
            return
        self._commit(self._state.install_pack(dialog.result))

    def _launch_data_order(self) -> None:
        verb = self._selected_verb()
        order = self._state.order_for(verb) if verb is not None else None
        if verb is None or order is None or verb.default_data_order is None:
            self._set_status("This verb has no reorderable fields.")
            return
        from quill.ui.verbosity_data_order import VerbosityDataOrderDialog

        dialog = VerbosityDataOrderDialog(
            self._top_window(),
            order,
            default_fields=verb.default_data_order.fields,
            announce_cb=self._announce,
        )
        dialog.show()
        if dialog.order is not None:
            self._commit(self._state.set_order(verb, dialog.order))
