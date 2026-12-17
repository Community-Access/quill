"""This install's device ID and a name people will recognise.

A job is claimed, completed and failed with a ``deviceId`` that must stay the
same for the install (claiming again from the same device is safe after a
crash). It is made once, a random UUID with nothing about the person or the
computer in it, and kept atomically in the running app's own data folder --
per app, so two family apps on one computer never both believe they hold the
same claimed job.

wx-free.
"""

from __future__ import annotations

import logging
import os
import platform
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

DEVICE_FILE = "perspective-connect-device.json"


def _default_folder() -> Path:
    from quill.core.paths import running_app_data_dir

    return running_app_data_dir()


def device_id(folder: Path | None = None) -> str:
    """The stable device ID, made and saved on first use."""
    from quill.core.storage import read_json, write_json_atomic

    path = (folder or _default_folder()) / DEVICE_FILE
    data = read_json(path, {})
    existing = data.get("deviceId") if isinstance(data, dict) else None
    if isinstance(existing, str) and _is_uuid(existing):
        return existing
    fresh = str(uuid.uuid4())
    try:
        write_json_atomic(path, {"deviceId": fresh})
    except OSError as error:
        # Still usable for this run; the next run makes another and re-claims.
        logger.warning("Perspective Connect device ID could not be saved: %s", error)
    return fresh


def computer_name() -> str:
    """This computer's name, or ``""`` when it cannot be learned."""
    name = os.environ.get("COMPUTERNAME", "").strip() or platform.node().strip()
    return name.split(".", 1)[0][:64]


def device_name(app_name: str, *, computer: str | None = None) -> str:
    """What the sender sees working on their job, e.g. ``QUILL Scan on JEFF-PC``."""
    where = computer_name() if computer is None else computer.strip()
    return f"{app_name} on {where}" if where else app_name


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


__all__ = ["DEVICE_FILE", "computer_name", "device_id", "device_name"]
