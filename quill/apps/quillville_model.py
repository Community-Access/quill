"""QuillVille's rows, filters and search, with the window taken out.

Everything the Apps, What's New and Notifications pages show is computed here from what
the core resolved (:mod:`quill.core.quillville`): the catalogue, what is on this
computer, the one releases listing, the actions in progress and the apps not
yet seen. The window (:mod:`quill.apps.quillville_view`) only puts it on screen,
so the behaviour is testable without one.

:class:`QuillVilleServices` is every way QuillVille reaches outside its own
process -- the data folder, the computer, the network, the browser and the
clock -- each replaceable, so a test builds the real frame over a fake world
and nothing touches the registry, the network or a real installer.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from quill.core.quillville.actions import ActionEnvironment, default_action_environment
from quill.core.quillville.catalog import AppEntry, Catalogue, MergeResult, RemoteCatalogue
from quill.core.quillville.fetch import AppRelease, CatalogueCheck, latest_release
from quill.core.quillville.finder import FinderMatch, filter_by_name, find_apps
from quill.core.quillville.local import LocalEnvironment, LocalInstall
from quill.core.quillville.state import AppState, AppStatus, resolve_state
from quill.core.quillville.update_notes import UpdateNote

__all__ = [
    "FILTERS",
    "AppRow",
    "Filter",
    "QuillVilleServices",
    "ReleaseRow",
    "build_rows",
    "count_installed",
    "count_updates",
    "filter_rows",
    "last_checked_text",
    "lost_sign",
    "lost_sign_sentences",
    "recent_releases",
    "search_rows",
    "selected_row_help",
    "update_notes_text",
]

#: The View menu's four lists.
Filter = Literal["all", "installed", "updates", "not_installed"]
FILTERS: dict[Filter, str] = {
    "all": "All apps",
    "installed": "Installed apps",
    "updates": "Apps with an update",
    "not_installed": "Apps not installed",
}

#: QuillVille does not list itself: it updates itself from Help > Check for
#: Updates, as every app does (quillville-hub.md section 9).
SELF_KEY = "quillville"


def _default_releases() -> list[object]:
    from quill.core.quillville.fetch import fetch_releases_payload

    return fetch_releases_payload()


def _default_prereleases(app_key: str) -> bool:
    """Whether this person's release channel for *app_key* includes pre-releases."""
    try:
        from quill.core.updater.channels import includes_prereleases, state_for

        return bool(includes_prereleases(state_for(app_key)))
    except Exception:  # noqa: BLE001 - an unreadable channel file is the stable channel
        return False


def _default_open_url(url: str) -> bool:
    import webbrowser

    return bool(webbrowser.open(url))


