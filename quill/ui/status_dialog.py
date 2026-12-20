"""Native Help > Application Status dialog.

Uses wx.Notebook + wx.ListCtrl per section so screen readers get column
navigation (Left/Right arrows) instead of Browse-mode HTML table traversal.
The dialog is non-modal: it stays open while the user works, and the caller
refreshes it by calling :meth:`HelpStatusDialog.refresh`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids, focus_primary_control
from quill.ui.dpi import dip, dip_size
from quill.ui.off_thread import run_off_thread
from quill.ui.spoken_name import set_spoken_name


def _whisper_rows(options: tuple[str, str, str, str]) -> list[tuple[str, str, str]]:
    from quill.core.bw_providers import get_provider as bw_get_provider
    from quill.core.bw_providers import provider_readiness as bw_provider_readiness
    from quill.core.bw_providers import recommended_provider_id as bw_recommended_provider_id
    from quill.core.bw_speech import downloaded_model_ids as bw_downloaded_model_ids
    from quill.core.bw_speech import faster_whisper_status
    from quill.core.bw_speech import list_models as bw_list_models

    bw_mode, bw_provider_id, mode, model = options
    status_rows = []
    bw_local_first = bw_mode == "local_first"
    bw_provider = bw_get_provider(bw_provider_id, include_cloud=True)
    bw_recommended_provider = bw_recommended_provider_id(local_first=bw_local_first)
    bw_recommended_provider_spec = bw_get_provider(bw_recommended_provider, include_cloud=True)
    bw_ready = bw_provider_readiness(bw_provider_id, local_first=bw_local_first)
    bw_models = bw_list_models()
    bw_downloaded = bw_downloaded_model_ids()
    bw_engine_ok, bw_engine_status = faster_whisper_status()
    for name, value in [
        ("Provider mode", "Local-first" if bw_local_first else "Cloud-first"),
        ("Configured provider", bw_provider.name if bw_provider else bw_provider_id),
        (
            "Recommended provider",
            bw_recommended_provider_spec.name
            if bw_recommended_provider_spec
            else bw_recommended_provider,
        ),
        ("Provider readiness", "Ready" if bw_ready.ready else "Needs setup"),
        ("Model mode", mode),
        ("Configured speech model", model),
        ("Whisper models downloaded", f"{len(bw_downloaded)} of {len(bw_models)}"),
        ("faster-whisper engine", "Ready" if bw_engine_ok else "Not installed"),
        ("Engine detail", bw_engine_status),
        ("Last refresh", datetime.now(UTC).isoformat()),
    ]:
        status_rows.append(("QUILL Whisperer", name, str(value)))

    return status_rows


class HelpStatusDialog:
    """Non-modal Application Status dialog backed by native wx controls."""

    def __init__(self, parent: Any, wx: Any, initial_data: dict) -> None:
        self._wx = wx

        self.dialog = wx.Dialog(
            parent,
            title="Application Status",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetSize(dip_size(self.dialog, 820, 620))
        sizer = wx.BoxSizer(wx.VERTICAL)
        nb = wx.Notebook(self.dialog)
        nb.SetName("System status sections")

        # -- Status tab (Overview / Whisperer / Speech key-value rows) --
        status_panel = wx.Panel(nb)
        sp_sizer = wx.BoxSizer(wx.VERTICAL)
        self._status_list = wx.ListCtrl(
            status_panel,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_VRULES,
        )
        self._status_list.SetName("Status overview")
        set_spoken_name(self._status_list, "Status overview")
        self._status_list.AppendColumn("Section", width=dip(self._status_list, 130))
        self._status_list.AppendColumn("Setting", width=dip(self._status_list, 220))
        self._status_list.AppendColumn("Value", width=dip(self._status_list, 380))
        sp_sizer.Add(self._status_list, 1, wx.EXPAND | wx.ALL, 6)
        status_panel.SetSizer(sp_sizer)
        nb.AddPage(status_panel, "Status")

        # -- Tasks & Downloads tab --
        tasks_panel = wx.Panel(nb)
        tp_sizer = wx.BoxSizer(wx.VERTICAL)
        self._tasks_list = wx.ListCtrl(
            tasks_panel,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_VRULES,
        )
        self._tasks_list.SetName("Tasks and downloads")
        set_spoken_name(self._tasks_list, "Tasks and downloads")
        self._tasks_list.AppendColumn("Task / Model", width=dip(self._tasks_list, 220))
        self._tasks_list.AppendColumn("Status", width=dip(self._tasks_list, 90))
        self._tasks_list.AppendColumn("Progress", width=dip(self._tasks_list, 90))
        self._tasks_list.AppendColumn("Started", width=dip(self._tasks_list, 160))
        self._tasks_list.AppendColumn("Finished", width=dip(self._tasks_list, 160))
        tp_sizer.Add(self._tasks_list, 1, wx.EXPAND | wx.ALL, 6)
        tasks_panel.SetSizer(tp_sizer)
        nb.AddPage(tasks_panel, "Tasks & Downloads")

        # -- Features tab --
        features_panel = wx.Panel(nb)
        fp_sizer = wx.BoxSizer(wx.VERTICAL)
        self._features_list = wx.ListCtrl(
            features_panel,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_VRULES,
        )
        self._features_list.SetName("Features")
        set_spoken_name(self._features_list, "Features")
        self._features_list.AppendColumn("Feature ID", width=dip(self._features_list, 230))
        self._features_list.AppendColumn("Name", width=dip(self._features_list, 210))
        self._features_list.AppendColumn("Category", width=dip(self._features_list, 130))
        self._features_list.AppendColumn("Status", width=dip(self._features_list, 80))
        fp_sizer.Add(self._features_list, 1, wx.EXPAND | wx.ALL, 6)
        features_panel.SetSizer(fp_sizer)
        nb.AddPage(features_panel, "Features")

        # -- Actions tab --
        actions_panel = wx.Panel(nb)
        ap_sizer = wx.BoxSizer(wx.VERTICAL)
        self._actions_ctrl = wx.TextCtrl(
            actions_panel,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        self._actions_ctrl.SetName("Recent actions")
        set_spoken_name(self._actions_ctrl, "Recent actions")
        ap_sizer.Add(self._actions_ctrl, 1, wx.EXPAND | wx.ALL, 6)
        actions_panel.SetSizer(ap_sizer)
        nb.AddPage(actions_panel, "Actions")

        sizer.Add(nb, 1, wx.EXPAND | wx.ALL, 8)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_sizer.AddStretchSpacer()
        refresh_btn = wx.Button(self.dialog, label="Refresh")
        refresh_btn.SetName("Refresh")
        close_btn = wx.Button(self.dialog, wx.ID_CLOSE, label="Close")
        close_btn.SetDefault()
        refresh_btn.Bind(wx.EVT_BUTTON, lambda _e: self._request_refresh())
        close_btn.Bind(wx.EVT_BUTTON, lambda _e: self._hide())
        btn_sizer.Add(refresh_btn, 0, wx.RIGHT, 8)
        btn_sizer.Add(close_btn, 0)
        sizer.Add(btn_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.dialog.SetSizer(sizer)
        self.dialog.Bind(wx.EVT_CLOSE, lambda _e: self._hide())
        apply_modal_ids(self.dialog, affirmative_id=wx.ID_CLOSE, escape_id=wx.ID_CLOSE)

        self._refresh_callback: Any = None
        self.refresh(initial_data)

    def set_refresh_callback(self, callback: Any) -> None:
        self._refresh_callback = callback

    def _request_refresh(self) -> None:
        if callable(self._refresh_callback):
            self._refresh_callback()

    def _capture_focus(self, list_ctrl: Any) -> int:
        """Return the focused row index, or -1 if none is focused.

        Called before a rebuild so periodic auto-refresh (every 2s while the
        dialog is open) can restore keyboard position afterward instead of
        silently dropping it (#969).
        """
        wx = self._wx
        return int(list_ctrl.GetNextItem(-1, wx.LIST_NEXT_ALL, wx.LIST_STATE_FOCUSED))

    def _restore_focus(self, list_ctrl: Any, previous_index: int) -> None:
        """Restore a matched row or its nearest surviving neighbour."""
        if previous_index < 0:
            return
        wx = self._wx
        count = list_ctrl.GetItemCount()
        if count == 0:
            return
        target = min(previous_index, count - 1)
        state = wx.LIST_STATE_FOCUSED | wx.LIST_STATE_SELECTED
        list_ctrl.SetItemState(target, state, state)
        list_ctrl.EnsureVisible(target)

    def is_visible(self) -> bool:
        return self.is_alive() and self.dialog.IsShown()

    def set_hide_callback(self, callback: Any) -> None:
        self._on_hide = callback

    def _hide(self) -> None:
        self._pending = None
        self._probe_key = None
        self._details = []
        self.dialog.Hide()
        if callback := getattr(self, "_on_hide", None):
            callback()

    def update_live(self, data: dict, announce: Any) -> None:
        """Keep fast UI data live while at most one probe runs for these settings."""
        if not self.is_visible():
            return
        key = data.get("whisper_settings")
        if key != getattr(self, "_probe_key", None):
            self._probe_key = key
            self._pending = None
            self._details = []
            self._probe_failed = False
        self._latest = data

        def display() -> None:
            rows = self._latest["status_rows"]
            boundary = next((i for i, row in enumerate(rows) if row[0] == "Speech"), len(rows))
            combined = rows[:boundary] + getattr(self, "_details", []) + rows[boundary:]
            self.refresh({**self._latest, "status_rows": combined})

        display()
        if not key or getattr(self, "_pending", None) is not None:
            return
        token = self._pending = object()

        def done(rows: list) -> None:
            self._pending = None
            self._details = rows
            self._probe_failed = False
            display()

        def failed(_error: BaseException) -> None:
            self._pending = None
            self._details = [("QUILL Whisperer", "Status", "Unavailable")]
            display()
            if not self._probe_failed:
                announce("Whisperer status is unavailable, try Refresh.")
            self._probe_failed = True

        run_off_thread(
            lambda: _whisper_rows(key),
            done,
            failed=failed,
            name="status-whisperer",
            alive=self.is_visible,
            current=lambda: self._pending is token,
        )

    def refresh(self, data: dict) -> None:
        previous = getattr(self, "_rows", {})
        for name, ctrl, columns in (
            ("status_rows", self._status_list, (0, 1)),
            ("task_rows", self._tasks_list, (0, 3)),
            ("feature_rows", self._features_list, (0,)),
        ):
            rows = list(data.get(name, []))
            old = previous.get(name, [])
            if old == rows:
                continue

            def identities(items: list, keys: tuple = columns) -> list:
                return [tuple(row[i] for i in keys) for row in items]

            before, after = identities(old), identities(rows)
            if before == after:
                for idx, row in enumerate(rows):
                    for col, value in enumerate(row):
                        if value != old[idx][col]:
                            ctrl.SetItem(idx, col, str(value))
            else:
                focus = self._capture_focus(ctrl)
                if 0 <= focus < len(before) and before[focus] in after:
                    focus = after.index(before[focus])
                ctrl.DeleteAllItems()
                for idx, row in enumerate(rows):
                    repeat = name == "status_rows" and idx and row[0] == rows[idx - 1][0]
                    ctrl.InsertItem(idx, "" if repeat else row[0])
                    for col, value in enumerate(row[1:], 1):
                        ctrl.SetItem(idx, col, str(value))
                self._restore_focus(ctrl, focus)
            previous[name] = rows
        self._rows = previous
        actions = "\n".join(f"- {a}" for a in data.get("actions", []))
        ctrl = self._actions_ctrl
        if ctrl.GetValue() != actions:
            start, end = ctrl.GetSelection()
            scroll = ctrl.GetScrollPos(self._wx.VERTICAL)
            ctrl.ChangeValue(actions)
            limit = ctrl.GetLastPosition()
            ctrl.SetSelection(min(start, limit), min(end, limit))
            ctrl.ScrollLines(scroll - ctrl.GetScrollPos(self._wx.VERTICAL))

    def show(self) -> None:
        if not self.dialog.IsShown():
            self.dialog.Show()
        self.dialog.Raise()
        # Land on the first control of the visible tab, not the notebook tab
        # strip (a bare dialog.SetFocus() forwards to the notebook). This is a
        # non-modal window shown via Show(), so it routes focus itself.
        focus_primary_control(self.dialog)

    def is_alive(self) -> bool:
        try:
            return bool(self.dialog) and not self.dialog.IsBeingDeleted()
        except Exception:  # noqa: BLE001
            return False

    def close(self) -> None:
        try:
            self._hide()
            self.dialog.Destroy()
        except Exception:  # noqa: BLE001
            pass
