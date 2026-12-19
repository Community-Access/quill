"""Drive the real wx replacement dialogs with generated verification data."""

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import wx
from device_dialog import DeviceDialog, replacement_profile
from enrolled import Device, raw

settings = json.load(sys.stdin)
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # the source checkout
from quill.platform.windows.dpi_awareness import enable_dpi_awareness  # noqa: E402

enable_dpi_awareness()  # before the App, or Windows blurs it at 150% (#1702)
app = wx.App()
keyboard = wx.UIActionSimulator()
failures = []


def settle():
    wx.Yield()
    time.sleep(0.03)


def press(button):
    button.SetFocus()
    settle()
    keyboard.Char(wx.WXK_SPACE)
    settle()


def until(fn):
    deadline = time.monotonic() + 8
    while not fn():
        if time.monotonic() > deadline:
            raise AssertionError("Timed out waiting for dialog state")
        settle()


def drive(dialog, fn):
    def execute():
        try:
            fn()
        except BaseException as exc:
            failures.append(exc)
            if dialog.IsModal():
                dialog.EndModal(wx.ID_CANCEL)

    wx.CallLater(150, execute)
    result = dialog.ShowModal()
    if failures:
        raise failures[0]
    return result


def fill(dialog):
    dialog.vault.SetValue(settings["vault"])
    dialog.token.SetValue(settings["token"])


owner = Device(settings["token"], settings["vault"], settings["port"])
owner.credential = raw(settings["credential"])
with DeviceDialog(None, "pair", port=settings["port"]) as pairing:

    def pair_flow():
        fill(pairing)
        press(pairing.action)
        until(lambda: pairing.sent)
        code = pairing.pair.GetValue()
        press(pairing.action)
        until(lambda: "Still pending" in pairing.status.GetValue())
        trusted = SimpleNamespace(device=owner, key=raw(settings["key"]))
        with DeviceDialog(pairing, "approve", trusted=trusted) as approval:

            def approve_flow():
                approval.pair.SetValue(code)
                press(approval.action)

            assert drive(approval, approve_flow) == wx.ID_OK
        press(pairing.action)

    assert drive(pairing, pair_flow) == wx.ID_OK
    assert pairing.result[1] == raw(settings["key"])

with DeviceDialog(None, "kit", port=settings["port"]) as recovery:

    def kit_flow():
        fill(recovery)
        press(recovery.action)
        until(lambda: "Paste the complete" in recovery.status.GetValue())
        assert recovery.status.HasFocus()
        recovery.kit.SetValue(json.dumps(settings["kit"]))
        press(recovery.action)

    assert drive(recovery, kit_flow) == wx.ID_OK
    dev, key = recovery.result
    recovered, folder = replacement_profile(
        dev, settings["vault"], key, Path(settings["directory"])
    )
    recovered.sync()
    assert [v["title"] for v in recovered.heads().values()] == ["Fictional library book"]
    assert (folder / "device.json").is_file()
    recovered.db.close()
print(
    "PASS wx keyboard trusted/candidate approval, pending, "
    "kit validation and replacement profile sync"
)
