"""Perspective Connect jobs in QUILL Scan (beta): the switch, the window, claim, send, fail.

Every request goes to a fake session and client: no socket opens. The window's
worker runs inline, so each outcome is said before the call returns.
"""

from concurrent.futures import Future
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps import scan_connect, scan_connect_dialog
from quill.core.connect.errors import (
    CLAIMED_MESSAGE,
    NOT_SET_UP_MESSAGE,
    OFFLINE_MESSAGE,
    ConnectAlreadyClaimedError,
    ConnectOfflineError,
    ConnectPlanError,
)
from quill.core.connect.model import Identity, Job, JobFile, Workspace, WorkspacePlan
from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.document import ScanPage
from quill.io.scanning.options import ScanOptions

wx = pytest.importorskip("wx")

ACME = Workspace(id="org-1", name="Acme")
HOME = Workspace(id="org-2", name="Home")


def job(ident="job-1", title="Chapter 3", files=2, state="waiting", device=""):
    return Job(
        id=ident,
        title=title,
        state=state,
        organization_id="org-1",
        instructions="Read these pages, please.",
        requester_name="Taylor",
        claimed_by_device_id=device,
        inputs=tuple(
            JobFile(id=f"in-{n}", file_name=f"page{n}.png", download_url=f"https://x/{n}")
            for n in range(1, files + 1)
        ),
        created_at="2026-12-09T14:15:00",
    )


class FakeSession:
    def __init__(self, signed_in=True, client_id="QUILL Scan", answer="bundle"):
        self.signed_in, self.client_id, self.answer = signed_in, client_id, answer
        self.opened, self.signed_out = [], False

    def is_signed_in(self):
        return self.signed_in

    def sign_in(self, opener, cancelled=lambda: False):
        opener("https://perspectiveconnect.com/oauth/authorize?x")
        if cancelled() or self.answer is None:
            return None
        if isinstance(self.answer, Exception):
            raise self.answer
        self.signed_in = True
        return self.answer

    def sign_out(self):
        self.signed_in, self.signed_out = False, True


class FakeClient:
    def __init__(self, waiting=(), workspaces=(ACME,), usable=True):
        self.waiting = list(waiting)
        self.workspaces = tuple(workspaces)
        self.usable = usable
        self.jobs = {}
        self.calls = []
        self.claim_error = None
        self.waiting_error = None
        self.uploaded = []

    def whoami(self):
        return Identity("user-1", False, "org-1", self.workspaces)

    def plan(self, org_id):
        self.calls.append(("plan", org_id))
        return WorkspacePlan(True, "paid" if self.usable else "unpaid", self.usable, "")

    def waiting_jobs(self, org_id):
        self.calls.append(("waiting", org_id))
        if self.waiting_error is not None:
            raise self.waiting_error
        return list(self.waiting)

    def job(self, org_id, job_id):
        return self.jobs[job_id]

    def claim(self, org_id, job_id, device_id, device_name=""):
        self.calls.append(("claim", org_id, job_id, device_id, device_name))
        if self.claim_error is not None:
            raise self.claim_error
        found = next(j for j in (*self.waiting, *self.jobs.values()) if j.id == job_id)
        return replace(found, state="working", claimed_by_device_id=device_id)

    def download_input(self, org_id, job_id, item, target, cancel_requested=None, **_kw):
        self.calls.append(("download", item.id, target))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"picture")
        return target

    def upload_result(
        self, job_id, *, file_name, content_type, data=None, path=None, description=""
    ):
        self.uploaded.append((job_id, file_name, content_type, data, description))
        return "att-1"

    def complete(self, org_id, job_id, device_id, attachment_ids, note=""):
        self.calls.append(("complete", org_id, job_id, device_id, list(attachment_ids), note))

    def fail(self, org_id, job_id, device_id, reason):
        self.calls.append(("fail", org_id, job_id, device_id, reason))