def _default_dev_build() -> bool:
    from quill.core.app_launcher import is_dev_build

    return bool(is_dev_build())


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class QuillVilleServices:
    """Every door QuillVille opens onto the computer and the network."""

    data_dir: Path
    local_env: Callable[[], LocalEnvironment]
    action_env: ActionEnvironment = field(default_factory=default_action_environment)
    #: ``(url) -> bytes`` for the catalogue; None is the real HTTPS GET.
    catalogue_getter: Callable[[str], bytes] | None = None
    #: ``() -> str`` the public key; None is the family's feed key.
    public_key: Callable[[], str] | None = None
    #: Fetch, verify and cache the catalogue; None is :func:`fetch.check_catalogue`.
    check: Callable[[], CatalogueCheck] | None = None
    #: The catalogue to show over a verified remote one (or the cache when None);
    #: None is :func:`fetch.load_catalogue`.
    load: Callable[[RemoteCatalogue | None], MergeResult] | None = None
    releases: Callable[[], list[object]] = _default_releases
    #: The listings of the repositories apps released from their own are on
    #: (``AppEntry.release_repo``); None is :func:`fetch.fetch_external_releases`
    #: when :attr:`releases` is the real listing, and nothing when a caller
    #: gave its own (that listing is then the whole answer).
    external_releases: Callable[[Sequence[str]], list[object]] | None = None
    prereleases_for: Callable[[str], bool] = _default_prereleases
    open_url: Callable[[str], bool] = _default_open_url
    dev_build: Callable[[], bool] = _default_dev_build
    now: Callable[[], datetime] = _now
    #: Backup sources; None is every app's real settings (backup.default_sources).
    backup_sources: Sequence[Any] | None = None

    def releases_from(self, repos: Sequence[str]) -> list[object]:
        """The releases of the apps released from their own repositories. Never raises."""
        if not repos:
            return []
        if self.external_releases is not None:
            return list(self.external_releases(repos))
        if self.releases is not _default_releases:
            return []
        from quill.core.quillville.fetch import fetch_external_releases

        return fetch_external_releases(repos)

    def check_catalogue(self) -> CatalogueCheck:
        if self.check is not None:
            return self.check()
        from quill.core.quillville.fetch import check_catalogue

        return check_catalogue(
            self.data_dir, getter=self.catalogue_getter, public_key=self.public_key
        )

    def load_catalogue(self, remote: RemoteCatalogue | None = None) -> MergeResult:
        if self.load is not None:
            return self.load(remote)
        from quill.core.quillville.fetch import load_catalogue

        return load_catalogue(self.data_dir, remote=remote, public_key=self.public_key)

    @classmethod
    def real(cls, data_dir: Path | None = None) -> QuillVilleServices:
        """The real computer and the real network."""
        from quill.core.paths import app_data_dir
        from quill.core.quillville.local import default_environment

        folder = data_dir if data_dir is not None else app_data_dir()
        return cls(data_dir=folder, local_env=lambda: default_environment(folder))


@dataclass(frozen=True, slots=True)
class AppRow:
    """One row of the app list."""

    app: AppEntry
    status: AppStatus
    local: LocalInstall
    latest: AppRelease | None
    releases: tuple[AppRelease, ...]
    is_new: bool = False
    #: Whether this person's release channel for the app offers pre-releases.
    prereleases: bool = False
    #: Why this house is dark: "" when lit; "not released" (a development build
    #: listing a house the signs have not lit) or "not offered" (a lit house
    #: that lost a sign on this computer's last check).
    dark: str = ""

    @property
    def key(self) -> str:
        return self.app.key

    @property
    def status_cell(self) -> str:
        """The Status column: the state, with New first and an update a running app has."""
        text = self.status.state.label
        if self.status.state is AppState.RUNNING and self.status.update_available:
            text = "Running, update available"
        if self.dark:
            text = f"{text}, {self.dark}"
        return f"New, {text[:1].lower()}{text[1:]}" if self.is_new else text

    @property
    def has_update(self) -> bool:
        return self.status.update_available or self.status.state is AppState.UPDATE_AVAILABLE

    def update_notes(self) -> list[UpdateNote]:
        """Each version newer than the installed one on this channel, with its signed notes."""
        from quill.core.quillville.update_notes import update_notes

        installed = self.status.installed_version if self.local.installed else ""
        return update_notes(
            self.releases, self.app.release_notes, installed, include_prereleases=self.prereleases
        )

    @property
    def installed_cell(self) -> str:
        if not self.local.installed:
            return "No"
        return self.status.installed_version or "Unknown version"

    def available_cell(self, releases_checked: bool) -> str:
        if self.status.available_version:
            return self.status.available_version
        return "None published" if releases_checked else "Not checked"

    @property
    def cells(self) -> tuple[str, str, str]:
        return (self.app.name, self.status_cell, self.installed_cell)


def lost_sign(app: AppEntry, latest: AppRelease | None, *, releases_checked: bool) -> str:
    """The sign a lit house lost on this computer's check; "" when it lost none.

    ``qv.md`` section 3: QuillVille checks the signs it can see from here --
    the release is still in the listing for this edition, and it carries a
    published digest -- and a house that lost one goes dark until it is back.
    Nothing is concluded from a listing that could not be read.
    """
    from quill.core.quillville.signs import LOST_DOWNLOAD, LOST_VERIFICATION

    if not app.lit or not releases_checked:
        return ""
    if latest is None:
        return LOST_DOWNLOAD
    if not latest.digest.strip():
        return LOST_VERIFICATION
    return ""


