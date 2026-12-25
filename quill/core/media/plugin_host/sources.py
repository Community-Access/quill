"""Where the helper's audio comes from: PyAV decoding, with Player's own effects.

Runs only inside the helper process (:mod:`.helper` imports it); like the
helper, it is never imported by Player.

The decode thread resamples to the device rate and then runs Player's own
filter chain (the equalizer, Volume boost and every effect, less the limiter;
:mod:`.filters`) through a PyAV ``av.filter.Graph``, ahead of the audio
callback, so the effects cost the callback nothing. Changing the effects
rebuilds the graph and re-decodes from what is being heard, which is a seek's
latency (about 20 ms), not the 200 ms lookahead.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

import numpy as np

from quill.core.media.plugin_host.filters import filter_name_and_args


@dataclass
class Block:
    """One block of audio, ``frames x 2`` float32, and where it came from."""

    data: Any
    pos: float  # source position of the first frame, in seconds
    gen: int  # seek generation; a block from before the last seek is dropped


class Blocker:
    """Cuts arbitrary-length frames into exact ``blocksize`` blocks."""

    def __init__(self, blocksize: int) -> None:
        self.blocksize = blocksize
        self.pending = np.zeros((0, 2), dtype=np.float32)
        self.pending_pos = 0.0

    def reset(self, pos: float) -> None:
        self.pending = np.zeros((0, 2), dtype=np.float32)
        self.pending_pos = pos

    def feed(self, samples: Any, rate: int) -> list[tuple[Any, float]]:
        self.pending = np.concatenate((self.pending, samples)) if len(self.pending) else samples
        blocks = []
        while len(self.pending) >= self.blocksize:
            blocks.append((np.ascontiguousarray(self.pending[: self.blocksize]), self.pending_pos))
            self.pending = self.pending[self.blocksize :]
            self.pending_pos += self.blocksize / rate
        return blocks


def build_graph(filters: Sequence[str], rate: int) -> Any:
    """A PyAV filter graph running *filters* on float stereo at *rate*, or None."""
    if not filters:
        return None
    import av

    graph = av.filter.Graph()
    prev = graph.add_abuffer(
        sample_rate=rate, format="flt", layout="stereo", time_base=Fraction(1, rate)
    )
    for spec in [*filters, f"aformat=sample_fmts=flt:channel_layouts=stereo:sample_rates={rate}"]:
        name, args = filter_name_and_args(spec)
        node = graph.add(name, args) if args else graph.add(name)
        prev.link_to(node)
        prev = node
    sink = graph.add("abuffersink")
    prev.link_to(sink)
    graph.configure()
    return graph


def _pull_all(graph: Any) -> list[Any]:
    import av

    frames = []
    while True:
        try:
            frames.append(graph.pull())
        except (av.error.BlockingIOError, av.error.EOFError):
            return frames


class Decoder(threading.Thread):
    """PyAV decode + resample to the device rate (+ Player's effects), ahead of the callback."""

    def __init__(self, engine: Any, path: str, start: float, ident: int = 0) -> None:
        super().__init__(name="plugin-host-decoder", daemon=True)
        self.engine = engine
        self.path = path
        self.command_id = ident
        self.seek_to: float | None = start if start > 0 else None
        self.lock = threading.Lock()
        self.stop = False
        self.filter_error_said = False
        self._graph_pts = 0

    def refilter(self) -> None:
        """The effects changed: decode again from what is being heard, through them."""
        self.request_seek(self.engine.heard_pos)

    def _graph(self) -> Any:
        try:
            return build_graph(list(self.engine.filters), self.engine.rate)
        except Exception as error:  # noqa: BLE001 - play on without them, and say so once
            if not self.filter_error_said:
                self.filter_error_said = True
                self.engine.out.send({
                    "ev": "error",
                    "cmd": "filters",
                    "msg": f"Player's own effects could not run with plugins: {error}",
                })
            return None

    def request_seek(self, pos: float) -> None:
        with self.lock:
            self.seek_to = max(0.0, pos)
            self.engine.gen += 1
            self.engine.seeking = True
            self.engine.source_done = False
            self.engine.eof_sent = False
            self.engine.queue.clear()
            self.engine.room.set()

    def run(self) -> None:
        import av

        engine = self.engine
        blocker = Blocker(engine.blocksize)
        try:
            container = av.open(self.path)
            stream: Any = container.streams.audio[0]
            stream.thread_type = "AUTO"
        except Exception as error:  # noqa: BLE001 - reported, not raised
            engine.out.send({
                "ev": "error",
                "id": self.command_id,
                "cmd": "open",
                "msg": f"Could not open the file: {error}",
            })
            engine.source_done = True
            return
        self.duration = float(container.duration or 0) / 1_000_000
        engine.out.send({"ev": "opened", "id": self.command_id, "duration": self.duration})
        while not self.stop:
            with self.lock:
                target, self.seek_to = self.seek_to, None
                gen = engine.gen
            resampler = av.AudioResampler(format="flt", layout="stereo", rate=engine.rate)
            graph = self._graph()
            self._graph_pts = 0
            skip_until = 0.0
            if target is not None:
                container.seek(
                    int(target / stream.time_base), stream=stream, backward=True, any_frame=False
                )
                skip_until = target
            blocker.reset(target or 0.0)
            first = True
            interrupted = False
            for frame in container.decode(stream):
                if self.stop or self.seek_to is not None or gen != engine.gen:
                    interrupted = True
                    break
                frame_pos = float(frame.pts * stream.time_base) if frame.pts is not None else None
                for out_frame in self._through(graph, resampler.resample(frame)):
                    samples = out_frame.to_ndarray().reshape(-1, 2)
                    if first:
                        start = frame_pos if frame_pos is not None else 0.0
                        if skip_until > start:
                            drop = int((skip_until - start) * engine.rate)
                            samples = samples[drop:]
                            start = skip_until
                        blocker.reset(start)
                        first = False
                    for data, pos in blocker.feed(samples, engine.rate):
                        if not engine.push(Block(data, pos, gen)):
                            interrupted = True
                            break
                    if interrupted:
                        break
                if interrupted:
                    break
            if not interrupted and gen == engine.gen:
                engine.source_done = True
                # Wait for a seek (or quit); the callback reports the end.
                while not self.stop and self.seek_to is None:
                    time.sleep(0.02)
        container.close()

    def _through(self, graph: Any, frames: Sequence[Any]) -> list[Any]:
        """*frames* after Player's effects (unchanged when there are none)."""
        if graph is None:
            return list(frames)
        out: list[Any] = []
        for frame in frames:
            frame.pts = self._graph_pts
            frame.time_base = Fraction(1, self.engine.rate)
            self._graph_pts += frame.samples
            graph.push(frame)
            out.extend(_pull_all(graph))
        return out


__all__ = ["Block", "Blocker", "Decoder", "build_graph"]
