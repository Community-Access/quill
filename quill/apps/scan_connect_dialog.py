"""The Perspective Connect jobs window (beta): sign in, see waiting jobs, claim one.

Opened from Scan > Perspective Connect jobs (``scan_connect``). Every request
runs on the Scan window's worker and comes back through ``wx.CallAfter``; the
window never waits on the network. Each outcome is one spoken sentence; what
the screen reader already says -- the title, a focused control, a list row --
is never said again (GATE-13).

Tab order: Sign in (or Sign out), Workspace (only with more than one), the jobs
list, the selected job's instructions, Refresh, Claim and read, Send text,
Fail job and Close. Escape closes, except while signing in, when it cancels
the sign-in and the window stays open.

Claim and read downloads the job's files into Scan's own storage folder and
closes the window, so the pages are added and read in Scan's main window with
focus back where the person works. Send text closes it too and runs from
there, where the question about unread pages belongs.
"""

import logging
import threading
from datetime import datetime
from pathlib import Path

import wx

from quill.apps.scan_connect import PLAN_SENTENCE, plural, sender_of
from quill.core.connect.errors import (
    GENERIC_MESSAGE,
    NOT_SET_UP_MESSAGE,
    ConnectAlreadyClaimedError,
    ConnectError,
    ConnectNotFoundError,
    ConnectPlanError,
    ConnectSignInError,
)
from quill.core.connect.model import safe_file_name
from quill.core.secrets import SecretsWipeIncomplete
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size

_log = logging.getLogger(__name__)

TITLE = "Perspective Connect jobs"
NOT_SIGNED_IN = "You are not signed in to Perspective Connect. Choose Sign in to begin."
SIGNING_IN = (
    "Sign in to Perspective Connect in your web browser, then come back here. "
    "Press Escape to cancel."
)
SIGN_IN_CANCELLED = "Sign-in cancelled."
SIGN_IN_TIMED_OUT = "Sign-in took too long and was stopped. Choose Sign in to try again."
SIGNED_IN = "Signed in to Perspective Connect."
SIGNED_OUT = "Signed out of Perspective Connect."
STILL_WORKING = "Perspective Connect is still working. Wait a moment."
CHOOSE_A_JOB = "Choose a job in the list first."
SIGN_IN_FIRST = "Sign in to Perspective Connect first."
CLAIMED_ELSEWHERE = "That job was claimed on another device."
NOT_YOURS_YET = "Claim that job first, with Claim and read."
ALREADY_IN_SCAN = "That job's pages are already in Scan. Choose Send text when they are read."
NO_INSTRUCTIONS = "No instructions came with this job."
NOT_FAILED = "Nothing sent. The job is unchanged."


def jobs_sentence(waiting, claimed):
    """How many jobs are waiting, and how many claimed jobs are still to finish."""
    if not waiting:
        said = "No jobs are waiting."
    elif len(waiting) == 1:
        said = "1 job is waiting."
    else:
        said = f"{len(waiting)} jobs are waiting."
    if claimed:
        said += f" You have {plural(len(claimed), 'claimed job')} to finish."
    return said


