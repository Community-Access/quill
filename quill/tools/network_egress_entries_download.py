"""GATE-9 entry for the shared download helper (quill/core/download.py), kept
apart under GATE-11. Merged into ``_REVIEWED_EGRESS``.
"""

from __future__ import annotations

DOWNLOAD_EGRESS: dict[str, str] = {
    "core/download.py::_https_only_opener": (
        "The shared download helper (family #3846): download_to_file and "
        "read_bounded. Every caller is an explicit user action; the helper adds no "
        "request of its own. It requires https (loopback http only for tests), "
        "refuses any redirect to a non-https address, enforces a timeout and a "
        "size cap, rejects short reads, verifies an optional SHA-256 before the "
        "atomic replace, resumes only with an If-Range validator, and sends "
        "only the headers its caller supplies. Callers keep their own Safe Mode "
        "gate."
    ),
}
