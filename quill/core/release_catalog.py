"""The one release catalogue for every Windows QuillVille product.

Versions, build scripts, feed entries, sibling checks and the family build
command must all agree with this list. A new standalone wrapper is not a
release product until it is named here; a held product may have no installer
yet, but it cannot disappear silently from the maintenance inventory.

Nothing here says whether an app is *released*. That used to be a hand-set
``released`` flag, and it disagreed with reality in both directions; since
2026-12-23 (``qv.md``, owner decision Q13) an app is offered in QuillVille when
its signs are there (:mod:`quill.core.quillville.signs`), and ``wave="held"``
is the one veto an owner keeps.

An app whose code and releases live in a repository of its own (Perspective
Meetings) is not a row here: it is an :class:`ExternalProduct` in
:data:`EXTERNAL_PRODUCTS`, which QuillVille and the signed feed tools read
beside this list and nothing else does.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from types import MappingProxyType
from typing import Literal

from quill.core.release_catalog_external import (
    EXTERNAL_ASSET_KINDS,
    EXTERNAL_BY_KEY,
    EXTERNAL_PRODUCTS,
    MAIN_REPO,
    ExternalProduct,
)

ReleaseWave = Literal["platform", "companion", "later", "held"]


@dataclass(frozen=True, slots=True)
class ReleaseProduct:
    """One product's source and release identity."""

    key: str
    name: str
    tag_prefix: str
    asset_prefix: str
    version_file: str
    version_constant: str
    version_module: str
    build_file: str
    build_constant: str
    changelog: str
    build_entry: str = ""
    wave: ReleaseWave = "held"
    shared_runtime: bool = True
    wrapper: str = ""
    snapshot_files: tuple[str, ...] = ()
    data_location: Literal["quill_data", "lite_data", "beacon_data", "social_data"] = "quill_data"
    asset_match_prefix: str = ""
    release_menu_file: str = ""
    # Source-only apps may have a build without appearing in QuillVille.
    in_quillville: bool = True
    #: Its own copies read its own signed v2 feed (an updater profile, a
    #: Release Channel window) while it is still held. Held still keeps the
    #: publishing side shut -- the feed tools, Dev builds and sibling offers --
    #: until the owner un-holds it; until a feed is published the check falls
    #: back to the GitHub listing, as every app's does (``feed_fetch``).
    own_feed: bool = False

    @property
    def buildable(self) -> bool:
        return bool(self.build_entry)

    @property
    def channels_enabled(self) -> bool:
        return self.buildable and self.wave != "held"

    @property
    def has_updater_profile(self) -> bool:
        """Whether its own update check and channel window use the signed v2 feed."""
        return self.channels_enabled or (self.buildable and self.own_feed)

    @property
    def tag_key(self) -> str:
        if self.key == "quill":
            return ""
        if self.key == "quilllite":
            return "lite"
        return self.key

    @property
    def module_name(self) -> str:
        return self.version_module

    @property
    def lookup_asset_prefix(self) -> str:
        return self.asset_match_prefix or self.asset_prefix


