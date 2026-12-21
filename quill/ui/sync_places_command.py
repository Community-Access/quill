"""Opening the sync window, storing the phrase, and running a sync off the UI thread.

Plain functions taking the host frame, so QUILL, Quill Cast and Quill Radio each
reach the same window and the same code path.

Two things live here rather than in the dialog:

* **The recovery phrase goes to the platform credential store**, exactly like
  every other secret QUILL holds. The settings file records only that one was
  saved, so the app can tell "not set up" from "set up, and the key is where
  keys go". On a platform with no credential store, the phrase is not written
  anywhere and the window says so -- an unencrypted key on disk would be worse
  than asking somebody to type eight words.
* **Sync runs on the task manager.** It reads a folder that may be a network
  share or a cloud folder that has gone to sleep, and doing that on the UI
  thread is how an app stops responding while somebody is listening to it.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.sync import places, places_config

_LOG = logging.getLogger(__name__)


def _data_dir(host: Any) -> Path:
    return app_data_dir()


def load_config(host: Any) -> places_config.PlacesConfig:
    return places_config.load(_data_dir(host))


def save_phrase(phrase: str) -> bool:
    """Store the recovery phrase where secrets go. False when it could not be."""
    try:
        from quill.platform.windows.credential_manager import (
            credential_manager_available,
            save_generic_credential,
        )
    except ImportError:
        return False
    if not credential_manager_available():
        return False
    try:
        save_generic_credential(places_config.PHRASE_CREDENTIAL, phrase)
    except OSError as error:  # pragma: no cover - platform dependent
        _LOG.debug("could not store the sync recovery phrase: %s", error)
        return False
    return True


def load_phrase() -> str:
    """The stored recovery phrase, or "" when there is none."""
    try:
        from quill.platform.windows.credential_manager import load_generic_credential
    except ImportError:
        return ""
    try:
        stored = load_generic_credential(places_config.PHRASE_CREDENTIAL)
    except OSError:  # pragma: no cover - platform dependent
        return ""
    return str(getattr(stored, "secret", "") or "") if stored is not None else ""


@dataclass(frozen=True)
class _SyncOutcome:
    summary: str
    problem: bool = False


def sync_once(config: places_config.PlacesConfig, phrase: str) -> str:
    """One requested sync, phrased for the caller's status line."""
    return _sync_once(config, phrase).summary


def _sync_once(config: places_config.PlacesConfig, phrase: str) -> _SyncOutcome:
    """One sync with separate signals for normal completion and recovery needed.

    The vault is opened (or created) first, so a mistyped phrase is caught
    before anything is read or written and the answer is "that phrase does not
    match this folder" rather than a decryption failure part-way through.
    """
    from quill.core.sync import vault_file

    if not config.remote_dir:
        return _SyncOutcome("Choose a folder both machines can see first.", problem=True)

    said: list[str] = []
    problem = False
    if config.encrypted:
        try:
            vault = vault_file.load_or_create(config.remote_dir, phrase).key
        except vault_file.VaultError as error:
            return _SyncOutcome(str(error), problem=True)
        except OSError as error:
            return _SyncOutcome(f"That folder could not be used: {error}", problem=True)
        report = places.sync_places(
            data_dir=app_data_dir(),
            remote_dir=config.remote_dir,
            vault=vault,
            device=config.device or places_config.default_device_name(),
        )
        said.append(report.summary())
        problem = bool(report.problems)
    if config.interchange and config.device_id:
        # The plain half runs after the encrypted one, over the same folder in
        # its own subfolder, so a machine with both on writes what it knows
        # once the other QUILL machines have already been merged in.
        from quill.core.sync.places_interchange import sync_interchange

        report = sync_interchange(
            data_dir=app_data_dir(),
            remote_dir=config.remote_dir,
            device_id=config.device_id,
            device_label=config.device or places_config.default_device_name(),
            include_labels=config.include_labels,
            share_subscriptions=config.share_subscriptions,
            subscription_policy=config.subscription_policy(),
        )
        if report.new_device_id or report.newly_local:
            # Another device shared this id; remember the fresh one (ear.md 6.8).
            if report.new_device_id:
                config.device_id = report.new_device_id
            # "New podcasts sync: No" kept these on this device (ear.md 6.10).
            config.local_only = sorted(set(config.local_only) | set(report.newly_local))
            try:
                changes = places_config.DeviceChanges(report.new_device_id, report.newly_local)
                places_config.save(app_data_dir(), changes)
            except (OSError, ValueError, TypeError):
                said.append("Check your data folder because device changes could not be saved.")
                problem = True
        said.append(report.summary())
        problem = problem or bool(report.problems)
    if not said:
        return _SyncOutcome("Nothing is switched on to sync.")
    return _SyncOutcome(" ".join(said), problem=problem)


