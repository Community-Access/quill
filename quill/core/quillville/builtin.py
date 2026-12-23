"""The catalogue built into QuillVille, generated from the family's own tables.

A fresh install must work with no network (``quillville-hub.md`` section 4.3),
and the published catalogue is built from the same sources
(``scripts/build_quillville_catalog.py``), so the two agree by construction:

* **identity** -- name, asset prefix, tag -- from
  :data:`quill.core.release_catalog.PRODUCTS`, and, for an app released from
  a repository of its own, from :data:`~quill.core.release_catalog.EXTERNAL_PRODUCTS`
  (its repository, download names, AppId, launcher and portable folder);
* **whether the house is lit**, and which signs a dark one lacks, from the
  signs the last build read (:mod:`quill.core.quillville.signs`, its
  generated ``signs.json``) -- never from a flag somebody typed;
* **launchers and modules** from :data:`quill.core.runtime_apps.RUNTIME_APPS`
  and :mod:`quill.core.app_launcher`'s tables;
* **what a person reads** -- summary, description, task phrases, category,
  order, the user guide, the Uninstall display name, and the first version
  whose releases are QuillVille news (``whats_new_from``) -- from the authored
  ``app_descriptions.json`` beside this module;
* **news** from the authored ``news.json`` beside it.

Every product in ``PRODUCTS`` must have a description; a product without one
is a build error here, not a blank row in the window. QuillVille's own row is
built from its identity even before ``PRODUCTS`` names it.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from quill.core.quillville.catalog import (
    SCHEMA_VERSION,
    Catalogue,
    CatalogueError,
    NewsItem,
    news_item_to_json,
    parse_catalogue,
)

__all__ = [
    "DESCRIPTIONS_PATH",
    "FALLBACK_QUILLVILLE_VERSION",
    "NEWS_PATH",
    "builtin_catalogue",
    "builtin_catalogue_json",
    "current_quillville_version",
    "load_descriptions",
    "load_news",
]

_HERE = Path(__file__).resolve().parent
DESCRIPTIONS_PATH = _HERE / "app_descriptions.json"
NEWS_PATH = _HERE / "news.json"

#: QuillVille's own version when its module cannot be read (a partial checkout).
FALLBACK_QUILLVILLE_VERSION = "1.0.0"

#: Launchers for products the runtime and launcher tables do not list.
_EXTRA_LAUNCHERS: dict[str, tuple[str, ...]] = {
    "quill": ("QUILL.exe", "Quill.exe", "quill.exe"),
    "quillscan": ("QuillScan.exe",),
    "capture": ("QuillCapture.exe",),
    "quillville": ("QuillVille.exe",),
}

#: Portable folders for products ``app_launcher`` does not list (each is the
#: ``$appDir`` its ``build_release.ps1`` zips).
_EXTRA_PORTABLE_DIRS: dict[str, str] = {
    "quilllite": "QuillLite",
    "quillpress": "QuillPress",
    "quillgithub": "QuillGitHub",
    "quillscan": "QuillScan",
    "capture": "QuillCapture",
    "beacon": "QuillBeacon",
    "social": "QuillSocial",
    "quillville": "QuillVille",
}

#: Modules for products neither launcher table lists.
_EXTRA_MODULES: dict[str, str] = {
    "quill": "quill",
    "quillscan": "quill.apps.scan",
    "capture": "quill.apps.capture",
    "quillville": "quill.apps.quillville",
}

#: Apps whose single-instance guard is :mod:`quill.core.ipc` under a slot named
#: after the app (``_IPC_SLOT`` in each ``quill/apps/<app>.py``). QUILL's own
#: guard is ipc's unnamed slot: :mod:`.local` knows that.
_IPC_SLOT_APPS = frozenset({
    "radio",
    "weather",
    "converter",
    "inkwell",
    "player",
    "transcribe",
    "quillgithub",
    "quillpress",
    "quillville",
})

#: QuillVille's identity, for a tree whose release catalogue predates it.
_QUILLVILLE_IDENTITY: dict[str, Any] = {
    "key": "quillville",
    "name": "QuillVille",
    "asset_prefix": "Quill-QuillVille",
    "tag_key": "quillville",
}


@lru_cache(maxsize=1)
def load_descriptions() -> dict[str, dict[str, Any]]:
    """The authored per-app text, keyed by app key."""
    raw = json.loads(DESCRIPTIONS_PATH.read_text(encoding="utf-8"))
    apps = raw.get("apps") if isinstance(raw, dict) else None
    if not isinstance(apps, dict):
        raise CatalogueError("app_descriptions.json has no apps object.")
    return {str(key): dict(value) for key, value in apps.items() if isinstance(value, dict)}


@lru_cache(maxsize=1)
def load_news() -> tuple[NewsItem, ...]:
    """The authored family news, newest first."""
    raw = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
    items = raw.get("news") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return ()
    wrapper = {"schema": SCHEMA_VERSION, "apps": [], "news": items}
    news = parse_catalogue(wrapper).news
    return tuple(sorted(news, key=lambda item: item.date, reverse=True))


def current_quillville_version() -> str:
    """This QuillVille's version (``quill/apps/quillville.py``'s ``_VERSION``)."""
    try:
        from quill.core.release_catalog import BY_KEY, version_parts

        if "quillville" in BY_KEY:
            return version_parts("quillville")[0]
    except Exception:  # noqa: BLE001 - a missing module must not stop the catalogue
        pass
    try:
        text = (_HERE.parents[1] / "apps" / "quillville.py").read_text(encoding="utf-8")
    except OSError:
        return FALLBACK_QUILLVILLE_VERSION
    import re

    match = re.search(r"^_VERSION\s*=\s*['\"]([^'\"]+)['\"]", text, re.M)
    return match.group(1) if match else FALLBACK_QUILLVILLE_VERSION


def _launchers(key: str) -> tuple[str, ...]:
    from quill.core import app_launcher
    from quill.core.runtime_apps import RUNTIME_APPS

    names: list[str] = []
    runtime = next((app for app in RUNTIME_APPS if app.ref_id == key), None)
    if runtime is not None:
        names.append(runtime.launcher_exe)
    table = app_launcher._APPS.get(key)  # noqa: SLF001 - the launcher's own exe list
    if table is not None:
        names.extend(table[1])
    names.extend(_EXTRA_LAUNCHERS.get(key, ()))
    unique: list[str] = []
    for name in names:
        if name.lower() not in {item.lower() for item in unique}:
            unique.append(name)
    return tuple(unique)


def _module(key: str, fallback: str) -> str:
    from quill.core import app_launcher
    from quill.core.runtime_apps import RUNTIME_APPS

    runtime = next((app for app in RUNTIME_APPS if app.ref_id == key), None)
    if runtime is not None:
        return runtime.module
    table = app_launcher._APPS.get(key)  # noqa: SLF001 - the launcher's own module
    if table is not None:
        return table[0]
    return _EXTRA_MODULES.get(key, fallback)


def _portable_dir(key: str, name: str) -> str:
    from quill.core.app_launcher import portable_sibling_dirname

    return portable_sibling_dirname(key) or _EXTRA_PORTABLE_DIRS.get(key) or name.replace(" ", "")


def _row(identity: dict[str, Any], authored: dict[str, Any]) -> dict[str, Any]:
    key = str(identity["key"])
    launchers = _launchers(key)
    if not launchers:
        raise CatalogueError(f"{key} has no launcher in any table.")
    return {
        **identity,
        "summary": authored.get("summary", ""),
        "description": authored.get("description", ""),
        "tasks": list(authored.get("tasks", [])),
        "category": authored.get("category", ""),
        "order": authored.get("order", 1000),
        "launcher_exe": launchers[0],
        "launcher_aliases": list(launchers[1:]),
        "portable_dir": _portable_dir(key, str(identity["name"])),
        "uninstall_display_name": authored.get("uninstall_display_name", identity["name"]),
        "ipc_slot": key if key in _IPC_SLOT_APPS else "",
        "user_guide_url": authored.get("user_guide_url", ""),
        "min_quillville": FALLBACK_QUILLVILLE_VERSION,
        "module": _module(key, str(identity.get("module", ""))),
        "supports_start_with_windows": bool(authored.get("supports_start_with_windows", False)),
        "whats_new_from": str(authored.get("whats_new_from", "")),
    }


def _lights(key: str, signs: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """``lit`` and ``missing_signs`` for *key*: dark, with a reason, when unknown."""
    entry = signs.get(key)
    if entry is None:
        return {"lit": False, "missing_signs": ["no signs were read for it"]}
    lit = bool(entry.get("lit", False))
    missing = [str(item) for item in entry.get("missing_signs", []) or []]
    return {"lit": lit, "missing_signs": [] if lit else missing}


def _external_rows(
    signs: Mapping[str, Mapping[str, Any]], descriptions: Mapping[str, Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """The rows of the apps released from a repository of their own.

    Everything QuillVille needs to find, check, install and open one comes
    from its :class:`~quill.core.release_catalog.ExternalProduct`: none of its
    code is in this tree, so no launcher or module table names it.
    """
    from quill.core.release_catalog import EXTERNAL_PRODUCTS

    rows: list[dict[str, Any]] = []
    for product in EXTERNAL_PRODUCTS:
        if not product.in_quillville:
            continue
        authored = descriptions.get(product.key)
        if authored is None:
            raise CatalogueError(f"{product.key} has no entry in app_descriptions.json.")
        rows.append({
            "key": product.key,
            "name": product.name,
            "asset_prefix": product.asset_prefix,
            "tag_key": "",
            **_lights(product.key, signs),
            "summary": authored.get("summary", ""),
            "description": authored.get("description", ""),
            "tasks": list(authored.get("tasks", [])),
            "category": authored.get("category", ""),
            "order": authored.get("order", 1000),
            "launcher_exe": product.launcher_exe,
            "launcher_aliases": [],
            "portable_dir": product.portable_dir,
            "uninstall_display_name": authored.get("uninstall_display_name", product.name),
            "ipc_slot": "",
            "user_guide_url": authored.get("user_guide_url", ""),
            "min_quillville": FALLBACK_QUILLVILLE_VERSION,
            "module": "",
            "supports_start_with_windows": bool(authored.get("supports_start_with_windows", False)),
            "release_repo": product.repo,
            "asset_pattern": product.asset_pattern,
            "uninstall_key": product.uninstall_key,
            "whats_new_from": str(authored.get("whats_new_from", "")),
        })
    return rows


def builtin_catalogue_json(
    *,
    generated_at: str = "",
    signs: Mapping[str, Mapping[str, Any]] | None = None,
    release_notes: Mapping[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """The built-in catalogue in its published JSON shape (unsigned).

    *signs* is what :func:`quill.core.quillville.signs.signs_payload` holds
    under ``apps``; None reads the generated file that ships with this build.
    *release_notes* is :func:`quill.core.quillville.update_notes.feed_release_notes`:
    the published catalogue carries every app's signed notes, and the list
    built into QuillVille carries none (it would be out of date the day after
    it shipped; a signed remote catalogue brings them).
    """
    from quill.core.release_catalog import PRODUCTS

    if signs is None:
        from quill.core.quillville.signs import load_signs

        signs = load_signs()
    descriptions = load_descriptions()
    rows: list[dict[str, Any]] = []
    for product in PRODUCTS:
        if not product.in_quillville:
            continue
        authored = descriptions.get(product.key)
        if authored is None:
            raise CatalogueError(f"{product.key} has no entry in app_descriptions.json.")
        identity = {
            "key": product.key,
            "name": product.name,
            "asset_prefix": product.lookup_asset_prefix,
            "tag_key": product.tag_key,
            **_lights(product.key, signs),
            "module": product.version_module,
        }
        rows.append(_row(identity, authored))
    rows.extend(_external_rows(signs, descriptions))
    if not any(row["key"] == "quillville" for row in rows):
        identity = {**_QUILLVILLE_IDENTITY, **_lights("quillville", signs)}
        rows.append(_row(identity, descriptions["quillville"]))
    rows.sort(key=lambda row: (int(row["order"]), str(row["name"]).lower()))
    if release_notes is not None:
        for row in rows:
            row["release_notes"] = list(release_notes.get(str(row["key"]), []))
    return {
        "schema": SCHEMA_VERSION,
        "generated_at": generated_at,
        "min_quillville": FALLBACK_QUILLVILLE_VERSION,
        "apps": rows,
        "news": [news_item_to_json(item) for item in load_news()],
    }


@lru_cache(maxsize=1)
def builtin_catalogue() -> Catalogue:
    """The built-in catalogue, validated exactly as a remote one would be."""
    return parse_catalogue(builtin_catalogue_json())