def when_sent(stamp):
    """An ISO time as the person's own clock says it: "9 December at 2:15 PM"."""
    try:
        moment = datetime.fromisoformat(stamp.strip().replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return ""
    if moment.tzinfo is not None:
        moment = moment.astimezone()
    hour = moment.hour % 12 or 12
    half = "AM" if moment.hour < 12 else "PM"
    return f"{moment.day} {moment:%B} at {hour}:{moment.minute:02d} {half}"


def job_row(job, claimed):
    """One line of the jobs list: title, sender, how many files, when it was sent."""
    parts = [job.title, f"from {sender_of(job.requester_name)}", plural(len(job.inputs), "file")]
    when = when_sent(job.created_at)
    if when:
        parts.append(f"sent {when}")
    row = ", ".join(parts)
    return f"Claimed by you: {row}" if claimed else row


class Snapshot:
    """What a refresh found."""

    def __init__(self, workspaces, org_id, waiting, claimed, gone):
        self.workspaces, self.org_id = workspaces, org_id
        self.waiting, self.claimed, self.gone = waiting, claimed, gone


class ConnectJobsDialog(wx.Dialog):
    def __init__(self, scan):
        super().__init__(scan, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.scan = scan
        self.cancel = threading.Event()
        self.working = False
        self.signing_in = False
        self.signed_in = False
        self.workspaces = []
        self.org_id = ""
        self.rows = []  # (Job, claimed by this install)
        #: What Scan does once the window has closed: add a job's pages, or send text.
        self.after = None
        root = wx.BoxSizer(wx.VERTICAL)
        self.status = wx.StaticText(self, label="Checking your Perspective Connect sign-in.")
        root.Add(self.status, 0, wx.ALL, 8)
        self.sign = wx.Button(self, label="&Sign in")
        self.sign.SetHelpText(
            "Sign in opens your web browser at Perspective Connect; sign in there and come "
            "back. Sign out forgets this computer's sign-in. Your sign-in is kept in Windows "
            "protected storage."
        )
        root.Add(self.sign, 0, wx.ALL, 8)
        self.workspace_label = wx.StaticText(self, label="&Workspace")
        root.Add(self.workspace_label, 0, wx.LEFT | wx.RIGHT, 8)
        self.workspace = wx.Choice(self, name="Workspace")
        self.workspace.SetHelpText(
            "The Perspective Connect workspace whose jobs are listed. Scan remembers the one "
            "you choose."
        )
        root.Add(self.workspace, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Jobs"), 0, wx.LEFT | wx.RIGHT, 8)
        self.jobs = wx.ListBox(self, size=dip_size(self, 480, 160), name="Jobs")
        self.jobs.SetHelpText(
            "Jobs sent to QUILL Scan and waiting, oldest first: the title, who sent it, how "
            "many files and when. Jobs you have claimed and not finished come first."
        )
        root.Add(self.jobs, 1, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Instructions"), 0, wx.LEFT | wx.RIGHT, 8)
        self.instructions = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 480, 100),
            name="Instructions",
        )
        self.instructions.SetHelpText(
            "What the sender asked for with the selected job. It is shown to you; Scan does "
            "not act on it."
        )
        root.Add(self.instructions, 0, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        refresh = wx.Button(self, label="&Refresh")
        refresh.SetHelpText("Check Perspective Connect again for waiting jobs.")
        claim = wx.Button(self, label="C&laim and read")
        claim.SetHelpText(
            "Take the selected job for this computer, download its files into Scan and read "
            "them as pages. Nothing is sent back until you choose Send text."
        )
        send = wx.Button(self, label="Send te&xt")
        send.SetHelpText(
            "Send the text of the selected claimed job's pages back to the sender as one text "
            "file, and mark the job complete."
        )
        fail = wx.Button(self, label="&Fail job...")
        fail.SetHelpText(
            "Tell the sender, in one line, that the selected job cannot be done. The job ends "
            "and the sender reads your reason."
        )
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText(
            "Close this window. Claimed jobs stay yours; finish them later from the Scan menu."
        )
        for button in (refresh, claim, send, fail, close):
            buttons.Add(button, 0, wx.RIGHT, 6)
        root.Add(buttons, 0, wx.ALL, 8)
        self.SetSizerAndFit(root)
        self.show_workspaces([])
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.sign.Bind(wx.EVT_BUTTON, lambda _e: self.sign_in_or_out())
        refresh.Bind(wx.EVT_BUTTON, lambda _e: self.refresh())
        claim.Bind(wx.EVT_BUTTON, lambda _e: self.claim())
        send.Bind(wx.EVT_BUTTON, lambda _e: self.send())
        fail.Bind(wx.EVT_BUTTON, lambda _e: self.fail())
        self.workspace.Bind(wx.EVT_CHOICE, lambda _e: self.workspace_chosen())
        self.jobs.Bind(wx.EVT_LISTBOX, lambda _e: self.show_instructions())
        self.Bind(wx.EVT_CHAR_HOOK, self.on_key)

    # ------------------------------------------------------------ plumbing

    def tell(self, sentence):
        """Show *sentence* on the status line and say it once."""
        self.status.SetLabel(sentence)
        self.scan.say(sentence)

    def run(self, task, done):
        self.working = True

        def back(result):
            if not self:  # the window closed while the request ran
                return
            self.working = False
            done(result)

        self.scan.worker(task, back)

    def busy(self):
        if self.working:
            self.scan.say(STILL_WORKING)
            return True
        return False

    def failed(self, error):
        if isinstance(error, SecretsWipeIncomplete):
            # Sign-out could not confirm the tokens are gone (#3088): never say
            # "Signed out", and keep Sign out on offer while a token remains.
            self.show_signed_in(self.scan.connect_session().is_signed_in())
            self.tell(error.sentence("Perspective Connect"))
            return
        if isinstance(error, ConnectPlanError):
            sentence = PLAN_SENTENCE
        elif isinstance(error, ConnectError):
            sentence = error.message
        else:
            _log.error("Perspective Connect failed.", exc_info=error)
            sentence = GENERIC_MESSAGE
        if isinstance(error, ConnectSignInError) and not self.scan.connect_session().is_signed_in():
            self.show_signed_in(False)
        self.tell(sentence)

    def selected(self):
        index = self.jobs.GetSelection()
        return self.rows[index] if 0 <= index < len(self.rows) else (None, False)

    def show_signed_in(self, signed_in):
        self.signed_in = signed_in
        self.sign.SetLabel("Sign &out" if signed_in else "&Sign in")
        if not signed_in:
            self.rows = []
            self.jobs.Clear()
            self.instructions.ChangeValue("")
            self.show_workspaces([])
        self.Layout()

    def show_workspaces(self, workspaces):
        """The workspace choice appears only when there is a choice to make."""
        self.workspaces = list(workspaces)
        self.workspace.SetItems([w.name for w in self.workspaces])
        ids = [w.id for w in self.workspaces]
        if self.org_id in ids:
            self.workspace.SetSelection(ids.index(self.org_id))
        several = len(self.workspaces) > 1
        self.workspace_label.Show(several)
        self.workspace.Show(several)
        self.Layout()

    def show_instructions(self):
        job, _claimed = self.selected()
        self.instructions.ChangeValue(
            "" if job is None else (job.instructions.strip() or NO_INSTRUCTIONS)
        )

    def on_key(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE and self.signing_in:
            self.cancel.set()  # the sign-in ends and says so; the window stays
            return
        event.Skip()

    # ------------------------------------------------------------ open, close

    def start(self):
        """Show where things stand as the window opens."""
        session = self.scan.connect_session()
        if not session.client_id:
            self.show_signed_in(False)
            self.tell(NOT_SET_UP_MESSAGE)
            self.sign.SetFocus()
            return
        if not session.is_signed_in():
            self.show_signed_in(False)
            self.tell(NOT_SIGNED_IN)
            self.sign.SetFocus()
            return
        self.show_signed_in(True)
        self.refresh(focus=True)

    def stop(self):
        """The window is closing: end a sign-in or download still running."""
        self.cancel.set()

    # ------------------------------------------------------------ sign in, out

    def sign_in_or_out(self):
        if self.busy():
            return
        session = self.scan.connect_session()
        if self.signed_in:
            self.run(session.sign_out, self.signed_out)
            return
        self.cancel.clear()
        self.signing_in = True
        self.tell(SIGNING_IN)
        opener = self.scan.connect_open_browser
        self.run(lambda: session.sign_in(opener, cancelled=self.cancel.is_set), self.signed_in_done)

    def signed_in_done(self, result):
        self.signing_in = False
        cancelled = self.cancel.is_set()
        self.cancel.clear()
        error = result.exception()
        if error is not None:
            self.failed(error)
            return
        if result.result() is None:
            self.tell(SIGN_IN_CANCELLED if cancelled else SIGN_IN_TIMED_OUT)
            return
        self.show_signed_in(True)
        self.refresh(first=f"{SIGNED_IN} ", focus=True)

    def signed_out(self, result):
        error = result.exception()
        if error is not None:
            self.failed(error)
            return
        self.show_signed_in(False)
        self.tell(SIGNED_OUT)
        self.sign.SetFocus()

    # ------------------------------------------------------------ the list

    def workspace_chosen(self):
        index = self.workspace.GetSelection()
        if not 0 <= index < len(self.workspaces):
            return
        self.org_id = self.workspaces[index].id
        state = self.scan.connect_state()
        state.workspace = self.org_id
        state.save()
        self.refresh()

    def refresh(self, first="", focus=False):
        """Fetch the waiting jobs, and this install's claimed ones, for the workspace."""
        if self.busy():
            return
        if not self.signed_in:
            self.tell(SIGN_IN_FIRST)
            return
        scan = self.scan
        state = scan.connect_state()
        wanted = self.org_id or state.workspace

        def look():
            client = scan.connect_client()
            identity = client.whoami()
            ids = [w.id for w in identity.workspaces]
            org_id = next(
                (i for i in (wanted, identity.organization_id) if i and i in ids),
                ids[0] if ids else "",
            )
            if not org_id:
                return Snapshot(identity.workspaces, "", [], [], [])
            if not client.plan(org_id).usable:
                raise ConnectPlanError(PLAN_SENTENCE, status=402)
            waiting = client.waiting_jobs(org_id)
            device, _name = scan.connect_device()
            claimed, gone = [], []
            for job_id in state.claimed_in(org_id):
                try:
                    job = client.job(org_id, job_id)
                except ConnectNotFoundError:
                    gone.append(job_id)
                    continue
                if job.state == "working" and job.claimed_by_device_id in ("", device):
                    claimed.append(job)
                else:  # finished, failed, canceled or released since: nothing to do
                    gone.append(job_id)
            return Snapshot(identity.workspaces, org_id, waiting, claimed, gone)

        def shown(result):
            error = result.exception()
            if error is not None:
                self.failed(error)
                return
            found = result.result()
            for job_id in found.gone:
                state.forget(job_id)
            self.org_id = found.org_id
            if found.org_id and state.workspace != found.org_id:
                state.workspace = found.org_id
                state.save()
            self.show_workspaces(found.workspaces)
            if not found.org_id:
                self.tell(f"{first}Your Perspective Connect account has no workspace yet.")
                return
            self.rows = [(job, True) for job in found.claimed] + [
                (job, False) for job in found.waiting
            ]
            self.jobs.SetItems([job_row(job, mine) for job, mine in self.rows])
            if self.rows:
                self.jobs.SetSelection(0)
            self.show_instructions()
            name = next((w.name for w in found.workspaces if w.id == found.org_id), "")
            where = f" Workspace: {name}." if len(found.workspaces) > 1 and name else ""
            self.tell(f"{first}{jobs_sentence(found.waiting, found.claimed)}{where}")
            if focus and self.rows:
                self.jobs.SetFocus()

        self.run(look, shown)

    # ------------------------------------------------------------ the job

    def claim(self):
        if self.busy():
            return
        job, claimed = self.selected()
        if job is None:
            self.scan.say(CHOOSE_A_JOB)
            return
        if claimed and self.scan.connect_pages(job.id):
            self.scan.say(ALREADY_IN_SCAN)
            return
        scan, org_id, stop = self.scan, self.org_id, self.cancel
        folder = Path(scan.storage.name) / "connect" / safe_file_name(job.id, fallback="job")
        self.tell(f"Claiming {job.title} and getting its files.")

        def take():
            client = scan.connect_client()
            device, name = scan.connect_device()
            taken = client.claim(org_id, job.id, device, name)
            paths, problem = [], None
            try:
                inputs = taken.inputs
                if not inputs or not all(item.download_url for item in inputs):
                    inputs = client.job(org_id, taken.id).inputs  # with fresh download links
                for number, item in enumerate(inputs, 1):
                    target = folder / f"{number:02d}-{item.safe_name}"
                    paths.append(
                        client.download_input(
                            org_id, taken.id, item, target, cancel_requested=stop.is_set
                        )
                    )
            except ConnectError as error:  # claimed all the same: remembered below
                problem = error
            return taken, paths, problem

        def taken(result):
            error = result.exception()
            if isinstance(error, ConnectAlreadyClaimedError):
                self.refresh(first=f"{CLAIMED_ELSEWHERE} ")
                return
            if error is not None:
                self.failed(error)
                return
            got, paths, problem = result.result()
            scan.connect_state().remember(org_id, got)
            if problem is not None:
                self.tell(
                    f"Claimed {got.title}, but its files did not all download. {problem.message}"
                )
                return
            if not paths:
                self.tell(f"Claimed {got.title}, but it has no files to read.")
                return
            self.after = lambda: scan.add_connect_pages(got.id, paths)
            self.EndModal(wx.ID_OK)

        self.run(take, taken)

    def send(self):
        if self.busy():
            return
        job, claimed = self.selected()
        if job is None:
            self.scan.say(CHOOSE_A_JOB)
            return
        if not claimed:
            self.scan.say(NOT_YOURS_YET)
            return
        self.after = lambda: self.scan.send_connect_text(job.id)
        self.EndModal(wx.ID_OK)

    def fail(self):
        if self.busy():
            return
        job, claimed = self.selected()
        if job is None:
            self.scan.say(CHOOSE_A_JOB)
            return
        with wx.TextEntryDialog(
            self,
            f"Why can {job.title} not be done? {sender_of(job.requester_name)} reads this.",
            "Fail job",
        ) as ask:
            if show_modal_dialog(ask, "Fail job") != wx.ID_OK:
                self.scan.say(NOT_FAILED)
                return
            reason = " ".join(ask.GetValue().split())
        scan, org_id = self.scan, self.org_id

        def give_up():
            client = scan.connect_client()
            device, name = scan.connect_device()
            if not claimed:  # only the device holding a job may fail it
                client.claim(org_id, job.id, device, name)
            client.fail(org_id, job.id, device, reason)

        def given_up(result):
            error = result.exception()
            if isinstance(error, ConnectAlreadyClaimedError):
                self.refresh(first=f"{CLAIMED_ELSEWHERE} ")
                return
            if error is not None:
                self.failed(error)
                return
            for _number, page in scan.connect_pages(job.id):
                page.connect_job = ""
            scan.connect_state().forget(job.id)
            self.refresh(
                first=f"Told {sender_of(job.requester_name)} that {job.title} cannot be done. "
            )

        self.run(give_up, given_up)


__all__ = ["ConnectJobsDialog", "job_row", "jobs_sentence", "when_sent"]