def _darken(status: AppStatus, sentence: str) -> AppStatus:
    """*status* with nothing offered to download: what is installed stays usable."""
    from dataclasses import replace

    action = status.primary_action if status.primary_action == "open" else "none"
    return replace(
        status,
        status=sentence,
        primary_action=action,
        can_install=False,
        can_update=False,
        can_repair=False,
        update_available=False,
    )


def build_rows(
    catalogue: Catalogue,
    locals_by_key: dict[str, LocalInstall],
    releases_by_key: dict[str, tuple[AppRelease, ...]],
    *,
    quillville_version: str,
    releases_checked: bool,
    working: dict[str, str],
    new_keys: frozenset[str],
    dev_build: bool,
    source_mode: bool,
    prereleases_for: Callable[[str], bool],
    unread: frozenset[str] = frozenset(),
) -> list[AppRow]:
    """Every visible app as a row, in catalogue order. Pure.

    A house is on the street when its signs lit it (``AppEntry.lit``). One that
    lost a sign on this check (:func:`lost_sign`) goes dark: it leaves the list
    unless it is installed, which keeps working and says in one sentence why
    nothing is offered. A development build lists every house, and a dark one
    says which signs it still lacks -- the family's release checklist.

    *unread* names the apps whose own repository's listing could not be read
    on this check: they are "not checked", never "nothing published".
    """
    from quill.core.quillville.catalog import needs_newer_quillville, visible_apps
    from quill.core.quillville.signs import lost_sign_sentence

    rows: list[AppRow] = []
    for app in visible_apps(catalogue.apps, dev_build=dev_build):
        if app.key == SELF_KEY:
            continue
        local = locals_by_key.get(app.key) or LocalInstall(app.key, "none")
        releases = releases_by_key.get(app.key, ())
        prereleases = prereleases_for(app.key)
        latest = latest_release(releases, include_prereleases=prereleases)
        checked = releases_checked and app.key not in unread
        status = resolve_state(
            app,
            local,
            latest,
            needs_newer_quillville=needs_newer_quillville(app, quillville_version, catalogue),
            releases_checked=checked,
            working=working.get(app.key, ""),
            source_mode=source_mode,
        )
        dark = ""
        lost = lost_sign(app, latest, releases_checked=checked)
        if lost:
            if not (local.installed or dev_build):
                continue
            status = _darken(status, lost_sign_sentence(app.name, lost, installed=local.installed))
            dark = "not offered"
        elif not app.lit:
            missing = "; ".join(app.missing_signs) or "its signs could not be read"
            status = _with_sentence(status, f"{status.status} Not released. Missing: {missing}.")
            dark = "not released"
        rows.append(
            AppRow(app, status, local, latest, releases, app.key in new_keys, prereleases, dark)
        )
    return rows


def lost_sign_sentences(
    catalogue: Catalogue,
    locals_by_key: dict[str, LocalInstall],
    releases_by_key: dict[str, tuple[AppRelease, ...]],
    *,
    releases_checked: bool,
    prereleases_for: Callable[[str], bool],
    unread: frozenset[str] = frozenset(),
) -> list[str]:
    """One sentence for each lit house that lost a sign on this check, listed or not.

    What an explicit Refresh says at its end: a house that left the list is
    otherwise silent about leaving (``qv.md`` section 3).
    """
    from quill.core.quillville.signs import lost_sign_sentence

    sentences: list[str] = []
    for app in catalogue.apps:
        if app.key == SELF_KEY:
            continue
        latest = latest_release(
            releases_by_key.get(app.key, ()), include_prereleases=prereleases_for(app.key)
        )
        lost = lost_sign(app, latest, releases_checked=releases_checked and app.key not in unread)
        if lost:
            local = locals_by_key.get(app.key)
            installed = bool(local is not None and local.installed)
            sentences.append(lost_sign_sentence(app.name, lost, installed=installed))
    return sentences


