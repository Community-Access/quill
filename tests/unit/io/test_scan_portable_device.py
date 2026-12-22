"""Offline WPD contract tests. No real COM device is activated."""

from __future__ import annotations

import base64
import ctypes as c
import io
import json
import sys
import threading
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from quill.io.scanning import portable_device as intake
from quill.io.scanning import portable_device_native as native


def runner(result):
    return lambda request, stop, timeout: result


def test_explicit_device_selection_and_copy_never_overwrites(tmp_path):
    calls = []

    def run(request, stop, timeout):
        calls.append(request)
        if request["operation"] == "photos":
            return [{"id": "wpd-object-not-a-path", "name": "../IMG.jpg", "size": 3}]
        return base64.b64encode(b"abc").decode()

    backend = intake.PhotoIntake(runner=run)
    photo = backend.list_photos("opaque-device-id")[0]
    target = tmp_path / "chosen.jpg"
    assert backend.copy_photo(photo, target) == target
    assert target.read_bytes() == b"abc"
    assert not (tmp_path.parent / "IMG.jpg").exists()
    with pytest.raises(FileExistsError):
        backend.copy_photo(photo, target)
    assert target.read_bytes() == b"abc"
    assert calls[0] == {"operation": "photos", "device_id": "opaque-device-id"}
    assert calls[1]["object_id"] == "wpd-object-not-a-path"


@pytest.mark.parametrize("payload", ["YQ==", "YWJjZA==", "!!!!", {}, None])
def test_short_oversized_or_invalid_stream_never_creates_target(tmp_path, payload):
    backend = intake.PhotoIntake(runner=runner(payload))
    with pytest.raises(intake.PortableDeviceError):
        backend.copy_photo(intake.Photo("device", "object", "photo.jpg", 3), tmp_path / "photo")
    assert list(tmp_path.iterdir()) == []


def test_cancelled_copy_never_calls_backend(tmp_path):
    stop = threading.Event()
    stop.set()
    backend = intake.PhotoIntake(
        runner=lambda *args: pytest.fail("cancelled backend invoked"), stop=stop
    )
    with pytest.raises(intake.PortableDeviceError, match="cancelled"):
        backend.copy_photo(intake.Photo("device", "object", "photo.jpg", 3), tmp_path / "photo")


def test_polling_baselines_existing_and_offers_only_new_without_copying():
    snapshots = iter([
        [{"id": "old", "name": "old.jpg", "size": 3}],
        [
            {"id": "old", "name": "old.jpg", "size": 3},
            {"id": "new", "name": "new.jpg", "size": 3},
        ],
        [{"id": "new", "name": "new.jpg", "size": 3}],
    ])

    def run(request, *args):
        assert request == {"operation": "photos", "device_id": "chosen"}
        return next(snapshots)

    class Stop:
        def is_set(self):
            return False

        def wait(self, interval):
            return False

    backend = intake.PhotoIntake(runner=run, stop=Stop())
    offered = list(backend.monitor("chosen", checks=2, interval=1))
    assert [[photo.object_id for photo in batch] for batch in offered] == [["new"], []]


@pytest.mark.parametrize("checks, interval", [(0, 1), (101, 1), (1, 0), (1, float("nan"))])
def test_unbounded_polling_is_rejected(checks, interval):
    backend = intake.PhotoIntake(runner=lambda *args: pytest.fail("invalid polling invoked"))
    with pytest.raises(ValueError):
        list(backend.monitor("chosen", checks=checks, interval=interval))


@pytest.mark.parametrize(
    "rows",
    [
        [{"id": "x", "name": "x.jpg", "size": intake.MAX_BYTES + 1}],
        [{"id": "x", "name": "x.jpg", "size": True}],
        [{"id": "x", "name": "x.jpg", "size": 0}],
        [{"id": "x", "name": "x.jpg", "size": 3}] * 2,
        [None],
    ],
)
def test_invalid_metadata_is_rejected(rows):
    with pytest.raises(intake.PortableDeviceError):
        intake.PhotoIntake(runner=runner(rows)).list_photos("chosen")


