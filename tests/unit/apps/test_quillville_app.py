"""QuillVille's window, built for real over a fake computer and a fake network.

The frame is the real :class:`~quill.apps.quillville.QuillVilleFrame` with its
real mixins; what it reaches outside its own process -- the catalogue, the
releases listing, the registry, the running apps, installers and the browser --
comes from :class:`~quill.apps.quillville_model.QuillVilleServices`, which the
tests fill with stand-ins. Nothing is downloaded, installed, launched or
spoken: the task manager runs each job inline and hands its result back through
``wx.CallAfter`` (recorded by the house ``patch_call_after``), the questions
answer No unless a test says otherwise, and what would be spoken is recorded.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.wx_session import patch_call_after, shared_wx_app

wx = pytest.importorskip("wx")

from quill.apps import quillville as quillville_app  # noqa: E402
from quill.apps.quillville_model import QuillVilleServices  # noqa: E402
from quill.core.quillville.actions import ActionEnvironment  # noqa: E402
from quill.core.quillville.catalog import Catalogue, MergeResult, parse_catalogue  # noqa: E402
from quill.core.quillville.fetch import CatalogueCheck  # noqa: E402
from quill.core.quillville.local import LocalEnvironment, UninstallEntry  # noqa: E402
from quill.platform.windows.authenticode import VALID, SignatureCheck  # noqa: E402

_DIGEST = "a" * 64
_NOW = datetime(2026, 12, 9, 15, 0, tzinfo=UTC)


# -- the world ---------------------------------------------------------------------- #


def _app(key: str, name: str, prefix: str, **extra: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "key": key,
        "name": name,
        "summary": f"The {key} app.",
        "tasks": [f"use {key}"],
        "category": "Listen",
        "lit": True,
        "asset_prefix": prefix,
        "tag_key": key,
        "launcher_exe": f"{prefix.replace('-', '')}.exe",
        "portable_dir": prefix.replace("-", ""),
        "uninstall_display_name": name,
        "ipc_slot": key,
        "user_guide_url": f"https://community-access.github.io/quill/docs/{key}-userguide.html",
        "module": f"quill.apps.{key}",
    }
    row.update(extra)
    return row


# whats_new_from: the version each app's releases count as QuillVille news from.
# Studio has none, so none of its releases is news; Weather's 3.0.1 is older than
# its 3.1.0, and Radio's 3.0.4 older than its 3.1.0.
_ROWS = [
    _app(
        "radio",
        "Quill Radio",
        "Quill-Radio",
        order=10,
        whats_new_from="3.1.0",
        # The signed notes the catalogue carries (update_notes.py); the listing's
        # "Notes for quill-radio-v3.1.0" body is never shown.
        release_notes=[
            {
                "version": "3.1.0",
                "published_at": "2026-12-05T00:00:00Z",
                "channels": ["stable"],
                "notes": "Signed notes for Radio 3.1.0.",
            },
            {"version": "3.0.4", "channels": ["stable"], "notes": "Signed notes for 3.0.4."},
        ],
    ),
    _app("cast", "QUILL Cast", "QUILL-Cast", order=20, whats_new_from="1.1.0"),
    _app(
        "studio",
        "QUILL Studio",
        "QUILL-Studio",
        order=30,
        summary="Record and edit audio.",
        tasks=["record a podcast", "edit audio"],
    ),
    _app("weather", "Quill Weather", "Quill-Weather", order=40, whats_new_from="3.1.0"),
    # A house the signs have not lit: a development build (this world) lists it.
    _app(
        "lantern",
        "Quill Lantern",
        "Quill-Lantern",
        order=50,
        lit=False,
        missing_signs=["a download on a signed update feed"],
    ),
    _app(
        "future",
        "Quill Future",
        "Quill-Future",
        order=60,
        min_quillville="9.0.0",
        whats_new_from="1.0.0",
    ),
]


def _asset(name: str) -> dict[str, Any]:
    url = f"https://github.com/Community-Access/quill/releases/download/x/{name}"
    return {"name": name, "browser_download_url": url, "digest": f"sha256:{_DIGEST}"}


def _release(tag: str, asset: str, day: str) -> dict[str, Any]:
    return {
        "tag_name": tag,
        "published_at": f"2026-12-{day}T00:00:00Z",
        "body": f"Notes for {tag}",
        "prerelease": False,
        "assets": [_asset(asset)],
    }


_PAYLOAD: list[object] = [
    _release("quill-radio-v3.1.0", "Quill-Radio-Setup-Shared-3.1.0.exe", "05"),
    _release("quill-radio-v3.0.4", "Quill-Radio-Setup-Shared-3.0.4.exe", "01"),
    _release("quill-cast-v1.1.0", "QUILL-Cast-Setup-Shared-1.1.0.exe", "06"),
    _release("quill-studio-v2.0.0", "QUILL-Studio-Setup-Shared-2.0.0.exe", "03"),
    _release("quill-weather-v3.0.1", "Quill-Weather-Setup-Shared-3.0.1.exe", "02"),
    _release("quill-future-v1.0.0", "Quill-Future-Setup-Shared-1.0.0.exe", "04"),
]


class World:
    """A computer and a network, made of lists."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.catalogue: Catalogue = parse_catalogue({"schema": 1, "apps": _ROWS, "news": []})
        self.remote_only: frozenset[str] = frozenset({"lantern"})
        self.entries: list[UninstallEntry] = []
        self.files: set[Path] = set()
        self.dirs: set[Path] = set()
        self.running: dict[str, bool] = {}
        self.payload: list[object] | None = list(_PAYLOAD)
        self.check_status = "ok"
        self.checks = 0
        self.release_reads = 0
        self.spawned: list[list[str]] = []
        self.downloads: list[str] = []
        self.installed: list[Path] = []
        self.opened: list[str] = []
        self.installer_code: int | None = 0
        for key, name, version in (
            ("radio", "Quill Radio", "3.0.4"),
            ("cast", "QUILL Cast", "1.0.0"),
            ("weather", "Quill Weather", "3.0.1"),
        ):
            self.install(key, name, version)
        self.running["cast"] = True

    def install(self, key: str, name: str, version: str) -> None:
        folder = self.root / "Programs" / name
        row = next(row for row in _ROWS if row["key"] == key)
        launcher = folder / row["launcher_exe"]
        self.files.add(launcher)
        self.dirs.add(folder)
        self.entries.append(
            UninstallEntry(
                display_name=f"{name} {version}",
                install_location=str(folder),
                display_version=version,
                uninstall_string=f'"{folder / "unins000.exe"}"',
                hive="HKCU",
                view="64",
            )
        )

    def local_env(self) -> LocalEnvironment:
        return LocalEnvironment(
            uninstall_entries=lambda: list(self.entries),
            quillville_dir=self.root / "Programs" / "QuillVille",
            frozen=True,
            probe_slot=lambda slot: self.running.get(slot, False),
            is_file=lambda path: path in self.files,
            is_dir=lambda path: path in self.dirs,
        )

    def check(self) -> CatalogueCheck:
        self.checks += 1
        if self.check_status == "offline":
            return CatalogueCheck(
                "offline",
                message="Could not reach the app list. Showing the apps QuillVille already knows.",
            )
        if self.check_status == "invalid":
            return CatalogueCheck("invalid", message="The app list could not be checked.")
        return CatalogueCheck("ok")

    def load(self, _remote: Any) -> MergeResult:
        return MergeResult(self.catalogue, self.remote_only)

    def releases(self) -> list[object]:
        self.release_reads += 1
        if self.payload is None:
            raise OSError("no network")
        return list(self.payload)

    def action_env(self) -> ActionEnvironment:
        def download(url: str, dest: Path, _progress: Any, sha: str) -> None:
            assert sha == _DIGEST
            self.downloads.append(url.rsplit("/", 1)[-1])

        def run(path: Path, _how: object = None) -> int | None:
            self.installed.append(path)
            return self.installer_code

        def spawn(argv: Sequence[str], _cwd: Path | None) -> None:
            self.spawned.append(list(argv))

        return ActionEnvironment(
            download=download,
            run_installer=run,
            spawn=spawn,
            unlink=lambda _p: None,
            download_dir=self.root / "downloads",
            # Every fake installer is the family's, signed (no real file to ask Windows about).
            verify_signature=lambda _p: SignatureCheck(VALID, signer="Jeffrey Bishop"),
            publisher_for=lambda _key: "Jeffrey Bishop",
        )

    def services(self, data_dir: Path) -> QuillVilleServices:
        return QuillVilleServices(
            data_dir=data_dir,
            local_env=self.local_env,
            action_env=self.action_env(),
            check=self.check,
            load=self.load,
            releases=self.releases,
            prereleases_for=lambda _key: False,
            open_url=lambda url: self.opened.append(url) is None,
            dev_build=lambda: True,
            now=lambda: _NOW,
        )


