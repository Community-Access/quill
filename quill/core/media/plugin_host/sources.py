"""Where the helper's audio comes from: PyAV decoding, with Player's own effects.

Runs only inside the helper process (:mod:`.helper` imports it); like the
helper, it is never imported by Player.

A :class:`Track` is one open file. It decodes, resamples to the device rate
and then runs Player's own filter chain (the equalizer, Volume boost and every
effect, less the limiter; :mod:`.filters`) through a PyAV ``av.filter.Graph``,
ahead of the audio callback, so the effects cost the callback nothing.

**Speed** is the last step of that graph: ``atempo`` stretches the time and
keeps the pitch, as libmpv's own filter does (:func:`.filters.tempo_filters`).
A block's position is counted in media time -- each frame out is ``speed``
frames of the file -- so the position, the time left, bookmarks and the saved
place all stay true at any speed. Changing the speed or the effects rebuilds
the graph and decodes again from what is being heard, which is a seek's latency
(about 20 ms), not the 200 ms lookahead, and loses no place.

The :class:`Feeder` is the decode thread. It also joins files end to end:

* **Gapless.** Player names the file that follows (``cue``) and the feeder
  opens it ahead. When the playing file runs out, the next one's first frames
  fill the same block, so no silence is ever queued; each file is resampled to
  the device rate, so two formats join as easily as one.
* **Crossfade.** With a fade length in the cue, the next file starts that long
  before the end and the two are mixed here, on the equal-power curve, before
  the plugin chain -- so the plugins hear one stream.

The file being left stays open until the next one is *heard*. Until then a seek
or a change of effects still belongs to it, so the feeder goes back to it and
keeps the next file ready, rather than applying the listener's seek to a file
they have not reached.
"""

from __future__ import annotations

import math
import threading
from collections.abc import Callable, Sequence
from fractions import Fraction
from typing import Any

import numpy as np

from quill.core.media.plugin_host.engine import Block
from quill.core.media.plugin_host.filters import filter_name_and_args, tempo_filters

_EMPTY = np.zeros((0, 2), dtype=np.float32)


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


def _never() -> bool:
    return False


