"""Local integration suite. Supply PG_BIN pointing to PostgreSQL 16 bin/."""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import jwt
import psycopg
import requests
from backend import create_app
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from db import migrate
from enrolled import ConnectedStore, Device, b64
from nacl.exceptions import CryptoError
from nacl.public import PrivateKey
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

HERE = Path(__file__).resolve().parent


def denied(status, fn):
    try:
        fn()
    except requests.HTTPError as error:
        assert error.response.status_code == status, (error.response.status_code, status)
    else:
        raise AssertionError("Request unexpectedly accepted")


def checks(directory, dsn):
    # Upgrade a populated version 1 database and an independent empty database.
    migrate(dsn, 1)
    with psycopg.connect(dsn, autocommit=True) as owner:
        old = uuid4()
        owner.execute("INSERT INTO vault VALUES(%s,0,%s,%s)", (old, bytes(80), bytes(32)))
        owner.execute("CREATE DATABASE quill_fresh")
    migrate(dsn.replace("dbname=postgres", "dbname=quill_fresh"))
    migrate(dsn)
    migrate(dsn)
    with psycopg.connect(dsn) as owner:
        assert owner.execute("SELECT sequence FROM vault WHERE id=%s", (old,)).fetchone() == (0,)
        assert owner.execute("SELECT version FROM schema_version ORDER BY version").fetchall() == [
            (1,),
            (2,),
            (3,),
        ]
        owner.execute("CREATE ROLE quill_runtime LOGIN NOSUPERUSER NOBYPASSRLS")
        owner.execute((HERE / "roles.sql").read_text())
    runtime = dsn.replace("user=quill_owner", "user=quill_runtime")
    signing = Ed25519PrivateKey.generate()
    verify = signing.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )

    def token(subject, seconds=300):
        now = int(time.time())
        return jwt.encode(
            dict(sub=subject, iat=now, exp=now + seconds, iss="test", aud="tasks"),
            signing,
            algorithm="EdDSA",
        )

    api = make_server("127.0.0.1", 0, create_app(runtime, verify, "test", "tasks"), threaded=True)
    port = api.server_port
    server = threading.Thread(target=api.serve_forever)
    server.start()
    try:
        store = ConnectedStore(directory / "offline.db")
        parent = store.write("Fictional library book")
        store.db.close()
        store = ConnectedStore(directory / "offline.db")
        owner = Device(token("owner"), store.vault, port)
        store.device = owner
        kit = owner.bootstrap(store.key)
        if os.environ.get("WX_PYTHON"):
            gui_env = dict(os.environ)
            gui_env.pop("PYTHONPATH", None)
            subprocess.run(
                [
                    os.environ["WX_PYTHON"],
                    str(HERE / "native_check.py"),
                    str(directory / "offline.db"),
                ],
                input=json.dumps(
                    dict(
                        token=owner.token,
                        credential=b64(owner.credential),
                        vault=store.vault,
                        port=port,
                    )
                ),
                text=True,
                env=gui_env,
                check=True,
            )
        store.sync()
        original = store.heads()[parent]
        if os.environ.get("WX_PYTHON"):
            subprocess.run(
                [os.environ["WX_PYTHON"], str(HERE / "native_device_check.py")],
                input=json.dumps(
                    dict(
                        vault=store.vault,
                        token=owner.token,
                        port=port,
                        credential=b64(owner.credential),
                        key=b64(store.key),
                        kit=dict(vault=store.vault, **kit),
                        directory=str(directory),
                    )
                ),
                env=gui_env,
                text=True,
                check=True,
                timeout=45,
            )
        impostor = Device(token("other"), store.vault, port)
        denied(404, lambda: impostor.request("GET", "/events"))
        denied(404, lambda: impostor.request("POST", "/devices", impostor.details()))
        other = Device(token("other"), str(uuid4()), port)
        other.bootstrap(os.urandom(32))
        assert other.request("GET", "/events")["events"] == []
        with psycopg.connect(runtime) as db:
            db.execute("SELECT set_config('quill.subject','other',true)")
            assert db.execute("SELECT count(*) FROM event").fetchone() == (0,)
        expired = Device(token("owner", -1), store.vault, port)
        denied(401, lambda: expired.request("GET", "/events"))
        guest = Device(token("owner"), store.vault, port)
        guest.request("POST", "/devices", guest.details())
        denied(403, lambda: guest.request("GET", "/events"))
        try:
            owner.approve(guest.id, b64(PrivateKey.generate().public_key), store.key)
        except ValueError:
            pass
        else:
            raise AssertionError("Device mismatch")
        owner.approve(guest.id, b64(guest.private.public_key), store.key)
        assert guest.unlock() == store.key
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium") or None)
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{port}/")
            page.get_by_label("Development workspace code").fill(store.enrollment())
            page.get_by_label("Short-lived account access token").fill(guest.token)
            page.get_by_label("Approved browser device credential").fill(b64(guest.credential))
            page.get_by_role("button", name="Unlock").press("Enter")
            field = page.get_by_role("textbox", name="Open. Edit title: Fictional library book")
            field.wait_for()
            from device_ui_checks import browser_replacement

            def expire_candidate(device_id):
                with psycopg.connect(dsn) as admin:
                    admin.execute(
                        "UPDATE device SET approval_deadline=now() WHERE id=%s", (device_id,)
                    )

            browser_replacement(browser, page, owner, store, kit, port, expire_candidate)
            store.write("Desktop revision", False, original["task"], [parent])
            store.sync()
            field.fill("Browser revision")
            page.get_by_role("button", name="Save title for Fictional library book").press("Enter")
            page.get_by_text("Conflicting versions retained. Review both titles.").wait_for()
            browser.close()
        # Interrupt pull before the SQLite page transaction commits, then retry.
        old_cursor = store.db.execute("SELECT seq FROM sync_cursor").fetchone()[0]
        real_decode = store.decode

        def interrupted_decode(eid, blob):
            raise OSError("simulated interruption during local apply")

        store.decode = interrupted_decode
        try:
            store.sync()
        except OSError:
            pass
        else:
            raise AssertionError("Expected interruption")
        assert store.db.execute("SELECT seq FROM sync_cursor").fetchone()[0] == old_cursor
        store.decode = real_decode
        store.sync()
        assert {x["title"] for x in store.heads().values()} == {
            "Desktop revision",
            "Browser revision",
        }
        envelopes = []
        for i in range(8):
            eid = store.write("Synthetic race " + str(i))
            (blob,) = store.db.execute("SELECT blob FROM events WHERE id=?", (eid,)).fetchone()
            envelopes.append(dict(id=eid, blob=blob))

        def send(envelope):
            return owner.request("POST", "/events", envelope)["sequence"]

        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(send, envelopes * 2))
        assert results[:8] == results[8:] and len(set(results)) == 8
        denied(409, lambda: send(dict(id=envelopes[0]["id"], blob=envelopes[1]["blob"])))
        seqs = []
        while True:
            after = seqs[-1] if seqs else 0
            reply = owner.request("GET", f"/events?after={after}&limit=2")
            seqs.extend(row["sequence"] for row in reply["events"])
            if not reply["more"]:
                break
        assert seqs == list(range(1, 12))
        store.sync()
        owner.request("POST", f"/devices/{guest.id}/revoke")
        denied(403, lambda: guest.request("GET", "/events"))
        denied(403, lambda: guest.request("POST", "/events", envelopes[0]))
        replacement = Device(token("owner"), store.vault, port)
        denied(403, lambda: replacement.recover({**kit, "credential": b64(os.urandom(32))}))
        denied(400, lambda: replacement.request("POST", "/recover", {}))
        try:
            replacement.recover({**kit, "private": b64(PrivateKey.generate())})
        except CryptoError:
            pass
        else:
            raise AssertionError("Wrong recovery material accepted")
        assert replacement.recover(kit) == store.key
        assert replacement.unlock() == store.key
        with psycopg.connect(dsn) as db:
            dump = b"".join(
                bytes(value)
                for table, cols in [
                    ("event", "ciphertext"),
                    ("vault", "recovery_box,recovery_hash"),
                    ("device", "credential_hash,wrapped_key,public_key"),
                ]
                for row in db.execute(f"SELECT {cols} FROM {table}")
                for value in row
                if value is not None
            )
            assert all(
                value not in dump
                for value in (
                    store.key,
                    b"Desktop revision",
                    b"Browser revision",
                    b"Fictional library book",
                )
            )
        print(
            "PASS migrations fresh/upgrade/replay, account isolation+RLS, expiry, "
            "device approval/revocation, recovery, SQLite offline and Chromium "
            "concurrent edits, idempotent concurrent requests, gap-free pagination, "
            "ciphertext checks."
        )
    finally:
        api.shutdown()
        server.join()
        api.server_close()


if __name__ == "__main__":
    bin_dir = Path(os.environ["PG_BIN"])
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        data = directory / "postgres"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        subprocess.run(
            [
                bin_dir / "initdb",
                "-D",
                data,
                "-U",
                "quill_owner",
                "--auth-local=trust",
                "--auth-host=reject",
                "--encoding=UTF8",
                "--no-locale",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                bin_dir / "pg_ctl",
                "-D",
                data,
                "-l",
                directory / "pg.log",
                "-o",
                f"-k {directory} -p {port} -c listen_addresses=''",
                "-w",
                "start",
            ],
            check=True,
        )
        try:
            checks(directory, f"host={directory} port={port} user=quill_owner dbname=postgres")
        finally:
            subprocess.run([bin_dir / "pg_ctl", "-D", data, "-m", "fast", "-w", "stop"], check=True)
