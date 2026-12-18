"""Start the existing wx UI using the authenticated PostgreSQL relay adapter."""

import argparse
import getpass
import json
from pathlib import Path

from enrolled import ConnectedStore, Transport, raw


def attach(store, profile, token, port=5059):
    if profile["vault"] != store.vault:
        raise ValueError("Device profile and local workspace differ")
    store.device = Transport(token, store.vault, raw(profile["credential"]), port)


def create_window(store):
    import wx
    from desktop import Frame

    frame = Frame(store)
    menu = wx.Menu()
    approve = menu.Append(wx.ID_ANY, "&Approve replacement device...")
    frame.GetMenuBar().Append(menu, "&Devices")

    def approval(event):
        from device_dialog import DeviceDialog

        previous = wx.Window.FindFocus()
        with DeviceDialog(frame, "approve", trusted=store) as dialog:
            if dialog.ShowModal() == wx.ID_OK:
                frame.SetStatusText("Replacement device approved.")
        (previous or frame.tasks).SetFocus()

    frame.Bind(wx.EVT_MENU, approval, approve)
    return frame


if __name__ == "__main__":
    import wx

    parser = argparse.ArgumentParser()
    parser.add_argument("--replace", action="store_true", help="Open replacement device setup")
    parser.add_argument("database", type=Path, nargs="?")
    parser.add_argument("device_profile", type=Path, nargs="?")
    args = parser.parse_args()
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # the source checkout
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the App, or Windows blurs it at 150% (#1702)
    app = wx.App()
    if args.replace:
        from device_dialog import choose_replacement

        result = choose_replacement()
        if result is None:
            raise SystemExit(0)
        store, folder = result
        frame = create_window(store)
        frame.SetStatusText(f"Device unlocked. Choose Sync. Profile saved in {folder}")
    else:
        if not args.database or not args.database.is_file() or not args.device_profile:
            parser.error("Choose an existing database and device profile, or use --replace.")
        store = ConnectedStore(args.database)
        attach(
            store,
            json.loads(args.device_profile.read_text()),
            getpass.getpass("Account access token: "),
        )
        frame = create_window(store)
    frame.Show()
    app.MainLoop()
