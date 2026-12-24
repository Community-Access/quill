"""Social safety dialogs."""

from __future__ import annotations

import wx

from quill.apps.social.model import now_ms
from quill.apps.social.services import moderation as moderation_svc
from quill.apps.social.services.moderation import Filter, MuteBlock
from quill.apps.social.services.plugins import PluginManifest
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

# The management UI persists plugin manifests (identity + permissions) under its
# own document kind; the registry itself only persists per-plugin state (PRD 34).
PLUGIN_MANIFEST_KIND = "plugin_manifest"

# Quiet-hours windows are per account and separate from a NotificationPolicy,
# which only records whether a category is suppressed during them (PRD 25.2).
QUIET_HOURS_KIND = "notification_quiet_hours"


# -- small accessibility helpers ----------------------------------------------


def _label(parent: wx.Window, sizer: wx.Sizer, text: str) -> None:
    """Add a visible field label to ``sizer`` (PRD 6.5, names are never implied)."""
    sizer.Add(wx.StaticText(parent, label=text), 0, wx.LEFT | wx.TOP, 6)


def _named(ctrl: wx.Window, name: str) -> wx.Window:
    """Give ``ctrl`` an explicit accessible name and return it."""
    ctrl.SetName(name)
    return ctrl


def _report_list(parent: wx.Window, name: str, columns: list[tuple[str, int]]) -> wx.ListCtrl:
    """A single-selection report list with named columns for a screen reader."""
    lc = wx.ListCtrl(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
    lc.SetHelpText("Select an entry to review or change it.")
    lc.SetName(name)
    set_spoken_name(lc, name)  # SetName alone is never spoken on Windows
    for i, (title, width) in enumerate(columns):
        lc.InsertColumn(i, title, width=width)
    return lc


def _yes_no(value: bool) -> str:
    return "Yes" if value else "No"


def _parse_hhmm(text: str) -> int | None:
    """Parse ``HH:MM`` into a minute-of-day (0-1439); return None if invalid/empty."""
    text = text.strip()
    if not text:
        return None
    parts = text.split(":")
    if len(parts) != 2:
        return None
    try:
        hours, minutes = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (0 <= hours < 24 and 0 <= minutes < 60):
        return None
    return hours * 60 + minutes


def _fmt_hhmm(minutes: int | None) -> str:
    if minutes is None:
        return ""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


# -- plugin manifest persistence (PRD 34) -------------------------------------


def save_plugin_manifest(store, manifest: PluginManifest) -> PluginManifest:
    """Persist a plugin manifest so the manager can list it after a restart."""
    store.put_document(PLUGIN_MANIFEST_KIND, manifest.id, manifest.to_dict())
    return manifest


def load_plugin_manifests(store) -> list[PluginManifest]:
    return [PluginManifest.from_dict(d) for d in store.list_documents(PLUGIN_MANIFEST_KIND)]


# -- quiet-hours persistence (PRD 25.2) ---------------------------------------


def save_quiet_hours(store, account_id: str, start: int | None, end: int | None) -> None:
    store.put_document(QUIET_HOURS_KIND, account_id or "global", {"start": start, "end": end})


def load_quiet_hours(store, account_id: str) -> tuple[int | None, int | None]:
    doc = store.get_document(QUIET_HOURS_KIND, account_id or "global") or {}
    return doc.get("start"), doc.get("end")


# -- filter editor (PRD 27.2) -------------------------------------------------

# The named criteria fields a filter can carry, paired with their control names.
_CRITERIA_FIELDS = (
    ("text", "Text contains"),
    ("regex", "Regular expression"),
    ("author", "Author handle"),
    ("network", "Network"),
    ("post_type", "Post type (post/reply/quote/repost)"),
    ("language", "Language code"),
    ("moderation_label", "Moderation label"),
)


class FilterEditorDialog(wx.Dialog):
    """Create or edit one local content filter (PRD 27.2).

    Exposes ``result_filter`` (a :class:`Filter`) once the user accepts; when
    editing, the original ``filter_id`` and creation time are preserved so the
    saved record updates in place rather than forking.
    """

    def __init__(self, parent: wx.Window, filter: Filter | None = None) -> None:
        super().__init__(
            parent,
            title="Edit Filter" if filter else "New Filter",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._source = filter
        self.result_filter: Filter | None = None

        sizer = wx.BoxSizer(wx.VERTICAL)

        _label(self, sizer, "Filter name:")
        self.name = wx.TextCtrl(self)
        self.name.SetName("Filter name")
        self.name.SetHelpText("Choose a name that identifies this filter.")
        if filter:
            self.name.SetValue(filter.name)
        sizer.Add(self.name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        _label(self, sizer, "Match criteria (leave a field blank to ignore it):")
        self._criteria: dict[str, wx.TextCtrl] = {}
        criteria = filter.criteria if filter else {}
        for key, label_text in _CRITERIA_FIELDS:
            _label(self, sizer, label_text + ":")
            ctrl = wx.TextCtrl(self)
            ctrl.SetName(label_text)
            ctrl.SetHelpText("Enter a value to match for this criterion.")
            existing = criteria.get(key)
            if existing is not None:
                ctrl.SetValue(str(existing))
            sizer.Add(ctrl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
            self._criteria[key] = ctrl

        _label(self, sizer, "Action:")
        self.action = wx.Choice(self, choices=list(moderation_svc.ACTIONS))
        self.action.SetName("Action")
        self.action.SetHelpText("Choose how Social handles matching items.")
        self.action.SetStringSelection(filter.action if filter else "hide")
        if self.action.GetSelection() == wx.NOT_FOUND:
            self.action.SetSelection(0)
        sizer.Add(self.action, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self.enabled = wx.CheckBox(self, label="Filter enabled")
        self.enabled.SetName("Filter enabled")
        self.enabled.SetValue(filter.enabled if filter else True)
        self.enabled.SetHelpText(
            "Turns this filter on. Clear it to keep the filter saved but stop it "
            "hiding or warning about anything until you turn it back on."
        )
        sizer.Add(self.enabled, 0, wx.ALL, 6)

        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.name.SetFocus()

    def build_filter(self) -> Filter:
        """Assemble a :class:`Filter` from the current field values."""
        criteria: dict[str, str] = {}
        for key, ctrl in self._criteria.items():
            value = ctrl.GetValue().strip()
            if value:
                criteria[key] = value
        base = self._source
        return Filter(
            filter_id=base.filter_id if base else Filter().filter_id,
            name=self.name.GetValue().strip(),
            criteria=criteria,
            action=self.action.GetStringSelection() or "hide",
            enabled=self.enabled.GetValue(),
            created=base.created if base else now_ms(),
        )

    def _on_ok(self, _event: wx.CommandEvent) -> None:
        self.result_filter = self.build_filter()
        self.EndModal(wx.ID_OK)


# -- safety center (PRD 27.1) -------------------------------------------------

_MUTEBLOCK_KINDS = ("mute", "block", "domain_block")
_MUTEBLOCK_SCOPES = ("all", "timeline", "notifications", "conversation")


class SafetyCenterDialog(wx.Dialog):
    """The Unified Safety Center: filters, live preview, mutes, and blocks (PRD 27.1)."""

    def __init__(self, parent: wx.Window, store) -> None:
        super().__init__(
            parent,
            title="Safety Center",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.store = store
        self._filters: list[Filter] = []
        self._muteblocks: list[MuteBlock] = []

        sizer = wx.BoxSizer(wx.VERTICAL)

        _label(self, sizer, "Overview:")
        self.summary = _named(wx.StaticText(self, label=""), "Safety center overview")
        sizer.Add(self.summary, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        _label(self, sizer, "Local filters:")
        self.filter_list = _report_list(
            self,
            "Filters",
            [("Name", 160), ("Criteria", 220), ("Action", 110), ("Enabled", 70)],
        )
        sizer.Add(self.filter_list, 1, wx.EXPAND | wx.ALL, 6)

        frow = wx.BoxSizer(wx.HORIZONTAL)
        self.add_btn = wx.Button(self, label="Add filter")
        self.add_btn.SetName("Add filter")
        self.add_btn.SetHelpText("Create a filter.")
        self.edit_btn = wx.Button(self, label="Edit filter")
        self.edit_btn.SetName("Edit filter")
        self.edit_btn.SetHelpText("Change the selected filter.")
        self.del_btn = wx.Button(self, label="Delete filter")
        self.del_btn.SetName("Delete filter")
        self.del_btn.SetHelpText("Delete the selected filter.")
        for btn in (self.add_btn, self.edit_btn, self.del_btn):
            frow.Add(btn, 0, wx.RIGHT, 6)
        sizer.Add(frow, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        _label(self, sizer, "Preview against cached posts:")
        self.preview = _named(wx.StaticText(self, label=""), "Filter preview")
        sizer.Add(self.preview, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        _label(self, sizer, "Mutes and blocks:")
        self.mb_list = _report_list(
            self,
            "Mutes and blocks",
            [("Target", 200), ("Kind", 110), ("Scope", 120)],
        )
        sizer.Add(self.mb_list, 1, wx.EXPAND | wx.ALL, 6)

        mrow = wx.BoxSizer(wx.HORIZONTAL)
        mrow.Add(wx.StaticText(self, label="Target:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.mb_target = wx.TextCtrl(self)
        self.mb_target.SetName("Mute or block target")
        self.mb_target.SetHelpText("Enter the account to mute or block.")
        mrow.Add(self.mb_target, 1, wx.RIGHT, 6)
        mrow.Add(wx.StaticText(self, label="Kind:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.mb_kind = wx.Choice(self, choices=list(_MUTEBLOCK_KINDS))
        self.mb_kind.SetName("Mute or block kind")
        self.mb_kind.SetHelpText("Choose whether to mute or block the account.")
        self.mb_kind.SetSelection(0)
        mrow.Add(self.mb_kind, 0, wx.RIGHT, 6)
        mrow.Add(wx.StaticText(self, label="Scope:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.mb_scope = wx.Choice(self, choices=list(_MUTEBLOCK_SCOPES))
        self.mb_scope.SetName("Mute or block scope")
        self.mb_scope.SetHelpText("Choose where this mute or block applies.")
        self.mb_scope.SetSelection(0)
        mrow.Add(self.mb_scope, 0, wx.RIGHT, 6)
        self.mb_add = wx.Button(self, label="Add")
        self.mb_add.SetName("Add mute or block")
        self.mb_add.SetHelpText("Apply the selected action to the account.")
        self.mb_remove = wx.Button(self, label="Remove")
        self.mb_remove.SetName("Remove mute or block")
        self.mb_remove.SetHelpText("Remove the selected mute or block.")
        mrow.Add(self.mb_add, 0, wx.RIGHT, 6)
        mrow.Add(self.mb_remove, 0)
        sizer.Add(mrow, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        sizer.Add(self.CreateButtonSizer(wx.CLOSE), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, escape_id=wx.ID_CLOSE)
        self.SetSize(dip_size(self, 680, 720))

        self.add_btn.Bind(wx.EVT_BUTTON, self._on_add_filter)
        self.edit_btn.Bind(wx.EVT_BUTTON, self._on_edit_filter)
        self.del_btn.Bind(wx.EVT_BUTTON, self._on_delete_filter)
        self.filter_list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._update_preview())
        self.filter_list.Bind(wx.EVT_LIST_ITEM_FOCUSED, lambda _e: self._update_preview())
        self.mb_add.Bind(wx.EVT_BUTTON, self._on_add_muteblock)
        self.mb_remove.Bind(wx.EVT_BUTTON, self._on_remove_muteblock)
        self.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE), id=wx.ID_CLOSE)

        self.reload()

    # -- data -----------------------------------------------------------------

    def reload(self) -> None:
        self._filters = moderation_svc.load_filters(self.store)
        self._muteblocks = moderation_svc.load_muteblocks(self.store)
        self._render_filters()
        self._render_muteblocks()
        self._update_summary()
        self._update_preview()

    def _render_filters(self) -> None:
        self.filter_list.DeleteAllItems()
        for i, flt in enumerate(self._filters):
            crit = ", ".join(f"{k}={v}" for k, v in flt.criteria.items()) or "(none)"
            self.filter_list.InsertItem(i, flt.name or "(unnamed)")
            self.filter_list.SetItem(i, 1, crit)
            self.filter_list.SetItem(i, 2, flt.action)
            self.filter_list.SetItem(i, 3, _yes_no(flt.enabled))

    def _render_muteblocks(self) -> None:
        self.mb_list.DeleteAllItems()
        for i, mb in enumerate(self._muteblocks):
            self.mb_list.InsertItem(i, mb.target or "(none)")
            self.mb_list.SetItem(i, 1, mb.kind)
            self.mb_list.SetItem(i, 2, mb.scope)

    def _update_summary(self) -> None:
        summary = moderation_svc.safety_center_summary(
            filters=self._filters, muteblocks=self._muteblocks
        )
        self.summary.SetLabel(
            f"Filters: {summary['filters']}   Muted: {summary['muted']}   "
            f"Blocked: {summary['blocked']}   Blocked domains: "
            f"{summary['blocked_domains']}"
        )

    def _selected_filter(self) -> Filter | None:
        idx = self.filter_list.GetFirstSelected()
        if 0 <= idx < len(self._filters):
            return self._filters[idx]
        return None

    def preview_counts(self, flt: Filter) -> tuple[int, int, int]:
        """Return (hidden, warned, total) if ``flt`` ran over cached posts (PRD 27.2).

        The filter is previewed as if enabled so the effect is visible even while
        a user is still deciding whether to switch it on.
        """
        items = self.store.list_items()
        probe = Filter(
            filter_id=flt.filter_id,
            name=flt.name,
            criteria=dict(flt.criteria),
            action=flt.action,
            enabled=True,
        )
        outcomes = moderation_svc.apply_filters(items, [probe])
        hidden = sum(1 for o in outcomes if o.hidden)
        warned = sum(1 for o in outcomes if o.warned)
        return hidden, warned, len(items)

    def _update_preview(self) -> None:
        flt = self._selected_filter()
        if flt is None:
            self.preview.SetLabel("Select a filter to preview its effect.")
            return
        hidden, warned, total = self.preview_counts(flt)
        self.preview.SetLabel(
            f"'{flt.name or 'unnamed'}' would hide {hidden} and warn/collapse "
            f"{warned} of {total} cached posts."
        )

    # -- filter events --------------------------------------------------------

    def _on_add_filter(self, _event: wx.CommandEvent) -> None:
        dlg = FilterEditorDialog(self)
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_filter:
            moderation_svc.save_filter(self.store, dlg.result_filter)
            self.reload()
        dlg.Destroy()

    def _on_edit_filter(self, _event: wx.CommandEvent) -> None:
        flt = self._selected_filter()
        if flt is None:
            return
        dlg = FilterEditorDialog(self, filter=flt)
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_filter:
            moderation_svc.save_filter(self.store, dlg.result_filter)
            self.reload()
        dlg.Destroy()

    def _on_delete_filter(self, _event: wx.CommandEvent) -> None:
        flt = self._selected_filter()
        if flt is None:
            return
        moderation_svc.delete_filter(self.store, flt.filter_id)
        self.reload()

    # -- mute/block events ----------------------------------------------------

    def _on_add_muteblock(self, _event: wx.CommandEvent) -> None:
        target = self.mb_target.GetValue().strip()
        if not target:
            return
        mb = MuteBlock(
            target=target,
            kind=self.mb_kind.GetStringSelection() or "mute",
            scope=self.mb_scope.GetStringSelection() or "all",
        )
        moderation_svc.save_muteblock(self.store, mb)
        self.mb_target.SetValue("")
        self.reload()

    def _on_remove_muteblock(self, _event: wx.CommandEvent) -> None:
        idx = self.mb_list.GetFirstSelected()
        if 0 <= idx < len(self._muteblocks):
            moderation_svc.delete_muteblock(self.store, self._muteblocks[idx].muteblock_id)
            self.reload()


# -- notification policies (PRD 25) -------------------------------------------

# (attribute, label) for each boolean channel a policy exposes.
