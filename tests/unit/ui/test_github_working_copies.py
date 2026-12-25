"""GitHub commands with temporary documents and delayed or cancelled prompts."""

from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.github.saved_items import GitHubSavedItems
from quill.ui import github_items_dialog_menus as menus
from quill.ui import github_workbench_my_github as mine
from quill.ui import github_workbench_reading as reading
from quill.ui import main_frame_github as gh
from quill.ui import main_frame_github_admin as admin
from quill.ui.github_workbench_inbox_rules import GitHubWorkbenchInboxRulesMixin
from quill.ui.github_workbench_project_admin import GitHubWorkbenchProjectAdminMixin
from quill.ui.github_workbench_pull_tools import GitHubWorkbenchPullToolsMixin


def test_reopening_patch_preserves_edits(tmp_path, monkeypatch):
    monkeypatch.setattr(reading, "documents_folder", lambda: tmp_path)
    ui = GitHubWorkbenchPullToolsMixin()
    paths = []
    ui._open_document = paths.append
    ui._say = Mock()

    def read():
        ui._patch_landed(
            "a/b", 2, NS(files=["x"], text="new", sentence="One."), lambda *_: "change.patch"
        )

    read()
    paths[0].write_text("edited")
    read()
    assert paths[0].read_text() == "edited"
    assert paths[1] != paths[0] and paths[1].read_text() == "new"
    monkeypatch.setattr(reading, "documents_folder", lambda: paths[0])
    read()
    assert len(paths) == 2 and "Could not" in ui._say.call_args.args[0]


@pytest.fixture
def frame(tmp_path, monkeypatch):
    monkeypatch.setattr(gh, "app_data_dir", lambda: tmp_path)
    ui = gh.GitHubRemoteMixin()
    ui._document_tabs = []
    ui._set_status = ui._announce = Mock()

    def find(path):
        return next((i for i, t in enumerate(ui._document_tabs) if t.document.path == path), -1)

    def open_file(path):
        if find(path) < 0:
            ui._document_tabs.append(NS(document=NS(path=path), buffer=path.read_text()))
        ui.active = find(path)

    ui._find_tab_index = find
    ui.open_file = open_file

    def fetch(sha):
        ui._on_file_fetched(
            NS(
                repository=NS(full_name="a/b"),
                ref="main",
                sha=sha,
                path="a.txt",
                content=b"site",
                html_url="",
            ),
            NS(line=0),
            None,
        )

    ui.fetch = fetch
    fetch("first")
    return ui


def test_reopen_finds_matching_tab_and_preserves_disk(frame):
    original = frame._document_tabs[0]
    original.document.path.write_text("edited")
    original.buffer = "unsaved"
    other = NS(document=NS(path=None), source_label="other")
    frame._document_tabs.append(other)
    frame.fetch("first")
    assert original.document.path.read_text() == "edited"
    assert original.buffer == "unsaved" and frame.active == 0
    assert other.source_label == "other"
    frame.fetch("second")
    assert frame.active == 2
    assert original.document.path.read_text() == "edited"


def test_cleanup_protects_active_directory(frame, tmp_path):
    stale = tmp_path / "github-temp" / "stale"
    stale.mkdir()
    assert frame.prune_orphaned_github_temp() == 1
    assert frame._document_tabs[0].document.path.exists()
    assert not stale.exists()


@pytest.mark.parametrize("same", [True, False])
def test_commit_preview_resolves_every_destination(same, tmp_path):
    ui = admin.GitHubAdminMixin()
    ui.frame = None
    ui._wx = MagicMock()
    ui._wx.FD_OPEN = 1
    ui._wx.FD_MULTIPLE = 2
    ui._wx.FD_FILE_MUST_EXIST = 4
    ui._wx.ID_OK = 1
    paths = [tmp_path / "one" / "a.txt", tmp_path / "two" / ("a.txt" if same else "b.txt")]
    ui._wx.FileDialog.return_value.__enter__.return_value.GetPaths.return_value = paths
    ui._show_modal_dialog = lambda *_: 1
    ui._gh_admin_ready = lambda *_: "placeholder"
    ui._gh_admin_prompt_repo = lambda *_: "a/b"
    ui._gh_admin_prompt_single = lambda *a: a[-1]
    ui._gh_admin_confirm = Mock(return_value=True)
    ui._gh_admin_run = Mock()
    ui._announce = ui._set_status = Mock()
    ui.github_commit_multiple_files()
    if same:
        ui._gh_admin_run.assert_not_called()
        ui._gh_admin_confirm.assert_not_called()
        ui._announce.assert_called_once()
    else:
        assert "to a.txt" in ui._gh_admin_confirm.call_args.args[0]
        ui._gh_admin_run.assert_called_once()


def test_favorite_toggle(tmp_path, monkeypatch):
    ui = menus.GitHubItemsMenusMixin()
    ui._saved = GitHubSavedItems.load(tmp_path / "items.json")
    ui._list = NS(GetFirstSelected=lambda: 0)
    ui._rows = [NS()]
    ui._view = "issues"
    ui._repo = "a/b"
    ui._announce = Mock()
    monkeypatch.setattr(menus, "model_url", lambda _: "https://example.org/item")
    monkeypatch.setattr(menus, "model_label", lambda _: "Item")
    ui._favorite_selected()
    assert len(ui._saved.favorites) == 1
    ui._favorite_selected()
    assert not GitHubSavedItems.load(ui._saved.path).favorites
    assert "removed" in ui._announce.call_args.args[0].lower()


@pytest.mark.parametrize("values", [[None], ["", None], ["", ""]])
def test_project_blank_and_cancel(values):
    ui = GitHubWorkbenchProjectAdminMixin()
    ui._project = lambda _: NS(key="p")
    ui._choose = lambda *_: 0
    ui._background = Mock()
    ui._ask_text = lambda *a, **k: ""
    ui._ask_text_or_none = Mock(side_effect=values)
    ui._do_project_status(None, None)
    assert ui._background.call_count == int(None not in values)


def test_options_cancel_preserves_repository(monkeypatch):
    ui = mine.GitHubWorkbenchMyGitHubMixin()
    ui._explore_client = Mock()
    ui._choose = lambda *_: 0
    ui._ask_text = lambda *a, **k: ""
    ui._ask_text_or_none = lambda *a, **k: None
    ui._say = ui.frame = Mock()
    save = Mock()
    monkeypatch.setattr(mine, "save", save)
    monkeypatch.setattr(mine, "load_prefs", lambda _: mine.MyGitHubPrefs(repository="a/b"))
    ui._do_my_github_options(None, None)
    save.assert_not_called()


@pytest.mark.parametrize("values", [[None], ["a/b", None]])
def test_rule_cancel_stops_before_confirmation(values):
    ui = GitHubWorkbenchInboxRulesMixin()
    ui._choose = lambda *_: 0
    ui._seed_note = lambda: None
    ui._loaded_notes = lambda: []
    ui._ask_text = lambda *a, **k: "a/b"
    ui._ask_text_or_none = Mock(side_effect=values)
    ui._confirm = Mock(return_value=False)
    ui._new_inbox_rule([])
    ui._confirm.assert_not_called()
