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


def create_app():
    from desktop import create_app as create_desktop_app

    return create_desktop_app()


def create_window(store):
    from desktop import Frame

    return Frame(store)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("device_profile", type=Path)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Choose the existing local workspace database")
    store = ConnectedStore(args.database)
    attach(
        store,
        json.loads(args.device_profile.read_text()),
        getpass.getpass("Account access token: "),
    )
    app = create_app()
    frame = create_window(store)
    frame.Show()
    app.MainLoop()
