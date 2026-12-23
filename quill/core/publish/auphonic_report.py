"""A production report in plain words, and picking one output file (#2183, #2185).

After a production Auphonic can say what it did: how it ended, any warnings,
how loud the sound was before and after, and how much credit it used. This
module reads that out of the production's details into a short report a person
can read once, without the website:

* :func:`parse_report` -- pure; a production's JSON as a :class:`ProductionReport`
  whose :meth:`~ProductionReport.lines` are the plain words, kept in the history
  entry so they are there next week;
* :func:`fetch_report` -- one ``GET production/{uuid}.json`` through the shared
  client's single reviewed egress site, reached from a button or from the end
  of a production the person started (never on its own);
* :func:`output_choices` and :func:`download_one` -- the files a finished
  production holds, and one of them saved where the person says, never over an
  existing file (a taken name becomes ``name (2).ext``).

Checked against a live account on 2026-12-22 (#2200,
``tests/unit/core/fixtures/auphonic_live_2026_12_22.json``): a production
carries ``length`` (seconds; 0 for one that failed), ``used_credits`` as
``{"recurring", "onetime", "combined"}`` hours (``null`` when nothing was
charged), ``error_message``, and ``statistics.levels`` with ``input`` and
``output`` blocks whose measurements are ``[number, unit]`` pairs --
``loudness``, ``lra`` (loudness range) and, on the output only, ``peak`` (true
peak). A multitrack production has no ``input`` block: its mix is
``statistics.master.levels``. The older guesses (bare numbers, ``{"value": n}``,
``loudness_range``, ``max_truepeak``) are still read. Every field is optional:
a missing one is simply left out of the report, never guessed, and the report
says when Auphonic gave no measurements.

wx-free, strict-typed.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.publish import auphonic
from quill.core.publish.auphonic import API_BASE, AuphonicError, _request, _safe_name, _unused_path
from quill.core.publish.auphonic_sync import production_notices

_DONE, _ERROR = 3, 2

#: ``(keys in Auphonic's levels block, live name first; plain label; unit)``.
_MEASURES: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("loudness",), "loudness", "LUFS"),
    (("lra", "loudness_range"), "loudness range", "LU"),
    (("peak", "max_truepeak"), "highest true peak", "dBTP"),
)


@dataclass(frozen=True, slots=True)
class ProductionReport:
    """What Auphonic said about one production, every part optional."""

    title: str = ""
    status: int = -1
    status_string: str = ""
    length_seconds: float | None = None
    used_hours: float | None = None
    error: str = ""
    warnings: tuple[str, ...] = ()
    #: ``(label, unit, before, after)`` for each measurement Auphonic gave.
    levels: tuple[tuple[str, str, float | None, float | None], ...] = field(default=())
    outputs: tuple[str, ...] = ()

    def lines(self) -> list[str]:
        """The report, one plain fact a line; status first, then what went wrong."""
        if self.status == _DONE:
            how = "finished"
        elif self.status == _ERROR:
            how = "failed"
        elif self.status < 0:
            how = "unknown"
        else:
            how = "not finished yet"
        said = f" (Auphonic said: {self.status_string})" if self.status_string else ""
        lines = [f"Status: {how}{said}."]
        if self.error:
            lines.append(f"Error: {self.error}")
        if self.warnings:
            lines.append(f"Warnings: {len(self.warnings)}.")
            lines += [f"  {text}" for text in self.warnings]
        else:
            lines.append("Warnings: none.")
        if self.length_seconds is not None and self.length_seconds > 0:
            lines.append(f"Length: {_clock(self.length_seconds)}.")
        if self.levels:
            for label, unit, before, after in self.levels:
                parts = []
                if before is not None:
                    parts.append(f"before {before:g} {unit}")
                if after is not None:
                    parts.append(f"after {after:g} {unit}")
                lines.append(f"Measured {label}: {', '.join(parts)}.")
        elif self.status == _DONE:
            lines.append("Measured loudness: Auphonic gave no measurements.")
        if self.used_hours is not None:
            lines.append(f"Processing time used: {_credit_words(self.used_hours)}.")
        if self.outputs:
            lines.append(f"Files: {', '.join(self.outputs)}.")
        return lines


def _clock(seconds: float) -> str:
    whole = int(round(seconds))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return (
            f"{hours} hour{'s' if hours != 1 else ''} {minutes} minute{'s' if minutes != 1 else ''}"
        )
    if minutes:
        return (
            f"{minutes} minute{'s' if minutes != 1 else ''} {secs} second{'s' if secs != 1 else ''}"
        )
    return f"{secs} second{'s' if secs != 1 else ''}"


def _credit_words(hours: float) -> str:
    return _clock(hours * 3600) if hours > 0 else "none"


def _number(value: object) -> float | None:
    if isinstance(value, dict):
        value = value.get("value")
    elif isinstance(value, list | tuple):  # [number, unit], as Auphonic sends it
        value = value[0] if value else None
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if value == value and abs(value) != float("inf") else None


def _block(levels: object, which: str) -> dict[str, object]:
    block = levels.get(which) if isinstance(levels, dict) else None
    if isinstance(block, list):  # a list of blocks: the first is the programme's
        block = block[0] if block and isinstance(block[0], dict) else None
    return block if isinstance(block, dict) else {}


def _measure(block: dict[str, object], keys: tuple[str, ...]) -> float | None:
    for key in keys:
        found = _number(block.get(key))
        if found is not None:
            return found
    return None


def _used_hours(value: object) -> float | None:
    """``used_credits``: ``{"combined": h, ...}`` live, or a bare number."""
    if isinstance(value, dict):
        combined = _number(value.get("combined"))
        if combined is not None:
            return combined
        parts = [_number(value.get(k)) for k in ("recurring", "onetime")]
        known = [p for p in parts if p is not None]
        return sum(known) if known else None
    return _number(value)


def _notice_text(item: object) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        for key in ("message", "text", "warning", "type"):
            if isinstance(item.get(key), str) and item[key].strip():
                return str(item[key]).strip()
    return ""


def parse_report(detail: dict[str, object]) -> ProductionReport:
    """A production's JSON (the ``data`` block) as a :class:`ProductionReport`."""
    meta = detail.get("metadata")
    title = str(meta.get("title", "") or "") if isinstance(meta, dict) else ""
    status = auphonic.status_number(detail.get("status"))
    stats = detail.get("statistics")
    levels_block = stats.get("levels") if isinstance(stats, dict) else None
    before, after = _block(levels_block, "input"), _block(levels_block, "output")
    master = stats.get("master") if isinstance(stats, dict) else None
    if not before and not after and isinstance(master, dict):
        mix = master.get("levels")  # a multitrack mix: only the result is measured
        after = mix if isinstance(mix, dict) else {}
    levels = tuple(
        (label, unit, _measure(before, keys), _measure(after, keys))
        for keys, label, unit in _MEASURES
        if _measure(before, keys) is not None or _measure(after, keys) is not None
    )
    outputs = detail.get("output_files")
    names = (
        tuple(
            str(o.get("filename", "")) for o in outputs if isinstance(o, dict) and o.get("filename")
        )
        if isinstance(outputs, list)
        else ()
    )
    error = detail.get("error_message")
    return ProductionReport(
        title=title,
        status=status,
        status_string=str(detail.get("status_string", "") or ""),
        length_seconds=_number(detail.get("length")),
        used_hours=_used_hours(detail.get("used_credits")),
        error=error.strip() if isinstance(error, str) else "",
        warnings=tuple(t for t in (_notice_text(i) for i in production_notices(detail)) if t),
        levels=levels,
        outputs=names,
    )


