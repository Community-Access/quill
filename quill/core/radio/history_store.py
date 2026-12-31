"""Reading and writing Quill Radio's history file.

Split from :mod:`quill.core.radio.history` under GATE-11, along the seam that
was already there: the record is the *shape* of what Radio remembers, and this
is the *file* it lives in. Every field added to ``RadioHistory`` needs a line
in each of the two functions below, and keeping them together makes a
half-added field -- readable but never written, or written but never read --
visible as a missing line rather than invisible in three hundred.

Both are total: an absent or broken file reads as a default record rather than
raising, because losing this file costs preferences, and refusing to start is
a worse answer than starting with the shipped ones.

Re-exported from ``history`` so no caller had to move with it.
"""

from __future__ import annotations

import json
import math
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from quill.core.audio_enhance import EQ_PRESETS, clamp_eq_gain
from quill.core.optilab import clamp_optilab_input
from quill.core.podcasts import transcript_export
from quill.core.radio import browse_visibility, recent_websites, timeshift, website_overrides
from quill.core.radio import search_sources as search_sources_model
from quill.core.radio.bounded_prefs import clamp_speed
from quill.core.radio.history import (
    _FILE_NAME,
    _MAX_ENTRIES,
    ProfileRecovery,
    RadioHistory,
    RadioOnboardingState,
    _coerce_float,
    _coerce_int,
)
from quill.core.radio.models import RadioStation
from quill.core.radio.play_queue import normalize_repeat_mode
from quill.core.radio.public_audio_session import is_followed_row, is_guarded_session
from quill.core.radio.search_history import from_json as search_history_from_json
from quill.core.radio.search_history import to_json as search_history_to_json


def _store_path(data_dir: Path) -> Path:
    return data_dir / _FILE_NAME


