"""The plugin helper process: QUILL Player's audio engine while plugins are on.

Run as ``python -m quill.core.media.plugin_host.helper``. **Never import this
module in Player's process**: it is the only module in ``quill/`` that imports
Spotify's pedalboard (GPLv3, built on JUCE 6), and keeping that import in a
process of its own is both the licence boundary and the crash boundary
(``winamp.md`` 5.2, 5.3). A plugin that crashes takes this process down and
nothing else; Player sees its pipe close and goes back to libmpv.

Why the helper decodes instead of reading libmpv's output (Phase 0 result):
lowest latency. Every control -- pause, a parameter, volume, bypass -- is a
small op queued for the WASAPI callback and applied at the start of the next
block, so it is heard one block plus the device period later (about 10 to
20 ms), and nothing ever has to be flushed out of a second buffer. Seeking
flushes only this process's own raw-decode lookahead. The alternative,
``--ao=pcm`` into a pipe, stacks a pipe and a queue behind an untimed writer
and makes pause and seek lose whatever was in flight.

Signal path, all on the WASAPI callback thread: decoded block -> plugin chain
(pedalboard, ``reset=False``, one block at a time) -> gain -> device.
The decoder runs ahead on its own thread by ``--queue-ms`` of raw audio only.

Wire format: :mod:`quill.core.media.plugin_host.protocol`. A second input,
``--source pcm --pipe NAME``, reads raw float32 stereo from a named pipe that
``mpv --ao=pcm`` writes; it exists only so the spike could measure that design
against this one.
"""

from __future__ import annotations

import argparse
import base64
import collections
import math
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import Any

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.bundle import resolve_vst3_binary
from quill.core.media.plugin_host.errors import PluginBundleError
from quill.core.media.plugin_host.sources import Block, Decoder, PcmPipeSource

# PyAV, sounddevice and pedalboard are imported in main(), not at import time;
# the module-level numpy handle is filled in there too.
np: Any = None


@dataclass
class Slot:
    """One plugin in the chain."""

    plugin: Any
    path: str
    bypass: bool = False


@dataclass
class Stats:
    callbacks: int = 0
    device_underflows: int = 0
    starved: int = 0  # playing, not seeking, not at the end, and no block ready
    cb_total_s: float = 0.0
    cb_max_s: float = 0.0
    dac_offset_s: float = 0.0  # last callback's outputBufferDacTime - currentTime
    plugin_errors: int = 0
    latencies_ms: dict[str, list[float]] = field(default_factory=dict)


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
        self.marks: list[tuple[int, str, float]] = []  # (id, cmd, t_received) to ack after a block
        self.chain: list[Slot] = []
        self.gain = 1.0
        self.paused = True
        self.gen = 0
        self.seeking = False
        self.source_done = False
        self.eof_sent = False
        self.heard_pos = 0.0
        self.last_peak = 0.0  # loudest sample of the last block out (silence = 0)
        self.stats = Stats()
        self._wait_first_block: list[tuple[int, str, float]] = []

    # -- control thread -------------------------------------------------
    def post(self, op: Callable[[], None], ack: tuple[int, str, float] | None) -> None:
        """Queue *op* for the start of the next callback; ack once it is heard."""

        def run() -> None:
            op()
            if ack is not None:
                self.marks.append(ack)

        self.ops.append(run)

    # -- audio thread ---------------------------------------------------
    def callback(self, outdata: Any, frames: int, time_info: Any, status: Any) -> None:
        started = time.perf_counter()
        stats = self.stats
        stats.callbacks += 1
        if status.output_underflow:
            stats.device_underflows += 1
        while self.ops:
            try:
                self.ops.popleft()()
            except Exception:  # noqa: BLE001 - one bad op must not stop the audio
                stats.plugin_errors += 1
        block = None
        if not self.paused:
            while self.queue:
                candidate = self.queue.popleft()
                self.room.set()
                if candidate.gen == self.gen:
                    block = candidate
                    break
            if block is None and not self.seeking and not self.source_done:
                stats.starved += 1
        if block is None:
            outdata.fill(0)
            self.last_peak = 0.0
        else:
            self.seeking = False
            if self._wait_first_block:
                self.marks.extend(self._wait_first_block)
                self._wait_first_block = []
            signal = block.data.T  # (2, frames) view for pedalboard
            for slot in self.chain:
                if slot.bypass:
                    continue
                try:
                    processed = slot.plugin.process(
                        signal, self.rate, buffer_size=frames, reset=False
                    )
                except Exception:  # noqa: BLE001 - a plugin that throws is bypassed, not fatal
                    stats.plugin_errors += 1
                    slot.bypass = True
                    continue
                got = processed.shape[1]
                if got < frames:  # a plugin with latency returns less at first
                    padded = np.zeros((processed.shape[0], frames), dtype=np.float32)
                    padded[:, frames - got :] = processed
                    processed = padded
                signal = processed
            if signal.shape[0] == 1:
                signal = np.repeat(signal, 2, axis=0)
            outdata[:] = signal.T[:, :2] * self.gain
            self.heard_pos = block.pos
            self.last_peak = float(np.abs(outdata).max())
        dac = float(time_info.outputBufferDacTime - time_info.currentTime)
        if dac > 0:
            stats.dac_offset_s = dac
        if self.marks:
            now = time.perf_counter()
            for ident, cmd, received in self.marks:
                latency = (now - received + max(dac, 0.0)) * 1000.0
                stats.latencies_ms.setdefault(cmd, []).append(latency)
                self.out.post({
                    "ev": "ack",
                    "id": ident,
                    "cmd": cmd,
                    "heard_after_ms": round(latency, 2),
                })
            self.marks = []
        if (
            self.source_done
            and not self.queue
            and block is None
            and not self.paused
            and not self.eof_sent
        ):
            self.eof_sent = True
            self.out.post({"ev": "eof", "pos": self.heard_pos})
        elapsed = time.perf_counter() - started
        stats.cb_total_s += elapsed
        stats.cb_max_s = max(stats.cb_max_s, elapsed)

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