PRODUCTS: tuple[ReleaseProduct, ...] = (
    ReleaseProduct(
        "quill",
        "QUILL",
        "v",
        "Quill",
        "quill/__init__.py",
        "__version__",
        "quill",
        "quill/__init__.py",
        "__build__",
        "CHANGELOG.md",
        "scripts/build_windows_distribution.py",
        "platform",
        False,
        snapshot_files=("settings.json", "keymap.json"),
        release_menu_file="quill/ui/main_frame_updates.py",
    ),
    ReleaseProduct(
        "quilllite",
        "QUILL Lite",
        "quill-lite-v",
        "QuillLite",
        "quill/core/lite/__init__.py",
        "APP_VERSION",
        "quill.core.lite",
        "quill/core/lite/__init__.py",
        "APP_BUILD",
        "standalone/quilllite/docs/CHANGELOG.md",
        "standalone/quilllite/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/quilllite",
        ("settings.json", "lite_keymap.json"),
        "lite_data",
        release_menu_file="quill/apps/lite_updates.py",
    ),
    # QuillVille, the family's own app: it installs, opens and updates every
    # other row here (quillville-hub.md). Held until the owner says so.
    # Its tag follows the family convention, ``quill-quillville-v``: the PRD's
    # ``quillville-v`` is not a tag ``quill.core.release_tags`` can parse, so no
    # copy of QuillVille could ever see its own updates under it.
    ReleaseProduct(
        "quillville",
        "QuillVille",
        "quill-quillville-v",
        "Quill-QuillVille",
        "quill/apps/quillville.py",
        "_VERSION",
        "quill.apps.quillville",
        "quill/apps/quillville.py",
        "_BUILD",
        "standalone/quillville/docs/CHANGELOG.md",
        "standalone/quillville/scripts/build_release.ps1",
        # Un-held 2026-12-24 for its 1.0.0 release (owner's go; qv.md
        # section 4, item 3), so the feed tools can list and promote it.
        "platform",
        True,
        "standalone/quillville",
        ("quillville.json",),
        release_menu_file="quill/apps/quillville_menus.py",
        # Its own signed feed and updater profile come with the wave now; the
        # own_feed flag that gave them to it while held is no longer needed.
    ),
    ReleaseProduct(
        "quillpress",
        "QuillPress",
        "quill-quillpress-v",
        "Quill-Press",
        "quill/apps/quillpress.py",
        "_VERSION",
        "quill.apps.quillpress",
        "quill/apps/quillpress.py",
        "_BUILD",
        "standalone/quillpress/docs/CHANGELOG.md",
        "standalone/quillpress/scripts/build_release.ps1",
        wave="held",
        shared_runtime=True,
        wrapper="standalone/quillpress",
    ),
    ReleaseProduct(
        "quillgithub",
        "Quill GitHub",
        "quill-quillgithub-v",
        "Quill-GitHub",
        "quill/apps/quillgithub.py",
        "_VERSION",
        "quill.apps.quillgithub",
        "quill/apps/quillgithub.py",
        "_BUILD",
        "standalone/quillgithub/docs/CHANGELOG.md",
        "standalone/quillgithub/scripts/build_release.ps1",
        wave="held",
        shared_runtime=True,
        wrapper="standalone/quillgithub",
    ),
    ReleaseProduct(
        "radio",
        "Quill Radio",
        "quill-radio-v",
        "Quill-Radio",
        "quill/apps/radio.py",
        "_VERSION",
        "quill.apps.radio",
        "quill/apps/radio.py",
        "_BUILD",
        "standalone/radio/docs/CHANGELOG.md",
        "standalone/radio/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/radio",
        release_menu_file="quill/apps/radio_menu_bar.py",
    ),
    ReleaseProduct(
        "cast",
        "QUILL Cast",
        "quill-cast-v",
        "Quill-Cast",
        "quill/apps/podcasts_menu.py",
        "APP_VERSION",
        "quill.apps.podcasts_menu",
        "quill/apps/podcasts_menu.py",
        "APP_BUILD",
        "standalone/cast/docs/CHANGELOG.md",
        "standalone/cast/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/cast",
        release_menu_file="quill/apps/podcasts_menu.py",
    ),
    ReleaseProduct(
        "transcribe",
        "QUILL Transcribe",
        "quill-transcribe-v",
        "QUILL-Transcribe",
        "quill/apps/transcribe.py",
        "_VERSION",
        "quill.apps.transcribe",
        "quill/apps/transcribe.py",
        "_BUILD",
        "standalone/transcribe/docs/CHANGELOG.md",
        "standalone/transcribe/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/transcribe",
        ("transcribe.json",),
        release_menu_file="quill/apps/transcribe_menus.py",
    ),
    ReleaseProduct(
        "converter",
        "Quill Converter",
        "quill-converter-v",
        "Quill-Converter",
        "quill/apps/converter.py",
        "_VERSION",
        "quill.apps.converter",
        "quill/apps/converter.py",
        "_BUILD",
        "standalone/converter/docs/CHANGELOG.md",
        "standalone/converter/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/converter",
        ("converter.json", "converter-queue.json"),
        release_menu_file="quill/apps/converter_menu.py",
    ),
    ReleaseProduct(
        "studio",
        "QUILL Studio",
        "quill-studio-v",
        "QUILL-Audio-Studio",
        "quill/apps/studio.py",
        "_VERSION",
        "quill.apps.studio",
        "quill/apps/studio.py",
        "_BUILD",
        "standalone/studio/docs/CHANGELOG.md",
        "standalone/studio/scripts/build_release.ps1",
        "companion",
        True,
        "standalone/studio",
        (
            "studio-ai.json",
            "audio_studio_book_prefs.json",
            "audio_studio_history.json",
            "audio_studio_library.json",
            "audio_studio_play_queue.json",
            "audio_studio_sleep_timer.json",
        ),
        "quill_data",
        "Quill-Audio",
        "quill/apps/studio.py",
    ),
    ReleaseProduct(
        "capture",
        "QUILL Capture",
        "quill-capture-v",
        "QuillCapture",
        "quill/apps/capture.py",
        "_VERSION",
        "quill.apps.capture",
        "quill/apps/capture.py",
        "_BUILD",
        "standalone/capture/CHANGELOG.md",
        # Like Scan, Capture builds from its own script, outside family publishing.
        # In QuillVille since 2026-12-22 (owner decision); held and unreleased,
        # so only a development build lists it until it ships.
        wave="held",
        shared_runtime=False,
    ),
    ReleaseProduct(
        "quillscan",
        "QUILL Scan",
        "quill-quillscan-v",
        "QuillScan",
        "quill/apps/scan_version.py",
        "VERSION",
        "quill.apps.scan_version",
        "quill/apps/scan_version.py",
        "BUILD",
        "standalone/quillscan/docs/CHANGELOG.md",
        # Released on the signed v2 feed and in QuillVille from 1.3.0 (owner,
        # 2026-12-26). It still builds from its own script with its own Python
        # and the native PageScan wheel, so the nightly Dev build leaves it out
        # (release_feed_dev.DEV_BUILD_EXCLUDED).
        "standalone/quillscan/scripts/build_release.ps1",
        "companion",
        False,
        release_menu_file="quill/apps/scan_help_commands.py",
    ),
    ReleaseProduct(
        "player",
        "QUILL Player",
        "quill-player-v",
        "Quill-Player",
        "quill/apps/player.py",
        "_VERSION",
        "quill.apps.player",
        "quill/apps/player.py",
        "_BUILD",
        "standalone/player/docs/CHANGELOG.md",
        # Its own installer since 2026-12-15 (owner decision). Un-held
        # 2026-12-27 for its 1.0.0 release (owner: "when Player is ready
        # release it as well"), so it has channels, an updater profile and a
        # signed v2 feed, and the feed tools can publish and promote it.
        "standalone/player/scripts/build_release.ps1",
        wave="companion",
        wrapper="standalone/player",
        # No snapshot files, on purpose. A channel snapshot keeps what a
        # rollback needs to put back. Player's own file, media-player-app.json,
        # holds only this computer's sound card and a few switches; the data a
        # listener would miss lives in shared QUILL files --
        # listening_positions.json (QUILL's Workbench player keeps its places
        # there too) and media_bookmarks.json (Cast's and Radio's bookmarks
        # too). A Player rollback that restored those would wind back the
        # other apps' places, so they stay with the apps that share them.
        release_menu_file="quill/apps/player_menus.py",
    ),
    ReleaseProduct(
        "inkwell",
        "Quill Inkwell",
        "quill-inkwell-v",
        "Quill-Inkwell",
        "quill/apps/inkwell.py",
        "_VERSION",
        "quill.apps.inkwell",
        "quill/apps/inkwell.py",
        "_BUILD",
        "standalone/inkwell/docs/CHANGELOG.md",
        "standalone/inkwell/scripts/build_release.ps1",
        "companion",
        True,
        "standalone/inkwell",
        ("inkwell.json",),
        release_menu_file="quill/apps/inkwell.py",
    ),
    ReleaseProduct(
        "weather",
        "Quill Weather",
        "quill-weather-v",
        "Quill-Weather",
        "quill/apps/weather.py",
        "_VERSION",
        "quill.apps.weather",
        "quill/apps/weather.py",
        "_BUILD",
        "standalone/weather/docs/CHANGELOG.md",
        "standalone/weather/scripts/build_release.ps1",
        "platform",
        True,
        "standalone/weather",
        ("weather_settings.json",),
        release_menu_file="quill/apps/weather.py",
    ),
    ReleaseProduct(
        "social",
        "QUILL Social",
        "quill-social-v",
        "QUILL-Social",
        "quill/apps/social/__init__.py",
        "__version__",
        "quill.apps.social",
        "quill/apps/social/__init__.py",
        "__build__",
        "standalone/social/CHANGELOG.md",
        "standalone/social/scripts/build_release.ps1",
        "later",
        True,
        "standalone/social",
        ("a11y.json", "keymap.json", "mastodon_apps.json"),
        "social_data",
        release_menu_file="quill/apps/social/ui/frame_menu.py",
    ),
    ReleaseProduct(
        "beacon",
        "Quill Beacon",
        "quill-beacon-v",
        "Quill-Beacon",
        "quill/apps/beacon/app.py",
        "_VERSION",
        "quill.apps.beacon.app",
        "quill/apps/beacon/app.py",
        "_BUILD",
        "standalone/beacon/CHANGELOG.md",
        "standalone/beacon/scripts/build_release.ps1",
        "later",
        True,
        "standalone/beacon",
        (
            "a11y.json",
            "player_settings.json",
            "routing.json",
            "sync_config.json",
            "sync_conflicts.json",
        ),
        "beacon_data",
        release_menu_file="quill/apps/beacon/app.py",
    ),
)

