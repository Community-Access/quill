"""Saved internet-radio stations: favorites (from RadioBrowser or user-added
custom links) persisted as atomic JSON, the standard QUILL settings-surface
pattern (see ``core/publish/destinations.py`` for the sibling example).

Every favorite carries a ``folder`` path ("" = top level; "News/Morning"
nests Morning inside News), giving the Favorites Manager arbitrary-depth
folders on the same flat field every existing favorites file already has.
Podcasts (`quill/core/podcasts/`) keeps its own id-based folder tree in
`subscriptions.py`; stations don't need ids, so paths stay simpler here.
wx-free, strict-typed.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

from quill.core.arrange_presentation import NamedView, Presentation, ViewCollection
from quill.core.audio_enhance import clamp_eq_gain
from quill.core.radio.models import RadioStation
from quill.core.radio.natural_order import natural_key
from quill.core.radio.station_tags import tags_from_json
from quill.core.radio.timeshift import normalise_station_minutes

_FILE_NAME = "radio_favorites.json"

_log = logging.getLogger(__name__)


def _coerce_float(value: object, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value) if value.strip() else default
        except ValueError:
            return default
    else:
        return default
    # NaN or infinity in a hand-edited or damaged file skips the field rather
    # than raising out of the whole load (#3396).
    return number if math.isfinite(number) else default


@dataclass(slots=True)
class FavoriteStation:
    """A saved station plus the metadata favorites need beyond the model."""

    station: RadioStation
    #: "" is the top level. Folders nest by path: "News/Morning" is the
    #: Morning folder inside News -- arbitrary depth on the same flat field
    #: every existing favorites file already has, so old data loads as-is.
    folder: str = ""
    #: True for a station the user typed in themselves (not from RadioBrowser
    #: search) -- shown as "Custom" in the browser so its provenance is clear.
    custom: bool = False
    #: A user-chosen display name overriding the (often noisy) directory
    #: name in lists, menus, and announcements; "" keeps the station's own.
    custom_name: str = ""
    #: Remembered per-station volume (stations are mastered wildly
    #: differently); -1 means "no preference recorded yet".
    volume_percent: int = -1
    #: Sound Enhancements (Playback > Sound Enhancements...), remembered per
    #: station the same way volume is: a whole-record override, on only when
    #: has_sound_enhancement_override is True (mirrors PodcastSettings'
    #: whole-record show override -- see PodcastLibrary.apply_show_override).
    #: While False the fields below are unused; the station follows
    #: RadioHistory's shared eq_bass_db/mid/treble/compressor_enabled and
    #: channel_mode.
    has_sound_enhancement_override: bool = False
    eq_bass_db: float = 0.0
    eq_mid_db: float = 0.0
    eq_treble_db: float = 0.0
    compressor_enabled: bool = False
    #: Channel mode (stereo/mono/left/right) for this station, part of the same
    #: per-station override; falls back to RadioHistory.channel_mode when the
    #: override is off. Lets a listener route one station to a single ear.
    channel_mode: str = "stereo"
    #: Night mode and OptiLab broadcast polish, also part of the per-station
    #: override so every Sound Enhancements setting can be remembered per
    #: station as well as shared; each falls back to the RadioHistory default
    #: while the override is off.
    night_mode_enabled: bool = False
    optilab_enabled: bool = False
    optilab_mode: str = "off"
    optilab_input_db: float = 0.0
    optilab_auto_adapt: int = 0
    #: "Use exact OptiLab processing when saving" for this station's recordings
    #: (see RadioHistory.optilab_exact). Saved files only; live listening is
    #: unaffected on purpose.
    optilab_exact: bool = False
    #: ... and through the engine while listening to this station (see
    #: RadioHistory.optilab_exact_live for what that costs).
    optilab_exact_live: bool = False
    #: This station's own time-shift length in minutes; -1 follows Preferences
    #: (``quill.core.radio.timeshift.resolve_minutes``; an idea from BlindRadio).
    timeshift_minutes: int = -1
    #: Your own tags ("Detroit Tigers, MLB"), searched with everything else and
    #: kept here so they travel with the favorite (quill.core.radio.station_tags).
    user_tags: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """A stable identity for de-duplication: RadioBrowser uuid when known,
        else the stream URL itself (custom stations have no uuid)."""
        return self.station.station_uuid or self.station.stream_url

    @property
    def display_label(self) -> str:
        """What lists, menus, and announcements call this favorite."""
        return self.custom_name or self.station.display_name


#: Marks a favorite that is a *place in the browse tree* rather than a stream:
#: a podcast show, a LibriVox book, a followed channel, a genre you keep coming
#: back to. Namespaced so it can never collide with a Radio Browser uuid.
PLACE_PREFIX = "browse:"


def place_station(node_id: str, label: str, *, source: str = "") -> RadioStation:
    """A favorite record standing for a browse *folder* rather than a stream.

    Favorites has always held things you play, which meant the only rows that
    could be saved were the leaves -- you could favorite one episode of a show
    and not the show ("add to favorites should be in the podcast context menu
    or frankly all context menus for all types", 2026-08-18).

    A place is stored in the same list, with the browse node id where the
    stream URL would go. It has no ``stream_url`` on purpose: nothing can
    accidentally try to play it, and every surface that renders favorites asks
    :func:`place_node_id` what it is.
    """
    return RadioStation(
        name=label,
        stream_url="",
        station_uuid=f"{PLACE_PREFIX}{node_id}",
        source=source,
    )


def place_node_id(station: object) -> str:
    """The browse node id behind a saved place, or "" for an ordinary station."""
    uuid = str(getattr(station, "station_uuid", "") or "")
    return uuid[len(PLACE_PREFIX) :] if uuid.startswith(PLACE_PREFIX) else ""


def is_place(station: object) -> bool:
    """Whether this favorite opens a branch instead of playing a stream."""
    return bool(place_node_id(station))


@dataclass(slots=True)
class RadioFavoritesStore:
    """All saved favorites, in display order."""

    favorites: list[FavoriteStation] = field(default_factory=list)
    #: Explicitly created folders (New Folder...), so a folder can exist and
    #: show in the tree before any station is filed into it. Entry folders
    #: (paths carried by favorites) are merged in by :meth:`folder_names`.
    folders: list[str] = field(default_factory=list)
    #: The file existed but could not be read when this store was loaded
    #: (#3396): a lock, a sync client or damage. Saving over it from an empty
    #: store would wipe every favorite, so :func:`save_favorites` reads again
    #: first and keeps what is on disk.
    read_failed: bool = False
    views: ViewCollection = field(default_factory=ViewCollection)
    station_views: ViewCollection = field(default_factory=ViewCollection)

    @property
    def presentation(self) -> Presentation:
        return self.views.active.presentation

    @presentation.setter
    def presentation(self, value: Presentation) -> None:
        self.views = replace(self.views, active=replace(self.views.active, presentation=value))

    def find(self, key: str) -> FavoriteStation | None:
        for favorite in self.favorites:
            if favorite.key == key:
                return favorite
        return None

    def contains(self, station: RadioStation) -> bool:
        key = station.station_uuid or station.stream_url
        return self.find(key) is not None

    def add(self, station: RadioStation, *, folder: str = "", custom: bool = False) -> bool:
        """Add *station*; False (and no change) when it is already here.

        The return value is item 11.6 from the store's side: it answered
        ``None`` either way, so callers announced "Added X to Favorites"
        whether or not anything had been.
        """
        if self.contains(station):
            return False
        self.favorites.append(FavoriteStation(station=station, folder=folder, custom=custom))
        return True

    def remove(self, key: str) -> bool:
        before = len(self.favorites)
        self.favorites = [f for f in self.favorites if f.key != key]
        if len(self.favorites) != before:
            self.presentation = self.presentation.prune(f.key for f in self.favorites)
        return len(self.favorites) != before

    def clear(self) -> int:
        """Remove every favorite, returning how many were removed (#1201).

        Folders are intentionally left intact -- like deleting a folder's
        contents, the structure survives so the user can refill it. Saving is
        the caller's responsibility (as with :meth:`add`/:meth:`remove`), and
        ``save_favorites`` snapshots the prior file first, so this is
        recoverable.
        """
        count = len(self.favorites)
        self.favorites = []
        self.views = ViewCollection()
        return count

    def move(self, key: str, *, delta: int) -> bool:
        """Shift the favorite identified by *key* up (-1) or down (+1),
        staying inside its own folder group: the swap partner is the nearest
        favorite in that direction with the same ``folder`` value, so display
        order inside a folder changes without tearing the entry out of it."""
        index = next((i for i, f in enumerate(self.favorites) if f.key == key), -1)
        if index < 0 or delta == 0:
            return False
        step = 1 if delta > 0 else -1
        folder = self.favorites[index].folder
        target = index + step
        while 0 <= target < len(self.favorites):
            if self.favorites[target].folder == folder:
                self.favorites[index], self.favorites[target] = (
                    self.favorites[target],
                    self.favorites[index],
                )
                return True
            target += step
        return False

    def move_to_position(self, key: str, position: int) -> bool:
        """Move to a one-based position without moving another folder's slots."""
        from quill.core.arrange import arrange

        item = self.find(key)
        if item is None:
            raise ValueError("The favorite changed. Choose it again.")
        slots = [i for i, favorite in enumerate(self.favorites) if favorite.folder == item.folder]
        by_key = {self.favorites[i].key: self.favorites[i] for i in slots}
        if len(by_key) != len(slots):
            raise ValueError("This folder contains duplicate station identities.")
        move = arrange(tuple(by_key), key, position)
        if move.changed:
            for index, station_key in zip(slots, move.order, strict=True):
                self.favorites[index] = by_key[station_key]
        return move.changed

    def neighbor_in_folder(self, key: str, step: int) -> FavoriteStation | None:
        """The nearest favorite in the same folder at direction *step* (+1 =
        below, -1 = above) from *key*, or None at the folder edge.

        Used to give a Move Up/Down a spoken point of reference ("now above
        Delilah Stream") instead of a bare "Moved down" (quill-radio #1)."""
        index = next((i for i, f in enumerate(self.favorites) if f.key == key), -1)
        if index < 0 or step == 0:
            return None
        folder = self.favorites[index].folder
        direction = 1 if step > 0 else -1
        target = index + direction
        while 0 <= target < len(self.favorites):
            if self.favorites[target].folder == folder:
                return self.favorites[target]
            target += direction
        return None

    def move_relative_to(self, key: str, target_key: str, *, before: bool) -> bool:
        """Place *key* directly above (*before*) or below the target favorite.

        The moved entry adopts the target's folder, so Move Above/Move Below
        across a folder boundary also files the station there -- the same
        semantics as reordering into a podcast Play Queue position.
        """
        if key == target_key:
            return False
        source = next((i for i, f in enumerate(self.favorites) if f.key == key), -1)
        if source < 0:
            return False
        entry = self.favorites.pop(source)
        target = next((i for i, f in enumerate(self.favorites) if f.key == target_key), -1)
        if target < 0:
            self.favorites.insert(source, entry)
            return False
        entry.folder = self.favorites[target].folder
        self.favorites.insert(target if before else target + 1, entry)
        return True

    def set_folder(self, key: str, folder: str) -> bool:
        """File the favorite under *folder* ("" returns it to the top level)."""
        favorite = self.find(key)
        if favorite is None:
            return False
        favorite.folder = folder.strip()
        return True

    def rename(self, key: str, custom_name: str) -> bool:
        """Give the favorite a user-chosen display name ("" restores the
        station's own directory name)."""
        favorite = self.find(key)
        if favorite is None:
            return False
        favorite.custom_name = custom_name.strip()
        return True

    def set_volume(self, key: str, volume_percent: int) -> bool:
        """Remember the preferred volume for this station (0-100)."""
        favorite = self.find(key)
        if favorite is None:
            return False
        favorite.volume_percent = max(0, min(100, int(volume_percent)))
        return True

    def clear_volume(self, key: str) -> bool:
        """Forget this station's own volume so it follows the shared one again.

        Not ``set_volume(key, -1)``: that clamps to 0-100 and would silence the
        station instead of clearing it. -1 is "no preference recorded", which is
        a different thing from "recorded as zero".
        """
        favorite = self.find(key)
        if favorite is None:
            return False
        favorite.volume_percent = -1
        return True

    def set_enhancement(
        self,
        key: str,
        *,
        bass_db: float,
        mid_db: float,
        treble_db: float,
        compressor_enabled: bool,
        channel_mode: str = "stereo",
        night_mode_enabled: bool = False,
        optilab_enabled: bool = False,
        optilab_mode: str = "off",
        optilab_input_db: float = 0.0,
        optilab_auto_adapt: int = 0,
        optilab_exact: bool = False,
        optilab_exact_live: bool = False,
    ) -> bool:
        """Give this station its own Sound Enhancements, overriding every shared
        default (RadioHistory's EQ/compressor, channel mode, night mode, and
        OptiLab broadcast polish) for this station only."""
        favorite = self.find(key)
        if favorite is None:
            return False
        favorite.has_sound_enhancement_override = True
        favorite.eq_bass_db = bass_db
        favorite.eq_mid_db = mid_db
        favorite.eq_treble_db = treble_db
        favorite.compressor_enabled = compressor_enabled
        favorite.channel_mode = channel_mode
        favorite.night_mode_enabled = night_mode_enabled
        favorite.optilab_enabled = optilab_enabled
        favorite.optilab_mode = optilab_mode
        favorite.optilab_input_db = optilab_input_db
        favorite.optilab_auto_adapt = optilab_auto_adapt
        favorite.optilab_exact = optilab_exact
        favorite.optilab_exact_live = optilab_exact_live
        return True

    def clear_enhancement_override(self, key: str) -> bool:
        """Go back to following the shared default for this station."""
        favorite = self.find(key)
        if favorite is None or not favorite.has_sound_enhancement_override:
            return False
        favorite.has_sound_enhancement_override = False
        return True

    def add_folder(self, path: str) -> bool:
        """Register a folder explicitly (it may hold no stations yet)."""
        cleaned = path.strip().strip("/")
        if not cleaned or cleaned in self.folder_names():
            return False
        self.folders.append(cleaned)
        return True

    def folder_names(self) -> list[str]:
        """Every folder path in display order: explicitly created folders
        first, then folders implied by the favorites that live in them."""
        seen: list[str] = []
        for path in self.folders:
            if path and path not in seen:
                seen.append(path)
        for favorite in self.favorites:
            if favorite.folder and favorite.folder not in seen:
                seen.append(favorite.folder)
        return seen

    def folders_in_display_order(self, sort: str = "manual") -> list[str]:
        """Folder paths in display order: alphabetical for "az"/"za", else the
        stored (manual) folder order from :meth:`folder_names`."""
        names = self.folder_names()
        if sort == "az":
            return sorted(names, key=str.casefold)
        if sort == "za":
            return sorted(names, key=str.casefold, reverse=True)
        return names

    def favorites_in_display_order(
        self, sort: str = "manual", folder_sorts: dict[str, str] | None = None
    ) -> list[FavoriteStation]:
        """Favorites arranged for display: within each folder (and at the top
        level) the stations follow that folder's effective sort -- a per-folder
        override from *folder_sorts* when present, else the global *sort*. Never
        mutates the stored list, so the manual Move Up/Down order (used by
        "manual", and restored when a listener switches back to it) survives."""
        overrides = folder_sorts or {}

        def _ordered(items: list[FavoriteStation], order: str) -> list[FavoriteStation]:
            if order == "az":
                return sorted(items, key=lambda f: natural_key(f.display_label))
            if order == "za":
                return sorted(items, key=lambda f: natural_key(f.display_label), reverse=True)
            return list(items)

        groups: dict[str, list[FavoriteStation]] = {}
        for fav in self.favorites:
            groups.setdefault(fav.folder, []).append(fav)
        result: list[FavoriteStation] = []
        for folder in ["", *self.folders_in_display_order(sort)]:
            items = groups.pop(folder, None)
            if items is None:
                continue
            order = overrides.get(folder, sort) if folder else sort
            result.extend(_ordered(items, order))
        for items in groups.values():  # any uncovered folder, stored order
            result.extend(items)
        return result

    def arrange_band(self, key: str, *, show_hidden: bool = False) -> tuple[str, ...]:
        item = self.find(key)
        if item is None:
            return ()
        keys = [f.key for f in self.favorites if f.folder == item.folder]
        if len(set(keys)) != len(keys):
            return ()
        return self.presentation.rows.band(
            self.presentation.project(keys, show_hidden=show_hidden), key
        )

    def move_arranged(self, key: str, position: int, *, show_hidden: bool = False) -> bool:
        from dataclasses import replace

        from quill.core.arrange import arrange

        rows = self.arrange_band(key, show_hidden=show_hidden)
        move = arrange(rows, key, position)
        if move.changed:
            if key in self.presentation.rows.pinned:
                self.presentation = replace(
                    self.presentation, rows=self.presentation.rows.save_band(move)
                )
            else:
                # Only visible same-band slots move, retaining hidden and pinned entries.
                by_key = {f.key: f for f in self.favorites if f.key in rows}
                slots = [index for index, f in enumerate(self.favorites) if f.key in rows]
                for index, station_id in zip(slots, move.order, strict=True):
                    self.favorites[index] = by_key[station_id]
        return move.changed

    def arranged_favorites(
        self,
        sort: str = "manual",
        folder_sorts: dict[str, str] | None = None,
        *,
        show_hidden: bool = False,
    ) -> list[FavoriteStation]:
        """Presentation only: pins stay within their folders and exports keep all stations."""
        groups: dict[str, list[FavoriteStation]] = {}
        for fav in self.favorites_in_display_order(sort, folder_sorts):
            groups.setdefault(fav.folder, []).append(fav)
        result: list[FavoriteStation] = []
        for items in groups.values():
            by_key = {f.key: f for f in items}
            if len(by_key) != len(items):
                result.extend(items)  # legacy duplicates cannot disappear
                continue
            result.extend(
                by_key[key] for key in self.presentation.project(by_key, show_hidden=show_hidden)
            )
        return result

    def rename_folder(self, old: str, new: str) -> int:
        """Rename a folder everywhere it appears; returns entries touched.

        Folders nest by path ("News/Morning" is Morning inside News), so the
        rename also carries every descendant folder along by rewriting the
        path prefix.
        """
        new = new.strip().strip("/")
        if not old or not new or old == new:
            return 0
        prefix = old + "/"
        count = 0
        for favorite in self.favorites:
            if favorite.folder == old:
                favorite.folder = new
                count += 1
            elif favorite.folder.startswith(prefix):
                favorite.folder = new + "/" + favorite.folder[len(prefix) :]
                count += 1
        self.folders = [
            new
            if path == old
            else (new + "/" + path[len(prefix) :] if path.startswith(prefix) else path)
            for path in self.folders
        ]
        return count

    def delete_folder(self, name: str) -> int:
        """Dissolve a folder and everything nested inside it: the stations
        move to the top level of the list (they are never deleted with the
        folder); returns entries touched."""
        prefix = name + "/"
        count = 0
        for favorite in self.favorites:
            if favorite.folder == name or favorite.folder.startswith(prefix):
                favorite.folder = ""
                count += 1
        self.folders = [
            path for path in self.folders if path != name and not path.startswith(prefix)
        ]
        return count

    def search(self, query: str) -> list[FavoriteStation]:
        """Favorites matching *query*, case-insensitive, in display order: name,
        country, language, the directory's tags and yours, folder, homepage, and
        the teams a station carries. Empty returns everything. The matching
        lives in :func:`quill.core.radio.station_lookup.search_favorites`."""
        from quill.core.radio.station_lookup import search_favorites

        return search_favorites(self, query)


def _store_path(data_dir: Path) -> Path:
    return data_dir / _FILE_NAME


def load_favorites(data_dir: Path) -> RadioFavoritesStore:
    """Read saved favorites.

    An absent file reads as empty. A file that exists but cannot be read or
    parsed also reads as empty, but the store is marked ``read_failed`` so the
    next save does not overwrite it (#3396).
    """
    path = _store_path(data_dir)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return RadioFavoritesStore()
    except (OSError, ValueError) as error:
        _log.warning("Radio favorites could not be read; keeping the file: %s", error)
        return RadioFavoritesStore(read_failed=True)
    return _parse_favorites(raw)


def _parse_favorites(raw: object) -> RadioFavoritesStore:
    """Build a store from the decoded JSON of a favorites file."""
    entries = raw.get("favorites") if isinstance(raw, dict) else None
    store = RadioFavoritesStore()
    if isinstance(raw, dict):
        store.views = (
            ViewCollection.read(raw.get("arrangement_views"))
            if "arrangement_views" in raw
            else ViewCollection(NamedView(Presentation.read(raw.get("arrangement"))))
        )
        store.station_views = ViewCollection.read(raw.get("station_views"))
        raw_folders = raw.get("folders")
        for path in raw_folders if isinstance(raw_folders, list) else []:
            if isinstance(path, str) and path.strip():
                store.folders.append(path.strip().strip("/"))
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        station_data = entry.get("station")
        if not isinstance(station_data, dict):
            continue
        station = RadioStation.from_dict(station_data)
        if station is None:
            continue
        volume = int(_coerce_float(entry.get("volume_percent", -1), -1.0))
        store.favorites.append(
            FavoriteStation(
                station=station,
                folder=str(entry.get("folder", "")),
                custom=bool(entry.get("custom", False)),
                custom_name=str(entry.get("custom_name", "")),
                volume_percent=volume if 0 <= volume <= 100 else -1,
                has_sound_enhancement_override=bool(
                    entry.get("has_sound_enhancement_override", False)
                ),
                eq_bass_db=clamp_eq_gain(_coerce_float(entry.get("eq_bass_db"), 0.0)),
                eq_mid_db=clamp_eq_gain(_coerce_float(entry.get("eq_mid_db"), 0.0)),
                eq_treble_db=clamp_eq_gain(_coerce_float(entry.get("eq_treble_db"), 0.0)),
                compressor_enabled=bool(entry.get("compressor_enabled", False)),
                channel_mode=(
                    str(entry.get("channel_mode"))
                    if entry.get("channel_mode") in ("stereo", "mono", "left", "right")
                    else "stereo"
                ),
                night_mode_enabled=bool(entry.get("night_mode_enabled", False)),
                optilab_enabled=bool(entry.get("optilab_enabled", False)),
                optilab_mode=(
                    str(entry.get("optilab_mode"))
                    if entry.get("optilab_mode") in ("off", "podcast", "stream", "limiter")
                    else "off"
                ),
                optilab_input_db=_coerce_float(entry.get("optilab_input_db"), 0.0),
                optilab_auto_adapt=max(
                    0, min(100, int(_coerce_float(entry.get("optilab_auto_adapt"), 0.0)))
                ),
                optilab_exact=bool(entry.get("optilab_exact", False)),
                optilab_exact_live=bool(entry.get("optilab_exact_live", False)),
                timeshift_minutes=normalise_station_minutes(entry.get("timeshift_minutes", -1)),
                user_tags=tags_from_json(entry.get("user_tags")),
            )
        )
    return store


def save_favorites(data_dir: Path, store: RadioFavoritesStore) -> None:
    """Persist favorites atomically, backing up the prior state before a change.

    A store whose load failed (#3396) first re-reads the file, so an empty
    in-memory copy never replaces favorites that are still on disk.
    """
    from quill.core.radio.favorites_safety import backup_favorites_file, recover_unread_file
    from quill.core.storage import write_json_atomic

    if store.read_failed and not recover_unread_file(data_dir, store, _parse_favorites):
        return
    payload = _payload(store)
    backup_favorites_file(data_dir, payload)
    write_json_atomic(_store_path(data_dir), payload)


def _payload(store: RadioFavoritesStore) -> dict:
    """The JSON a favorites file holds for *store*."""
    return {
        "folders": list(store.folders),
        "arrangement": store.presentation.write(),
        "arrangement_views": store.views.write(),
        "station_views": store.station_views.write(),
        "favorites": [
            {
                "station": favorite.station.to_dict(),
                "folder": favorite.folder,
                "custom": favorite.custom,
                "custom_name": favorite.custom_name,
                "volume_percent": favorite.volume_percent,
                "has_sound_enhancement_override": favorite.has_sound_enhancement_override,
                "eq_bass_db": favorite.eq_bass_db,
                "eq_mid_db": favorite.eq_mid_db,
                "eq_treble_db": favorite.eq_treble_db,
                "compressor_enabled": favorite.compressor_enabled,
                "channel_mode": favorite.channel_mode,
                "night_mode_enabled": favorite.night_mode_enabled,
                "optilab_enabled": favorite.optilab_enabled,
                "optilab_mode": favorite.optilab_mode,
                "optilab_input_db": favorite.optilab_input_db,
                "optilab_auto_adapt": favorite.optilab_auto_adapt,
                "optilab_exact": favorite.optilab_exact,
                "optilab_exact_live": favorite.optilab_exact_live,
                "timeshift_minutes": favorite.timeshift_minutes,
                "user_tags": list(favorite.user_tags),
            }
            for favorite in store.favorites
        ],
    }