class InlineTasks:
    """The task manager, run inline, its results handed back through ``wx.CallAfter``."""

    def __init__(self) -> None:
        self.names: list[str] = []

    def submit(
        self,
        name: str,
        func: Callable[..., Any],
        *,
        on_success: Callable[[str, Any], None] | None = None,
        on_failure: Callable[[str, BaseException], None] | None = None,
        **_kw: Any,
    ) -> None:
        from quill.stability.wx_dispatch import call_ui_safely

        self.names.append(name)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as exc:  # noqa: BLE001 - delivered, as the real one does
            if on_failure is not None:
                call_ui_safely(on_failure, name, exc)
            return
        if on_success is not None:
            call_ui_safely(on_success, name, result)

    def shutdown(self, *_a: Any, **_k: Any) -> None:
        pass


class _Later:
    def __init__(self, ms: int, fn: Callable[..., Any], *args: Any) -> None:
        self.ms, self.fn, self.args, self.stopped = ms, fn, args, False

    def Stop(self) -> None:  # noqa: N802 - wx's name
        self.stopped = True

    def fire(self) -> None:
        self.fn(*self.args)


class Harness:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.asked: list[tuple[str, str]] = []
        self.answers: list[int] = []
        self.later: list[_Later] = []
        self.modals: list[str] = []
        #: What each modal answers, in turn; Cancel once they run out.
        self.modal_answers: list[int] = []


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@pytest.fixture
def harness(monkeypatch: pytest.MonkeyPatch) -> Harness:
    import quill.ui.app_shell as app_shell
    from quill.platform.windows import launch_heal

    record = Harness()
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    monkeypatch.setattr(app_shell, "TaskManager", InlineTasks)
    monkeypatch.setattr(app_shell.AppShellFrame, "_ensure_tray_icon", lambda *_a, **_k: None)
    monkeypatch.setattr(wx.Frame, "RegisterHotKey", lambda *_a: True, raising=False)
    monkeypatch.setattr(wx.Frame, "UnregisterHotKey", lambda *_a: True, raising=False)
    monkeypatch.setattr(launch_heal, "heal_in_background", lambda *_a, **_k: None)

    def later(ms: int, fn: Callable[..., Any], *args: Any) -> _Later:
        item = _Later(ms, fn, *args)
        record.later.append(item)
        return item

    monkeypatch.setattr(wx, "CallLater", later)
    frame_cls = quillville_app.QuillVilleFrame
    monkeypatch.setattr(frame_cls, "_announce", lambda self, m, **_k: record.said.append(m))

    def ask(_self: Any, message: str, caption: str, style: Any = None, parent: Any = None) -> int:
        record.asked.append((caption, message))
        return record.answers.pop(0) if record.answers else wx.NO

    monkeypatch.setattr(frame_cls, "_show_message_box", ask)

    def modal(_self: Any, dialog: Any, label: str, **_k: Any) -> int:
        record.modals.append(label)
        return record.modal_answers.pop(0) if record.modal_answers else wx.ID_CANCEL

    monkeypatch.setattr(frame_cls, "_show_modal_dialog", modal)
    return record


@pytest.fixture
def make_frame(quill_data_dir: Path, harness: Harness, monkeypatch: pytest.MonkeyPatch):
    shared_wx_app()
    built: list[Any] = []

    def build(world: World, *, safe_mode: bool = False, inline: bool = True) -> Any:
        if inline:
            patch_call_after(monkeypatch)
        frame = quillville_app.QuillVilleFrame(
            safe_mode=safe_mode, services=world.services(quill_data_dir)
        )
        built.append(frame)
        return frame

    yield build
    from quill.ui.dialog_contract import set_transition_announcement_policy

    for frame in built:
        frame._shut_down()
        frame.frame.Destroy()
    set_transition_announcement_policy(None)


def _cells(frame: Any) -> list[tuple[str, ...]]:
    lst = frame._list
    return [
        tuple(lst.GetItemText(row, column) for column in range(4))
        for row in range(lst.GetItemCount())
    ]


def _select(frame: Any, key: str) -> Any:
    assert frame.select_app(key), f"{key} is not in the list"
    row = frame.selected_row()
    assert row.key == key
    return row


# -- the list -------------------------------------------------------------------------- #


def test_every_app_is_a_row_with_its_state_and_versions(make_frame, world) -> None:
    frame = make_frame(world)
    assert world.checks == 1 and world.release_reads == 1  # the start's background check
    assert _cells(frame) == [
        ("Quill Radio", "Update available", "3.0.4", "3.1.0"),
        ("QUILL Cast", "Running, update available", "1.0.0", "1.1.0"),
        ("QUILL Studio", "Not installed", "No", "2.0.0"),
        ("Quill Weather", "Installed", "3.0.1", "3.0.1"),
        # Offered or not, every app here at the first check is old news.
        ("Quill Lantern", "Not installed, not released", "No", "None published"),
        ("Quill Future", "Needs a newer QuillVille", "No", "1.0.0"),
    ]


def test_quillville_does_not_list_itself(make_frame, world) -> None:
    world.catalogue = parse_catalogue({
        "schema": 1,
        "apps": [*_ROWS, _app("quillville", "QuillVille", "Quill-QuillVille", order=1)],
    })
    frame = make_frame(world)
    assert "QuillVille" not in [cells[0] for cells in _cells(frame)]


def test_the_primary_button_is_named_for_what_the_app_needs(make_frame, world) -> None:
    frame = make_frame(world)
    expected = {
        "radio": "&Update",
        "cast": "O&pen",
        "studio": "&Install",
        "weather": "O&pen",
        "future": "Update &QuillVille",
    }
    for key, label in expected.items():
        _select(frame, key)
        assert frame._primary.GetLabel() == label, key
        assert frame._primary.IsEnabled()
    _select(frame, "lantern")  # nothing published, not installed: nothing to press
    assert not frame._primary.IsEnabled()


