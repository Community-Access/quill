"""Wiring the station catalog into the running app (host-taking functions).

Everything decided lives in ``quill/core/radio/catalog``; this is the layer
that knows about the app: where the profile is, when the minute tick fires,
which preference gates which layer, and what gets spoken. Same shape as
``schedule_wake_ui`` and ``settings_commands``.

The gating rules, stated once:

- ``catalog_enabled`` off means **off**: no store opened, no reads, no
  refresh of any layer, live browsing exactly as the 2.x releases did it.
- Safe Mode refreshes nothing, ever. Reading the local catalog is permitted -
  it is local data, exactly like favorites.
- A branch hidden in Choose Browse Sources is neither served nor refreshed.
- Every automatic announcement only speaks when something changed; a manual
  refresh always answers, because the listener asked.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

#: Startup refresh is skipped when the catalog is younger than this.
_STARTUP_FLOOR_SECONDS = 6 * 3600

# pause() invalidates queued work, but a previous generation can still be
# finishing a page. Serialize writers on workers only, never on the UI thread.
_WRITE_LOCK = threading.Lock()
_OPEN_LOCK = threading.Lock()


def catalog_for(host: Any) -> Any:
    """The host's CatalogStore, made on first use; None when disabled.

    Import of the seed happens lazily here too, off the UI thread's critical
    path (callers reach this from task-manager work), so first launch pays
    the 1.2 s decompress exactly once and never blocks the window.
    """
    if not bool(getattr(host._radio_history, "catalog_enabled", True)):
        return None
    store = getattr(host, "_radio_catalog", None)
    if store is not None:
        return store
    # A status read and startup can both be the first user. Let only one
    # import the seed. A foreground browse must never wait for that import.
    if not _OPEN_LOCK.acquire(blocking=threading.current_thread() is not threading.main_thread()):
        return None
    try:
        store = getattr(host, "_radio_catalog", None)
        if store is not None:
            return store
        # machine_local_dir, not app_data_dir: the catalog is megabytes of
        # regenerable rows, and a synced custom data folder should not carry
        # it between machines -- each machine keeps (and refreshes) its own.
        from quill.core.paths import machine_local_dir
        from quill.core.radio.catalog.store import CatalogStore

        store = CatalogStore(machine_local_dir())
        _ensure_seeded(store)
        host._radio_catalog = store
        return store
    except Exception:  # noqa: BLE001 - no catalog means live browsing, not a crash
        logger.debug("Catalog unavailable; browsing live.", exc_info=True)
        return None
    finally:
        _OPEN_LOCK.release()


def _ensure_seeded(store: Any) -> None:
    """Import the packaged seed when the profile has no catalog (or an older
    lineage). A missing seed is fine: the first refresh builds from live."""
    from quill.core.radio.catalog import SeedMissingError
    from quill.core.radio.catalog.seed import import_seed

    try:
        import_seed(store)
    except SeedMissingError:
        pass  # dev checkout / seedless build: refresh will populate
    except Exception:  # noqa: BLE001
        logger.warning("Catalog seed import failed; continuing live.", exc_info=True)


def shutdown(host: Any) -> None:
    pause(host)
    store = getattr(host, "_radio_catalog", None)
    if store is not None:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass


def pause(host: Any) -> None:
    """Invalidate automatic catalog work while a disabled profile preserves state."""
    host._catalog_refresh_generation = int(getattr(host, "_catalog_refresh_generation", 0) or 0) + 1
    host._catalog_refresh_running = False


# -- refresh scheduling --------------------------------------------------------


def _visible_source_ids(host: Any) -> set[str]:
    from quill.core.radio import browse_sources

    enabled = getattr(host._radio_history, "browse_sources_enabled", None)
    return {node_id for node_id, _label in browse_sources.visible_roots(enabled)}


def _enabled_spec_ids(host: Any) -> set[str]:
    from quill.core.radio.catalog.sources import enabled_spec_ids

    return enabled_spec_ids(_visible_source_ids(host))


def maybe_refresh_on_tick(host: Any) -> None:
    """Called from the radio minute tick: refresh the single most overdue
    source when the cadence says so. A trickle, never a burst."""
    if not _automatic_allowed(host):
        return
    history = host._radio_history
    if not bool(getattr(history, "catalog_enabled", True)):
        return
    hours = int(getattr(history, "catalog_refresh_hours", 24) or 0)
    if hours <= 0:
        return
    _refresh_async(host, only_most_overdue=True, interval_hours=hours, announce_quietly=True)


def refresh_on_startup(host: Any) -> None:
    """Layer 1: shortly after launch, if enabled and the catalog is stale."""
    if not _automatic_allowed(host):
        return
    history = host._radio_history
    if not bool(getattr(history, "catalog_enabled", True)):
        return
    if not bool(getattr(history, "catalog_refresh_on_startup", True)):
        return

    _refresh_async(
        host, only_most_overdue=True, interval_hours=1, announce_quietly=True, startup=True
    )


def update_catalog_command(host: Any) -> None:
    """Station > Update Station Catalog... - every due source, spoken summary."""
    if getattr(host, "_safe_mode", False):
        host._announce("The station catalog does not update in Safe Mode.")
        return
    if not bool(getattr(host._radio_history, "catalog_enabled", True)):
        host._announce(
            "The station catalog is turned off in Preferences, so there is nothing to update."
        )
        return
    _refresh_async(host, only_most_overdue=False, interval_hours=0, announce_quietly=False)


def _submit_change(
    host: Any,
    name: str,
    work: Callable[[int], object],
    done: Callable[[object], None],
    failed: Callable[[BaseException], None],
    *,
    announcement: str = "",
) -> None:
    """Reserve the shared writer before queueing startup, tick, update or rebuild."""
    manager = getattr(host, "_task_manager", None)
    if manager is None or not _automatic_allowed(host):
        if announcement:
            host._announce("Catalog changes are unavailable right now.")
        return
    if getattr(host, "_catalog_refresh_running", False):
        if announcement:
            host._announce("A catalog update or rebuild is already running.")
        return
    generation = int(getattr(host, "_catalog_refresh_generation", 0) or 0)
    host._catalog_refresh_running = True

    def _work(**_kwargs: Any) -> object:
        with _WRITE_LOCK:
            if not _generation_active(host, generation):
                return None
            return work(generation)

    def _release() -> bool:
        if generation != int(getattr(host, "_catalog_refresh_generation", 0) or 0):
            return False
        host._catalog_refresh_running = False
        return _generation_active(host, generation)

    def _done(_op: str, result: object) -> None:
        if _release():
            done(result)

    def _failed(_op: str, error: BaseException) -> None:
        if _release():
            failed(error)

    if announcement:
        host._announce(announcement)
    try:
        task = manager.submit(name, _work, on_success=_done, on_failure=_failed)
    except RuntimeError as error:  # a task manager shutting down
        _failed("", error)
        return

    def _cancelled(future: Any) -> None:
        # A task cancelled before dispatch never reaches either callback.
        if future.cancelled():
            from quill.stability.wx_dispatch import call_ui_safely

            call_ui_safely(_release)

    if task is not None:
        task.future.add_done_callback(_cancelled)


def _refresh_async(
    host: Any,
    *,
    only_most_overdue: bool,
    interval_hours: int,
    announce_quietly: bool,
    startup: bool = False,
) -> None:
    def _work(generation: int) -> object:
        if startup:
            store = catalog_for(host)
            if store is None:
                return None
            try:
                age = store.age_seconds()
            except Exception:  # noqa: BLE001 - a failed age check still allows refresh
                age = None
            if age is not None and age < _STARTUP_FLOOR_SECONDS:
                return None
        return _refresh_now(
            host,
            only_most_overdue=only_most_overdue,
            interval_hours=interval_hours,
            announce_quietly=announce_quietly,
            generation=generation,
        )

    def _done(summary: object) -> None:
        if not startup:
            _speak_summary(host, summary, announce_quietly=announce_quietly)

    def _failed(_error: BaseException) -> None:
        if not announce_quietly:
            host._announce("The catalog update could not finish. Keeping what you have.")

    _submit_change(
        host,
        "radio-catalog-startup" if startup else "radio-catalog-refresh",
        _work,
        _done,
        _failed,
        announcement="" if announce_quietly else "Updating the station catalog...",
    )


def rebuild_catalog_command(host: Any, reload_rows: Callable[[], None]) -> None:
    """Run the explicit local snapshot replacement under the same guard as updates."""
    from quill.core.radio.catalog import SeedMissingError

    if not bool(getattr(host._radio_history, "catalog_enabled", True)):
        host._announce("The catalog is turned off. There is nothing to rebuild.")
        return
    if getattr(host, "_safe_mode", False):
        host._announce("The station catalog cannot be rebuilt in Safe Mode.")
        return

    def _work(generation: int) -> None:
        from quill.core.radio.catalog.seed import rebuild_from_seed

        store = catalog_for(host)
        if store is None:
            raise OSError("Catalog unavailable")
        if _generation_active(host, generation):
            rebuild_from_seed(store)

    def _done(_result: object) -> None:
        host._announce("Catalog rebuilt from the shipped snapshot.")
        reload_rows()

    def _failed(error: BaseException) -> None:
        if isinstance(error, SeedMissingError):
            message = "The shipped snapshot is missing or damaged. Try Update Now."
        elif isinstance(error, OSError):
            message = "Could not rebuild the catalog. Check free space and folder access."
        else:
            message = "The catalog could not be rebuilt. Try again or use Update Now."
        host._announce(message)

    _submit_change(
        host,
        "radio-catalog-rebuild",
        _work,
        _done,
        _failed,
        announcement="Rebuilding the catalog from the shipped snapshot...",
    )


def _refresh_now(
    host: Any,
    *,
    only_most_overdue: bool,
    interval_hours: int,
    announce_quietly: bool,
    generation: int | None = None,
) -> object:
    from quill.core.radio.catalog.refresh import due_sources, refresh
    from quill.core.radio.catalog.sources import station_specs

    store = catalog_for(host)
    if store is None:
        return None
    specs = station_specs()
    now = time.time()
    due = due_sources(
        specs,
        store,
        now=now,
        interval_hours=max(1, interval_hours) if interval_hours else 1,
        enabled_ids=_enabled_spec_ids(host),
    )
    if interval_hours == 0:  # manual: everything visible is due
        due = [s for s in specs if s.id in _enabled_spec_ids(host)]
    if only_most_overdue and due:
        due = due[:1]
    if not due:
        return None
    if generation is not None and not _generation_active(host, generation):
        return None
    from quill.ui.startup_launch import ensure_ssl_trust

    ensure_ssl_trust()
    stop = (lambda: not _generation_active(host, generation)) if generation is not None else None
    summary = refresh(due, store, now=now, should_stop=stop)
    store.reopen_if_stale()
    return summary


def _automatic_allowed(host: Any) -> bool:
    if getattr(host, "_safe_mode", False):
        return False
    enabled = getattr(host, "_feature_enabled", None)
    return not callable(enabled) or bool(enabled("core.radio"))


def _generation_active(host: Any, generation: int) -> bool:
    return (
        bool(getattr(host._radio_history, "catalog_enabled", True))
        and _automatic_allowed(host)
        and generation == int(getattr(host, "_catalog_refresh_generation", 0) or 0)
    )


def _speak_summary(host: Any, summary: object, *, announce_quietly: bool) -> None:
    if summary is None:
        if not announce_quietly:
            host._announce("The station catalog is already up to date.")
        return
    spoken = getattr(summary, "spoken", None)
    changed = bool(getattr(summary, "changed_anything", False))
    if spoken is None:
        return
    if changed or not announce_quietly:
        host._announce(str(spoken()))
    host._last_catalog_summary = summary


# -- the offline moment (6.5) ---------------------------------------------------


def note_offline_serving(host: Any) -> None:
    """Say, once per session, that browsing is running from the catalog.

    The app quietly being fine when the internet is not is the whole feature;
    one sentence is how it takes credit without bragging.
    """
    if getattr(host, "_catalog_offline_noted", False):
        return
    store = getattr(host, "_radio_catalog", None)
    if store is None:
        return
    try:
        from quill.core.radio.catalog.summary import spoken_age

        age = spoken_age(store.age_seconds())
    except Exception:  # noqa: BLE001
        return
    host._catalog_offline_noted = True
    host._announce(f"You are offline. Browsing from your catalog, updated {age}.")
