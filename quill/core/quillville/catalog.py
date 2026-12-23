"""The QuillVille catalogue: what an app entry is, and what a catalogue may never say.

The list of apps is data, published and signed, not code (``quillville-hub.md``
section 2). That makes the catalogue the one input from outside that decides
what QuillVille shows and, eventually, which file it looks for and runs. So
every field is validated before it is used (section 4.4):

* ``launcher_exe`` and each alias is a **bare file name** ending ``.exe``, with
  no separator, no drive and no ``..`` -- a catalogue cannot name a program to
  run, only a file name QuillVille then looks for inside the folder the app's
  own installer registered (or its portable folder).
* ``asset_prefix`` is letters, digits and hyphens; ``key`` is ``[a-z0-9]+``.
* every URL is ``https://``.
* ``release_repo``, for an app released from a repository of its own, is a
  ``Community-Access/<name>`` repository and nothing else; its
  ``asset_pattern`` is ``<prefix>-{version}-{kind}``, and its
  ``uninstall_key`` is an Inno Setup ``{<AppId>}_is1``.
* a ``schema`` this build does not know is refused outright.

**The merge** (section 4.3): a verified remote catalogue wins *field by field*
over the built-in one. A remote row that only carries ``summary`` changes the
summary and nothing else; a row only the remote knows is shown, provided it is
complete, and reported in :attr:`MergeResult.remote_only` so the window can
mark it **New** until it has been seen.

**The gates:** an app whose ``min_quillville`` (or the catalogue's own) is
newer than this QuillVille is listed but cannot be installed
(:func:`needs_newer_quillville`); an app whose house is dark -- one of its
signs (:mod:`.signs`) is missing, or it is held (``wave="held"``, or not on
the owner's :data:`~quill.core.quillville.roster.OFFERED` roster) -- is shown only in a
development build, with the signs it still lacks (:func:`visible_apps`).

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields, replace
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.quillville import update_notes as _notes
from quill.core.quillville.news_schema import (
    LEGACY_SHOW_IN,
    MAX_SUMMARY_LENGTH,
    MAX_TITLE_LENGTH,
    MessageTarget,
    known_entries,
    news_item_to_json,
    page_url,
    parse_message_fields,
)
from quill.core.versioning import sort_key

__all__ = [
    "APP_FIELDS",
    "REQUIRED_APP_FIELDS",
    "SCHEMA_VERSION",
    "AppEntry",
    "Catalogue",
    "CatalogueError",
    "MergeResult",
    "NewsItem",
    "RemoteCatalogue",
    "app_by_key",
    "catalogue_to_json",
    "effective_min_quillville",
    "https_url",
    "merge_catalogues",
    "needs_newer_quillville",
    "news_item_to_json",
    "parse_catalogue",
    "parse_remote_catalogue",
    "validate_app_field",
    "visible_apps",
]

#: The one schema this build reads. A catalogue with any other is refused.
SCHEMA_VERSION = 1


class CatalogueError(CodedError):
    """A catalogue (or one of its fields) is not something QuillVille may use."""

    code = "QUILL-QUILLVILLE-CATALOG-INVALID"


@dataclass(frozen=True, slots=True)
class AppEntry:
    """One app in the catalogue (``quillville-hub.md`` section 4.2)."""

    key: str
    name: str
    summary: str
    asset_prefix: str
    launcher_exe: str
    portable_dir: str
    uninstall_display_name: str
    description: str = ""
    tasks: tuple[str, ...] = ()
    category: str = ""
    order: int = 1000
    #: Every sign present and not held (:mod:`quill.core.quillville.signs`);
    #: computed by the catalogue builder, never typed by hand.
    lit: bool = False
    #: Why a dark house is dark, one short phrase each, for a development build.
    missing_signs: tuple[str, ...] = ()
    tag_key: str = ""
    launcher_aliases: tuple[str, ...] = ()
    ipc_slot: str = ""
    user_guide_url: str = ""
    min_quillville: str = "1.0.0"
    #: What ``python -m`` starts from a source checkout.
    module: str = ""
    #: Whether QuillVille offers Start with Windows for this app.
    supports_start_with_windows: bool = False
    #: The repository an app released from its own repository is released
    #: from (``Community-Access/perspective-meetings-windows``); "" for every
    #: app released from QUILL's (:mod:`.fetch`).
    release_repo: str = ""
    #: Such an app's download names: ``Perspective-Meetings-{version}-{kind}``,
    #: ``{kind}`` being ``setup.exe`` or ``portable.zip``.
    asset_pattern: str = ""
    #: The Uninstall subkey its installer writes (``{<AppId>}_is1``), found
    #: before any display name is compared (:mod:`.local`).
    uninstall_key: str = ""
    #: The first version whose releases are QuillVille news (What's New); ""
    #: lists none, so nothing from before QuillVille offered the app appears.
    whats_new_from: str = ""
    #: Each build's signed notes, newest first (:mod:`.update_notes`).
    release_notes: tuple[_notes.ReleaseNote, ...] = ()

    @property
    def launcher_names(self) -> tuple[str, ...]:
        """The launcher and every alias, the launcher first."""
        names = [self.launcher_exe]
        names.extend(alias for alias in self.launcher_aliases if alias not in names)
        return tuple(names)


@dataclass(frozen=True, slots=True)
class NewsItem:
    """One family announcement: news, a tip, a notice or an urgent message.

    ``kind``, ``target``, ``starts``, ``ends``, ``show_in`` and ``body`` are
    :mod:`.news_schema`'s; an item written before they existed is news, for
    everyone, for ever, shown in Family News and not in QuillVille. ``url`` is
    never empty: without one it is the message's own page (``page_url``).
    """

    id: str
    date: str
    title: str
    summary: str = ""
    url: str = ""
    kind: str = "news"
    target: MessageTarget = MessageTarget()
    starts: str = ""
    ends: str = ""
    show_in: tuple[str, ...] = LEGACY_SHOW_IN
    body: str = ""
    more_url: str = ""
    more_label: str = ""

    def shown_in(self, surface: str) -> bool:
        """Whether this item may be shown on *surface* (``news_schema.SURFACES``)."""
        return surface in self.show_in


@dataclass(frozen=True, slots=True)
class Catalogue:
    """A complete catalogue: every app whole."""

    apps: tuple[AppEntry, ...]
    news: tuple[NewsItem, ...] = ()
    schema: int = SCHEMA_VERSION
    generated_at: str = ""
    min_quillville: str = "1.0.0"


@dataclass(frozen=True, slots=True)
class RemoteCatalogue:
    """A verified remote catalogue before the merge.

    Each app is the *validated fields it carried*, nothing more, so the merge
    can let the remote win field by field without inventing the rest.
    """

    apps: tuple[Mapping[str, Any], ...]
    news: tuple[NewsItem, ...] | None
    schema: int
    generated_at: str
    min_quillville: str


@dataclass(frozen=True, slots=True)
class MergeResult:
    """The catalogue to show, and what the merge noticed."""

    catalogue: Catalogue
    #: Keys only the remote catalogue knows: the window marks them New.
    remote_only: frozenset[str] = frozenset()
    #: Remote rows that could not be used, each as "key: reason".
    dropped: tuple[str, ...] = ()


APP_FIELDS: tuple[str, ...] = tuple(item.name for item in fields(AppEntry))
REQUIRED_APP_FIELDS: frozenset[str] = frozenset({
    "key",
    "name",
    "summary",
    "asset_prefix",
    "launcher_exe",
    "portable_dir",
    "uninstall_display_name",
})

# -- validation -------------------------------------------------------------------

_KEY_RE = re.compile(r"^[a-z0-9]+$")
_SLOT_RE = re.compile(r"^[a-z0-9]*$")
_ASSET_PREFIX_RE = re.compile(r"^[A-Za-z0-9-]+$")
_EXE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()+-]*\.exe$", re.IGNORECASE)
_DIR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()+-]*$")
_MODULE_RE = re.compile(r"^quill[a-z0-9_]*(\.[a-z_][a-z0-9_]*)*$")
_VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}([-+.][0-9A-Za-z.+-]{1,40})?$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NEWS_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
#: Only the family's own organisation can be named as a release source.
_RELEASE_REPO_RE = re.compile(r"^Community-Access/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_ASSET_PATTERN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,59}-\{version\}-\{kind\}$")
_UNINSTALL_KEY_RE = re.compile(r"^\{[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}_is1$")
_SEPARATORS = ("/", "\\", ":")

#: Longest text each field may carry. Generous for prose, tight for names.
_TEXT_LIMITS: dict[str, int] = {
    "name": 80,
    "summary": MAX_SUMMARY_LENGTH,
    "title": MAX_TITLE_LENGTH,
    "description": 4000,
    "category": 40,
    "uninstall_display_name": 120,
}
_MAX_TASKS = 40
_MAX_TASK_LENGTH = 120
_MAX_ALIASES = 8
_MAX_MISSING_SIGNS = 12
_MAX_SIGN_LENGTH = 200
_MAX_APPS = 200
_MAX_NEWS = 100


def _text(name: str, value: object, *, allow_empty: bool) -> str:
    if not isinstance(value, str):
        raise CatalogueError(f"{name} must be text.")
    text = value.strip()
    if _CONTROL_RE.search(text):
        raise CatalogueError(f"{name} contains a control character.")
    if not text and not allow_empty:
        raise CatalogueError(f"{name} is empty.")
    limit = _TEXT_LIMITS.get(name, 4000)
    if len(text) > limit:
        raise CatalogueError(f"{name} is longer than {limit} characters.")
    return text


def _bare_exe(name: str, value: object) -> str:
    if not isinstance(value, str):
        raise CatalogueError(f"{name} must be text.")
    text = value.strip()
    if any(sep in text for sep in _SEPARATORS) or ".." in text:
        raise CatalogueError(f"{name} must be a bare file name, not a path: {text!r}.")
    if not _EXE_RE.fullmatch(text) or len(text) > 80:
        raise CatalogueError(f"{name} must be a file name ending .exe: {text!r}.")
    return text


def https_url(name: str, value: object, *, allow_empty: bool = True) -> str:
    """*value* as an ``https://`` URL with a host, or "" when empty is allowed."""
    if not isinstance(value, str):
        raise CatalogueError(f"{name} must be text.")
    text = value.strip()
    if not text and allow_empty:
        return ""
    if _CONTROL_RE.search(text) or " " in text or len(text) > 500:
        raise CatalogueError(f"{name} is not a usable address.")
    match = re.match(r"^https://([A-Za-z0-9.-]+)(:\d+)?(/.*)?$", text)
    if match is None:
        raise CatalogueError(f"{name} must be an https:// address: {text!r}.")
    return text


