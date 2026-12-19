"""QUILL Social's selection for the shared AI commands. No publishing capabilities."""

from __future__ import annotations

import tempfile
from pathlib import Path

import wx

from quill.core.ai.app_ask_context import AppFacts, Fact, filter_facts
from quill.ui.dialog_contract import show_message_box
from quill.ui.hosted_ai_app_adapter import AppAiMixin

AI_ROWS = (
    ("tools.hosted_ai_chat_key", "&Ask...", "cmd_ai_chat_key"),
    ("social.describe", "&Describe a Picture...", "cmd_describe_picture"),
    ("tools.hosted_ai_which", "&Which AI Am I Using", "cmd_ai_which"),
    ("tools.hosted_ai_choose", "&Choose Your AI...", "cmd_ai_choose"),
)
MAX_PICTURE = 12 * 1024 * 1024


def ask_context(item, scope, rows):
    """Snapshot only the current selection. Never follow a link or load more rows."""
    root = item.thread_root or item.remote_id
    if root and scope == f"thread:{root}":
        subject = "Selected conversation"
        text = "\n\n".join(
            row.text
            for row in rows
            if row.account_id == item.account_id
            and row.network == item.network
            and (row.thread_root or row.remote_id) == root
        )
    else:
        subject, text = "Selected post", item.text
    return filter_facts(AppFacts("social", (Fact(subject, text[:6000]),)))


def review_alt(media, image, original, answer, confirm):
    """A late response must never overwrite a newer edit or another attachment."""

    def current():
        return any(m is image for m in media) and image.alt_text == original

    proposed = answer.strip()
    if not current() or not proposed:
        return False
    if not confirm(f"Suggested alt text:\n\n{proposed}\n\nUse this text for the selected picture?"):
        return False
    if not current():
        return False
    image.alt_text = proposed
    return True


def posting_review(draft, accounts, when):
    targets = [f"{a.label} ({a.network})" for a in accounts if a.account_id in draft.targets]
    lines = ["Post from " + ", ".join(targets), "Visibility: " + draft.visibility]
    if draft.content_warning:
        lines.append("Content warning: " + draft.content_warning)
    if draft.thread_mode:
        lines.append("Split into a thread if needed.")
    if draft.in_reply_to:
        lines.append("Reply to " + draft.in_reply_to)
    if draft.quote_of:
        lines.append("Quote " + draft.quote_of)
    lines.append(draft.text)
    if draft.poll:
        lines.extend(option.title for option in draft.poll.options)
    for i, m in enumerate(draft.media, 1):
        lines.append(f"Attachment {i}, {Path(m.local_path).name}: {m.alt_text or 'No alt text'}")
    lines.append(f"Schedule this post for {when} UTC?" if when else "Publish this post now?")
    return "\n\n".join(lines)


def _read_picture(image, local):
    # A feed cannot supply a local file path. Only composer attachments may read one.
    if local:
        path = Path(image.local_path)
        with path.open("rb") as source:
            return source.read(MAX_PICTURE + 1)
    from quill.core.net_public import fetch

    if not image.uri.startswith("https://"):
        raise ValueError("Choose a post with an HTTPS picture.")
    return fetch(image.uri, max_bytes=MAX_PICTURE + 1, timeout=10).body


