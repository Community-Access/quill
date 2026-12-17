"""A report of every page in the document, as accessible HTML or CSV (qs.md Part 6, item 19).

One row per page: its model, confidence, lines to check, summary, description
and first line. The HTML is a single table with a caption and column headers,
readable in any browser with table navigation; the CSV opens in a spreadsheet.

wx-free.
"""

from __future__ import annotations

import csv
import html
import io
from collections.abc import Sequence
from datetime import datetime

from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import engine_label

COLUMNS = (
    "Page",
    "Status",
    "Read by",
    "Confidence",
    "Lines to check",
    "Summary",
    "Description",
    "First line",
)


def _status(page: ScanPage) -> str:
    if page.problem:
        return f"Failed: {page.problem}"
    if not page.attempted:
        return "Not read"
    return "Read" if page.corrected.strip() else "No text"


def rows(pages: Sequence[ScanPage]) -> list[list[str]]:
    table = []
    for number, page in enumerate(pages, 1):
        reading = page.reading
        average = reading.average_confidence if reading is not None else None
        first = next((line.strip() for line in page.corrected.splitlines() if line.strip()), "")
        table.append([
            str(number),
            _status(page),
            engine_label(reading.model_id) if reading is not None else "",
            f"{round(average)} percent" if average is not None else "",
            str(reading.low_confidence_count) if reading is not None else "",
            page.summary,
            page.description,
            first[:120],
        ])
    return table


def report_csv(pages: Sequence[ScanPage]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows(pages))
    return buffer.getvalue()


def report_html(pages: Sequence[ScanPage], moment: datetime, title: str = "Scan report") -> str:
    table = rows(pages)
    checks = sum(int(row[4] or 0) for row in table)
    head = "".join(f'<th scope="col">{html.escape(name)}</th>' for name in COLUMNS)
    body = "".join(
        "<tr>"
        + f'<th scope="row">{html.escape(row[0])}</th>'
        + "".join(f"<td>{html.escape(cell)}</td>" for cell in row[1:])
        + "</tr>"
        for row in table
    )
    summary = (
        f"{len(table)} page{'s' if len(table) != 1 else ''}, "
        f"{checks} line{'s' if checks != 1 else ''} to check. "
        f"Made by QUILL Scan on {moment:%B %d, %Y at %H:%M}."
    )
    safe_title = html.escape(title)
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{safe_title}</title>\n"
        "<style>table{border-collapse:collapse}th,td{border:1px solid #555;"
        "padding:.3em .5em;text-align:left;vertical-align:top}</style>\n"
        "</head>\n<body>\n<main>\n"
        f"<h1>{safe_title}</h1>\n<p>{html.escape(summary)}</p>\n"
        f"<table>\n<caption>Pages in this document</caption>\n"
        f"<thead><tr>{head}</tr></thead>\n<tbody>{body}</tbody>\n</table>\n"
        "</main>\n</body>\n</html>\n"
    )


__all__ = ["COLUMNS", "report_csv", "report_html", "rows"]
