"""Accessible management dialogs for safety, notifications, plugins, and outbox.

Five keyboard-complete ``wx.Dialog`` surfaces that expose services already built
and tested elsewhere, so the desktop shell can manage its long-lived settings
without a mouse:

- :class:`SafetyCenterDialog` and :class:`FilterEditorDialog` -- the Unified
  Safety Center: local filters, a live filter preview, mutes and blocks
  (PRD 27).
- :class:`NotificationPoliciesDialog` -- per-category delivery policies and
  quiet hours (PRD 25).
- :class:`PluginManagerDialog` -- enable/disable plugins, safe mode, declared
  permissions, and degraded state (PRD 34).
- :class:`OutboxDialog` -- the offline outbox and its circuit-breaker state
  (PRD 32).

Every control carries a visible ``wx.StaticText`` label and an explicit
``SetName`` so a screen reader always has an accessible name, lists are
report-mode with named columns, and no action requires the mouse. The dialogs
are thin: all persistence and logic live in the pure services under
``quill.apps.social.services``.
"""

from __future__ import annotations

import wx

from quill.apps.social.services import notifications as notif_svc
from quill.apps.social.services.notifications import CATEGORIES, NotificationPolicy
from quill.apps.social.services.outbox import CircuitBreaker, Outbox
from quill.apps.social.services.plugins import PluginManifest, PluginRegistry
from quill.apps.social.ui.safety_dialogs import _CRITERIA_FIELDS as _CRITERIA_FIELDS
from quill.apps.social.ui.safety_dialogs import _MUTEBLOCK_KINDS as _MUTEBLOCK_KINDS
from quill.apps.social.ui.safety_dialogs import _MUTEBLOCK_SCOPES as _MUTEBLOCK_SCOPES
from quill.apps.social.ui.safety_dialogs import PLUGIN_MANIFEST_KIND as PLUGIN_MANIFEST_KIND
from quill.apps.social.ui.safety_dialogs import QUIET_HOURS_KIND as QUIET_HOURS_KIND
from quill.apps.social.ui.safety_dialogs import FilterEditorDialog as FilterEditorDialog
from quill.apps.social.ui.safety_dialogs import SafetyCenterDialog as SafetyCenterDialog
from quill.apps.social.ui.safety_dialogs import _fmt_hhmm as _fmt_hhmm
from quill.apps.social.ui.safety_dialogs import _label as _label
from quill.apps.social.ui.safety_dialogs import _named as _named
from quill.apps.social.ui.safety_dialogs import _parse_hhmm as _parse_hhmm
from quill.apps.social.ui.safety_dialogs import _report_list as _report_list
from quill.apps.social.ui.safety_dialogs import _yes_no as _yes_no
from quill.apps.social.ui.safety_dialogs import load_plugin_manifests as load_plugin_manifests
from quill.apps.social.ui.safety_dialogs import load_quiet_hours as load_quiet_hours
from quill.apps.social.ui.safety_dialogs import save_plugin_manifest as save_plugin_manifest
from quill.apps.social.ui.safety_dialogs import save_quiet_hours as save_quiet_hours
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

_POLICY_FLAGS = (
    ("speak", "Speak", "Speaks this kind of notification aloud when it arrives."),
    ("braille", "Braille", "Shows this kind of notification on your braille display."),
    ("sound", "Sound", "Plays a sound when this kind of notification arrives."),
    (
        "desktop",
        "Desktop notification",
        "Shows a Windows notification for this kind, even when Quill Social is not in front.",
    ),
    (
        "silent",
        "Add silently",
        "Adds the notification to the list with no speech, sound or desktop "
        "notification. It overrides Speak, Sound and Desktop notification.",
    ),
    (
        "digest",
        "Include in digest",
        "Also adds this kind to the digest, a plain-language summary of what arrived.",
    ),
    (
        "suppress_during_quiet_hours",
        "Suppress during quiet hours",
        "Keeps this kind quiet between the quiet-hours start and end times below. "
        "It is added silently and held for the digest.",
    ),
    (
        "group_duplicates",
        "Group duplicates",
        "Folds repeats, such as several likes on one post, into a single notification.",
    ),
)