class SocialAiMixin(AppAiMixin):
    _AI_APP = "social"
    _AI_AGENT_NAME = "QUILL Social"
    _AI_ROWS = AI_ROWS

    def _announce(self, text):
        self.announcer.say(text, "minimal")

    def _ai_binding(self, command_id):
        return self.keymap.chord_for(command_id)

    def _app_ai_purpose(self):
        return "Read a post or open a conversation, then ask about that selection."

    def _ai_app_ask(self):
        if not self._ai_switched_on():
            return
        from quill.core.ai.family_prompt_catalogue import FAMILY_PROMPTS
        from quill.ui.hosted_ai_app_ask import open_app_ask, rows_from_prompts

        if getattr(self, "_ai_windows", {}).get("ask"):
            from quill.ui.hosted_ai_dialogs import take_focus

            take_focus(self._ai_windows["ask"])
            self._announce("Close this conversation and reopen Ask to change the selected post.")
            return
        selected = self._current_item()
        if selected is None:
            self.announcer.error("Select a post or open a conversation before asking.")
            return
        facts = ask_context(selected, self.current_scope, self._items)
        if not facts.facts:
            self.announcer.error("Choose a post with text before asking.")
            return
        subject = facts.facts[0].name.lower()
        open_app_ask(
            self,
            app="social",
            subject="the " + subject,
            about_facts=f"up to 6,000 characters of the {subject} when you opened Ask",
            facts=lambda question, needs: facts,
            rows=rows_from_prompts(FAMILY_PROMPTS),
            local_answer=self._app_what_can_i_do,
        )

    def cmd_describe_picture(self):
        if not self._ai_switched_on():
            return
        item = self._current_item()
        pictures = [m for m in item.media if m.kind == "image"] if item else []
        if not pictures:
            self.announcer.error("Select a post with a picture and try again.")
            return
        from quill.ui.hosted_ai_app_ask import show_picture_answer

        for i, image in enumerate(pictures, 1):
            choice = show_message_box(
                f"Download picture {i} of {len(pictures)} and ask your AI to describe it?",
                "Describe a Picture",
                wx.YES_NO | wx.NO_DEFAULT | wx.CANCEL | wx.ICON_QUESTION,
                self,
            )
            if choice == wx.CANCEL:
                return
            if choice == wx.YES:
                self._picture_request(
                    image, self, False, lambda text: show_picture_answer(self, text)
                )
                return

    def _picture_request(self, image, owner, local, deliver):
        """Consent, prepare off the UI thread, check the route again, and ask once."""
        from quill.core.ai.picture_consent import consent_key
        from quill.core.ai.picture_prep import prepare_request
        from quill.ui.hosted_ai_picture_consent import ask_picture_consent
        from quill.ui.update_download import thread_submit

        if not self._ai_switched_on() or not self._ai_ready() or not self._ai_capable("pictures"):
            return
        service = self._ai_service()

        def route():
            return consent_key(
                str(service.connection_in_use),
                str(getattr(service, "own_key_provider", "") or "openai"),
            )

        connection = service.connection_in_use
        receiver = route()
        if not ask_picture_consent(self, connection):
            return
        try:
            capability = service.capability_record(connection)
        except Exception:
            self.announcer.error("Check your AI connection and try again.")
            return

        def current():
            if not owner or self._closing:
                return False
            if local:
                return any(entry is image for entry in owner._media)
            selected = self._current_item()
            return bool(selected and any(entry is image for entry in selected.media))

        def prepare(**_kwargs):
            data = _read_picture(image, local)
            if not data or len(data) > MAX_PICTURE:
                raise ValueError("Choose a picture up to 12 MB.")
            return prepare_request([data], capability).images[0]

        def request(prepared):
            if not current():
                return
            if (
                self._ai_safe_mode()
                or service.connection_in_use != connection
                or route() != receiver
            ):
                self.announcer.error("The connection changed, so check your AI and try again.")
                return
            folder = None
            try:
                folder = tempfile.TemporaryDirectory(prefix="quill-social-picture-")
                target = Path(folder.name) / (
                    "image.png" if prepared.mime == "image/png" else "image.jpg"
                )
                target.write_bytes(prepared.data)
            except OSError:
                if folder is not None:
                    folder.cleanup()
                self.announcer.error("Check temporary storage and try again.")
                return

            def done(text):
                folder.cleanup()
                if current():
                    if text.strip():
                        deliver(text)
                    else:
                        self.announcer.error("No description came back, so try again.")

            def failed(_message):
                folder.cleanup()
                if owner and not self._closing:
                    self.announcer.error("Check your AI connection and try again.")

            question = (
                "Write only concise alt text for this picture."
                if local
                else "Describe this picture and read any visible text."
            )
            try:
                service.describe_image(
                    target, question, on_done=done, on_error=failed, requires=("text", "pictures")
                )
            except Exception:
                failed("")

        self._announce("Preparing the selected picture.")
        thread_submit(
            "social-read-picture",
            prepare,
            on_success=lambda name, result: wx.CallAfter(request, result),
            on_failure=lambda name, error: wx.CallAfter(
                self.announcer.error, "Check the picture and choose an image up to 12 MB."
            ),
        )
