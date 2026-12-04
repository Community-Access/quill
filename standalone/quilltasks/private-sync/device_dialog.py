"""Local development replacement and approval dialogs."""

import json
import tempfile
from pathlib import Path
from threading import Thread
from uuid import UUID

import requests
import wx
from enrolled import ConnectedStore, Device, b64, raw
from nacl.exceptions import CryptoError
from provision import create_private


def replacement_profile(device, vault, key, directory):
    # Every replacement gets an independent directory, including after a failed setup.
    folder = Path(tempfile.mkdtemp(prefix="quill-device-", dir=directory))
    store = ConnectedStore(folder / "tasks.db")
    with store.db:
        store.db.execute("UPDATE profile SET vault=?,key=? WHERE singleton=1", (vault, key))
    store.vault, store.key, store.device = vault, key, device
    create_private(
        folder / "device.json",
        dict(
            vault=vault,
            device=device.id,
            credential=b64(device.credential),
            private=b64(device.private),
        ),
    )
    return store, folder


class DeviceDialog(wx.Dialog):
    def __init__(self, parent, mode, trusted=None, port=5059):
        titles = {
            "pair": "Ask a trusted device",
            "kit": "Use offline recovery kit",
            "approve": "Approve a replacement device",
        }
        super().__init__(parent, title=titles[mode])
        self.mode, self.trusted, self.port = mode, trusted, port
        self.device = self.result = None
        self.sent = self.working = False
        layout = wx.BoxSizer(wx.VERTICAL)

        def add(ctrl):
            layout.Add(ctrl, 0, wx.EXPAND | wx.ALL, 4)
            return ctrl

        def field(label, style=0):
            add(wx.StaticText(self, label=label))
            box = add(wx.TextCtrl(self, style=style, size=(470, -1)))
            box.SetName(label)
            return box

        if mode != "approve":
            self.vault = field("Workspace ID")
            self.token = field("Account access token", wx.TE_PASSWORD)
        if mode == "kit":
            self.kit = field("Offline kit JSON", wx.TE_PASSWORD)
        else:
            add(
                wx.StaticText(
                    self, label="Compare the full pairing text directly with the other device."
                )
            )
            self.pair = field("Pairing text", wx.TE_READONLY if mode == "pair" else 0)
        self.status = field("Setup status", wx.TE_READONLY)
        self.action = add(
            wx.Button(
                self,
                label={
                    "pair": "Request approval",
                    "kit": "Recover workspace",
                    "approve": "Approve matched device",
                }[mode],
            )
        )
        self.cancel = add(wx.Button(self, wx.ID_CANCEL, "Cancel"))
        self.action.Bind(wx.EVT_BUTTON, self.submit)
        self.Bind(wx.EVT_CLOSE, self.close)
        self.SetSizerAndFit(layout)
        (self.pair if mode == "approve" else self.vault).SetFocus()

    def close(self, event):
        if self.working:
            event.Veto()
        else:
            event.Skip()

    def submit(self, event):
        if self.working:
            return
        if self.mode == "approve":
            code = self.pair.GetValue().strip()
        else:
            vault = self.vault.GetValue().strip()
            token = self.token.GetValue().strip()
            kit_text = self.kit.GetValue() if self.mode == "kit" else ""
        self.working = True
        self.action.Disable()
        self.cancel.Disable()

        def work():
            try:
                if self.mode == "approve":
                    dev, public = code.split(".")
                    self.trusted.device.approve(str(UUID(dev)), public, self.trusted.key)
                    answer = ("approved", None)
                else:
                    if not token:
                        raise ValueError("Enter a current account access token.")
                    canonical = str(UUID(vault))
                    if self.device is None:
                        self.device = Device(token, canonical, self.port)
                    self.device.token = token
                    if self.mode == "kit":
                        try:
                            kit = json.loads(kit_text)
                            if (
                                kit["vault"] != canonical
                                or len(raw(kit["private"])) != 32
                                or len(raw(kit["credential"])) != 32
                            ):
                                raise ValueError()
                        except (KeyError, TypeError, ValueError):
                            raise ValueError(
                                "Paste the complete offline kit for this workspace."
                            ) from None
                        answer = ("ready", self.device.recover(kit))
                    elif not self.sent:
                        self.device.request("POST", "/devices", self.device.details())
                        answer = ("pending", None)
                    elif self.device.request("GET", "/approval-status")["state"] == "pending":
                        answer = ("waiting", None)
                    else:
                        answer = ("ready", self.device.unlock())
            except requests.HTTPError as exc:
                answer = (
                    "error",
                    {
                        401: "Sign in again and enter a fresh access token.",
                        403: "Access denied. Check the kit or use a currently trusted device.",
                        404: "Check the workspace and device identifiers.",
                        409: "Request already handled or expired.",
                        410: "Pairing expired. Cancel and start a new request.",
                    }.get(exc.response.status_code, "Request failed."),
                )
            except CryptoError:
                answer = ("error", "This kit cannot unlock this workspace. Check your saved copy.")
            except ValueError as exc:
                answer = (
                    "error",
                    str(exc)
                    if self.mode != "approve"
                    else "Pairing text does not match. Compare both devices.",
                )
            except requests.RequestException:
                answer = ("error", "Connection unavailable. Check the local service.")
            wx.CallAfter(self.finish, *answer)

        Thread(target=work, daemon=True).start()

    def finish(self, state, value):
        self.working = False
        self.action.Enable()
        self.cancel.Enable()
        if state in ("ready", "approved"):
            self.result = (self.device, value)
            self.EndModal(wx.ID_OK)
            return
        if state == "pending":
            self.sent = True
            self.vault.SetEditable(False)
            self.action.SetLabel("Check approval")
            self.pair.SetValue(self.device.id + "." + b64(self.device.private.public_key))
            self.status.SetValue(
                "Pending. Share the pairing text through a separate trusted channel."
            )
            self.pair.SetFocus()
        else:
            if not self.sent and self.mode != "approve":
                self.device = None
            self.status.SetValue(
                value if state == "error" else "Still pending. Ask your trusted device to approve."
            )
            self.status.SetFocus()


def choose_replacement(port=5059):
    with wx.SingleChoiceDialog(
        None,
        "How would you like to unlock this replacement device?",
        "Replace a device",
        ["Ask a trusted device", "Use offline recovery kit"],
    ) as choice:
        if choice.ShowModal() != wx.ID_OK:
            return None
        mode = ("pair", "kit")[choice.GetSelection()]
    with wx.DirDialog(None, "Choose a folder for a new, separate development profile") as chooser:
        if chooser.ShowModal() != wx.ID_OK:
            return None
        folder = chooser.GetPath()
    with DeviceDialog(None, mode, port=port) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return None
        device, key = dialog.result
        vault = dialog.vault.GetValue().strip()
    return replacement_profile(device, vault, key, folder)