def _version(name: str, value: object) -> str:
    if not isinstance(value, str) or not _VERSION_RE.fullmatch(value.strip()):
        raise CatalogueError(f"{name} must be a version such as 1.0.0.")
    return value.strip()


def _boolean(name: str, value: object) -> bool:
    if not isinstance(value, bool):
        raise CatalogueError(f"{name} must be true or false.")
    return value


def validate_app_field(name: str, value: object) -> object:
    """The cleaned value of one app field, or :class:`CatalogueError`.

    Unknown field names are refused here; :func:`parse_remote_catalogue`
    skips them before asking, so a newer catalogue can add a field without
    breaking an older QuillVille.
    """
    if name == "key":
        if not isinstance(value, str) or not _KEY_RE.fullmatch(value) or len(value) > 40:
            raise CatalogueError("key must be lowercase letters and digits.")
        return value
    if name in ("tag_key", "ipc_slot"):
        if not isinstance(value, str) or not _SLOT_RE.fullmatch(value) or len(value) > 40:
            raise CatalogueError(f"{name} must be lowercase letters and digits.")
        return value
    if name == "asset_prefix":
        if not isinstance(value, str) or not _ASSET_PREFIX_RE.fullmatch(value) or len(value) > 60:
            raise CatalogueError("asset_prefix must be letters, digits and hyphens.")
        return value
    if name == "launcher_exe":
        return _bare_exe(name, value)
    if name == "launcher_aliases":
        if not isinstance(value, list | tuple) or len(value) > _MAX_ALIASES:
            raise CatalogueError("launcher_aliases must be a short list of file names.")
        return tuple(_bare_exe(name, item) for item in value)
    if name == "portable_dir":
        if not isinstance(value, str):
            raise CatalogueError("portable_dir must be text.")
        text = value.strip()
        if any(sep in text for sep in _SEPARATORS) or ".." in text or not _DIR_RE.fullmatch(text):
            raise CatalogueError(f"portable_dir must be a bare folder name: {text!r}.")
        return text
    if name in ("name", "summary", "uninstall_display_name"):
        return _text(name, value, allow_empty=False)
    if name in ("description", "category"):
        return _text(name, value, allow_empty=True)
    if name == "tasks":
        if not isinstance(value, list | tuple) or len(value) > _MAX_TASKS:
            raise CatalogueError(f"tasks must be a list of at most {_MAX_TASKS} phrases.")
        cleaned: list[str] = []
        for item in value:
            phrase = _text("tasks", item, allow_empty=False)
            if len(phrase) > _MAX_TASK_LENGTH:
                raise CatalogueError("a task phrase is too long.")
            cleaned.append(phrase)
        return tuple(cleaned)
    if name == "order":
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100000:
            raise CatalogueError("order must be a whole number.")
        return value
    if name in ("lit", "supports_start_with_windows"):
        return _boolean(name, value)
    if name == "missing_signs":
        if not isinstance(value, list | tuple) or len(value) > _MAX_MISSING_SIGNS:
            raise CatalogueError("missing_signs must be a short list of phrases.")
        signs: list[str] = []
        for item in value:
            phrase = _text("missing_signs", item, allow_empty=False)
            if len(phrase) > _MAX_SIGN_LENGTH:
                raise CatalogueError("a missing sign is too long.")
            signs.append(phrase)
        return tuple(signs)
    if name == "user_guide_url":
        return https_url(name, value)
    if name in ("min_quillville", "whats_new_from"):
        empty_ok = name == "whats_new_from" and value == ""
        return "" if empty_ok else _version(name, value)
    if name in ("release_repo", "asset_pattern", "uninstall_key"):
        pattern = {
            "release_repo": _RELEASE_REPO_RE,
            "asset_pattern": _ASSET_PATTERN_RE,
            "uninstall_key": _UNINSTALL_KEY_RE,
        }[name]
        if not isinstance(value, str) or (
            value and (".." in value or not pattern.fullmatch(value))
        ):
            raise CatalogueError(f"{name} is not one QuillVille can use: {value!r}.")
        return value
    if name == "release_notes":
        return _notes.parse_release_notes(value, CatalogueError)
    if name == "module":
        if not isinstance(value, str):
            raise CatalogueError("module must be text.")
        if value and (not _MODULE_RE.fullmatch(value) or len(value) > 100):
            raise CatalogueError(f"module must be a QUILL module name: {value!r}.")
        return value
    raise CatalogueError(f"unknown app field {name!r}.")