BY_KEY: MappingProxyType[str, ReleaseProduct] = MappingProxyType({
    product.key: product for product in PRODUCTS
})


def feed_enabled(key: str) -> bool:
    """Whether the signed v2 feed tools may list *key*: a channel-enabled family
    product, or an external app its owner has not held."""
    if key in BY_KEY:
        return BY_KEY[key].channels_enabled
    external = EXTERNAL_BY_KEY.get(key)
    return external is not None and external.channels_enabled


def release_repo(key: str) -> str:
    """The repository *key*'s releases are on."""
    external = EXTERNAL_BY_KEY.get(key)
    return external.repo if external is not None else MAIN_REPO


PLATFORM_VARIANTS = frozenset({"radio-mac", "weather-ios"})


def product(key: str) -> ReleaseProduct:
    return BY_KEY[key]


def version_parts(key: str) -> tuple[str, int]:
    """The version/build for *key*, source-only when files are present."""
    found = product(key)
    root = Path(__file__).resolve().parents[2]
    version_path = root / found.version_file
    build_path = root / found.build_file
    if version_path.is_file() and build_path.is_file():
        version_text = version_path.read_text(encoding="utf-8")
        build_text = build_path.read_text(encoding="utf-8")
        version_match = re.search(
            rf"^{re.escape(found.version_constant)}\s*(?::[^=\n]+)?=\s*['\"]([^'\"]+)['\"]",
            version_text,
            re.M,
        )
        build_match = re.search(
            rf"^{re.escape(found.build_constant)}\s*(?::[^=\n]+)?=\s*(\d+)",
            build_text,
            re.M,
        )
        if version_match is not None and build_match is not None:
            return version_match.group(1), int(build_match.group(1))
    module = import_module(found.version_module)
    return (
        str(getattr(module, found.version_constant)),
        int(getattr(module, found.build_constant, 0) or 0),
    )


