"""QUILL ships without GitHub, WordPress and Forms (owner decision, 2026-12-25).

They belong to Quill GitHub and QuillPress. In a public build -- no
``QUILL_DEV_BUILD`` -- QUILL must offer none of them by any door: no menu row,
no Command Palette row, no key, no command run by id, no tutorial track and no
bundled agent. The four features are ``released=False`` in the catalogue, and
this file is what stops one door being left open: the first pass found the
GitHub menu rows, the Help > Open GitHub Guide row and Sync Folder with GitHub
all built with no feature check at all.

Every assertion runs under **Full Quill**, the profile that turns everything
on, so a profile cannot be what is hiding a row.

Local Git is not GitHub and stays: Tools > Local Git, where the Developer
profile turns coding on.
"""

from __future__ import annotations

import json
import re

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from tests.unit.ui.test_menu_accelerators import _items  # noqa: E402

PULLED_FEATURES = frozenset({
    "core.github_remote",
    "core.wordpress",
    "core.forms",
    "core.forms_payments",
})
PULLED_PREFIXES = ("github.", "wordpress.", "forms.", "file.open_github", "file.github_")
PULLED_IDS = frozenset({"sync.sync_folder", "help.github_guide", "view.github_workbench_mode"})

#: The words a pulled-out row would carry. "Form" alone is not one of them:
#: Form Feed and File Format are the editor's own. Mastodon stays.
_WORDS = re.compile(r"github|wordpress|\bforms\b|\bnew form\b|\bform (field|outline|rules)\b", re.I)

#: Rows that say "GitHub" and are not the GitHub feature. Each needs a reason.
_ALLOWED_LABELS = (
    # The AI provider, chosen in Choose Your AI. Not a GitHub feature.
    "copilot",
    # A Markdown dialect in Format > Markdown Profile, not the service.
    "github-style",
    "github style",
    "github flavored",
)


def _rows(frame) -> list[str]:
    """Every menu row as its whole path, with the mnemonic marks taken out:
    "Git&Hub" has to read as GitHub or this file sees nothing."""
    return [where.replace("&", "") for where, _l, _e in _items(frame.frame.GetMenuBar())]


def _is_pulled(command) -> bool:
    return (
        command.feature_id in PULLED_FEATURES
        or command.id.startswith(PULLED_PREFIXES)
        or command.id in PULLED_IDS
    )


def _build(tmp_path_factory, profile_id: str):
    from unittest.mock import patch

    from quill.ui.main_frame import MainFrame

    data = tmp_path_factory.mktemp("public-build-data")
    (data / "features.json").write_text(
        json.dumps({"active_profile_id": profile_id}), encoding="utf-8"
    )
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", str(data))
        mp.delenv("QUILL_DEV_BUILD", raising=False)
        with patch.object(MainFrame, "check_for_updates", lambda self, **_kwargs: None):
            frame = MainFrame()
    assert frame.features.active_profile_id == profile_id
    return frame, str(data)


@pytest.fixture(scope="module")
def public_quill(tmp_path_factory):
    """QUILL as the public gets it, with every feature the profile can turn on."""
    app = shared_wx_app()
    from quill.core.features import PROFILE_FULL_QUILL
    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.main_frame import MainFrame

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(wx.Frame, "RegisterHotKey", lambda *_a: True, raising=False)
        mp.setattr(wx.Frame, "UnregisterHotKey", lambda *_a: True, raising=False)
        mp.setattr(MainFrame, "_ensure_tray_icon", lambda _self: None)
        frame, data = _build(tmp_path_factory, PROFILE_FULL_QUILL)
        try:
            yield frame
        finally:
            mp.setenv("QUILL_DATA_DIR", data)
            frame.frame.Destroy()
            set_transition_announcement_policy(None)
    del app


@pytest.fixture(autouse=True)
def _public_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)


def test_the_four_features_are_off_and_cannot_be_turned_on(public_quill) -> None:
    features = public_quill.features
    for feature_id in sorted(PULLED_FEATURES):
        assert features.is_enabled(feature_id) is False, feature_id
        assert features.is_withheld(feature_id) is True, feature_id
        assert features.enable_feature(feature_id) == [], feature_id
        assert public_quill._feature_enabled(feature_id) is False, feature_id


def test_no_menu_row_names_github_wordpress_or_forms(public_quill) -> None:
    bar = public_quill.frame.GetMenuBar()
    assert bar.FindMenu("GitHub") == -1
    rows = _rows(public_quill)
    assert len(rows) > 500, "not the real bar"
    found = [
        row
        for row in rows
        if _WORDS.search(row) and not any(allowed in row.lower() for allowed in _ALLOWED_LABELS)
    ]
    assert found == [], "pulled-out rows still in QUILL's menus: " + "; ".join(found)


def test_the_command_palette_and_go_to_anything_list_none(public_quill) -> None:
    """Both dialogs list ``commands.list(feature_manager)``."""
    listed = public_quill.commands.list(public_quill.features)
    assert len(listed) > 300, "the palette list is not the real one"
    by_id = [c.id for c in listed if _is_pulled(c)]
    assert by_id == [], f"pulled-out commands the palette still lists: {by_id}"
    by_title = [
        f"{c.id}: {c.title}"
        for c in listed
        if _WORDS.search(c.title) and not any(a in c.title.lower() for a in _ALLOWED_LABELS)
    ]
    assert by_title == [], f"palette rows that still name a pulled-out feature: {by_title}"


