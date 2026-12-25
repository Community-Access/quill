"""Line Statistics: count, total, average, median, mode and deviation of numeric lines."""

from __future__ import annotations

import math
import statistics


def compute_line_statistics(text: str) -> str:
    """Render count/total/average/median/mode/standard deviation for numeric lines.

    Non-numeric and blank lines are ignored. Designed to be read with a
    screen reader: one labeled value per line.
    """
    values: list[float] = []
    for line in text.split("\n"):  # the document's lines (format_ops._split_lines_keepends)
        candidate = line.strip()
        if not candidate:
            continue
        try:
            value = float(candidate)
        except ValueError:
            continue
        # float() reads "nan", "inf", "Infinity" and "1e999" as numbers. They
        # are words and overflow, not measurements: one of them turned every
        # total into nan or raised out of the median (#4713 row 8).
        if math.isfinite(value):
            values.append(value)
    if not values:
        return "No numeric lines were found."
    lines = [
        f"Numeric lines: {len(values)}",
        f"Total: {sum(values):g}",
        f"Average: {statistics.mean(values):g}",
        f"Median: {statistics.median(values):g}",
    ]
    try:
        lines.append(f"Mode: {statistics.mode(values):g}")
    except statistics.StatisticsError:
        lines.append("Mode: no unique mode")
    if len(values) > 1:
        lines.append(f"Standard deviation: {statistics.stdev(values):g}")
    else:
        lines.append("Standard deviation: not enough data")
    return "\n".join(lines)
