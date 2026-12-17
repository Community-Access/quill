"""What a finished transcription or speech-model download tells you, decided once.

QUILL, QUILL Lite, QUILL Transcribe and QUILL Cast all run background work
that can take an hour: a recording being transcribed, a speech model of a
gigabyte or more being downloaded. When it ends, the person is often in another
program. This module is the family's one answer to "what do we tell them, and
how loudly" (complete.md section 7, R-NOTIFY); the UI half that spends the
answer is :mod:`quill.ui.transcription_notify`.

Four rules, each a test:

* **Told once, in words.** In front, the sentence is spoken (and brailled)
  and there is no toast. Elsewhere, the toast *is* the telling -- screen
  readers read it aloud -- so the sentence is spoken only when no toast was
  really shown (:mod:`quill.ui.transcription_notify`).
* **Only the app that ran the job raises it.** QUILL, Transcribe, Cast and
  Radio share one notification file, so all of them can *show* the notice --
  but a toast from each would be four toasts for one recording.
* **A failure always gets through.** It has its own quiet-hours kind that quiet
  hours never hold back, and the "Notify when a transcription finishes" switch
  does not turn it off: "it did not work" is never news to be filtered.
* **The app's toast switch is the last word on toasts.** Off, nothing pops up
  for anything; the Notifications list still keeps the record.

The two switches are the family vocabulary: ``notify_transcription_finished``
(also covering a speech model download, which only ever happens so that a
transcription can) and ``toasts_enabled``, the name QUILL Cast already used.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.quiet_hours import Kind

__all__ = [
    "NOTIFY_SETTING",
    "TOASTS_SETTING",
    "Notice",
    "download_failed",
    "download_finished",
    "quiet_kind",
    "should_toast",
    "transcription_failed",
    "transcription_finished",
]

#: The switch: "Notify when a transcription finishes". On by default.
NOTIFY_SETTING = "notify_transcription_finished"
#: The app's desktop-toast switch, as QUILL Cast has always named it. On by default.
TOASTS_SETTING = "toasts_enabled"


@dataclass(frozen=True, slots=True)
class Notice:
    """One toast: its title and body, what it opens, and whether it is bad news.

    The title is the outcome ("Transcript ready") and the body only the
    details ("Episode 212, 58 minutes, 3 speakers"): a toast reads both, so
    the outcome in the body too would be said twice. :attr:`sentence` joins
    them for everywhere that shows one line -- the Notifications list.
    """

    title: str
    body: str
    target: str = ""
    failed: bool = False
    #: ``"transcription"`` or ``"download"``: which quiet-hours kind applies.
    subject: str = "transcription"

    @property
    def sentence(self) -> str:
        """ "Transcript ready: Episode 212, 58 minutes, 3 speakers"."""
        return f"{self.title}: {self.body}" if self.body else self.title


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def transcription_finished(
    name: str,
    *,
    minutes: int | None = None,
    speakers: int | None = None,
    target: str = "",
) -> Notice:
    """Title "Transcript ready", body "Episode 212, 58 minutes, 3 speakers".

    Unknown parts are left out rather than guessed, and so is one speaker: a
    recording with one voice, or with no speaker labels, says nothing about
    speakers.
    """
    parts = [str(name or "").strip() or "your recording"]
    if minutes is not None and minutes > 0:
        parts.append(_plural(int(minutes), "minute"))
    if speakers is not None and speakers > 1:
        parts.append(_plural(int(speakers), "speaker"))
    return Notice(title="Transcript ready", body=", ".join(parts), target=target)


def transcription_failed(name: str, reason: str = "", *, target: str = "") -> Notice:
    """Title "Transcription failed", body "meeting.mp3. The file could not be read." """
    body = f"{str(name or '').strip() or 'your recording'}."
    if str(reason or "").strip():
        body += f" {str(reason).strip()}"
    return Notice(title="Transcription failed", body=body, target=target, failed=True)


def download_finished(model_name: str, *, target: str = "") -> Notice:
    """Title "Download finished", body "Parakeet Ultra is ready to use"."""
    name = str(model_name or "").strip() or "The speech model"
    return Notice(
        title="Download finished",
        body=f"{name} is ready to use",
        target=target,
        subject="download",
    )


def download_failed(model_name: str, reason: str = "", *, target: str = "") -> Notice:
    """Title "Download failed", body "Parakeet Ultra. Check the internet connection." """
    body = f"{str(model_name or '').strip() or 'The speech model'}."
    if str(reason or "").strip():
        body += f" {str(reason).strip()}"
    return Notice(
        title="Download failed", body=body, target=target, failed=True, subject="download"
    )


def quiet_kind(notice: Notice) -> str:
    """The quiet-hours kind for *notice*.

    A finished transcription is its own silenceable kind; a finished download
    reuses :data:`Kind.DOWNLOAD`, which already means "a download finished and
    says so". Either failure is never held back: a transcription failure has
    its own unsilenceable kind and a download failure is :data:`Kind.URGENT`.
    """
    if notice.subject == "download":
        return Kind.URGENT if notice.failed else Kind.DOWNLOAD
    return Kind.TRANSCRIPTION_FAILED if notice.failed else Kind.TRANSCRIPTION_FINISHED


def should_toast(
    notice: Notice,
    *,
    in_front: bool,
    ran_here: bool,
    notify_on: bool,
    toasts_on: bool,
    held_back: bool,
) -> bool:
    """Whether this app raises a desktop toast for *notice*. See the module rules.

    *held_back* is quiet hours' answer for :func:`quiet_kind` -- which is always
    no for a failure, and is ignored for one anyway, so a caller that asked
    the wrong question still cannot hide a failure.
    """
    if in_front or not ran_here or not toasts_on:
        return False
    if notice.failed:
        return True
    return notify_on and not held_back