def test_a_pulled_out_command_cannot_be_run_by_id(public_quill) -> None:
    """A key, a Quillin and a macro all end at ``commands.run``."""
    registry = public_quill.commands
    pulled = [c for c in registry.list() if _is_pulled(c)]
    assert pulled, "nothing registered: the test would pass for the wrong reason"
    ran: list[str] = []
    said: list[str] = []
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(public_quill, "_announce", lambda text, *a, **k: said.append(text))
        for command in pulled:
            registry.replace(
                command.id,
                command.title,
                lambda cid=command.id: ran.append(cid),
                command.keybinding,
                command.feature_id,
            )
        try:
            for command in pulled:
                registry.run(command.id)
                assert registry.unavailable_reason(command.id), command.id
        finally:
            for command in pulled:
                registry.replace(
                    command.id,
                    command.title,
                    command.handler,
                    command.keybinding,
                    command.feature_id,
                )
    assert ran == []
    assert len(said) == len(pulled)
    assert set(said) == {"That command is not part of this version of QUILL."}


def test_no_key_reaches_a_pulled_out_command(public_quill) -> None:
    """The accelerator table is built from this map, and a menu id answers its
    key whether or not a row was appended."""
    mapping = public_quill._command_to_menu_id_map()
    assert len(mapping) > 300
    leaked = sorted(
        command_id
        for command_id in mapping
        if command_id.startswith(PULLED_PREFIXES) or command_id in PULLED_IDS
    )
    assert leaked == []


def test_the_keymap_editor_and_the_key_reference_offer_none(public_quill) -> None:
    from quill.core.guides import build_keyboard_shortcut_html

    editable = [command_id for _title, command_id in public_quill._keymap_editor_entries()]
    assert len(editable) > 300
    assert not [c for c in editable if c.startswith(PULLED_PREFIXES) or c in PULLED_IDS]
    page = build_keyboard_shortcut_html(public_quill.commands.list(), public_quill.features)
    assert "WordPress" not in page
    assert "GitHub Workbench" not in page
    # The QUILL key's own table, which the cheat sheet and the chord both read.
    for command in public_quill.commands.list():
        if _is_pulled(command):
            assert public_quill._chord_command_available(command.id) is False, command.id


def test_the_wordpress_key_layer_is_refused(public_quill) -> None:
    class Event:
        def ControlDown(self) -> bool:
            return True

        def AltDown(self) -> bool:
            return True

        def ShiftDown(self) -> bool:
            return True

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(public_quill, "_event_matches_grave_key", lambda _e: True)
        assert public_quill._wordpress_prefix_matches(Event()) is False


def test_the_tutorials_have_no_github_wordpress_or_forms_track(public_quill) -> None:
    from quill.core.quill_tutorials import CATALOGUE, catalogue_where, shipped_catalogue

    shown = catalogue_where(public_quill.features.is_enabled)
    for catalogue in (shown, shipped_catalogue()):
        tracks = [t.id for t in catalogue.tracks]
        assert not [t for t in tracks if re.search("github|wordpress|forms", t)], tracks
        for lesson in catalogue.tutorials:
            assert lesson.track in tracks
            commands = [step.command for step in lesson.steps if step.command]
            assert not [c for c in commands if c.startswith(PULLED_PREFIXES)], lesson.slug
    # Full Quill turns coding on, so the Coding track is the one gated track left.
    assert "coding" in [t.id for t in shown.tracks]
    assert len(shown.tutorials) < len(CATALOGUE.tutorials)


def test_the_tutorials_window_is_opened_with_the_gated_catalogue(public_quill) -> None:
    from quill.ui import quill_tutorials, tutorials_window

    opened = []
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            tutorials_window, "open_tutorials", lambda host, app, slug="": opened.append(app)
        )
        quill_tutorials.open_tutorials(public_quill)
    tracks = [t.id for t in opened[0].catalogue.tracks]
    assert tracks == ["first-hour", "writing", "reading", "voice", "ai", "living", "coding"]


def test_the_github_maintainer_agent_is_not_offered() -> None:
    from quill.core.ai.agent_catalog import load_catalog, load_full_catalog

    assert "github-maintainer" not in load_full_catalog().ids()
    assert "github-maintainer" not in load_catalog().ids()


def test_a_developer_build_still_has_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.ai.agent_catalog import load_catalog

    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    assert "github-maintainer" in load_catalog().ids()


def test_local_git_stays_under_tools_for_the_developer_profile(public_quill) -> None:
    from quill.core.github import workbench_menu as table

    rows = _rows(public_quill)
    local = [row for row in rows if row.startswith("Tools > Local Git")]
    # All twelve: the eleven of the Local Git table, and Who Changed This
    # Line?, which otherwise lives in GitHub's From This Line menu.
    assert len(local) == len(table.command_ids(table.LOCAL_GIT_ROWS)) + 1 == 12, local
    assert any("Who Changed This Line?" in row for row in local), local
    assert not [row for row in rows if "Git and GitHub" in row]
    listed = [c.id for c in public_quill.commands.list(public_quill.features)]
    assert len([c for c in listed if c.startswith("localgit.")]) == 12
    for command_id in (*table.command_ids(table.LOCAL_GIT_ROWS), "localgit.blame_at_cursor"):
        assert public_quill._command_withheld(command_id) is False
        assert command_id in public_quill._command_to_menu_id_map()


def test_local_git_is_absent_where_coding_is_off(tmp_path_factory) -> None:
    app = shared_wx_app()
    from quill.core.features import PROFILE_ESSENTIAL
    from quill.ui.dialog_contract import set_transition_announcement_policy

    frame, data = _build(tmp_path_factory, PROFILE_ESSENTIAL)
    try:
        assert frame.features.is_enabled("core.developer") is False
        rows = _rows(frame)
        assert not [row for row in rows if "Local Git" in row]
        assert not [row for row in rows if _WORDS.search(row) and "copilot" not in row.lower()]
    finally:
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("QUILL_DATA_DIR", data)
            frame.frame.Destroy()
        set_transition_announcement_policy(None)
        del app