class Track:
    """One open file: decoded, at the device rate, through the effects and the speed."""

    def __init__(self, engine: Any, path: str, ident: int = 0, begin: float = 0.0) -> None:
        self.engine = engine
        self.path = path
        self.ident = ident
        #: Where the file starts when it follows another (a DAISY heading's offset).
        self.begin = max(0.0, begin)
        self.duration = 0.0
        self.speed = 1.0
        self.rate = int(engine.rate)
        self.done = False
        self.filter_error_said = False
        self._container: Any = None
        self._stream: Any = None
        self._frames: Any = None
        self._resampler: Any = None
        self._graph: Any = None
        self._graph_pts = 0
        self._started = False
        self._first = True
        self._target = 0.0
        self._drop = 0
        self._pending: Any = _EMPTY
        self._pos = 0.0

    def open(self) -> None:
        """Open the file (raises what PyAV raises when it cannot)."""
        import av

        self._container = av.open(self.path)
        self._stream = self._container.streams.audio[0]
        self._stream.thread_type = "AUTO"
        self.duration = float(self._container.duration or 0) / 1_000_000

    def close(self) -> None:
        container, self._container = self._container, None
        self._frames = None
        if container is not None:
            try:
                container.close()
            except Exception:  # noqa: BLE001 - it is being dropped either way
                pass

    def restart(self, target: float | None = None) -> None:
        """Decode from *target* (default: where the file begins), as the engine is set now."""
        import av

        at = self.begin if target is None else max(0.0, target)
        self.rate = int(self.engine.rate)
        self._resampler = av.AudioResampler(format="flt", layout="stereo", rate=self.rate)
        self._graph, self.speed = self._build_graph()
        self._graph_pts = 0
        if at > 0 or self._started:
            self._container.seek(
                int(at / self._stream.time_base),
                stream=self._stream,
                backward=True,
                any_frame=False,
            )
        self._frames = self._container.decode(self._stream)
        self._started = True
        self._first = True
        self._target = at
        self._drop = 0
        self._pending = _EMPTY
        self._pos = at
        self.done = False

    def _build_graph(self) -> tuple[Any, float]:
        """The graph for the effects and the speed, and the speed it really plays at."""
        engine = self.engine
        speed = float(engine.speed)
        tempo = tempo_filters(speed)
        for filters in ([*engine.filters, *tempo], tempo):
            try:
                return build_graph(filters, self.rate), (speed if tempo else 1.0)
            except Exception as error:  # noqa: BLE001 - play on without them, and say so once
                if not self.filter_error_said:
                    self.filter_error_said = True
                    engine.out.send({
                        "ev": "error",
                        "cmd": "filters",
                        "msg": f"Player's own effects could not run with plugins: {error}",
                    })
        return None, 1.0  # not even the speed: normal speed, and the position stays true

    def read(self, frames: int, abort: Callable[[], bool] = _never) -> tuple[Any, float]:
        """Up to *frames* frames and the media position of the first.

        Fewer than asked for means the file has ended (or *abort* said stop).
        """
        while len(self._pending) < frames and not self.done:
            if abort():
                break
            self._decode_more()
        data = self._pending[:frames]
        pos = self._pos
        self._pending = self._pending[frames:]
        self._pos += len(data) * self.speed / self.rate
        return data, pos

    def _decode_more(self) -> None:
        try:
            frame = next(self._frames)
        except Exception:  # noqa: BLE001 - the end, or a file damaged from here on
            self._finish()
            return
        if self._first:
            self._first = False
            start = float(frame.pts * self._stream.time_base) if frame.pts is not None else None
            if start is None or start <= self._target:
                # The decoder starts on a frame boundary before the place asked for.
                behind = self._target - (start if start is not None else self._target)
                self._drop = int(behind * self.rate / self.speed)
            else:
                self._pos = start
        self._take(self._through(self._resampler.resample(frame)))

    def _finish(self) -> None:
        """The file ended: what the resampler, the effects and the speed still hold."""
        self.done = True
        try:
            tail = self._through(self._resampler.resample(None))
            if self._graph is not None:
                self._graph.push(None)
                tail.extend(_pull_all(self._graph))
            self._take(tail)
        except Exception:  # noqa: BLE001 - a tail that cannot be flushed is a few ms
            pass

    def _take(self, frames: Sequence[Any]) -> None:
        for frame in frames:
            samples = frame.to_ndarray().reshape(-1, 2)
            if self._drop:
                dropped = min(self._drop, len(samples))
                self._drop -= dropped
                samples = samples[dropped:]
            if len(samples):
                self._pending = (
                    np.concatenate((self._pending, samples)) if len(self._pending) else samples
                )

    def _through(self, frames: Sequence[Any]) -> list[Any]:
        """*frames* after Player's effects and the speed (unchanged when there are none)."""
        graph = self._graph
        if graph is None:
            return list(frames)
        out: list[Any] = []
        for frame in frames:
            frame.pts = self._graph_pts
            frame.time_base = Fraction(1, self.rate)
            self._graph_pts += frame.samples
            graph.push(frame)
            out.extend(_pull_all(graph))
        return out