def fetch_report(token: str, production_uuid: str) -> ProductionReport:
    """One read of the production's details (``GET production/{uuid}.json``)."""
    data = auphonic._json(
        f"{API_BASE}/production/{auphonic._check_uuid(production_uuid)}.json", token
    )
    detail = data.get("data")
    if not isinstance(detail, dict):
        raise AuphonicError("Auphonic returned an unexpected response.")
    return parse_report(detail)


# -- one output file ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class OutputChoice:
    """One file a production holds: what to call it in a list, and where it is."""

    filename: str
    url: str
    size: int | None
    label: str


def output_choices(outputs: list[dict[str, object]]) -> list[OutputChoice]:
    """The downloadable files among a production's ``output_files``, in Auphonic's order."""
    found: list[OutputChoice] = []
    for item in outputs:
        url = str(item.get("download_url", "") or "")
        name = _safe_name(str(item.get("filename", "")) or url.rsplit("/", 1)[-1])
        if not url or not name:
            continue
        raw = item.get("size")
        size = int(raw) if isinstance(raw, int) and not isinstance(raw, bool) and raw >= 0 else None
        kind = str(item.get("format", "") or "")
        extra = ", ".join(
            part for part in (kind, f"{size / 1_048_576:.1f} MB" if size else "") if part
        )
        found.append(OutputChoice(name, url, size, f"{name} ({extra})" if extra else name))
    return found


def download_one(
    token: str,
    choice: OutputChoice,
    target: Path,
    *,
    on_bytes: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> Path:
    """Save *choice* at *target*, or at "name (2).ext" when that name is taken.

    Streams to ``<name>.part`` and only then takes its name; a cancelled or
    failed download leaves no partial file. Returns the path actually written.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    goal = _unused_path(target)
    partial = goal.with_name(goal.name + ".part")
    try:
        with partial.open("wb") as sink:
            _request(choice.url, token, on_bytes=on_bytes, is_cancelled=is_cancelled, sink=sink)
        final = _unused_path(goal)  # another file may have arrived meanwhile
        os.replace(partial, final)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    return final


def report_words(
    fetch: Callable[[str, str], ProductionReport], token: str, production_uuid: str
) -> list[str]:
    """The report's lines, or ``[]`` when it cannot be read.

    A report is a convenience: failing to read one never fails the production
    it describes, so every error here becomes "no report".
    """
    try:
        return fetch(token, production_uuid).lines()
    except Exception:  # noqa: BLE001 - the production's own outcome stands without a report
        return []
