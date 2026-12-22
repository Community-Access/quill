"""What Quill Converter remembers between runs.

A converter used for one job -- "make my voice memos MP3" -- is used for the
same job again, and making somebody re-choose the format, preset, effects and
output folder every time is making them re-listen to four combo boxes. So the
last choices are kept in ``converter.json`` in the app's data folder (the
portable ``data\\`` folder when running from a stick), written atomically,
and read forgivingly: an unknown or damaged value falls back to the default
rather than stopping the app from opening.

Pure and wx-free.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from quill.core.audio.dsp import DspOptions
from quill.core.coerce import as_float

FILE_NAME = "converter.json"

#: Stamped into every save (the persistence contract); bump it, and teach
#: ``from_json`` the old shape, when a field changes meaning.
SCHEMA = 1


@dataclass(slots=True)
class ConverterSettings:
    """The Converter's remembered choices."""

    fmt: str = "mp3"
    audio_preset: str = "just_convert"
    video_preset: str = "video_same"
    effect: str = "none"
    chapters: str = "keep"  # quill.core.audio.chapter_plan: keep, list, pauses, every-N, none
    custom_effects: DspOptions = field(default_factory=DspOptions)
    dest_dir: str = ""
    start_s: float = 0.0
    end_s: float = 0.0
    on_existing: str = "rename"
    open_folder_when_done: bool = False
    # View > Advanced Options and what it holds (quill/apps/converter_advanced.py).
    # Empty strings are each choice's neutral "use the preset / keep the file's own".
    show_advanced: bool = False
    adv_bitrate: str = ""
    adv_rate: str = ""
    adv_channels: str = "keep"
    adv_depth: str = ""
    adv_polish: str = ""
    recurse: bool = True
    # Process with Auphonic (quill/apps/converter_auphonic.py): the last choices,
    # so a returning user is not asked again. Never the token -- that is in the
    # system's credential store, shared with the Audio Studio.
    auphonic_mode: str = "separate"
    auphonic_preset: str = ""  # a preset's uuid; "" is the account's default
    auphonic_preset_name: str = ""
    auphonic_processing: str = "preset"
    auphonic_denoise: bool = False
    auphonic_format: str = ""  # "" keeps the preset's outputs
    auphonic_bitrate: str = ""  # that format's, in kbps; "" is the format's default
    auphonic_only_mine: bool = False  # list only the presets the person saved
    # File > Preferences > Auphonic (beta): every Auphonic row, key and window is
    # hidden until this is checked (converter_menu.show_auphonic_rows). Off for a
    # new user; someone who had already used Auphonic starts with it on, decided
    # once by load() (auphonic_used_before). Turning it off deletes nothing.
    auphonic_beta: bool = False
    # File > Preferences, Auphonic (quill/apps/converter_auphonic_storage.py; the
    # rules are in quill/core/publish/auphonic_results.py). The most one upload
    # may be, in whole gigabytes: Quill Converter's own guard, not a limit of
    # Auphonic's, always 1 to 64. And where results are saved: "converter" (a
    # folder named after the file inside the output folder), "beside" (beside the
    # original file) or "custom" (auphonic_results_dir, a folder the person chose).
    auphonic_upload_limit_gb: float = 8.0
    auphonic_results: str = "converter"
    auphonic_results_dir: str = ""

    def to_json(self) -> dict[str, Any]:
        data = asdict(self)
        data["custom_effects"] = asdict(self.custom_effects)
        return data

    @classmethod
    def from_json(cls, data: object) -> ConverterSettings:
        if not isinstance(data, dict):
            return cls()
        out = cls()
        for item in fields(cls):
            if item.name == "custom_effects" or item.name not in data:
                continue
            value = data[item.name]
            default = getattr(out, item.name)
            if isinstance(default, bool):
                if isinstance(value, bool):
                    setattr(out, item.name, value)
            elif isinstance(default, float):
                setattr(out, item.name, as_float(value, default, lo=0.0))
            elif isinstance(value, str):
                setattr(out, item.name, value)
        out.custom_effects = _dsp_from_json(data.get("custom_effects"))
        # Validated, not trusted: a limit outside 1 to 64 GB is clamped, and an
        # unknown results choice is the Converter's own rule.
        from quill.core.publish.auphonic_results import clamp_limit_gb, result_mode

        out.auphonic_upload_limit_gb = clamp_limit_gb(out.auphonic_upload_limit_gb)
        out.auphonic_results = result_mode(out.auphonic_results)
        return out


def _dsp_from_json(data: object) -> DspOptions:
    if not isinstance(data, dict):
        return DspOptions()
    base = DspOptions()
    values: dict[str, Any] = {}
    for item in fields(DspOptions):
        if item.name not in data:
            continue
        value, default = data[item.name], getattr(base, item.name)
        if isinstance(default, bool) and isinstance(value, bool):
            values[item.name] = value
        elif isinstance(default, float):
            values[item.name] = as_float(value, default)
        elif isinstance(default, str) and isinstance(value, str):
            values[item.name] = value
    return DspOptions(**values)


def settings_path(data_dir: Path | None = None) -> Path:
    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    return data_dir / FILE_NAME