def _validated_patch(raw: Mapping[str, Any]) -> dict[str, Any]:
    """The known fields of one remote app row, each validated."""
    patch: dict[str, Any] = {}
    for name in APP_FIELDS:
        if name in raw:
            patch[name] = validate_app_field(name, raw[name])
    if "key" not in patch:
        raise CatalogueError("an app row has no key.")
    return patch


def _entry_from_fields(values: Mapping[str, Any]) -> AppEntry:
    missing = sorted(REQUIRED_APP_FIELDS - set(values))
    if missing:
        raise CatalogueError("missing " + ", ".join(missing) + ".")
    known = {name: values[name] for name in APP_FIELDS if name in values}
    return AppEntry(**known)


def _parse_news(raw: object) -> tuple[NewsItem, ...]:
    if not isinstance(raw, list) or len(raw) > _MAX_NEWS:
        raise CatalogueError("news must be a list.")
    items: list[NewsItem] = []
    for entry in known_entries(raw):  # a kind added later drops only its item
        if not isinstance(entry, dict):
            raise CatalogueError("a news item is not an object.")
        news_id = entry.get("id")
        if not isinstance(news_id, str) or not _NEWS_ID_RE.fullmatch(news_id):
            raise CatalogueError("a news item has no usable id.")
        date = entry.get("date")
        if not isinstance(date, str) or not _DATE_RE.fullmatch(date):
            raise CatalogueError(f"news {news_id}: date must be YYYY-MM-DD.")
        try:
            extra = parse_message_fields(entry)
        except ValueError as exc:
            raise CatalogueError(f"news {news_id}: {exc}") from exc
        items.append(
            NewsItem(
                id=news_id,
                date=date,
                title=_text("title", entry.get("title", ""), allow_empty=False),
                summary=_text("summary", entry.get("summary", ""), allow_empty=True),
                url=https_url("url", entry.get("url", "")) or page_url(news_id),
                kind=extra.kind,
                target=extra.target,
                starts=extra.starts,
                ends=extra.ends,
                show_in=extra.show_in,
                body=extra.body,
                more_url=https_url("more_url", entry.get("more_url", "")),
                more_label=extra.more_label,
            )
        )
    return tuple(items)


