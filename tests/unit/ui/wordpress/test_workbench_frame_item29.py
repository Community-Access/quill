"""The shared Workbench frame: lanes, menus, copy and help (features item 29).

#4705 row 12 (one spoken copy outcome), #4705 row 37 (tree loads have their own
lane), #4712 rows 10 and 11 (bounded menu work, no accumulating bindings) and
#4712 rows 26 and 27 (Search Help goes to the chosen instance; F1 never fails
in silence).
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui import workbench_frame_help as frame_help  # noqa: E402
from quill.ui.workbench_frame import NodeRef  # noqa: E402
from quill.ui.workbench_frame_tasks import task_lanes  # noqa: E402
from tests.unit.ui.wordpress.test_wp_workbench_window import (  # noqa: E402
    SITE,
    _go,
)
from tests.unit.ui.wordpress.test_wp_workbench_window import bench as _bench  # noqa: E402

bench = _bench

# -- #4705 row 37: a long command cannot hold up a tree load -------------------------------


class _Lane:
    """A pool that runs nothing until told to: a fake workload."""

    def __init__(self, workers: int) -> None:
        self.workers = workers
        self.waiting: list[tuple[str, Any, dict[str, Any]]] = []
        self.stopped = False

    def submit(self, name: str, func: Any, **kwargs: Any) -> None:
        self.waiting.append((name, func, kwargs))

    def run_next(self) -> None:
        _name, func, kwargs = self.waiting.pop(0)
        kwargs["on_success"](None, func())

    def shutdown(self, **_kwargs: Any) -> None:
        self.stopped = True


def test_loads_and_commands_have_a_lane_each() -> None:
    made: list[_Lane] = []

    def make(workers: int) -> _Lane:
        made.append(_Lane(workers))
        return made[-1]

    window = SimpleNamespace()
    command, load, managers = task_lanes(lambda: window, make)
    commands_lane, loads_lane = made
    done: list[str] = []
    # Two exports and a search fill the command lane and never finish.
    for name in ("export", "archive", "search"):
        command(name, lambda: "late", done.append, done.append)
    load("Workbench posts", lambda: "rows", done.append, done.append)
    assert [n for n, _f, _k in commands_lane.waiting] == ["export", "archive", "search"]
    assert [n for n, _f, _k in loads_lane.waiting] == ["Workbench posts"]
    loads_lane.run_next()  # the load is answered while every command still waits
    assert done == ["rows"] and len(commands_lane.waiting) == 3
    assert len(managers) == 2


def test_the_frame_sends_a_node_load_down_the_load_lane_only(bench) -> None:
    _go(bench, NodeRef("site", "posts", SITE))
    loads: list[str] = []
    commands: list[str] = []
    bench._run_load = lambda name, *_a: loads.append(name)
    bench._run_background = lambda name, *_a: commands.append(name)
    bench.reload(report=False)
    assert len(loads) == 1 and loads[0].startswith("Workbench ")
    assert commands == []


# -- #4712 rows 10 and 11: menus ------------------------------------------------------------


class _Opened:
    def __init__(self, menu: Any) -> None:
        self.menu = menu

    def GetMenu(self) -> Any:
        return self.menu

    def Skip(self) -> None:
        pass


def test_opening_one_menu_asks_only_about_that_menus_commands(bench, monkeypatch) -> None:
    asked: list[str] = []
    plain = bench.can_run
    monkeypatch.setattr(bench, "can_run", lambda c: asked.append(c) or plain(c))
    bar = bench.frame.GetMenuBar()
    first = bar.GetMenu(0)
    bench._on_menu_open(_Opened(first))
    mine = {c for c, menu in bench._item_menu.items() if menu is first}
    assert mine and set(asked) <= mine | {a for a in asked if a not in bench._menu_items}
    assert {a for a in asked if a in bench._menu_items} == mine
    assert len(mine) < len(bench._menu_items)
    asked.clear()
    bench._on_menu_open(_Opened(wx.Menu()))  # a context menu: none of the bar's rows
    assert [a for a in asked if a in bench._menu_items] == []


def test_rebuilt_rows_do_not_pile_up_handlers_and_run_exactly_once(bench, monkeypatch) -> None:
    ran: list[str] = []
    monkeypatch.setattr(
        bench.provider,
        "dynamic_menu",
        lambda key: [("One", lambda: ran.append("one")), ("Two", lambda: ran.append("two"))],
        raising=False,
    )
    binds: list[Any] = []
    plain_bind = bench.frame.Bind
    monkeypatch.setattr(bench.frame, "Bind", lambda *a, **k: binds.append(a) or plain_bind(*a, **k))
    key = next(k for k in bench._dynamic_menus if k != "row_actions")
    sub = bench._dynamic_menus[key]
    for _ in range(25):
        bench.fill_dynamic_menus()
    assert binds == [], "a rebuilt row must not bind a handler of its own"
    live = {item.GetId() for s in bench._dynamic_menus.values() for item in s.GetMenuItems()}
    assert set(bench._dynamic_actions) <= live, "a deleted row leaves nothing behind"
    second = sub.GetMenuItems()[1]
    skipped: list[bool] = []
    bench._on_dynamic_row(SimpleNamespace(GetId=second.GetId, Skip=lambda: skipped.append(True)))
    assert ran == ["two"] and skipped == []
    bench._on_dynamic_row(SimpleNamespace(GetId=lambda: -12345, Skip=lambda: skipped.append(True)))
    assert ran == ["two"] and skipped == [True]  # not ours: left for its own handler


def test_rebuilding_the_bar_does_not_bind_the_frame_again(bench, monkeypatch) -> None:
    kinds: list[Any] = []
    plain_bind = bench.frame.Bind
    monkeypatch.setattr(
        bench.frame, "Bind", lambda *a, **k: kinds.append((a[0], len(a))) or plain_bind(*a, **k)
    )
    bench._build_menu()
    bench._build_menu()
    assert [k for k in kinds if k[0] is wx.EVT_MENU_OPEN] == []
    assert [k for k in kinds if k[0] is wx.EVT_MENU and k[1] == 2] == []  # no second catch-all


# -- #4705 row 12: a copy is spoken once -----------------------------------------------------


@pytest.mark.parametrize(("reached", "heard"), [(True, 1), (False, 0)])
def test_runner_setup_commands_say_one_outcome(reached: bool, heard: int) -> None:
    from quill.ui.github_workbench_runner_admin import GitHubWorkbenchRunnerAdminMixin

    said: list[str] = []
    asked: list[bool] = []

    def copy_text(_text: str, *, say_done: bool = True) -> bool:
        asked.append(say_done)
        return reached

    host = GitHubWorkbenchRunnerAdminMixin.__new__(GitHubWorkbenchRunnerAdminMixin)
    host.frame = SimpleNamespace(copy_text=copy_text)
    host._say = said.append  # type: ignore[method-assign]
    host._copy_commands("./config.sh --token X", "Linux")
    assert asked == [False]  # the frame adds no "Copied." of its own
    assert len(said) == heard  # and a failed copy is never followed by "Copied the setup..."


# -- #4712 rows 26 and 27: help ---------------------------------------------------------------


@pytest.fixture
def two_sites(bench, monkeypatch):
    monkeypatch.setattr(
        bench.provider, "instances", lambda template: (SITE, "Second Site") if template else ()
    )
    went: list[NodeRef] = []
    monkeypatch.setattr(bench, "select", lambda ref: went.append(ref) or True)
    return went


def _hit(kind: str = "node") -> Any:
    return SimpleNamespace(kind=kind, target="site:posts", title="Posts", body="All the posts.")


def test_search_help_goes_to_the_site_you_are_in_not_the_first(
    bench, two_sites, monkeypatch
) -> None:
    monkeypatch.setattr(bench.provider, "current_instance", lambda _t: "Second Site")
    bench.current = NodeRef("", "home")
    bench._follow(_hit())
    assert two_sites == [NodeRef("site", "posts", "Second Site")]


def test_search_help_asks_which_site_when_it_cannot_tell(bench, two_sites, monkeypatch) -> None:
    monkeypatch.setattr(bench.provider, "current_instance", lambda _t: "")
    bench.current = NodeRef("", "home")
    shown: list[Any] = []

    class _Chooser:
        def __init__(self, _parent: Any, title: str, prompt: str, rows: Any) -> None:
            shown.append((title, prompt, [row.text for row in rows]))
            self.rows = list(rows)

        def show(self) -> None:
            self.rows[1].run()  # the person picks the second

    monkeypatch.setattr(frame_help, "ActionListDialog", _Chooser)
    bench._follow(_hit())
    assert shown == [
        ("Search Help", "Posts is in each of these. Which one?", [SITE, "Second Site"])
    ]
    assert two_sites == [NodeRef("site", "posts", "Second Site")]


def test_f1_says_something_when_its_window_cannot_open(bench, monkeypatch) -> None:
    _go(bench, NodeRef("site", "posts", SITE))

    def broken(*_a: Any, **_k: Any) -> Any:
        raise RuntimeError("no help window today")

    from quill.ui import app_context_help

    monkeypatch.setattr(app_context_help, "topics_for", broken)
    bench.said.clear()
    bench.show_layered_help()
    assert len(bench.said) == 1
    assert bench.said[0].startswith("The help window could not be opened.")
    assert "Shift+F1 lists what you can do here" in bench.said[0]
    assert bench.provider.node_help(bench.current, bench.node(bench.current)) in bench.said[0]
