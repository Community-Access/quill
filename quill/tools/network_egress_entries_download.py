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
        "gate. Callers that no longer carry a request of their own, and so have no "
        "entry: ai/model_manager._download (pinned SHA-256 local AI model), "
        "io/scanning/model_store.download (the person-explicit PP-OCRv5 ONNX and "
        "OpenVINO model packs). Scan's docling_setup uses release_assets.download_verified "
        "for uv from PyPI and IBM model files from Hugging Face after confirmation. "
        "uv installs private Python and binary packages from GitHub, PyPI and PyTorch. "
        "The model files are pinned to Hugging Face commit revisions and "
        "SHA-256. No scan image or document text leaves the computer. Other callers include "
        "speech/piper_install._download_piper_voice_files (upstream Piper voice "
        "fallback, both files whole before either is renamed into place) and "
        "speech/providers/vosk._download_zip (alphacephei archive, MD5-checked "
        "against the catalog and zip-slip-guarded)."
    ),
}
