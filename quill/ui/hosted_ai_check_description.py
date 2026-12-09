"""Check AI Description, one command shared by QUILL Studio, QUILL Scan and Quill Converter.

The words, the sample picture, the scoring and the saved result are
:mod:`quill.core.ai.description_check`; this is the command, written once and
mixed into each app's AI adapter so the three cannot drift apart
(``StudioAiMixin``, ``ScanAiMixin``, ``ConverterAiMixin``). Each app lists it in
its ``AI_ROWS`` and binds it in ``APP_KEYMAPS``; the family's AI menu shape
(:mod:`quill.core.ai.ai_menu_layout`) puts it among the app's own features.

**Nothing leaves without a yes.** The capability gate first (a connection that
cannot see is offered the switch), then the shared first-picture consent
(:mod:`quill.ui.hosted_ai_picture_consent`), then one question of its own that
names the sample and who receives it, No the default. Only then does the
shared service's ``describe_image`` run, which checks the route again before
anything is sent.

**Said once.** The result is one sentence through the app's announcement
service (spoken and brailled), and it is kept for bug reports in the
diagnostic bundle (:func:`quill.core.ai.description_check.save_result`).
"""

from __future__ import annotations

from typing import Any

__all__ = ["CheckDescriptionMixin"]


class CheckDescriptionMixin:
    """``cmd_ai_check_description``, for an adapter built on ``HostedAiMixin``."""

    def cmd_ai_check_description(self) -> None:
        """Check AI Description: describe the shipped sample and check the answer."""
        from quill.core.ai.description_check import SAMPLE_PATH, TITLE

        if not self._ai_switched_on():  # type: ignore[attr-defined]
            return
        if not self._ai_capable("pictures") or not self._ai_ready():  # type: ignore[attr-defined]
            return  # nothing sent; the switch was offered (codex.md 10A.8)
        if not SAMPLE_PATH.is_file():
            self._announce(  # type: ignore[attr-defined]
                f"{TITLE} cannot run: its sample picture is missing from this copy. "
                "Reinstall to put it back. Nothing was sent."
            )
            return
        service = self._ai_service()  # type: ignore[attr-defined]
        connection = str(getattr(service, "connection_in_use", "") or "")
        if connection == "auto":
            connection = str(service.auto_connection(("text", "pictures")) or "")
        if not self._check_description_consented(service, connection):
            self._announce("Nothing was sent.")  # type: ignore[attr-defined]
            return
        self._check_description_send(service, connection)

    def _check_description_consented(self, service: Any, connection: str) -> bool:
        """The first-picture consent, then this check's own question; No the default."""
        from quill.core.ai.description_check import TITLE, consent_question
        from quill.core.ai.picture_consent import receiver
        from quill.ui.hosted_ai_picture_consent import ask_picture_consent

        if not ask_picture_consent(self, connection):
            return False
        provider = str(getattr(service, "own_key_provider", "") or "openai")
        return self._check_description_confirm(
            consent_question(receiver(connection, provider)), TITLE
        )

    def _check_description_confirm(self, question: str, title: str) -> bool:
        """Yes or No, No the default. An app with its own send question overrides this."""
        import wx

        style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        ask = getattr(self, "_show_message_box", None)
        if callable(ask):
            answer = ask(question, title, style)
        else:
            from quill.ui.dialog_contract import show_message_box

            answer = show_message_box(question, title, style, self._ai_parent())  # type: ignore[attr-defined]
        return answer in (wx.YES, wx.ID_YES)

    def _check_description_send(self, service: Any, connection: str) -> None:
        from quill.core.ai.connection_caps import CONNECTION_NAMES
        from quill.core.ai.description_check import (
            CHECK_QUESTION,
            SAMPLE_PATH,
            check_answer,
            failed_result,
        )

        name = CONNECTION_NAMES.get(connection, connection)
        try:
            model = str(service.connection_model(connection) or "")
        except Exception:  # noqa: BLE001 - a model name is never worth a crash
            model = ""

        def done(text: str) -> None:
            self._check_description_finish(check_answer(text, connection=name, model=model))

        def failed(sentence: str) -> None:
            self._check_description_finish(
                failed_result(str(sentence), connection=name, model=model)
            )

        self._announce("Checking AI description with the sample picture.")  # type: ignore[attr-defined]
        service.describe_image(
            SAMPLE_PATH,
            CHECK_QUESTION,
            on_done=done,
            on_error=failed,
            requires=("text", "pictures"),
        )

    def _check_description_finish(self, result: Any) -> None:
        """Keep the result for bug reports, then say it once."""
        from quill.core.ai.description_check import save_result

        try:
            save_result(result)
        except Exception:  # noqa: BLE001 - an unsaved result is still said
            pass
        self._check_description_last = result
        self._announce(result.sentence())  # type: ignore[attr-defined]
