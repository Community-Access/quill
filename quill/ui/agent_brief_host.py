"""On-demand real conversation summaries, with optional local WAV export."""

from __future__ import annotations

from pathlib import Path
from threading import Thread
from typing import Any

from quill.core.ai.agent_voice_brief import BriefCursor, recap_model
from quill.core.ai.agent_voice_scope import LOCAL_NARRATOR_ROLE
from quill.stability.redaction import redact_known_secrets, redact_outbound_line
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_recap_publication import RecapPublication
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, agent_window_is_live


def private_summary(text: str) -> str:
    return redact_outbound_line(redact_known_secrets(text))


class AgentBriefActions:
    def __init__(self, view: Any, hooks: Any) -> None:
        self.view = view
        self.hooks = hooks
        self._local_cursor = BriefCursor()
        self._saving = False
        self._recap_save: RecapPublication | None = None

    def _private(self) -> bool:
        if self.view._closed or not agent_window_is_live(self.view.window, self.view):
            return False
        if presenting(self.view.window):
            self.view._announce("Exit Presenting before requesting a private agent recap or brief.")
            return False
        owner = self.hooks.owner
        if owner is not None and getattr(owner, "settings", None) is not self.hooks.settings:
            self.view._announce("The active settings changed. Reopen the agent conversation.")
            return False
        return True

    def _models(self) -> list[Any]:
        owner = self.hooks.owner
        if owner is None:
            # Explicitly unscoped injected/legacy hooks cannot inspect other
            # windows. The production Full/Lite factory always sets owner.
            return [self.view.model]
        found = []
        for view in list(LIVE_AGENT_VIEWS.values()):
            if not agent_window_is_live(view.window, view) or presenting(view.window):
                continue
            binding = getattr(view, "_voice", None)
            hooks = getattr(binding, "hooks", None)
            if (
                hooks is not None
                and getattr(hooks, "owner", None) is owner
                and hooks.settings is self.hooks.settings
            ):
                found.append(view.model)
        return found

    def _cursor(self) -> BriefCursor:
        owner = self.hooks.owner
        if owner is None:
            return self._local_cursor
        cursor = getattr(owner, "_agent_brief_cursor", None)
        if not isinstance(cursor, BriefCursor):
            cursor = BriefCursor()
            # Same exact live app host, shared by every editor document.
            # Not serialized and no global registry of private cursors.
            owner._agent_brief_cursor = cursor
        return cursor

    def brief(self) -> None:
        if not self._private():
            return
        voice = self.view._voice
        if voice.panel.capture.active:
            self.view._announce("Stop listening before requesting a brief.")
            return
        conversation = getattr(voice, "continuous", None)
        if conversation is not None and conversation.active:
            self.view._announce("Stop continuous voice conversation before requesting a brief.")
            return
        cursor = self._cursor()
        report = cursor.prepare(self._models(), redact=private_summary)
        if not voice.deliver_reply(
            report.text,
            report.text,
            engine=self.engine(),
            fallback_announce=self.view._announce,
            role=LOCAL_NARRATOR_ROLE,
        ):
            self.view._announce(report.text)
        cursor.acknowledge(report)

    def engine(self) -> str:
        window = self.view.window
        return str(
            getattr(getattr(window, "_hooks", None), "connection", "")
            or getattr(getattr(window, "_service", None), "connection_in_use", "")
            or ""
        )

    def recap(self) -> str:
        return recap_model(self.view.model, redact=private_summary)

    def review(self) -> None:
        from quill.core.ai.chat_navigation import ChatMessage
        from quill.ui.ai_conversation_tools import read_message_as_text

        if not self._private():
            return
        read_message_as_text(self.view.window, ChatMessage(1, 1, "Local recap", self.recap()))

    def _retire_save(self, review: RecapPublication) -> None:
        review.close()
        if self._recap_save is review:
            self._recap_save = None
            self._saving = False

    def close(self) -> None:
        if self._recap_save is not None:
            self._retire_save(self._recap_save)

    def save(self) -> None:
        import wx

        from quill.core.ai.agent_local_readback import choices_from
        from quill.core.ai.agent_local_voice_runtime import (
            installed_agent_voices,
            local_voice_renderer,
        )
        from quill.core.ai.agent_recap_export import stage_recap_wav
        from quill.core.ai.agent_voice_reply import choose_local_voice
        from quill.core.ai.chat_navigation import ChatMessage
        from quill.ui.ai_conversation_tools import read_message_as_text
        from quill.ui.dialog_contract import show_modal_dialog

        if not self._private():
            return
        prior = self._recap_save
        if (
            prior is not None
            and prior.handoff.cancelled.is_set()
            and prior.handoff.worker_done.is_set()
        ):
            self._retire_save(prior)
        if self._saving:
            self.view._announce("A recap is already being saved.")
            return
        try:
            review = RecapPublication(self.view, self.hooks)
        except (AttributeError, RuntimeError, TypeError, ValueError):
            self.view._announce("Reopen the agent conversation before saving a private recap.")
            return
        self._recap_save = review
        self._saving = True
        started = False
        try:
            if not review.current():
                return
            try:
                voices = installed_agent_voices(self.hooks.settings, require_playback=False)
                selected = choose_local_voice(
                    choices_from(self.hooks.settings),
                    voices,
                    agent_engine=self.engine(),
                    role=LOCAL_NARRATOR_ROLE,
                )
            except Exception:  # noqa: BLE001 - installed voice discovery can fail
                selected = None
            if not review.current():
                return
            if selected is None:
                self.view._announce(
                    "Local WAV recap export requires an installed local voice. "
                    "Review the text recap instead."
                )
                return
            renderer = local_voice_renderer(selected, self.hooks.settings)
            text = self.recap()

            def current() -> bool:
                if self._recap_save is not review or not review.current():
                    return False
                try:
                    unchanged = self.recap() == text
                except Exception:  # noqa: BLE001 - uncertain reviewed text is not authority
                    unchanged = False
                if not unchanged:
                    review.invalidate()
                return unchanged

            read_message_as_text(self.view.window, ChatMessage(1, 1, "Local recap to save", text))
            if not current():
                return
            dialog = wx.FileDialog(
                self.view.window,
                message="Save local agent recap to a new WAV file",
                wildcard="WAV audio (*.wav)|*.wav",
                style=wx.FD_SAVE,
            )
            try:
                if show_modal_dialog(dialog, "Save local agent recap") != wx.ID_OK:
                    return
                destination = Path(dialog.GetPath())
            finally:
                dialog.Destroy()
            if not current():
                return
            if not destination.suffix:
                destination = destination.with_suffix(".wav")
            if destination.exists() or destination.is_symlink():
                self.view._announce("That file already exists. Choose a new filename.")
                return

            handoff = review.handoff
            voice_id = selected.voice_id
            failed = "The local recap could not be saved. No file was replaced."

            def finished() -> None:
                # This callback runs on the existing owner UI lane. No modal,
                # announcement or other yielding operation between exact
                # revalidation and the exclusive publication.
                try:
                    if not current():
                        return
                    stage = handoff.take()
                    if stage is None:
                        self.view._announce(failed)
                        return
                    try:
                        stage.publish()
                    except Exception:  # noqa: BLE001 - no raw path or renderer detail
                        message = failed
                    else:
                        message = "Local audio recap saved."
                    if current():
                        self.view._announce(message)
                finally:
                    self._retire_save(review)

            def work() -> None:
                # No native, model or owner reads on the worker. It can only
                # render the exact reviewed string and transfer a private stage.
                try:
                    if not handoff.cancelled.is_set():
                        stage = stage_recap_wav(
                            text, destination, voice=voice_id, synthesize=renderer
                        )
                        handoff.offer(stage)
                except Exception:  # noqa: BLE001 - generic failure on the UI lane
                    pass
                finally:
                    handoff.worker_done.set()
                try:
                    wx.CallAfter(finished)
                except Exception:  # noqa: BLE001 - dispatcher closing; discard the stage
                    try:
                        handoff.cancel()
                    except OSError:
                        pass

            self.view._announce("Saving local audio recap.")
            if not current():
                return
            Thread(target=work, daemon=True, name="quill-agent-recap").start()
            started = True
        except Exception:  # noqa: BLE001 - never disclose an unavailable path or voice
            if review.current():
                self.view._announce("The local recap could not be saved. No file was replaced.")
        finally:
            if not started:
                self._retire_save(review)


def install_brief_actions(view: Any, hooks: Any) -> AgentBriefActions:
    import wx

    from quill.ui.surface_lifetime import destroy_event_matches

    actions = AgentBriefActions(view, hooks)
    window = view.window
    window_id = window.GetId()

    def destroyed(event: wx.WindowDestroyEvent) -> None:
        event.Skip()
        # wx can return a different wrapper for its own native destroy event.
        # The captured owner's ID also excludes propagated child destruction.
        if destroy_event_matches(event, window, window_id):
            actions.close()

    window.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
    # Scoped menu entries are reached by F10 and their letters. No new global
    # shortcut competes with the editor's reserved agent keys
    # (quill/core/ai/agent_window_menu.py says why there is no chord).
    from quill.core.ai.agent_window_menu import BRIEF_ME, REVIEW_RECAP, SAVE_RECAP

    for label, run in (
        (BRIEF_ME, actions.brief),
        (REVIEW_RECAP, actions.review),
        (SAVE_RECAP, actions.save),
    ):
        item = view._view_menu.Append(wx.ID_ANY, label)
        view.window.Bind(wx.EVT_MENU, lambda _event, action=run: action(), item)
    return actions
