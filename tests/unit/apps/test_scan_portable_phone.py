"""Connected-phone native wx interaction tests; all device operations are mocked."""

from concurrent.futures import Future

import pytest
import wx

from quill.apps import scan_portable_phone as phone
from quill.io.scanning.portable_device import Device, Photo, PortableDeviceError


class Host(wx.Frame):
    def __init__(self):
        super().__init__(None)
        self.busy = False
        self.tasks, self.said, self.imports = [], [], []

    def say(self, message):
        self.said.append(message)

    def worker(self, task, completed):
        self.tasks.append((task, completed))

    def run(self):
        task, completed = self.tasks.pop(0)
        result = Future()
        try:
            result.set_result(task())
        except Exception as error:
            result.set_exception(error)
        completed(result)

    def add_pictures(self, paths, origin, completed):
        self.imports.append((paths, origin, completed))
        return True


class Backend:
    def __init__(self, stop, owner):
        self.stop, self.owner = stop, owner

    def list_devices(self):
        self.owner.calls.append("devices")
        return [Device("opaque-device", "Test phone")]

    def list_photos(self, device):
        self.owner.calls.append(("photos", device))
        if self.owner.error:
            raise PortableDeviceError(self.owner.error)
        return self.owner.rows

    def copy_photo(self, photo, target):
        self.owner.calls.append(("copy", photo.object_id))
        if self.stop.is_set():
            raise PortableDeviceError("Photo intake cancelled.")
        if photo.object_id == self.owner.fail_copy:
            raise PortableDeviceError("Device disconnected.")
        target.write_bytes(b"x" * photo.size)
        if self.owner.cancel_after_copy:
            self.stop.set()
        return target

    def monitor(self, device, checks, interval):
        self.owner.calls.append(("monitor", device, checks, interval))
        yield (Photo(device, "new-object", "New.HEIC", 3),)


class Factory:
    def __init__(self):
        self.calls, self.instances = [], []
        self.error, self.fail_copy = "", ""
        self.cancel_after_copy = False
        self.rows = [
            Photo("opaque-device", "first", "../Original.JPG", 3),
            Photo("opaque-device", "second", "Second.HEIC", 4),
        ]

    def __call__(self, stop):
        backend = Backend(stop, self)
        self.instances.append(backend)
        return backend


@pytest.fixture
def setup(wx_session_app, wx_call_after, tmp_path, monkeypatch):
    wx_call_after()
    monkeypatch.setattr(phone.sys, "platform", "win32")
    host, factory = Host(), Factory()
    dialog = phone.PortablePhoneDialog(host, tmp_path, backend_factory=factory)
    yield host, factory, dialog, tmp_path
    dialog.finish()
    dialog.Destroy()
    host.Destroy()


def choose_photos(setup):
    host, factory, dialog, _ = setup
    dialog.allow.SetValue(True)
    dialog.access_changed()
    dialog.find_devices()
    host.run()
    assert dialog.devices.GetSelection() == wx.NOT_FOUND
    dialog.devices.SetSelection(0)
    dialog.device_changed()
    assert factory.calls == ["devices"]
    dialog.list_photos()
    host.run()
    assert factory.calls[-1] == ("photos", "opaque-device")
    return host, factory, dialog


def test_opening_and_opt_in_do_not_access_or_default_select_a_device(setup):
    host, factory, dialog, _ = setup
    assert not dialog.allow.GetValue()
    assert not dialog.buttons["find"].IsEnabled()
    assert not factory.instances and not host.tasks
    dialog.find_devices()
    assert not host.tasks
    dialog.allow.SetValue(True)
    dialog.access_changed()
    assert dialog.buttons["find"].IsEnabled() and not host.tasks
    dialog.find_devices()
    assert not factory.calls  # native work belongs to the worker, not the wx thread
    host.run()
    assert factory.calls == ["devices"]
    assert dialog.devices.GetSelection() == wx.NOT_FOUND
    assert not dialog.buttons["list"].IsEnabled()


def test_only_checked_photos_are_copied_to_safe_names_and_retained_after_import(setup):
    host, factory, dialog = choose_photos(setup)
    root = setup[3]
    assert not dialog.photos.GetCheckedItems()
    dialog.photos.Check(0)
    dialog.import_selected()
    host.run()
    assert [call for call in factory.calls if isinstance(call, tuple) and call[0] == "copy"] == [
        ("copy", "first")
    ]
    paths, origin, completed = host.imports[0]
    assert origin == "from connected phone"
    assert len(paths) == 1 and paths[0].parent == root and paths[0].suffix == ".jpg"
    assert paths[0].name.startswith("phone-")
    assert paths[0].read_bytes() == b"xxx"
    completed(True)
    assert paths[0].exists() and not dialog.pending
    assert "not yet saved" in dialog.status.GetValue()


