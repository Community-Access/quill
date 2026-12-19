"""Verified access tokens only. No login bypass or token issuer in the server."""

import base64
import hashlib
import hmac
from pathlib import Path
from uuid import UUID

import jwt
import psycopg
from flask import Flask, abort, g, jsonify, request

BASE = Path(__file__).resolve().parent


def binary(value, size=None):
    try:
        raw = base64.b64decode(value, validate=True)
        if size and len(raw) != size:
            raise ValueError()
        return raw
    except (TypeError, ValueError):
        abort(400)


def encoded(raw):
    return base64.b64encode(raw).decode()


def digest(raw):
    return hashlib.sha256(raw).digest()


def body(*fields):
    data = request.get_json()
    if not isinstance(data, dict) or set(data) != set(fields):
        abort(400)
    return data


def identifier(value):
    try:
        return UUID(value)
    except (TypeError, ValueError, AttributeError):
        abort(400)


def create_app(dsn, public_key, issuer, audience):
    if not all((dsn, public_key, issuer, audience)):
        raise ValueError("Explicit identity verification and database configuration required")
    app = Flask(
        __name__, template_folder=str(BASE / "templates"), static_folder=str(BASE / "static")
    )
    app.config.update(MAX_CONTENT_LENGTH=32768, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
    with psycopg.connect(dsn) as check:
        (unsafe,) = check.execute("""SELECT rolsuper OR rolbypassrls OR
          EXISTS (SELECT 1 FROM pg_class WHERE oid IN ('event'::regclass,'member'::regclass,
          'device'::regclass,'vault'::regclass) AND
          (NOT relrowsecurity OR pg_has_role(current_user,relowner,'MEMBER')))
          FROM pg_roles WHERE rolname=current_user""").fetchone()
        if unsafe:
            raise ValueError("Use a restricted runtime role separate from migration owner")

    @app.before_request
    def authenticate():
        if not request.path.startswith("/api/"):
            return
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            abort(401)
        try:
            claims = jwt.decode(
                auth[7:],
                public_key,
                algorithms=["EdDSA"],
                issuer=issuer,
                audience=audience,
                options={"require": ["exp", "iat", "sub"]},
            )
        except jwt.PyJWTError:
            abort(401)
        g.subject = claims["sub"]
        g.db = psycopg.connect(dsn)
        g.db.execute("SELECT set_config('quill.subject',%s,true)", (g.subject,))

    @app.after_request
    def finish(response):
        db = g.get("db")
        if db:
            if response.status_code < 400:
                db.commit()
            else:
                db.rollback()
        response.headers.update({
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": (
                "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; "
                "frame-ancestors 'none'; form-action 'none'; object-src 'none'"
            ),
        })
        return response

    @app.teardown_request
    def cleanup(error):
        if g.get("db"):
            g.db.close()

    def membership(vault):
        # The vault lock serializes revocation, enrollment and sequence allocation.
        if not g.db.execute("SELECT id FROM vault WHERE id=%s FOR UPDATE", (vault,)).fetchone():
            abort(404)

    def actor(vault, active=True):
        membership(vault)
        token = binary(request.headers.get("X-Device-Credential", ""), 32)
        row = g.db.execute(
            """SELECT id,wrapped_key,approval_deadline <= clock_timestamp()
            FROM device WHERE vault_id=%s
            AND subject=%s AND credential_hash=%s AND NOT revoked""",
            (vault, g.subject, digest(token)),
        ).fetchone()
        if row and row[1] is None and row[2]:
            abort(410)
        if not row or (active and row[1] is None):
            abort(403)
        return row

    def add_device(vault, data, wrap):
        dev = identifier(data["device"])
        try:
            g.db.execute(
                """INSERT INTO device
                (vault_id,subject,id,credential_hash,public_key,wrapped_key)
                VALUES (%s,%s,%s,%s,%s,%s)""",
                (
                    vault,
                    g.subject,
                    dev,
                    digest(binary(data["credential"], 32)),
                    binary(data["public"], 32),
                    wrap,
                ),
            )
        except psycopg.errors.UniqueViolation:
            abort(409)
        return jsonify(device=str(dev)), 201

    prefix = "/api/v1/vaults/<uuid:vault>"

    @app.post(prefix)
    def bootstrap(vault):
        data = body("device", "credential", "public", "wrapped", "recovery_box", "recovery_hash")
        g.db.execute("SELECT set_config('quill.bootstrap',%s,true)", (str(vault),))
        try:
            g.db.execute(
                "INSERT INTO vault(id,recovery_box,recovery_hash) VALUES(%s,%s,%s)",
                (vault, binary(data["recovery_box"], 80), binary(data["recovery_hash"], 32)),
            )
        except psycopg.errors.UniqueViolation:
            abort(409)
        g.db.execute("INSERT INTO member VALUES(%s,%s)", (vault, g.subject))
        return add_device(vault, data, binary(data["wrapped"], 80))

    @app.post(prefix + "/devices")
    def enroll(vault):
        membership(vault)
        return add_device(vault, body("device", "credential", "public"), None)

    @app.get(prefix + "/devices/<uuid:dev>")
    def device(vault, dev):
        actor(vault)
        row = g.db.execute(
            "SELECT public_key FROM device WHERE vault_id=%s AND id=%s AND NOT revoked",
            (vault, dev),
        ).fetchone()
        if not row:
            abort(404)
        return jsonify(public=encoded(row[0]))

    @app.post(prefix + "/devices/<uuid:dev>/approve")
    def approve(vault, dev):
        actor(vault)
        data = body("public", "wrapped")
        result = g.db.execute(
            """UPDATE device SET wrapped_key=%s WHERE vault_id=%s AND id=%s
          AND public_key=%s AND NOT revoked AND wrapped_key IS NULL
          AND approval_deadline > clock_timestamp()""",
            (binary(data["wrapped"], 80), vault, dev, binary(data["public"], 32)),
        )
        if not result.rowcount:
            abort(409)
        return "", 204

    @app.post(prefix + "/devices/<uuid:dev>/revoke")
    def revoke(vault, dev):
        actor(vault)
        if not g.db.execute(
            "UPDATE device SET revoked=true WHERE vault_id=%s AND id=%s", (vault, dev)
        ).rowcount:
            abort(404)
        return "", 204

    @app.get(prefix + "/approval-status")
    def approval_status(vault):
        _, wrapped, _ = actor(vault, active=False)
        return jsonify(state="approved" if wrapped else "pending")

    @app.get(prefix + "/key")
    def wrapped_key(vault):
        return jsonify(wrapped=encoded(actor(vault)[1]))

    @app.post(prefix + "/recover")
    def recover(vault):
        membership(vault)
        data = body("recovery_credential")
        wrapped, expected = g.db.execute(
            "SELECT recovery_box,recovery_hash FROM vault WHERE id=%s", (vault,)
        ).fetchone()
        if not hmac.compare_digest(digest(binary(data["recovery_credential"], 32)), expected):
            abort(403)
        return jsonify(wrapped=encoded(wrapped))

    @app.post(prefix + "/recover-device")
    def recover_device(vault):
        membership(vault)
        data = body("device", "public", "credential", "wrapped", "recovery_credential")
        (expected,) = g.db.execute(
            "SELECT recovery_hash FROM vault WHERE id=%s", (vault,)
        ).fetchone()
        if not hmac.compare_digest(digest(binary(data["recovery_credential"], 32)), expected):
            abort(403)
        return add_device(vault, data, binary(data["wrapped"], 80))

    @app.route(prefix + "/events", methods=["GET", "POST"])
    def events(vault):
        actor(vault)
        if request.method == "GET":
            try:
                after = int(request.args.get("after", "0"))
                limit = int(request.args.get("limit", "100"))
                if not 0 <= after < 2**63 or not 1 <= limit <= 100:
                    raise ValueError()
            except ValueError:
                abort(400)
            rows = g.db.execute(
                """SELECT sequence,id,ciphertext FROM event WHERE vault_id=%s
                AND sequence>%s ORDER BY sequence LIMIT %s""",
                (vault, after, limit + 1),
            ).fetchall()
            return jsonify(
                events=[dict(sequence=n, id=str(i), blob=encoded(b)) for n, i, b in rows[:limit]],
                more=len(rows) > limit,
            )
        data = body("id", "blob")
        eid, blob = identifier(data["id"]), binary(data["blob"])
        if len(blob) < 29:
            abort(400)
        prior = g.db.execute(
            "SELECT sequence,ciphertext FROM event WHERE vault_id=%s AND id=%s", (vault, eid)
        ).fetchone()
        if prior:
            if prior[1] != blob:
                abort(409)
            return jsonify(id=str(eid), sequence=prior[0])
        (seq,) = g.db.execute(
            "UPDATE vault SET sequence=sequence+1 WHERE id=%s RETURNING sequence", (vault,)
        ).fetchone()
        g.db.execute("INSERT INTO event VALUES(%s,%s,%s,%s)", (vault, seq, eid, blob))
        return jsonify(id=str(eid), sequence=seq)

    from flask import render_template

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/device-library/<name>")
    def device_library(name):
        from flask import send_file

        if name not in ("libsodium", "libsodium-wrappers"):
            abort(404)
        path = BASE / "node_modules" / name / "dist" / "modules" / (name + ".js")
        if not path.is_file():
            abort(404)
        return send_file(path, mimetype="text/javascript")

    return app