def open_sync_places(host: Any) -> None:
    """The command: open the setup window, wired to this host."""
    from quill.ui.sync_places_dialog import SyncPlacesDialog

    config = load_config(host)

    def _save(new_config: places_config.PlacesConfig, phrase: str) -> None:
        stored = save_phrase(phrase) if phrase else False
        new_config.has_phrase = stored
        places_config.save(_data_dir(host), new_config)
        announce = getattr(host, "_announce", None)
        if callable(announce):
            if phrase and not stored:
                announce(
                    "Your settings were saved, but this computer has no secure "
                    "place to keep the recovery phrase, so you will be asked for "
                    "it each time."
                )
            else:
                announce(new_config.describe())

    SyncPlacesDialog(
        getattr(host, "frame", None) or getattr(host, "dialog", None) or host,
        config=config,
        phrase=load_phrase(),
        on_save=_save,
        prepare_sync=lambda cfg, phrase: _prepare_manual(host, cfg, phrase),
        announce=getattr(host, "_announce", None),
        show_modal_dialog=getattr(host, "_show_modal_dialog", None),
    ).show()


def sync_now_with_open_library(host: Any, config: places_config.PlacesConfig, phrase: str) -> str:
    return _prepare_manual(host, config, phrase)()()


def _prepare_manual(
    host: Any, config: places_config.PlacesConfig, phrase: str
) -> Callable[[], Callable[[], str]]:
    """Capture UI state now, do disk work in the worker and apply on the UI thread."""

    def simple() -> Callable[[], str]:
        outcome = sync_once(config, phrase)
        return lambda: outcome

    if getattr(host, "_startup_app_id", None) != "cast":
        return simple
    live = getattr(host, "_podcast_library", None)
    if live is None or not config.interchange or config.encrypted or config.share_subscriptions:
        return simple

    from quill.core.podcasts.library_payload import serialize
    from quill.core.podcasts.subscriptions import load_library
    from quill.ui.podcasts.player_controller import PodcastPlayerState

    state = getattr(getattr(host, "_podcast_controller", None), "state", None)
    if (
        state is None
        or getattr(state, "state", None) is not PodcastPlayerState.STOPPED
        or getattr(state, "show_id", None)
        or getattr(state, "episode_guid", None)
    ):
        return lambda: lambda: "Stop the loaded episode before reading places from another device."
    data_dir = _data_dir(host)
    snapshot = serialize(live)

    def work() -> Callable[[], str]:
        try:
            before = load_library(data_dir, strict=True)
            if snapshot != serialize(before):
                return lambda: (
                    "The open podcast library has unsaved changes. Save them before syncing."
                )
            said = sync_once(config, phrase)
            after = load_library(data_dir, strict=True)
        except Exception:
            return lambda: (
                "The podcast library could not be checked safely. No open episode was changed."
            )

        def finish() -> str:
            player = getattr(getattr(host, "_podcast_controller", None), "state", None)
            if (
                getattr(host, "_podcast_library", None) is live
                and getattr(player, "state", None) is PodcastPlayerState.STOPPED
                and not getattr(player, "show_id", None)
                and not getattr(player, "episode_guid", None)
            ):
                _apply_places(live, before, after)
            return said

        return finish

    return work


def _apply_places(live: Any, before: Any, after: Any) -> None:
    before_shows = {show.id: show for show in before.shows}
    after_shows = {show.id: show for show in after.shows}
    fields = ("position_ms", "played", "position_updated_at", "last_played_on")
    for show in live.shows:
        prior, newer = before_shows.get(show.id), after_shows.get(show.id)
        if prior is None or newer is None:
            continue
        prior_rows = {episode.guid: episode for episode in prior.episodes}
        newer_rows = {episode.guid: episode for episode in newer.episodes}
        if len(prior_rows) != len(prior.episodes) or len(newer_rows) != len(newer.episodes):
            continue  # Ambiguous GUIDs are not a reason to guess at a place.
        for episode in show.episodes:
            old, new = prior_rows.get(episode.guid), newer_rows.get(episode.guid)
            if (
                old is None
                or new is None
                or episode.audio_url != old.audio_url
                or new.audio_url != old.audio_url
            ):
                continue
            if any(getattr(episode, field) != getattr(old, field) for field in fields):
                continue  # A local choice made while Sync Now ran wins in this window.
            for field in fields:
                setattr(episode, field, getattr(new, field))


