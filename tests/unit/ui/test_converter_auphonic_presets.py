"""Behavioral tests for explicit Auphonic preset management."""

from __future__ import annotations

from typing import Any

import pytest
import wx

from quill.core.publish.auphonic import Preset, PresetDetails, PresetSettings
from quill.core.publish.auphonic_plan import QUICK_CLEANUP, AuphonicChoices
from quill.ui import converter_auphonic_presets as presets_ui
from tests.wx_session import shared_wx_app


@pytest.fixture()
def wx_app():
    app = shared_wx_app()
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    yield app
    app.Destroy()


class _InlineTaskManager:
    def __init__(self) -> None:
        self.submissions: list[str] = []

    def submit(self, name, func, *, on_success=None, on_failure=None, **_kwargs) -> None:
        self.submissions.append(name)
        try:
            result = func(
                cancellation_token=None, operation_id="test", progress_callback=lambda _x: None
            )
        except BaseException as error:
            if on_failure is not None:
                on_failure("test", error)
        else:
            if on_success is not None:
                on_success("test", result)


def _choices(**overrides: Any) -> AuphonicChoices:
    fields: dict[str, Any] = {
        "processing": QUICK_CLEANUP,
        "output_format": "mp3",
        "output_bitrate": "96",
    }
    fields.update(overrides)
    return AuphonicChoices(**fields)


def _details(preset_uuid: str = "KKw7AxpLrDBQKLVnQCBtCh") -> PresetDetails:
    return PresetDetails(
        preset_uuid,
        "Studio",
        PresetSettings(
            algorithms={"denoise": False, "dehum": 50, "leveler": False},
            metadata={"title": "Saved metadata"},
            output_files=[{"format": "wav"}],
            outgoing_services=[{"uuid": "ServiceId", "display_name": "Archive"}],
            is_multitrack=False,
        ),
    )


def _new_dialog(
    wx_app, monkeypatch, *, choices=None, presets=None, announce=None, task_manager=None
):
    parent = wx.Frame(None, title="Test host")
    messages = announce if announce is not None else []
    dialog = presets_ui.AuphonicPresetsDialog(
        parent,
        "fake-token-for-tests",
        choices or _choices(),
        presets or [],
        announce=messages.append,
        show_modal=lambda _dialog, _title: wx.ID_CANCEL,
        task_manager=task_manager if task_manager is not None else _InlineTaskManager(),
    )
    return parent, dialog, messages