def test_busy_scan_keeps_copies_for_explicit_retry_without_recopied_source(setup):
    host, factory, dialog = choose_photos(setup)
    dialog.photos.Check(1)
    dialog.import_selected()
    host.busy = True
    host.run()
    assert not host.imports and len(dialog.pending) == 1
    assert "busy" in dialog.status.GetValue()
    host.busy = False
    dialog.import_selected()
    assert len(host.imports) == 1 and not host.tasks
    assert factory.calls.count(("copy", "second")) == 1


def test_partial_disconnect_retains_completed_copy_and_does_not_auto_import(setup):
    host, factory, dialog = choose_photos(setup)
    factory.fail_copy = "second"
    dialog.photos.SetCheckedItems([0, 1])
    dialog.import_selected()
    host.run()
    assert len(dialog.pending) == 1 and dialog.pending[0].exists()
    assert not host.imports
    assert "disconnected" in dialog.status.GetValue()
    dialog.import_selected()
    assert len(host.imports) == 1


def test_cancel_after_a_completed_copy_retains_it_without_auto_import(setup):
    host, factory, dialog = choose_photos(setup)
    factory.cancel_after_copy = True
    dialog.photos.Check(0)
    dialog.import_selected()
    host.run()
    assert len(dialog.pending) == 1 and dialog.pending[0].exists()
    assert not host.imports and "cancelled" in dialog.status.GetValue()


def test_failed_session_import_never_deletes_or_silently_acknowledges_copies(setup):
    host, _, dialog = choose_photos(setup)
    dialog.photos.Check(0)
    dialog.import_selected()
    host.run()
    paths, _, completed = host.imports[0]
    completed(False)
    assert paths[0].exists() and dialog.pending == paths
    assert "review Scan before retrying" in dialog.status.GetValue()


def test_permission_error_is_visible_and_announced_with_prerequisites(setup):
    host, factory, dialog = choose_photos(setup)
    factory.error = "Windows denied access."
    dialog.list_photos()
    host.run()
    assert "denied access" in dialog.status.GetValue()
    assert "Unlock/trust" in dialog.status.GetValue()
    assert host.said[-1] == dialog.status.GetValue()


def test_monitoring_is_separate_opt_in_and_only_offers_unchecked_new_photos(setup):
    host, factory, dialog = choose_photos(setup)
    assert not any(isinstance(call, tuple) and call[0] == "monitor" for call in factory.calls)
    dialog.photos.Check(0)
    dialog.monitor()
    assert not dialog.buttons["import"].IsEnabled()
    host.run()
    assert factory.calls[-1] == ("monitor", "opaque-device", 10, 2)
    assert len(dialog.photo_rows) == 3 and dialog.photos.GetCheckedItems() == (0,)
    assert not host.imports and not list(setup[3].iterdir())
    assert "ended after ten checks" in dialog.status.GetValue()


def test_cancellation_or_close_drops_late_list_and_monitor_callbacks(setup):
    host, factory, dialog, _ = setup
    dialog.allow.SetValue(True)
    dialog.access_changed()
    dialog.find_devices()
    dialog.cancel()
    host.run()
    assert not dialog.device_rows and "cancelled" in dialog.status.GetValue()
    dialog.find_devices()
    token = dialog.generation
    dialog.finish()
    host.run()
    dialog.offered(token, [factory.rows[0]])
    assert not dialog.photo_rows and not host.imports
    assert factory.instances[-1].stop.is_set()


def test_batch_limits_refuse_native_copy_before_worker_submission(setup):
    host, factory, dialog = choose_photos(setup)
    factory.rows = [Photo("opaque-device", str(i), "Photo.jpg", 3) for i in range(21)]
    dialog.list_photos()
    host.run()
    dialog.photos.SetCheckedItems(list(range(21)))
    dialog.import_selected()
    assert not host.tasks and "at most 20" in dialog.status.GetValue()
    dialog.photo_rows = [Photo("opaque-device", "huge", "Photo.jpg", phone.MAX_BATCH_BYTES + 1)]
    dialog.photos.Set(["huge"])
    dialog.photos.Check(0)
    dialog.import_selected()
    assert not host.tasks and not host.imports


