"""The plugin helper process: QUILL Player's audio engine while plugins are on.

Run as ``python -m quill.core.media.plugin_host.helper``. **Never import this
module in Player's process**: it is the only module in ``quill/`` that imports
Spotify's pedalboard (GPLv3, built on JUCE 6), and keeping that import in a
process of its own is both the licence boundary and the crash boundary
(``winamp.md`` 5.2, 5.3). A plugin that crashes takes this process down and
nothing else; Player sees its pipe close and goes back to libmpv. A plugin
that *hangs* stops the audio callback; the helper keeps reporting how many
callbacks have run (``cb`` in every ``pos`` event), so Player's watchdog sees
the count stop, kills this process, and goes back to libmpv the same way.

Why the helper decodes instead of reading libmpv's output (Phase 0 result):
lowest latency. Every control -- pause, a parameter, volume, bypass -- is a
small op queued for the WASAPI callback and applied at the start of the next
block, so it is heard one block plus the device period later (about 10 to
20 ms), and nothing ever has to be flushed out of a second buffer.

Signal path:

* decode thread: decoded audio -> resample to the device rate -> Player's own
  effects, then the speed with the pitch kept (``av.filter.Graph``, the limiter
  left out; :mod:`.sources`) -> the join to the next file, gapless or
  crossfaded, so the plugins hear one stream
* WASAPI callback: that block -> the plugin chain (pedalboard, one block at a
  time, ``reset=False``) -> volume -> **the limiter, last** -> the device

Loading plugins runs on a thread of its own, so pause, seek and volume stay
answered while a chain loads; the new chain is swapped in at a block boundary.
Before a plugin loads, its binary's SHA-256 is checked against the one Player
was given, so the file Player checked is the file that loads.

Wire format: :mod:`quill.core.media.plugin_host.protocol`.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import math
import os
import sys
import threading
import time
from functools import partial
from pathlib import Path
from typing import Any

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.bundle import resolve_vst3_binary
from quill.core.media.plugin_host.engine import Engine, Output, Slot
from quill.core.media.plugin_host.errors import PluginBundleError
from quill.core.media.plugin_host.sources import Feeder

# PyAV, sounddevice and pedalboard are imported in main(), not at import time.
#: The speeds the helper stretches to (Player's own scale ends well inside this).
SPEED_RANGE = (0.1, 100.0)
#: ``QUILL_PLUGIN_HOST_DEBUG=1`` lets the tests stall or crash a real helper.
DEBUG_ENV = "QUILL_PLUGIN_HOST_DEBUG"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _set_param(plugin: Any, name: str, value: object) -> None:
    parameter = plugin.parameters[name]
    if isinstance(value, str):
        parameter.raw_value = parameter.get_raw_value_for(value)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        parameter.raw_value = min(1.0, max(0.0, float(value)))


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _num(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(float(value)) else None


def _describe_one(key: str, parameter: Any) -> dict[str, object]:
    """One parameter in the wire shape :class:`params.ParameterInfo` reads."""
    steps = int(getattr(parameter, "num_steps", 0) or 0)
    steps = steps if steps < 1_000_000 else 0  # JUCE says 0x7fffffff for "continuous"
    try:
        valid = list(parameter.valid_values or []) if 2 < steps <= 64 else []
    except Exception:  # noqa: BLE001 - some plugins cannot enumerate their texts
        valid = []
    return {
        "key": key,
        "name": str(parameter.name),
        "normalized": float(parameter.raw_value),
        "text": str(parameter.string_value).strip(),
        "label": str(parameter.label or ""),
        "min": _num(parameter.min_value),
        "max": _num(parameter.max_value),
        "steps": steps,
        "choices": [str(v) for v in valid],
        "automatable": bool(parameter.is_automatable),
        "boolean": parameter.type is bool,
    }


def _describe(plugin: Any) -> list[dict[str, object]]:
    return [_describe_one(key, parameter) for key, parameter in plugin.parameters.items()]


def _slot_row(slot: Slot) -> dict[str, object]:
    return {
        "name": str(slot.plugin.name),
        "path": slot.path,
        "latency_samples": int(getattr(slot.plugin, "reported_latency_samples", 0) or 0),
        "params": _describe(slot.plugin),
    }


class ChainLoader:
    """Loads plugins on a thread of its own; keeps the ones already loaded."""

    def __init__(self, engine: Engine, out: Output) -> None:
        self.engine = engine
        self.out = out
        self.lock = threading.Lock()
        self.loaded: dict[str, list[Any]] = {}  # binary path -> spare instances

    def start(self, msg: protocol.Message, ident: int) -> None:
        threading.Thread(
            target=self._run, args=(msg, ident), name="plugin-host-loader", daemon=True
        ).start()

    def _run(self, msg: protocol.Message, ident: int) -> None:
        import pedalboard

        with self.lock:
            spares: dict[str, list[Any]] = {}
            for slot in self.engine.chain:
                spares.setdefault(slot.binary, []).append(slot.plugin)
            slots: list[Slot] = []
            plugins = msg.get("plugins")
            current = ""
            try:
                for spec in plugins if isinstance(plugins, list) else []:
                    if not isinstance(spec, dict) or not isinstance(spec.get("path"), str):
                        continue
                    current = str(spec["path"])
                    binary = resolve_vst3_binary(Path(current))
                    want = str(spec.get("sha256") or "")
                    if want and _sha256(binary) != want:
                        raise PluginBundleError(
                            f"{binary.stem} changed after Player checked it, so it was not loaded."
                        )
                    reuse = spares.get(str(binary))
                    plugin: Any = reuse.pop(0) if reuse else None
                    if plugin is None:
                        plugin = pedalboard.load_plugin(str(binary))
                        state = spec.get("state")
                        if isinstance(state, str) and state:
                            plugin.raw_state = base64.b64decode(state)
                    params = spec.get("params")
                    for name, value in params.items() if isinstance(params, dict) else ():
                        try:
                            _set_param(plugin, str(name), value)
                        except (KeyError, ValueError, TypeError):
                            continue  # a parameter this version no longer has
                    slots.append(
                        Slot(plugin, current, str(binary), bypass=bool(spec.get("bypass", False)))
                    )
            except Exception as error:  # noqa: BLE001 - reported with the plugin's path
                self.out.send({
                    "ev": "error",
                    "id": ident,
                    "cmd": "chain",
                    "path": current,
                    "msg": str(error) or type(error).__name__,
                })
                return
            reply = {"ev": "params", "id": ident, "slots": [_slot_row(s) for s in slots]}

            def swap() -> None:  # at a block boundary, then answer
                self.engine.chain = slots
                self.out.post(reply)

            self.engine.post(swap)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="quill-player-dsp")
    parser.add_argument("--device-name", default="")
    parser.add_argument("--rate", type=int, default=0)
    parser.add_argument("--blocksize", type=int, default=480)
    parser.add_argument("--queue-ms", type=float, default=200.0)
    args = parser.parse_args(argv)

    # The portable Player gets pedalboard and PyAV from the plugin support
    # download, unpacked per-user; only this process ever looks there.
    from quill.core.media.plugin_host.support import add_to_path

    add_to_path()
    import av  # noqa: F401 - warmed here, before "ready", so the first open is quick
    import pedalboard  # noqa: F401 - likewise for the first chain
    import sounddevice as sd

    debug = os.environ.get(DEBUG_ENV, "") == "1"
    out = Output()
    from quill.core.media.plugin_host.device import OutputKeeper, windows_default_name

    engine = Engine(out, rate=48000, blocksize=args.blocksize, queue_blocks=2)
    keeper = OutputKeeper(
        sd,
        engine.callback,
        blocksize=args.blocksize,
        fixed_rate=args.rate,
        default_name=windows_default_name,
    )
    keeper.open(args.device_name)
    engine.rate = keeper.rate
    engine.queue_blocks = max(2, int(args.queue_ms / 1000.0 * keeper.rate / args.blocksize))
    out.send({
        "ev": "ready",
        "device": keeper.name,
        "device_matched": keeper.matched,
        "rate": keeper.rate,
        "blocksize": args.blocksize,
        "stream_latency_ms": keeper.latency_ms,
    })
    loader = ChainLoader(engine, out)
    feeder = Feeder(engine)
    feeder.start()
    switch_lock = threading.Lock()

    def move_to(want: str, reason: str) -> None:
        """Reopen on *want* ("" = the default) with the chain and the place kept."""
        with switch_lock:
            out.send({"ev": "switching", "reason": reason})
            was_rate = engine.rate
            try:
                keeper.open(want)
            except Exception as error:  # noqa: BLE001 - said; Player falls back
                out.send({"ev": "error", "cmd": "device", "msg": str(error) or "no sound card"})
                return
            if keeper.rate != was_rate:
                # A card at another rate: decode again from the heard place at its rate.
                engine.rate = keeper.rate
                engine.queue_blocks = max(
                    2, int(args.queue_ms / 1000.0 * keeper.rate / args.blocksize)
                )
                feeder.refilter()
            out.send({
                "ev": "device",
                "device": keeper.name,
                "rate": keeper.rate,
                "reason": reason,
                "matched": keeper.matched,
            })

    def watch_device() -> None:
        while True:
            time.sleep(0.2)
            reason = keeper.reason_to_move(engine.callbacks, in_callback=engine.in_callback)
            if reason:
                move_to(keeper.want, reason)

    threading.Thread(target=watch_device, name="plugin-host-device", daemon=True).start()

    def report_position() -> None:
        # What is being heard, and how many callbacks have run: Player's
        # position readout, the point libmpv resumes from if this process
        # dies, and the watchdog's proof that the audio is still moving.
        while True:
            time.sleep(0.25)
            out.send({
                "ev": "pos",
                "t": round(engine.heard_pos, 3),
                "paused": engine.paused,
                "cb": engine.callbacks,
                "since": engine.pos_cmd,
                "track": engine.heard_track,
            })

    threading.Thread(target=report_position, name="plugin-host-pos", daemon=True).start()

    for raw in sys.stdin.buffer:
        try:
            msg = protocol.decode(raw)
        except Exception as error:  # noqa: BLE001
            out.send({"ev": "error", "msg": str(error)})
            continue
        cmd = str(msg.get("cmd"))
        raw_id = msg.get("id", 0)
        ident = raw_id if isinstance(raw_id, int) else 0
        try:
            if cmd == "quit":
                break
            if cmd == "open":
                path = str(msg["path"])
                engine.heard_pos = float(msg.get("start", 0.0) or 0.0)  # type: ignore[arg-type]
                feeder.open(path, engine.heard_pos, ident)
                engine.wait_first_block.append(ident)
                engine.post(partial(setattr, engine, "paused", bool(msg.get("paused", False))))
            elif cmd == "play":
                engine.post(partial(setattr, engine, "paused", False))
            elif cmd == "pause":
                engine.post(partial(setattr, engine, "paused", True))
            elif cmd == "seek":
                engine.wait_first_block.append(ident)
                feeder.seek(float(msg["pos"]), _int(msg.get("track")))  # type: ignore[arg-type]
            elif cmd == "cue":
                # The file that follows this one, opened ahead: gapless, or crossfaded.
                feeder.cue(
                    str(msg.get("path") or ""),
                    float(msg.get("start", 0.0) or 0.0),  # type: ignore[arg-type]
                    float(msg.get("fade", 0.0) or 0.0),  # type: ignore[arg-type]
                    ident,
                )
            elif cmd == "speed":
                low, high = SPEED_RANGE
                speed = min(high, max(low, float(msg["rate"])))  # type: ignore[arg-type]
                if abs(speed - engine.speed) > 1e-6:
                    engine.speed = speed
                    feeder.refilter()  # from what is heard: no place is lost
            elif cmd == "filters":
                listed = msg.get("filters")
                engine.filters = [str(f) for f in listed] if isinstance(listed, list) else []
                feeder.refilter()
            elif cmd == "chain":
                loader.start(msg, ident)
                continue  # the loader answers when the chain is in place
            elif cmd == "param":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                name, value = str(msg["name"]), msg["value"]

                def apply_param(
                    slot: Slot = slot, name: str = name, value: object = value, ident: int = ident
                ) -> None:
                    _set_param(slot.plugin, name, value)
                    row = _describe_one(name, slot.plugin.parameters[name])
                    out.post({
                        "ev": "params",
                        "id": ident,
                        "slots": [{"name": slot.plugin.name, "params": [row]}],
                    })

                engine.post(apply_param)
                continue  # apply_param answers
            elif cmd == "bypass":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                engine.post(partial(setattr, slot, "bypass", bool(msg.get("on", True))))
            elif cmd == "device":
                move_to(str(msg.get("name", "") or ""), "chosen")
                continue  # move_to answers with "device" or an error
            elif cmd == "volume":
                engine.post(partial(setattr, engine, "gain", float(msg["gain"])))  # type: ignore[arg-type]
            elif cmd == "describe":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                out.send({"ev": "params", "id": ident, "slots": [_slot_row(slot)]})
                continue
            elif cmd == "state":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                state = base64.b64encode(bytes(slot.plugin.raw_state)).decode("ascii")
                out.send({"ev": "state", "id": ident, "state": state})
                continue
            elif cmd == "restore":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                blob = base64.b64decode(str(msg["state"]))

                def restore(slot: Slot = slot, blob: bytes = blob, ident: int = ident) -> None:
                    slot.plugin.raw_state = blob
                    out.post({"ev": "params", "id": ident, "slots": [_slot_row(slot)]})

                engine.post(restore)
                continue
            elif cmd == "stats":
                out.send({
                    "ev": "stats",
                    "id": ident,
                    "callbacks": engine.callbacks,
                    "plugin_errors": engine.plugin_errors,
                    "heard_pos": round(engine.heard_pos, 3),
                })
                continue
            elif cmd == "debug_stall" and debug:
                engine.post(lambda: time.sleep(3600))  # a plugin that never returns
            elif cmd == "debug_crash" and debug:
                os._exit(3)
            out.send({"ev": "ack", "id": ident, "cmd": cmd})
        except (KeyError, IndexError, ValueError, TypeError, PluginBundleError) as error:
            out.send({"ev": "error", "id": ident, "cmd": cmd, "msg": str(error)})
    feeder.stop = True
    keeper.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