class Window(scan_connect.ScanConnect, wx.Frame):
    """The Scan window's Connect half, on a frame with nothing else."""

    def __init__(self, tmp_path, session=None, client=None):
        wx.Frame.__init__(self, None)
        self.options = ScanOptions(beta_features=True)
        self.settings_path = tmp_path / "scanner.json"
        self.storage = SimpleNamespace(name=str(tmp_path / "storage"))
        self.pages, self.current, self.busy, self.closed = [], None, False, False
        self.said, self.added = [], []
        self._connect_session = session or FakeSession()
        self._connect_client = client or FakeClient()
        self.connect_opened = []
        self.connect_open_browser = self.connect_opened.append

    def say(self, message):
        self.said.append(message)

    def worker(self, task, callback):
        future = Future()
        try:
            future.set_result(task())
        except Exception as error:  # noqa: BLE001 - delivered as the real worker does
            future.set_exception(error)
        callback(future)

    def connect_device(self):
        return "device-1", "QUILL Scan on TEST-PC"

    def add_pictures(self, paths, origin="", then=None, read=True, caption=""):
        self.added.append((list(paths), origin))
        for path in paths:
            self.pages.append(ScanPage(Path(path)))
        if then is not None:
            then()
        return True


@pytest.fixture
def window(wx_session_app, tmp_path, monkeypatch):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Window(tmp_path)
    yield made
    made.Destroy()


def open_dialog(window, monkeypatch):
    dialog = scan_connect_dialog.ConnectJobsDialog(window)
    ended = []
    monkeypatch.setattr(dialog, "EndModal", ended.append)
    dialog.ended = ended
    return dialog


# ------------------------------------------------------------------ the switch


@pytest.fixture
def scan_window(quill_data_dir, wx_session_app, tmp_path, monkeypatch):
    """The real Scan menu bar on a window that owns no scanner (as test_scan_menus)."""
    from quill.apps import scan

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.frame = self
            self.pages, self.current, self.busy = [], None, False
            self.said = []
            self.options_path = tmp_path / "options.json"
            self.options = ScanOptions()
            self.editor = wx.TextCtrl(self, style=wx.TE_MULTILINE)
            self.scanners = wx.ListBox(self, choices=["Flatbed"])
            self.context = SimpleNamespace(
                details=None, clear_default=None, focus_status=None, copy_page_text=None, copy=None
            )
            self.tray = SimpleNamespace(view_commands=lambda: [])
            self.build_menu_bar()

        def say(self, message):
            self.said.append(message)

        _announce = say

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Bare()
    yield made
    made.Destroy()


def scan_menu_labels(window):
    bar = window.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("Scan"))
    return [item.GetItemLabel() for item in menu.GetMenuItems() if not item.IsSeparator()]


def test_beta_rows_are_hidden_until_the_switch_is_checked(scan_window):
    labels = scan_menu_labels(scan_window)
    assert not any("Perspective Connect" in label for label in labels)
    assert not scan_window.commands["beta_toggle"].IsChecked()


def test_the_switch_shows_the_rows_keeps_the_choice_and_says_so(scan_window, tmp_path):
    scan_window.ProcessCommand(scan_window.commands["beta_toggle"].GetId())
    assert scan_window.said[-1] == (
        "Beta features are on. Perspective Connect jobs is in the Scan menu."
    )
    assert ScanOptions.load(tmp_path / "options.json").beta_features is True
    labels = scan_menu_labels(scan_window)
    phone = labels.index("From your p&hone")
    assert labels[phone + 1 : phone + 3] == [
        "Perspective Co&nnect jobs (beta)...",
        "Sen&d text to Perspective Connect (beta)...",
    ]
    scan_window.ProcessCommand(scan_window.commands["beta_toggle"].GetId())
    assert scan_window.said[-1] == "Beta features are off."
    assert not any("Perspective Connect" in label for label in scan_menu_labels(scan_window))
    assert ScanOptions.load(tmp_path / "options.json").beta_features is False
    # And back once more: the same rows, in the same place, still bound.
    scan_window.ProcessCommand(scan_window.commands["beta_toggle"].GetId())
    assert scan_menu_labels(scan_window)[phone + 1] == "Perspective Co&nnect jobs (beta)..."


