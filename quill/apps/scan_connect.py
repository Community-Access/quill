"""Scan > Perspective Connect jobs (beta): take a job's pictures, send their text back.

Step 2 of docs/design/perspective-connect.md; the service itself is the shared,
wx-free ``quill.core.connect``. Present only when Scanning options > Show beta
features is checked, and refused in Safe Mode, which turns every online
feature off.

A job is claimed and its files downloaded in the jobs window
(``scan_connect_dialog``); the files go to Scan's own temporary storage folder,
never beside the person's files, and come in through ``add_pictures`` like any
other picture, so they are read the same way. Each page remembers its job
(``ScanPage.connect_job``, kept in saved sessions), and the workspace and the
claimed jobs' titles are kept in ``connect.json`` beside Scan's other settings,
so a job can be finished after Scan has been closed and the session reopened.

Nothing leaves the computer until the person chooses Send text: then the
corrected text of the job's pages, in order, each under a "Page N" line, is
uploaded as one ``.txt`` result and the job is completed.
"""

import logging
import webbrowser

import wx

from quill.core.connect import QUILL_SCAN, safe_mode_active
from quill.core.connect.errors import GENERIC_MESSAGE, ConnectError
from quill.core.connect.model import safe_file_name
from quill.io.scanning.inbox import needs_ocr
from quill.io.scanning.text_export import numbered_text
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

_log = logging.getLogger(__name__)

SAFE_MODE = "Perspective Connect is off in Safe Mode."
BETA_OFF = (
    "Perspective Connect jobs is a beta feature. Turn on Show beta features in Scan, "
    "Scanning options."
)
NO_JOB_PAGES = (
    "No page here came from a Perspective Connect job. Claim one in Scan, Perspective Connect jobs."
)
FORGOTTEN = (
    "Scan no longer has that job's details, so its text cannot be sent. "
    "Open Perspective Connect jobs and claim it again."
)
NOTHING_SENT = "Nothing sent. The job is still yours."
#: Said for a 402, or a workspace whose plan says it cannot be used.
PLAN_SENTENCE = (
    "Your workspace needs a Perspective Connect plan before it can receive jobs. "
    "Someone who manages the workspace can subscribe on the Perspective Connect website."
)
#: How pages from a job are said to have arrived ("Added 3 pages from Perspective Connect.").
ORIGIN = "from Perspective Connect"
STATE_FILE = "connect.json"
#: A job's pages wait this long between tries while Scan is busy.
BUSY_RETRY_MS = 1_000


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def sender_of(name):
    return name.strip() or "the sender"


class ConnectState:
    """The chosen workspace and the jobs this install has claimed, in connect.json.

    ``claimed`` maps a job ID to its workspace, title and sender, which is what
    Send text needs once the job's pages are read. Written atomically.
    """

    def __init__(self, path):
        from quill.core.storage import read_json

        self.path = path
        raw = read_json(path, {}) if path is not None else {}
        raw = raw if isinstance(raw, dict) else {}
        workspace = raw.get("workspace", "")
        self.workspace = workspace if isinstance(workspace, str) else ""
        claimed = raw.get("claimed", {})
        self.claimed = {
            str(key): {k: str(v) for k, v in value.items() if k in ("org", "title", "from")}
            for key, value in (claimed.items() if isinstance(claimed, dict) else ())
            if isinstance(value, dict)
        }

    def save(self):
        from quill.core.storage import write_json_atomic

        if self.path is None:
            return
        try:
            write_json_atomic(
                self.path,
                {"version": 1, "workspace": self.workspace, "claimed": self.claimed},
            )
        except OSError:
            _log.warning("Perspective Connect state could not be saved.", exc_info=True)

    def remember(self, org_id, job):
        self.claimed[job.id] = {
            "org": org_id,
            "title": job.title,
            "from": job.requester_name,
        }
        self.save()

    def forget(self, job_id):
        if self.claimed.pop(job_id, None) is not None:
            self.save()

    def claimed_in(self, org_id):
        return [job_id for job_id, info in self.claimed.items() if info.get("org") == org_id]


