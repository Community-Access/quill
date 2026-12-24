"""The helper session and the libmpv fallback, against a real (fake) child process.

The child is ``fake_helper.py``: a real process, so "the helper died" is a
real kill and a real broken pipe, but it loads no plugin and plays nothing.
"""

from __future__ import annotations

import subprocess
import sys
import threading
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.params import ParameterEditorModel
from quill.core.media.plugin_host.remote import HelperParameterSource
from quill.core.media.plugin_host.router import ChainEntry, PluginChainRouter
from quill.core.media.plugin_host.session import HELPER_MODULE, PluginHostSession, helper_argv

FAKE = str(Path(__file__).with_name("fake_helper.py"))


def _spawn(argv: Sequence[str]) -> subprocess.Popen[bytes]:
    return subprocess.Popen(  # noqa: S603 - fixed argv: this interpreter and a test script
        list(argv),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=0,
    )


def _session(on_lost: Callable[[str], None] | None = None) -> PluginHostSession:
    return PluginHostSession(argv=[sys.executable, FAKE], on_lost=on_lost, spawn=_spawn)


def test_helper_argv_runs_the_helper_module_with_this_python() -> None:
    argv = helper_argv(blocksize=240)
    assert argv[:3] == [sys.executable, "-m", HELPER_MODULE]
    assert argv[argv.index("--blocksize") + 1] == "240"


def test_start_waits_for_ready_and_close_is_not_a_loss() -> None:
    lost: list[str] = []
    session = _session(lost.append)
    assert session.start(timeout=20)["rate"] == 48000
    assert session.alive
    session.close()
    assert lost == []


def test_a_killed_helper_is_reported_once() -> None:
    lost: list[str] = []
    done = threading.Event()

    def on_lost(reason: str) -> None:
        lost.append(reason)
        done.set()

    session = _session(on_lost)
    session.start(timeout=20)
    session.send("crash")
    assert done.wait(10)
    assert len(lost) == 1 and "exit code 3" in lost[0]
    with pytest.raises(PluginHostError):
        session.send("play")
    assert lost == [lost[0]]  # still once


def test_parameter_editor_through_the_helper() -> None:
    session = _session()
    session.start(timeout=20)
    try:
        model = ParameterEditorModel("Fake", HelperParameterSource(session, 0))
        assert model.get("mix").value_words == "50%"
        assert model.step("mix", +1, big=True).value_words == "60%"
    finally:
        session.close()


class FakeMpv:
    def __init__(self) -> None:
        self.loads: list[tuple[str, float, bool]] = []
        self.stopped = 0
        self.now = 0.0

    def position(self) -> float:
        return self.now

    def load(self, path: str, *, start: float, paused: bool) -> None:
        self.loads.append((path, start, paused))

    def stop(self) -> None:
        self.stopped += 1


def _router(mpv: FakeMpv, said: list[str], ran: threading.Event) -> PluginChainRouter:
    def call_soon(fn: Callable[[], None]) -> None:  # stands in for wx.CallAfter
        fn()
        ran.set()

    return PluginChainRouter(
        direct=mpv,
        make_session=lambda on_lost: _session(on_lost),
        announce=said.append,
        call_soon=call_soon,
    )


def _wait_for_position(router: PluginChainRouter) -> None:
    session = router._session
    assert session is not None
    for _ in range(200):
        if session.position:
            return
        threading.Event().wait(0.01)


def test_crash_falls_back_to_libmpv_at_the_heard_position_and_says_so_once() -> None:
    mpv, said, ran = FakeMpv(), [], threading.Event()
    mpv.now = 30.0
    router = _router(mpv, said, ran)
    router.start_chain(
        [ChainEntry("C:/p/Nova.vst3", "TDR Nova", {})], path="book.mp3", paused=False
    )
    assert router.on_helper and mpv.stopped == 1
    _wait_for_position(router)
    session = router._session
    assert session is not None
    session.send("crash")
    assert ran.wait(10)
    assert mpv.loads == [("book.mp3", 42.5, False)]
    assert said == ["TDR Nova stopped working; playing without it."]
    assert router.needs_attention == {"C:/p/Nova.vst3"} and not router.on_helper
    # A plugin needing attention is not loaded again in a loop.
    router.start_chain(
        [ChainEntry("C:/p/Nova.vst3", "TDR Nova", {})], path="book.mp3", paused=False
    )
    assert not router.on_helper and said == ["TDR Nova stopped working; playing without it."]


def test_turning_the_chain_off_hands_back_quietly() -> None:
    mpv, said, ran = FakeMpv(), [], threading.Event()
    router = _router(mpv, said, ran)
    entries = [ChainEntry("a.vst3", "A", {}), ChainEntry("b.vst3", "B", {})]
    router.start_chain(entries, path="song.flac", paused=True)
    _wait_for_position(router)
    assert router.stop_chain() == 12.5
    assert mpv.loads == [("song.flac", 12.5, True)]
    assert said == [] and not ran.is_set()
