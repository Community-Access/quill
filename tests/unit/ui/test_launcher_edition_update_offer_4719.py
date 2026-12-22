"""Check for Updates tells installed from portable by the running launcher (#4719).

Studio, Converter, Inkwell, Player and Transcribe, through the real
``AppShellFrame.check_for_app_updates``. Each case lays out a fake copy the way
the app's own packaging does -- the native launcher at the copy's root, a
portable bundle's ``data`` folder (``build_portable.py``), and the installer's
evidence (its ``quill-edition.txt`` marker, or Inno's uninstaller) -- with the
shared runtime's folder, carrying an installer marker, as ``QUILL_APP_ROOT``:
that is how a legacy portable launcher on the shared runtime starts the app.
#4207 covers Radio, Cast and Weather the same way; Scan has its own (#5096);
QUILL Lite is on hold and not covered here.

No network, no installs: releases come from a fake GitHub listing or a fake
signed list, and the offer and download are recorded, not shown.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import install_edition, self_update, updates
from quill.core.release_catalog import product
from quill.core.runtime_apps import RUNTIME_APPS
from quill.core.updater import feed_fetch
from quill.core.updater.preflight import no_portable_update_text
from quill.ui import update_notice
from quill.ui.app_shell import AppShellFrame
from quill.ui.updates import quiet

_REPO = Path(__file__).resolve().parents[3]

#: app key -> (standalone folder, the match_edition its Help menu passes,
#: whether its installer writes the quill-edition.txt marker).
_APPS = {
    "studio": ("studio", True, False),
    "converter": ("converter", False, True),
    "inkwell": ("inkwell", True, False),
    "player": ("player", True, False),
    "transcribe": ("transcribe", False, True),
}

_INSTALLED = "3.0.4"
_NEWER = "4.0.0"


def _app(key: str):
    return next(app for app in RUNTIME_APPS if app.ref_id == key)


def _layout(tmp_path: Path, key: str, kind: str) -> tuple[Path, Path]:
    """A fake shared runtime and a fake copy of *key*, shaped like its packaging."""
    app = _app(key)
    runtime = tmp_path / "QuillVille Runtime"
    runtime.mkdir()
    (runtime / install_edition.MARKER_NAME).write_text("installer-full", encoding="utf-8")
    copy = tmp_path / app.display
    copy.mkdir()
    if kind != "missing-launcher":
        (copy / app.launcher_exe).touch()
    if kind == "installed":
        if _APPS[key][2]:
            (copy / install_edition.MARKER_NAME).write_text("installer-full", encoding="utf-8")
        else:
            (copy / "unins000.exe").touch()
            (copy / "unins000.dat").touch()
    else:
        # build_portable.py's _write_portable_marker: the portable bundle's data folder.
        (copy / "data").mkdir()
        (copy / "data" / "storage-mode.json").write_text('{"mode": "portable"}', encoding="utf-8")
    return runtime, copy


def _frame(monkeypatch, key: str):
    frame = AppShellFrame.__new__(AppShellFrame)
    frame.frame = SimpleNamespace(GetTitle=lambda: _app(key).display)
    frame._show_modal_dialog = Mock()
    frame._announce = Mock()
    frame._show_message_box = Mock()
    frame._download_app_update = Mock()
    frame._task_manager = SimpleNamespace(
        submit=lambda name, fetch, on_success, on_failure: on_success(name, fetch())
    )
    offers: list[str] = []

    def offer(_parent, *, release, **_kwargs):
        offers.append(release.download_url)
        return "update"

    monkeypatch.setattr(update_notice, "show_update_available", offer)
    monkeypatch.setattr(quiet, "run_held", lambda _key: False)
    return frame, offers


def _check(frame, key: str) -> None:
    frame.check_for_app_updates(
        repo_slug="example/fixture",
        current_version=_INSTALLED,
        app_key=key,
        match_edition=_APPS[key][1],
    )


def _github(monkeypatch, key: str, *, with_zip: bool) -> dict[str, str]:
    prefix = product(key).lookup_asset_prefix
    names = {"setup": f"{prefix}-Setup-Shared-{_NEWER}.exe"}
    if with_zip:
        names["portable"] = f"{prefix}-Portable-{_NEWER}.zip"
    assets = [
        {"name": name, "browser_download_url": "https://example.invalid/" + name}
        for name in names.values()
    ]
    monkeypatch.setattr(
        updates,
        "_fetch_release_json",
        lambda *_: [{"tag_name": f"{key}-{_NEWER}", "assets": assets}],
    )
    # No signed list published: the old GitHub path answers (as #4207's test).
    monkeypatch.setattr(
        feed_fetch, "fetch_feed", lambda *_a, **_k: feed_fetch.FeedResult(status="missing")
    )
    return {kind: "https://example.invalid/" + name for kind, name in names.items()}


@pytest.fixture
def launched(tmp_path, monkeypatch, wx_call_after):
    """Start *key* from its fake launcher in the fake layout for *kind*."""
    wx_call_after()
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "profile"))

    def start(key: str, kind: str) -> Path:
        runtime, copy = _layout(tmp_path, key, kind)
        monkeypatch.setenv("QUILL_APP_ROOT", str(runtime))
        monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(copy))
        monkeypatch.setattr(self_update, "main_module", lambda: _app(key).module)
        return runtime

    return start


@pytest.mark.parametrize("key", sorted(_APPS))
@pytest.mark.parametrize("kind", ["legacy", "installed", "missing-launcher"])
def test_the_running_launcher_decides_which_download_is_offered(
    launched, monkeypatch, key, kind
) -> None:
    runtime = launched(key, kind)
    urls = _github(monkeypatch, key, with_zip=True)
    frame, offers = _frame(monkeypatch, key)

    _check(frame, key)

    portable = kind == "legacy"
    assert frame._running_portable_build() is portable
    # The runtime's own folder still says "installer": the launcher outranked it.
    assert install_edition.detect(runtime) == install_edition.INSTALLER_FULL
    assert offers == [urls["portable" if portable else "setup"]]
    frame._download_app_update.assert_called_once()
    frame._show_message_box.assert_not_called()


@pytest.mark.parametrize("key", sorted(_APPS))
@pytest.mark.parametrize("kind", ["legacy", "installed"])
def test_a_release_without_its_zip_never_hands_setup_to_a_portable_copy(
    launched, monkeypatch, key, kind
) -> None:
    launched(key, kind)
    urls = _github(monkeypatch, key, with_zip=False)
    frame, offers = _frame(monkeypatch, key)

    _check(frame, key)

    if kind == "installed":
        assert offers == [urls["setup"]]
        frame._show_message_box.assert_not_called()
        return
    assert offers == []
    frame._download_app_update.assert_not_called()
    frame._show_message_box.assert_called_once()
    message = frame._show_message_box.call_args.args[0]
    # Scan's sentence, word for word: not "up to date", and not Setup.
    assert message == no_portable_update_text(_NEWER)
    assert "no portable download" in message and f"version {_NEWER}" in message


@pytest.mark.parametrize("key", ["studio", "converter", "inkwell", "transcribe"])
def test_the_signed_list_says_the_same_when_its_zip_is_missing(launched, monkeypatch, key) -> None:
    from quill.core.updater.feed import FeedAsset
    from quill.core.updater.feed_publish import list_release, new_feed, promote
    from quill.core.updater.profiles import PROFILES

    assert key in PROFILES  # these four check the signed list first
    launched(key, "legacy")
    prefix = product(key).lookup_asset_prefix
    setup = FeedAsset(
        kind="installer",
        name=f"{prefix}-Setup-Shared-{_NEWER}.exe",
        url=f"https://example.invalid/{prefix}-Setup-Shared-{_NEWER}.exe",
        size=1,
        sha256="a" * 64,
    )
    from datetime import UTC, datetime, timedelta

    moment = datetime(2026, 12, 1, tzinfo=UTC)
    feed = list_release(
        new_feed(key, _app(key).display),
        version=_NEWER,
        tag=f"{key}-{_NEWER}",
        channel="beta",
        assets=[setup],
        now=moment,
    )
    feed = promote(feed, _NEWER, "stable", now=moment + timedelta(days=8))
    monkeypatch.setattr(
        feed_fetch, "fetch_feed", lambda *_a, **_k: feed_fetch.FeedResult(status="ok", feed=feed)
    )
    frame, offers = _frame(monkeypatch, key)

    _check(frame, key)

    assert offers == []
    frame._download_app_update.assert_not_called()
    assert frame._show_message_box.call_args.args[0] == no_portable_update_text(_NEWER)


@pytest.mark.parametrize("key", sorted(_APPS))
def test_the_layouts_above_are_the_ones_each_app_ships(key) -> None:
    """The markers the cases use are what the app's packaging actually writes."""
    folder, _match, writes_marker = _APPS[key]
    app = _app(key)
    iss = next((_REPO / "standalone" / folder / "installer").glob("*.iss")).read_text(
        encoding="utf-8"
    )
    # The installer puts the launcher straight into {app}, beside the evidence.
    assert re.search(rf'Source: "[^"]*\\{re.escape(app.launcher_exe)}"; DestDir: "{{app}}"', iss), (
        f"{key}: the installer does not put {app.launcher_exe} in {{app}}"
    )
    marker = 'DestName: "quill-edition.txt"' in iss
    assert marker is writes_marker
    if not writes_marker:
        # No marker: Inno's own unins000.exe in {app} is the evidence, so the
        # installer must not move or suppress it.
        assert not re.search(r"(?im)^\s*(Uninstallable\s*=\s*no|UninstallFilesDir\s*=)", iss)
    # The portable zip is build_portable.py's bundle, which writes data\.
    build = (_REPO / "standalone" / folder / "scripts" / "build_release.ps1").read_text(
        encoding="utf-8"
    )
    assert "build_portable.py" in build
    builder = _REPO / "standalone" / "studio" / "scripts" / "build_portable.py"
    portable_builder = builder.read_text(encoding="utf-8")
    assert '(data_dir / "storage-mode.json").write_text' in portable_builder
    assert key in install_edition.LAUNCHER_EDITION_APPS


@pytest.mark.parametrize("kind", ["legacy", "installed"])
def test_player_reads_its_own_assets_never_the_editors_release(launched, monkeypatch, kind) -> None:
    """Player is held, so it has no sibling-download prefix -- and its check used
    to fall through to QUILL's own releases, offering the editor's Setup."""
    launched("player", kind)
    editor = "Quill-for-All-Setup-9.0.0.exe"
    monkeypatch.setattr(
        updates,
        "_fetch_release_json",
        lambda *_: [
            {
                "tag_name": "v9.0.0",
                "assets": [
                    {"name": editor, "browser_download_url": "https://example.invalid/" + editor}
                ],
            }
        ],
    )
    frame, offers = _frame(monkeypatch, "player")

    _check(frame, "player")

    assert offers == []
    frame._download_app_update.assert_not_called()
