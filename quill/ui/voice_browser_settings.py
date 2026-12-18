"""The voice browser's voice lists and per-engine rate and speed (GATE-11 extract).

Kept beside :mod:`quill.ui.voice_browser_dialog`, which owns the controls:
these functions only decide which engine a control's value belongs to, so
the dialog stays one shape while engines with different ranges share a spin.
"""

from __future__ import annotations

from typing import Any

#: engine -> (label, minimum, maximum, step, settings attribute) for the speed spin.
#: Phonon holds together only between 0.85 and 1.3 times normal speed, so its
#: range says so rather than offering speeds the model breaks up at.
SPEED_RANGES: dict[str, tuple[str, float, float, float, str]] = {
    "kokoro": ("Speed (0.5-2.0):", 0.5, 2.0, 0.1, "read_aloud_kokoro_speed"),
    "phonon": ("Speed (0.85-1.3):", 0.85, 1.3, 0.05, "read_aloud_phonon_speed"),
}

#: engine -> (settings attribute, default) for engines on the shared rate spin.
_RATE_ATTRS: dict[str, tuple[str, int]] = {
    "dectalk": ("read_aloud_dectalk_rate", 200),
    "espeak": ("read_aloud_espeak_rate", 175),
    "macos": ("read_aloud_macos_rate", 175),
}


def configure_speed(label: Any, spin: Any, eng: str, settings: object) -> None:
    """Point the shared speed spin at *eng*'s range and saved value."""
    text, low, high, step, attr = SPEED_RANGES[eng]
    label.SetLabel(text)
    spin.SetRange(low, high)
    spin.SetIncrement(step)
    spin.SetValue(getattr(settings, attr, 1.0))


def store_speed(eng: str, settings: object, value: float) -> None:
    """Write the speed spin's *value* to the setting *eng* owns."""
    _label, low, high, _step, attr = SPEED_RANGES.get(eng, SPEED_RANGES["kokoro"])
    setattr(settings, attr, max(low, min(high, float(value))))


def borrow(settings: object) -> dict[str, Any]:
    """The rate, speed and volume values a preview may write, to give back after.

    Preview Selected Voice writes the unsaved controls into the live settings,
    because that is what the synthesizer reads (FUX-08). :func:`give_back`
    puts these back when the window closes, so a preview never becomes the
    saved value; OK then applies the window's own result as before.
    """
    attrs = ["read_aloud_volume", "read_aloud_rate"]
    attrs += [attr for attr, _default in _RATE_ATTRS.values()]
    attrs += [entry[4] for entry in SPEED_RANGES.values()]
    return {attr: getattr(settings, attr) for attr in attrs if hasattr(settings, attr)}


def give_back(settings: object, borrowed: dict[str, Any] | None) -> None:
    """Put back the values :func:`borrow` took."""
    for attr, value in (borrowed or {}).items():
        setattr(settings, attr, value)


def collect(
    eng: str, settings: object, *, rate: int, volume: int, pitch: int, speed: float
) -> dict:
    """The result fields: the live controls for *eng*, saved values for the rest."""
    values: dict[str, Any] = {"rate": rate, "volume": volume, "pitch": pitch}
    for engine, (attr, default) in _RATE_ATTRS.items():
        values[f"{engine}_rate"] = rate if eng == engine else getattr(settings, attr, default)
    for engine, (_label, _lo, _hi, _step, attr) in SPEED_RANGES.items():
        values[f"{engine}_speed"] = speed if eng == engine else getattr(settings, attr, 1.0)
    return values


def engine_voices(eng: str, *, piper_model_dir: Any = None, elevenlabs_api_key: str = "") -> list:
    """The voices *eng* offers, shared by the voice browser and the batch wizard."""
    from quill.core import read_aloud as ra

    listers = {
        "dectalk": ra.list_dectalk_voices,
        "piper": lambda: ra.list_piper_catalog_voices(piper_model_dir),
        "kokoro": ra.list_kokoro_voices,
        "phonon": ra.list_phonon_voices,
        "espeak": ra.list_espeak_voices,
        "macos": ra.list_macos_voices,
        "elevenlabs": lambda: ra.list_elevenlabs_voices(elevenlabs_api_key),
    }
    # sapi5: every installed system voice, whatever its language (#813 follow-on).
    return listers.get(eng, ra.list_voices)()


def row_labels(engine: str, voices: list[Any]) -> list[str]:
    """Announce the actual state while browsing. A missing pack is not a CPU error."""
    missing = "  [not downloaded]"
    if engine == "phonon":
        from quill.core.speech.phonon_tts import phonon_status

        missing = {
            "cpu": "  [needs AVX2]",
            "engine": "  [engine missing]",
            "downloading": "  [downloading]",
            "model": "  [not downloaded, Enter for a one-time download of about 75 MB]",
        }.get(phonon_status(), "")
    labels = []
    for voice in voices:
        accent = getattr(voice, "accent", "")
        description = getattr(voice, "description", "")
        meta = " · ".join(value for value in (accent, description) if value)
        tag = "" if getattr(voice, "installed", True) else missing
        if tag and engine == "phonon" and voice.id.startswith("phonon-extra:"):
            # An optional Gradium voice: Phonon itself works, this one voice
            # is simply not downloaded yet (#4448).
            if missing == "":
                tag = "  [not downloaded]"
        labels.append(f"{voice.name}  —  {meta}{tag}" if meta else f"{voice.name}{tag}")
    return labels


def download_allowed(engine: str, voice: Any) -> bool:
    """Phonon's own voices ship with it; only an optional Gradium voice downloads."""
    if engine != "phonon":
        return True
    return str(voice.id).startswith("phonon-extra:") and not getattr(voice, "installed", True)


def not_downloaded_hint(engine: str) -> str:
    if engine == "phonon":
        return "Not downloaded. Download Voice gets it from Gradium under Apache 2.0."
    return "Not downloaded. Preview plays a sample; use Download Voice for full quality."


def missing_hint(engine: str) -> str:
    if engine == "phonon":
        from quill.core.speech.phonon_tts import phonon_status, unavailable_message

        return unavailable_message(phonon_status())
    return {
        "dectalk": "DECtalk is not installed. QUILL does not distribute it.",
        "piper": "Piper is not installed. Use the download button to get it.",
        "espeak": "eSpeak-NG is not installed. Use the download button to get it.",
        "kokoro": "Kokoro models are not downloaded. Use the download button to get them.",
    }.get(engine, f"{engine} is not available.")


def current_voice_id(s: Any, eng: str) -> str:
    from pathlib import Path as _Path

    if eng == "dectalk":
        return str(getattr(s, "read_aloud_dectalk_voice", "") or "paul")
    if eng == "piper":
        model = str(getattr(s, "read_aloud_piper_model", "") or "")
        return _Path(model).stem if model else ""
    if eng == "kokoro":
        return str(getattr(s, "read_aloud_kokoro_voice", "") or "af_heart")
    if eng == "phonon":
        return str(getattr(s, "read_aloud_phonon_voice", "") or "default")
    if eng == "espeak":
        raw = str(getattr(s, "read_aloud_espeak_voice", "") or "en-gb")
        return raw.split("+")[0]  # strip stored variant for list matching
    if eng == "macos":
        return str(getattr(s, "read_aloud_macos_voice", "") or "")
    if eng == "elevenlabs":
        return str(getattr(s, "read_aloud_elevenlabs_voice", "") or "")
    return str(getattr(s, "read_aloud_voice", "") or "")