def _header(raw: object) -> tuple[dict[str, Any], int, str, str]:
    if not isinstance(raw, dict):
        raise CatalogueError("the catalogue is not a JSON object.")
    schema = raw.get("schema")
    if isinstance(schema, bool) or schema != SCHEMA_VERSION:
        raise CatalogueError(f"unknown catalogue schema {schema!r}.")
    generated = raw.get("generated_at", "")
    generated_at = _text("generated_at", generated, allow_empty=True)
    min_qv = _version("min_quillville", raw.get("min_quillville", "1.0.0"))
    return raw, SCHEMA_VERSION, generated_at, min_qv


def parse_remote_catalogue(raw: object) -> RemoteCatalogue:
    """Validate a (verified) remote catalogue without completing its rows.

    Refuses: anything that is not an object, an unknown ``schema``, a row
    without a key or with any invalid field, two rows with one key, and a
    malformed news list. Fields this build does not know are ignored.
    """
    data, schema, generated_at, min_qv = _header(raw)
    apps_raw = data.get("apps")
    if not isinstance(apps_raw, list) or len(apps_raw) > _MAX_APPS:
        raise CatalogueError("apps must be a list.")
    patches: list[Mapping[str, Any]] = []
    seen: set[str] = set()
    for row in apps_raw:
        if not isinstance(row, dict):
            raise CatalogueError("an app row is not an object.")
        patch = _validated_patch(row)
        if patch["key"] in seen:
            raise CatalogueError(f"app {patch['key']} is listed twice.")
        seen.add(patch["key"])
        patches.append(patch)
    news = _parse_news(data["news"]) if "news" in data else None
    return RemoteCatalogue(tuple(patches), news, schema, generated_at, min_qv)


