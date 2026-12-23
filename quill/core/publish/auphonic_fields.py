"""Per-field "use the preset / set it myself / turn it off" for Auphonic (#2200 PR 5).

Until now ``processing`` was a whole-mode switch: the preset as it is, Quick
cleanup, or Custom processing -- and Custom replaced *all* of the preset's
processing with its own values. That is a blunt tool for a person whose preset
is right except for the loudness. This module is the finer one: for each field
the person says, on its own, one of

* **Use the preset's** -- nothing is sent for the field, so Auphonic applies
  whatever the preset says (the default for every field);
* **Set it myself** -- one value from the field's own list is sent;
* **Turn it off** -- the field's "off" is sent, where the field has one.

Every other field keeps the preset's value. That is the rule Accessible Auphonic
documents ("a custom choice replaces only that one field") and the one the
whole-mode switch could not honour.

Pure and wx-free: no network, no files. What the preset says for a field is
*read* by the person pressing a button (:mod:`quill.core.publish.auphonic_presets`)
and handed in as the preset's ``algorithms`` dict; with none, the words say the
preset's value has not been read rather than guessing it. Names and value lists
are the ones Quill already sends for Custom processing
(:mod:`quill.core.publish.auphonic_options`); every field name here is in
:data:`FIELD_NAMES_STATUS` with how it was checked.

UNVERIFIED against a live production: that Auphonic treats a field *absent*
from a production body as "use the preset's value" (the API pages say a
production starts from its preset's settings and the body overrides them, but
this was read through a summarising reader, not seen on a live account), and
the exact form of each "off" value. The live run (#2200) must confirm both.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic_options as opt
from quill.core.publish import auphonic_tracks as tracks_mod

USE_PRESET = "preset"
SET = "set"
OFF = "off"

MASTER = "master"  # the final mix's / a single production's
TRACK = "track"  # each track's (a single production's, too)


class AuphonicFieldsError(CodedError):
    """A field plan was asked for something it cannot send."""

    code = "QUILL-PUBLISH-AUPHONIC-FIELDS"


#: Where each name was read; the same honesty as ``FIELD_STATUS`` in auphonic_tracks.
FIELD_NAMES_STATUS: dict[str, str] = {
    "leveler": "algorithms.json + multitrack page",
    "normloudness": "algorithms.json",
    "loudnesstarget": "algorithms.json + multitrack page",
    "maxpeak": "algorithms.json + multitrack page",
    "filtering": "algorithms.json + multitrack page",
    "denoise": "algorithms.json + multitrack page",
    "denoiseamount": "algorithms.json + multitrack page",
    "denoisemethod": "algorithms.json + multitrack page",
    "deverbamount": "algorithms.json",
    "debreathamount": "algorithms.json + multitrack page",
    "levelerstrength": "algorithms.json + multitrack page (a percent, 0 to 120 here)",
    "dehum": "algorithms.json + multitrack page (0 is automatic; no off value is sent)",
    "loudnessmethod": "algorithms.json + multitrack page (never loudnesstype)",
    "compressor": (
        "algorithms.json + multitrack page, per track. UNVERIFIED on a single "
        'production, and that "off" is its off value; sent only when chosen'
    ),
    "filtermethod": (
        "algorithms.json + multitrack page, per track. UNVERIFIED on a single "
        "production; sent only when chosen"
    ),
    "what Studio Voice costs": (
        "UNVERIFIED: no price was read anywhere, so the confirmation names no number"
    ),
    "a field absent from the body means use the preset's": (
        "UNVERIFIED: read from the API pages, never seen on a live account"
    ),
    "off value of each field (-1 for reverb and breath, False for the rest)": (
        "UNVERIFIED: -1 is what Custom processing already sends; False is the boolean off"
    ),
}


@dataclass(frozen=True, slots=True)
class FieldDef:
    """One field a person can take over from the preset."""

    key: str
    label: str
    scope: str
    #: ``(value, words)`` the person may choose; the first is the usual choice.
    values: tuple[tuple[object, str], ...]
    #: What "turn it off" sends; ``None`` when the field has no off.
    off: dict[str, object] | None
    #: Builds the algorithm entries for a chosen value.
    payload: Callable[[object], dict[str, object]]
    #: Reads the field's current value out of a preset's ``algorithms`` dict as
    #: words, or ``None`` when the preset does not say.
    read: Callable[[dict[str, object]], str | None]
    help: str


def _on_off(value: object) -> str | None:
    return None if value is None else ("on" if value else "off")


def _read_leveler(algorithms: dict[str, object]) -> str | None:
    return _on_off(algorithms.get("leveler"))


def _read_filtering(algorithms: dict[str, object]) -> str | None:
    return _on_off(algorithms.get("filtering"))


def _read_loudness(algorithms: dict[str, object]) -> str | None:
    if algorithms.get("normloudness") is False:
        return "off"
    target = algorithms.get("loudnesstarget")
    return (
        f"{target} LUFS"
        if isinstance(target, int | float)
        else _on_off(algorithms.get("normloudness"))
    )


def _read_peak(algorithms: dict[str, object]) -> str | None:
    peak = algorithms.get("maxpeak")
    if not isinstance(peak, int | float):
        return None
    return "chosen automatically" if peak == 99 else f"{peak:g} dB"


def _read_noise(algorithms: dict[str, object]) -> str | None:
    if algorithms.get("denoise") is False:
        return "off"
    amount = algorithms.get("denoiseamount")
    if algorithms.get("denoise") is True or amount is not None:
        return "on" if amount is None else f"on, {amount} decibels"
    return None


def _read_method(algorithms: dict[str, object]) -> str | None:
    method = algorithms.get("denoisemethod")
    return str(method) if method else None


def _read_db(key: str) -> Callable[[dict[str, object]], str | None]:
    def read(algorithms: dict[str, object]) -> str | None:
        value = algorithms.get(key)
        if value is None:
            return None
        return "off" if value == -1 else f"{value} decibels"

    return read


def _spoken(algorithms: dict[str, object], key: str) -> object:
    """*key*, or the ``<key>_speech`` name a single-track production or preset
    echoes it under: ``levelerstrength`` and ``compressor`` are sent bare and
    come back as ``levelerstrength_speech`` / ``compressor_speech`` (seen live,
    2026-12-22, #2200), so a preset read must look for both."""
    value = algorithms.get(key)
    return algorithms.get(f"{key}_speech") if value is None else value


def _read_leveler_strength(algorithms: dict[str, object]) -> str | None:
    value = _spoken(algorithms, "levelerstrength")
    return None if value is None else f"{value} percent"


def _read_hum(algorithms: dict[str, object]) -> str | None:
    value = algorithms.get("dehum")
    if value is None:
        return None
    return "automatic" if value == 0 else f"{value} hertz"


def _read_loudness_method(algorithms: dict[str, object]) -> str | None:
    value = algorithms.get("loudnessmethod")
    if value is None:
        return None
    return next((w for k, w in tracks_mod.LOUDNESS_METHODS if k == value), str(value)).lower()


def _read_words(
    key: str, table: tuple[tuple[str, str], ...]
) -> Callable[[dict[str, object]], str | None]:
    def read(algorithms: dict[str, object]) -> str | None:
        value = _spoken(algorithms, key)
        if value is None:
            return None
        return next((w for k, w in table if k == value), str(value)).lower()

    return read


#: The voice filtering method that is still a beta at Auphonic and is asked about first.
STUDIO_VOICE = "studiovoice"
#: What the confirmation says before Studio Voice is taken. No price is named
#: because none could be read (see ``FIELD_NAMES_STATUS``); it says so instead.
STUDIO_VOICE_CONSENT = (
    "Studio Voice is a beta feature of Auphonic's: it is still being developed and "
    "may change or stop working.\n\n"
    "It rebuilds the voice much more than the other methods. That can rescue a damaged "
    "or distorted recording, and it can also change how a person sounds.\n\n"
    "Credit: a production that uses it is paid for from your own Auphonic account's "
    "credit, like every production, and an audition with it is a separate production "
    "that uses credit too. Quill Converter could not confirm what Auphonic charges for "
    "Studio Voice and cannot show a price before you send, so check Auphonic's pricing "
    "page if the cost matters. The credit check before an upload counts the length of "
    "the recording only.\n\n"
    "Nothing is sent now. Choosing it only sets the voice filtering method for the "
    "next production you confirm. Audition it before using it on a recording that "
    "matters."
)


def _short(words: str) -> str:
    return words.split(":")[0].split(" (")[0]


def _table(values: tuple[tuple[int, str], ...], *skip: int) -> tuple[tuple[object, str], ...]:
    return tuple((v, words) for v, words in values if v not in skip)


FIELDS: tuple[FieldDef, ...] = (
    FieldDef(
        "leveler",
        "Even out the levels",
        MASTER,
        ((True, "On"),),
        {"leveler": False},
        lambda _v: {"leveler": True},
        _read_leveler,
        "Whether Auphonic evens out loud and quiet parts (the adaptive leveler).",
    ),
    FieldDef(
        "loudness",
        "Loudness target",
        MASTER,
        tuple((v, words) for v, words in opt.LOUDNESS_TARGETS),
        {"normloudness": False},
        lambda v: {"normloudness": True, "loudnesstarget": v},
        _read_loudness,
        "How loud the finished sound should be, in LUFS. Turning it off sends no "
        "loudness normalization at all.",
    ),
    FieldDef(
        "max_peak",
        "Peak limit",
        MASTER,
        tuple((v, words) for v, words in opt.PEAK_LIMITS),
        None,
        lambda v: {"maxpeak": v},
        _read_peak,
        "The loudest any peak may be, in decibels true peak.",
    ),
    FieldDef(
        "filtering",
        "Voice filtering",
        TRACK,
        ((True, "On"),),
        {"filtering": False},
        lambda _v: {"filtering": True},
        _read_filtering,
        "Whether Auphonic filters and equalizes the voice.",
    ),
    FieldDef(
        "noise",
        "Noise reduction strength",
        TRACK,
        _table(opt.NOISE_AMOUNTS, opt.NOISE_OFF),
        {"denoise": False},
        lambda v: {"denoise": True, "denoiseamount": v},
        _read_noise,
        "How much background noise Auphonic takes out. Turning it off sends no noise reduction.",
    ),
    FieldDef(
        "noise_method",
        "Noise reduction method",
        TRACK,
        tuple((v, words) for v, words in opt.NOISE_METHODS if v),
        None,
        lambda v: {"denoisemethod": v},
        _read_method,
        "Which method removes the noise. It only matters while noise reduction is on.",
    ),
    FieldDef(
        "reverb",
        "Reverb reduction",
        TRACK,
        _table(opt.REVERB_AMOUNTS, opt.REVERB_DEFAULT, -1),
        {"deverbamount": -1},
        lambda v: {"deverbamount": v},
        _read_db("deverbamount"),
        "How much of the room's echo Auphonic takes out; needs a noise method that supports it.",
    ),
    FieldDef(
        "breath",
        "Breath reduction",
        TRACK,
        _table(opt.BREATH_AMOUNTS, opt.BREATH_OFF),
        {"debreathamount": -1},
        lambda v: {"debreathamount": v},
        _read_db("debreathamount"),
        "How much of the breathing Auphonic softens; needs a noise method that supports it.",
    ),
    FieldDef(
        "leveler_strength",
        "Leveler strength",
        TRACK,
        tuple((v, f"{v} percent") for v in tracks_mod.LEVELER_STRENGTHS),
        None,
        lambda v: {"levelerstrength": v},
        _read_leveler_strength,
        "How strongly the leveler evens out loud and quiet parts, in percent. It only "
        "matters while the leveler is on.",
    ),
    FieldDef(
        "loudness_method",
        "Loudness measurement",
        MASTER,
        tracks_mod.LOUDNESS_METHODS,
        None,
        lambda v: {"loudnessmethod": v},
        _read_loudness_method,
        "How loudness is measured for the target: as program loudness, as dialogue "
        "loudness, or as RMS (the way audiobook retailers measure).",
    ),
    FieldDef(
        "hum",
        "Hum reduction",
        TRACK,
        (
            (0, "Automatic"),
            (50, "50 hertz mains hum"),
            (60, "60 hertz mains hum"),
        ),
        None,
        lambda v: {"dehum": v},
        _read_hum,
        "Takes out the steady mains hum and its overtones: let Auphonic find it, or "
        "say it is 50 hertz (Europe) or 60 hertz (the Americas).",
    ),
    FieldDef(
        "compressor",
        "Compression method",
        TRACK,
        tuple((v, words) for v, words in tracks_mod.COMPRESSORS if v != "off"),
        {"compressor": "off"},
        lambda v: {"compressor": v},
        _read_words("compressor", tracks_mod.COMPRESSORS),
        "How firmly brief loud moments are held back: let Auphonic decide, or soft, "
        "medium or hard. Hard makes speech very even and can sound flat. Turning it "
        "off leaves the leveler working. This is about loudness, not file size.",
    ),
    FieldDef(
        "filter_method",
        "Voice filtering method",
        TRACK,
        tuple(tracks_mod.FILTER_METHODS),
        None,
        lambda v: {"filtermethod": v},
        _read_words("filtermethod", tracks_mod.FILTER_METHODS),
        "How the voice's tone is treated: a high-pass filter for low rumble, Voice "
        "AutoEQ for a muddy or sharp voice, AutoEQ with bandwidth extension for a "
        "muffled telephone voice, or Studio Voice (beta), which rebuilds a damaged "
        "voice and asks you first. To have none, turn Voice filtering off instead.",
    ),
)
_BY_KEY = {item.key: item for item in FIELDS}


def definition(key: str) -> FieldDef:
    """The :class:`FieldDef` for *key*; ``KeyError`` for a name that is not a field."""
    return _BY_KEY[key]


@dataclass(frozen=True, slots=True)
class FieldChoice:
    """What the person said for one field."""

    source: str = USE_PRESET
    value: object = None


@dataclass(frozen=True, slots=True)
class FieldPlan:
    """Every field the person took over from the preset; the rest stay the preset's."""

    #: ``(key, choice)`` pairs in table order; a field not listed is the preset's.
    chosen: tuple[tuple[str, FieldChoice], ...] = field(default=())

    def choice(self, key: str) -> FieldChoice:
        return next((c for k, c in self.chosen if k == key), FieldChoice())

    def with_choice(self, key: str, choice: FieldChoice) -> FieldPlan:
        """A new plan with *key* set; choosing the preset's removes it."""
        _ = definition(key)  # a mistyped key is a bug, not a silent no-op
        merged = {k: c for k, c in self.chosen if k != key}
        if choice.source != USE_PRESET:
            merged[key] = choice
        return FieldPlan(
            tuple((item.key, merged[item.key]) for item in FIELDS if item.key in merged)
        )

    @property
    def studio_voice(self) -> bool:
        """True when the voice filtering method chosen is Studio Voice (beta)."""
        return self.choice("filter_method") == FieldChoice(SET, STUDIO_VOICE)

    @property
    def is_default(self) -> bool:
        """True when every field is the preset's (nothing is sent)."""
        return not self.chosen

    # -- checking -------------------------------------------------------------------

    def problems(self) -> list[str]:
        """Why this plan cannot be sent, one sentence each; ``[]`` when it can."""
        found: list[str] = []
        for key, choice in self.chosen:
            item = definition(key)
            if choice.source == SET:
                if choice.value not in [v for v, _w in item.values]:
                    found.append(f"{item.label}: choose a value from the list.")
            elif choice.source == OFF:
                if item.off is None:
                    found.append(f"{item.label} has no off; choose a value or use the preset's.")
            else:
                found.append(f"{item.label}: unknown choice {choice.source!r}.")
        if self.choice("leveler_strength").source == SET and self.choice("leveler").source == OFF:
            found.append("Leveler strength needs the leveler on, not off.")
        if self.choice("compressor").source == SET and self.choice("leveler").source == OFF:
            found.append("A compression method needs the leveler on, not off.")
        if self.choice("filter_method").source == SET and self.choice("filtering").source == OFF:
            found.append("A voice filtering method needs voice filtering on, not off.")
        noise = self.choice("noise")
        method = self.choice("noise_method")
        if method.source == SET and noise.source == OFF:
            found.append("A noise reduction method needs noise reduction on, not off.")
        for key, methods, words in (
            ("reverb", opt.REVERB_METHODS, "steady noise, changing noise, or keep only the speech"),
            ("breath", opt.BREATH_METHODS, "changing noise, or keep only the speech"),
        ):
            if self.choice(key).source == SET:
                if noise.source == OFF:
                    found.append(f"{definition(key).label} needs noise reduction on, not off.")
                elif method.source == SET and method.value not in methods:
                    found.append(f"{definition(key).label} works with a noise method of {words}.")
        return found

    # -- what is sent ---------------------------------------------------------------

    def algorithms(self, *, multitrack: bool) -> tuple[dict[str, object], dict[str, object]]:
        """``(production, per_track)`` algorithm entries, the shape Custom processing uses.

        A multitrack production gets the master fields on the mix and the track
        fields on every track; a single production gets all of them on the one
        production, with ``per_track`` empty. Fields left to the preset are absent.
        """
        if found := self.problems():
            raise AuphonicFieldsError(" ".join(found))
        master: dict[str, object] = {}
        track: dict[str, object] = {}
        for key, choice in self.chosen:
            item = definition(key)
            entries = item.payload(choice.value) if choice.source == SET else dict(item.off or {})
            (master if item.scope == MASTER else track).update(entries)
        if multitrack:
            return master, track
        return {**track, **master}, {}

    # -- words ----------------------------------------------------------------------

    def describe(self, preset: dict[str, object] | None = None) -> list[str]:
        """One plain line per field: whose value it is, and what it replaces.

        *preset* is the preset's ``algorithms`` as read from Auphonic, or
        ``None`` when it has not been read (the lines then say so instead of
        guessing the preset's value).
        """
        lines: list[str] = []
        for item in FIELDS:
            choice = self.choice(item.key)
            was = item.read(preset) if preset is not None else None
            if preset is None:
                theirs = "the preset's own setting, not read yet"
            elif was is None:
                theirs = "the preset's own setting (the preset does not say)"
            else:
                theirs = f"the preset's own setting ({was})"
            if choice.source == USE_PRESET:
                lines.append(f"{item.label}: {theirs}.")
                continue
            mine = (
                "off"
                if choice.source == OFF
                else next((w for v, w in item.values if v == choice.value), str(choice.value))
            )
            replaces = "" if preset is None or was is None else f", replacing the preset's {was}"
            lines.append(f"{item.label}: {_short(mine)}, set by you{replaces}.")
        return lines

    def summary(self) -> str:
        """The fields taken over, in one sentence for the confirmation."""
        if self.is_default:
            return "the preset's own processing, unchanged"
        names = [definition(k).label.lower() for k, _c in self.chosen]
        joined = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1]
        beta = " (voice filtering by Studio Voice, a beta feature)" if self.studio_voice else ""
        return f"the preset's own processing, except {joined}, which you set yourself{beta}"
