"""Move a former AI Hub key on a deliberate Deepgram Save, never on read.

The old target was a Windows generic credential. Read exactly that target,
without interpreting environment overrides as user-saved credentials. New
keys go through the Speech Providers backend, including portable storage.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from threading import Lock

from . import credentials
from .errors import CloudFieldError, CloudSpeechError
from .types import CloudProvider

_OLD_TARGET = "QUILL_DEEPGRAM_API_KEY"
_LOCK = Lock()


def _previous() -> str:
    from quill.platform.windows.credential_manager import (
        credential_manager_available,
        load_generic_credential,
    )

    if not credential_manager_available():
        return ""
    old = load_generic_credential(_OLD_TARGET)
    return old.secret.strip() if old is not None else ""


def _forget_previous() -> bool:
    from quill.platform.windows.credential_manager import delete_generic_credential

    return delete_generic_credential(_OLD_TARGET)


def _require_enabled() -> None:
    from quill.core.windows_dictation.cloud_files import safe_mode_on

    if safe_mode_on():
        raise CloudFieldError("Leave Safe Mode before moving a key.", field="Key")


def save_deepgram(
    provider: CloudProvider,
    entered: Mapping[str, str],
    current: Mapping[str, str],
    confirm: Callable[[], bool],
) -> tuple[dict[str, str], str]:
    """Return only plain settings and a safe message. Never authorise dictation."""
    if provider.id != "deepgram":
        raise ValueError("Choose Deepgram first.")
    try:
        return _save(provider, entered, current, confirm)
    except CloudSpeechError:
        raise
    except Exception:
        raise CloudFieldError(
            "Could not verify the Deepgram key. Check the credential store.", field="Key"
        ) from None


def _save(
    provider: CloudProvider,
    entered: Mapping[str, str],
    current: Mapping[str, str],
    confirm: Callable[[], bool],
) -> tuple[dict[str, str], str]:
    target = credentials.secret_target(provider.id, "key")
    new = dict(entered)
    values = dict(current)
    prior = ""
    if not values.get("key") and not new.get("key"):
        _require_enabled()
        prior = _previous()
        if prior:
            if not confirm():
                raise CloudFieldError("The earlier key stayed in AI Hub.", field="Key")
            values["key"] = new["key"] = prior
    problem = provider.problem(values)
    if problem is not None:
        raise problem
    with _LOCK:
        if prior:
            _require_enabled()
            if credentials.backend.load(target) or _previous() != prior:
                raise CloudFieldError("The saved key changed. Check Deepgram again.", field="Key")
        plain = credentials.save(provider, new)
        if new.get("key") and credentials.backend.load(target) != new["key"]:
            raise CloudFieldError(
                "Could not verify the Deepgram key. Check the credential store.", field="Key"
            )
        if prior:
            # The shared store now has a verified copy. A failed cleanup must
            # not hide that success or lose the provider's setup marker.
            try:
                if _previous() == prior and _forget_previous():
                    return plain, "The earlier AI Hub key moved to Speech Providers."
            except Exception:
                pass
            return (
                plain,
                "Key verified. Check the earlier AI Hub entry in Credential Manager.",
            )
    return plain, ""
