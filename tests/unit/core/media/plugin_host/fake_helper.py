"""A stand-in helper process: speaks the protocol, plays nothing, loads nothing.

Run as a script by ``test_session_router.py``; it imports nothing from QUILL so
it starts fast and never touches pedalboard. Like the real helper it sends a
``pos`` four times a second with a callback count (``cb``) that keeps moving --
until ``hang``, which stops the count the way a plugin stuck in the audio
callback would, so the watchdog has something real to notice.

Every ``ack`` carries the command it answers (``got``), so a test can see what
Player really asked for. ``cue`` remembers the file that follows, and
``advance`` (the fake's own command) does what the real helper does when that
file's first block is heard: the position moves into it and ``track`` is sent.
"""

import json
import sys
import threading
import time

lock = threading.Lock()
state = {"t": 0.0, "paused": True, "cb": 0, "hung": False, "since": 0, "track": 0}
cued = {}


def send(message):
    with lock:
        sys.stdout.write(json.dumps(message) + "\n")
        sys.stdout.flush()


def heartbeat():
    while True:
        time.sleep(0.05)
        if not state["hung"]:
            state["cb"] += 1
        send({
            "ev": "pos",
            "t": state["t"],
            "paused": state["paused"],
            "cb": state["cb"],
            "since": state["since"],
            "track": state["track"],
        })


def row(key, value):
    return {
        "key": key,
        "name": "Mix",
        "normalized": value,
        "text": f"{value * 100:.0f}",
        "label": "%",
        "min": 0,
        "max": 100,
    }


send({
    "ev": "ready",
    "device": "Speakers (Fake)",
    "rate": 48000,
    "blocksize": 480,
    "device_matched": True,
})
threading.Thread(target=heartbeat, daemon=True).start()
for line in sys.stdin:
    msg = json.loads(line)
    cmd, ident = msg["cmd"], msg.get("id", 0)
    if cmd == "quit":
        break
    if cmd == "chain":
        bad = [p for p in msg.get("plugins", []) if "broken" in p.get("path", "")]
        if bad:
            send({"ev": "error", "id": ident, "cmd": "chain", "path": bad[0]["path"], "msg": "no"})
            continue
        send({
            "ev": "params",
            "id": ident,
            "slots": [{"name": "Fake", "params": []} for _ in msg.get("plugins", [])],
        })
        continue
    if cmd == "open":
        state["t"] = float(msg.get("start", 0.0)) + 12.5
        state["paused"] = bool(msg.get("paused"))
        state["since"] = ident
        state["track"] = ident
        cued.clear()
        if "missing" in msg.get("path", ""):
            send({"ev": "error", "id": ident, "cmd": "open", "msg": "Could not open the file"})
        else:
            send({"ev": "opened", "id": ident, "duration": 600.0})
    elif cmd == "seek":
        state["t"] = float(msg["pos"])
        state["since"] = ident
    elif cmd == "cue":
        cued.clear()
        if msg.get("path"):
            cued.update(id=ident, path=msg["path"], start=float(msg.get("start", 0.0)))
    elif cmd == "advance":
        if cued:
            state["t"] = cued["start"] + 0.5
            state["track"] = cued["id"]
            send({"ev": "track", "id": cued["id"], "path": cued["path"], "duration": 300.0})
            cued.clear()
    elif cmd == "play":
        state["paused"] = False
    elif cmd == "pause":
        state["paused"] = True
    elif cmd == "describe":
        send({
            "ev": "params",
            "id": ident,
            "slots": [{"name": "Fake", "params": [row("mix", 0.5)]}],
        })
        continue
    elif cmd == "param":
        value = float(msg["value"])
        send({
            "ev": "params",
            "id": ident,
            "slots": [{"name": "Fake", "params": [row(msg["name"], value)]}],
        })
        continue
    elif cmd == "device":
        name = msg.get("name", "")
        send({"ev": "switching", "reason": "chosen"})
        if "broken" in name:
            send({"ev": "error", "cmd": "device", "msg": "no such card"})
        else:
            send({"ev": "device", "device": name or "Speakers (Fake)", "rate": 44100})
        continue
    elif cmd == "hang":
        state["hung"] = True
    elif cmd == "crash":
        sys.exit(3)
    send({"ev": "ack", "id": ident, "cmd": cmd, "got": msg})