def test_native_keyboard_controls_have_reviewable_help_and_unique_access_keys(setup):
    _, _, dialog, _ = setup
    controls = [
        dialog.allow,
        dialog.devices,
        dialog.photos,
        dialog.destination,
        dialog.status,
        *dialog.buttons.values(),
    ]
    assert all(control.GetHelpText() for control in controls)
    assert "Space" in dialog.photos.GetHelpText()
    assert dialog.GetEscapeId() == wx.ID_CANCEL
    labels = [dialog.allow.GetLabel(), *(button.GetLabel() for button in dialog.buttons.values())]
    keys = [label[label.index("&") + 1].lower() for label in labels]
    assert len(keys) == len(set(keys))
    dialog.fallback()
    assert "Do not select delete originals" in dialog.status.GetValue()
    assert "not been validated" in dialog.status.GetValue()


def test_safe_mode_command_refuses_before_opening_ui(monkeypatch):
    class Window(phone.ScanPortablePhone):
        busy = False
        said = []

        def say(self, message):
            self.said.append(message)

    monkeypatch.setattr(phone, "should_enable_safe_mode", lambda *args: True)
    window = Window()
    window.connected_phone()
    assert window.said == ["Connected-phone intake is off in Safe Mode. Use local file import."]


def test_non_windows_dialog_can_explain_fallback_but_never_accesses_devices(
    wx_session_app, tmp_path, monkeypatch
):
    monkeypatch.setattr(phone.sys, "platform", "linux")
    host, factory = Host(), Factory()
    dialog = phone.PortablePhoneDialog(host, tmp_path, backend_factory=factory)
    try:
        assert not dialog.allow.IsEnabled()
        assert "unavailable" in dialog.status.GetValue()
        dialog.allow.SetValue(True)
        dialog.find_devices()
        assert not host.tasks and not factory.instances
        dialog.fallback()
        assert "Windows Photos Import" in dialog.status.GetValue()
    finally:
        dialog.finish()
        dialog.Destroy()
        host.Destroy()


def test_monitor_offer_limit_cancels_without_unbounded_growth(setup, monkeypatch):
    host, _, dialog = choose_photos(setup)
    monkeypatch.setattr(phone, "MAX_OBJECTS", len(dialog.photo_rows))
    dialog.monitor()
    host.run()
    assert len(dialog.photo_rows) == 2 and not host.imports
    assert dialog.stop.is_set()
    assert "photo-list limit" in dialog.status.GetValue()


def test_command_uses_explicit_copy_folder_and_always_finishes_dialog(monkeypatch, tmp_path):
    calls = []

    class Window(phone.ScanPortablePhone):
        busy = False

        def say(self, message):
            calls.append(message)

    class Folder:
        def __init__(self, *args, **kwargs):
            assert kwargs["style"] & wx.DD_DIR_MUST_EXIST

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def GetPath(self):
            return str(tmp_path)

    class Dialog(Folder):
        def __init__(self, host, destination):
            assert destination == tmp_path
            calls.append("dialog")

        def finish(self):
            calls.append("finish")

    monkeypatch.setattr(phone, "should_enable_safe_mode", lambda *args: False)
    monkeypatch.setattr(phone.wx, "DirDialog", Folder)
    monkeypatch.setattr(phone, "PortablePhoneDialog", Dialog)
    monkeypatch.setattr(phone, "show_modal_dialog", lambda *args: wx.ID_OK)
    Window().connected_phone()
    assert calls == ["dialog", "finish"]


def test_standalone_launcher_dispatches_wpd_before_gui(monkeypatch):
    import sys

    from quill.io.scanning import portable_device
    from standalone.quillscan import launcher

    calls = []
    monkeypatch.setattr(sys, "argv", ["QuillScan.exe", "--quill-scan-wpd-helper"])
    monkeypatch.setattr(
        portable_device, "dispatch_helper_mode", lambda: calls.append("wpd") or True
    )
    assert launcher.main() == 0
    assert calls == ["wpd"]


def test_refresh_preserves_only_exact_photo_identity_and_review_count(setup):
    host, factory, dialog = choose_photos(setup)
    first, second = factory.rows
    dialog.photos.SetCheckedItems([0, 1])
    dialog.sync()
    assert "2 of 2 checked" in dialog.checked_summary.GetValue()
    factory.rows = [Photo(second.device_id, second.object_id, second.name, 15), first]
    dialog.list_photos()
    host.run()
    assert tuple(dialog.photos.GetCheckedItems()) == (1,)
    assert "1 of 2 checked" in dialog.checked_summary.GetValue()
    assert first.name in dialog.checked_summary.GetValue()


def test_bulk_check_controls_are_review_only(setup):
    host, factory, dialog = choose_photos(setup)
    for index, expected in ((0, (0, 1)), (1, ()), (2, (0, 1))):
        button = dialog.bulk[index]
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
        button.GetEventHandler().ProcessEvent(event)
        assert tuple(dialog.photos.GetCheckedItems()) == expected
    assert not host.tasks
    assert not any(isinstance(call, tuple) and call[0] == "copy" for call in factory.calls)
