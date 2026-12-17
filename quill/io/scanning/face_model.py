"""The face-finding model Face in View uses (qs.md Part 7.4).

OpenCV's YuNet, 227 KB, MIT licence, from OpenCV's own Hugging Face repository,
pinned to one revision and its SHA-256. It is fetched only when the person first
chooses Face in View and agrees to a question naming the source, size and
licence, through the family's one hardened download path
(``release_assets.download_verified``: HTTPS only, verified before use, refused
in Safe Mode). After that, finding a face never touches the network.

It finds where a face is in a frame. It cannot tell whose face it is.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.io.scanning.model_store import models_root

NAME = "face_detection_yunet_2023mar.onnx"
REVISION = "3cc26e7f1014a5ee5d74a42acee58bafc9d0a310"
URL = f"https://huggingface.co/opencv/face_detection_yunet/resolve/{REVISION}/{NAME}"
SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
SIZE = 232_589
LICENCE = "MIT"
SOURCE = "https://huggingface.co/opencv/face_detection_yunet"

QUESTION = (
    "Face in View needs a small face-finding model: 227 KB from OpenCV on Hugging Face, "
    "MIT licence. It finds where a face is in the picture, never whose face it is, and "
    "after this one download it works without the internet. Download it now?"
)


def model_path() -> Path:
    return models_root() / "face-yunet" / NAME


def installed() -> bool:
    path = model_path()
    return path.is_file() and path.stat().st_size == SIZE


def download(should_cancel: Any = None) -> Path:
    """Fetch and verify the model. Raises on failure; never runs unasked."""
    from quill.core.release_assets import download_verified

    target = model_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    return download_verified(
        URL, target, sha256=SHA256, should_cancel=should_cancel, label="Face in View model"
    )


def detector() -> Any:
    """A callable: BGR frame -> rows of (x, y, w, h, ...) for each face found."""
    import cv2

    model = cv2.FaceDetectorYN.create(str(model_path()), "", (320, 320), 0.7, 0.3, 50)

    def detect(frame: Any) -> list[Any]:
        height, width = frame.shape[:2]
        model.setInputSize((width, height))
        _ok, faces = model.detect(frame)
        return [] if faces is None else list(faces)

    return detect
