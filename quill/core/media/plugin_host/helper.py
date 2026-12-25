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
  effects (``av.filter.Graph``, the limiter left out; :mod:`.sources`)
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
import collections
import hashlib
import math
import os
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.bundle import resolve_vst3_binary
from quill.core.media.plugin_host.errors import PluginBundleError
from quill.core.media.plugin_host.sources import Block, Decoder

# PyAV, sounddevice and pedalboard are imported in main(), not at import time;
# the module-level numpy handle is filled in there too.
np: Any = None

#: The limiter's ceiling (about -0.2 dBFS) and how fast it lets go, per block.
LIMIT_CEILING = 0.977
LIMIT_RELEASE = 0.05
#: ``QUILL_PLUGIN_HOST_DEBUG=1`` lets the tests stall or crash a real helper.
DEBUG_ENV = "QUILL_PLUGIN_HOST_DEBUG"


@dataclass
class Slot:
    """One plugin in the chain."""

    plugin: Any
    path: str
    binary: str
    bypass: bool = False


class Output:
    """stdout, one line at a time from any thread.

    The audio callback never writes the pipe itself: if Player stalled and the
    pipe filled, a blocked write would be a dropout. It hands messages to
    :meth:`post`, and a sender thread writes them.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._queue: collections.deque[protocol.Message] = collections.deque()
        self._wake = threading.Event()
        threading.Thread(target=self._drain, name="plugin-host-sender", daemon=True).start()

    def post(self, message: protocol.Message) -> None:
        """Queue *message* for the sender thread (safe on the audio thread)."""
        self._queue.append(message)
        self._wake.set()

    def _drain(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            while self._queue:
                self.send(self._queue.popleft())

    def send(self, message: protocol.Message) -> None:
        line = protocol.encode(message)
        with self._lock:
            try:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
            except (OSError, ValueError):
                pass  # Player went away; the stdin reader will see EOF and quit


class Engine:
    """The decoded-block queue, the chain, and the WASAPI callback."""

    def __init__(self, out: Output, *, rate: int, blocksize: int, queue_blocks: int) -> None:
        self.out = out
        self.rate = rate
        self.blocksize = blocksize
        self.queue_blocks = max(2, queue_blocks)
        self.queue: collections.deque[Block] = collections.deque()
        self.room = threading.Event()  # set by the callback when it frees a slot
        self.ops: collections.deque[Callable[[], None]] = collections.deque()
        self.chain: list[Slot] = []
        self.filters: list[str] = []
        self.gain = 1.0
        self.limit_gain = 1.0
        self.paused = True
        self.gen = 0
        self.seeking = False
        self.source_done = False
        self.eof_sent = False
        self.heard_pos = 0.0
        self.callbacks = 0
        self.in_callback = False
        self.plugin_errors = 0
        #: The id of the last open or seek whose first block has been heard.
        self.pos_cmd = 0
        self.wait_first_block: list[int] = []

    def post(self, op: Callable[[], None]) -> None:
        """Queue *op* for the start of the next callback."""
        self.ops.append(op)

    # -- audio thread ---------------------------------------------------
    def callback(self, outdata: Any, frames: int, time_info: Any, status: Any) -> None:
        self.in_callback = True
        try:
            self._callback(outdata, frames)
        finally:
            self.in_callback = False

    def _callback(self, outdata: Any, frames: int) -> None:
        self.callbacks += 1
        while self.ops:
            try:
                self.ops.popleft()()
            except Exception:  # noqa: BLE001 - one bad op must not stop the audio
                self.plugin_errors += 1
        block = None
        if not self.paused:
            while self.queue:
                candidate = self.queue.popleft()
                self.room.set()
                if candidate.gen == self.gen:
                    block = candidate
                    break
        if block is None:
            outdata.fill(0)
        else:
            self.seeking = False
            if self.wait_first_block:
                self.pos_cmd = max(self.pos_cmd, *self.wait_first_block)
                self.wait_first_block = []
            outdata[:] = self._process(block.data.T, frames).T[:, :2] * self.gain
            self._limit(outdata, frames)
            self.heard_pos = block.pos
        if (
            self.source_done
            and not self.queue
            and block is None
            and not self.paused
            and not self.eof_sent
        ):
            self.eof_sent = True
            self.out.post({"ev": "eof", "pos": self.heard_pos})

    def _process(self, signal: Any, frames: int) -> Any:
        """*signal* ``(2, frames)`` through every plugin not bypassed."""
        for slot in self.chain:
            if slot.bypass:
                continue
            try:
                processed = slot.plugin.process(signal, self.rate, buffer_size=frames, reset=False)
            except Exception:  # noqa: BLE001 - a plugin that throws is bypassed, not fatal
                self.plugin_errors += 1
                slot.bypass = True
                self.out.post({"ev": "error", "cmd": "process", "path": slot.path})
                continue
            got = processed.shape[1]
            if got < frames:  # a plugin with latency returns less at first
                padded = np.zeros((processed.shape[0], frames), dtype=np.float32)
                padded[:, frames - got :] = processed
                processed = padded
            signal = processed
        if signal.shape[0] == 1:
            signal = np.repeat(signal, 2, axis=0)
        return signal

    def _limit(self, out: Any, frames: int) -> None:
        """The safety limiter, after everything: a plugin can never clip the output."""
        peak = float(np.abs(out).max()) if out.size else 0.0
        target = 1.0 if peak <= LIMIT_CEILING else LIMIT_CEILING / peak
        start = self.limit_gain
        if target < start:
            end = target
        else:
            end = min(target, start + (1.0 - start) * LIMIT_RELEASE)
        if start < 1.0 or end < 1.0:
            out *= np.linspace(start, end, frames, dtype=np.float32)[:, None]
            np.clip(out, -1.0, 1.0, out=out)
        self.limit_gain = end

    # -- producer side --------------------------------------------------
    def push(self, block: Block) -> bool:
        """Queue *block*, waiting for room; False when a seek made it stale."""
        while len(self.queue) >= self.queue_blocks:
            self.room.clear()
            if block.gen != self.gen:
                return False
            self.room.wait(0.05)
        if block.gen != self.gen:
            return False
        self.queue.append(block)
        return True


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
    global np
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
    import numpy
    import pedalboard  # noqa: F401 - likewise for the first chain
    import sounddevice as sd

    np = numpy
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
    source: Decoder | None = None
    switch_lock = threading.Lock()

    def move_to(want: str, reason: str) -> None:
        """Reopen on *want* ("" = the default) with the chain and the place kept."""
        nonlocal source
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
                if source is not None:
                    source.stop = True
                    engine.gen += 1
                    engine.queue.clear()
                    engine.source_done = False
                    engine.eof_sent = False
                    source = Decoder(engine, source.path, engine.heard_pos, source.command_id)
                    source.start()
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
                if source is not None:
                    source.stop = True
                engine.gen += 1
                engine.queue.clear()
                engine.source_done = False
                engine.eof_sent = False
                engine.seeking = True
                engine.heard_pos = float(msg.get("start", 0.0) or 0.0)  # type: ignore[arg-type]
                source = Decoder(engine, str(msg["path"]), engine.heard_pos, ident)
                source.start()
                engine.wait_first_block.append(ident)
                engine.post(partial(setattr, engine, "paused", bool(msg.get("paused", False))))
            elif cmd == "play":
                engine.post(partial(setattr, engine, "paused", False))
            elif cmd == "pause":
                engine.post(partial(setattr, engine, "paused", True))
            elif cmd == "seek":
                if source is not None:
                    engine.wait_first_block.append(ident)
                    source.request_seek(float(msg["pos"]))  # type: ignore[arg-type]
            elif cmd == "filters":
                listed = msg.get("filters")
                engine.filters = [str(f) for f in listed] if isinstance(listed, list) else []
                if source is not None:
                    source.refilter()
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
    if source is not None:
        source.stop = True
    keeper.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
