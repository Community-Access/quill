"""End-to-end development fixture. Requires an unused port 5058 and Chromium."""

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from client import URL, Store
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--native-python", help="Python with wxPython; requires desktop display")
args = parser.parse_args()
with tempfile.TemporaryDirectory() as folder:
    db = Path(folder) / "client.db"
    relay = Path(folder) / "relay.db"
    if args.native_python:
        subprocess.run([args.native_python, "smoke_native.py", str(db)], check=True)
    else:
        store = Store(db)
        store.write("Fictional library book")
        store.db.close()
    store = Store(db)
    try:
        store.sync()
    except OSError:
        pass
    else:
        raise RuntimeError("Stop the existing relay before running this test.")
    assert store.db.execute("SELECT count(*) FROM events WHERE pending=1").fetchone()[0]
    process = subprocess.Popen(
        [sys.executable, "server.py"], env={**os.environ, "QUILL_RELAY_DB": str(relay)}
    )
    try:
        for _ in range(100):
            try:
                with urlopen(URL, timeout=1):
                    break
            except OSError:
                time.sleep(0.05)
        store.sync()
        # Simulate lost acknowledgement; replay the identical envelope.
        store.db.execute("UPDATE events SET pending=1")
        store.db.commit()
        store.sync()
        parent, original = next(iter(store.heads().items()))
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=shutil.which("chromium") or None)
            page = browser.new_page()
            page.goto(URL)
            page.get_by_label("Development enrollment from desktop").fill(store.enrollment())
            page.get_by_role("button", name="Unlock").press("Enter")
            field = page.get_by_role("textbox", name="Open. Edit title: Fictional library book")
            field.wait_for()
            assert page.get_by_role("button", name="Refresh tasks").evaluate(
                "e=>e===document.activeElement"
            )
            # Desktop changes while the browser still holds the previous head.
            store.write("Desktop revised title", False, original["task"], [parent])
            store.sync()
            field.fill("Browser revised title")
            page.get_by_role("button", name="Save title for Fictional library book").press("Enter")
            page.get_by_text("Conflicting versions retained. Review both titles.").wait_for()
            assert page.get_by_role("listitem").count() == 2
            assert page.evaluate("document.activeElement.value") == "Browser revised title"
            browser.close()
        store.sync()
        assert sorted(r["title"] for r in store.heads().values()) == [
            "Browser revised title",
            "Desktop revised title",
        ]
        with sqlite3.connect(relay) as server_db:
            rows = server_db.execute("SELECT id,blob FROM events").fetchall()
            assert len(rows) == store.db.execute("SELECT count(*) FROM events").fetchone()[0]
        eid, blob = rows[0]
        altered = rows[-1][1]
        req = Request(
            store.url,
            data=json.dumps(dict(id=eid, blob=altered)).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            urlopen(req)
        except HTTPError as e:
            assert e.code == 409
        else:
            raise AssertionError("Different replay bytes accepted")
        for path in [relay]:
            disk = path.read_bytes()
            assert all(
                s not in disk
                for s in [
                    b"Fictional library book",
                    b"Desktop revised title",
                    b"Browser revised title",
                    store.key,
                ]
            )
        print(
            "Offline persistence, retries, altered replay, Chromium Web Crypto edits, "
            "deterministic conflict and ciphertext relay passed."
        )
    finally:
        store.db.close()
        process.terminate()
        process.wait()