def test_native_dispatch_requires_explicit_device_and_valid_size():
    class Backend:
        @contextmanager
        def opened(self, device):
            assert device == "chosen"
            yield "content"

        def copy(self, content, object_id, size):
            assert (content, object_id, size) == ("content", "selected", 3)
            return "YWJj"

    assert (
        native.execute(
            {"operation": "copy", "device_id": "chosen", "object_id": "selected", "size": 3},
            Backend(),
        )
        == "YWJj"
    )
    with pytest.raises(intake.PortableDeviceError):
        native.execute({"operation": "photos"}, Backend())
    with pytest.raises(intake.PortableDeviceError):
        native.execute(
            {"operation": "copy", "device_id": "chosen", "object_id": "selected", "size": -1},
            Backend(),
        )


def test_native_dcim_enumeration_excludes_other_images_and_videos():
    objects = {
        "store": {3: "DEVICE", 4: "Storage", 7: native.FUNCTIONAL},
        "dcim": {3: "store", 4: "DCIM", 7: native.FOLDER},
        "other": {3: "store", 4: "Outside", 7: native.IMAGE},
        "folder": {3: "dcim", 4: "100APPLE", 7: native.FOLDER},
        "photo": {3: "folder", 4: "IMG_1", 7: native.IMAGE, 11: 3, 12: "IMG_1.HEIC"},
        "video": {3: "folder", 4: "Video", 7: native.IMAGE, 11: 3, 12: "IMG_2.MOV"},
    }
    backend, content = enumeration_backend(objects)
    assert backend.photos(content) == [{"id": "photo", "name": "IMG_1.HEIC", "size": 3}]


def enumeration_backend(objects):
    class Values:
        def __init__(self, data):
            self.data = data

        def GetGuidValue(self, key):
            return self.data[key._obj.value]

        def GetUnsignedLargeIntegerValue(self, key):
            return self.data[key._obj.value]

    class Keys:
        def Add(self, key):
            assert key._obj.value in (3, 4, 7, 11, 12)

    class Properties:
        def GetValues(self, object_id, keys):
            return Values(objects[object_id])

    content = SimpleNamespace(Properties=lambda: Properties())
    backend = object.__new__(native.Wpd)
    backend.api = SimpleNamespace(IPortableDeviceKeyCollection=object())
    backend.types = SimpleNamespace(PortableDeviceKeyCollection=object())
    backend.create = lambda *args, **kwargs: Keys()
    backend.key = lambda group, pid: c.c_ulong(pid)
    backend.string = lambda values, key: values.data[key.value]
    backend.children = lambda content, parent: iter([
        object_id for object_id, values in objects.items() if values[3] == parent
    ])
    return backend, content


def test_missing_dcim_is_explicitly_unsupported():
    backend, content = enumeration_backend({
        "store": {3: "DEVICE", 4: "Storage", 7: native.FUNCTIONAL}
    })
    with pytest.raises(intake.PortableDeviceError, match="no DCIM"):
        backend.photos(content)


def test_native_object_budget_is_not_a_silently_truncated_list(monkeypatch):
    backend, content = enumeration_backend({
        "dcim": {3: "DEVICE", 4: "DCIM", 7: native.FOLDER},
        "photo": {3: "dcim", 4: "IMG", 7: native.IMAGE, 11: 3, 12: "IMG.jpg"},
    })
    monkeypatch.setattr(native, "MAX_OBJECTS", 2)
    with pytest.raises(intake.PortableDeviceError, match="object limit"):
        backend.photos(content)


def test_native_repeated_object_is_rejected():
    backend, content = enumeration_backend({"dcim": {3: "DEVICE", 4: "DCIM", 7: native.FOLDER}})
    backend.children = lambda content, parent: iter(["dcim", "dcim"])
    with pytest.raises(intake.PortableDeviceError, match="repeated"):
        backend.photos(content)


def test_native_depth_budget_is_bounded():
    objects = {
        str(index): {
            3: "DEVICE" if index == 0 else str(index - 1),
            4: "DCIM" if index == 0 else "folder",
            7: native.FOLDER,
        }
        for index in range(17)
    }
    backend, content = enumeration_backend(objects)
    with pytest.raises(intake.PortableDeviceError, match="folder-depth"):
        backend.photos(content)