def _load_plugin(path: str, params: dict[str, object]) -> Slot:
    import pedalboard

    binary = resolve_vst3_binary(__import__("pathlib").Path(path))
    plugin = pedalboard.load_plugin(str(binary))
    for name, value in params.items():
        _set_param(plugin, name, value)
    return Slot(plugin=plugin, path=path)


def _plugin_specs(msg: protocol.Message) -> list[tuple[str, dict[str, object]]]:
    """The `chain` command's `plugins`: (path, params) pairs."""
    specs = []
    plugins = msg.get("plugins")
    for entry in plugins if isinstance(plugins, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("path"), str):
            params = entry.get("params")
            specs.append((str(entry["path"]), dict(params) if isinstance(params, dict) else {}))
    return specs


def _set_param(plugin: Any, name: str, value: object) -> None:
    parameter = plugin.parameters[name]
    if isinstance(value, str):
        parameter.raw_value = parameter.get_raw_value_for(value)
    elif isinstance(value, (int, float)):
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


def _wasapi_default_output(sd: Any) -> int:
    for api in sd.query_hostapis():
        if "WASAPI" in api["name"] and api["default_output_device"] >= 0:
            return int(api["default_output_device"])
    return int(sd.default.device[1])


def main(argv: list[str] | None = None) -> int:
    global np
    parser = argparse.ArgumentParser(prog="quill-player-dsp")
    parser.add_argument("--source", choices=("decode", "pcm"), default="decode")
    parser.add_argument("--pipe", default="")
    parser.add_argument("--pipe-bytes", type=int, default=4096)
    parser.add_argument("--device", type=int, default=-1)
    parser.add_argument("--rate", type=int, default=0)
    parser.add_argument("--blocksize", type=int, default=480)
    parser.add_argument("--queue-ms", type=float, default=200.0)
    parser.add_argument("--exclusive", action="store_true")
    args = parser.parse_args(argv)

    import av  # noqa: F401 - warmed here, before "ready", so the first open is quick
    import numpy
    import pedalboard  # noqa: F401 - likewise for the first chain
    import sounddevice as sd

    np = numpy
    out = Output()
    device = args.device if args.device >= 0 else _wasapi_default_output(sd)
    info = sd.query_devices(device)
    rate = args.rate or int(info["default_samplerate"])
    queue_blocks = max(2, int(args.queue_ms / 1000.0 * rate / args.blocksize))
    engine = Engine(out, rate=rate, blocksize=args.blocksize, queue_blocks=queue_blocks)
    extra = (
        sd.WasapiSettings(exclusive=args.exclusive)
        if "WASAPI" in sd.query_hostapis(info["hostapi"])["name"]
        else None
    )
    stream = sd.OutputStream(
        samplerate=rate,
        blocksize=args.blocksize,
        device=device,
        channels=2,
        dtype="float32",
        latency="low",
        extra_settings=extra,
        callback=engine.callback,
    )
    stream.start()
    out.send({
        "ev": "ready",
        "device": info["name"],
        "rate": rate,
        "blocksize": args.blocksize,
        "stream_latency_ms": round(float(stream.latency) * 1000.0, 2),
        "queue_blocks": queue_blocks,
    })
    source: Decoder | PcmPipeSource | None = None
    if args.source == "pcm":
        source = PcmPipeSource(
            engine, args.pipe or f"quill-player-dsp-{id(engine)}", args.pipe_bytes
        )
        source.start()
        engine.paused = False

    def report_position() -> None:
        # What is being heard, a few times a second: Player's position readout
        # and the point libmpv resumes from if this process dies.
        while True:
            time.sleep(0.25)
            out.send({"ev": "pos", "t": round(engine.heard_pos, 3), "paused": engine.paused})

    threading.Thread(target=report_position, name="plugin-host-pos", daemon=True).start()

    cpu0, wall0 = time.process_time(), time.perf_counter()
    for raw in sys.stdin.buffer:
        received = time.perf_counter()
        try:
            msg = protocol.decode(raw)
        except Exception as error:  # noqa: BLE001
            out.send({"ev": "error", "msg": str(error)})
            continue
        cmd = str(msg.get("cmd"))
        ident = int(msg.get("id", 0) or 0)  # type: ignore[call-overload]
        mark = (ident, cmd, received)
        try:
            if cmd == "quit":
                break
            if cmd == "open" and args.source == "decode":
                if isinstance(source, Decoder):
                    source.stop = True
                engine.gen += 1
                engine.queue.clear()
                engine.source_done = False
                engine.eof_sent = False
                engine.seeking = True
                source = Decoder(engine, str(msg["path"]), float(msg.get("start", 0.0) or 0.0))  # type: ignore[arg-type]
                source.start()
                paused = bool(msg.get("paused", False))
                engine._wait_first_block.append(mark)
                engine.post(partial(setattr, engine, "paused", paused), None)
            elif cmd == "play":
                engine.post(partial(setattr, engine, "paused", False), mark)
            elif cmd == "pause":
                engine.post(partial(setattr, engine, "paused", True), mark)
            elif cmd == "seek":
                if isinstance(source, Decoder):
                    engine._wait_first_block.append(mark)
                    source.request_seek(float(msg["pos"]))  # type: ignore[arg-type]
                else:  # pcm: only our own queue can be flushed
                    engine.post(engine.queue.clear, mark)
            elif cmd == "chain":
                slots = [_load_plugin(path, params) for path, params in _plugin_specs(msg)]
                engine.post(partial(setattr, engine, "chain", slots), mark)
                out.send({
                    "ev": "params",
                    "id": ident,
                    "slots": [
                        {
                            "name": s.plugin.name,
                            "latency_samples": int(
                                getattr(s.plugin, "reported_latency_samples", 0) or 0
                            ),
                            "params": _describe(s.plugin),
                        }
                        for s in slots
                    ],
                })
            elif cmd == "param":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                name, value = str(msg["name"]), msg["value"]

                def apply_param(
                    slot: Slot = slot, name: str = name, value: object = value, ident: int = ident
                ) -> None:
                    _set_param(slot.plugin, name, value)
                    # The plugin's own words for the value it settled on.
                    row = _describe_one(name, slot.plugin.parameters[name])
                    out.post({
                        "ev": "params",
                        "id": ident,
                        "slots": [{"name": slot.plugin.name, "params": [row]}],
                    })

                engine.post(apply_param, mark)
            elif cmd == "bypass":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                on = bool(msg.get("on", True))
                engine.post(partial(setattr, slot, "bypass", on), mark)
            elif cmd == "volume":
                gain = float(msg["gain"])  # type: ignore[arg-type]
                engine.post(partial(setattr, engine, "gain", gain), mark)
            elif cmd == "describe":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                out.send({
                    "ev": "params",
                    "id": ident,
                    "slots": [{"name": slot.plugin.name, "params": _describe(slot.plugin)}],
                })
            elif cmd == "state":
                slot = engine.chain[int(msg["slot"])]  # type: ignore[call-overload]
                state = base64.b64encode(bytes(slot.plugin.raw_state)).decode("ascii")
                out.send({"ev": "state", "id": ident, "state": state})
            elif cmd == "stats":
                now_cpu, now_wall = time.process_time(), time.perf_counter()
                s = engine.stats
                out.send({
                    "ev": "stats",
                    "id": ident,
                    "callbacks": s.callbacks,
                    "device_underflows": s.device_underflows,
                    "starved": s.starved,
                    "plugin_errors": s.plugin_errors,
                    "cb_mean_ms": round(s.cb_total_s / max(1, s.callbacks) * 1000, 3),
                    "cb_max_ms": round(s.cb_max_s * 1000, 3),
                    "block_ms": round(engine.blocksize / rate * 1000, 2),
                    "dac_offset_ms": round(s.dac_offset_s * 1000, 2),
                    "cpu_pct_one_core": round(
                        (now_cpu - cpu0) / max(1e-9, now_wall - wall0) * 100, 2
                    ),
                    "heard_pos": round(engine.heard_pos, 3),
                    "last_peak": engine.last_peak,
                    "pcm_frames_read": source.frames_read
                    if isinstance(source, PcmPipeSource)
                    else None,
                    "latencies_ms": s.latencies_ms,
                })
                if msg.get("reset", True):  # a new measuring window
                    cpu0, wall0 = now_cpu, now_wall
                    s.cb_max_s = 0.0
        except (
            KeyError,
            IndexError,
            ValueError,
            TypeError,
            PluginBundleError,
            ImportError,
            RuntimeError,
        ) as error:
            out.send({"ev": "error", "id": ident, "cmd": cmd, "msg": str(error)})
    if source is not None:
        source.stop = True
    stream.stop()
    stream.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