def parse_catalogue(raw: object) -> Catalogue:
    """Parse a *complete* catalogue (the built-in one, or a published file).

    Every row must carry every required field. Raises :class:`CatalogueError`.
    """
    remote = parse_remote_catalogue(raw)
    apps = []
    for patch in remote.apps:
        try:
            apps.append(_entry_from_fields(patch))
        except CatalogueError as exc:
            raise CatalogueError(f"app {patch['key']}: {exc}") from exc
    return Catalogue(
        apps=tuple(apps),
        news=remote.news or (),
        schema=remote.schema,
        generated_at=remote.generated_at,
        min_quillville=remote.min_quillville,
    )


def merge_catalogues(builtin: Catalogue, remote: RemoteCatalogue | None) -> MergeResult:
    """The remote catalogue over the built-in one, field by field (section 4.3).

    * An app in both: every field the remote row carries wins; the rest come
      from the built-in row.
    * An app only the remote knows: used when the row is complete, and listed
      in ``remote_only``; an incomplete one is dropped with its reason.
    * An app only the built-in knows: kept. (A row is retired by publishing
      it with ``lit: false``, not by leaving it out, so a stale cache can
      never make an installed app vanish.)
    * News: the remote's list when it carries one, else the built-in's.

    The order is by ``order``, then name, whatever either side's list order.
    """
    if remote is None:
        return MergeResult(builtin)
    by_key: dict[str, AppEntry] = {app.key: app for app in builtin.apps}
    remote_only: set[str] = set()
    dropped: list[str] = []
    for patch in remote.apps:
        key = str(patch["key"])
        base = by_key.get(key)
        if base is not None:
            by_key[key] = replace(base, **{k: v for k, v in patch.items() if k != "key"})
            continue
        try:
            by_key[key] = _entry_from_fields(patch)
        except (CatalogueError, TypeError) as exc:
            dropped.append(f"{key}: {exc}")
            continue
        remote_only.add(key)
    apps = sorted(by_key.values(), key=lambda app: (app.order, app.name.lower()))
    news = remote.news if remote.news is not None else builtin.news
    merged = Catalogue(
        apps=tuple(apps),
        news=tuple(sorted(news, key=lambda item: item.date, reverse=True)),
        schema=SCHEMA_VERSION,
        generated_at=remote.generated_at or builtin.generated_at,
        min_quillville=remote.min_quillville,
    )
    return MergeResult(merged, frozenset(remote_only), tuple(dropped))


