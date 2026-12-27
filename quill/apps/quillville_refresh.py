"""What QuillVille knows, and keeping it current: the catalogue, the computer, the releases.

``quillville-hub.md`` sections 4.3, 5, 8 and 11.

* **At once, then in the background.** The window opens on the catalogue it
  last verified (or the built-in one) and what this computer has, read
  before the first paint; the network is asked afterwards, on the task
  manager, and the answer lands on the UI thread through ``wx.CallAfter``.
* **Two calls, and only when allowed.** A check fetches the signed catalogue
  and the one shared releases listing (and, for an app released from a
  repository of its own, that repository's) -- on an explicit Refresh, or in the
  background only while Check for Updates Automatically is on. Safe Mode
  makes neither: QuillVille shows what it already knows and says so.
* **Nothing is a guess.** A catalogue that is refused, or a network that does
  not answer, leaves the list as it was and the status bar says it could not
  check; the releases are "not checked" rather than "up to date".
* **Quiet.** A background check says one thing only -- that updates are ready,
  once per version -- and Install Updates Automatically installs them for apps
  that are not running, then says what it did in one sentence.
* **New apps are news, on Refresh** (Jeff, 2026-12-26). An app offered for the
  first time is marked New in its Status cell until its row is selected, and
  the next Refresh (F5) leads with it -- "New in QuillVille: QUILL Scan. Scan
  paper and turn it into ..." -- in the catalogue's own summary, with the
  family's "something new arrived" cue. A background check only marks the
  row: it never says so (GATE-13), and the next Refresh still does. What has
  been offered is remembered in QuillVille's settings, seeded on the first
  check with everything offered then, so the apps already there are never new
  (:func:`quill.core.quillville.settings.seed_offered`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import wx

from quill.core.quillville.catalog import MergeResult
from quill.core.quillville.fetch import CatalogueCheck
from quill.core.quillville.local import LocalInstall

__all__ = [
    "CHECK_TIMER_MS",
    "LOCAL_REFRESH_SECONDS",
    "QuillVilleRefreshMixin",
    "RefreshOutcome",
    "new_apps_sentence",
]

#: How often the background timer asks whether a check is due (milliseconds).
CHECK_TIMER_MS = 10 * 60 * 1000
#: The least time between two reads of the computer when the window is activated.
LOCAL_REFRESH_SECONDS = 3.0


def _sentence(text: str) -> str:
    text = text.strip()
    return text if not text or text[-1] in ".!?" else f"{text}."


def new_apps_sentence(apps: list[Any]) -> str:
    """What Refresh leads with when apps appeared: each by name, then its summary.

    The summary is the catalogue's own one line, never words written here, so
    a new app is introduced the way its own page introduces it.
    """
    if not apps:
        return ""
    if len(apps) == 1:
        app = apps[0]
        return " ".join(
            part for part in (f"New in QuillVille: {app.name}.", _sentence(app.summary)) if part
        )
    names = [app.name for app in apps]
    joined = ", ".join(names[:-1]) + f" and {names[-1]}"
    lines = [f"{len(apps)} new apps: {joined}."]
    lines += [f"{app.name}: {_sentence(app.summary)}" for app in apps if app.summary.strip()]
    return " ".join(lines)


@dataclass(frozen=True, slots=True)
class RefreshOutcome:
    """What one refresh found, handed from the worker to the UI thread."""

    merge: MergeResult
    locals_by_key: dict[str, LocalInstall]
    check: CatalogueCheck | None = None
    payload: list[object] | None = None
    #: Why the releases could not be read; "" when they were (or were not asked).
    releases_problem: str = ""
    networked: bool = False
    quiet: bool = False


class QuillVilleRefreshMixin:
    """Loading and refreshing. Mixed into ``QuillVilleFrame``."""

    # -- loading -------------------------------------------------------------- #

    def _load_initial(self) -> None:
        """The cached (or built-in) catalogue and this computer, before the first paint."""
        merge = self._services.load_catalogue()  # type: ignore[attr-defined]
        locals_by_key = self._read_computer(merge)
        self._apply_outcome(RefreshOutcome(merge, locals_by_key, quiet=True))

    def _read_computer(self, merge: MergeResult) -> dict[str, LocalInstall]:
        from quill.core.quillville.local import resolve_all
        from quill.core.quillville.welcome import environment_for

        # The welcome's edition and each app's own choice ride on the environment.
        env = environment_for(self._settings, self._services.local_env())  # type: ignore[attr-defined]
        self._local_env = env
        return resolve_all(merge.catalogue.apps, env)

    # -- refreshing ------------------------------------------------------------ #

    def cmd_refresh(self) -> None:
        """View > Refresh: the app list and the releases, now, with one sentence at the end."""
        if self._safe_mode:  # type: ignore[attr-defined]
            self._refresh_local()
            self._announce(  # type: ignore[attr-defined]
                "Safe Mode: QuillVille does not go online. It shows the apps it already knows."
            )
            return
        self._start_refresh(quiet=False)

    def _start_refresh(self, *, quiet: bool) -> bool:
        """Check the network in the background; False when one is already running."""
        if self._refreshing or self._safe_mode:  # type: ignore[attr-defined]
            return False
        self._refreshing = True
        if not quiet:
            self._set_status("Checking the app list and the releases...")  # type: ignore[attr-defined]
        services = self._services  # type: ignore[attr-defined]

        def work(**_kw: Any) -> RefreshOutcome:
            check = services.check_catalogue()
            merge = services.load_catalogue(check.remote)
            payload: list[object] | None
            problem = ""
            try:
                payload = list(services.releases())
            except Exception as exc:  # noqa: BLE001 - offline is an answer, not a crash
                payload, problem = None, str(exc) or exc.__class__.__name__
            if payload is not None:
                from quill.core.quillville.fetch import release_repos

                # Apps released from their own repositories: one listing each,
                # marked with where it came from (fetch.fetch_external_releases).
                payload.extend(services.releases_from(release_repos(merge.catalogue.apps)))
            return RefreshOutcome(
                merge,
                self._read_computer(merge),
                check=check,
                payload=payload,
                releases_problem=problem,
                networked=True,
                quiet=quiet,
            )

        def done(_name: str, outcome: RefreshOutcome) -> None:
            self._refreshing = False
            self._apply_outcome(outcome)

        def failed(_name: str, error: BaseException) -> None:
            self._refreshing = False
            self._check_problem = "Could not check"
            self._refresh_status_cells()  # type: ignore[attr-defined]
            if not quiet:
                self._announce(f"Could not check the app list: {error}")  # type: ignore[attr-defined]
            else:
                self._drop_pending_installs()

        self._task_manager.submit(  # type: ignore[attr-defined]
            "quillville-refresh", work, on_success=done, on_failure=failed
        )
        return True

    def _refresh_local(self, *, select_key: str = "") -> None:
        """Read the computer again in the background (after an action, or on activation)."""
        import time

        self._last_local_read = time.monotonic()
        merge = self._merge

        def work(**_kw: Any) -> dict[str, LocalInstall]:
            return self._read_computer(merge)

        def done(_name: str, locals_by_key: dict[str, LocalInstall]) -> None:
            self._locals = locals_by_key
            self._rebuild(select_key=select_key)

        self._task_manager.submit("quillville-local", work, on_success=done)  # type: ignore[attr-defined]

    def _on_activate(self, event: Any) -> None:
        """Coming back to the window: what is running may have changed."""
        import time

        if event.GetActive() and not self._busy_keys():
            if time.monotonic() - getattr(self, "_last_local_read", 0.0) > LOCAL_REFRESH_SECONDS:
                self._refresh_local()
        event.Skip()

    # -- applying ---------------------------------------------------------------- #

    def _apply_outcome(self, outcome: RefreshOutcome) -> None:
        before = self._update_markers()
        self._merge = outcome.merge
        self._catalogue = outcome.merge.catalogue
        self._locals = outcome.locals_by_key
        sentence = ""
        if outcome.networked:
            check = outcome.check
            if outcome.payload is not None:
                self._payload = outcome.payload
                self._releases_checked = True
            if check is not None and check.status != "ok":
                self._check_problem = check.message
                sentence = check.message
            elif outcome.payload is None:
                self._check_problem = "Could not check for updates"
                sentence = "The app list was checked, but the releases could not be read."
            else:
                self._check_problem = ""
                self._settings.last_checked = self._services.now().isoformat(  # type: ignore[attr-defined]
                    timespec="seconds"
                )
                self._save_settings()  # type: ignore[attr-defined]
        self._rebuild()
        self._populate_news()  # type: ignore[attr-defined]
        if not outcome.networked:
            return
        if outcome.payload is not None:
            self.run_pending_installs()  # type: ignore[attr-defined]  # the welcome's first apps
        else:
            self._drop_pending_installs()
        fresh = self._update_markers() - before - self._announced_updates
        self._announced_updates |= fresh
        if not outcome.quiet:
            # Only a check that read the releases, with no problem to say, tells of new apps:
            # one told over a problem would be lost, never said again.
            fresh_apps = (
                self._take_new_apps() if outcome.payload is not None and not sentence else []
            )
            said = self._refresh_sentence(sentence, fresh_apps)
            if fresh_apps and not sentence:
                from quill.core.sound_events import SoundEvent

                # The family's "something new arrived" cue (Cast's new episodes),
                # with the words, through the announcement service: braille too.
                self._announce(said, sound=SoundEvent.CAST_NEW_EPISODES)  # type: ignore[attr-defined]
            else:
                self._announce(said)  # type: ignore[attr-defined]
        elif fresh and not self._auto_install_due():
            self._announce(self._updates_sentence())  # type: ignore[attr-defined]
        if outcome.quiet and self._auto_install_due():
            self._install_updates_automatically()  # type: ignore[attr-defined]

    def _drop_pending_installs(self) -> None:
        """An Install that waited for the releases: they could not be read, so say so."""
        pending = list(getattr(self, "_pending_installs", []))
        if not pending:
            return
        self._pending_installs = []
        self._announce(  # type: ignore[attr-defined]
            "Could not check for a version to install. Check the connection, then try again."
        )

    def _rebuild(self, *, select_key: str = "") -> None:
        """Rows from what is known now, then the list, the pages and the status bar."""
        from quill.apps.quillville_model import build_rows
        from quill.core.quillville.builtin import current_quillville_version
        from quill.core.quillville.fetch import index_releases, unread_app_keys

        env = getattr(self, "_local_env", None)
        portable = False
        if env is not None:
            portable = env.portable if env.default_portable is None else env.default_portable
        releases = (
            index_releases(self._catalogue.apps, self._payload, portable=portable)
            if self._payload is not None
            else {}
        )
        # Each app takes its own edition's download where it has one (actions.choose_release).
        if self._payload is not None and env is not None:
            from quill.core.quillville.actions import release_edition_portable
            from quill.core.quillville.fetch import app_releases

            for app in self._catalogue.apps:
                local = self._locals.get(app.key)
                if local is None:
                    continue
                own = release_edition_portable(local, env)
                if own != portable:
                    releases[app.key] = app_releases(
                        app, self._catalogue.apps, self._payload, portable=own
                    )
                if own and not local.installed and not releases.get(app.key):
                    # No portable edition to take: list the installer, which Install
                    # offers only by asking first (edition_fallback, qv2.md).
                    releases[app.key] = app_releases(
                        app, self._catalogue.apps, self._payload, portable=False
                    )
        services = self._services  # type: ignore[attr-defined]
        unread = unread_app_keys(self._catalogue.apps, self._payload)
        self._rows = build_rows(
            self._catalogue,
            self._locals,
            releases,
            quillville_version=current_quillville_version(),
            releases_checked=self._releases_checked,
            working=self._working,
            new_keys=self._new_keys,
            dev_build=services.dev_build(),
            source_mode=env is not None and not env.frozen,
            prereleases_for=services.prereleases_for,
            unread=unread,
        )
        from quill.apps.quillville_model import lost_sign_sentences

        self._lost_sentences = lost_sign_sentences(
            self._catalogue,
            self._locals,
            releases,
            releases_checked=self._releases_checked,
            prereleases_for=services.prereleases_for,
            unread=unread,
        )
        self._mark_new_rows()
        self._populate_list(select_key=select_key)  # type: ignore[attr-defined]
        self._populate_releases()  # type: ignore[attr-defined]
        self._update_tray_name()

    # -- new apps ------------------------------------------------------------------ #

    def _offered_keys(self) -> frozenset[str]:
        """The apps offered now: listed, and not dark (a dark house offers nothing)."""
        return frozenset(row.key for row in getattr(self, "_rows", []) if not row.dark)

    def _mark_new_rows(self) -> None:
        """Seed what has been offered, then mark each newly offered row New.

        Seeded only from rows whose releases were read: before that a house's
        signs are not known, and seeding from a guess would make the first real
        check call an old app new. Silent: the Status cell carries the word.
        """
        from dataclasses import replace

        from quill.core.quillville.settings import new_app_keys, seed_offered

        settings = self._settings  # type: ignore[attr-defined]
        offered = self._offered_keys()
        if self._releases_checked and seed_offered(settings, offered):
            self._save_settings()  # type: ignore[attr-defined]
        self._new_keys = new_app_keys(settings, offered)
        self._rows = [
            row
            if row.is_new == (row.key in self._new_keys)
            else replace(row, is_new=row.key in self._new_keys)
            for row in self._rows
        ]

    def _take_new_apps(self) -> list[Any]:
        """The apps offered that nobody has told this person about: now told."""
        from quill.core.quillville.settings import mark_offered, unannounced_app_keys

        settings = self._settings  # type: ignore[attr-defined]
        fresh = unannounced_app_keys(settings, self._offered_keys())
        if not fresh:
            return []
        if mark_offered(settings, fresh):
            self._save_settings()  # type: ignore[attr-defined]
        return [row.app for row in self._rows if row.key in fresh]

    # -- sentences ---------------------------------------------------------------- #

    def _update_markers(self) -> set[tuple[str, str]]:
        return {
            (row.key, row.status.available_version)
            for row in getattr(self, "_rows", [])
            if row.status.can_update
        }

    def _updates_sentence(self) -> str:
        names = [row.app.name for row in self._rows if row.status.can_update]
        if not names:
            return "Every installed app is up to date."
        if len(names) == 1:
            return f"An update is ready for {names[0]}."
        joined = ", ".join(names[:-1]) + f" and {names[-1]}"
        return f"{len(names)} updates are ready: {joined}."

    def _refresh_sentence(self, problem: str, fresh_apps: list[Any] | None = None) -> str:
        if problem:
            return problem
        # A house that lost a sign is said here, at the end of the Refresh the
        # listener asked for, and never by a background check (GATE-13).
        lost = " ".join(getattr(self, "_lost_sentences", []))
        parts = (
            new_apps_sentence(fresh_apps or []),
            "The app list is up to date.",
            self._updates_sentence(),
            lost,
        )
        return " ".join(part for part in parts if part)

    # -- the background check ------------------------------------------------------- #

    def _start_check_timer(self) -> None:
        if self._safe_mode:  # type: ignore[attr-defined]
            return
        timer = wx.Timer(self.frame)  # type: ignore[attr-defined]
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._background_check(), timer)  # type: ignore[attr-defined]
        timer.Start(CHECK_TIMER_MS)
        self._check_timer = timer

    def _check_due(self) -> bool:
        settings = self._settings  # type: ignore[attr-defined]
        if self._safe_mode or not settings.check_automatically:  # type: ignore[attr-defined]
            return False
        return bool(
            self._app_update_check_due(  # type: ignore[attr-defined]
                settings.last_checked, interval_hours=settings.check_interval_hours
            )
        )

    def _background_check(self) -> bool:
        """The timer, and the start: a quiet check when one is due.

        Also whenever this session has no release listing yet, whatever the
        interval says: the listing is not kept between sessions, so a restart
        inside the interval left every app that is not installed reading
        "Could not check for a version to install" with Install dimmed until
        F5 (QuillVille 1.0.0+1). Still only while checks are on; with them
        off, Install reads the listing itself (``cmd_install_app``).
        """
        settings = self._settings  # type: ignore[attr-defined]
        owed = (
            not self._releases_checked  # type: ignore[attr-defined]
            and settings.check_automatically
            and not self._safe_mode  # type: ignore[attr-defined]
        )
        if not owed and not self._check_due():
            return False
        return self._start_refresh(quiet=True)

    def _auto_install_due(self) -> bool:
        settings = self._settings  # type: ignore[attr-defined]
        return bool(settings.install_automatically and not self._safe_mode)  # type: ignore[attr-defined]

    # -- the tray --------------------------------------------------------------------- #

    def _update_tray_name(self) -> None:
        icon = getattr(self, "_tray_icon", None)
        if icon is None:
            return
        art = self._app_icon or wx.ArtProvider.GetIcon(  # type: ignore[attr-defined]
            wx.ART_INFORMATION, wx.ART_OTHER, (16, 16)
        )
        try:
            icon.SetIcon(art, f"QuillVille - {self.updates_cell()}")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - a tooltip is never worth a failure
            pass