@pytest.mark.parametrize("frozen", [True, False])
def test_helper_timeout_reaps_only_owned_child(monkeypatch, frozen):
    class Process:
        killed = False

        def communicate(self, input=None, timeout=None):
            if timeout is not None:
                raise intake.subprocess.TimeoutExpired("owned WPD child", timeout)
            return b"", b""

        def poll(self):
            return 0 if self.killed else None

        def kill(self):
            self.killed = True

    process = Process()
    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.setattr(intake.sys, "frozen", frozen, raising=False)
    monkeypatch.delenv(intake.HELPER_ENV, raising=False)
    monkeypatch.setattr(intake.subprocess, "Popen", lambda *args, **kwargs: process)
    import time

    ticks = iter([0, 0, 2])
    monkeypatch.setattr(time, "monotonic", lambda: next(ticks))
    with pytest.raises(intake.PortableDeviceError, match="timed out"):
        intake._run({"operation": "devices"}, threading.Event(), 1)
    assert process.killed


def test_frozen_helper_cancellation_reaps_its_child(monkeypatch):
    stop = threading.Event()

    class Process:
        killed = False

        def communicate(self, input=None, timeout=None):
            if timeout is not None:
                stop.set()
                raise intake.subprocess.TimeoutExpired("owned child", timeout)
            return b"", b""

        def poll(self):
            return 0 if self.killed else None

        def kill(self):
            self.killed = True

    process = Process()
    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.setattr(intake.sys, "frozen", True, raising=False)
    monkeypatch.delenv(intake.HELPER_ENV, raising=False)
    monkeypatch.setattr(intake.subprocess, "Popen", lambda *args, **kwargs: process)
    with pytest.raises(intake.PortableDeviceError, match="cancelled"):
        intake._run({"operation": "devices"}, stop, 30)
    assert process.killed


@pytest.mark.parametrize("frozen", [True, False])
def test_fixed_helper_command_and_bounded_stdin_for_source_and_frozen(monkeypatch, frozen):
    launches = []
    request = {"operation": "photos", "device_id": "explicit-id"}

    class Process:
        returncode = 0
        stdout = io.BytesIO(b'{"result": []}')

        def communicate(self, input=None, timeout=None):
            if timeout is not None:
                assert json.loads(input) == request
                self.reply = self.stdout.read()
            return self.reply, b""

        def poll(self):
            return 0

    def start(args, **kwargs):
        launches.append((args, kwargs))
        return Process()

    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.setattr(intake.sys, "frozen", frozen, raising=False)
    monkeypatch.delenv(intake.HELPER_ENV, raising=False)
    monkeypatch.setattr(intake.subprocess, "Popen", start)
    assert intake._run(request, threading.Event(), 30) == []
    args, options = launches[0]
    expected = [sys.executable]
    if not frozen:
        expected += ["-m", "quill.io.scanning.portable_device_native"]
    assert args == [*expected, intake.HELPER_SWITCH]
    assert options["stdin"] == options["stdout"] == intake.subprocess.PIPE
    assert options["env"][intake.HELPER_ENV] == "1"
    assert options["cwd"] is None if frozen else options["cwd"] is not None
    assert options.get("shell", False) is False


def test_frozen_helper_cannot_recursively_start_the_app(monkeypatch):
    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.setattr(intake.sys, "frozen", True, raising=False)
    monkeypatch.setenv(intake.HELPER_ENV, "1")
    monkeypatch.setattr(intake.subprocess, "Popen", lambda *a, **kw: pytest.fail("recursive spawn"))
    with pytest.raises(intake.PortableDeviceError, match="cannot start another helper"):
        intake._run({"operation": "devices"}, threading.Event(), 30)


def test_non_windows_runner_never_starts_even_a_frozen_app(monkeypatch):
    monkeypatch.setattr(intake.sys, "platform", "linux")
    monkeypatch.setattr(intake.sys, "frozen", True, raising=False)
    monkeypatch.setattr(
        intake.subprocess, "Popen", lambda *a, **kw: pytest.fail("non-Windows spawn")
    )
    with pytest.raises(intake.PortableDeviceError, match="requires Windows"):
        intake._run({"operation": "devices"}, threading.Event(), 30)