def installed_version(key: str, *, current: bool = True) -> str:
    """The version of *key*'s own installed copy, falling back to the running source.

    The one keyed reading of an app's version (:mod:`quill.core.app_version`
    has the order and why). *current* is the running app; ``current=False``
    reads a sibling's copy -- its marker, its Uninstall entry, its launcher --
    and falls back to the runtime's constant only when no copy of it is found.
    """
    from quill.core.app_version import folder_version, full_version
    from quill.core.app_version import installed_version as own_version

    version, build = version_parts(key)
    if current:
        return own_version(version, build=build)
    from quill.core.runtime_apps import RUNTIME_APPS, installed_launcher

    app = next((entry for entry in RUNTIME_APPS if entry.ref_id == key), None)
    launcher = installed_launcher(app) if app is not None else None
    if launcher is not None:
        sibling = folder_version(launcher.parent, launcher)
        if sibling:
            return sibling
    return full_version(version, build)


def data_dir(key: str) -> Path:
    """The product's real data root, including independent later-wave apps."""
    found = product(key)
    if found.data_location == "lite_data":
        from quill.core.lite.paths import data_dir as lite_data_dir

        return lite_data_dir()
    if found.data_location == "beacon_data":
        beacon_paths = import_module("quill.apps.beacon.paths")
        beacon_data_dir = beacon_paths.data_dir

        return Path(beacon_data_dir())
    if found.data_location == "social_data":
        social_paths = import_module("quill.apps.social.paths")
        social_data_dir = social_paths.data_dir

        return Path(social_data_dir())
    from quill.core.paths import app_data_dir

    return app_data_dir()


__all__ = [
    "BY_KEY",
    "EXTERNAL_ASSET_KINDS",
    "EXTERNAL_BY_KEY",
    "EXTERNAL_PRODUCTS",
    "MAIN_REPO",
    "PLATFORM_VARIANTS",
    "PRODUCTS",
    "ExternalProduct",
    "ReleaseProduct",
    "ReleaseWave",
    "data_dir",
    "feed_enabled",
    "installed_version",
    "product",
    "release_repo",
    "version_parts",
]