def test_the_description_says_the_status_and_the_summary(make_frame, world) -> None:
    frame = make_frame(world)
    _select(frame, "radio")
    text = frame._details.GetValue()
    assert "Update available: 3.0.4 to 3.1.0." in text
    assert "The radio app." in text


# -- the search ------------------------------------------------------------------------- #


def test_the_search_finds_selects_and_says_why_once(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.said.clear()
    frame._search.SetValue("record a podcast")
    frame._on_search_text(None)
    assert _cells(frame)[0][0] == "QUILL Studio"
    assert frame.selected_row().key == "studio"
    assert "Best match for what you typed: QUILL Studio: record a podcast." in (
        frame._details.GetValue()
    )
    assert harness.said == []  # nothing is said while typing
    timers = [item for item in harness.later if not item.stopped]
    assert timers, "the pause timer was not started"
    timers[-1].fire()
    assert harness.said == ["Best match: QUILL Studio: record a podcast."]
    timers[-1].fire()  # the same query is never said twice
    assert harness.said == ["Best match: QUILL Studio: record a podcast."]


def test_the_search_also_filters_by_name(make_frame, world, harness) -> None:
    frame = make_frame(world)
    frame._search.SetValue("weath")
    frame._on_search_text(None)
    assert [cells[0] for cells in _cells(frame)] == ["Quill Weather"]
    assert frame.selected_row().key == "weather"
    frame._search.SetValue("")
    frame._on_search_text(None)
    assert len(_cells(frame)) == 6


def test_the_view_filters(make_frame, world, harness) -> None:
    frame = make_frame(world)
    frame.set_filter("updates")
    assert [cells[0] for cells in _cells(frame)] == ["Quill Radio", "QUILL Cast"]
    assert harness.said[-1] == "Apps with an update: 2."
    frame.set_filter("not_installed")
    assert [cells[0] for cells in _cells(frame)] == [
        "QUILL Studio",
        "Quill Lantern",
        "Quill Future",
    ]
    frame.set_filter("installed")
    assert len(_cells(frame)) == 3


# -- the actions -------------------------------------------------------------------------- #


def test_enter_on_the_list_opens_the_app_with_its_launcher(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "weather")
    event = wx.ListEvent(wx.wxEVT_LIST_ITEM_ACTIVATED, frame._list.GetId())
    event.SetEventObject(frame._list)
    frame._list.GetEventHandler().ProcessEvent(event)
    folder = world.root / "Programs" / "Quill Weather"
    assert world.spawned == [[str(folder / "QuillWeather.exe")]]
    assert harness.said[-1] == "Opening Quill Weather."


def test_open_of_an_app_that_is_not_installed_says_so(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "studio")
    frame.cmd_open_app()
    assert world.spawned == []
    assert harness.said[-1] == "QUILL Studio is not installed. Install it first."


def test_install_downloads_checks_and_runs_the_installer(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "studio")
    frame.cmd_primary()
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert [path.name for path in world.installed] == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."
    assert frame._working == {}


def test_updating_an_open_app_asks_first_and_no_does_nothing(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.modal_answers = [wx.ID_OK]  # Update, after the notes
    _select(frame, "cast")
    frame.cmd_update_app()
    assert harness.asked == [("Update QUILL Cast", "QUILL Cast is open. Close it and update?")]
    assert world.downloads == []
    assert harness.said[-1] == "QUILL Cast was not updated."
    assert frame._working == {}


def test_yes_updates_the_open_app_with_its_close_confirmed(
    make_frame, world, harness, monkeypatch
) -> None:
    from quill.apps import quillville_actions
    from quill.core.quillville import actions

    seen: list[bool] = []
    real = actions.update_app

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append(bool(kwargs.get("confirmed_close")))
        return real(*args, **kwargs)

    monkeypatch.setattr(actions, "update_app", spy)
    assert quillville_actions  # the module imports update_app from actions at call time
    frame = make_frame(world)
    harness.answers = [wx.YES]
    harness.modal_answers = [wx.ID_OK]  # the notes are asked once, not again after Yes
    _select(frame, "cast")
    frame.cmd_update_app()
    assert harness.modals == ["Update QUILL Cast"]
    assert seen == [False, True]
    assert world.downloads == ["QUILL-Cast-Setup-Shared-1.1.0.exe"]
    assert harness.said[-1] == "QUILL Cast 1.1.0 is updated."


def test_uninstall_asks_by_name_and_cancel_does_nothing(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "radio")
    frame.cmd_uninstall_app()
    assert harness.asked == [
        ("Uninstall Quill Radio", "Uninstall Quill Radio? Your settings and documents are kept.")
    ]
    assert world.spawned == []
    assert frame._working == {}


def test_uninstall_yes_runs_only_the_registered_uninstaller(make_frame, world, harness) -> None:
    folder = world.root / "Programs" / "Quill Radio"
    folder.mkdir(parents=True)
    (folder / "unins000.exe").write_bytes(b"")
    frame = make_frame(world)
    harness.answers = [wx.YES]
    _select(frame, "radio")
    frame.cmd_uninstall_app()
    assert world.spawned == [[str((folder / "unins000.exe").resolve())]]
    assert harness.said[-1] == "The Quill Radio uninstaller is running. Follow its prompts."


def test_update_all_skips_the_open_app_and_says_one_summary(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.said.clear()
    frame.cmd_update_all()
    assert world.downloads == ["Quill-Radio-Setup-Shared-3.1.0.exe"]
    assert harness.said == ["Updated 1 app. QUILL Cast is open and is not updated yet."]


def test_a_failed_installer_is_said_and_the_row_is_not_left_working(
    make_frame, world, harness
) -> None:
    world.installer_code = 1
    frame = make_frame(world)
    harness.modal_answers = [wx.ID_OK]
    _select(frame, "radio")
    frame.cmd_update_app()
    assert harness.said[-1] == "Quill Radio 3.1.0 could not be updated: its setup could not start."
    assert frame._working == {}
    assert frame.selected_row().status.state.label == "Update available"


# -- the status bar, offline, safe mode ------------------------------------------------------ #


def _status(frame: Any) -> list[str]:
    """The installed, updates and last-checked readouts (the tray says the second)."""
    return [frame.installed_cell(), frame.updates_cell(), frame.last_checked_cell()]


def _status_cells(frame: Any) -> dict[str, str]:
    """The status bar's cells that have something to say: name to value."""
    row = frame._status_row
    out: dict[str, str] = {}
    for cell in row._cells:
        if row._buttons[cell.key].IsShown():
            out[cell.name] = cell.text()
    return out


def test_the_status_bar_counts_and_says_when_it_checked(make_frame, world) -> None:
    frame = make_frame(world)
    _select(frame, "weather")
    cells = _status_cells(frame)
    assert list(cells) == ["App", "Updates", "Installed", "Notifications", "Catalogue"]
    assert cells["App"] == "Quill Weather 3.0.1, up to date"
    assert cells["Updates"] == "2 ready"
    assert cells["Installed"] == "3 apps"
    assert cells["Notifications"] == "none new"
    assert cells["Catalogue"].startswith("checked ")
    assert frame._settings.last_checked == _NOW.isoformat(timespec="seconds")
    # The native bar mirrors the cells in its second field, for the reader's own key.
    native = frame.frame.GetStatusBar()
    assert native.GetFieldsCount() == 2
    assert "Updates, 2 ready" in native.GetStatusText(1)


def test_the_app_cell_follows_the_selection_and_says_the_state(make_frame, world) -> None:
    frame = make_frame(world)
    _select(frame, "radio")
    frame._refresh_status_cells()
    assert _status_cells(frame)["App"] == "Quill Radio 3.0.4, update 3.1.0 available"
    _select(frame, "studio")
    frame._refresh_status_cells()
    assert _status_cells(frame)["App"] == "QUILL Studio, not installed"
    assert frame._status_row._buttons["app"].GetName() == "App, QUILL Studio, not installed"


def test_the_download_cell_shows_progress_only_while_working(make_frame, world) -> None:
    frame = make_frame(world)
    row = _select(frame, "studio")
    assert "Download" not in _status_cells(frame)
    frame._working["studio"] = "installing"
    frame._refresh_status_cells()
    assert _status_cells(frame)["Download"] == "Installing QUILL Studio"
    report = frame._progress(row, "installing")
    report(45, 100)  # from the worker: through wx.CallAfter (inline here)
    assert _status_cells(frame)["Download"] == "Installing QUILL Studio: 45%"
    frame._working.pop("studio")
    frame._refresh_status_cells()
    assert "Download" not in _status_cells(frame)


def test_read_status_bar_says_every_cell_once(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _select(frame, "weather")
    harness.said.clear()
    frame.cmd_read_status_bar()
    assert len(harness.said) == 1
    said = harness.said[0]
    assert said.startswith("App, Quill Weather 3.0.1, up to date. Updates, 2 ready. ")
    assert "Installed, 3 apps." in said and "Notifications, none new." in said


def test_refreshing_the_status_bar_says_nothing(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.said.clear()
    _select(frame, "radio")
    frame._refresh_status_cells()
    frame._populate_list()
    assert harness.said == []  # GATE-13: a cell changing is never announced


def test_the_status_bar_hides_and_shows_and_is_remembered(
    make_frame, world, harness, quill_data_dir
) -> None:
    from quill.core.quillville.settings import load_settings

    frame = make_frame(world)
    assert frame._status_row.panel.IsShown()
    frame.cmd_toggle_status_bar()
    assert not frame._status_row.panel.IsShown()
    assert not frame.frame.GetStatusBar().IsShown()
    assert load_settings(quill_data_dir).show_status_bar is False
    assert harness.said[-1] == "Status bar hidden."
    assert not frame.frame.GetMenuBar().IsChecked(int(frame._status_bar_item_id))
    frame.cmd_toggle_status_bar()
    assert frame._status_row.panel.IsShown()
    assert load_settings(quill_data_dir).show_status_bar is True
    assert frame.frame.GetMenuBar().IsChecked(int(frame._status_bar_item_id))


def test_f6_goes_into_the_status_bar_and_back(make_frame, world, monkeypatch) -> None:
    frame = make_frame(world)
    entered: list[Any] = []
    monkeypatch.setattr(frame._status_row, "enter", lambda back: entered.append(back) or True)
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_F6)
    frame._on_char_hook(event)
    assert len(entered) == 1
    left: list[bool] = []
    monkeypatch.setattr(frame._status_row, "has_focus", lambda: True)
    monkeypatch.setattr(frame._status_row, "leave", lambda: left.append(True))
    frame._on_char_hook(event)
    assert left == [True] and len(entered) == 1


# -- where focus lands ---------------------------------------------------------------------- #


def _focus_calls(frame: Any, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    landed: list[str] = []
    for name in ("_list", "_search", "_releases_list", "_news_list"):
        control = getattr(frame, name)
        monkeypatch.setattr(control, "SetFocus", lambda n=name: landed.append(n))
    return landed


def test_opening_the_window_puts_focus_on_the_app_list_after_it_is_active(
    make_frame, world, monkeypatch
) -> None:
    frame = make_frame(world)
    landed = _focus_calls(frame, monkeypatch)
    frame._notebook.SetSelection(2)
    queued = patch_call_after(monkeypatch, lambda *_a, **_k: None)
    frame._settle_focus()
    # Deferred: a focus set while Windows is still activating the window is lost.
    assert landed == [] and [call[0] for call in queued.calls] == [frame._focus_initial_control]
    queued.calls[0][0]()
    assert landed == ["_list"] and frame._notebook.GetSelection() == 0


def test_the_first_activation_settles_focus_and_a_later_one_keeps_your_place(
    make_frame, world, monkeypatch
) -> None:
    frame = make_frame(world)
    landed = _focus_calls(frame, monkeypatch)
    frame._focus_settled = False
    frame._on_view_activate(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert landed == ["_list"]
    # Back to the window with focus still inside it: left where it was.
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: frame._search))
    frame._on_view_activate(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert landed == ["_list"]
    # Activated, on screen, with focus nowhere inside (a dialog closed over
    # nothing): the list.
    monkeypatch.setattr(frame.frame, "IsShown", lambda: True)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    frame._on_view_activate(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert landed == ["_list", "_list"]


def test_launch_brings_the_window_forward_then_focuses_the_app_list(
    monkeypatch, quill_data_dir
) -> None:
    """main(): shown and put in front as a tray restore is, focus on the list after.

    Raise alone is refused while the launcher still holds the foreground, and
    the window then opened behind it with focus nowhere (Jeff, 2026-12-23).
    """
    import sys
    from types import SimpleNamespace

    restored: list[tuple[Any, Any]] = []

    class FakeFrame:
        def __init__(self, *, safe_mode: bool = False) -> None:
            self.frame = SimpleNamespace(Hide=lambda: None)
            self._tray_available = False

        def _focus_initial_control(self) -> None:
            pass

        def maybe_show_welcome(self) -> bool:
            return False

    monkeypatch.setattr("quill.core.net.configure_ssl_trust", lambda: None)
    monkeypatch.setattr("quill.core.data_location.apply_pending_at_launch", lambda: None)
    monkeypatch.setattr("quill.core.ipc.try_claim_primary_instance", lambda **_k: True)
    monkeypatch.setattr("quill.core.ipc.release_primary_instance", lambda **_k: None)
    monkeypatch.setattr(
        "quill.stability.logging_config.configure_logging",
        lambda *_a, **_k: SimpleNamespace(stop=lambda: None),
    )
    monkeypatch.setattr("quill.platform.windows.dpi_awareness.enable_dpi_awareness", lambda: None)
    monkeypatch.setattr(quillville_app.wx, "App", lambda: SimpleNamespace(MainLoop=lambda: None))
    monkeypatch.setattr(quillville_app, "QuillVilleFrame", FakeFrame)
    monkeypatch.setattr(
        "quill.ui.tray_restore.restore_window",
        lambda frame, focus=None: restored.append((frame, focus)),
    )
    queued = patch_call_after(monkeypatch, lambda *_a, **_k: None)
    monkeypatch.setattr(sys, "argv", ["quillville"])
    assert quillville_app.main() == 0
    assert len(restored) == 1
    window, focus = restored[0]
    assert focus is not None and focus.__func__ is FakeFrame._focus_initial_control
    # The welcome comes after, over the list it leads to.
    assert [call[0].__name__ for call in queued.calls] == ["maybe_show_welcome"]


def test_coming_back_from_the_tray_puts_focus_on_the_app_list(
    make_frame, world, monkeypatch, harness
) -> None:
    import quill.ui.tray_restore as tray_restore

    frame = make_frame(world)
    landed = _focus_calls(frame, monkeypatch)
    monkeypatch.setattr(tray_restore.sys, "platform", "test")  # no foreground helper
    harness.said.clear()
    frame._restore_from_tray()
    assert landed and set(landed) == {"_list"}
    assert harness.said == []  # the reader says where focus went (GATE-13)


def test_offline_says_it_could_not_check_and_guesses_nothing(make_frame, world) -> None:
    world.check_status = "offline"
    world.payload = None
    frame = make_frame(world)
    installed, updates, checked = _status(frame)
    assert installed == "3 apps installed"
    assert updates == "Updates: could not check"
    assert checked == "Could not reach the app list. Showing the apps QuillVille already knows."
    assert _cells(frame)[0] == ("Quill Radio", "Installed", "3.0.4", "Not checked")
    assert "Could not check for updates." in (_select(frame, "radio").status.status)
    assert frame._settings.last_checked == ""


def test_a_refused_catalogue_says_the_list_could_not_be_checked(make_frame, world) -> None:
    world.check_status = "invalid"
    frame = make_frame(world)
    assert _status(frame)[2] == "The app list could not be checked."


def test_refresh_says_one_sentence(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.said.clear()
    frame.cmd_refresh()
    assert harness.said == [
        "The app list is up to date. 2 updates are ready: Quill Radio and QUILL Cast."
    ]


def test_safe_mode_goes_online_for_nothing(make_frame, world, harness) -> None:
    frame = make_frame(world, safe_mode=True)
    assert world.checks == 0 and world.release_reads == 0
    frame.cmd_refresh()
    assert world.checks == 0
    assert harness.said[-1].startswith("Safe Mode: QuillVille does not go online")
    _select(frame, "studio")
    frame.cmd_install_app()
    assert world.downloads == []
    assert harness.said[-1] == "Safe Mode: QuillVille does not download apps."


def test_the_check_waits_for_its_interval_and_its_setting(make_frame, world, monkeypatch) -> None:
    import datetime as datetime_module

    class SchedulerClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return _NOW.astimezone(tz)

    # Refresh writes the service clock; the shared interval gate reads the
    # wall clock. Align them for this test so its fixed timestamp never ages.
    with monkeypatch.context() as clock_patch:
        clock_patch.setattr(datetime_module, "datetime", SchedulerClock)
        frame = make_frame(world)
        assert world.checks == 1
        assert frame._background_check() is False  # just checked: not due
        frame._settings.last_checked = "2026-01-01T00:00:00+00:00"
        frame._settings.check_automatically = False
        assert frame._background_check() is False
        frame._settings.check_automatically = True
        assert frame._background_check() is True
        assert world.checks == 2


# -- background results and the New marker ----------------------------------------------------- #


def test_a_background_result_lands_through_call_after(
    make_frame, world, harness, monkeypatch
) -> None:
    held: list[tuple[Any, tuple[Any, ...]]] = []
    capture = patch_call_after(monkeypatch, lambda fn, *a, **_k: held.append((fn, a)))
    frame = make_frame(world, inline=False)
    assert world.checks == 0  # the start's check is itself a CallAfter
    startup = list(held)
    held.clear()
    for fn, args in startup:
        fn(*args)
    assert world.checks == 1
    assert _status(frame)[1] == "Updates: could not check"  # not until the UI thread runs it
    assert len(held) == 1 and len(capture) >= 2
    fn, args = held.pop()
    fn(*args)
    assert _status(frame)[1] == "2 updates ready"


def test_new_is_shown_until_the_app_has_been_seen(make_frame, world, quill_data_dir) -> None:
    """An app offered after the first check is New until its row is selected once."""
    from quill.core.quillville.settings import load_settings

    frame = make_frame(world)
    _light_a_new_app(world, frame)
    frame.cmd_refresh()
    _select(frame, "beacon")
    assert frame.selected_row().status_cell == "New, not installed"
    frame._on_app_selected(_Skippable())  # the person arrowed to it
    assert "beacon" in load_settings(quill_data_dir).seen_app_keys
    frame._rebuild()
    assert frame.selected_row().status_cell == "Not installed"


def _light_a_new_app(world: World, frame: Any, *rows: dict[str, Any]) -> None:
    """The catalogue lights an app (or *rows*) with a published release."""
    added = list(rows) or [
        _app("beacon", "Quill Beacon", "Quill-Beacon", order=70, summary="Save exact places.")
    ]
    world.catalogue = parse_catalogue({"schema": 1, "apps": [*_ROWS, *added], "news": []})
    for row in added:
        prefix = row["asset_prefix"]
        world.payload = [
            *(world.payload or []),
            _release(f"quill-{row['key']}-v1.0.0", f"{prefix}-Setup-Shared-1.0.0.exe", "08"),
        ]


class _Skippable:
    def Skip(self, *_a: Any) -> None:  # noqa: N802 - wx's name
        pass


def test_a_new_update_is_announced_once_from_the_background(make_frame, world, harness) -> None:
    frame = make_frame(world)
    assert harness.said.count("2 updates are ready: Quill Radio and QUILL Cast.") == 1
    frame._settings.last_checked = "2026-01-01T00:00:00+00:00"
    frame._background_check()
    assert harness.said.count("2 updates are ready: Quill Radio and QUILL Cast.") == 1


def test_install_automatically_updates_only_apps_that_are_closed(
    make_frame, world, harness, quill_data_dir
) -> None:
    from quill.core.quillville.settings import QuillVilleSettings, save_settings

    save_settings(quill_data_dir, QuillVilleSettings(install_automatically=True))
    make_frame(world)
    assert world.downloads == ["Quill-Radio-Setup-Shared-3.1.0.exe"]
    assert harness.said[-1] == "Updated 1 app."


# -- What's New, News, tools ------------------------------------------------------------------ #


def test_the_whats_new_page_lists_the_family_newest_first(make_frame, world) -> None:
    frame = make_frame(world)
    lst = frame._releases_list
    shown = [
        (lst.GetItemText(row, 0), lst.GetItemText(row, 1)) for row in range(lst.GetItemCount())
    ]
    assert shown == [("QUILL Cast", "1.1.0"), ("Quill Radio", "3.1.0"), ("Quill Future", "1.0.0")]
    assert frame._release_notes.GetValue().startswith("QUILL Cast 1.1.0, published 2026-12-06.")


def test_whats_new_lists_only_tagged_releases_from_their_first_version(make_frame, world) -> None:
    frame = make_frame(world)
    lst = frame._releases_list
    shown = {
        (lst.GetItemText(row, 0), lst.GetItemText(row, 1)) for row in range(lst.GetItemCount())
    }
    # Older than the version QuillVille first offered: never news.
    assert ("Quill Radio", "3.0.4") not in shown
    assert ("Quill Weather", "3.0.1") not in shown
    # An app with no whats_new_from has no news at all.
    assert not any(name == "QUILL Studio" for name, _v in shown)


def test_a_release_is_news_from_its_apps_first_version_on() -> None:
    from quill.apps.quillville_model import is_whats_new
    from quill.core.quillville.catalog import AppEntry

    def app(floor: str) -> AppEntry:
        return AppEntry(
            "weather", "Quill Weather", "", "Quill-Weather", "W.exe", "W", "W", whats_new_from=floor
        )

    assert is_whats_new(app("3.2.0"), "3.2.0")
    assert is_whats_new(app("3.2.0"), "3.2.0+1")  # a build of it
    assert is_whats_new(app("3.2.0"), "3.2.0-beta.1")  # its Beta, on Beta
    assert is_whats_new(app("3.2.0"), "3.10.0")
    assert not is_whats_new(app("3.2.0"), "3.1.1")
    assert not is_whats_new(app("3.2.0"), "3.0.3")
    assert not is_whats_new(app(""), "9.9.9")  # untagged: never news
    assert not is_whats_new(app("3.2.0"), "not a version")


def test_the_pages_are_apps_whats_new_and_notifications(make_frame, world) -> None:
    frame = make_frame(world)
    book = frame._notebook
    assert [book.GetPageText(i) for i in range(book.GetPageCount())] == [
        "Apps",
        "What's New",
        "Notifications",
    ]


def test_update_notes_show_only_newer_versions_in_signed_words(make_frame, world, harness) -> None:
    frame = make_frame(world)
    shown: list[tuple[str, str, str]] = []
    frame.show_text_report = lambda title, intro, text, **_k: shown.append((title, intro, text))
    _select(frame, "radio")
    frame.cmd_app_update_notes()
    title, intro, text = shown[0]
    assert title == "Update Notes for Quill Radio"
    assert intro.startswith("Quill Radio 3.0.4 is on this computer.")
    assert text == "Version 3.1.0, released 5 December 2026\n\nSigned notes for Radio 3.1.0."
    assert "Notes for quill-radio" not in text  # the open listing's body is never shown


def test_a_version_without_signed_notes_says_so(make_frame, world, harness) -> None:
    frame = make_frame(world)
    shown: list[str] = []
    frame.show_text_report = lambda _title, _intro, text, **_k: shown.append(text)
    _select(frame, "cast")
    frame.cmd_app_update_notes()
    assert shown == [
        "Version 1.1.0, released 6 December 2026\n\nNo notes were published for this version."
    ]


def test_update_notes_with_nothing_newer_says_so_and_opens_nothing(
    make_frame, world, harness
) -> None:
    frame = make_frame(world)
    shown: list[str] = []
    frame.show_text_report = lambda *_a, **_k: shown.append("shown")
    _select(frame, "weather")
    harness.said.clear()
    frame.cmd_app_update_notes()
    assert shown == []
    assert harness.said == ["Nothing is newer than Quill Weather 3.0.1."]


def test_the_apps_page_shows_the_selected_apps_update_notes(make_frame, world) -> None:
    frame = make_frame(world)
    assert frame._update_notes.GetName() == "Update notes"
    assert frame._update_notes.GetHelpText()
    _select(frame, "radio")
    assert frame._update_notes.GetValue().startswith("Version 3.1.0, released 5 December 2026")
    _select(frame, "weather")
    assert frame._update_notes.GetValue() == (
        "Quill Weather 3.0.1 is up to date: nothing newer is published."
    )


def test_the_update_notes_box_of_an_app_not_installed_points_to_release_notes(
    make_frame, world
) -> None:
    """Not "no update is waiting" beside a Release Notes that lists versions (2026-12-23)."""
    frame = make_frame(world)
    _select(frame, "studio")
    assert frame._update_notes.GetValue() == (
        "QUILL Studio is not on this computer, so there is no update to show here. "
        "Release Notes lists what every version changed, newest first."
    )
    _select(frame, "lantern")
    assert frame._update_notes.GetValue() == (
        "Quill Lantern is not on this computer, and no release of it is published yet."
    )


def test_the_release_notes_button_opens_the_update_notes_window(make_frame, world, harness) -> None:
    frame = make_frame(world)
    shown: list[str] = []
    frame.show_text_report = lambda title, *_a, **_k: shown.append(title)
    button = frame._notes_button
    assert button.GetLabel() == "&Release Notes"
    assert button.GetHelpText()
    _select(frame, "studio")  # not installed: still enabled, it lists every version
    assert button.IsEnabled()
    button.ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
    _select(frame, "radio")
    button.ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
    assert shown == ["Update Notes for QUILL Studio", "Update Notes for Quill Radio"]


def test_f1_on_the_app_list_reads_the_selected_rows_columns(make_frame, world) -> None:
    from quill.ui import app_context_help

    frame = make_frame(world)
    _select(frame, "radio")
    said = app_context_help.selection_help_of(frame._list)
    assert said.startswith("The selected app: Quill Radio. Status: ")
    assert "Installed, the version on this computer: 3.0.4." in said
    assert "Available, the newest version published on its release channel: 3.1.0." in said
    assert said.endswith("Enter opens Quill Radio.")
    _select(frame, "studio")
    assert app_context_help.selection_help_of(frame._list).endswith(
        "Enter does not open QUILL Studio, because it is not installed; the Install button gets it."
    )
    assert frame._notebook.GetHelpText()


def test_update_asks_first_with_the_notes_and_cancel_downloads_nothing(
    make_frame, world, harness
) -> None:
    frame = make_frame(world)
    asked: list[dict[str, Any]] = []
    real = frame.show_text_report

    def spy(title: str, intro: str, text: str, **kwargs: Any) -> bool:
        asked.append({"title": title, "intro": intro, "text": text, **kwargs})
        return bool(real(title, intro, text, **kwargs))

    frame.show_text_report = spy
    _select(frame, "radio")
    frame.cmd_update_app()
    assert harness.modals == ["Update Quill Radio"]
    assert asked[0]["confirm_label"] == "&Update"
    assert asked[0]["intro"].startswith("Update Quill Radio from 3.0.4 to 3.1.0?")
    assert "Signed notes for Radio 3.1.0." in asked[0]["text"]
    assert world.downloads == []
    assert harness.said[-1] == "Quill Radio was not updated."


def test_update_after_the_notes_downloads_and_installs(make_frame, world, harness) -> None:
    frame = make_frame(world)
    harness.modal_answers = [wx.ID_OK]
    _select(frame, "radio")
    frame.cmd_update_app()
    assert world.downloads == ["Quill-Radio-Setup-Shared-3.1.0.exe"]
    assert harness.said[-1] == "Quill Radio 3.1.0 is updated."


def test_the_update_question_is_update_and_cancel_with_focus_in_the_notes() -> None:
    from quill.apps.quillville_tools import TextReportDialog
    from quill.ui.app_context_help import ensure_help_provider

    shared_wx_app()
    ensure_help_provider(wx)
    frame = wx.Frame(None)
    try:
        dialog = TextReportDialog(
            frame,
            title="Update Quill Radio",
            intro="Update Quill Radio from 3.0.4 to 3.1.0?",
            text="Version 3.1.0, released 5 December 2026\n\nNotes.",
            box_name="Update notes",
            copy=lambda _t: None,
            box_help="What changed.",
            confirm_label="&Update",
        )
        try:
            update = dialog.FindWindowById(wx.ID_OK)
            cancel = dialog.FindWindowById(wx.ID_CANCEL)
            assert update.GetLabel() == "&Update" and update.GetHelpText()
            assert cancel.GetLabel() == "Cancel"  # no access key on Cancel (GATE-14)
            assert dialog.box.GetHelpText() == "What changed."
            assert dialog.box.GetName() == "Update notes"
        finally:
            dialog.Destroy()
    finally:
        frame.Destroy()


def test_the_user_guide_opens_in_the_browser(make_frame, world) -> None:
    frame = make_frame(world)
    _select(frame, "radio")
    frame.cmd_app_user_guide()
    assert world.opened == ["https://community-access.github.io/quill/docs/radio-userguide.html"]


def test_check_the_family_is_a_report_through_the_modal_path(make_frame, world, harness) -> None:
    frame = make_frame(world)
    assert "Quill Radio" in frame.family_report()
    frame.cmd_check_family()
    assert harness.modals == ["Check the Family"]


def test_restore_cancel_writes_nothing(make_frame, world, harness, tmp_path) -> None:
    from quill.core.quillville.backup import BackupSource, backup_family_settings

    folder = tmp_path / "radio-data"
    folder.mkdir()
    settings = folder / "radio_favorites.json"
    settings.write_text('{"kept": 1}', encoding="utf-8")
    sources = [BackupSource("radio", "Quill Radio", folder, ("radio_favorites.json",))]
    archive = tmp_path / "family.zip"
    assert backup_family_settings(archive, stamped="2026-12-09", sources=sources).ok
    settings.write_text('{"kept": 2}', encoding="utf-8")
    frame = make_frame(world)
    frame._services.backup_sources = sources
    frame._choose_file = lambda *_a, **_k: archive
    frame.cmd_restore()
    assert harness.asked and harness.asked[-1][0] == "Restore Family Settings"
    assert "Quill Radio" in harness.asked[-1][1]
    assert settings.read_text(encoding="utf-8") == '{"kept": 2}'


# -- the menus ------------------------------------------------------------------------------- #


def _walk(menu: Any, path: str, out: list[tuple[str, str, bool]]) -> None:
    for item in menu.GetMenuItems():
        if item.IsSeparator():
            continue
        if item.GetSubMenu() is not None:
            _walk(item.GetSubMenu(), path, out)
            continue
        out.append((path, item.GetItemLabel(), item.IsEnabled()))


def test_every_menu_row_has_a_key_and_its_own_letter(make_frame, world) -> None:
    import re

    frame = make_frame(world)
    bar = frame.frame.GetMenuBar()
    titles = [bar.GetMenuLabel(i) for i in range(bar.GetMenuCount())]
    assert titles == ["&File", "&View", "&Apps", "&Tools", "&Options", "&Help"]
    rows: list[tuple[str, str, bool]] = []
    for index in range(bar.GetMenuCount()):
        _walk(bar.GetMenu(index), titles[index], rows)
    keyless = [
        label
        for _p, label, enabled in rows
        if enabled and "\t" not in label and not re.search(r"\(Alt\+[^()]*\)\s*$", label)
    ]
    assert keyless == []
    for title in titles:
        letters = [
            re.search(r"(?<!&)&([^&\s])", label.split("\t")[0])
            for path, label, _e in rows
            if path == title
        ]
        assert all(letters), title
        found = [match.group(1).lower() for match in letters if match]
        assert len(found) == len(set(found)), f"{title} shares a letter: {found}"
    plain = {label.split("\t")[0].replace("&", "") for _p, label, _e in rows}
    for wanted in (
        "Open",
        "Install",
        "Update",
        "Update All",
        "Repair",
        "Uninstall...",
        "Update Notes for This App...",
        "User Guide for This App",
        "Refresh",
        "Apps Page",
        "What's New Page",
        "Notifications Page",
        "Status Bar",
        "Read Status Bar",
        "Find the Right App",
        "Back Up Family Settings...",
        "Restore Family Settings...",
        "Check the Family...",
        "Open the Data Folder",
        "Check for Updates Automatically",
        "Install Updates Automatically",
        "Start QuillVille with Windows",
        "QuillVille User Guide",
        "Check for Updates...",
        "Get Help from Support...",
        "About QuillVille",
    ):
        assert wanted in plain, wanted
    keys = {
        label.split("\t")[0].replace("&", ""): label.split("\t")[1]
        for _p, label, _e in rows
        if "\t" in label
    }
    assert keys["Refresh"] == "F5"
    assert keys["Open"] == "Ctrl+O"
    assert keys["Find the Right App"] == "Ctrl+F"
    assert keys["Update All"] == "Ctrl+Shift+U"
    assert keys["Notifications Page"] == "Alt+3"
    # The family's status bar keys: QUILL's and QUILL Lite's, and QUILL Player's.
    assert keys["Status Bar"] == "Alt+Shift+B"
    assert keys["Read Status Bar"] == "Shift+F6"


def test_the_context_menu_enables_what_the_app_can_take(make_frame, world) -> None:
    from quill.apps.quillville_menus import build_context_menu

    frame = make_frame(world)
    row = _select(frame, "studio")
    menu = build_context_menu(frame, row)
    try:
        enabled = {
            item.GetItemLabel().split("\t")[0].replace("&", ""): item.IsEnabled()
            for item in menu.GetMenuItems()
            if not item.IsSeparator()
        }
    finally:
        menu.Destroy()
    assert enabled["Install"] and not enabled["Open"] and not enabled["Uninstall..."]
    assert enabled["Update All"]


def test_the_startup_entry_starts_in_the_tray() -> None:
    from quill.platform.windows import quillville_startup

    command = quillville_startup.launch_command()
    assert command.endswith("--tray")
    assert "quillville" in command.lower()


# -- the signs ---------------------------------------------------------------------------- #


def test_a_dark_house_lists_its_missing_signs_in_a_development_build(make_frame, world) -> None:
    frame = make_frame(world)
    row = _select(frame, "lantern")
    assert row.dark == "not released"
    assert row.status.status.endswith("Not released. Missing: a download on a signed update feed.")
    assert "Missing: a download on a signed update feed." in frame._details.GetValue()


def test_a_dark_house_is_not_on_a_public_street(make_frame, world) -> None:
    world_services = world.services

    def public(data_dir: Path) -> QuillVilleServices:
        services = world_services(data_dir)
        services.dev_build = lambda: False
        return services

    world.services = public  # type: ignore[method-assign]
    frame = make_frame(world)
    assert "Quill Lantern" not in [cells[0] for cells in _cells(frame)]


def _lose_weathers_download(world: Any) -> None:
    world.payload = [
        item
        for item in _PAYLOAD
        if "weather" not in str(item.get("tag_name"))  # type: ignore[union-attr]
    ]


def test_an_installed_app_that_lost_its_download_says_why_and_keeps_working(
    make_frame, world
) -> None:
    _lose_weathers_download(world)
    frame = make_frame(world)
    row = _select(frame, "weather")
    assert row.dark == "not offered"
    assert row.status.status == (
        "Updates for Quill Weather are not offered right now: its download is not "
        "available. Nothing on your computer was changed."
    )
    assert row.status.can_open and not (row.status.can_update or row.status.can_repair)
    assert _cells(frame)[3][1] == "Installed, not offered"


def test_a_lost_download_without_an_install_leaves_the_public_street(make_frame, world) -> None:
    world_services = world.services

    def public(data_dir: Path) -> QuillVilleServices:
        services = world_services(data_dir)
        services.dev_build = lambda: False
        return services

    world.services = public  # type: ignore[method-assign]
    world.payload = [
        item
        for item in _PAYLOAD
        if "studio" not in str(item.get("tag_name"))  # type: ignore[union-attr]
    ]
    frame = make_frame(world)
    assert "QUILL Studio" not in [cells[0] for cells in _cells(frame)]


def test_refresh_says_which_house_went_dark(make_frame, world, harness) -> None:
    frame = make_frame(world)
    _lose_weathers_download(world)
    harness.said.clear()
    frame.cmd_refresh()
    assert len(harness.said) == 1
    assert harness.said[0].endswith(
        "Updates for Quill Weather are not offered right now: its download is not "
        "available. Nothing on your computer was changed."
    )


def test_a_release_without_a_digest_is_a_lost_sign() -> None:
    from quill.apps.quillville_model import lost_sign
    from quill.core.quillville.fetch import AppRelease

    app = parse_catalogue({"schema": 1, "apps": [_ROWS[0]], "news": []}).apps[0]
    release = AppRelease(
        "radio", "3.1.0", "t", "", "", False, "installer", "a.exe", "https://x", ""
    )
    assert lost_sign(app, release, releases_checked=True) == "its download could not be verified"
    assert lost_sign(app, None, releases_checked=False) == ""  # an unread listing proves nothing
    assert lost_sign(app, None, releases_checked=True) == "its download is not available"


# -- the owner's roster, in a release build (quillville-hub.md 4.2b) --------------------- #


def _release_build(world: World) -> None:
    world_services = world.services

    def public(data_dir: Path) -> QuillVilleServices:
        services = world_services(data_dir)
        services.dev_build = lambda: False
        return services

    world.services = public  # type: ignore[method-assign]


def _with_a_dark_app_everywhere(world: World) -> None:
    """Quill Lantern is dark (not on the roster, so its signs say lit: false), yet it
    is installed here, has a release, is new to this catalogue and has a message."""
    world.install("lantern", "Quill Lantern", "1.0.0")
    world.payload = [
        *_PAYLOAD,
        _release("quill-lantern-v1.1.0", "Quill-Lantern-Setup-Shared-1.1.0.exe", "07"),
    ]
    rows = [{**row, "whats_new_from": "1.0.0"} if row["key"] == "lantern" else row for row in _ROWS]
    message = {
        "id": "2026-12-23-lantern",
        "kind": "news",
        "date": "2026-12-23",
        "title": "Quill Lantern is here",
        "summary": "A dark app's news.",
        "show_in": ["quillville"],
        "target": {"apps": ["lantern"]},
    }
    world.catalogue = parse_catalogue({"schema": 1, "apps": rows, "news": [message]})


def test_a_release_build_shows_a_dark_app_nowhere(make_frame, world, harness) -> None:
    from quill.apps.quillville_model import recent_releases, search_rows

    _release_build(world)
    _with_a_dark_app_everywhere(world)
    frame = make_frame(world)
    names = [cells[0] for cells in _cells(frame)]
    assert "Quill Lantern" not in names  # the list, in every view
    for which in ("all", "installed", "updates", "not_installed"):
        frame.set_filter(which)
        assert "Quill Lantern" not in [cells[0] for cells in _cells(frame)], which
    assert not frame.select_app("lantern")
    assert all(row.key != "lantern" for row in frame._rows)
    shown, best = search_rows(frame._rows, "lantern")  # Find the Right App
    assert all(row.key != "lantern" for row in shown)
    assert best is None or best.app_key != "lantern"
    assert all(item.app_name != "Quill Lantern" for item in recent_releases(frame._rows))
    assert frame.installed_cell() == "3 apps installed"  # Radio, Cast, Weather: not Lantern
    assert frame.updates_cell() == "2 updates ready"
    assert all("Lantern" not in item.title for item in frame._news_for_window())
    assert all("Lantern" not in sentence for sentence in harness.said)


def test_the_same_dark_app_is_listed_with_its_missing_signs_in_a_development_build(
    make_frame, world
) -> None:
    _with_a_dark_app_everywhere(world)
    frame = make_frame(world)
    row = _select(frame, "lantern")
    assert row.dark == "not released"
    assert "Missing: a download on a signed update feed." in row.status.status


# -- the portable edition refused or missing: offer the installer (qv2.md) ----------- #


def _portable_world(world: World) -> World:
    import dataclasses

    plain = world.local_env

    def portable_env() -> LocalEnvironment:
        return dataclasses.replace(plain(), portable=True)  # a portable QuillVille

    world.local_env = portable_env  # type: ignore[method-assign]
    return world


def test_a_missing_portable_edition_offers_the_installer_and_no_installs_nothing(
    make_frame, world, harness
) -> None:
    frame = make_frame(_portable_world(world))
    _select(frame, "studio")
    frame.cmd_install_app()
    assert harness.asked == [
        (
            "Install QUILL Studio",
            "QUILL Studio has no portable edition to download; install it with its "
            "installer instead?",
        )
    ]
    assert world.downloads == []
    assert harness.said[-1] == "QUILL Studio was not installed."


def test_yes_installs_with_the_installer_instead(make_frame, world, harness) -> None:
    frame = make_frame(_portable_world(world))
    harness.answers = [wx.YES]
    _select(frame, "studio")
    frame.cmd_install_app()
    assert world.downloads == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."


def test_a_refused_portable_zip_asks_before_using_the_installer(make_frame, world, harness) -> None:
    # Studio publishes both editions; its portable zip will not pass the check
    # (the fake download leaves no file to unpack, so it cannot be verified).
    studio = next(r for r in world.payload if r["tag_name"] == "quill-studio-v2.0.0")  # type: ignore[index, union-attr]
    studio["assets"].append(_asset("QUILL-Studio-Portable-2.0.0.zip"))  # type: ignore[index]
    frame = make_frame(_portable_world(world))
    harness.answers = [wx.YES]
    _select(frame, "studio")
    frame.cmd_install_app()
    assert world.downloads == [
        "QUILL-Studio-Portable-2.0.0.zip",
        "QUILL-Studio-Setup-Shared-2.0.0.exe",
    ]
    assert harness.asked == [
        (
            "Install QUILL Studio",
            "The portable edition of QUILL Studio could not be verified, so nothing was "
            "changed; install QUILL Studio with its installer instead?",
        )
    ]
    assert [path.name for path in world.installed] == ["QUILL-Studio-Setup-Shared-2.0.0.exe"]
    assert harness.said[-1] == "QUILL Studio 2.0.0 is installed."


def test_no_to_the_installer_after_a_refusal_says_nothing_was_installed(
    make_frame, world, harness
) -> None:
    studio = next(r for r in world.payload if r["tag_name"] == "quill-studio-v2.0.0")  # type: ignore[index, union-attr]
    studio["assets"].append(_asset("QUILL-Studio-Portable-2.0.0.zip"))  # type: ignore[index]
    frame = make_frame(_portable_world(world))
    _select(frame, "studio")
    frame.cmd_install_app()
    assert world.downloads == ["QUILL-Studio-Portable-2.0.0.zip"]
    assert world.installed == []
    assert harness.said[-1] == "QUILL Studio was not installed."
    assert frame._working == {}
