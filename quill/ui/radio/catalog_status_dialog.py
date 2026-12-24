"""Station Catalog Status: every source, its class, its age, its health.

The cached-versus-live boundary should be visible to listeners. Describe the
app's storage behavior separately from any review of provider permissions.

House ListBox pattern; read-only rows; three actions: Update Now, Update This
Source, and Rebuild From Shipped Snapshot (which touches nothing the listener
owns - the catalog is derived data).
"""

from __future__ import annotations

from typing import Any

from quill.stability.task_manager import UiLifetimeToken
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids
from quill.ui.dpi import dip_size

TITLE = "Station Catalog Status"

#: Why each live-only branch is live-only, in one honest sentence.
LIVE_ONLY = [
    ("TuneIn", "Live only; its directory is a remote tree that may not be stored."),
    ("iHeart", "Live only. Radio keeps this directory out of the offline catalog."),
    ("Podcasts (Apple)", "Live only; charts are rankings, and Apple's terms bar storing them."),
    ("Internet Archive", "Live only; its collections run to half a million items."),
    (
        "LibriVox",
        "Live only for now; its full chapter listing is larger than the "
        "rest of the catalog combined.",
    ),
    ("Audius, Mixcloud, ccMixter", "Live only; charts are stale the moment they are stored."),
    ("AudioPub", "Live only; the people who uploaded the audio keep the rights to it."),
]

_SOURCE_LABELS = {
    "radio_browser": "Radio Browser",
    "xiph": "Xiph / Icecast",
    "librivox": "LibriVox",
    "gutenberg": "Project Gutenberg",
}


def _status_rows(host: Any) -> list[str]:
    from quill.core.radio.catalog.summary import spoken_age
    from quill.ui.radio import catalog_ui

    rows: list[str] = []
    store = catalog_ui.catalog_for(host)
    if store is None:
        if getattr(host._radio_history, "catalog_enabled", True):
            return ["The station catalog could not be opened. Check the catalog folder."]
        rows.append(
            "The station catalog is turned off. Every branch asks the internet "
            "each time; nothing is stored."
        )
        return rows
    try:
        age = spoken_age(store.age_seconds())
        sources = store.source_health()
        total = sum(h.station_count for h in sources)
        rows.append(
            f"Stored on this computer: {total:,} stations, updated {age}. "
            "Yours to browse with or without the internet."
        )
        for health in sources:
            label = _SOURCE_LABELS.get(health.id, health.id)
            when = spoken_age(
                None
                if not health.last_refresh
                else max(0.0, __import__("time").time() - float(health.last_refresh))
            )
            if health.last_status == "ok":
                rows.append(f"{label}: {health.station_count:,} stations, updated {when}.")
            else:
                reason = health.last_error or "could not be reached"
                rows.append(
                    f"{label}: {health.station_count:,} stations kept from {when}; {reason}."
                )
    except Exception:  # noqa: BLE001 - a broken store still gets an honest row
        rows.append(
            "The catalog could not be read. Try Update Now or Rebuild From Shipped Snapshot."
        )
    for label, sentence in LIVE_ONLY:
        rows.append(f"{label}: {sentence}")
    rows.append(
        "Your favorites, custom stations, and servers: yours, on this "
        "computer, never touched by updates."
    )
    return rows


def show_catalog_status(host: Any) -> None:
    """Open the status window. Modal, house pattern."""
    from quill.ui.radio import catalog_ui

    wx = host._wx
    lifetime = UiLifetimeToken()

    dialog = wx.Dialog(host.frame, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    dialog.SetSize(dip_size(dialog, 700, 460))
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(wx.StaticText(dialog, label="&Sources and what is stored:"), 0, wx.ALL, 8)
    listbox = wx.ListBox(dialog, choices=["Reading the station catalog..."], style=wx.LB_SINGLE)
    listbox.SetName("Each source, whether it is stored on this computer, and how fresh it is")
    listbox.SetHelpText(
        "One row per station source, saying whether a copy is stored on this computer and how old "
        "it is. A stored copy is what lets browsing work offline."
    )
    root.Add(listbox, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

    row = wx.BoxSizer(wx.HORIZONTAL)
    update_btn = wx.Button(dialog, label="&Update Now")
    update_btn.SetHelpText(
        "Refreshes the stored catalog from the live directories right now, "
        "and says what changed when it finishes."
    )
    rebuild_btn = wx.Button(dialog, label="&Rebuild From Shipped Snapshot")
    rebuild_btn.SetHelpText(
        "Replaces the stored station catalog with the copy that came with this version, for when "
        "the stored one seems damaged or wrong. Your favorites and custom stations are not "
        "touched."
    )
    rebuild_btn.SetName(
        "Rebuild the catalog from the copy that shipped with this version; "
        "your favorites and custom stations are untouched"
    )
    close_btn = wx.Button(dialog, wx.ID_CLOSE, label="C&lose")
    close_btn.SetHelpText("Closes this report; the catalog keeps refreshing on its own schedule.")
    for button in (update_btn, rebuild_btn, close_btn):
        row.Add(button, 0, wx.RIGHT, 6)
    root.Add(row, 0, wx.ALL, 8)
    apply_modal_ids(dialog, affirmative_id=close_btn.GetId(), escape_id=close_btn.GetId())
    dialog.SetSizer(root)

    def _load() -> None:
        if not lifetime.is_alive:
            return
        rebuild_btn.Disable()
        update_btn.Disable()

        def _work(**_kwargs: Any) -> list[str]:
            return _status_rows(host)

        def _done(_op: str, rows: list[str]) -> None:
            if not lifetime.is_alive:
                return
            index = max(0, listbox.GetSelection())
            listbox.Set(rows)
            listbox.SetSelection(min(index, len(rows) - 1))
            rebuild_btn.Enable()
            update_btn.Enable()

        def _failed(_op: str, _error: BaseException) -> None:
            _done(_op, ["The station catalog could not be read. Try again later."])

        manager = getattr(host, "_task_manager", None)
        if manager is None:
            _done("", ["The station catalog is unavailable right now."])
            return
        try:
            manager.submit(
                "radio-catalog-status",
                _work,
                on_success=_done,
                on_failure=_failed,
                ui_lifetime=lifetime,
            )
        except RuntimeError as error:
            _failed("", error)

    def _update(_event: Any) -> None:
        catalog_ui.update_catalog_command(host)
        dialog.EndModal(wx.ID_CLOSE)

    def _rebuild(_event: Any) -> None:
        catalog_ui.rebuild_catalog_command(host, _load)

    update_btn.Bind(wx.EVT_BUTTON, _update)
    rebuild_btn.Bind(wx.EVT_BUTTON, _rebuild)
    close_btn.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_CLOSE))
    apply_listbox_activation(listbox, lambda _e: None)
    if listbox.GetCount():
        listbox.SetSelection(0)

    def _focus() -> None:
        if lifetime.is_alive:
            listbox.SetFocus()

    try:
        _load()
        wx.CallAfter(_focus)
        host._show_modal_dialog(dialog, TITLE)
    finally:
        lifetime.invalidate()
        dialog.Destroy()
