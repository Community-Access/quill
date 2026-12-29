"""Quill Inkwell's reviewed outbound call: its web-address libraries (IW-LIB-4, IW-LIB-5).

Split out of ``network_egress_entries`` under GATE-11, like the tables beside
it. Owner-approved 2026-12-28 (Inkwell PRD, section 25, decisions of record):
a new call, with consent at subscribe time and at most one scheduled check a day.
"""

from __future__ import annotations

INKWELL_LIBRARY_EGRESS: dict[str, str] = {
    "core/expansion/libraries/web.py::fetch_bytes": (
        "Quill Inkwell's web-address libraries (Abbreviations > Libraries): one plain "
        "HTTPS GET of the library address the person typed, only after they answered "
        "yes to 'Quill Inkwell will check this address once a day' -- the service "
        "refuses before any request without that answer -- then at most once a day "
        "(the day restarts at every attempt, success or not) and whenever they press "
        "Check Now. The same call fetches the signed QUILL community list "
        "(community-access.github.io/quill/libraries/index.json) and a community "
        "library's .sig, only after the person agrees in Community Libraries. No "
        "query string is added, no cookies, a generic 'QuillInkwell-Library/1' "
        "User-Agent; verified TLS, redirects may not leave https, the reply is "
        "capped at 4 MB and read as data only. Refused in Safe Mode."
    ),
}
