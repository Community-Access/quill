"""Local ciphertext relay. Run with python server.py."""

import base64
import os
import sqlite3
from pathlib import Path
from uuid import UUID

from flask import Flask, abort, jsonify, render_template, request


def create_app(path=None):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=32768, TRUSTED_HOSTS=["127.0.0.1"])
    path = Path(path or ".demo/relay.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS events
            (seq INTEGER PRIMARY KEY, vault TEXT, id TEXT, blob TEXT,
             UNIQUE(vault,id))""")

    @app.before_request
    def local_only():
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            abort(403)

    @app.after_request
    def headers(response):
        response.headers.update({
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "default-src 'self'; frame-ancestors 'none'; form-action 'none'; object-src 'none'"
            ),
        })
        return response

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.route("/api/v1/vaults/<uuid:vault>/events", methods=["GET", "POST"])
    def events(vault):
        with sqlite3.connect(path) as db:
            if request.method == "GET":
                rows = db.execute(
                    "SELECT id,blob FROM events WHERE vault=? ORDER BY seq", (str(vault),)
                )
                return jsonify([dict(id=i, blob=b) for i, b in rows])
            data = request.get_json()
            try:
                if set(data) != {"id", "blob"} or str(UUID(data["id"])) != data["id"]:
                    raise ValueError()
                if len(base64.b64decode(data["blob"], validate=True)) < 29:
                    raise ValueError()
            except (TypeError, AttributeError, ValueError, KeyError):
                abort(400)
            with db:
                db.execute(
                    "INSERT OR IGNORE INTO events(vault,id,blob) VALUES(?,?,?)",
                    (str(vault), data["id"], data["blob"]),
                )
                (stored,) = db.execute(
                    "SELECT blob FROM events WHERE vault=? AND id=?", (str(vault), data["id"])
                ).fetchone()
                if stored != data["blob"]:
                    abort(409)
            return jsonify(id=data["id"])

    return app


if __name__ == "__main__":
    create_app(os.environ.get("QUILL_RELAY_DB")).run(host="127.0.0.1", port=5058)
