"""GATE-WXID for the editor: QUILL's bar and its rebuilt submenus hold no more IDs.

The companion of ``test_wx_id_leaks.py`` (which has the reasoning and the pool
counter) for the one window that is not an app shell. ``_build_menu`` runs on a
keymap edit, a profile switch and a Quillin reload; the recent-file, snapshot
and Window document rows are rebuilt on every open, close and tab switch.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from tests.unit.ui.test_wx_id_leaks import _steady
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

#: A real MainFrame: system-wide hotkeys and the screen-reader bridges.
pytestmark = pytest.mark.machine_global


@pytest.fixture(scope="module")
def editor(tmp_path_factory):
    app = shared_wx_app()
    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.main_frame import MainFrame

    data = str(tmp_path_factory.mktemp("wx-id-editor"))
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


def test_rebuilding_the_editor_bar_holds_no_more_ids(editor) -> None:
    assert _steady(editor._build_menu, rounds=5) == 0


def test_rebuilt_dynamic_rows_hold_no_more_ids(editor) -> None:
    def rebuild() -> None:
        editor._refresh_recent_menu()
        editor._refresh_sessions_menu()

    assert _steady(rebuild) == 0
