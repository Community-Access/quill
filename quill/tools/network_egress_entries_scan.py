"""Reviewed egress for QUILL Scan's Granite Docling setup and its offline runs.

Split out of :mod:`quill.tools.network_egress_entries` under GATE-11, like its
agent, Radio and speech siblings. These reach the network through a child
process (uv) or say, on the record, that a child process does not, so they are
part of ``_NON_AST_EGRESS``: the AST scan cannot see them. Adding an entry here
is the review.
"""

from __future__ import annotations

SCAN_EGRESS: dict[str, str] = {
    "io/scanning/docling_setup.py::_runtime": (
        "QUILL Scan's Install Granite Docling (Read > Reading models and settings, "
        "Windows x64 only). First uv 0.13.8 itself: the wheel from "
        "files.pythonhosted.org through release_assets.download_verified, pinned "
        "to one URL and its SHA-256. Then that uv, as a child process run by "
        "safe_subprocess with --no-config and every UV_, PIP_ and PYTHON "
        "variable removed, reaches three hosts: GitHub (github.com and its "
        "release-asset host) for the managed CPython 3.12 build, which uv "
        "checks against the SHA-256 it carries for that build; PyPI "
        "(pypi.org and files.pythonhosted.org) for Docling, Transformers and "
        "their dependencies; and download.pytorch.org/whl/cpu for the CPU-only "
        "torch and torchvision (--torch-backend=cpu). Every package is installed "
        "from io/scanning/docling_requirements.txt with --require-hashes and "
        "--only-binary=:all:, so a wheel whose SHA-256 is not in that lock, or "
        "any source build, is refused. What is sent: only the package and file "
        "requests; no scan image, document text, QUILL setting or credential. "
        "Reached only when the person presses Install Granite Docling and agrees "
        "to a question naming the hosts, the size and the folder (metered "
        "connections are named first); never in the background. Refused in Safe "
        "Mode (docling_setup.install)."
    ),
    "io/scanning/docling_setup.py::install": (
        "The same setup's model files: the twelve ibm-granite/granite-docling-258M "
        "files from huggingface.co, pinned to one commit revision and each to its "
        "size and SHA-256, through release_assets.download_verified with a .part "
        "file so an interrupted setup resumes. The closing check runs the new "
        "docling.exe on a generated test picture under managed_environment "
        "(HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE, telemetry off), so it reaches "
        "nothing. Same trigger, consent and Safe Mode refusal as _runtime."
    ),
    "io/scanning/docling_engine.py::recognize_granite_docling": (
        "None, by design: a note so nobody has to wonder. Recognising a page "
        "with Granite Docling runs the docling command (the person's own, "
        "QUILL_DOCLING_PATH, QUILL's managed install or PATH, in that order) with "
        "HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1 and HF_HUB_DISABLE_TELEMETRY=1, "
        "on a copy of the page in a private scratch folder. The model must "
        "already be cached; the page never leaves the computer."
    ),
}
