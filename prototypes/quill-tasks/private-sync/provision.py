"""Local lab bootstrap only. Requires a separately issued valid account token."""

import argparse
import getpass
import json
import os
from pathlib import Path

from enrolled import ConnectedStore, Device, b64


def create_private(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        json.dump(data, stream)
        stream.flush()
        os.fsync(stream.fileno())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("device_profile", type=Path)
    parser.add_argument("offline_kit", type=Path)
    args = parser.parse_args()
    if args.device_profile.exists() or args.offline_kit.exists():
        parser.error("Choose new paths. Existing profiles and recovery kits are preserved.")
    store = ConnectedStore(args.database)
    device = Device(getpass.getpass("Account access token: "), store.vault)
    kit = device.recovery_kit()
    create_private(args.offline_kit, dict(vault=store.vault, **kit))
    create_private(
        args.device_profile,
        dict(
            vault=store.vault,
            device=device.id,
            private=b64(device.private),
            credential=b64(device.credential),
        ),
    )
    device.bootstrap(store.key, kit)
    print("Workspace registered. Secure the recovery kit separately.")