class ScanConnect:
    """The Scan window's half: the two menu rows, adding a job's pages, sending text."""

    #: Opens the sign-in address; a test replaces it.
    connect_open_browser = staticmethod(webbrowser.open)

    def connect_commands(self):
        return [
            ("connect_jobs", "Perspective Co&nnect jobs (beta)...", self.open_connect_jobs),
            ("connect_send", "Sen&d text to Perspective Connect (beta)...", self.send_connect_text),
        ]

    # ------------------------------------------------------------ plumbing

    def connect_session(self):
        session = self.__dict__.get("_connect_session")
        if session is None:
            from quill.core.connect.auth import ConnectSession

            session = self._connect_session = ConnectSession(QUILL_SCAN)
        return session

    def connect_client(self):
        client = self.__dict__.get("_connect_client")
        if client is None:
            from quill.core.connect.client import ConnectClient

            client = self._connect_client = ConnectClient(self.connect_session(), app=QUILL_SCAN)
        return client

    def connect_state(self):
        state = self.__dict__.get("_connect_state")
        if state is None:
            path = getattr(self, "settings_path", None)
            state = self._connect_state = ConnectState(
                path.with_name(STATE_FILE) if path is not None else None
            )
        return state

    def connect_device(self):
        """This install's (device ID, device name). Reads a file: call it off the UI thread."""
        from quill.core.connect.device import device_id, device_name

        path = getattr(self, "settings_path", None)
        return device_id(path.parent if path is not None else None), device_name(
            QUILL_SCAN.display_name
        )

    def connect_refused(self):
        """Why Connect cannot be used now, or ``""``."""
        if safe_mode_active():
            return SAFE_MODE
        if not self.options.beta_features:
            return BETA_OFF
        return ""

    def connect_pages(self, job_id):
        """The job's pages as (page number, page), in document order."""
        return [(n, p) for n, p in enumerate(self.pages, 1) if p.connect_job == job_id]

    def connect_say_error(self, error):
        from quill.core.connect.errors import ConnectPlanError

        if isinstance(error, ConnectPlanError):
            self.say(PLAN_SENTENCE)
        elif isinstance(error, ConnectError):
            self.say(error.message)
        else:
            _log.error("Perspective Connect failed.", exc_info=error)
            self.say(GENERIC_MESSAGE)

    # ------------------------------------------------------------ the window

    def open_connect_jobs(self):
        refused = self.connect_refused()
        if refused:
            self.say(refused)
            return
        from quill.apps.scan_connect_dialog import ConnectJobsDialog

        with ConnectJobsDialog(self) as dialog:
            dialog.start()
            try:
                show_modal_dialog(dialog, "Perspective Connect jobs")
            finally:
                dialog.stop()
            after = dialog.after
        if after is not None:
            after()

    def add_connect_pages(self, job_id, paths):
        """Add a claimed job's downloaded files as pages, and mark them as the job's."""
        if getattr(self, "closed", False):
            return
        if self.busy:  # held, never dropped: the files are only in Scan's storage
            wx.CallLater(BUSY_RETRY_MS, self.add_connect_pages, job_id, paths)
            return
        before = {page.page_id for page in self.pages}

        def mark():
            for page in self.pages:
                if page.page_id not in before:
                    page.connect_job = job_id

        self.add_pictures(paths, ORIGIN, then=mark)

    # ------------------------------------------------------------ send back

    def choose_connect_job(self, jobs):
        """Which job's text to send, when pages from several jobs are here."""
        claimed = self.connect_state().claimed
        titles = [
            claimed.get(job_id, {}).get("title") or "A Perspective Connect job" for job_id in jobs
        ]
        current = getattr(self.current, "connect_job", "")
        with wx.SingleChoiceDialog(
            self, "Send the text of which job?", "Send text to Perspective Connect", titles
        ) as dialog:
            dialog.SetSelection(jobs.index(current) if current in jobs else 0)
            if show_modal_dialog(dialog, "Send text to Perspective Connect") != wx.ID_OK:
                return None
            return jobs[dialog.GetSelection()]

    def send_connect_text(self, job_id=None):
        refused = self.connect_refused()
        if refused:
            self.say(refused)
            return
        jobs = list(dict.fromkeys(p.connect_job for p in self.pages if p.connect_job))
        if job_id is None:
            if not jobs:
                self.say(NO_JOB_PAGES)
                return
            job_id = jobs[0] if len(jobs) == 1 else self.choose_connect_job(jobs)
            if job_id is None:
                self.say(NOTHING_SENT)
                return
        pages = self.connect_pages(job_id)
        info = self.connect_state().claimed.get(job_id)
        if not pages:
            self.say(NO_JOB_PAGES)
            return
        if not info or not info.get("org"):
            self.say(FORGOTTEN)
            return
        if not self.connect_confirm_unread(pages):
            self.say(NOTHING_SENT)
            return
        title, sender = info.get("title") or "Scanned text", sender_of(info.get("from", ""))
        count = plural(len(pages), "page")
        text = numbered_text(tuple(page.corrected for _number, page in pages))
        self.say("Sending the text to Perspective Connect.")

        def send():
            client = self.connect_client()
            device, _name = self.connect_device()
            attachment = client.upload_result(
                job_id,
                file_name=f"{safe_file_name(title, fallback='scanned-text')}.txt",
                content_type="text/plain",
                data=text.encode("utf-8"),
                description=f"The text of {count} of {title}, read by QUILL Scan.",
            )
            client.complete(
                info["org"], job_id, device, [attachment], note=f"QUILL Scan read {count}."
            )

        def sent(result):
            error = result.exception()
            if error is not None:
                self.connect_say_error(error)
                return
            for _number, page in pages:
                page.connect_job = ""
            self.connect_state().forget(job_id)
            self.say(f"Sent the text of {count} to {sender}. The job is complete.")

        self.worker(send, sent)

    def connect_confirm_unread(self, pages):
        """Ask once, when some of the job's pages are unread or have lines to check."""
        unread = [n for n, p in pages if needs_ocr(p) or not p.corrected.strip()]
        checks = [
            n
            for n, p in pages
            if n not in unread and p.reading is not None and p.reading.low_confidence_count
        ]
        if not unread and not checks:
            return True
        parts = []
        if unread:
            verb = "is" if len(unread) == 1 else "are"
            parts.append(f"{plural(len(unread), 'page')} of this job {verb} not read yet")
        if checks:
            verb = "has" if len(checks) == 1 else "have"
            parts.append(f"{plural(len(checks), 'page')} {verb} lines to check")
        question = " and ".join(parts)
        answer = show_message_box(
            f"{question[0].upper()}{question[1:]}. Send the text anyway?",
            "Send text to Perspective Connect",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        return answer == wx.YES


__all__ = ["ConnectState", "ScanConnect"]
