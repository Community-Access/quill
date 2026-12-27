"""Quill Radio's Audiobookshelf adapter: the seams, against the local fake server."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import pytest

from quill.core.audiobookshelf import playback as abs_playback
from quill.core.audiobookshelf.address import parse_address
from quill.core.audiobookshelf.client import Credentials
from quill.core.audiobookshelf.servers import SavedServer, ServerStore, save_credentials
from quill.ui.radio import abs_radio
from tests.unit.core.audiobookshelf_fake import (
    BOOK_MULTI,
    BOOK_SINGLE,
    TOKEN,
    FakeAbs,
    _serve,
)

REPO = Path(__file__).resolve().parents[4]


@pytest.fixture
def abs_server() -> Any:
    yield from _serve(FakeAbs())


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    return tmp_path


class _Tasks:
    """Runs a submitted job at once, like the task manager would, later."""

    def submit(
        self, name: str, func: Any, *, on_success: Any = None, on_failure: Any = None, **_kw: Any
    ) -> None:
        try:
            result = func()
        except Exception as error:  # noqa: BLE001
            if on_failure:
                on_failure(name, error)
            return
        if on_success:
            on_success(name, result)


class _State:
    def __init__(self) -> None:
        self.station: Any = None


class _Controller:
    def __init__(self) -> None:
        self._state = _State()
        self.played: list[Any] = []
        self.states: list[Any] = []
        self.position = 0
        self._episode_chapters: list[Any] = []

    @property
    def state(self) -> _State:
        return self._state

    def play_station(self, station: Any) -> None:
        self.played.append(station)
        self._state.station = station

    def position_ms(self) -> int:
        return self.position

    def _set_state(self, state: Any, **_kw: Any) -> None:
        self.states.append(state)


class _App:
    def __init__(self) -> None:
        self._task_manager = _Tasks()
        self.said: list[str] = []
        self._safe_mode = False

    def _announce(self, text: str) -> None:
        self.said.append(text)


@pytest.fixture
def app() -> Any:
    application = _App()
    abs_radio.install(application)
    yield application
    abs_radio._APP = None


def _connect(fake: FakeAbs, data_dir: Path) -> SavedServer:
    address = parse_address(f"http://127.0.0.1:{fake.port}")
    assert address is not None
    server = SavedServer.new("Home", address, user_name="jeff", plain_http_ok=True)
    ServerStore(data_dir).put(server)
    save_credentials(server.id, Credentials(TOKEN))
    return server


def _begin(fake: FakeAbs, data_dir: Path, item: str, app: _App, **kw: Any) -> tuple[Any, Any]:
    server = _connect(fake, data_dir)
    play = abs_playback.open_playback(data_dir, server.id, item, **kw)
    controller = _Controller()
    abs_radio.begin(controller, play, app._announce, resumed=kw.get("start") is None)
    return controller, play


def test_a_book_plays_with_a_token_free_identity_and_its_place(
    abs_server: FakeAbs, data_dir: Path, app: _App
) -> None:
    abs_server.progress[(BOOK_SINGLE, "")] = {"currentTime": 5000.0, "duration": 127200.0}
    controller, play = _begin(abs_server, data_dir, BOOK_SINGLE, app)
    station = controller.played[-1]
    assert station.source == "Audiobookshelf" and station.is_recording
    assert "token" not in station.stream_url  # what history and favorites can see
    assert abs_radio.start_ms(station) == 5_000_000
    assert abs_radio.start_ms(station) == 0  # consumed once
    assert abs_radio.engine_url(station).stream_url.endswith(f"?token={TOKEN}")
    # The fake names every session "Title"; one sentence, not "Playing" plus a resume line.
    assert app.said == ["Resuming Title at 1 hour 23 minutes 20 seconds."]
    assert abs_radio.apply_chapters(controller, station)
    assert [c.start_ms for c in controller._episode_chapters] == [0, 360500, 4000000]
    abs_playback.forget(station.stream_url)


def test_other_stations_pass_through_every_hook(app: _App) -> None:
    from quill.core.radio.models import RadioStation

    station = RadioStation(name="WXYZ", stream_url="https://example.org/live")
    controller = _Controller()
    controller._state.station = station
    assert abs_radio.engine_url(station) is station
    assert abs_radio.start_ms(station) is None
    assert abs_radio.apply_chapters(controller, station) is False
    assert abs_radio.remember(controller) is False
    assert abs_radio.handle_finished(controller) is False


def test_leaving_a_book_sends_the_place(abs_server: FakeAbs, data_dir: Path, app: _App) -> None:
    controller, play = _begin(abs_server, data_dir, BOOK_SINGLE, app, start=0.0)
    controller.position = 600_000
    assert abs_radio.remember(controller) is True
    assert abs_server.synced and abs_server.synced[-1][1]["currentTime"] == 600.0
    abs_playback.forget(controller.played[-1].stream_url)


def test_a_multi_file_book_moves_on_then_is_marked_finished(
    abs_server: FakeAbs, data_dir: Path, app: _App
) -> None:
    from quill.ui.radio.playback_state import RadioPlayerState

    controller, play = _begin(abs_server, data_dir, BOOK_MULTI, app, start=0.0)
    first = controller.played[-1]
    assert abs_radio.handle_finished(controller) is True
    second = controller.played[-1]
    assert second.stream_url != first.stream_url and "part 2 of 2" in second.name
    assert abs_radio.start_ms(second) == 0
    assert abs_radio.handle_finished(controller) is True
    assert controller.states[-1] == RadioPlayerState.STOPPED
    assert abs_server.patched and abs_server.patched[-1][1]["isFinished"] is True
    assert app.said[-1].endswith("Marked finished on Home.")


def test_browse_lists_the_branch(data_dir: Path) -> None:
    from quill.core.radio import browse_sources

    assert ("abs", "Audiobookshelf") in browse_sources.ROOT_SOURCES
    (row,) = browse_sources.browse("abs")
    assert row.is_action and row.label == "Connect an Audiobookshelf Server..."
    assert browse_sources.browse("abs", safe_mode=True)[0].label.endswith("Safe Mode.")


def test_browse_routes_every_abs_row_to_the_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.radio import browse_actions

    seen: list[str] = []
    monkeypatch.setattr(abs_radio, "perform", lambda _host, node_id: seen.append(node_id))
    browse_actions.perform(object(), "absplay:s\ti\t\tresume")
    assert seen == ["absplay:s\ti\t\tresume"]


def test_connect_from_the_tree_reloads_the_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    reloaded: list[str] = []

    class Tree:
        _win = None
        _task_manager = _Tasks()
        _safe_mode = False

        def _announce(self, _t: str) -> None: ...

        def _reload_source_branch(self, node_id: str) -> None:
            reloaded.append(node_id)

    monkeypatch.setattr("quill.ui.audiobookshelf_connect.connect_server", lambda _h: object())
    abs_radio.perform(Tree(), "absconnect")
    assert reloaded == ["abs"]


# -- one implementation ----------------------------------------------------------

_ADAPTERS = (
    "quill/ui/radio/abs_radio.py",
    "quill/core/radio/browse_audiobookshelf.py",
    "quill/apps/player_audiobookshelf.py",
)
_FORBIDDEN_IMPORTS = {"urllib", "http", "ssl", "socket", "json", "quill.core.http_client"}


@pytest.mark.parametrize("path", _ADAPTERS)
def test_the_adapter_holds_no_second_implementation(path: str) -> None:
    """The client, the rows and the windows exist once, in shared code.

    An adapter that talked to the server itself, parsed its JSON, or built its
    own window would be the quiet way the two apps drift apart.
    """
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            imported.add(node.module.split(".")[0])
        if isinstance(node, ast.ClassDef) and not node.name.endswith("Mixin"):
            pytest.fail(f"{path} defines class {node.name}; shared code should own it")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert "/api/" not in node.value, f"{path} names a server endpoint"
    assert not imported & _FORBIDDEN_IMPORTS, imported & _FORBIDDEN_IMPORTS
    assert any(name.startswith("quill.core.audiobookshelf") for name in imported)
