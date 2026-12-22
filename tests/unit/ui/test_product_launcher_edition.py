"""Check for Updates must select the edition beside the actual launcher."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import install_edition, self_update, updates
from quill.core.companion_install import ASSET_PREFIX
from quill.core.runtime_apps import app_for_module
from quill.core.updater import feed_fetch
from quill.ui.app_shell import AppShellFrame
from quill.ui.updates import quiet


@pytest.mark.parametrize(
    "key,module", [("radio", "radio"), ("weather", "weather"), ("cast", "podcasts")]
)
@pytest.mark.parametrize("kind", ["legacy", "marked", "installed", "missing-launcher", "no-zip"])
def test_check_updates_uses_launcher_edition(tmp_path, monkeypatch, key, module, kind):
    runtime = tmp_path / "Runtime"
    runtime.mkdir()
    (runtime / install_edition.MARKER_NAME).write_text("installer-full", encoding="utf-8")
    bundle = tmp_path / "My app"
    bundle.mkdir()
    (bundle / "data").mkdir()
    app = app_for_module("quill.apps." + module)
    assert app
    if kind != "missing-launcher":
        (bundle / app.launcher_exe).touch()
    if kind == "installed":
        (bundle / "unins001.exe").touch()
    if kind == "marked":
        (bundle / install_edition.MARKER_NAME).write_text("portable", encoding="utf-8")
    if kind == "no-zip":
        runtime = bundle
    monkeypatch.setenv("QUILL_APP_ROOT", str(runtime))
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(bundle))
    monkeypatch.setattr(self_update, "main_module", lambda: app.module)
    monkeypatch.setattr(quiet, "run_held", lambda _: False)
    selected = []

    def missing_feed(_app_key, legacy, *, portable, **_kwargs):
        selected.append(portable)
        return legacy()

    monkeypatch.setattr(feed_fetch, "releases_for_check", missing_feed)
    prefix = ASSET_PREFIX[key]
    names = [prefix + "-Setup-Shared-4.0.0.exe"]
    if kind != "no-zip":
        names.append(prefix + "-Portable-4.0.0.zip")
    assets = [{"name": n, "browser_download_url": "https://example.invalid/" + n} for n in names]
    monkeypatch.setattr(
        updates,
        "_fetch_release_json",
        lambda *_: [{"tag_name": key + "-4.0.0", "assets": assets}],
    )
    results = []
    frame = AppShellFrame.__new__(AppShellFrame)
    frame._announce = Mock()
    frame._task_manager = SimpleNamespace(
        submit=lambda _name, fetch, **_callbacks: results.extend(fetch())
    )
    frame.check_for_app_updates(repo_slug="example/fixture", current_version="3.0.4", app_key=key)
    portable = kind not in {"installed", "missing-launcher"}
    assert frame._running_portable_build() is portable
    assert selected == [portable]
    if kind == "no-zip":
        assert not results
    else:
        assert [release.download_url for release in results] == [
            "https://example.invalid/" + names[int(portable)]
        ]
    assert install_edition.detect(runtime) == (
        install_edition.PORTABLE if kind == "no-zip" else install_edition.INSTALLER_FULL
    )


def test_portable_choice_without_edition_never_returns_setup(monkeypatch):
    monkeypatch.setattr(install_edition, "detect", lambda: "")
    setup = "Quill-Radio-Setup-Shared-4.0.0.exe"
    assets = [{"name": setup, "browser_download_url": "https://example.invalid/" + setup}]
    assert not updates._app_asset_url(assets, "Quill-Radio", prefer_portable=True)