class NotificationPoliciesDialog(wx.Dialog):
    """Per-category notification delivery policies and quiet hours (PRD 25.2)."""

    def __init__(self, parent: wx.Window, store, account_id: str = "") -> None:
        super().__init__(
            parent,
            title="Notification Policies",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.store = store
        if not account_id:
            accounts = store.list_accounts() if hasattr(store, "list_accounts") else []
            default = next((a for a in accounts if a.is_default), None)
            account_id = (default or accounts[0]).account_id if accounts else ""
        self.account_id = account_id

        sizer = wx.BoxSizer(wx.VERTICAL)

        _label(self, sizer, "Category:")
        self.category = wx.Choice(self, choices=list(CATEGORIES))
        self.category.SetName("Notification category")
        self.category.SetHelpText("Choose which kind of notification to configure.")
        self.category.SetSelection(0)
        sizer.Add(self.category, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self._flags: dict[str, wx.CheckBox] = {}
        for attr, label_text, help_text in _POLICY_FLAGS:
            box = wx.CheckBox(self, label=label_text)
            box.SetName(label_text)
            box.SetHelpText(help_text)
            sizer.Add(box, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)
            self._flags[attr] = box

        _label(self, sizer, "Only from these handles (comma separated):")
        self.only_from = wx.TextCtrl(self)
        self.only_from.SetName("Only from handles")
        self.only_from.SetHelpText("Limit notifications to the accounts you specify.")
        sizer.Add(self.only_from, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        qrow = wx.BoxSizer(wx.HORIZONTAL)
        qrow.Add(
            wx.StaticText(self, label="Quiet hours start (HH:MM):"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            4,
        )
        self.quiet_start = wx.TextCtrl(self)
        self.quiet_start.SetName("Quiet hours start")
        self.quiet_start.SetHelpText("Enter the time when quiet hours start.")
        qrow.Add(self.quiet_start, 0, wx.RIGHT, 12)
        qrow.Add(
            wx.StaticText(self, label="Quiet hours end (HH:MM):"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            4,
        )
        self.quiet_end = wx.TextCtrl(self)
        self.quiet_end.SetName("Quiet hours end")
        self.quiet_end.SetHelpText("Enter the time when notifications resume.")
        qrow.Add(self.quiet_end, 0)
        sizer.Add(qrow, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)

        brow = wx.BoxSizer(wx.HORIZONTAL)
        self.save_btn = wx.Button(self, label="Save category")
        self.save_btn.SetName("Save category")
        self.save_btn.SetHelpText("Save the settings for this notification category.")
        brow.Add(self.save_btn, 0, wx.RIGHT, 6)
        sizer.Add(brow, 0, wx.ALL, 6)
        sizer.Add(self.CreateButtonSizer(wx.CLOSE), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(self, escape_id=wx.ID_CLOSE)

        self.category.Bind(wx.EVT_CHOICE, lambda _e: self._load_category())
        self.save_btn.Bind(wx.EVT_BUTTON, self._on_save)
        self.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE), id=wx.ID_CLOSE)

        start, end = load_quiet_hours(self.store, self.account_id)
        self.quiet_start.SetValue(_fmt_hhmm(start))
        self.quiet_end.SetValue(_fmt_hhmm(end))
        self._load_category()

    def current_category(self) -> str:
        return self.category.GetStringSelection() or CATEGORIES[0]

    def _load_category(self) -> None:
        category = self.current_category()
        policy = notif_svc.get_policy(self.store, self.account_id, category)
        if policy is None:
            policy = NotificationPolicy(account_id=self.account_id, category=category)
        for attr, box in self._flags.items():
            box.SetValue(bool(getattr(policy, attr)))
        self.only_from.SetValue(", ".join(policy.only_from))

    def build_policy(self) -> NotificationPolicy:
        """Assemble the :class:`NotificationPolicy` for the current category."""
        handles = [h.strip() for h in self.only_from.GetValue().split(",") if h.strip()]
        policy = NotificationPolicy(account_id=self.account_id, category=self.current_category())
        for attr, box in self._flags.items():
            setattr(policy, attr, box.GetValue())
        policy.only_from = handles
        return policy

    def _on_save(self, _event: wx.CommandEvent) -> None:
        notif_svc.save_policy(self.store, self.build_policy())
        save_quiet_hours(
            self.store,
            self.account_id,
            _parse_hhmm(self.quiet_start.GetValue()),
            _parse_hhmm(self.quiet_end.GetValue()),
        )


# -- plugin manager (PRD 34) --------------------------------------------------


class PluginManagerDialog(wx.Dialog):
    """Enable/disable plugins, safe mode, permissions, and degraded state (PRD 34)."""

    def __init__(self, parent: wx.Window, store) -> None:
        super().__init__(
            parent,
            title="Plugin Manager",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.store = store
        self.registry = PluginRegistry(store)
        self._manifests: list[PluginManifest] = []

        sizer = wx.BoxSizer(wx.VERTICAL)

        self.safe_mode = wx.CheckBox(self, label="Safe mode (disable all third-party plugins)")
        self.safe_mode.SetName("Safe mode")
        self.safe_mode.SetHelpText(
            "Turns off every third-party plugin at once, without uninstalling them. "
            "Use it when a plugin misbehaves; clear it to turn them back on."
        )
        sizer.Add(self.safe_mode, 0, wx.ALL, 6)

        _label(self, sizer, "Installed plugins:")
        self.plugin_list = _report_list(
            self,
            "Plugins",
            [
                ("Name", 150),
                ("Kind", 120),
                ("Enabled", 70),
                ("Degraded", 70),
                ("Permissions", 200),
            ],
        )
        sizer.Add(self.plugin_list, 1, wx.EXPAND | wx.ALL, 6)

        brow = wx.BoxSizer(wx.HORIZONTAL)
        self.enable_btn = wx.Button(self, label="Enable")
        self.enable_btn.SetName("Enable plugin")
        self.enable_btn.SetHelpText("Turn on the selected plugin.")
        self.disable_btn = wx.Button(self, label="Disable")
        self.disable_btn.SetName("Disable plugin")
        self.disable_btn.SetHelpText("Turn off the selected plugin.")
        brow.Add(self.enable_btn, 0, wx.RIGHT, 6)
        brow.Add(self.disable_btn, 0)
        sizer.Add(brow, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        sizer.Add(self.CreateButtonSizer(wx.CLOSE), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, escape_id=wx.ID_CLOSE)
        self.SetSize(dip_size(self, 680, 480))

        self.safe_mode.Bind(wx.EVT_CHECKBOX, self._on_safe_mode)
        self.enable_btn.Bind(wx.EVT_BUTTON, lambda _e: self._set_enabled(True))
        self.disable_btn.Bind(wx.EVT_BUTTON, lambda _e: self._set_enabled(False))
        self.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE), id=wx.ID_CLOSE)

        self.reload()

    def reload(self) -> None:
        self._manifests = load_plugin_manifests(self.store)
        for manifest in self._manifests:
            self.registry.load(manifest)
        self._render()

    def _render(self) -> None:
        self.plugin_list.DeleteAllItems()
        for i, manifest in enumerate(self._manifests):
            perms = ", ".join(manifest.declared_permissions) or "(none)"
            self.plugin_list.InsertItem(i, manifest.name or manifest.id or "(plugin)")
            self.plugin_list.SetItem(i, 1, manifest.kind)
            self.plugin_list.SetItem(i, 2, _yes_no(self.registry.is_enabled(manifest)))
            self.plugin_list.SetItem(i, 3, _yes_no(self.registry.is_degraded(manifest)))
            self.plugin_list.SetItem(i, 4, perms)

    def _selected(self) -> PluginManifest | None:
        idx = self.plugin_list.GetFirstSelected()
        if 0 <= idx < len(self._manifests):
            return self._manifests[idx]
        return None

    def _on_safe_mode(self, _event: wx.CommandEvent) -> None:
        self.registry.safe_mode = self.safe_mode.GetValue()
        self._render()

    def _set_enabled(self, enabled: bool) -> None:
        manifest = self._selected()
        if manifest is None:
            return
        if enabled:
            self.registry.enable(manifest)
        else:
            self.registry.disable(manifest)
        self._render()


# -- outbox (PRD 32) ----------------------------------------------------------


class OutboxDialog(wx.Dialog):
    """The offline outbox and its circuit-breaker state (PRD 32.2, 32.3)."""

    def __init__(self, parent: wx.Window, store, breaker: CircuitBreaker | None = None) -> None:
        super().__init__(
            parent,
            title="Outbox",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.store = store
        self.outbox = Outbox(store)
        self.breaker = breaker or CircuitBreaker(service="outbox")
        self._items = []

        sizer = wx.BoxSizer(wx.VERTICAL)

        self.breaker_text = _named(wx.StaticText(self, label=""), "Circuit breaker state")
        sizer.Add(self.breaker_text, 0, wx.EXPAND | wx.ALL, 6)

        _label(self, sizer, "Queued posts:")
        self.item_list = _report_list(
            self,
            "Outbox items",
            [
                ("Account", 140),
                ("Network", 100),
                ("Created", 120),
                ("Send mode", 100),
                ("Validation", 100),
            ],
        )
        sizer.Add(self.item_list, 1, wx.EXPAND | wx.ALL, 6)

        brow = wx.BoxSizer(wx.HORIZONTAL)
        self.remove_btn = wx.Button(self, label="Remove")
        self.remove_btn.SetName("Remove outbox item")
        self.remove_btn.SetHelpText("Remove the selected entry from the outbox.")
        brow.Add(self.remove_btn, 0)
        sizer.Add(brow, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        sizer.Add(self.CreateButtonSizer(wx.CLOSE), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, escape_id=wx.ID_CLOSE)
        self.SetSize(dip_size(self, 640, 440))

        self.remove_btn.Bind(wx.EVT_BUTTON, self._on_remove)
        self.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE), id=wx.ID_CLOSE)

        self.reload()

    def reload(self) -> None:
        self._items = self.outbox.list()
        self.breaker_text.SetLabel(
            f"Circuit breaker '{self.breaker.service or 'outbox'}': "
            f"{self.breaker.state} ({self.breaker.failures} recent failure(s))."
        )
        self.item_list.DeleteAllItems()
        for i, item in enumerate(self._items):
            self.item_list.InsertItem(i, item.account_id or "(none)")
            self.item_list.SetItem(i, 1, item.network)
            self.item_list.SetItem(i, 2, _fmt_created(item.created))
            self.item_list.SetItem(i, 3, item.send_mode)
            self.item_list.SetItem(i, 4, item.validation_status)

    def _on_remove(self, _event: wx.CommandEvent) -> None:
        idx = self.item_list.GetFirstSelected()
        if 0 <= idx < len(self._items):
            self.outbox.remove(self._items[idx].outbox_id)
            self.reload()


def _fmt_created(ms: int) -> str:
    if not ms:
        return "unknown"
    from datetime import UTC, datetime

    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%Y-%m-%d %H:%M")
