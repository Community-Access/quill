"""User-approved installation of optional Phonon language packs."""

from __future__ import annotations

import threading
import webbrowser
from collections.abc import Callable
from typing import Any

from quill.core.speech import phonon_language_packs as packs


def show_phonon_language_packs(
    parent: Any, on_ready: Callable[[], None], announce: Callable[[str], None] | None = None
) -> None:
    import wx

    from quill.core.assistant_ai import _safe_mode_active
    from quill.core.speech.hf_auth import HF_TOKEN_URL, load_hf_token
    from quill.core.speech.phonon_tts import cpu_supported, ptts_importable
    from quill.ui.ai_transcribe_dialog import AIProgressDialog
    from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog

    title = "Phonon Language Packs"
    if _safe_mode_active() or not (cpu_supported() and ptts_importable()):
        show_message_box(
            "Language packs require a supported Phonon installation and are "
            "unavailable in Safe Mode.",
            title,
            wx.OK | wx.ICON_INFORMATION,
            parent,
            announce=announce,
        )
        return
    language = "es"
    if packs.installed(language):
        show_message_box(
            "Spanish is installed. Choose Spanish (Phonon 40M) in the voice list.",
            title,
            wx.OK | wx.ICON_INFORMATION,
            parent,
            announce=announce,
        )
        on_ready()
        return
    saved_token = load_hf_token()
    with wx.Dialog(parent, title=title) as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        notice = wx.StaticText(
            dialog,
            label=(
                "Spanish (Phonon 40M), about 75 MB. Noncommercial use only, "
                "under Creative Commons Attribution-NonCommercial 4.0. "
                "Read the license and accept Gradium’s conditions on the model page in "
                "your Hugging Face account first. QUILL’s confirmation does not accept "
                "those conditions for you. Downloads use your access token; your text "
                "stays on this computer."
            ),
        )
        notice.Wrap(460)
        model = wx.Button(dialog, label="Open Gradium model and terms")
        license_button = wx.Button(dialog, label="Read CC BY-NC 4.0 license")
        tokens = wx.Button(dialog, label="Open Hugging Face access tokens")
        consent = wx.CheckBox(
            dialog,
            label="I have accepted Gradium’s conditions and will use this pack noncommercially",
        )
        use_other = wx.CheckBox(dialog, label="Use a different access token for this download")
        use_other.Show(bool(saved_token))
        download = wx.Button(dialog, id=wx.ID_OK, label="Download Spanish")
        download.Enable(False)
        consent.Bind(wx.EVT_CHECKBOX, lambda event: download.Enable(event.IsChecked()))
        model.Bind(wx.EVT_BUTTON, lambda _event: webbrowser.open(packs.model_page(language)))
        license_button.Bind(wx.EVT_BUTTON, lambda _event: webbrowser.open(packs.LICENSE_URL))
        tokens.Bind(wx.EVT_BUTTON, lambda _event: webbrowser.open(HF_TOKEN_URL))
        for item in (
            notice,
            model,
            license_button,
            tokens,
            consent,
            use_other,
            download,
            wx.Button(dialog, id=wx.ID_CANCEL),
        ):
            layout.Add(item, 0, wx.EXPAND | wx.ALL, 7)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        dialog.SetSizerAndFit(layout)
        model.SetFocus()
        result = show_modal_dialog(dialog, title, announce=announce)
        if result != wx.ID_OK or not consent.GetValue():
            return
        token = "" if use_other.GetValue() else saved_token

    if not token:
        token = _request_token(wx, parent, announce)
    if token is None:
        return
    if not token:
        show_message_box(
            "A Hugging Face read token is required to download this model.",
            title,
            wx.OK | wx.ICON_INFORMATION,
            parent,
            announce=announce,
        )
        return
    _start_download(wx, parent, token, language, on_ready, AIProgressDialog)


def _request_token(
    wx: Any, parent: Any, announce: Callable[[str], None] | None
) -> str | None:
    from quill.ui.dialog_contract import show_modal_dialog

    with wx.PasswordEntryDialog(
        parent,
        "Paste a read token from the Hugging Face account that accepted the model terms. "
        "This dialog does not save the token.",
        "Authorize Phonon download",
    ) as prompt:
        if show_modal_dialog(prompt, "Authorize Phonon download", announce=announce) != wx.ID_OK:
            return None
        return str(prompt.GetValue()).strip()


def _start_download(
    wx: Any,
    parent: Any,
    token: str,
    language: str,
    on_ready: Callable[[], None],
    progress_dialog: Any,
) -> None:
    cancel = threading.Event()
    progress = progress_dialog(
        parent, "Downloading Phonon Spanish", "Preparing download...", on_cancel=cancel.set
    )
    progress.show()

    def run() -> None:
        try:
            packs.download_pack(
                language,
                token,
                cancelled=cancel.is_set,
                progress=lambda pct, msg: wx.CallAfter(progress.set_progress, pct, msg),
            )
        except packs.PackDownloadError as exc:
            if cancel.is_set():
                wx.CallAfter(progress.close)
            else:
                wx.CallAfter(
                    progress.switch_to_ok,
                    str(exc) + "\nOpen Phonon Language Packs "
                    "again to review the model page or retry.",
                )
            return
        wx.CallAfter(
            progress.switch_to_ok,
            "Spanish is installed and available in the Phonon "
            "voice list. Your default voice has not changed.",
            on_ok=on_ready,
        )

    threading.Thread(target=run, daemon=True).start()  # GATE-40-OK: optional pack download.