def test_a_shown_beta_row_runs_its_command(scan_window, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    scan_window.ProcessCommand(scan_window.commands["beta_toggle"].GetId())
    scan_window.ProcessCommand(scan_window.commands["connect_jobs"].GetId())
    assert scan_window.said[-1] == scan_connect.SAFE_MODE


def test_the_beta_switch_starts_with_the_saved_choice(tmp_path):
    path = tmp_path / "options.json"
    ScanOptions(beta_features=True).save(path)
    assert ScanOptions.load(path).beta_features is True
    assert ScanOptions().beta_features is False


def test_sentences_name_the_menu_rows_as_labelled():
    from quill.apps import scan_menu_table

    source = Path(scan_menu_table.__file__).read_text(encoding="utf-8")
    assert '"Show b&eta features"' in source
    assert "Show beta features" in scan_connect.BETA_OFF
    assert "Perspective Co&nnect jobs (beta)" in source
    assert "Perspective Connect jobs" in scan_connect.NO_JOB_PAGES


# ------------------------------------------------------------------ refusals


def test_safe_mode_refuses_both_commands(window, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    window.open_connect_jobs()
    window.send_connect_text()
    assert window.said == [scan_connect.SAFE_MODE, scan_connect.SAFE_MODE]


def test_with_beta_features_off_the_commands_say_where_the_switch_is(window):
    window.options = ScanOptions(beta_features=False)
    window.open_connect_jobs()
    assert window.said == [scan_connect.BETA_OFF]


# ------------------------------------------------------------------ the window


def test_not_signed_in_says_so_and_puts_focus_on_sign_in(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == [scan_connect_dialog.NOT_SIGNED_IN]
    assert dialog.sign.GetLabel() == "&Sign in"
    dialog.Destroy()


def test_a_build_without_a_client_id_says_it_is_not_set_up(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False, client_id="")
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == [NOT_SET_UP_MESSAGE]
    dialog.Destroy()


def test_signed_in_lists_the_waiting_jobs_and_says_how_many(window, monkeypatch):
    window._connect_client = FakeClient(waiting=[job(), job("job-2", "Letter", files=1)])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == ["2 jobs are waiting."]
    assert dialog.sign.GetLabel() == "Sign &out"
    assert dialog.jobs.GetStrings() == [
        "Chapter 3, from Taylor, 2 files, sent 9 December at 2:15 PM",
        "Letter, from Taylor, 1 file, sent 9 December at 2:15 PM",
    ]
    assert dialog.instructions.GetValue() == "Read these pages, please."
    assert not dialog.workspace.IsShown()  # one workspace: nothing to choose
    dialog.Destroy()


def test_no_jobs_waiting(window, monkeypatch):
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == ["No jobs are waiting."]
    dialog.Destroy()


def test_several_workspaces_offer_a_choice_that_is_remembered(window, monkeypatch, tmp_path):
    client = window._connect_client = FakeClient(waiting=[job()], workspaces=(ACME, HOME))
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert dialog.workspace.IsShown() and dialog.workspace.GetStrings() == ["Acme", "Home"]
    assert window.said[-1] == "1 job is waiting. Workspace: Acme."
    dialog.workspace.SetSelection(1)
    dialog.workspace_chosen()
    assert client.calls[-1] == ("waiting", "org-2")
    assert scan_connect.ConnectState(tmp_path / "connect.json").workspace == "org-2"
    dialog.Destroy()


def test_a_workspace_without_a_plan_says_so(window, monkeypatch):
    window._connect_client = FakeClient(usable=False)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == [scan_connect.PLAN_SENTENCE]
    dialog.Destroy()


def test_a_402_says_the_plan_sentence_too(window, monkeypatch):
    client = window._connect_client = FakeClient()
    client.waiting_error = ConnectPlanError("server words", status=402)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == [scan_connect.PLAN_SENTENCE]
    dialog.Destroy()


def test_an_offline_refresh_says_the_plain_message(window, monkeypatch):
    client = window._connect_client = FakeClient()
    client.waiting_error = ConnectOfflineError(OFFLINE_MESSAGE)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said == [OFFLINE_MESSAGE]
    assert dialog.status.GetLabel() == OFFLINE_MESSAGE
    dialog.Destroy()


# ------------------------------------------------------------------ sign in, out


def test_sign_in_opens_the_browser_and_then_lists_jobs(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False)
    window._connect_client = FakeClient(waiting=[job()])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.sign_in_or_out()
    assert window.connect_opened == ["https://perspectiveconnect.com/oauth/authorize?x"]
    assert window.said[-2] == scan_connect_dialog.SIGNING_IN
    assert window.said[-1] == "Signed in to Perspective Connect. 1 job is waiting."
    assert dialog.sign.GetLabel() == "Sign &out"
    dialog.Destroy()


def test_escape_while_signing_in_cancels_the_sign_in_not_the_window(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False)
    dialog = open_dialog(window, monkeypatch)
    dialog.signing_in = True
    event = SimpleNamespace(GetKeyCode=lambda: wx.WXK_ESCAPE, Skip=lambda: pytest.fail("closed"))
    dialog.on_key(event)
    assert dialog.cancel.is_set()
    dialog.signed_in_done(done(None))
    assert window.said[-1] == scan_connect_dialog.SIGN_IN_CANCELLED
    assert dialog.ended == []  # the window stays open
    dialog.Destroy()


def test_closing_during_sign_in_cancels_it(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False)
    dialog = open_dialog(window, monkeypatch)
    dialog.stop()
    dialog.sign_in_or_out()  # a sign-in started from a closed window ends at once
    dialog.Destroy()


def test_a_sign_in_that_never_finishes_says_to_try_again(window, monkeypatch):
    window._connect_session = FakeSession(signed_in=False, answer=None)
    dialog = open_dialog(window, monkeypatch)
    dialog.sign_in_or_out()
    assert window.said[-1] == scan_connect_dialog.SIGN_IN_TIMED_OUT
    assert dialog.sign.GetLabel() == "&Sign in"
    dialog.Destroy()


def test_sign_out_forgets_and_says_so(window, monkeypatch):
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.sign_in_or_out()
    assert window._connect_session.signed_out
    assert window.said[-1] == scan_connect_dialog.SIGNED_OUT
    assert dialog.jobs.GetCount() == 0 and dialog.sign.GetLabel() == "&Sign in"
    dialog.Destroy()


class StuckSession(FakeSession):
    """Sign-out whose vault could not confirm the tokens are gone (#3088)."""

    def __init__(self, unreadable=False, still_there=True):
        super().__init__()
        self.unreadable, self.still_there = unreadable, still_there

    def sign_out(self):
        from quill.core.secrets import SecretsWipeIncomplete

        self.signed_in = self.still_there
        remaining = [] if self.unreadable else ["tokens"]
        raise SecretsWipeIncomplete("connect", remaining, 0, index_unreadable=self.unreadable)


def test_a_partial_sign_out_is_never_said_as_signed_out(window, monkeypatch):
    window._connect_session = StuckSession()
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.sign_in_or_out()
    said = window.said[-1]
    assert said != scan_connect_dialog.SIGNED_OUT
    assert said.startswith("Perspective Connect is not fully signed out")
    assert "Sign Out again" in said and "tokens" not in said
    assert dialog.status.GetLabel() == said
    assert dialog.sign.GetLabel() == "Sign &out"  # a retry is one press away
    dialog.Destroy()


def test_an_unconfirmable_sign_out_says_so_and_shows_the_real_state(window, monkeypatch):
    window._connect_session = StuckSession(unreadable=True, still_there=False)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.sign_in_or_out()
    said = window.said[-1]
    assert said.startswith("Perspective Connect could not confirm you are signed out")
    assert dialog.sign.GetLabel() == "&Sign in"
    dialog.Destroy()


def done(value):
    future = Future()
    future.set_result(value)
    return future


# ------------------------------------------------------------------ claim


def test_claim_downloads_into_scans_storage_and_adds_the_pages(window, monkeypatch, tmp_path):
    client = window._connect_client = FakeClient(waiting=[job()])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.claim()
    assert ("claim", "org-1", "job-1", "device-1", "QUILL Scan on TEST-PC") in client.calls
    assert dialog.ended == [wx.ID_OK]
    assert window.said[-1] == "Claiming Chapter 3 and getting its files."
    downloaded = [call[2] for call in client.calls if call[0] == "download"]
    storage = Path(window.storage.name)
    assert [p.name for p in downloaded] == ["01-page1.png", "02-page2.png"]
    assert all(p.is_relative_to(storage) for p in downloaded)
    dialog.after()
    assert window.added == [(downloaded, "from Perspective Connect")]
    assert [p.connect_job for p in window.pages] == ["job-1", "job-1"]
    claimed = scan_connect.ConnectState(tmp_path / "connect.json").claimed
    assert claimed == {"job-1": {"org": "org-1", "title": "Chapter 3", "from": "Taylor"}}
    dialog.Destroy()


def test_pages_wait_while_scan_is_busy(window, monkeypatch):
    later = []
    monkeypatch.setattr(scan_connect.wx, "CallLater", lambda *args: later.append(args))
    window.busy = True
    window.add_connect_pages("job-1", [Path("a.png")])
    assert window.added == [] and later[0][2:] == ("job-1", [Path("a.png")])


def test_a_job_claimed_on_another_device_is_said_and_the_list_refreshed(window, monkeypatch):
    client = window._connect_client = FakeClient(waiting=[job(), job("job-2", "Letter")])
    client.claim_error = ConnectAlreadyClaimedError(CLAIMED_MESSAGE, status=409)
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    client.waiting = client.waiting[1:]
    dialog.claim()
    assert window.said[-1] == "That job was claimed on another device. 1 job is waiting."
    assert dialog.ended == [] and dialog.jobs.GetCount() == 1
    dialog.Destroy()


def test_claim_with_no_job_chosen(window, monkeypatch):
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.claim()
    assert window.said[-1] == scan_connect_dialog.CHOOSE_A_JOB
    dialog.Destroy()


def test_a_claimed_job_comes_first_and_cannot_be_claimed_twice(window, monkeypatch, tmp_path):
    client = window._connect_client = FakeClient(waiting=[job("job-2", "Letter")])
    client.jobs["job-1"] = job(state="working", device="device-1")
    state = window.connect_state()
    state.remember("org-1", job())
    window.pages = [ScanPage(tmp_path / "a.png", connect_job="job-1")]
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said[-1] == "1 job is waiting. You have 1 claimed job to finish."
    assert dialog.jobs.GetString(0).startswith("Claimed by you: Chapter 3")
    dialog.claim()
    assert window.said[-1] == scan_connect_dialog.ALREADY_IN_SCAN
    dialog.Destroy()


def test_a_claimed_job_finished_elsewhere_is_forgotten(window, monkeypatch):
    client = window._connect_client = FakeClient()
    client.jobs["job-1"] = job(state="completed")
    window.connect_state().remember("org-1", job())
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    assert window.said[-1] == "No jobs are waiting."
    assert window.connect_state().claimed == {}
    dialog.Destroy()


# ------------------------------------------------------------------ send back


def read_page(tmp_path, name, text, job_id="job-1", unsure=False):
    lines = (ScanRecognitionLine(text, 20.0 if unsure else 95.0),)
    page = ScanPage(tmp_path / name, original=text, corrected=text, connect_job=job_id)
    page.attempted = True
    page.reading = ScanRecognition("m", "e", text, lines=lines)
    return page


def claimed_window(window, tmp_path):
    window.connect_state().remember("org-1", job())
    window.pages = [
        read_page(tmp_path, "1.png", "First page."),
        ScanPage(tmp_path / "other.png", corrected="Not from the job."),
        read_page(tmp_path, "2.png", "Second page."),
    ]
    return window


def test_send_joins_the_jobs_pages_in_order_uploads_and_completes(window, tmp_path):
    claimed_window(window, tmp_path)
    window.send_connect_text()
    client = window._connect_client
    (job_id, name, kind, data, description) = client.uploaded[0]
    assert (job_id, name, kind) == ("job-1", "Chapter 3.txt", "text/plain")
    assert data.decode("utf-8") == "Page 1\n\nFirst page.\n\nPage 2\n\nSecond page.\n"
    assert description == "The text of 2 pages of Chapter 3, read by QUILL Scan."
    assert client.calls[-1] == (
        "complete",
        "org-1",
        "job-1",
        "device-1",
        ["att-1"],
        "QUILL Scan read 2 pages.",
    )
    assert window.said[-1] == "Sent the text of 2 pages to Taylor. The job is complete."
    assert all(not p.connect_job for p in window.pages)
    assert window.connect_state().claimed == {}


def test_send_from_the_window_closes_it_and_sends_that_job(window, monkeypatch, tmp_path):
    claimed_window(window, tmp_path)
    window._connect_client.jobs["job-1"] = job(state="working", device="device-1")
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.send()
    assert dialog.ended == [wx.ID_OK]
    dialog.after()
    assert window.said[-1] == "Sent the text of 2 pages to Taylor. The job is complete."
    dialog.Destroy()


def test_send_from_the_window_needs_a_claimed_job(window, monkeypatch):
    window._connect_client = FakeClient(waiting=[job()])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.send()
    assert window.said[-1] == scan_connect_dialog.NOT_YOURS_YET and dialog.ended == []
    dialog.Destroy()


def test_unread_pages_or_lines_to_check_ask_first_and_no_sends_nothing(
    window, tmp_path, monkeypatch
):
    claimed_window(window, tmp_path)
    window.pages[0] = read_page(tmp_path, "1.png", "Frist page.", unsure=True)
    window.pages[2] = ScanPage(tmp_path / "2.png", connect_job="job-1")  # never read
    asked = []

    def answer(message, caption, style, parent):
        asked.append(message)
        return wx.NO

    monkeypatch.setattr(scan_connect, "show_message_box", answer)
    window.send_connect_text()
    assert asked == [
        "1 page of this job is not read yet and 1 page has lines to check. Send the text anyway?"
    ]
    assert window.said == [scan_connect.NOTHING_SENT]
    assert window._connect_client.uploaded == []


def test_yes_sends_anyway(window, tmp_path, monkeypatch):
    claimed_window(window, tmp_path)
    window.pages[2] = ScanPage(tmp_path / "2.png", connect_job="job-1")
    monkeypatch.setattr(scan_connect, "show_message_box", lambda *a: wx.YES)
    window.send_connect_text()
    assert window.said[-1] == "Sent the text of 2 pages to Taylor. The job is complete."


def test_send_with_no_job_pages_says_how_to_get_one(window):
    window.send_connect_text()
    assert window.said == [scan_connect.NO_JOB_PAGES]


def test_send_for_a_job_scan_no_longer_knows(window, tmp_path):
    window.pages = [read_page(tmp_path, "1.png", "Text.")]
    window.send_connect_text()
    assert window.said == [scan_connect.FORGOTTEN]


def test_a_failed_upload_says_why_and_keeps_the_job(window, tmp_path):
    claimed_window(window, tmp_path)

    def offline(*_a, **_k):
        raise ConnectOfflineError(OFFLINE_MESSAGE)

    window._connect_client.upload_result = offline
    window.send_connect_text()
    assert window.said[-1] == OFFLINE_MESSAGE
    assert window.pages[0].connect_job == "job-1"
    assert "job-1" in window.connect_state().claimed


def test_pages_from_two_jobs_ask_which_and_cancel_sends_nothing(window, tmp_path, monkeypatch):
    claimed_window(window, tmp_path)
    window.connect_state().remember("org-1", job("job-2", "Letter"))
    window.pages.append(read_page(tmp_path, "3.png", "A letter.", job_id="job-2"))
    monkeypatch.setattr(scan_connect.ScanConnect, "choose_connect_job", lambda self, jobs: None)
    window.send_connect_text()
    assert window.said == [scan_connect.NOTHING_SENT]
    monkeypatch.setattr(scan_connect.ScanConnect, "choose_connect_job", lambda self, jobs: jobs[1])
    window.send_connect_text()
    assert window.said[-1] == "Sent the text of 1 page to Taylor. The job is complete."


# ------------------------------------------------------------------ fail


class Entry:
    """wx.TextEntryDialog's stand-in: answers *code* with *value*."""

    def __init__(self, code, value):
        self.code, self.value = code, value

    def __call__(self, *_args, **_kwargs):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def GetValue(self):  # noqa: N802 - wx API shape
        return self.value


def test_fail_with_a_reason_claims_then_fails_and_says_so(window, monkeypatch):
    client = window._connect_client = FakeClient(waiting=[job()])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    entry = Entry(wx.ID_OK, "  The pictures   are blank. ")
    monkeypatch.setattr(scan_connect_dialog.wx, "TextEntryDialog", entry)
    monkeypatch.setattr(scan_connect_dialog, "show_modal_dialog", lambda d, _t: d.code)
    client.jobs["job-1"], client.waiting = job(), []
    dialog.fail()
    acts = [call for call in client.calls if call[0] in ("claim", "fail")]
    assert [call[0] for call in acts] == ["claim", "fail"]
    assert acts[1] == ("fail", "org-1", "job-1", "device-1", "The pictures are blank.")
    assert window.said[-1] == "Told Taylor that Chapter 3 cannot be done. No jobs are waiting."
    dialog.Destroy()


def test_cancelling_fail_sends_nothing(window, monkeypatch):
    client = window._connect_client = FakeClient(waiting=[job()])
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    monkeypatch.setattr(scan_connect_dialog.wx, "TextEntryDialog", Entry(wx.ID_CANCEL, "x"))
    monkeypatch.setattr(scan_connect_dialog, "show_modal_dialog", lambda d, _t: d.code)
    dialog.fail()
    assert window.said[-1] == scan_connect_dialog.NOT_FAILED
    assert not [c for c in client.calls if c[0] in ("claim", "fail")]
    dialog.Destroy()


def test_the_open_command_shows_the_window_and_runs_what_it_left(window, monkeypatch):
    shown = []

    def show(dialog, title):
        shown.append(title)
        dialog.after = lambda: window.said.append("after ran")
        return wx.ID_OK

    monkeypatch.setattr(scan_connect, "show_modal_dialog", show)
    window.open_connect_jobs()
    assert shown == ["Perspective Connect jobs"]
    assert window.said[-1] == "after ran"


# ------------------------------------------------------------------ pieces


def test_a_pages_job_survives_a_saved_session(tmp_path):
    from PIL import Image

    from quill.io.scanning import session

    image = tmp_path / "page.png"
    Image.new("RGB", (8, 8), "white").save(image)
    saved = tmp_path / "doc.qscan"
    session.write_session(saved, [ScanPage(image, connect_job="job-1")], 0)
    (tmp_path / "out").mkdir()
    loaded, _current = session.read_session(saved, tmp_path / "out")
    assert loaded[0].connect_job == "job-1"


def test_numbered_text():
    from quill.io.scanning.text_export import numbered_text

    assert numbered_text(("One.\n", " Two.")) == "Page 1\n\nOne.\n\nPage 2\n\nTwo.\n"
    assert numbered_text(()) == ""


def test_when_sent_and_rows():
    assert scan_connect_dialog.when_sent("2026-12-09T09:05:00") == "9 December at 9:05 AM"
    assert scan_connect_dialog.when_sent("not a time") == ""
    unnamed = Job(id="j", title="Scan", state="waiting")
    assert scan_connect_dialog.job_row(unnamed, False) == "Scan, from the sender, 0 files"


def test_state_survives_a_bad_file(tmp_path):
    path = tmp_path / "connect.json"
    path.write_text("not json", encoding="utf-8")
    state = scan_connect.ConnectState(path)
    assert state.workspace == "" and state.claimed == {}


def test_failing_a_claimed_job_does_not_claim_again_and_frees_its_pages(
    window, monkeypatch, tmp_path
):
    client = window._connect_client = FakeClient()
    client.jobs["job-1"] = job(state="working", device="device-1")
    window.connect_state().remember("org-1", job())
    window.pages = [ScanPage(tmp_path / "a.png", connect_job="job-1")]
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    monkeypatch.setattr(scan_connect_dialog.wx, "TextEntryDialog", Entry(wx.ID_OK, "Blank."))
    monkeypatch.setattr(scan_connect_dialog, "show_modal_dialog", lambda d, _t: d.code)
    client.jobs["job-1"] = job(state="failed")
    dialog.fail()
    assert [c[0] for c in client.calls if c[0] in ("claim", "fail")] == ["fail"]
    assert window.pages[0].connect_job == ""
    assert window.connect_state().claimed == {}
    dialog.Destroy()


def test_a_download_that_fails_keeps_the_claim_and_says_why(window, monkeypatch, tmp_path):
    client = window._connect_client = FakeClient(waiting=[job()])

    def offline(*_a, **_k):
        raise ConnectOfflineError(OFFLINE_MESSAGE)

    client.download_input = offline
    dialog = open_dialog(window, monkeypatch)
    dialog.start()
    dialog.claim()
    assert window.said[-1] == (
        f"Claimed Chapter 3, but its files did not all download. {OFFLINE_MESSAGE}"
    )
    assert dialog.ended == [] and "job-1" in window.connect_state().claimed
    dialog.Destroy()