def _with_sentence(status: AppStatus, sentence: str) -> AppStatus:
    """*status* saying *sentence* instead."""
    from dataclasses import replace

    return replace(status, status=sentence)


def _wanted(row: AppRow, which: Filter) -> bool:
    if which == "installed":
        return row.local.installed
    if which == "updates":
        return row.has_update
    if which == "not_installed":
        return not row.local.installed
    return True


def filter_rows(rows: Sequence[AppRow], which: Filter) -> list[AppRow]:
    """The rows the View menu's choice shows."""
    return [row for row in rows if _wanted(row, which)]


def search_rows(rows: Sequence[AppRow], query: str) -> tuple[list[AppRow], FinderMatch | None]:
    """What "What do you want to do?" leaves in the list, best first, and the best match.

    The finder's ranked answers come first (by task phrases and summaries,
    offline), then every other app whose *name* matches -- so the box is also
    an ordinary search. An empty query leaves the list as it was.
    """
    if not query.strip():
        return list(rows), None
    by_key = {row.key: row for row in rows}
    apps = [row.app for row in rows]
    matches = find_apps(query, apps)
    ordered: list[AppRow] = [by_key[match.app_key] for match in matches if match.app_key in by_key]
    seen = {row.key for row in ordered}
    for app in filter_by_name(query, apps):
        if app.key not in seen:
            ordered.append(by_key[app.key])
            seen.add(app.key)
    best = matches[0] if matches else None
    return ordered, best


def count_installed(rows: Sequence[AppRow]) -> int:
    return sum(1 for row in rows if row.local.installed)


def count_updates(rows: Sequence[AppRow]) -> int:
    return sum(1 for row in rows if row.status.can_update)


@dataclass(frozen=True, slots=True)
class ReleaseRow:
    """One line of the What's New page."""

    app_name: str
    release: AppRelease

    @property
    def date(self) -> str:
        return self.release.published_at[:10] or "Date not given"

    @property
    def notes(self) -> str:
        heading = f"{self.app_name} {self.release.version}, published {self.date}."
        body = self.release.notes or "No notes were published with this release."
        return f"{heading}\n\n{body}"


def is_whats_new(app: AppEntry, version: str) -> bool:
    """Whether *version* of *app* is QuillVille news (the What's New page).

    Only an app the catalogue tagged with ``whats_new_from`` has any, and only
    from that version on: the version QuillVille first offered it at. A
    pre-release of that version counts (Beta), judged on its numbers alone.
    So Weather 3.0.x, or any release of an app QuillVille does not offer, can
    never appear as news.
    """
    import re

    from quill.core.versioning import sort_key

    floor = app.whats_new_from.strip()
    if not floor:
        return False

    def numbers(text: str) -> str:
        return re.split(r"[-+]", text.strip(), maxsplit=1)[0]

    try:
        return sort_key(numbers(version)) >= sort_key(numbers(floor))
    except Exception:  # noqa: BLE001 - a version nobody can read is not news
        return False


def recent_releases(rows: Sequence[AppRow], *, limit: int = 60) -> list[ReleaseRow]:
    """The offered apps' releases on this person's channels, newest first.

    *rows* are the listed (offered) apps; of those, only the releases
    :func:`is_whats_new` keeps.
    """
    found: list[ReleaseRow] = []
    seen: set[tuple[str, str]] = set()
    for row in rows:
        for release in row.releases:
            if release.prerelease and not row.prereleases:
                continue
            if not is_whats_new(row.app, release.version):
                continue
            marker = (row.key, release.version)
            if marker in seen:
                continue
            seen.add(marker)
            found.append(ReleaseRow(row.app.name, release))
    found.sort(key=lambda item: (item.release.published_at, item.app_name), reverse=True)
    return found[:limit]