class Feeder(threading.Thread):
    """The decode thread: fills the engine's queue, and joins one file to the next."""

    def __init__(self, engine: Any, track_type: Callable[..., Track] = Track) -> None:
        super().__init__(name="plugin-host-decoder", daemon=True)
        self.engine = engine
        self.track_type = track_type
        self.lock = threading.Lock()
        self.requests: list[tuple[Any, ...]] = []
        self.wake = threading.Event()
        self.stop = False
        #: True while a request is being carried out (the tests wait on it).
        self.serving = False
        self.cur: Track | None = None
        #: The file Player said follows, opened ahead and not yet started.
        self.nxt: Track | None = None
        #: The file being left, kept until the next one is heard.
        self.old: Track | None = None
        self.fade = 0.0  # seconds of crossfade the cue asked for
        self.fading = False
        self.fade_frames = 0
        self.fade_at = 0
        self._ending = False

    # -- asked from the command thread ------------------------------------------
    def open(self, path: str, start: float, ident: int) -> None:
        self._ask(("open", path, start, ident), track=None)

    def seek(self, pos: float, track: int = 0) -> None:
        """Go to *pos* in file *track* (0: whatever is being heard)."""
        self._ask(("seek", max(0.0, pos), track), track=track)

    def refilter(self) -> None:
        """The effects, the speed or the device rate changed: decode again from what is heard."""
        self._ask(("seek", None, 0), track=0)

    def cue(self, path: str, start: float, fade: float, ident: int) -> None:
        """The file that follows this one ("" for none), and the crossfade in seconds."""
        self._ask(("cue", path, start, fade, ident), track=-1)

    def _ask(self, request: tuple[Any, ...], *, track: int | None) -> None:
        """Queue *request*; cut what is queued now when that is already known to be right.

        *track* None is a new file (always cut), -1 a cue (never). A seek or a
        change of sound cuts at once, except between two files: there only the
        decode thread and the audio thread know which file is being heard, so
        they decide -- unless the seek names the new file, which says it is.
        """
        with self.lock:
            cur = self.cur
            named = cur is not None and track == cur.ident
            cut = track is None or (track != -1 and (self.old is None or named))
            if cut:
                self.engine.cut()
            self.requests.append((*request, cut))  # the decode thread cuts if this did not
        self.wake.set()
        self.engine.room.set()

    # -- the decode thread ----------------------------------------------------------
    def run(self) -> None:
        engine = self.engine
        while not self.stop:
            self._serve()
            self._tidy()
            if self.cur is None or engine.source_done:
                self.wake.wait(0.02)
                self.wake.clear()
                continue
            gen = engine.gen
            self._ending = False
            block = self._next_block(gen)
            if block is None:
                continue
            if engine.push(block) and self._ending and gen == engine.gen:
                engine.source_done = True  # the callback reports the end
        for track in (self.cur, self.nxt, self.old):
            if track is not None:
                track.close()

    def _serve(self) -> None:
        while True:
            with self.lock:
                if not self.requests:
                    self.serving = False
                    return
                request = self.requests.pop(0)
                self.serving = True
            kind = request[0]
            if kind == "open":
                self._open(request[1], request[2], request[3])
            elif kind == "seek":
                self._restart(request[1], request[2], request[3])
            else:
                self._cue(request[1], request[2], request[3], request[4])

    def _tidy(self) -> None:
        """Close the file that was left once the next one is being heard."""
        old, cur = self.old, self.cur
        if old is not None and not self.fading and cur is not None:
            if self.engine.heard_track == cur.ident:
                with self.lock:
                    self.old = None
                old.close()

    def _drop_all(self) -> None:
        tracks = (self.cur, self.nxt, self.old)
        with self.lock:
            self.cur = self.nxt = self.old = None
        for track in tracks:
            if track is not None:
                track.close()
        self.fading = False
        self.fade = 0.0
        self.engine.carry.clear()

    def _open(self, path: str, start: float, ident: int) -> None:
        engine = self.engine
        self._drop_all()
        track = self.track_type(engine, path, ident)
        try:
            track.open()
            track.restart(start if start > 0 else None)
        except Exception as error:  # noqa: BLE001 - reported, not raised
            track.close()
            engine.out.send({
                "ev": "error",
                "id": ident,
                "cmd": "open",
                "msg": f"Could not open the file: {error}",
            })
            engine.source_done = True
            return
        self.cur = track
        engine.out.send({"ev": "opened", "id": ident, "duration": track.duration})

    def _cue(self, path: str, start: float, fade: float, ident: int) -> None:
        cur = self.cur
        if self.old is not None and (cur is None or self.engine.heard_track != cur.ident):
            # Already going on to a file the listener has not reached: too late
            # to change what follows. Player's next load settles any difference.
            return
        # Otherwise this names what follows the file now heard -- which, straight
        # after a change of track, may come while the old file is still open.
        if self.nxt is not None:
            self.nxt.close()
            self.nxt = None
        self.fade = max(0.0, fade)
        if not path or self.cur is None or self.engine.source_done:
            return
        track = self.track_type(self.engine, path, ident, start)
        try:
            track.open()
        except Exception as error:  # noqa: BLE001 - Player opens it the plain way at the end
            track.close()
            self.engine.out.send({"ev": "error", "id": ident, "cmd": "cue", "msg": str(error)})
            return
        self.nxt = track

    def _restart(self, pos: float | None, track: int, cut: bool) -> None:
        """A seek (*pos*) or a change of sound (None): decode again from there.

        *cut*: what was queued has been dropped already, by whoever asked.
        """
        engine = self.engine
        old, cur = self.old, self.cur
        if old is not None and cur is not None:
            if track in (0, old.ident) and engine.cut_unless_heard(cur.ident):
                # The listener is still in the file being left: go back to it,
                # and keep the next one ready to follow.
                engine.carry.pop(cur.ident, None)
                with self.lock:
                    self.cur, self.nxt, self.old = old, cur, None
                cut = True
            else:
                if track == old.ident:
                    pos = None  # a seek in a file already left: carry on with this one
                with self.lock:
                    self.old = None
                old.close()
            self.fading = False
        elif cur is not None and track not in (0, cur.ident):
            pos = None
        if not cut:
            engine.cut()
        cur = self.cur
        if cur is None:
            return
        try:
            cur.restart(engine.heard_pos if pos is None else pos)
        except Exception:  # noqa: BLE001 - a file that will not seek has ended
            cur.done = True

    # -- one block ---------------------------------------------------------------------
    def _next_block(self, gen: int) -> Block | None:
        engine = self.engine
        cur = self.cur
        if cur is None:
            return None
        size = engine.blocksize

        def abort() -> bool:
            return self.stop or engine.gen != gen

        if self.fading:
            return self._mixed(gen, None, abort)
        data, pos = cur.read(size, abort)
        if abort():
            return None
        nxt = self.nxt
        if len(data) == size:
            if nxt is not None and self.fade > 0 and cur.duration > 0:
                left = (cur.duration - pos) / cur.speed  # seconds left, as they are heard
                if left <= self.fade and self._go_on(fading=True, left=left):
                    return self._mixed(gen, data, abort)
            return Block(data, pos, gen, cur.ident)
        # The file ended inside this block.
        if nxt is None or not self._go_on(fading=False):
            if self.requests:
                return None  # a cue that came just now is served first
            if not len(data):
                engine.source_done = True
                return None
            self._ending = True
            return Block(_padded(data, size), pos, gen, cur.ident)
        more, start = nxt.read(size - len(data), abort)
        if abort():
            return None
        joined = np.concatenate((data, more)) if len(data) else more
        return Block(_padded(joined, size), start, gen, nxt.ident)

    def _go_on(self, *, fading: bool, left: float = 0.0) -> bool:
        """Start the cued file; from here its blocks are queued. False when it cannot start."""
        engine = self.engine
        cur, nxt = self.cur, self.nxt
        if cur is None or nxt is None:
            return False
        with self.lock:
            if self.requests:
                return False  # something was asked a moment ago: that first
            try:
                nxt.restart(None)
            except Exception:  # noqa: BLE001 - Player opens it the plain way at the end
                nxt.close()
                self.nxt = None
                return False
            if self.old is not None:
                self.old.close()  # two files ago; the one before is being left now
            self.old, self.cur, self.nxt = cur, nxt, None
        engine.carry[nxt.ident] = {
            "ev": "track",
            "id": nxt.ident,
            "path": nxt.path,
            "duration": nxt.duration,
        }
        self.fading = fading
        if fading:
            seconds = min(self.fade, max(0.0, left))
            self.fade_frames = max(engine.blocksize, int(seconds * engine.rate))
            self.fade_at = 0
        return True

    def _mixed(self, gen: int, first: Any, abort: Callable[[], bool]) -> Block | None:
        """One block of the crossfade: the old file going, the new one coming."""
        engine = self.engine
        old, new = self.old, self.cur
        if old is None or new is None:
            self.fading = False
            return None
        size = engine.blocksize
        going = first if first is not None else old.read(size, abort)[0]
        coming, pos = new.read(size, abort)
        if abort():
            return None
        turn = np.clip((np.arange(size) + self.fade_at) / self.fade_frames, 0.0, 1.0)
        turn = (turn * (math.pi / 2)).astype(np.float32)
        mix = np.zeros((size, 2), dtype=np.float32)
        mix[: len(going)] += going * np.cos(turn[: len(going)])[:, None]
        mix[: len(coming)] += coming * np.sin(turn[: len(coming)])[:, None]
        self.fade_at += size
        if self.fade_at >= self.fade_frames or (len(coming) < size and new.done):
            self.fading = False
        return Block(mix, pos, gen, new.ident)


def _padded(data: Any, size: int) -> Any:
    if len(data) >= size:
        return np.ascontiguousarray(data[:size])
    block = np.zeros((size, 2), dtype=np.float32)
    block[: len(data)] = data
    return block


__all__ = ["Block", "Feeder", "Track", "build_graph"]
