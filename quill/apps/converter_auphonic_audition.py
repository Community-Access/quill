"""A short, consented Auphonic audition using the existing production runner."""

from __future__ import annotations

import tempfile
import wave
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.publish.auphonic_plan import AuphonicChoices, SourceDetails


class ConverterAuphonicAuditionMixin:
    def _start_auphonic_audition(
        self,
        choices: AuphonicChoices,
        token: str,
        remember: bool,
        account: str,
        source: Path,
        eligible: list[Path],
    ) -> None:
        from quill.core.publish.auphonic_plan import confirmation_text
        from quill.ui.converter_auphonic_dialog import confirm

        ffmpeg = self._ffmpeg()
        if ffmpeg is None:
            return
        dest = self._destination()
        sample_choices = replace(
            choices,
            output_format="wav",
            output_bitrate="",
            output_ending="",
            metadata_title=f"{source.stem} audition",
            artist="",
            album="",
            subtitle="",
            summary="",
            track="",
            url="",
            cover="",
            chapters=None,
            second_format="",
            transcript=False,
            shownotes=False,
        )
        text = (
            f"Audition only: the first three minutes of {source.name}, or the whole file "
            "if shorter, will be uploaded to Auphonic as a new production. "
            "Auphonic charges a minimum of three minutes of credit for each production. "
            "This sample is not the full recording; results can differ on the full file.\n\n"
            "The audition requests a WAV result. Explicit cover art, tags, chapters, "
            "transcripts and show notes are not sent, but your preset may include "
            "extra services or charges. If the preset publishes to an external "
            "service, Auphonic must require review before publishing.\n\n"
            + confirmation_text(sample_choices, [source], [], dest, account=account)
        )
        if not confirm(self, text):
            self._announce("The audition was not sent to Auphonic.")
            return
        answer = self._show_message_box(
            "This audition starts a separate Auphonic production and spends at least "
            "three minutes of credit. Send the excerpt and spend that credit?",
            "Confirm audition credit",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        if answer not in (wx.YES, wx.ID_YES):
            self._announce("The audition was not sent to Auphonic.")
            return
        if remember:
            from quill.apps.converter_auphonic import save_token

            if not save_token(token):
                self._announce("The token could not be stored; it is used for this run only.")
        self._audition_session = (tuple(eligible), choices, token, remember)
        credit_details: dict[Path, SourceDetails] = {}

        def work(runner: Any) -> Any:
            from quill.core.audio.media_probe import probe
            from quill.core.publish.auphonic_audition import prepare_sample

            with tempfile.TemporaryDirectory(prefix="quill-auphonic-audition-") as directory:
                clip = Path(directory) / "audition.wav"
                prepare_sample(ffmpeg, source, clip, runner)
                duration = probe(clip).duration_s
                credit_details[clip] = SourceDetails(duration_s=duration)
                return runner.send(sample_choices, [clip], dest, details=credit_details.get)

        self._auphonic_run(
            token,
            work,
            f"Auditioning {source.name} with Auphonic",
            dest,
            heading=text,
            credit_details=credit_details,
            audition=True,
            on_done=self._auphonic_audition_done,
        )

    def _auphonic_audition_done(self, result: Any) -> None:
        from quill.core.publish.auphonic_run import SAVED

        if len(result.outcomes) != 1 or result.outcomes[0].state != SAVED:
            return
        wav = next(
            (path for path in result.outcomes[0].files if path.suffix.lower() == ".wav"), None
        )
        if wav is None:
            self._announce("The audition finished, but no WAV file was returned.", force=True)
            return
        try:
            with wave.open(str(wav), "rb") as sound:
                duration = sound.getnframes() / sound.getframerate()
            import winsound

            if getattr(self, "_previewing", False):
                self.stop_preview()
            number = getattr(self, "_preview_number", 0) + 1
            self._preview_number = number
            self._previewing = True
            set_controls = getattr(self, "_set_preview_controls", None)
            if set_controls is not None:
                set_controls("preview")
            winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except (OSError, EOFError, wave.Error, ZeroDivisionError, RuntimeError) as error:
            self._previewing = False
            self._announce(f"Could not play the saved audition: {error}", force=True)
            return
        self._announce(
            "Playing the Auphonic audition. Press Ctrl+P to stop, or Ctrl+Shift+A "
            "to review the same settings for the full recording.",
            force=True,
        )
        wx.CallLater(max(1, int(duration * 1000) + 1000), self._preview_ended, number)