def test_helper_output_reader_has_a_fixed_memory_ceiling():
    class Stream:
        def read(self, size):
            assert size == intake.MAX_REPLY + 1
            return b'{"result": []}'

        def close(self):
            self.closed = True

    stream = Stream()
    output = intake._BoundedOutput(stream)
    assert output.read() == b'{"result": []}'
    output.close()
    assert stream.closed


def test_oversized_request_is_rejected_before_starting_a_child(monkeypatch):
    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.delenv(intake.HELPER_ENV, raising=False)
    monkeypatch.setattr(
        intake.subprocess, "Popen", lambda *a, **kw: pytest.fail("oversized request")
    )
    with pytest.raises(intake.PortableDeviceError, match="request exceeds"):
        intake._run(
            {"operation": "photos", "device_id": "x" * intake.MAX_REQUEST}, threading.Event(), 30
        )


@pytest.mark.parametrize("args", [[], ["normal"], ["normal", intake.HELPER_SWITCH]])
def test_dispatch_hook_leaves_normal_launches_untouched(monkeypatch, args):
    monkeypatch.setattr(
        native, "_helper_stdio", lambda: pytest.fail("normal app opened helper pipes")
    )
    assert intake.dispatch_helper_mode(args) is False


def test_simulated_windowed_frozen_dispatch_uses_inherited_pipes_without_gui(monkeypatch):
    request = {"operation": "photos", "device_id": "chosen"}
    source = io.BytesIO(json.dumps(request).encode())

    class Destination(io.BytesIO):
        captured = b""

        def close(self):
            if not self.closed:
                self.captured = self.getvalue()
            super().close()

    destination = Destination()
    opened = []

    def open_pipe(handle, mode):
        opened.append((handle, mode))
        return source if mode == "rb" else destination

    monkeypatch.setattr(native.sys, "platform", "win32")
    monkeypatch.setattr(native.sys, "frozen", True, raising=False)
    monkeypatch.setattr(native.sys, "stdin", None)
    monkeypatch.setattr(native.sys, "stdout", None)
    monkeypatch.setattr(native, "_open_pipe", open_pipe)
    monkeypatch.setattr(native, "_bindings", lambda: ("api", "types"))
    monkeypatch.setattr(native, "Wpd", lambda *args: "mock-backend")

    def execute(received, backend):
        assert received == request and backend == "mock-backend"
        return [{"id": "photo", "name": "IMG.jpg", "size": 3}]

    monkeypatch.setattr(native, "execute", execute)
    assert intake.dispatch_helper_mode([intake.HELPER_SWITCH]) is True
    assert opened == [(-10, "rb"), (-11, "wb")]
    assert json.loads(destination.captured)["result"][0]["id"] == "photo"


@pytest.mark.parametrize(
    "args, payload, message",
    [
        ([intake.HELPER_SWITCH, "extra"], b"{}", "arguments"),
        ([intake.HELPER_SWITCH], b"{", "could not read"),
        ([intake.HELPER_SWITCH], b" " * (intake.MAX_REQUEST + 1), "request exceeds"),
    ],
)
def test_frozen_dispatch_consumes_invalid_modes_without_device_or_gui(
    monkeypatch, args, payload, message
):
    output = io.StringIO()
    monkeypatch.setattr(native.sys, "platform", "win32")
    monkeypatch.setattr(native.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(payload)))
    monkeypatch.setattr(native.sys, "stdout", output)
    monkeypatch.setattr(native, "_bindings", lambda: pytest.fail("invalid request loaded COM"))
    assert intake.dispatch_helper_mode(args) is True
    assert message in json.loads(output.getvalue())["error"]


def test_missing_windowed_pipe_still_consumes_helper_mode(monkeypatch):
    monkeypatch.setattr(native.sys, "stdin", None)
    monkeypatch.setattr(native.sys, "stdout", None)
    monkeypatch.setattr(
        native, "_open_pipe", lambda *args: (_ for _ in ()).throw(OSError("no pipe"))
    )
    monkeypatch.setattr(native, "_bindings", lambda: pytest.fail("missing pipe loaded COM"))
    assert intake.dispatch_helper_mode([intake.HELPER_SWITCH]) is True


