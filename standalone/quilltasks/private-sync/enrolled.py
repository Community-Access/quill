"""Client-side enrollment, recovery and SQLite adapter for the prototype GUI."""

import base64
import hashlib
import os
import sys
from pathlib import Path
from uuid import uuid4

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from client import Store


def b64(data):
    return base64.b64encode(bytes(data)).decode()


def raw(value):
    return base64.b64decode(value, validate=True)


class Transport:
    def __init__(self, token, vault, credential, port=5059):
        self.token = token
        self.credential = credential
        self.url = f"http://127.0.0.1:{int(port)}/api/v1/vaults/{vault}"

    def request(self, method, path, payload=None):
        headers = {
            "Authorization": "Bearer " + self.token,
            "X-Device-Credential": b64(self.credential),
        }
        response = requests.request(
            method, self.url + path, json=payload, headers=headers, timeout=5, allow_redirects=False
        )
        if response.is_redirect:
            raise ValueError("Refusing redirect")
        response.raise_for_status()
        return response.json() if response.content else None

    def approve(self, candidate_id, confirmed_public, key):
        from nacl.public import PublicKey, SealedBox

        info = self.request("GET", "/devices/" + candidate_id)
        if info["public"] != confirmed_public:
            raise ValueError("Public key does not match separately confirmed device")
        wrap = SealedBox(PublicKey(raw(confirmed_public))).encrypt(key)
        self.request(
            "POST",
            "/devices/" + candidate_id + "/approve",
            dict(public=confirmed_public, wrapped=b64(wrap)),
        )


class Device(Transport):
    def __init__(self, token, vault, port=5059):
        from nacl.public import PrivateKey

        super().__init__(token, vault, os.urandom(32), port)
        self.private = PrivateKey.generate()
        self.id = str(uuid4())

    def details(self):
        return dict(
            device=self.id, credential=b64(self.credential), public=b64(self.private.public_key)
        )

    def wrap(self, key):
        from nacl.public import SealedBox

        return b64(SealedBox(self.private.public_key).encrypt(key))

    @staticmethod
    def recovery_kit():
        from nacl.public import PrivateKey

        return dict(private=b64(PrivateKey.generate()), credential=b64(os.urandom(32)))

    def bootstrap(self, key, kit=None):
        from nacl.public import PrivateKey, SealedBox

        kit = kit or self.recovery_kit()
        recovery = PrivateKey(raw(kit["private"]))
        self.request(
            "POST",
            "",
            {
                **self.details(),
                "wrapped": self.wrap(key),
                "recovery_box": b64(SealedBox(recovery.public_key).encrypt(key)),
                "recovery_hash": b64(hashlib.sha256(raw(kit["credential"])).digest()),
            },
        )
        return kit

    def unlock(self):
        from nacl.public import SealedBox

        return SealedBox(self.private).decrypt(raw(self.request("GET", "/key")["wrapped"]))

    def recover(self, kit):
        from nacl.public import PrivateKey, SealedBox

        wrapped = self.request("POST", "/recover", dict(recovery_credential=kit["credential"]))[
            "wrapped"
        ]
        key = SealedBox(PrivateKey(raw(kit["private"]))).decrypt(raw(wrapped))
        self.request(
            "POST",
            "/recover-device",
            {**self.details(), "wrapped": self.wrap(key), "recovery_credential": kit["credential"]},
        )
        return key


class ConnectedStore(Store):
    def sync(self):
        device = self.device
        for eid, blob in self.db.execute(
            "SELECT id,blob FROM events WHERE pending=1 ORDER BY rowid"
        ).fetchall():
            result = device.request("POST", "/events", dict(id=eid, blob=blob))
            if result["id"] != eid:
                raise ValueError("Unexpected acknowledgement")
            with self.db:
                self.db.execute("UPDATE events SET pending=0 WHERE id=?", (eid,))
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS sync_cursor(vault TEXT PRIMARY KEY, seq INTEGER)"
            )
            self.db.execute("INSERT OR IGNORE INTO sync_cursor VALUES(?,0)", (self.vault,))
        while True:
            (seq,) = self.db.execute(
                "SELECT seq FROM sync_cursor WHERE vault=?", (self.vault,)
            ).fetchone()
            page = device.request("GET", "/events?after=" + str(seq))
            with self.db:
                for event in page["events"]:
                    eid, blob = event["id"], event["blob"]
                    if event["sequence"] != seq + 1:
                        raise ValueError("Unexpected gap in sync stream")
                    self.decode(eid, blob)
                    self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,0)", (eid, blob))
                    if (
                        self.db.execute("SELECT blob FROM events WHERE id=?", (eid,)).fetchone()[0]
                        != blob
                    ):
                        raise ValueError("Event mismatch")
                    seq += 1
                self.db.execute("UPDATE sync_cursor SET seq=? WHERE vault=?", (seq, self.vault))
            if not page["more"]:
                break