def _not_finite(value: object) -> bool:
    """A number no setting can use: ``Infinity``, ``-Infinity``, ``NaN``, or too big."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return not math.isfinite(float(value))
    except OverflowError:  # an integer past any float
        return True


def _finite_only(value: object) -> tuple[object, bool]:
    """*value* with every unusable number left out, and whether there was one.

    Left out rather than replaced, so each field falls back to its own default
    exactly as if it had never been saved.
    """
    if isinstance(value, dict):
        kept: dict[object, object] = {}
        found = False
        for key, item in value.items():
            if _not_finite(item):
                found = True
                continue
            kept[key], inner = _finite_only(item)
            found = found or inner
        return kept, found
    if isinstance(value, list):
        items: list[object] = []
        found = False
        for item in value:
            if _not_finite(item):
                found = True
                continue
            cleaned, inner = _finite_only(item)
            items.append(cleaned)
            found = found or inner
        return items, found
    return value, False


def load_history(data_dir: Path) -> RadioHistory:
    """Read history (an absent or broken file reads as empty).

    JSON allows ``Infinity`` and ``NaN``, and turning one into an ``int`` raised
    while Radio was being built, so Radio would not open (the family settings
    audit, 2026-11-20). Such a number now keeps its default, the file is kept
    beside itself before anything can save over it, and Radio says so once its
    window is up (:mod:`quill.core.settings_recovery`).
    """
    path = _store_path(data_dir)
    try:
        original = path.read_bytes()
    except FileNotFoundError:
        return RadioHistory()
    except OSError:
        # A locked file may be perfectly healthy. Do not infer permission to
        # share plays or save defaults just because the lock later clears.
        return RadioHistory(share_play_counts=False, _recovery=ProfileRecovery())

    history = RadioHistory()
    try:
        raw, damaged = _finite_only(json.loads(original.decode("utf-8")))
    except (ValueError, RecursionError):
        raw, damaged = None, True
    if damaged or not isinstance(raw, dict):
        from quill.core.settings_recovery import keep_damaged

        try:
            copy = keep_damaged(path, app="Quill Radio")
        except OSError:
            copy = None
        history._recovery = ProfileRecovery(copy, sha256(original).digest())
        history.share_play_counts = False
    if isinstance(raw, dict):
        history.resume_on_launch = bool(raw.get("resume_on_launch", False))
        history.announce_track_titles = bool(raw.get("announce_track_titles", False))
        history.share_play_counts = bool(raw.get("share_play_counts", True))
        history.show_station_details = bool(raw.get("show_station_details", True))
        history.website_overrides = website_overrides.clean_overrides(raw.get("website_overrides"))
        history.confirm_browse_delete = bool(raw.get("confirm_browse_delete", True))
        history.explain_browse_delete = bool(raw.get("explain_browse_delete", True))
        history.winamp_playback_keys = bool(raw.get("winamp_playback_keys", True))
        history.podcast_refresh_minutes = _coerce_int(raw.get("podcast_refresh_minutes"), 0)
        history.podcast_refresh_on_launch = bool(raw.get("podcast_refresh_on_launch", False))
        history.reminder_default_lead_seconds = _coerce_int(
            raw.get("reminder_default_lead_seconds"), 900
        )
        history.reminder_sound = bool(raw.get("reminder_sound", True))
        history.find_streams_sounds = bool(raw.get("find_streams_sounds", True))
        history.find_streams_fallback = bool(raw.get("find_streams_fallback", False))
        history.skip_silence = bool(raw.get("skip_silence", False))
        history.recording_speed = clamp_speed(_coerce_float(raw.get("recording_speed"), 1.0) or 1.0)
        history.youtube_speed = clamp_speed(_coerce_float(raw.get("youtube_speed"), 1.0) or 1.0)
        history.recordings_shuffle = bool(raw.get("recordings_shuffle", False))
        history.recordings_repeat = normalize_repeat_mode(raw.get("recordings_repeat"))
        # A source introduced since this choice was made was never rejected --
        # it did not exist. Shown once, then stamped, so switching it off
        # afterwards sticks (the browse-source rule, applied to search too).
        stored_search_epoch = raw.get("search_sources_epoch")
        history.search_sources_enabled = search_sources_model.with_new_sources(
            raw.get("search_sources_enabled"),
            int(stored_search_epoch) if isinstance(stored_search_epoch, (int, float)) else 0,
        )
        history.search_sources_epoch = search_sources_model.SEARCH_SOURCES_EPOCH
        from quill.core.radio import source_options as source_options_model

        # Cleaned on the way in (an option removed in a later release cannot
        # linger) and put into force for the source clients, which have no
        # route to this record -- see source_options.set_current.
        history.source_options = source_options_model.set_current(raw.get("source_options"))
        history.search_source_facet = str(raw.get("search_source_facet", "") or "")
        history.recent_searches = search_history_from_json(raw.get("recent_searches"))
        history.recent_websites = recent_websites.from_json(raw.get("recent_websites"))
        # Present-vs-absent is load-bearing: absent stays None ("never set").
        if "browse_sources_enabled" in raw:
            stored_epoch = raw.get("browse_sources_epoch")
            epoch = int(stored_epoch) if isinstance(stored_epoch, (int, float)) else 0
            # A branch introduced since this choice was made was never rejected
            # -- it did not exist. Shown once, then stamped, so hiding it
            # afterwards sticks.
            history.browse_sources_enabled = browse_visibility.with_new_sources(
                raw.get("browse_sources_enabled"), epoch
            )
            history.browse_sources_epoch = browse_visibility.SOURCES_EPOCH
        history.show_status_bar = bool(raw.get("show_status_bar", True))
        history.ui_font_scale = min(2.0, max(1.0, _coerce_float(raw.get("ui_font_scale"), 1.0)))
        history.prevent_sleep = bool(raw.get("prevent_sleep", True))
        history.keep_awake_before_recording = bool(raw.get("keep_awake_before_recording", True))
        history.wake_for_scheduled_recording = bool(raw.get("wake_for_scheduled_recording", True))
        history.catalog_enabled = bool(raw.get("catalog_enabled", True))
        history.catalog_refresh_on_startup = bool(raw.get("catalog_refresh_on_startup", True))
        history.catalog_refresh_hours = max(
            0, min(24 * 14, _coerce_int(raw.get("catalog_refresh_hours"), 24))
        )
        history.subscription_episode_limit = max(
            0, _coerce_int(raw.get("subscription_episode_limit"), 25)
        )
        history.youtube_consented = bool(raw.get("youtube_consented", False))
        history.media_notice_signature = str(raw.get("media_notice_signature", ""))
        history.onboarding = RadioOnboardingState.from_dict(raw.get("onboarding"))
        history.check_updates_on_startup = bool(raw.get("check_updates_on_startup", True))
        history.last_update_check = str(raw.get("last_update_check", ""))
        if "eq_bass_db" in raw or "eq_mid_db" in raw or "eq_treble_db" in raw:
            history.eq_bass_db = clamp_eq_gain(_coerce_float(raw.get("eq_bass_db"), 0.0))
            history.eq_mid_db = clamp_eq_gain(_coerce_float(raw.get("eq_mid_db"), 0.0))
            history.eq_treble_db = clamp_eq_gain(_coerce_float(raw.get("eq_treble_db"), 0.0))
        elif isinstance(raw.get("eq_preset"), str):
            # One-time migration: a file saved before the three-band sliders
            # only remembered a preset name.
            bass, mid, treble = EQ_PRESETS.get(str(raw["eq_preset"]), (0.0, 0.0, 0.0))
            history.eq_bass_db, history.eq_mid_db, history.eq_treble_db = bass, mid, treble
        history.compressor_enabled = bool(raw.get("compressor_enabled", False))
        close_action = str(raw.get("close_action", "ask"))
        history.close_action = (
            close_action if close_action in ("ask", "exit", "minimize") else "ask"
        )
        history.announce_dialog_transitions = bool(raw.get("announce_dialog_transitions", False))
        history.share_family_prefs = bool(raw.get("share_family_prefs", False))
        from quill.core.ai.connection_choice import load_ai_fields

        for name, value in load_ai_fields(raw).items():
            setattr(history, name, value)
        history.ai_privacy_accepted_version = _coerce_int(raw.get("ai_privacy_accepted_version"), 0)
        consent = raw.get("ai_picture_consent", [])
        if isinstance(consent, list):
            history.ai_picture_consent = [str(item) for item in consent if str(item).strip()]
        history.transcript_detail = transcript_export.normalize_detail(raw.get("transcript_detail"))
        template = raw.get("now_playing_template")
        if isinstance(template, str) and template.strip():
            history.now_playing_template = template
        history.recover_from_website = bool(raw.get("recover_from_website", True))
        history.output_device = str(raw.get("output_device", ""))
        engine = str(raw.get("playback_engine", "auto"))
        history.playback_engine = engine if engine in ("auto", "wx", "mpv") else "auto"
        history.volume_boost = bool(raw.get("volume_boost", False))
        history.timeshift_minutes = timeshift.normalise_minutes(raw.get("timeshift_minutes", 60))
        service = str(raw.get("recognition_service", "acoustid") or "").strip().lower()
        history.recognition_service = service if service in ("acoustid", "audd") else "acoustid"
        history.scrobble_listenbrainz = bool(raw.get("scrobble_listenbrainz", False))
        history.scrobble_lastfm = bool(raw.get("scrobble_lastfm", False))
        history.scrobble_librefm = bool(raw.get("scrobble_librefm", False))
        _load_dial(history, raw)
        try:
            vol = int(raw.get("volume_percent", -1))
        except (TypeError, ValueError):
            vol = -1
        history.volume_percent = vol if 0 <= vol <= 100 else -1
        # channel_mode replaces the legacy mono_enabled bool; migrate an old
        # store (mono_enabled: true -> "mono") so an upgrade keeps the setting.
        raw_channel = str(raw.get("channel_mode", "") or "")
        if raw_channel in ("stereo", "mono", "left", "right"):
            history.channel_mode = raw_channel
        else:
            history.channel_mode = "mono" if bool(raw.get("mono_enabled", False)) else "stereo"
        history.night_mode_enabled = bool(raw.get("night_mode_enabled", False))
        history.optilab_enabled = bool(raw.get("optilab_enabled", False))
        raw_optilab_mode = str(raw.get("optilab_mode", "") or "")
        history.optilab_mode = (
            raw_optilab_mode
            if raw_optilab_mode in ("off", "podcast", "stream", "limiter")
            else "off"
        )
        history.optilab_input_db = clamp_optilab_input(
            _coerce_float(raw.get("optilab_input_db"), 0.0)
        )
        try:
            raw_adapt = int(raw.get("optilab_auto_adapt", 0) or 0)
            history.optilab_auto_adapt = max(0, min(100, raw_adapt))
        except (TypeError, ValueError):
            history.optilab_auto_adapt = 0
        history.optilab_exact = bool(raw.get("optilab_exact", False))
        history.optilab_exact_live = bool(raw.get("optilab_exact_live", False))
        # Favorites sort order (added in 2.0.2). A store written before that
        # release has no key and kept favorites in the user's hand-arranged
        # order; defaulting an absent key to "az" silently re-sorted 30-plus
        # carefully ordered stations A-Z on upgrade (#1168, #1178). Treat a
        # missing key as "manual" so an existing order is preserved; only an
        # explicit stored value re-sorts. (The display sort is non-mutating,
        # so a user re-sorted by the old default can restore their order by
        # choosing Unsorted in Preferences.)
        if "favorites_sort" in raw:
            sort = str(raw.get("favorites_sort", "az"))
            history.favorites_sort = sort if sort in ("az", "za", "manual") else "az"
        else:
            history.favorites_sort = "manual"
        raw_folder_sorts = raw.get("folder_sort_orders", {})
        history.folder_sort_orders = (
            {
                str(path): str(order)
                for path, order in raw_folder_sorts.items()
                if str(order) in ("az", "za", "manual")
            }
            if isinstance(raw_folder_sorts, dict)
            else {}
        )
        history.alt_f4_to_tray = bool(raw.get("alt_f4_to_tray", False))
        history.open_browse_at_startup = bool(raw.get("open_browse_at_startup", False))
        from quill.core.radio import startup_window as startup

        # The choice if it has been made, else the old checkbox once -- somebody
        # who checked "open Browse at startup" still gets Browse.
        history.startup_window = (
            startup.normalize(raw.get("startup_window"))
            if "startup_window" in raw
            else startup.migrate_from_checkbox(history.open_browse_at_startup)
        )
        history.start_lineup_id = str(raw.get("start_lineup_id", "") or "")
        from quill.core.radio import main_view as main_views

        # The main view if it has been chosen, else the startup-window choice
        # once -- somebody who asked to launch into Browse now opens *in*
        # Browse, with the menu bar, instead of behind a second window.
        history.main_view = (
            main_views.normalize(raw.get("main_view"))
            if "main_view" in raw
            else main_views.migrate_from_startup_window(history.startup_window)
        )
        history.debug_mode = bool(raw.get("debug_mode", False))
        history.last_seen = str(raw.get("last_seen", ""))
        history.log_dir = str(raw.get("log_dir", ""))
        history.use_global_volume = bool(raw.get("use_global_volume", False))
        history.song_history_enabled = bool(raw.get("song_history_enabled", True))
        resume_choice = str(raw.get("recording_resume_choice", "ask"))
        history.recording_resume_choice = (
            resume_choice if resume_choice in ("ask", "always", "never") else "ask"
        )
        entries = raw.get("stations")
        for entry in entries if isinstance(entries, list) else []:
            if not isinstance(entry, dict) or entry.get("playlist_source_url"):
                continue  # malformed provenance is never an ordinary recent stream
            station = RadioStation.from_dict(entry)
            if station is not None and not (
                is_followed_row(station) or is_guarded_session(station)
            ):
                history.stations.append(station)
        del history.stations[_MAX_ENTRIES:]
    return history


def _load_dial(history: RadioHistory, raw: dict[str, object]) -> None:
    """The seven dial tuning settings, repaired the way the policy reads them."""
    from types import SimpleNamespace

    from quill.core.radio.dial_tuning import DialSettings

    fields = {str(key): value for key, value in raw.items() if str(key).startswith("dial_")}
    stored = DialSettings.from_history(SimpleNamespace(**fields))
    history.dial_tuning = stored.enabled
    history.dial_wait_ms = stored.wait_ms
    history.dial_keep_neighbours = stored.keep_neighbours
    history.dial_metered_stop = stored.metered_stop
    history.dial_hiss = stored.hiss
    history.dial_hiss_level = stored.hiss_level
    history.dial_remember_volume = stored.remember_volume


class TicketedSnapshot(dict[str, object]):
    """A detached snapshot numbered when it was taken (:mod:`quill.core.ordered_save`)."""

    ticket: int | None = None
    recovery: ProfileRecovery | None = None


def snapshot_history(history: RadioHistory) -> TicketedSnapshot:
    """Return a detached JSON-ready snapshot of a history record."""
    payload = deepcopy({
        "resume_on_launch": history.resume_on_launch,
        "announce_track_titles": history.announce_track_titles,
        "share_play_counts": history.share_play_counts,
        "show_station_details": history.show_station_details,
        "website_overrides": history.website_overrides,
        "confirm_browse_delete": history.confirm_browse_delete,
        "explain_browse_delete": history.explain_browse_delete,
        "winamp_playback_keys": history.winamp_playback_keys,
        "podcast_refresh_minutes": history.podcast_refresh_minutes,
        "podcast_refresh_on_launch": history.podcast_refresh_on_launch,
        "reminder_default_lead_seconds": history.reminder_default_lead_seconds,
        "reminder_sound": history.reminder_sound,
        "find_streams_sounds": history.find_streams_sounds,
        "find_streams_fallback": history.find_streams_fallback,
        "skip_silence": history.skip_silence,
        "recording_speed": history.recording_speed,
        "youtube_speed": history.youtube_speed,
        "recordings_shuffle": history.recordings_shuffle,
        "recordings_repeat": history.recordings_repeat,
        "search_sources_enabled": list(history.search_sources_enabled),
        "search_sources_epoch": history.search_sources_epoch,
        "source_options": dict(history.source_options),
        "search_source_facet": history.search_source_facet,
        "recent_searches": search_history_to_json(history.recent_searches),
        "recent_websites": recent_websites.to_json(history.recent_websites),
        **(
            {
                "browse_sources_enabled": list(history.browse_sources_enabled),
                "browse_sources_epoch": history.browse_sources_epoch,
            }
            if history.browse_sources_enabled is not None
            else {}
        ),
        "show_status_bar": history.show_status_bar,
        "ui_font_scale": history.ui_font_scale,
        "prevent_sleep": history.prevent_sleep,
        "keep_awake_before_recording": history.keep_awake_before_recording,
        "wake_for_scheduled_recording": history.wake_for_scheduled_recording,
        "catalog_enabled": history.catalog_enabled,
        "catalog_refresh_on_startup": history.catalog_refresh_on_startup,
        "catalog_refresh_hours": history.catalog_refresh_hours,
        "subscription_episode_limit": history.subscription_episode_limit,
        "youtube_consented": history.youtube_consented,
        "check_updates_on_startup": history.check_updates_on_startup,
        "last_update_check": history.last_update_check,
        "eq_bass_db": history.eq_bass_db,
        "eq_mid_db": history.eq_mid_db,
        "eq_treble_db": history.eq_treble_db,
        "compressor_enabled": history.compressor_enabled,
        "close_action": history.close_action,
        "announce_dialog_transitions": history.announce_dialog_transitions,
        "share_family_prefs": history.share_family_prefs,
        "transcript_detail": history.transcript_detail,
        "now_playing_template": history.now_playing_template,
        "recover_from_website": history.recover_from_website,
        "output_device": history.output_device,
        "media_notice_signature": history.media_notice_signature,
        "onboarding": history.onboarding.to_dict(),
        "playback_engine": history.playback_engine,
        "volume_boost": history.volume_boost,
        "timeshift_minutes": history.timeshift_minutes,
        "recognition_service": history.recognition_service,
        "scrobble_listenbrainz": history.scrobble_listenbrainz,
        "scrobble_lastfm": history.scrobble_lastfm,
        "scrobble_librefm": history.scrobble_librefm,
        "dial_tuning": history.dial_tuning,
        "dial_wait_ms": history.dial_wait_ms,
        "dial_keep_neighbours": history.dial_keep_neighbours,
        "dial_metered_stop": history.dial_metered_stop,
        "dial_hiss": history.dial_hiss,
        "dial_hiss_level": history.dial_hiss_level,
        "dial_remember_volume": history.dial_remember_volume,
        "volume_percent": history.volume_percent,
        "favorites_sort": history.favorites_sort,
        "folder_sort_orders": history.folder_sort_orders,
        "channel_mode": history.channel_mode,
        # Keep writing the legacy bool for one release so an older build can
        # still read the mono choice if the user downgrades.
        "mono_enabled": history.channel_mode == "mono",
        "night_mode_enabled": history.night_mode_enabled,
        "optilab_enabled": history.optilab_enabled,
        "optilab_mode": history.optilab_mode,
        "optilab_input_db": history.optilab_input_db,
        "optilab_auto_adapt": history.optilab_auto_adapt,
        "optilab_exact": history.optilab_exact,
        "optilab_exact_live": history.optilab_exact_live,
        "alt_f4_to_tray": history.alt_f4_to_tray,
        "open_browse_at_startup": history.open_browse_at_startup,
        "startup_window": history.startup_window,
        "start_lineup_id": history.start_lineup_id,
        "main_view": history.main_view,
        "debug_mode": history.debug_mode,
        "last_seen": history.last_seen,
        "log_dir": history.log_dir,
        "use_global_volume": history.use_global_volume,
        "song_history_enabled": history.song_history_enabled,
        "recording_resume_choice": history.recording_resume_choice,
        "ai_privacy_accepted_version": history.ai_privacy_accepted_version,
        "ai_own_key_model": history.ai_own_key_model,
        "ai_own_key_provider": history.ai_own_key_provider,
        "ai_connection": history.ai_connection,
        "ai_copilot_model": history.ai_copilot_model,
        "ai_codex_model": history.ai_codex_model,
        "ai_picture_consent": list(history.ai_picture_consent),
        "stations": [
            station.to_dict()
            for station in history.stations
            if not (is_followed_row(station) or is_guarded_session(station))
        ],
    })
    snapshot = TicketedSnapshot(payload)
    snapshot.recovery = history._recovery
    return snapshot


def ticketed_snapshot(data_dir: Path, history: RadioHistory) -> TicketedSnapshot:
    """Snapshot *history* for the background writer, numbered as it is taken."""
    from quill.core.ordered_save import take_ticket

    snapshot = snapshot_history(history)
    snapshot.ticket = take_ticket(_store_path(data_dir))
    return snapshot


def save_history_snapshot(data_dir: Path, snapshot: dict[str, object]) -> None:
    """Persist a detached history snapshot atomically, in the order it was taken.

    A snapshot older than one already written is dropped: the writer's last
    queued snapshot could otherwise land after the save made once the writer
    had closed, and put an older choice back (the family settings audit).
    """
    from quill.core import storage
    from quill.core.ordered_save import ordered_write
    from quill.core.persistence_outcome import guarded_write

    path = _store_path(data_dir)

    def write_profile() -> None:
        # Check under the ordered writer, including on an Activity retry.
        # A copy can fail, be removed, or belong to an earlier damaged file.
        recovery = snapshot.recovery if isinstance(snapshot, TicketedSnapshot) else None
        if recovery is not None and not recovery.repaired:
            if (
                recovery.copy is None
                or sha256(recovery.copy.read_bytes()).digest() != recovery.digest
                or sha256(path.read_bytes()).digest() != recovery.digest
            ):
                raise OSError("Radio settings could not be recovered safely. Reopen Radio.")
        storage.write_json_atomic(path, snapshot)
        if recovery is not None:
            recovery.repaired = True

    ordered_write(
        path,
        lambda: guarded_write("Quill Radio's settings", path, write_profile),
        ticket=getattr(snapshot, "ticket", None),
    )


def save_history(data_dir: Path, history: RadioHistory) -> None:
    """Persist history atomically (synchronous for startup and non-UI callers)."""
    save_history_snapshot(data_dir, snapshot_history(history))
