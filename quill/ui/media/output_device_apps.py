"""How each QuillVille app answers "which sound card do you play through?".

:mod:`quill.ui.media.output_device` owns the picker; this owns the four facts
each app has to supply it with (:class:`~quill.ui.media.output_device.OutputDeviceBinding`):
its name, the engine actually playing, the device it saved last time, and how
to save a new one.

They live together rather than in each app because they are the same short
answer four times over, and because keeping them beside the picker is what
stops the next app from doing what Cast did -- shipping the menu item with no
way to answer it. An app's own module keeps a two-line forwarder, which is also
what keeps GATE-11 honest: this capability grew three modules past their
ceilings at once, and the ceiling is the signal that a shared thing wanted a
shared home.

Every binding asks the app for the engine rather than asking the machine what
it has installed. A computer with libmpv present can still be playing on the
classic ``wx.media`` control, which has no device API at all, and only the live
engine knows which it is.
"""

from __future__ import annotations

from typing import Any

from quill.ui.media.output_device import OutputDeviceBinding

__all__ = ["cast_binding", "media_player_binding", "read_device_pref", "save_device_pref"]

#: The Media Player's own preferences file -- the same one-file shape Audio
#: Studio uses. Only machine-local things live in it, so it is never part of a
#: portable backup: a device id names hardware on THIS computer, and carried
#: elsewhere it names nothing, or something else.
MEDIA_PLAYER_PREFS = "media-player-app.json"

#: The key inside it, matching the name the media config already reserves.
MEDIA_PLAYER_DEVICE_KEY = "media_output_device"


def read_device_pref(filename: str, key: str) -> str:
    """The device saved in a small per-app prefs file ("" when there is none).

    Never raises: an unreadable or half-written prefs file means the system
    default, which is the state every app starts in anyway.
    """
    from quill.core.paths import app_data_dir
    from quill.core.storage import read_json

    try:
        data = read_json(app_data_dir() / filename, {})
    except Exception:  # noqa: BLE001 - unreadable prefs mean the default
        return ""
    if not isinstance(data, dict):
        return ""
    return str(data.get(key, "") or "")


def save_device_pref(filename: str, key: str, device: str) -> bool:
    """Remember *device* for the next launch; never raising.

    Reads the file back as it writes, so this writes one key rather than
    replacing whatever else the app keeps beside it -- and so does Retry. A
    failure is said once, in Activity, with Retry (the family settings audit:
    it used to be swallowed); ``False`` then, and the device stays in use for
    this session.
    """
    from quill.core import storage
    from quill.core.paths import app_data_dir
    from quill.core.reported_save import save_reported

    path = app_data_dir() / filename

    def current() -> dict[str, object]:
        data = storage.read_json(path, {})
        return dict(data) if isinstance(data, dict) else {}

    return save_reported(
        "QUILL Player's settings",
        path,
        lambda: storage.write_json_atomic(path, {**current(), key: device}),
    )


def own_audio_device(host: Any) -> str | None:
    """The sound card an app's *own audio* plays on, for its sounds to follow.

    None for an app with no audio of its own -- QUILL, QUILL Lite, Weather and
    the rest -- which is what keeps "Same as its audio" out of their App
    Sounds chooser (ui/app_sounds). Asked by app id rather than by a method on
    the frame, because Radio's and Cast's players are mixins QUILL hosts too,
    and inside QUILL the editor's sounds must not follow a station.
    """
    app = str(getattr(host, "_app_sounds_id", "") or "")
    if app == "radio":
        return str(getattr(getattr(host, "_radio_history", None), "output_device", "") or "")
    if app == "cast":
        library = getattr(host, "_podcast_library", None)
        settings = getattr(library, "settings", None)
        return str(getattr(settings, "output_device", "") or "")
    if app == "player":
        return read_device_pref(MEDIA_PLAYER_PREFS, MEDIA_PLAYER_DEVICE_KEY)
    return None


def media_player_binding(app: Any) -> OutputDeviceBinding | None:
    """QUILL Player: the transport panel holds the engine and the device.

    None while the panel is still being built -- the command then falls through
    to the routes :func:`~quill.ui.media.output_device.choose_output_device`
    already has, rather than costing the listener the keystroke.
    """
    player = getattr(app, "_player", None)
    if player is None:
        return None

    def _save(device: str) -> None:
        save_device_pref(MEDIA_PLAYER_PREFS, MEDIA_PLAYER_DEVICE_KEY, device)
        if not callable(getattr(player, "apply_output_choice", None)):
            player.set_output_device(device)

    return OutputDeviceBinding(
        app_name="QUILL Player",
        engine=player.output_engine(),
        current=player.output_device(),
        save=_save,
        apply=getattr(player, "apply_output_choice", None),
    )


def cast_binding(host: Any) -> OutputDeviceBinding | None:
    """QUILL Cast: the podcast controller holds the engine, the library the setting.

    Cast shipped the menu item with no way to answer it -- the engines it played
    through had no device API, so the command could only explain that Windows'
    own Sound settings were the route. Both engines can be pointed at a card
    now (2026-09-29), so the item does what its name says.

    The setting goes through the host's own save path, which knows when a large
    library has to coalesce its writes instead of writing inline.
    """
    controller = getattr(host, "_podcast_controller", None)
    library = getattr(host, "_podcast_library", None)
    if controller is None or library is None:
        return None

    def _save(device: str) -> None:
        library.settings.output_device = device
        host._save_podcast_library()

    return OutputDeviceBinding(
        app_name="QUILL Cast",
        engine=controller.output_engine(),
        current=library.settings.output_device,
        save=_save,
    )