def update_notes_text(row: AppRow, *, releases_checked: bool) -> str:
    """The Apps page's Update notes box for *row* (``quillville-hub.md`` 4.2a).

    With an update waiting, its notes. Otherwise the box says *why* there are
    none, because a bare "no update is waiting" read as a contradiction beside
    Release Notes, which lists every version of an app that is not installed
    (Jeff, 2026-12-23): not installed, up to date, or newer only on a channel
    this app does not follow, or published but not offered here.
    """
    from quill.core.quillville.update_notes import format_update_notes, update_notes

    if not releases_checked:
        return (
            "QuillVille has not been able to read the releases yet, so what an update "
            "changes is not known. Refresh, on the View menu, tries again."
        )
    name = row.app.name
    notes = row.update_notes()
    if not row.local.installed:
        if not notes:
            return f"{name} is not on this computer, and no release of it is published yet."
        return (
            f"{name} is not on this computer, so there is no update to show here. "
            "Release Notes lists what every version changed, newest first."
        )
    if row.has_update and notes:
        return format_update_notes(notes)
    installed = row.status.installed_version or "the version on this computer"
    if notes:
        reason = row.status.status.strip()
        return (
            f"{name} {notes[0].version} is published, but QuillVille is not offering it "
            f"as an update to {installed} here. {reason}"
        ).strip()
    if not row.prereleases:
        beta = update_notes(
            row.releases,
            row.app.release_notes,
            row.status.installed_version,
            include_prereleases=True,
        )
        if beta:
            return (
                f"{name} {installed} is up to date on Stable. A Beta test build, "
                f"{beta[0].version}, is newer; Release Channel for This App puts {name} "
                "on Beta if you want test builds."
            )
    return f"{name} {installed} is up to date: nothing newer is published."


def selected_row_help(row: AppRow | None, *, releases_checked: bool) -> str:
    """F1 on the app list: the selected row's four columns, and what Enter does.

    Asked only when F1 is pressed (``app_context_help.set_selection_help``), so
    arrowing the list says nothing new (GATE-13).
    """
    if row is None:
        return ""
    name = row.app.name
    lines = [
        f"The selected app: {name}.",
        f"Status: {row.status_cell}.",
        f"Installed, the version on this computer: {row.installed_cell}.",
        f"Available, the newest version published on its release channel: "
        f"{row.available_cell(releases_checked)}.",
    ]
    if row.status.can_open:
        lines.append(f"Enter opens {name}.")
    elif row.status.can_install:
        lines.append(
            f"Enter does not open {name}, because it is not installed; the Install button gets it."
        )
    else:
        lines.append(f"Enter cannot open {name} right now.")
    return " ".join(lines)


def app_cell(row: AppRow | None) -> str:
    """The status bar's App cell: the selected app, its version here and its state.

    "Quill Weather 3.2.0, up to date"; "Quill Weather 3.2.0, update 3.2.1
    available"; "QUILL Player, not installed". "" with nothing selected, which
    leaves the cell out of the row.
    """
    if row is None:
        return ""
    status = row.status
    name = row.app.name
    installed = status.installed_version if row.local.installed else ""
    lead = f"{name} {installed}" if installed else name
    if status.state is AppState.WORKING:
        doing = status.status.removeprefix("Working:").strip().rstrip(".")
        return f"{lead}, {doing or 'working'}"
    if not row.local.installed:
        if status.state is AppState.NEEDS_NEWER_QUILLVILLE:
            return f"{name}, not installed, needs a newer QuillVille"
        return f"{name}, not installed"
    if status.update_available and status.available_version:
        return f"{lead}, update {status.available_version} available"
    if status.update_available:
        return f"{lead}, update available"
    if status.available_version:
        return f"{lead}, up to date"
    return f"{lead}, installed"


def last_checked_text(last_checked: str, problem: str, *, now: datetime | None = None) -> str:
    """The status bar's third cell: when the list was last checked, or that it could not be."""
    if problem:
        return problem
    if not last_checked:
        return "Not checked yet"
    try:
        when = datetime.fromisoformat(last_checked)
    except ValueError:
        return "Not checked yet"
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    local = when.astimezone()
    today = (now or datetime.now(UTC)).astimezone().date()
    clock = local.strftime("%H:%M")
    if local.date() == today:
        return f"Checked today at {clock}"
    return f"Checked {local.strftime('%Y-%m-%d')} at {clock}"