def effective_min_quillville(app: AppEntry, catalogue: Catalogue | None = None) -> str:
    """The QuillVille version *app* needs: its own, or the catalogue's if higher."""
    floor = catalogue.min_quillville if catalogue is not None else "0"
    return max(app.min_quillville, floor, key=sort_key)


def needs_newer_quillville(
    app: AppEntry, quillville_version: str, catalogue: Catalogue | None = None
) -> bool:
    """Whether this QuillVille is too old to install or update *app*."""
    return sort_key(effective_min_quillville(app, catalogue)) > sort_key(quillville_version)


def visible_apps(apps: Iterable[AppEntry], *, dev_build: bool | None = None) -> list[AppEntry]:
    """The apps to list: lit ones always, every one in a development build.

    ``dev_build`` defaults to :func:`quill.core.app_launcher.is_dev_build`, the
    family's one release gate.
    """
    if dev_build is None:
        from quill.core.app_launcher import is_dev_build

        dev_build = is_dev_build()
    return [app for app in apps if app.lit or dev_build]


def app_by_key(catalogue: Catalogue, key: str) -> AppEntry | None:
    """The app called *key*, or None."""
    return next((app for app in catalogue.apps if app.key == key), None)


def _app_to_json(app: AppEntry) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in fields(AppEntry):
        value = getattr(app, item.name)
        if item.name == "release_notes":
            value = _notes.release_notes_to_json(value)
        out[item.name] = list(value) if isinstance(value, tuple) else value
    return out


def catalogue_to_json(catalogue: Catalogue) -> dict[str, Any]:
    """The published shape of *catalogue* (without a signature)."""
    return {
        "schema": catalogue.schema,
        "generated_at": catalogue.generated_at,
        "min_quillville": catalogue.min_quillville,
        "apps": [_app_to_json(app) for app in catalogue.apps],
        "news": [news_item_to_json(item) for item in catalogue.news],
    }
