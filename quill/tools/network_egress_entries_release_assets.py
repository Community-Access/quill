"""GATE-9 entry for ``release_assets.download_verified``, the one path for every
pinned, SHA-256-checked optional download, kept apart under GATE-11 (it grows a
sentence with each new caller). Merged into ``_REVIEWED_EGRESS``.
"""

from __future__ import annotations

RELEASE_ASSET_EGRESS: dict[str, str] = {
    "core/release_assets.py::_download_resumable": (
        "User-initiated on-demand fetch of a redistributable runtime component "
        "(currently the MIT whisper.cpp engine) from QUILL's own pinned, "
        "SHA-256-verified GitHub release asset (PRD 10.2.4). HTTPS enforced "
        "(refuses non-https), retry/resumable, bytes verified by SHA-256 before "
        "use, visible progress, blocked in Safe Mode. Supplements the installer "
        "bundling; capability never depends on it. Also the one path for "
        "dictation's optional speech models (2026-10-05, "
        "quill/core/windows_dictation/model_store.py via download_verified): "
        "huggingface.co files pinned to a commit and SHA-256. "
        "The person chooses Download in Speech Models and agrees to a question "
        "naming source, size, licence and folder (asked first on a metered "
        "connection). Retry in Progress can resume the approved job on an "
        "unmetered connection. A .part file retains an interrupted download. "
        "Sends nothing but the fixed URL; no audio or QUILL data ever leaves. "
        "Also QUILL Scan's Face in View model (2026-12-08, "
        "quill/io/scanning/face_model.py): OpenCV's 227 KB MIT YuNet from "
        "huggingface.co/opencv/face_detection_yunet, pinned to a commit and SHA-256, "
        "fetched only after the person chooses Face in View and agrees to a question "
        "naming source, size and licence; no picture or face data is ever sent. "
        "Also Find speakers' model (2026-12-16, model_catalog_speakers.py): NVIDIA "
        "Nemotron-3-Diarization's ONNX conversion from huggingface.co/onnx-community, "
        "OpenMDW-1.1, pinned to a commit and SHA-256 like the others; and, only where the "
        "app has no onnxruntime, the onnxruntime 1.32.0 wheel for this Python from "
        "files.pythonhosted.org, pinned by size and SHA-256 "
        "(quill/core/speech/onnxruntime_pack.py), fetched within the same consented "
        "Download. No audio is ever sent. (The earlier pyannote 3.0 and TitaNet small "
        "pair was retired on 2026-12-17 and is never fetched again; model_store.download "
        "refuses it.) "
        "Also Whisper with names (2026-12-17, model_catalog_hinted.py, speaker finding "
        "T12): MIT CTranslate2 conversions of Whisper base, small, Distil-Whisper "
        "large-v3 and large-v3-turbo from huggingface.co/Systran and "
        "huggingface.co/deepdml, pinned to a commit and SHA-256 like the others; and, "
        "only where the app has no ctranslate2, the ctranslate2 4.8.2 wheel for this "
        "Python from files.pythonhosted.org, pinned by size and SHA-256 "
        "(quill/core/speech/ctranslate2_pack.py), fetched within the same consented "
        "Download. The hint (show, episode, people, My Words) stays on the computer. "
        "Also QUILL Player's Get Plugins (2026-12-24, quill/core/media/plugin_host/"
        "directory.py install_entry): a free VST3 plugin whose licence allows "
        "redistribution (GPL/AGPL/MIT), from its author's own github.com release named in "
        "the bundled plugin directory, pinned by size and SHA-256 and checked again before "
        "unpacking. Only after the person chooses Download and Install and agrees to a "
        "question naming the plugin, its size and the host; blocked in Safe Mode. Browsing "
        "the directory sends nothing; nothing about the listener is ever sent."
    ),
}
