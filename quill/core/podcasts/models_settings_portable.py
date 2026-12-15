"""Portable Cast settings serialization, separate from the settings schema."""

from __future__ import annotations

from dataclasses import fields
from typing import TYPE_CHECKING

from quill.core.settings_portable import PortabilityReport, portable_export, portable_import

if TYPE_CHECKING:
    from quill.core.podcasts.models_settings import PodcastSettings


#: Settings that describe *this machine* rather than how the app behaves, and so
#: are left out of a portable backup. Where episodes are downloaded is a folder
#: on this computer, and the output device is a sound card on it -- a device
#: id carried to another machine names nothing there, or worse, names
#: something else. Everything else -- playback, the queue, folders, the
#: directory source -- is a preference that travels (#1501).
LOCAL_SETTINGS: frozenset[str] = frozenset({
    "download_root",
    "output_device",
})


def export_portable(settings: PodcastSettings) -> tuple[dict[str, object], PortabilityReport]:
    """These settings as a portable file, and what was left behind."""
    return portable_export(settings, app="cast", local_fields=LOCAL_SETTINGS)


def import_portable(raw: object) -> tuple[dict[str, object], PortabilityReport]:
    """The settings in *raw* this build can use, and what was different."""
    from quill.core.podcasts.models_settings import PodcastSettings

    known = frozenset(field.name for field in fields(PodcastSettings))
    return portable_import(raw, known=known, local_fields=LOCAL_SETTINGS)
