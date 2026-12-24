"""A stand-in helper process: speaks the protocol, plays nothing, loads nothing.

Run as a script by ``test_session_router.py``; it imports nothing from QUILL so
it starts fast and never touches pedalboard.
"""

import json
import sys


def send(message):
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


send({"ev": "ready", "rate": 48000, "blocksize": 480})
for line in sys.stdin:
    msg = json.loads(line)
    cmd, ident = msg["cmd"], msg.get("id", 0)
    if cmd == "quit":
        break
    if cmd == "chain":
        send({"ev": "params", "id": ident, "slots": [{"name": "Fake", "params": []}]})
    elif cmd == "open":
        send({
            "ev": "pos",
            "t": float(msg.get("start", 0.0)) + 12.5,
            "paused": bool(msg.get("paused")),
        })
    elif cmd == "describe":
        send({
            "ev": "params",
            "id": ident,
            "slots": [
                {
                    "name": "Fake",
                    "params": [
                        {
                            "key": "mix",
                            "name": "Mix",
                            "normalized": 0.5,
                            "text": "50",
                            "label": "%",
                            "min": 0,
                            "max": 100,
                        }
                    ],
                }
            ],
        })
    elif cmd == "param":
        value = float(msg["value"])
        send({
            "ev": "params",
            "id": ident,
            "slots": [
                {
                    "name": "Fake",
                    "params": [
                        {
                            "key": msg["name"],
                            "name": "Mix",
                            "normalized": value,
                            "text": f"{value * 100:.0f}",
                            "label": "%",
                            "min": 0,
                            "max": 100,
                        }
                    ],
                }
            ],
        })
    elif cmd == "crash":
        sys.exit(3)
    send({"ev": "ack", "id": ident, "cmd": cmd, "heard_after_ms": 1.0})
