"""QUILL's GitHub Workbench Mode on the real menu bar (main_frame_github_menu.py).

The plan's four checks (docs: the Workbench menu plan, section 6.2): rows move
and are never duplicated; one chord, one command, in both modes; the adapter
owns no view logic; and switching GitHub off ends the mode.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.github import workbench_menu as table  # noqa: E402

#: Serialized onto one worker under ``-n --dist loadgroup``: this file uses
#: a real MainFrame: system-wide hotkeys and the screen-reader bridges.
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global

_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module", autouse=True)
def _developer_build():
    """GitHub is Quill GitHub's since 2026-12-25. QUILL still carries Workbench
    Mode where the feature is unlocked, and that is what this file is about;
    what a public build has instead is test_quill_has_no_pulled_out_features.py."""
    from tests.pulled_out_features import GITHUB_ONLY, unlock_pulled_out_features

    mp = pytest.MonkeyPatch()
    unlock_pulled_out_features(mp, GITHUB_ONLY)
    yield
    mp.undo()


@pytest.fixture(scope="module")
def frame(tmp_path_factory, _developer_build):
    app = shared_wx_app()
    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.main_frame import MainFrame

    data = str(tmp_path_factory.mktemp("workbench-menu-data"))
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        with patch.object(MainFrame, "check_for_updates", lambda self, **_kwargs: None):
            built = MainFrame()
    yield built
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        built.frame.Destroy()
    set_transition_announcement_policy(None)
    del app


def _walk(menu, path=()):
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        label = item.GetItemLabelText()
        if item.GetSubMenu() is not None:
            yield from _walk(item.GetSubMenu(), (*path, label))
        else:
            yield (*path, label), item


def _rows_by_top(bar) -> dict[str, list[tuple[tuple[str, ...], object]]]:
    return {bar.GetMenuLabelText(i): list(_walk(bar.GetMenu(i))) for i in range(bar.GetMenuCount())}


def _command_ids(frame, rows) -> set[str]:
    by_id = {menu_id: cid for cid, menu_id in frame._command_to_menu_id_map().items()}
    return {by_id[item.GetId()] for _path, item in rows if item.GetId() in by_id}


def _set_mode(frame, on: bool) -> None:
    if frame._github_workbench_mode != on:
        frame.toggle_github_workbench_mode()
    assert frame._github_workbench_mode == on


def test_rows_move_into_the_github_menu_and_back(frame) -> None:
    _set_mode(frame, False)
    normal = _rows_by_top(frame.frame.GetMenuBar())
    assert "GitHub" not in normal
    moved = {
        *table.command_ids(table.NORMAL_REMOTE_ROWS),
        *table.command_ids(table.REPOSITORY_ROWS),
        *table.command_ids(table.LOCAL_GIT_ROWS),
    }
    in_file_and_tools = _command_ids(frame, normal["File"] + normal["Tools"])
    assert moved <= in_file_and_tools

    _set_mode(frame, True)
    workbench = _rows_by_top(frame.frame.GetMenuBar())
    titles = list(workbench)
    assert titles.index("GitHub") == titles.index("Tools") + 1
    github_ids = _command_ids(frame, workbench["GitHub"])
    moved_out = set(table.command_ids(table.MOVED_OUT_ROWS))
    assert moved <= github_ids | moved_out
    assert not moved_out & github_ids  # they left the menu (GitHub PRD section 6)
    # Moved, never duplicated: none of them is left in File or Tools.
    assert not (moved & _command_ids(frame, workbench["File"] + workbench["Tools"]))
    labels = [path[-1] for path, _item in workbench["GitHub"]]
    assert labels[0].startswith(("Repository: ", "Leave Workbench Mode"))
    _set_mode(frame, False)
    assert "GitHub" not in _rows_by_top(frame.frame.GetMenuBar())


def test_one_chord_one_command_in_both_modes(frame) -> None:
    _set_mode(frame, False)
    normal = {cid: frame.commands.keybinding_for(cid) for cid in frame._command_to_menu_id_map()}
    _set_mode(frame, True)
    workbench = {cid: frame.commands.keybinding_for(cid) for cid in frame._command_to_menu_id_map()}
    _set_mode(frame, False)
    for cid in set(normal) & set(workbench):
        assert normal[cid] == workbench[cid], cid
    for mapping in (normal, workbench):
        chords = [chord.lower() for chord in mapping.values() if chord]
        assert len(chords) == len(set(chords))


def test_the_switch_says_one_sentence_each_way(frame, monkeypatch) -> None:
    said: list[str] = []
    monkeypatch.setattr(frame, "_announce", lambda message, **_kw: said.append(message))
    _set_mode(frame, False)
    frame.toggle_github_workbench_mode()
    frame.toggle_github_workbench_mode()
    assert said == [table.ANNOUNCE_ON, table.ANNOUNCE_OFF]


def test_switching_github_off_ends_the_mode(frame, monkeypatch) -> None:
    _set_mode(frame, True)
    real = frame._feature_enabled
    monkeypatch.setattr(
        frame, "_feature_enabled", lambda fid: False if fid == "core.github_remote" else real(fid)
    )
    frame._build_menu()
    assert frame._github_workbench_mode is False
    bar = frame.frame.GetMenuBar()
    assert bar.FindMenu("GitHub") == -1
    view = bar.GetMenu(bar.FindMenu("View"))
    assert all("Workbench" not in item.GetItemLabelText() for item in view.GetMenuItems())
    monkeypatch.setattr(frame, "_feature_enabled", real)
    frame._build_menu()


def test_the_adapter_has_no_view_logic_of_its_own() -> None:
    """The view rows are GitHubWorkbenchCommands', shared with QUILL Lite."""
    source = (_ROOT / "quill" / "ui" / "main_frame_github_menu.py").read_text(encoding="utf-8")
    strings = {
        node.value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    for view in ("attention", "my_work", "notifications", "runs", "releases", "issues"):
        assert view not in strings, view
    assert "GitHubWorkbenchCommands" in source


def test_the_menu_title_literal_is_the_tables() -> None:
    source = (_ROOT / "quill" / "ui" / "main_frame_github_menu.py").read_text(encoding="utf-8")
    assert f'menu_bar.Append(menu, _("{table.GITHUB_MENU_TITLE}"))' in source


# ---------------------------------------------------------------------------
# Menu rebuild lifetime (tracker #4716: R3, R4, R10, R11, R14, R15). Kept here
# because this module already owns the one real MainFrame the machine_global
# worker is allowed to build (tests/unit/test_parallel_grouping.py caps the
# number of serialized files).
# ---------------------------------------------------------------------------


@pytest.fixture
def editor(frame):
    return frame


def _fire(editor, item_id) -> None:
    event = wx.CommandEvent(wx.EVT_MENU.typeId, int(item_id))
    editor.frame.ProcessEvent(event)


def _row_ids(menu, found: dict[str, list[int]] | None = None) -> dict[str, list[int]]:
    found = {} if found is None else found
    for item in menu.GetMenuItems():
        sub = item.GetSubMenu()
        if sub is not None:
            _row_ids(sub, found)
        elif not item.IsSeparator():
            found.setdefault(item.GetItemLabelText().split("\t")[0], []).append(item.GetId())
    return found


def _all_rows(editor) -> dict[str, list[int]]:
    bar = editor.frame.GetMenuBar()
    rows: dict[str, list[int]] = {}
    for index in range(bar.GetMenuCount()):
        _row_ids(bar.GetMenu(index), rows)
    return rows


def test_a_rebuild_retains_its_ids_and_each_row_fires_once(editor) -> None:
    calls: list[str] = []
    editor.command_key_calls = calls
    with patch.object(editor, "open_command_key", lambda: calls.append("key")):
        editor._build_menu()
        editor._build_menu()
        editor._build_menu()
        live = {int(ref) for ref in editor._bar_menu_ids}
        assert int(editor._id_command_key) in live
        _fire(editor, editor._id_command_key)
    assert calls == ["key"]


def test_numbered_bookmark_rows_are_retained_for_the_current_bar_only(editor) -> None:
    editor._build_menu()
    editor._build_menu()
    second = {int(ref) for ref in editor._bar_menu_ids}
    rows = _all_rows(editor)
    bookmark_ids = rows["Set Bookmark 1"]
    assert bookmark_ids and all(i in second for i in bookmark_ids)
    # Only the current bar's references are held, each once.
    assert len(editor._bar_menu_ids) == len(second)


def test_a_bookmark_row_runs_its_handler_once_after_rebuilds(editor) -> None:
    seen: list[int] = []
    with patch.object(editor, "_set_numbered_bookmark", lambda n: seen.append(n)):
        editor._build_menu()
        editor._build_menu()
        item_id = _all_rows(editor)["Set Bookmark 3"][0]
        _fire(editor, item_id)
    assert seen == [3]


def test_import_convert_and_watch_folder_rows_do_not_share_ids(editor) -> None:
    editor._build_menu()
    assert int(editor._id_import_convert) != int(editor._id_import_convert_tools)
    for name in ("toggle", "settings", "status"):
        assert int(getattr(editor, f"_id_watch_folder_{name}")) != int(
            getattr(editor, f"_id_watch_folder_{name}_whisperer")
        )
    bar = editor.frame.GetMenuBar()
    seen: dict[int, int] = {}
    stack = [bar.GetMenu(i) for i in range(bar.GetMenuCount())]
    while stack:
        menu = stack.pop()
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                stack.append(item.GetSubMenu())
            elif not item.IsSeparator() and item.GetId() > 0:
                seen[item.GetId()] = seen.get(item.GetId(), 0) + 1
    shared = [
        i
        for i in (editor._id_import_convert, editor._id_import_convert_tools)
        if seen.get(int(i), 0) > 1
    ]
    assert not shared


def test_both_import_convert_rows_run_the_command(editor) -> None:
    calls: list[str] = []
    with patch.object(editor, "import_convert_document", lambda: calls.append("c")):
        editor._build_menu()
        _fire(editor, editor._id_import_convert)
        _fire(editor, editor._id_import_convert_tools)
    assert calls == ["c", "c"]


def test_a_failed_build_keeps_the_previous_bar(editor) -> None:
    editor._build_menu()
    before = editor.frame.GetMenuBar()
    with patch.object(editor, "_build_menu_body", side_effect=RuntimeError("boom")):
        with pytest.raises(RuntimeError):
            editor._build_menu()
    assert editor.frame.GetMenuBar() is before
    calls: list[str] = []
    with patch.object(editor, "open_command_key", lambda: calls.append("key")):
        _fire(editor, editor._id_command_key)
    assert calls == ["key"]


def test_the_engine_label_is_not_cached_after_a_transient_failure(editor) -> None:
    editor._invalidate_ai_engine_caches()
    good = SimpleNamespace(display_name="Hosted")
    with patch("quill.core.ai.quick_switch.active_target", side_effect=RuntimeError("busy")):
        assert editor.ai_engine_status_text() == ""
    assert editor._ai_engine_label_cache is None
    with patch("quill.core.ai.quick_switch.active_target", return_value=good):
        assert editor.ai_engine_status_text() == "Hosted"
    editor._invalidate_ai_engine_caches()


def test_a_failed_ai_menu_rebuild_is_reported_not_swallowed(editor) -> None:
    from quill.ui.main_frame_hosted_ai import QuillAiHost

    said: list[str] = []
    host = QuillAiHost(editor)
    with (
        patch.object(editor, "_build_menu", side_effect=RuntimeError("boom")),
        patch.object(editor, "_announce", lambda text, **_k: said.append(text)),
    ):
        host.rebuild_all_menus()
    assert said and "could not be updated" in said[0]


# ---------------------------------------------------------------------------
# GATE-WXID for the editor (the app shells are in test_wx_id_leaks.py, with the
# reasoning and the pool counter). Here because this module owns the one real
# MainFrame the machine_global worker builds. ``_build_menu`` runs on a keymap
# edit, a profile switch and a Quillin reload; the recent-file, snapshot and
# Window document rows are rebuilt on every open, close and tab switch.
# ---------------------------------------------------------------------------


def test_rebuilding_the_editor_bar_holds_no_more_ids(editor) -> None:
    from tests.unit.ui.test_wx_id_leaks import _steady

    assert _steady(editor._build_menu, rounds=5) == 0


def test_rebuilt_dynamic_rows_hold_no_more_ids(editor) -> None:
    from tests.unit.ui.test_wx_id_leaks import _steady

    def rebuild() -> None:
        editor._refresh_recent_menu()
        editor._refresh_sessions_menu()

    assert _steady(rebuild) == 0
