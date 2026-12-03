"""Readable production details from Auphonic's documented production response.

See https://auphonic.com/help/api/query.html#details-about-a-production.
The API does not document a processing duration; do not infer one from dates.
"""

from __future__ import annotations

import math


def _number(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return ""
    if isinstance(value, float) and not math.isfinite(value):
        return ""
    return str(value)


def production_report(data: dict[str, object]) -> str:
    """Render returned facts and distinguish an absent value from zero or none."""
    status = data.get("status_string")
    lines = [f"Status: {status if isinstance(status, str) and status else 'Unavailable'}"]
    length = data.get("length_timestring")
    if not isinstance(length, str) or not length:
        seconds = _number(data.get("length"))
        length = f"{seconds} seconds" if seconds else "Unavailable"
    lines.append(f"Output length: {length}")
    lines.append("Processing time: Not provided by Auphonic.")
    warning = data.get("warning_message")
    lines.append(
        "Warning: "
        + (
            warning
            if isinstance(warning, str) and warning
            else "None"
            if warning == ""
            else "Unavailable"
        )
    )
    error = data.get("error_message")
    if isinstance(error, str) and error:
        lines.append(f"Error: {error}")
    outputs = data.get("output_files")
    if isinstance(outputs, list):
        names = [
            item["filename"]
            for item in outputs
            if isinstance(item, dict) and isinstance(item.get("filename"), str) and item["filename"]
        ]
        lines.append("Output files: " + (", ".join(names) if names else "No filenames reported"))
    else:
        lines.append("Output files: Unavailable")
    stats = data.get("statistics")
    levels = stats.get("levels") if isinstance(stats, dict) else None
    fields = (
        ("loudness", "Loudness"),
        ("lra", "Loudness range"),
        ("peak", "True peak"),
        ("max_momentary", "Maximum momentary loudness"),
        ("max_shortterm", "Maximum short-term loudness"),
        ("noise_level", "Noise level"),
        ("signal_level", "Signal level"),
        ("snr", "Signal-to-noise ratio"),
        ("gain_min", "Minimum gain"),
        ("gain_mean", "Mean gain"),
        ("gain_max", "Maximum gain"),
    )
    for key, title in (("input", "Input"), ("output", "Output")):
        lines.append(f"{title} levels:")
        values = levels.get(key) if isinstance(levels, dict) else None
        found = False
        if isinstance(values, dict):
            for field, label in fields:
                measure = values.get(field)
                if not isinstance(measure, list) or len(measure) != 2:
                    continue
                number = _number(measure[0])
                unit = measure[1]
                if number and isinstance(unit, str) and unit:
                    lines.append(f"  {label}: {number} {unit}")
                    found = True
        if not found:
            lines.append("  Unavailable")
    return "\n".join(lines)