def load(data_dir: Path | None = None) -> ConverterSettings:
    """The remembered choices, or the defaults when there are none.

    A file written before Auphonic (beta) existed has no ``auphonic_beta``: the
    switch is decided then, from :func:`auphonic_used_before`, and saved at
    once, so the answer never changes under somebody between launches.
    """
    from quill.core.settings_recovery import read_json_keeping

    raw = read_json_keeping(settings_path(data_dir), app="Quill Converter")
    settings = ConverterSettings.from_json(raw)
    if not (isinstance(raw, dict) and isinstance(raw.get("auphonic_beta"), bool)):
        settings.auphonic_beta = auphonic_used_before(raw, data_dir)
        save(settings, data_dir)
    return settings


#: The Auphonic choices Process with Auphonic remembers once its window is OKed.
_AUPHONIC_CHOICES = (
    "auphonic_mode",
    "auphonic_preset",
    "auphonic_preset_name",
    "auphonic_processing",
    "auphonic_denoise",
    "auphonic_format",
)


def auphonic_used_before(data: object, data_dir: Path | None = None) -> bool:
    """Whether this person had already used Auphonic, so Auphonic (beta) starts on.

    Any one of these is enough, and all are read on this computer only: Auphonic
    choices remembered in *data* that differ from the defaults (the Process with
    Auphonic window was OKed), a production in Auphonic Production History or in
    Auphonic Work Waiting, or the family's Auphonic token in the credential store
    (shared with QUILL Studio, so an account set up there counts too). Nothing
    is ever contacted.
    """
    if isinstance(data, dict):
        defaults = ConverterSettings()
        if any(
            name in data and data[name] != getattr(defaults, name) for name in _AUPHONIC_CHOICES
        ):
            return True
    from quill.core.publish.auphonic_history import history_path, load_history
    from quill.core.publish.auphonic_plan import load_pending, pending_path

    if load_history(history_path(data_dir)) or load_pending(pending_path(data_dir)):
        return True
    return auphonic_token_stored()


def auphonic_token_stored() -> bool:
    """True when the family's Auphonic token is in this computer's credential store."""
    try:
        from quill.core.publish.auphonic import CREDENTIAL_TARGET
        from quill.platform.windows.credential_manager import load_generic_credential

        credential = load_generic_credential(CREDENTIAL_TARGET)
    except Exception:  # noqa: BLE001 - no credential store here means no token
        return False
    return credential is not None and bool((credential.secret or "").strip())


def save(settings: ConverterSettings, data_dir: Path | None = None) -> bool:
    """Remember *settings*. ``False`` when the disk said no; never raises.

    The failure is reported through :mod:`quill.core.persistence_outcome`, so
    the window's Activity says it once with Retry and Open Folder. It used to be
    swallowed, and a choice that worked all session was gone after a restart
    with nothing said (plan.md, settings review). The document is built when
    the write runs, from the object passed in, so Retry writes the choices as
    they are by then rather than the ones that failed.
    """
    from quill.core import storage
    from quill.core.persistence_outcome import guarded_write

    path = settings_path(data_dir)
    document = lambda: {"schema": SCHEMA, **settings.to_json()}  # noqa: E731 - built per write
    try:
        guarded_write(
            "Quill Converter settings", path, lambda: storage.write_json_atomic(path, document())
        )
    except OSError:
        return False
    return True


class BackgroundSaver:
    """Writes the remembered choices off the UI thread, coalescing requests.

    A field that saves as focus leaves it must not make the next control wait
    for the disk (a synced or network folder can take seconds), and must not
    lose the value either: requests collapse into one pending write, one
    worker performs it, and :meth:`flush` is what the window's shutdown calls
    so the last choice is on disk before the process ends. The worker saves
    the *live* settings object, as :func:`save` documents (the document is
    built when the write runs), so a Retry still writes the choices as they
    are by then. wx-free.
    """

    def __init__(self, settings: ConverterSettings, data_dir: Path | None = None) -> None:
        import threading

        self._settings = settings
        self._data_dir = data_dir
        self._lock = threading.Lock()
        self._pending = False
        self._worker: threading.Thread | None = None

    def save(self, *, background: bool = False) -> None:
        """Write the current choices: now, or soon and off the calling thread."""
        import threading

        if not background:
            save(self._settings, self._data_dir)
            return
        with self._lock:
            self._pending = True
            if self._worker is not None and self._worker.is_alive():
                return
            self._worker = threading.Thread(
                target=self._drain, daemon=True, name="converter-settings-save"
            )
            self._worker.start()

    def _drain(self) -> None:
        while True:
            with self._lock:
                if not self._pending:
                    self._worker = None
                    return
                self._pending = False
            save(self._settings, self._data_dir)

    def flush(self, timeout: float = 5.0) -> None:
        """Wait (bounded) for the queued write; never raises."""
        with self._lock:
            worker = self._worker
        if worker is not None:
            worker.join(timeout)


def load_with_saver() -> tuple[ConverterSettings, BackgroundSaver]:
    """The remembered choices and the saver that writes that same object."""
    settings = load()
    return settings, BackgroundSaver(settings)
