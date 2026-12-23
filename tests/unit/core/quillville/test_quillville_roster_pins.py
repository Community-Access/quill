"""The owner's roster, pinned end to end (``quillville-hub.md`` section 4.2b).

A release build (``QUILL_DEV_BUILD`` unset) lists an app only when it is on
:data:`~quill.core.quillville.roster.OFFERED` **and** its signs lit it. The
window half -- the list in every view, Find the Right App, the status bar,
What's New and Notifications -- is pinned in
``tests/unit/apps/test_quillville_app.py`` (``test_a_release_build_shows_a_dark_app_nowhere``).
This file pins the data half: what QuillVille ships and what the site publishes.

**Where the roster is enforced.** At build time, not in the client:
``signs.read_signs`` makes an app off the roster dark ("held by its owner"),
and ``scripts/build_quillville_catalog.py`` writes that ``lit`` into the
built-in list and the published catalogue; ``--check`` (pre-commit, the Pages
deploy and the release-feeds workflow) fails when either disagrees with the
tree. A running QuillVille takes ``lit`` from the signed catalogue and does not
look at ``OFFERED`` again -- which is also how a new app is offered without a
new QuillVille (add a key, rebuild, the deploy signs it). So a signed
catalogue whose row says ``lit: true`` lights that app, roster or not:
:func:`test_the_client_takes_lit_from_the_signed_catalogue` pins that today's
behaviour on purpose, so changing it is a decision rather than an accident.
"""

from __future__ import annotations

import json
from pathlib import Path

from quill.core.quillville.builtin import builtin_catalogue
from quill.core.quillville.catalog import (
    merge_catalogues,
    parse_catalogue,
    parse_remote_catalogue,
    visible_apps,
)
from quill.core.quillville.roster import OFFERED

ROOT = Path(__file__).resolve().parents[4]
PUBLISHED = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"


def test_the_built_in_list_lights_only_rostered_apps() -> None:
    lit = {app.key for app in builtin_catalogue().apps if app.lit}
    assert lit <= OFFERED, f"lit but not on the roster: {sorted(lit - OFFERED)}"


def test_the_published_catalogue_lights_only_rostered_apps() -> None:
    published = parse_catalogue(json.loads(PUBLISHED.read_text(encoding="utf-8")))
    for app in published.apps:
        if app.key in OFFERED or app.key == "quillville":
            continue
        assert not app.lit, app.key
        assert app.missing_signs[:1] == ("held by its owner",), app.key


def test_a_release_build_lists_only_lit_rostered_apps() -> None:
    apps = builtin_catalogue().apps
    shown = {app.key for app in visible_apps(apps, dev_build=False)}
    assert shown <= OFFERED | {"quillville"}
    assert {app.key for app in visible_apps(apps, dev_build=True)} == {app.key for app in apps}


def test_a_remote_row_for_a_new_app_is_listed_only_when_it_says_lit() -> None:
    builtin = builtin_catalogue()
    row = {
        "key": "newapp",
        "name": "Quill New",
        "summary": "New.",
        "asset_prefix": "Quill-New",
        "launcher_exe": "QuillNew.exe",
        "portable_dir": "QuillNew",
        "uninstall_display_name": "Quill New",
    }
    merged = merge_catalogues(builtin, parse_remote_catalogue({"schema": 1, "apps": [row]}))
    assert "newapp" in merged.remote_only
    assert "newapp" not in {a.key for a in visible_apps(merged.catalogue.apps, dev_build=False)}


def test_the_client_takes_lit_from_the_signed_catalogue() -> None:
    """Today's behaviour, pinned on purpose: the client does not re-check OFFERED.

    Only a catalogue signed with the family's feed key gets this far
    (``fetch.check_catalogue`` and ``signature.load_cached_catalogue`` verify
    it; the address can be changed in a development build only). The
    publisher never writes ``lit: true`` for an app off the roster -- the
    tests above -- so this is reachable only by signing a hand-edited file.
    """
    builtin = builtin_catalogue()
    held = next(app.key for app in builtin.apps if app.key not in OFFERED and not app.lit)
    remote = parse_remote_catalogue({"schema": 1, "apps": [{"key": held, "lit": True}]})
    merged = merge_catalogues(builtin, remote).catalogue
    assert held in {app.key for app in visible_apps(merged.apps, dev_build=False)}