def sync_in_background(host: Any) -> bool:
    """Run a sync without a window -- the "when playback stops" path.

    Silent unless something is worth saying: a sync that moved nothing must not
    announce itself, because this fires every time playback stops and a message
    every time is a message nobody hears.
    """
    config = load_config(host)
    if not config.sync_on_stop:
        return False
    if not config.is_ready and not config.interchange_ready:
        return False
    phrase = load_phrase()
    if config.encrypted and not phrase:
        return False
    return _submit_automatic_sync(host, config, phrase, "sync-places")


def sync_at_launch(host: Any) -> bool:
    """Read the shared folder once, at launch, off the UI thread.

    **Launch and an explicit Sync Now are the only two moments a read happens.**
    Not on a timer, not on a window gaining focus, not on a file-change
    notification. The reason is what a pulled position does: if a read lands
    mid-session and finds that another device moved you to 52 minutes in the
    episode you are listening to at 40, every available behaviour is bad.
    Moving the playhead under somebody is unacceptable, and it is worse for a
    screen reader user, who gets no visual cue that anything happened; queuing
    it silently is confusing; asking mid-episode is an interruption nobody
    wants. At launch nothing is playing, so there is nothing to disturb, and
    the whole problem goes away rather than being managed.

    The practical cost is that a change made elsewhere while Cast is already
    open does not appear until the next launch or the next Sync Now. That is
    the right trade: "your place is right when you sit down" is the promise,
    and it is kept.

    Silent unless something actually came back.
    """
    config = load_config(host)
    if not config.enabled:
        return False
    if not config.is_ready and not config.interchange_ready:
        return False
    phrase = load_phrase()
    if config.encrypted and not phrase:
        return False
    return _submit_automatic_sync(host, config, phrase, "sync-places-launch")


def _submit_automatic_sync(
    host: Any, config: places_config.PlacesConfig, phrase: str, task_name: str
) -> bool:
    task_manager = getattr(host, "_task_manager", None)
    if task_manager is None:
        return False
    if getattr(host, "_automatic_sync_running", False):
        return False  # Never two at once: the second would read what the first is writing.
    announce = getattr(host, "_announce", None)

    def work(**_kwargs: object) -> _SyncOutcome:
        return _sync_once(config, phrase)

    def completed(_operation: str, result: _SyncOutcome) -> None:
        host._automatic_sync_running = False
        if result.problem:
            # Repeated attempts stay diagnosable without speaking the same
            # warning every time playback stops. Log the task name, not paths
            # or any provider-supplied details.
            _LOG.warning("%s needs attention after an automatic sync", task_name)
            if getattr(host, "_last_automatic_sync_problem", "") == result.summary:
                return
            host._last_automatic_sync_problem = result.summary
        else:
            host._last_automatic_sync_problem = ""
            if "already up to date" in result.summary:
                return
        if callable(announce) and result.summary:
            announce(result.summary)

    def failed(operation: str, error: BaseException) -> None:
        if isinstance(error, CancelledError):
            host._automatic_sync_running = False
            return
        # The task manager recorded the exception and operation ID. Give the
        # listener a recovery route without speaking private exception text.
        completed(
            operation,
            _SyncOutcome(
                "Listening Places could not sync. Check the shared folder and try Sync Now.",
                problem=True,
            ),
        )

    host._automatic_sync_running = True
    try:
        task_manager.submit(task_name, work, on_success=completed, on_failure=failed)
    except Exception:
        host._automatic_sync_running = False
        _LOG.warning("%s could not be queued", task_name, exc_info=True)
        return False
    return True


# At most one playback-stop sync a minute: a listener who stops and starts an
# episode repeatedly must not hit a shared folder (often a cloud folder) each time.
STOP_SYNC_MIN_INTERVAL_S = 60.0


def sync_when_playback_stops(host: Any, state: Any) -> bool:
    """The "sync when playback stops" setting, driven by the player's state changes.

    Called from the podcast controller's state callback on the UI thread. It
    acts only on the transition from something playing, loading or paused into
    STOPPED (an episode ended, or the listener stopped it), never on a repeated
    STOPPED, and never on an error. Whether the setting is on is
    :func:`sync_in_background`'s question; the work runs on the task manager and
    failures are logged and spoken once through the host's announcement service.
    """
    from quill.ui.podcasts.player_controller import PodcastPlayerState

    now = getattr(state, "state", None)
    previous = getattr(host, "_places_player_state_seen", None)
    host._places_player_state_seen = now
    if now is not PodcastPlayerState.STOPPED or previous in (None, PodcastPlayerState.STOPPED):
        return False
    if previous is PodcastPlayerState.ERROR:
        return False
    clock = time.monotonic()
    last = getattr(host, "_places_stop_sync_at", None)
    if last is not None and clock - last < STOP_SYNC_MIN_INTERVAL_S:
        return False
    started = sync_in_background(host)
    if started:
        host._places_stop_sync_at = clock
    return started
