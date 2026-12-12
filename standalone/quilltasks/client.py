"""Offline event store. Only encrypted envelopes cross the relay boundary."""

import base64
import json
import os
import sqlite3
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

URL = "http://127.0.0.1:5058"


class Store:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS profile(singleton INTEGER PRIMARY KEY "
                "CHECK(singleton=1), vault TEXT, key BLOB)"
            )
            self.db.execute(
                "INSERT OR IGNORE INTO profile VALUES(1,?,?)",
                (str(uuid4()), AESGCM.generate_key(bit_length=256)),
            )
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, blob TEXT, pending INTEGER)"
            )
        self.vault, self.key = self.db.execute("SELECT vault,key FROM profile").fetchone()
        self.url = f"{URL}/api/v1/vaults/{self.vault}/events"

    def enrollment(self):
        return self.vault + "." + base64.b64encode(self.key).decode()

    def aad(self, eid):
        return f"quill-demo-v1/{self.vault}/{eid}".encode()

    def decode(self, eid, blob):
        raw = base64.b64decode(blob, validate=True)
        return json.loads(AESGCM(self.key).decrypt(raw[:12], raw[12:], self.aad(eid)))

    def heads(self):
        events = {
            eid: self.decode(eid, b) for eid, b in self.db.execute("SELECT id,blob FROM events")
        }
        superseded = {pid for e in events.values() for pid in e["parents"]}
        return {eid: events[eid] for eid in sorted(events.keys() - superseded)}

    def write(self, title, done=False, task=None, parents=()):
        title = title.strip()
        if not 1 <= len(title) <= 500:
            raise ValueError("Use a title with 1 to 500 characters.")
        eid = str(uuid4())
        event = dict(task=task or str(uuid4()), title=title, done=done, parents=list(parents))
        nonce = os.urandom(12)
        encrypted = AESGCM(self.key).encrypt(nonce, json.dumps(event).encode(), self.aad(eid))
        with self.db:
            self.db.execute(
                "INSERT INTO events VALUES(?,?,1)",
                (eid, base64.b64encode(nonce + encrypted).decode()),
            )
        return eid

    def sync(self):
        for eid, blob in self.db.execute(
            "SELECT id,blob FROM events WHERE pending=1 ORDER BY rowid"
        ).fetchall():
            body = json.dumps(dict(id=eid, blob=blob)).encode()
            req = Request(self.url, data=body, headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=3) as reply:
                if json.load(reply)["id"] != eid:
                    raise ValueError("Unexpected receipt")
            with self.db:
                self.db.execute("UPDATE events SET pending=0 WHERE id=?", (eid,))
        with urlopen(self.url, timeout=3) as reply:
            rows = json.load(reply)
        with self.db:
            for row in rows:
                eid, blob = row["id"], row["blob"]
                self.decode(eid, blob)
                self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,0)", (eid, blob))
                if (
                    self.db.execute("SELECT blob FROM events WHERE id=?", (eid,)).fetchone()[0]
                    != blob
                ):
                    raise ValueError("Different bytes for existing event")
