"""The AI setup wizard's connection check for a provider and key.

Moved out of :mod:`quill.ui.ai_setup_wizard` (GATE-11) unchanged. It runs on
the wizard's worker thread and never raises.
"""

from __future__ import annotations


def _probe_provider(provider: str, api_key: str) -> tuple[bool, str]:
    """Quick, contained connection check for a provider + key. Never raises."""
    try:
        import dataclasses

        from quill.core.ai.provider_backend import ProviderChatBackend
        from quill.core.ai.providers import default_host_for_provider, default_model_for_provider
        from quill.core.assistant_ai import AssistantConnectionSettings

        settings = AssistantConnectionSettings(
            provider=provider,
            host=default_host_for_provider(provider),
            model=default_model_for_provider(provider),
        )
        backend = ProviderChatBackend(settings=dataclasses.replace(settings), api_key=api_key)
        try:
            reply = backend.respond("Reply with exactly one word: ok")
            if reply and reply.strip():
                return (True, "")
        except Exception as chat_exc:  # noqa: BLE001 - probe error handled below
            # A catalog can be visible even when the chat request explicitly
            # rejected the key (#4156). Preserve list-only setup for providers
            # that do not support this particular chat probe (#1231).
            from quill.core.ai.model_fallback import account_problem, remembered
            from quill.core.ai.own_key_models import usable
            from quill.core.assistant_ai import list_assistant_models

            message = str(chat_exc)
            problem = account_problem(provider, message)
            if problem:
                return (False, problem)
            name = provider.strip().lower()
            # ProviderChatBackend raises RuntimeError with the normalized
            # authentication message, without the original HTTP status.
            if name == "openrouter" and message.startswith((
                "Authentication failed.",
                "HTTP 401 ",
                "Unauthorized",
            )):
                return (False, "Authentication failed. Check your API key.")

            models, list_error = list_assistant_models(settings, api_key)
            if not models:
                return (False, list_error or message)
            if name == "gemini" and (
                message.startswith("HTTP 404 ") or "no longer available" in message.casefold()
            ):
                # The backend may already have retried a successor. Neither
                # failed model is evidence that another text model is available.
                rejected = {settings.model, remembered(name, settings.model)}
                if not any(model not in rejected for model in usable(models, name)):
                    return (
                        False,
                        "The Gemini model is unavailable. Check which text models "
                        "this account can use, then try again.",
                    )
            return (True, "")
        # Chat succeeded but returned nothing usable: confirm via the model list before
        # rejecting, so an empty completion doesn't masquerade as a bad key.
        from quill.core.assistant_ai import list_assistant_models

        models, _list_error = list_assistant_models(settings, api_key)
        if models:
            return (True, "")
        return (False, "The provider returned no response to a test prompt.")
    except Exception as exc:  # noqa: BLE001 - report the reason, never crash the UI
        return (False, str(exc))
