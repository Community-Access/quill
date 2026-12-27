"""The built-in catalogue, the authored text, and the published file agree."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from quill.core.quillville.builtin import (
    DESCRIPTIONS_PATH,
    NEWS_PATH,
    builtin_catalogue,
    builtin_catalogue_json,
    current_quillville_version,
    load_descriptions,
)
from quill.core.quillville.catalog import app_by_key, parse_catalogue
from quill.core.quillville.signs import is_lit
from quill.core.release_catalog import EXTERNAL_PRODUCTS, PRODUCTS

VISIBLE_PRODUCTS = tuple(product for product in PRODUCTS if product.in_quillville)
#: Apps released from a repository of their own: test_quillville_external_apps.py.
VISIBLE_EXTERNAL = tuple(product for product in EXTERNAL_PRODUCTS if product.in_quillville)

ROOT = Path(__file__).resolve().parents[4]
PUBLISHED = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"


def test_every_product_has_authored_text() -> None:
    descriptions = load_descriptions()
    keys = [product.key for product in (*VISIBLE_PRODUCTS, *VISIBLE_EXTERNAL)]
    missing = [key for key in keys if key not in descriptions]
    assert not missing, f"Add these to {DESCRIPTIONS_PATH.name}: {missing}"
    assert "quillville" in descriptions


def test_no_description_names_an_app_that_does_not_exist() -> None:
    known = {product.key for product in (*VISIBLE_PRODUCTS, *VISIBLE_EXTERNAL)} | {"quillville"}
    assert set(load_descriptions()) <= known


@pytest.mark.parametrize(
    "key", sorted({p.key for p in (*VISIBLE_PRODUCTS, *VISIBLE_EXTERNAL)} | {"quillville"})
)
def test_each_row_is_complete_and_plain(key: str) -> None:
    app = app_by_key(builtin_catalogue(), key)
    assert app is not None
    assert app.summary.endswith(".") and len(app.summary) <= 120, app.summary
    assert len(app.description) >= 120
    assert len(app.tasks) >= 3
    assert app.category
    assert app.launcher_exe.lower().endswith(".exe")
    # Nothing of an app released from its own repository runs from this tree.
    assert app.module.startswith("quill") or (app.release_repo and not app.module)


def test_every_product_is_in_the_builtin_catalogue_with_its_identity() -> None:
    catalogue = builtin_catalogue()
    for product in VISIBLE_PRODUCTS:
        app = app_by_key(catalogue, product.key)
        assert app is not None, product.key
        assert app.name == product.name
        assert app.asset_prefix == product.lookup_asset_prefix
        assert app.tag_key == product.tag_key
        assert app.lit is is_lit(product.key)


def test_capture_is_listed_but_held_until_it_ships() -> None:
    """Owner decision 2026-12-22: Capture is a QuillVille app, held until released."""
    from quill.core.quillville.catalog import visible_apps

    app = app_by_key(builtin_catalogue(), "capture")
    assert app is not None
    assert app.launcher_exe == "QuillCapture.exe"
    assert app.portable_dir == "QuillCapture"
    assert app.module == "quill.apps.capture"
    assert not app.lit
    assert "held by its owner" in app.missing_signs
    assert app not in visible_apps(builtin_catalogue().apps, dev_build=False)
    assert app in visible_apps(builtin_catalogue().apps, dev_build=True)


def test_quillvilles_own_row() -> None:
    app = app_by_key(builtin_catalogue(), "quillville")
    assert app is not None
    assert app.launcher_exe == "QuillVille.exe"
    assert app.asset_prefix == "Quill-QuillVille"
    assert app.portable_dir == "QuillVille"
    assert app.ipc_slot == "quillville"
    assert app.module == "quill.apps.quillville"


def test_start_with_windows_is_offered_where_the_prd_says() -> None:
    offered = {app.key for app in builtin_catalogue().apps if app.supports_start_with_windows}
    assert offered == {"radio", "weather", "transcribe", "quill"}


def test_the_launchers_agree_with_the_runtime_table() -> None:
    from quill.core.runtime_apps import RUNTIME_APPS

    catalogue = builtin_catalogue()
    for runtime in RUNTIME_APPS:
        app = app_by_key(catalogue, runtime.ref_id)
        if app is None:
            continue
        assert app.launcher_exe == runtime.launcher_exe
        assert app.module == runtime.module


#: The apps QuillVille launched offering, and the version each was offered at:
#: What's New lists their releases from that version on, and nothing older.
_WHATS_NEW_FROM = {
    "weather": "3.2.0",
    "player": "1.0.0",
    "perspectivemeetings": "2.1.0",
    "quillscan": "1.3.0",
}


def test_whats_new_is_tagged_for_the_launch_apps_only() -> None:
    catalogue = builtin_catalogue()
    tagged = {app.key: app.whats_new_from for app in catalogue.apps if app.whats_new_from}
    assert tagged == _WHATS_NEW_FROM
    # Published in every row, so a remote catalogue can move a floor without a release.
    rows = builtin_catalogue_json()["apps"]
    assert all("whats_new_from" in row for row in rows)


def test_a_whats_new_floor_must_be_a_version() -> None:
    from quill.core.quillville.catalog import CatalogueError, validate_app_field

    assert validate_app_field("whats_new_from", "3.2.0") == "3.2.0"
    assert validate_app_field("whats_new_from", "") == ""
    with pytest.raises(CatalogueError):
        validate_app_field("whats_new_from", "soon")


def test_news_is_valid_and_newest_first() -> None:
    news = builtin_catalogue().news
    assert news
    dates = [item.date for item in news]
    assert dates == sorted(dates, reverse=True)
    assert len({item.id for item in news}) == len(news)


def test_the_data_files_ship_as_package_data() -> None:
    """Hatch ships every file under ``quill/`` that git tracks; nothing excludes these."""
    import tomllib

    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel = config["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert "quill" in wheel["packages"]
    excluded = " ".join(wheel.get("exclude", []))
    for path in (DESCRIPTIONS_PATH, NEWS_PATH):
        assert path.is_file()
        assert path.name not in excluded


def test_the_published_file_is_current() -> None:
    """``python scripts/build_quillville_catalog.py`` after changing a source.

    The published rows are the built-in ones plus each app's signed
    ``release_notes`` (update_notes.py), which the built-in list leaves out.
    """
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    fresh = builtin_catalogue_json()
    volatile = ("generated_at", "signature_ed25519")
    without_notes = {
        **published,
        "apps": [
            {k: v for k, v in row.items() if k != "release_notes"} for row in published["apps"]
        ],
    }
    assert {k: v for k, v in without_notes.items() if k not in volatile} == {
        k: v for k, v in fresh.items() if k not in volatile
    }, "Run: python scripts/build_quillville_catalog.py"
    assert all("release_notes" in row for row in published["apps"])
    assert all("release_notes" not in row for row in fresh["apps"])
    parse_catalogue(published)


def test_the_publisher_check_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    sys.modules.pop("build_quillville_catalog", None)
    import build_quillville_catalog

    assert build_quillville_catalog.main(["--check"]) == 0


def test_the_publisher_signs_with_the_key_and_refuses_a_wrong_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, signing_pair: tuple[str, str]
) -> None:
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    sys.modules.pop("build_quillville_catalog", None)
    import build_quillville_catalog

    from quill.core.quillville import signature

    output = tmp_path / "catalog.json"
    monkeypatch.setenv("QUILL_FEED_SIGNING_KEY", signing_pair[0])
    with pytest.raises(SystemExit):  # the test key is not the family's key
        build_quillville_catalog.main(["--output", str(output)])
    monkeypatch.setattr(signature, "_default_public_key", lambda: signing_pair[1])
    assert build_quillville_catalog.main(["--output", str(output)]) == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert signature.verify_catalogue(written)
    stamp = written["generated_at"]
    monkeypatch.delenv("QUILL_FEED_SIGNING_KEY")
    assert build_quillville_catalog.main(["--output", str(output)]) == 0
    again = json.loads(output.read_text(encoding="utf-8"))
    assert again["generated_at"] == stamp  # unchanged content keeps its stamp
    assert signature.verify_catalogue(again)  # and its signature


def test_current_version_is_a_version() -> None:
    assert current_quillville_version()[0].isdigit()