def test_non_windows_dispatch_consumes_mode_without_com(monkeypatch):
    output = io.StringIO()
    monkeypatch.setattr(native.sys, "platform", "linux")
    monkeypatch.setattr(native.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"{}")))
    monkeypatch.setattr(native.sys, "stdout", output)
    monkeypatch.setattr(native, "_bindings", lambda: pytest.fail("non-Windows COM"))
    assert intake.dispatch_helper_mode([intake.HELPER_SWITCH]) is True
    assert "unavailable on this platform" in json.loads(output.getvalue())["error"]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows inherited handle API")
@pytest.mark.parametrize("file_type", [3, 2])
def test_windowed_pipe_handle_is_verified_and_only_its_duplicate_is_owned(monkeypatch, file_type):
    import msvcrt

    calls = []

    class Function:
        def __init__(self, function):
            self.function = function

        def __call__(self, *args):
            return self.function(*args)

    def duplicate(source_process, original, target_process, result, access, inherit, flags):
        assert (source_process, original, target_process, access, inherit, flags) == (
            10,
            20,
            10,
            0,
            False,
            2,
        )
        result._obj.value = 30
        calls.append("duplicate")
        return True

    kernel = SimpleNamespace(
        GetStdHandle=Function(lambda handle: 20),
        GetFileType=Function(lambda handle: file_type),
        GetCurrentProcess=Function(lambda: 10),
        DuplicateHandle=Function(duplicate),
        CloseHandle=Function(lambda handle: calls.append(("closed", handle))),
    )
    monkeypatch.setattr(native.c, "WinDLL", lambda *args, **kwargs: kernel)

    def fd(handle, flags):
        assert handle == 30 and flags & native.os.O_BINARY
        calls.append("descriptor")
        return 40

    stream = io.BytesIO()
    monkeypatch.setattr(msvcrt, "open_osfhandle", fd)
    monkeypatch.setattr(native.os, "fdopen", lambda descriptor, mode: stream)
    if file_type == 3:
        assert native._open_pipe(-10, "rb") is stream
        assert calls == ["duplicate", "descriptor"]
    else:
        with pytest.raises(intake.PortableDeviceError, match="explicit inherited"):
            native._open_pipe(-10, "rb")
        assert calls == []


def test_native_discovery_uses_bounded_allocations_and_frees_returned_ids():
    class Manager:
        def _IPortableDeviceManager__com_GetDevices(self, ids, count):
            if ids is None:
                count._obj.value = 2
            else:
                assert len(ids) == 2 and count._obj.value == 2
                ids[0], ids[1] = "opaque-one", "opaque-two"

        def _IPortableDeviceManager__com_GetDeviceFriendlyName(self, device, name, count):
            assert len(name) == 512 and count._obj.value == 512
            name.value = device + "-name"

    backend = object.__new__(native.Wpd)
    backend.api = SimpleNamespace(PortableDeviceManager=object(), IPortableDeviceManager=object())
    backend.create = lambda *args, **kwargs: Manager()
    freed = []
    backend.free = freed.append
    assert backend.devices() == [
        {"id": "opaque-one", "name": "opaque-one-name"},
        {"id": "opaque-two", "name": "opaque-two-name"},
    ]
    assert len(freed) == 2 and all(freed)


@pytest.mark.parametrize(
    "code, message",
    [
        (0x80070005, "denied photo access"),
        (0x8007048F, "disconnected"),
        (0x80004005, "Windows WPD could not read"),
    ],
)
def test_native_errors_are_safe_and_actionable_without_device_access(monkeypatch, code, message):
    class Error(Exception):
        hresult = code

    monkeypatch.setattr(native, "_bindings", lambda: (_ for _ in ()).throw(Error("private ID")))
    monkeypatch.setattr(native.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"{}")))
    output = io.StringIO()
    monkeypatch.setattr(native.sys, "stdout", output)
    native.main()
    reply = json.loads(output.getvalue())
    assert message in reply["error"]
    assert "private ID" not in reply["error"]


def test_destination_write_failure_removes_only_its_new_incomplete_copy(tmp_path, monkeypatch):
    target = tmp_path / "photo"
    stop = threading.Event()
    data = b"a" * 70000
    backend = intake.PhotoIntake(runner=runner(base64.b64encode(data).decode()), stop=stop)
    original_open = type(target).open

    @contextmanager
    def opened(path, *args, **kwargs):
        with original_open(path, *args, **kwargs) as output:

            class Writer:
                def write(self, chunk):
                    output.write(chunk)
                    stop.set()

            yield Writer()

    monkeypatch.setattr(type(target), "open", opened)
    with pytest.raises(intake.PortableDeviceError, match="cancelled"):
        backend.copy_photo(intake.Photo("device", "selected", "photo.jpg", len(data)), target)
    assert not target.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows path policy")
