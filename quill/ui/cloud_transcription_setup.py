"""Set Up Cloud Transcription: one window to turn on Google Gemini, OpenAI or Microsoft Azure.

Shared by QUILL, QUILL Lite and QUILL Transcribe (transcription plan, sections 5
and 5a). It is reached from the AI menu's Accounts and Usage submenu, and from
Transcribe a Recording's Add a Cloud Service button; the command is
:meth:`quill.ui.windows_dictation_transcribe.DictationTranscribeMixin.cmd_cloud_transcription_setup`.

One small window:

* **Service** -- Google Gemini, OpenAI or Microsoft Azure.
* **About this service** -- what it costs roughly, whether it names speakers,
  how long a recording it takes, how to get a key, and whether it is set up.
* **Privacy** -- that the audio leaves this computer and goes to the named
  company, and what that company does with it.
* **Key**, and for Azure **Region or endpoint**. A key box left empty keeps
  the key already saved; a saved key is never shown.
* **Get a Key** opens the company's key page; **Test** asks before sending three seconds of
  silence -- only when pressed -- and says how it went; **Save** keeps the
  key in the credential store; **Remove** stops offering the service.

**What is heard** (GATE-13): only outcomes the screen reader cannot know --
the Test result, Save and Remove. Each is also written into the About box, so a
sentence said while the person was elsewhere is there to read. The test runs
on a worker; the window stays usable while it runs.

The work is :mod:`quill.core.windows_dictation.cloud_files`'s; this window only
asks and says.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.windows_dictation.cloud_files_catalog import SERVICES
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size

__all__ = ["CloudTranscriptionSetupDialog"]

_PAD = 8
TITLE = "Set Up Cloud Transcription"


class CloudTranscriptionSetupDialog(wx.Dialog):
    """Choose a cloud service, paste its key, test it, save it or remove it."""

    def __init__(
        self,
        parent: Any,
        *,
        announce: Callable[[str], None],
        service_id: str = "",
        submit: Callable[..., None] | None = None,
        open_url: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._announce = announce
        self._submit = submit
        self._open_url = open_url
        self._testing = False
        #: Whether Save or Remove changed anything, so the caller can refresh.
        self.changed = False
        self._result = ""
        root = wx.BoxSizer(wx.VERTICAL)

        service_label = wx.StaticText(self, label="&Service:")
        self.service = wx.Choice(self, choices=[found.name for found in SERVICES])
        ids = [found.id for found in SERVICES]
        self.service.SetSelection(ids.index(service_id) if service_id in ids else 0)
        self.service.SetName("Service")
        self.service.SetHelpText(
            "The company that transcribes your recordings with your own key: Google "
            "Gemini, OpenAI or Microsoft Azure. Microsoft and Gemini can label speakers. "
            "OpenAI needs local models for labels. You must agree before Test and "
            "before sending each recording."
        )
        self.service.Bind(wx.EVT_CHOICE, lambda _e: self._show_service())
        root.Add(service_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.service, 0, wx.EXPAND | wx.ALL, _PAD)

        about_label = wx.StaticText(self, label="&About this service:")
        self.about = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE, size=dip_size(self, 460, 110)
        )
        self.about.SetName("About this service")
        self.about.SetHelpText(
            "What the chosen service costs roughly, whether it names speakers, the "
            "longest recording it takes, how to get a key, whether it is set up here, and "
            "the outcome of the last Test, Save or Remove."
        )
        root.Add(about_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.about, 1, wx.EXPAND | wx.ALL, _PAD)

        privacy_label = wx.StaticText(self, label="&Privacy:")
        self.privacy = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE, size=dip_size(self, 460, 90)
        )
        self.privacy.SetName("Privacy")
        self.privacy.SetHelpText(
            "Where the audio goes: a cloud service sends the recording away from this "
            "computer to the company named here, and this says what that company does "
            "with it. You are asked again before each recording is sent. The models on "
            "this computer never send anything."
        )
        root.Add(privacy_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.privacy, 0, wx.EXPAND | wx.ALL, _PAD)

        key_label = wx.StaticText(self, label="&Key:")
        self.key = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        self.key.SetName("Key")
        self.key.SetHelpText(
            "Paste the key here with Ctrl+V. It uses this computer's secure store, "
            "never in QUILL's settings or its logs, and never shown again. Leave it empty "
            "to keep the key already saved. The Gemini and OpenAI keys are the same ones "
            "Choose Your AI and Use My Own AI Key keep."
        )
        root.Add(key_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.key, 0, wx.EXPAND | wx.ALL, _PAD)

        self.paste_key = wx.Button(self, label="Paste Ke&y")
        self.paste_key.SetHelpText(
            "Replaces the key box with text from the clipboard. The key stays hidden. "
            "Nothing is saved or sent. Clear your clipboard after use."
        )
        self.paste_key.Bind(wx.EVT_BUTTON, lambda _e: self._on_paste_key())
        root.Add(self.paste_key, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, _PAD)

        self.location_label = wx.StaticText(self, label="&Region or endpoint:")
        self.location = wx.TextCtrl(self)
        self.location.SetName("Region or endpoint")
        self.location.SetHelpText(
            "Microsoft Azure only. The Location of your Speech resource, such as eastus, "
            "or its Endpoint address, such as https://my-speech.cognitiveservices.azure.com, "
            "both on the resource's Keys and Endpoint page in the Azure portal. Your "
            "recordings go to that region."
        )
        root.Add(self.location_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.location, 0, wx.EXPAND | wx.ALL, _PAD)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.get_key = wx.Button(self, label="&Get a Key...")
        self.get_key.SetHelpText(
            "Opens the company's page where you create or copy a key, in your web browser."
        )
        self.test = wx.Button(self, label="&Test")
        self.test.SetHelpText(
            "Asks before sending three seconds of generated silence with this key, or "
            "the saved key if the box is empty. It reports the time or reason for failure. "
            "It never uses your recording or the microphone. Usage charges may apply."
        )
        self.save = wx.Button(self, label="Sa&ve")
        self.save.SetHelpText(
            "Keeps the key in the secure store and offers this service in "
            "Transcribe a Recording's model list."
        )
        self.remove = wx.Button(self, label="Re&move")
        self.remove.SetHelpText(
            "Stops offering this service for recordings. For Microsoft Azure its key and "
            "region are forgotten; the Gemini and OpenAI keys stay saved for Choose Your "
            "AI, where you can forget them."
        )
        for button in (self.get_key, self.test, self.save, self.remove):
            row.Add(button, 0, wx.RIGHT, _PAD)
        root.Add(row, 0, wx.ALL, _PAD)
        self.get_key.Bind(wx.EVT_BUTTON, lambda _e: self._on_get_key())
        self.test.Bind(wx.EVT_BUTTON, lambda _e: self._on_test())
        self.save.Bind(wx.EVT_BUTTON, lambda _e: self._on_save())
        self.remove.Bind(wx.EVT_BUTTON, lambda _e: self._on_remove())

        buttons = wx.StdDialogButtonSizer()
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this window. Anything you saved stays saved.")
        bind_close_button(self, close, modeless=False)
        buttons.AddButton(close)
        buttons.Realize()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)

        self.SetSizerAndFit(root)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
        self._show_service()
        self.service.SetFocus()

    # -- reading the window ----------------------------------------------------- #

    def service_id(self) -> str:
        return SERVICES[max(0, self.service.GetSelection())].id

    def _show_service(self) -> None:
        from quill.core.windows_dictation.cloud_files import service_state, state_sentence

        found = SERVICES[max(0, self.service.GetSelection())]
        state = service_state(found.id)
        self.location_label.Show(found.needs_location)
        self.location.Show(found.needs_location)
        if found.needs_location:
            self.location.ChangeValue(state.location)
        self.key.ChangeValue("")
        self._result = ""
        lines = [state_sentence(found.id, state), found.price, found.speakers, found.limits]
        lines.append(found.key_help)
        self._fill_about(lines)
        self.privacy.ChangeValue(found.privacy)
        self.remove.Enable(state.has_key and not state.switched_off)
        self.Layout()

    def _fill_about(self, lines: list[str]) -> None:
        self._about_lines = lines
        shown = [*lines, self._result] if self._result else lines
        self.about.ChangeValue("\n".join(shown))

    def _say(self, sentence: str) -> None:
        """An outcome the reader cannot know: spoken (and brailled), and kept here."""
        self._result = sentence
        self._fill_about(self._about_lines)
        self._announce(sentence)

    # -- the buttons ------------------------------------------------------------ #

    def _on_paste_key(self) -> None:
        self.key.SetFocus()
        if not self.key.CanPaste():
            self._say("Copy the key first, then choose Paste Key.")
            return
        self.key.SelectAll()
        self.key.Paste()
        self._say("Key pasted. Clear your clipboard after use.")

    def _on_get_key(self) -> None:
        from quill.core.windows_dictation.cloud_files import SAFE_MODE_SENTENCE, safe_mode_on

        if safe_mode_on():
            self._say(SAFE_MODE_SENTENCE)
            return
        url = SERVICES[max(0, self.service.GetSelection())].key_url
        opener = self._open_url
        if opener is None:
            import webbrowser

            opener = webbrowser.open
        if opener(url) is False:
            self._say("QUILL could not open your browser. See About this service for help.")

    def _on_test(self) -> None:
        if self._testing:
            self._announce("Still testing. Wait for the answer.")
            return
        from quill.core.windows_dictation import cloud_files as cloud
        from quill.core.windows_dictation.cloud_files_run import check_service
        from quill.ui.dialog_contract import show_message_box

        if cloud.safe_mode_on():
            self._say(cloud.SAFE_MODE_SENTENCE)
            return
        service_id = self.service_id()
        key = self.key.GetValue()
        location = self.location.GetValue() if self.location.IsShown() else ""
        name = cloud.service(service_id).name
        if not key.strip() and not cloud.service_state(service_id).has_key:
            self._say(f"Paste your {name} key first, then test it.")
            self.key.SetFocus()
            return
        if (
            show_message_box(
                f"Send three seconds of generated silence to {name} with your key? "
                "This may use credit. No recording or microphone input is used. "
                "This does not save the key or approve any recordings.",
                f"Test {name}?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            != wx.YES
        ):
            return
        self._testing = True
        self._remove_was_enabled = self.remove.IsEnabled()
        # Alt+T can activate Test while the caret is in Key or another input.
        # Leave About and Privacy alone if the person is reading there.
        inputs = self._inputs()
        if any(control.HasFocus() for control in inputs):
            self.about.SetFocus()
        for control in inputs:
            control.Enable(False)
        self._announce(f"Testing {name}.")

        def work(**_kwargs: Any) -> str:
            return check_service(service_id, key, location)

        def done(_name: str, sentence: Any) -> None:
            wx.CallAfter(self._tested, str(sentence))

        def failed(_name: str, error: BaseException) -> None:
            from quill.core.windows_dictation.file_transcribe import plain

            message = (
                plain(error)
                if isinstance(error, cloud.CloudFileError)
                else f"Could not test {name}. Please try again."
            )
            wx.CallAfter(self._tested, message)

        submit = self._submit
        if submit is None:
            from quill.ui.update_download import thread_submit

            submit = thread_submit
        try:
            submit("quill-cloud-transcription-test", work, on_success=done, on_failure=failed)
        except Exception:  # noqa: BLE001 - never repeat a raw error with credentials
            self._tested("The test could not start. Try again.")

    def _inputs(self) -> tuple[Any, ...]:
        return (
            self.service,
            self.key,
            self.paste_key,
            self.location,
            self.get_key,
            self.test,
            self.save,
            self.remove,
        )

    def _tested(self, sentence: str) -> None:
        if not self or self.IsBeingDeleted():
            return
        self._testing = False
        for control in self._inputs():
            control.Enable(True)
        self.remove.Enable(self._remove_was_enabled)
        self._say(sentence)

    def _on_save(self) -> None:
        from quill.core.windows_dictation.cloud_files import CloudFileError, save_service
        from quill.core.windows_dictation.file_transcribe import plain

        location = self.location.GetValue() if self.location.IsShown() else ""
        try:
            sentence = save_service(self.service_id(), self.key.GetValue(), location)
        except CloudFileError as error:
            self._say(plain(error))
            (self.location if "region" in plain(error).lower() else self.key).SetFocus()
            return
        self.changed = True
        self._show_service()
        self._say(sentence)

    def _on_remove(self) -> None:
        from quill.core.windows_dictation.cloud_files import CloudFileError, remove_service
        from quill.core.windows_dictation.file_transcribe import plain
        from quill.ui.dialog_contract import show_message_box

        found = SERVICES[max(0, self.service.GetSelection())]
        consequence = (
            "This forgets the Azure key and region."
            if found.needs_location
            else "The shared AI key will remain available outside recordings."
        )
        if (
            show_message_box(
                f"Remove {found.name} from recording transcription? {consequence}",
                "Remove service?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            != wx.YES
        ):
            return
        try:
            sentence = remove_service(self.service_id())
        except CloudFileError as error:
            self._say(plain(error))
            return
        self.changed = True
        # Refresh disables Remove. Move first so Windows never loses focus.
        self.service.SetFocus()
        self._show_service()
        self._say(sentence)


def offer_setup_in_ask(frame: Any, message: str) -> bool:
    """Local Ask action. Only a named setup question, never arbitrary tool arguments."""
    import re

    from quill.core.windows_dictation import cloud_files as cloud
    from quill.ui.dialog_contract import show_message_box

    open_setup = getattr(frame, "_setup_recordings", None)
    if not callable(open_setup):
        return False
    match = re.fullmatch(
        r"(?:how (?:do|can) i get speaker labels (?:from|with) |"
        r"(?:how (?:do|can) i |please )?set up (?:cloud )?transcription (?:for|with) )"
        r"(microsoft(?: azure)?|azure|(?:google )?gemini|google|openai)[?.!]?",
        " ".join(message.casefold().split()),
    )
    if not match:
        return False
    company = match.group(1)
    provider = (
        cloud.OPENAI
        if company == "openai"
        else cloud.GEMINI
        if company.startswith(("google", "gemini"))
        else cloud.AZURE
    )
    service = cloud.service(provider)
    if cloud.safe_mode_on():
        frame._announce(cloud.SAFE_MODE_SENTENCE)
        return True
    answer = (
        "OpenAI does not supply speaker labels. Use Find speakers on this computer."
        if provider == cloud.OPENAI
        else "In Transcribe a Recording, select this service and check Find speakers."
    )
    answer += " Enter your key only in Set Up Cloud Transcription, never in Ask."
    frame._message.ChangeValue("")
    frame._status.SetValue(answer)
    if (
        show_message_box(
            f"{answer}\n\nOpen Set Up Cloud Transcription at {service.name}?",
            "Cloud transcription help",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            frame,
        )
        == wx.YES
    ):
        open_setup(parent=frame, service_id=provider)
    if frame:
        frame._message.SetFocus()
    return True