def test_refresh_and_inspect_are_explicit_and_announce_documented_details(
    wx_app, monkeypatch
) -> None:
    calls: list[str] = []
    detail = _details()
    monkeypatch.setattr(
        presets_ui.auphonic,
        "list_presets",
        lambda _token: calls.append("list") or [Preset(detail.uuid, detail.name)],
    )
    monkeypatch.setattr(
        presets_ui.auphonic,
        "get_preset",
        lambda _token, preset_uuid: calls.append(f"details {preset_uuid}") or detail,
    )
    parent, dialog, messages = _new_dialog(wx_app, monkeypatch)
    try:
        assert calls == []
        assert "no request is made on open" in dialog._status.GetValue()
        dialog.refresh_personal()
        assert calls == ["list"]
        assert dialog._list.GetCount() == 1
        dialog._list.SetSelection(0)
        dialog.inspect_selected()
        assert calls == ["list", f"details {detail.uuid}"]
        summary = dialog._summary.GetValue()
        assert "Algorithms: dehum: 50; denoise: False; leveler: False" in summary
        assert "Output files: wav" in summary
        assert "Outgoing services: 1 configured" in summary
        assert "left unchanged" in summary
        assert messages[-1] == "Loaded the summary for Studio."
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_missing_task_manager_fails_gracefully_without_network_request(wx_app, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(presets_ui.auphonic, "list_presets", lambda _token: calls.append("request"))
    parent = wx.Frame(None, title="Test host")
    messages: list[str] = []
    dialog = presets_ui.AuphonicPresetsDialog(
        parent,
        "fake-token-for-tests",
        _choices(),
        [],
        announce=messages.append,
        show_modal=lambda _dialog, _title: wx.ID_CANCEL,
    )
    try:
        dialog.refresh_personal()
        assert calls == []
        assert "background task service is unavailable" in messages[-1]
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_create_stores_only_explicit_singletrack_processing_and_outputs(
    wx_app, monkeypatch
) -> None:
    calls: list[tuple[str, Any]] = []
    monkeypatch.setattr(
        presets_ui.auphonic,
        "create_preset",
        lambda _token, name, *, settings: (
            calls.append((name, settings)) or Preset("KKw7AxpLrDBQKLVnQCBtCh", name)
        ),
    )
    parent, dialog, messages = _new_dialog(wx_app, monkeypatch)
    dialog._confirm = lambda *_args, **_kwargs: True
    try:
        dialog._name.SetValue("My cleanup")
        dialog.create_from_choices()
        assert len(calls) == 1
        name, settings = calls[0]
        assert name == "My cleanup"
        assert settings.algorithms == {
            "filtering": True,
            "leveler": True,
            "normloudness": True,
            "denoise": False,
        }
        assert settings.output_files == [{"format": "mp3", "bitrate": "96"}]
        assert settings.is_multitrack is False
        assert settings.outgoing_services is None
        assert dialog._list.GetCount() == 1
        assert messages[-1] == "Created personal preset My cleanup."
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_create_refuses_unrepresentable_choices_without_sending(wx_app, monkeypatch) -> None:
    calls: list[str] = []
    parent, dialog, messages = _new_dialog(
        wx_app, monkeypatch, choices=_choices(processing="preset", mode="multitrack")
    )
    dialog._confirm = lambda *_args, **_kwargs: calls.append("confirmed") or True
    monkeypatch.setattr(
        presets_ui.auphonic, "create_preset", lambda *_args, **_kwargs: calls.append("sent")
    )
    try:
        dialog._name.SetValue("Unsafe multitrack")
        dialog.create_from_choices()
        assert calls == []
        assert "multitrack preset is not supported" in messages[-1]
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_update_merges_existing_algorithms_and_never_sends_services(wx_app, monkeypatch) -> None:
    detail = _details()
    calls: list[tuple[str, Any]] = []
    monkeypatch.setattr(presets_ui.auphonic, "get_preset", lambda _token, _uuid: detail)

    def update(_token: str, preset_uuid: str, *, name=None, settings=None) -> Preset:
        calls.append((preset_uuid, settings))
        return Preset(preset_uuid, "Studio")

    monkeypatch.setattr(presets_ui.auphonic, "update_preset", update)
    parent, dialog, _messages = _new_dialog(
        wx_app, monkeypatch, choices=_choices(), presets=[Preset(detail.uuid, detail.name)]
    )
    dialog._confirm = lambda *_args, **_kwargs: True
    try:
        dialog._list.SetSelection(0)
        dialog.inspect_selected()
        dialog.update_from_choices()
        assert len(calls) == 1
        preset_uuid, settings = calls[0]
        assert preset_uuid == detail.uuid
        assert settings.algorithms == {
            "denoise": False,
            "dehum": 50,
            "leveler": True,
            "filtering": True,
            "normloudness": True,
        }
        assert settings.output_files == [{"format": "mp3", "bitrate": "96"}]
        assert settings.outgoing_services is None
        assert settings.as_payload().keys() == {"algorithms", "output_files"}
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_rename_is_name_only_and_delete_requires_confirmation(wx_app, monkeypatch) -> None:
    preset = Preset("KKw7AxpLrDBQKLVnQCBtCh", "Studio")
    updates: list[dict[str, Any]] = []
    deletes: list[str] = []

    def update(_token: str, preset_uuid: str, *, name=None, settings=None) -> Preset:
        updates.append({"uuid": preset_uuid, "name": name, "settings": settings})
        return Preset(preset_uuid, name or preset.name)

    monkeypatch.setattr(presets_ui.auphonic, "update_preset", update)
    monkeypatch.setattr(
        presets_ui.auphonic, "delete_preset", lambda _token, uid: deletes.append(uid)
    )
    parent, dialog, messages = _new_dialog(wx_app, monkeypatch, presets=[preset])
    try:
        dialog._list.SetSelection(0)
        dialog._name.SetValue("Studio renamed")
        dialog.rename_selected()
        assert updates == [{"uuid": preset.uuid, "name": "Studio renamed", "settings": None}]

        dialog._confirm = lambda *_args, **_kwargs: False
        dialog.delete_selected()
        assert deletes == []
        assert "cancelled" in messages[-1]

        dialog._confirm = lambda *_args, **_kwargs: True
        dialog.delete_selected()
        assert deletes == [preset.uuid]
        assert dialog._list.GetCount() == 0
        assert messages[-1] == "Deleted personal preset Studio renamed."
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_delete_confirmation_uses_native_modal_with_no_as_safe_default(wx_app, monkeypatch) -> None:
    seen: dict[str, Any] = {}

    class _MessageDialog:
        def __init__(self, _parent, text, title, flags) -> None:
            seen.update(text=text, title=title, flags=flags, destroyed=False)

        def Destroy(self) -> None:
            seen["destroyed"] = True

    monkeypatch.setattr(presets_ui.wx, "MessageDialog", _MessageDialog)
    parent, dialog, _messages = _new_dialog(wx_app, monkeypatch)
    modal_calls: list[tuple[Any, str]] = []
    dialog._show_modal = lambda native, title: modal_calls.append((native, title)) or wx.ID_NO
    try:
        assert not dialog._confirm("Delete this preset?", "Delete it?", warning=True)
        assert seen["flags"] & wx.YES_NO
        assert seen["flags"] & wx.NO_DEFAULT
        assert seen["flags"] & wx.ICON_WARNING
        assert seen["destroyed"] is True
        assert modal_calls[0][1] == "Delete this preset?"
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_late_worker_result_is_announced_without_touching_destroyed_dialog(
    wx_app, monkeypatch
) -> None:
    pending: list[Any] = []

    class _DeferredTaskManager:
        def submit(self, _name, func, *, on_success=None, on_failure=None, **_kwargs) -> None:
            def run_later() -> None:
                try:
                    result = func(
                        cancellation_token=None,
                        operation_id="test",
                        progress_callback=lambda _x: None,
                    )
                except BaseException as error:
                    if on_failure is not None:
                        on_failure("test", error)
                else:
                    if on_success is not None:
                        on_success("test", result)

            pending.append(run_later)

    detail = _details()
    monkeypatch.setattr(presets_ui.auphonic, "get_preset", lambda _token, _uuid: detail)
    parent, dialog, messages = _new_dialog(
        wx_app,
        monkeypatch,
        presets=[Preset(detail.uuid, detail.name)],
        task_manager=_DeferredTaskManager(),
    )
    dialog._list.SetSelection(0)
    dialog.inspect_selected()
    assert len(pending) == 1
    dialog.Destroy()
    try:
        pending[0]()
        assert messages[-1] == "Loaded the summary for Studio."
    finally:
        parent.Destroy()


def test_inspecting_a_then_selecting_b_never_shows_a_summary_for_b(wx_app, monkeypatch) -> None:
    pending: list[Any] = []

    class _DeferredTaskManager:
        def submit(self, _name, func, *, on_success=None, on_failure=None, **_kwargs) -> None:
            def run_later() -> None:
                try:
                    result = func(
                        cancellation_token=None,
                        operation_id="test",
                        progress_callback=lambda _x: None,
                    )
                except BaseException as error:
                    if on_failure is not None:
                        on_failure("test", error)
                else:
                    if on_success is not None:
                        on_success("test", result)

            pending.append(run_later)

    detail_a = _details()
    detail_b = PresetDetails(
        "KKw7AxpLrDBQKLVnQCBtCm",
        "Concert",
        PresetSettings(algorithms={"leveler": True}, output_files=[], is_multitrack=False),
    )
    monkeypatch.setattr(presets_ui.auphonic, "get_preset", lambda _token, _uuid: detail_a)
    parent, dialog, _messages = _new_dialog(
        wx_app,
        monkeypatch,
        presets=[Preset(detail_a.uuid, detail_a.name), Preset(detail_b.uuid, detail_b.name)],
        task_manager=_DeferredTaskManager(),
    )
    try:
        dialog._list.SetSelection(0)
        dialog.inspect_selected()
        dialog._list.SetSelection(1)
        dialog._selection_changed()
        assert len(pending) == 1

        pending[0]()

        assert "Preset: Studio" not in dialog._summary.GetValue()
        assert "Select Inspect summary to retrieve details." == dialog._summary.GetValue()
    finally:
        dialog.Destroy()
        parent.Destroy()


def test_ask_choices_passes_host_task_manager_outside_the_wx_parent_chain(
    wx_app, monkeypatch
) -> None:
    from quill.ui import converter_auphonic_dialog as process_ui

    host_frame = wx.Frame(None, title="Converter frame")
    task_manager = _InlineTaskManager()
    listed: list[str] = []
    monkeypatch.setattr(
        presets_ui.auphonic,
        "list_presets",
        lambda token: listed.append(token) or [Preset("KKw7AxpLrDBQKLVnQCBtCh", "Saved")],
    )

    class _ConverterHost:
        frame = host_frame
        _task_manager = task_manager

        def __init__(self) -> None:
            self.announcements: list[str] = []

        def _announce(self, message: str) -> None:
            self.announcements.append(message)

        def _show_message_box(self, *_args) -> None:
            raise AssertionError("unexpected message box")

    host = _ConverterHost()

    def show_modal(surface, title):
        if title == process_ui.PROCESS_TITLE:
            surface.manage_presets()
            return wx.ID_CANCEL
        if title == presets_ui.TITLE:
            surface.refresh_personal()
            return wx.ID_CANCEL
        raise AssertionError(f"Unexpected modal title: {title}")

    host._show_modal_dialog = show_modal
    try:
        assert not hasattr(host.frame, "_task_manager")
        answer = process_ui.ask_choices(
            host,
            [],
            skipped=0,
            initial=_choices(),
            token="host-token",
            check=lambda *_args: None,
            problem=lambda *_args: "",
            task_manager=host._task_manager,
        )

        assert answer is None
        assert listed == ["host-token"]
        assert task_manager.submissions == ["converter-auphonic-preset-management"]
        assert host.announcements[-1] == "Loaded 1 personal Auphonic preset(s)."
    finally:
        host_frame.Destroy()


def test_existing_dialog_button_passes_current_choices_and_keeps_refreshed_list(
    wx_app, monkeypatch
) -> None:
    from quill.ui import converter_auphonic_dialog as process_ui

    parent = wx.Frame(None, title="Test host")
    dialog = process_ui.AuphonicDialog(
        parent,
        [],
        skipped=0,
        initial=_choices(),
        token="fake-token",
        check=lambda *_args: None,
        announce=lambda _text: None,
        task_manager=_InlineTaskManager(),
    )
    preset = Preset("KKw7AxpLrDBQKLVnQCBtCh", "Saved")
    captured: list[Any] = []
    monkeypatch.setattr(
        presets_ui,
        "manage_presets",
        lambda _parent, _token, choices, _presets, **_kwargs: captured.append(choices) or [preset],
    )
    try:
        dialog.manage_presets()
        assert captured == [_choices()]
        assert dialog._presets == [preset]
        assert dialog._preset.GetCount() == 2
        assert dialog._preset.GetString(1) == "Saved"
    finally:
        dialog.Destroy()
        parent.Destroy()
