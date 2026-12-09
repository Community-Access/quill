"""Store a provider's API key, and say why when it was not stored (#2427, #2353).

The key store raises :class:`~quill.platform.windows.credential_store.CredentialStoreError`
when a save fails and returns False when an environment variable overrides the
name. A key dialog turns either into "Your key was not saved: <reason>." --
never the success sentence, which is what the store used to let through.
"""

from __future__ import annotations

import os


def provider_api_key_save_problem(provider: str, api_key: str) -> str:
    """Store the key for *provider*; ``""`` when it was saved, else why it was not.

    The reason is a plain sentence fragment that never contains the key.
    """
    from quill.core import assistant_ai
    from quill.platform.windows.credential_store import CredentialStoreError, _cred_to_env_var

    secret = api_key.strip()
    if not secret:
        return "the key was empty"
    target = assistant_ai.provider_credential_target(provider)
    try:
        stored = assistant_ai._cs_save(target, secret)  # noqa: SLF001 - the one store
    except CredentialStoreError as exc:
        return exc.reason
    except Exception:  # noqa: BLE001 - credential store unavailable
        return "this computer's secure key store could not be used"
    if stored is False:
        env_name = _cred_to_env_var(target)
        if os.environ.get(env_name, "").strip():
            return (
                f"the {env_name} environment variable already sets this key, "
                "and it takes precedence"
            )
        return "this computer has no secure key store QUILL can use"
    return ""