@pytest.mark.parametrize("destination", [r"\\server\share\photo.jpg", r"\\?\C:\photo.jpg"])
def test_namespace_and_network_destinations_are_refused_before_device_access(destination):
    from pathlib import Path

    backend = intake.PhotoIntake(
        runner=lambda *args: pytest.fail("unsafe destination invoked device")
    )
    with pytest.raises(intake.PortableDeviceError, match="local destination"):
        backend.copy_photo(intake.Photo("device", "selected", "photo.jpg", 3), Path(destination))


@pytest.mark.skipif(sys.platform != "win32", reason="Installed Windows WPD type libraries")
def test_supported_type_generation_and_read_only_open_without_device_activation():
    api, types = native._bindings()
    calls = []

    class Values:
        def SetStringValue(self, key, value):
            assert key._obj.pid == 2
            calls.append(("client", value))

        def SetUnsignedIntegerValue(self, key, value):
            assert key._obj.pid == 9
            calls.append(("access", value))

    class Device:
        def Open(self, device, values):
            assert isinstance(values, Values)
            calls.append(("open", device))

        def Content(self):
            return "content"

        def Close(self):
            calls.append(("close",))

    def create(cls, interface):
        if cls is types.PortableDeviceValues:
            assert interface is api.IPortableDeviceValues
            return Values()
        assert cls is api.PortableDevice and interface is api.IPortableDevice
        return Device()

    backend = native.Wpd(api, types, create=create, free=lambda pointer: None)
    with backend.opened("explicit-id") as content:
        assert content == "content"
    assert calls == [
        ("client", "QUILL Scan"),
        ("access", 0x80000000),
        ("open", "explicit-id"),
        ("close",),
    ]
    # These are local property bags, not portable-device COM activations.
    values = native.Wpd(api, types).create(
        types.PortableDeviceValues, interface=api.IPortableDeviceValues
    )
    key = backend.key(native.CLIENT, 2)
    values.SetStringValue(c.byref(key), "Offline property bag")
    assert native.Wpd(api, types).string(values, key) == "Offline property bag"


@pytest.mark.skipif(sys.platform != "win32", reason="Installed Windows WPD type libraries")
def test_native_stream_requests_read_only_and_bounds_chunk_size():
    api, types = native._bindings()
    calls = []

    class Reader:
        def _ISequentialStream__com_RemoteRead(self, buffer, amount, fetched):
            calls.append(("read", amount))
            data = b"abc" if len(calls) == 2 else b""
            for index, byte in enumerate(data):
                buffer[index] = byte
            fetched._obj.value = len(data)

    reader = Reader()

    class Resources:
        def _IPortableDeviceResources__com_GetStream(self, oid, key, mode, optimal, stream):
            assert oid == "chosen" and key._obj.pid == 0 and mode == 0
            calls.append(("stream", mode))

    class Content:
        def Transfer(self):
            return Resources()

    backend = native.Wpd(api, types, create=lambda *args, **kwargs: None, free=lambda p: None)
    backend.photos = lambda content: [{"id": "chosen", "size": 3}]
    # The output COM stream is mocked, but its installed interface is real.
    original_pointer = c.POINTER
    original_byref = c.byref
    fake_stream = SimpleNamespace(QueryInterface=lambda interface: reader)
    from unittest.mock import patch

    with (
        patch.object(
            native.c,
            "POINTER",
            side_effect=lambda cls: (
                (lambda: fake_stream) if cls is api.IStream else original_pointer(cls)
            ),
        ),
        patch.object(
            native.c,
            "byref",
            side_effect=lambda obj: (
                SimpleNamespace(_obj=obj) if obj is fake_stream else original_byref(obj)
            ),
        ),
    ):
        assert backend.copy(Content(), "chosen", 3) == "YWJj"
    assert calls == [("stream", 0), ("read", 4), ("read", 1)]
    assert original_pointer is c.POINTER
