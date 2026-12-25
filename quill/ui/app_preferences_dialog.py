"""A small, generic Preferences dialog (Ctrl+,) for the standalone companion
apps (Quill Radio, QUILL Cast) -- a short list of app-level startup toggles
(Resume on Launch, Check for Updates on Startup, ...). Each app supplies its
own checkbox specs and applies the returned values back to its own settings
store; this dialog holds no app-specific knowledge.

**Specs can name a group** (list.md 8.1). Anything that names one is drawn
inside a labelled ``wx.StaticBox``, in first-appearance order, after the
ungrouped run. That is what stops twenty toggles reading as twenty unrelated
facts -- and a static box is a real grouping control, so a screen reader
announces the group on entering it rather than leaving somebody to infer it
from the order. An app that names no group gets exactly the layout it had
before groups existed, control for control.

**An app can also name categories** (:class:`PreferenceCategory`). Then the
dialog is a category list on the left (a ``wx.Listbook`` named "Preferences
categories", where focus starts) and one page at a time beside it, the way
Weather's and Capture's settings are laid out; each spec's ``category`` picks
its page, and groups are drawn within it. Ctrl+Tab and Ctrl+Shift+Tab (or
Ctrl+Page Down and Ctrl+Page Up) move between categories from anywhere, focus
landing on the page's first control, with nothing announced -- the reader says
the control and its box. ``initial_category`` opens on a page and
``category`` says which page was showing when the dialog closed, so an app
can remember it. A category's ``build`` adds controls no spec describes.

**The returned lists stay in spec order regardless of the layout.** Callers
unpack by position, so a grouped arrangement that reordered its results would
silently and completely corrupt somebody's settings.

**Find a setting reaches beyond the dialog** (qc.md X-01). An app passes its
declarative settings index as ``declared``: rows with a ``key`` matching one
of this dialog's specs focus that control; rows that live elsewhere (the main
window, another dialog) close Preferences and call ``go_elsewhere`` once it
has gone. Leaving that way keeps any change already made here -- the dialog
returns its values as if OK were pressed -- and leaves nothing unsaved behind;
with nothing changed it returns ``None`` like Cancel.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from quill.ui.app_preferences_categories import CategoryPages, PreferenceCategory

if TYPE_CHECKING:
    from quill.core.settings_finder import SettingEntry

__all__ = [
    "PreferenceAction",
    "PreferenceCategory",
    "PreferenceCheckbox",
    "PreferenceChoice",
    "PreferenceText",
    "PreferencesDialog",
]


@dataclass(slots=True)
class PreferenceCheckbox:
    """One checkbox: the visible label, its accessible name, and the
    starting value. ``name`` carries the ``&`` mnemonic; ``help_text`` is the
    fuller accessible description set via ``SetName`` and ``SetHelpText``."""

    name: str
    help_text: str
    value: bool
    #: Which labelled box this belongs in; empty for the ungrouped
    #: run at the top of the dialog.
    group: str = ""
    #: False shows the box greyed out with its value kept -- for a setting this
    #: copy of the app cannot honour (a portable copy does not change the
    #: computer it visits). ``help_text`` must then say why.
    enabled: bool = True
    #: The :class:`~quill.core.settings_finder.SettingEntry` key this row is,
    #: so Find a setting can name it by its declared label and aliases.
    key: str = ""
    #: Which category page this row is drawn on, when the dialog has
    #: categories (:class:`PreferenceCategory`); empty for the first page.
    category: str = ""


@dataclass(slots=True)
class PreferenceAction:
    """One utility button (e.g. Quill Radio's "Reset All Stations' Sound
    Enhancements..."): ``name`` carries the ``&`` mnemonic and is the visible
    label, ``help_text`` is the accessible description, ``on_click`` fires
    immediately on click -- independent of Save/Cancel, so it neither waits
    on nor is bundled with whatever else this Preferences visit is editing."""

    name: str
    help_text: str
    on_click: Callable[[], None]
    #: Which labelled box this belongs in; empty for the ungrouped
    #: run at the top of the dialog.
    group: str = ""
    #: The :class:`~quill.core.settings_finder.SettingEntry` key this row is,
    #: so Find a setting can name it by its declared label and aliases.
    key: str = ""
    #: Which category page this row is drawn on, when the dialog has
    #: categories (:class:`PreferenceCategory`); empty for the first page.
    category: str = ""


@dataclass(slots=True)
class PreferenceText:
    """One labeled single-line text field: for a free-form value a checkbox or
    a closed choice can't hold (e.g. Quill Radio's "What's Playing"
    announcement template). ``name`` is the field's label (with its ``&``
    mnemonic), ``help_text`` the fuller accessible description, ``value`` the
    starting text."""

    name: str
    help_text: str
    value: str
    #: Which labelled box this belongs in; empty for the ungrouped
    #: run at the top of the dialog.
    group: str = ""
    #: The :class:`~quill.core.settings_finder.SettingEntry` key this row is,
    #: so Find a setting can name it by its declared label and aliases.
    key: str = ""
    #: Which category page this row is drawn on, when the dialog has
    #: categories (:class:`PreferenceCategory`); empty for the first page.
    category: str = ""


@dataclass(slots=True)
class PreferenceChoice:
    """One labeled combo box row: for a small closed set of options a
    checkbox can't represent (e.g. Radio's "When closing the window").
    ``name`` is the row's own label (no mnemonic collision with the
    checkboxes since it labels a Choice, not a button); ``help_text`` is the
    fuller accessible description."""

    name: str
    help_text: str
    options: list[str]
    selected_index: int
    #: Which labelled box this belongs in; empty for the ungrouped
    #: run at the top of the dialog.
    group: str = ""
    #: The :class:`~quill.core.settings_finder.SettingEntry` key this row is,
    #: so Find a setting can name it by its declared label and aliases.
    key: str = ""
    #: Which category page this row is drawn on, when the dialog has
    #: categories (:class:`PreferenceCategory`); empty for the first page.
    category: str = ""
    #: Drawn after the group's check boxes rather than before them, for a box
    #: led by the check box that switches the rest on (Radio's dial tuning).
    after_checks: bool = False


class PreferencesDialog(CategoryPages):
    """Returns ``(checkbox_values, choice_indices, text_values)`` -- each a
    list in the same order as the input specs (``text_values`` is empty when no
    text fields were supplied) -- or ``None`` on Cancel."""

    def __init__(
        self,
        parent: object,
        *,
        app_title: str,
        checkboxes: list[PreferenceCheckbox],
        choices: list[PreferenceChoice] | None = None,
        texts: list[PreferenceText] | None = None,
        actions: list[PreferenceAction] | None = None,
        announce_cb: Callable[[str], None] | None = None,
        declared: list[SettingEntry] | None = None,
        go_elsewhere: Callable[[SettingEntry], None] | None = None,
        categories: list[PreferenceCategory] | None = None,
        initial_category: str = "",
    ) -> None:
        import wx

        self._wx = wx
        #: Each keyed spec's control, for Find a setting's declared rows.
        self.controls_by_key: dict[str, Any] = {}
        self._go_elsewhere = go_elsewhere
        self._after_close: Callable[[], None] | None = None
        #: The declared setting Find a setting left for, if it did.
        self.left_for: SettingEntry | None = None
        self._announce = announce_cb or (lambda _m: None)
        self._result: tuple[list[bool], list[int], list[str]] | None = None
        self._action_buttons: list[Any] = []

        self.dialog = wx.Dialog(
            parent, title=f"{app_title} Preferences", style=wx.DEFAULT_DIALOG_STYLE
        )
        root = wx.BoxSizer(wx.VERTICAL)

        # Slots, so every returned list stays in *spec* order however the boxes
        # are arranged on screen. A caller unpacks by position.
        self._choice_controls: list[Any] = [None] * len(choices or [])
        self._choice_user_changed: set[int] = set()
        self._checks: list[Any] = [None] * len(checkboxes)
        self._text_controls: list[Any] = [None] * len(texts or [])

        specs = (choices, checkboxes, texts, actions)
        #: The category list (a ``wx.Listbook``), or None for one plain page.
        self.book: Any = None
        #: The category page showing now, by name; empty without categories.
        self.category = ""
        self._category_names: list[str] = []
        if categories:
            self._build_categories(root, categories, initial_category, *specs)
        else:
            self._add_rows(root, self.dialog, None, *specs)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        # No access keys on OK and Cancel (GATE-14): Enter and Escape are theirs.
        save_btn = wx.Button(self.dialog, wx.ID_OK, "OK")
        save_btn.SetHelpText("Keep every change and close Preferences.")
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText(
            "Close Preferences without keeping the changes. Escape does the same."
        )
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self.dialog, cancel_btn, modeless=False)
        btn_row.AddStretchSpacer()
        btn_row.Add(save_btn, 0, wx.RIGHT, 6)
        btn_row.Add(cancel_btn)
        root.Add(btn_row, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        root.Fit(self.dialog)
        save_btn.Bind(wx.EVT_BUTTON, self._on_save)
        self._capture_result()
        self._initial, self._result = self._result, None
        if declared:
            from quill.ui.preferences_search import declare_settings

            declare_settings(
                self.dialog,
                declared,
                self._leave_for,
                control_for=lambda entry: self.controls_by_key.get(entry.key),
            )
        if self.book is not None:
            # With categories, focus starts in Find a setting (first_focus), so
            # the field exists now; the show path reuses it rather than adding one.
            from quill.ui.preferences_search import install_preferences_search

            install_preferences_search(self.dialog, announce=self._announce)

    def _add_group_choices(
        self,
        sizer: Any,
        parent: Any,
        choices: Any,
        group: str,
        *,
        after_checks: bool,
        mine: Callable[[Any], bool] = lambda _spec: True,
    ) -> int:
        drawn = 0
        for index, choice_spec in enumerate(choices or []):
            late = bool(getattr(choice_spec, "after_checks", False))
            if choice_spec.group != group or late != after_checks or not mine(choice_spec):
                continue
            choice = self._add_choice(sizer, parent, choice_spec)
            choice.Bind(
                self._wx.EVT_CHOICE,
                lambda _event, choice_index=index: self._choice_user_changed.add(choice_index),
            )
            self._choice_controls[index] = choice
            drawn += 1
        return drawn

    def _add_rows(
        self,
        root: Any,
        window: Any,
        category: str | None,
        choices: Any,
        checkboxes: Any,
        texts: Any,
        actions: Any,
        order: tuple[str, ...] = (),
    ) -> int:
        """Draw every spec on *category* (None: all of them) into *root*.

        Returns how many rows were drawn, so an empty category is left out.
        """

        def mine(spec: Any) -> bool:
            return category is None or str(getattr(spec, "category", "") or "") == category

        drawn = 0
        lists = (choices, checkboxes, texts, actions)
        found = self._group_order(
            *([spec for spec in specs or [] if mine(spec)] for specs in lists)
        )
        named = [group for group in order if group in found]
        for group in [""] + named + [group for group in found if group and group not in named]:
            sizer, parent_window = self._container(root, group, window)
            drawn += self._add_group_choices(
                sizer, parent_window, choices, group, after_checks=False, mine=mine
            )
            for index, check_spec in enumerate(checkboxes):
                if check_spec.group == group and mine(check_spec):
                    self._checks[index] = self._add_check(sizer, parent_window, check_spec)
                    drawn += 1
            drawn += self._add_group_choices(
                sizer, parent_window, choices, group, after_checks=True, mine=mine
            )
            for index, text_spec in enumerate(texts or []):
                if text_spec.group == group and mine(text_spec):
                    self._text_controls[index] = self._add_text(sizer, parent_window, text_spec)
                    drawn += 1
            for action_spec in actions or []:
                if action_spec.group == group and mine(action_spec):
                    self._action_buttons.append(self._add_action(sizer, parent_window, action_spec))
                    drawn += 1
        return drawn

    def leave_for(self, entry: SettingEntry) -> None:
        """Close Preferences and go to *entry*, which lives elsewhere.

        For a button that leads to the main window (QUILL Player's equalizer);
        exactly what Find a setting does for the same row.
        """
        self._leave_for(entry)

    def _leave_for(self, entry: SettingEntry) -> None:
        """Find a setting chose a setting outside this dialog: close, then go.

        Values already changed here are kept (returned as on OK) rather than
        silently dropped; an untouched dialog closes as Cancel would.
        """
        self._capture_result()
        changed = self._result != self._initial
        if not changed:
            self._result = None
        self.left_for = entry
        if self._go_elsewhere is not None:
            go = self._go_elsewhere
            self._after_close = lambda: go(entry)
        self.dialog.EndModal(self._wx.ID_OK if changed else self._wx.ID_CANCEL)

    # -- layout ---------------------------------------------------------------

    @staticmethod
    def _group_order(*spec_lists: Any) -> list[str]:
        """Group names in first-appearance order, ungrouped always first.

        First appearance rather than alphabetical: the caller wrote them in an
        order, and that order is a judgement about what somebody looks for
        first. Sorting would replace it with the alphabet.
        """
        seen: list[str] = [""]
        for specs in spec_lists:
            for spec in specs or []:
                group = str(getattr(spec, "group", "") or "")
                if group and group not in seen:
                    seen.append(group)
        return seen

    def _container(self, root: Any, group: str, window: Any = None) -> tuple[Any, Any]:
        """``(sizer to add into, window to parent controls to)`` for *group*.

        An ungrouped run goes straight onto the dialog, exactly as it did
        before groups existed, so an app that names no group is unaffected.
        Controls in a group are parented to the box itself rather than to the
        dialog: wxMSW walks the real parent chain when it reports a control's
        grouping, so parenting to the dialog would draw a box the screen
        reader never mentions.
        """
        wx = self._wx
        window = self.dialog if window is None else window
        if not group:
            return (root, window)
        box = wx.StaticBox(window, label=group)
        sizer = wx.StaticBoxSizer(box, wx.VERTICAL)
        root.Add(sizer, 0, wx.EXPAND | wx.ALL, 8)
        return (sizer, box)

    def _describe(self, control: Any, help_text: str) -> None:
        """One sentence, said two ways.

        ``SetName`` is what focus announces; ``SetHelpText`` is what F1
        answers. Different mechanisms, so both -- a control that names itself
        and then has nothing to say when asked is half a control.
        """
        control.SetName(help_text)
        control.SetHelpText(help_text)

    def _add_choice(self, sizer: Any, parent: Any, spec: PreferenceChoice) -> Any:
        wx = self._wx
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(parent, label=spec.name), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        choice = wx.Choice(parent, choices=list(spec.options))
        self._describe(choice, spec.help_text)
        choice.SetSelection(spec.selected_index)
        row.Add(choice, 1, wx.EXPAND)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        return self._keyed(spec, choice)

    def _keyed(self, spec: Any, control: Any) -> Any:
        if spec.key:
            self.controls_by_key[spec.key] = control
        return control

    def choice_selection(self, index: int) -> int:
        """The current selection index for one of the supplied choices."""
        return int(self._choice_controls[index].GetSelection())

    def choice_was_changed(self, index: int) -> bool:
        """Whether the user changed one of the supplied choices."""
        return index in self._choice_user_changed

    def set_choice_options(self, index: int, options: list[str], selected_index: int) -> None:
        """Replace one choice's options, for data that arrives after the dialog opens."""
        if not options:
            raise ValueError("A preference choice must have at least one option.")
        if not 0 <= selected_index < len(options):
            raise ValueError("selected_index must refer to an available option.")
        choice = self._choice_controls[index]
        choice.SetItems(options)
        choice.SetSelection(selected_index)

    def set_choice_selection(self, index: int, selected_index: int) -> None:
        choice = self._choice_controls[index]
        if not 0 <= selected_index < choice.GetCount():
            raise ValueError("selected_index must refer to an available option.")
        choice.SetSelection(selected_index)

    def text_value(self, index: int) -> str:
        """What one of the supplied text fields holds right now, saved or not."""
        return str(self._text_controls[index].GetValue())

    def set_choice_help_text(self, index: int, help_text: str) -> None:
        self._describe(self._choice_controls[index], help_text)

    def _add_check(self, sizer: Any, parent: Any, spec: PreferenceCheckbox) -> Any:
        check = self._wx.CheckBox(parent, label=spec.name)
        self._describe(check, spec.help_text)
        check.SetValue(spec.value)
        check.Enable(spec.enabled)
        sizer.Add(check, 0, self._wx.ALL, 8)
        return self._keyed(spec, check)

    def _add_text(self, sizer: Any, parent: Any, spec: PreferenceText) -> Any:
        wx = self._wx
        sizer.Add(wx.StaticText(parent, label=spec.name), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        text_ctrl = wx.TextCtrl(parent, value=spec.value)
        self._describe(text_ctrl, spec.help_text)
        sizer.Add(text_ctrl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        return self._keyed(spec, text_ctrl)

    def _add_action(self, sizer: Any, parent: Any, spec: PreferenceAction) -> Any:
        wx = self._wx
        button = wx.Button(parent, label=spec.name)
        self._describe(button, spec.help_text)
        button.Bind(wx.EVT_BUTTON, lambda _e, cb=spec.on_click: cb())
        sizer.Add(button, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        return self._keyed(spec, button)

    # -- results --------------------------------------------------------------

    def _capture_result(self) -> None:
        """Snapshot every control's value into ``self._result`` (the returned
        tuple). Split from :meth:`_on_save` so the capture is unit-testable
        without a live modal loop."""
        self._result = (
            [check.GetValue() for check in self._checks],
            [choice.GetSelection() for choice in self._choice_controls],
            [text.GetValue() for text in self._text_controls],
        )

    def _on_save(self, _event: object) -> None:
        self._capture_result()
        self.dialog.EndModal(self._wx.ID_OK)

    def _on_char_hook(self, event: object) -> None:
        """Enter is OK wherever it is pressed, except on a button (which is its
        own answer) and in a multi-line box (where it is a new line).

        Jeff (2026-09-29): after changing a dropdown in Quill Radio's
        Preferences, Enter did nothing -- the wx.Choice keeps the key on
        wxMSW instead of handing it to the default button.
        """
        wx = self._wx
        step = self._category_step(event)
        if step:
            self.go_to_category(self._category_names.index(self.category) + step)
            return
        code = event.GetKeyCode()
        if code not in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) or event.HasAnyModifiers():
            event.Skip()
            return
        focused = wx.Window.FindFocus()
        if isinstance(focused, wx.Button) or (
            isinstance(focused, wx.TextCtrl) and focused.IsMultiLine()
        ):
            event.Skip()
            return
        self._on_save(None)

    def show(self) -> tuple[list[bool], list[int], list[str]] | None:
        from quill.ui.dialog_contract import (
            apply_modal_ids,
            dialog_alive,
            focus_primary_control,
            show_modal_dialog,
        )

        self.dialog.CentreOnParent()
        self.dialog.Bind(self._wx.EVT_CHAR_HOOK, self._on_char_hook)
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK,
            affirmative_label="OK",
            cancel_id=self._wx.ID_CANCEL,
            escape_id=self._wx.ID_CANCEL,
        )

        primary_focus = self.first_focus()
        if primary_focus is None:
            primary_focus = focus_primary_control(self.dialog)
        else:
            self.dialog._quill_keep_initial_focus = True

        def _focus_primary() -> None:
            if primary_focus is not None and dialog_alive(self.dialog):
                set_focus = getattr(primary_focus, "SetFocus", None)
                if callable(set_focus):
                    set_focus()

        call_after = getattr(self._wx, "CallAfter", None)
        if callable(call_after):
            call_after(_focus_primary)
        else:
            _focus_primary()
        try:
            answer = show_modal_dialog(
                self.dialog, f"{self.dialog.GetTitle()}", announce=self._announce
            )
            return self._result if answer == self._wx.ID_OK else None
        finally:
            self.dialog.Destroy()
            if self._after_close is not None:
                self._wx.CallAfter(self._after_close)
