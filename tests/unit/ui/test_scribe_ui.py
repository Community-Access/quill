"""Scribe for Documents' shared UI and QUILL's entry points, behaviourally.

Consent (nothing is queued without Send and Convert), Safe Mode and a build
with no client ID (nothing is queued, the reason is said), what the holding
app says and what a non-holding app keeps silent, the convert dialog's parts,
the Conversions on This Computer window updating rows in place, and every QUILL entry
point reaching the shared controller with the right formats.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core import scribe
from quill.core.scribe import queue as q
from quill.core.scribe.model import ScribeSettings
from tests.unit.core.scribe.fake_scribe import BASE, FakeScribe, StaticTokens

pytestmark = pytest.mark.usefixtures("wx_session_app")


class Host:
    app_name = "QUILL"

    def __init__(self) -> None:
        self.said: list[str] = []
        self.opened: list[tuple[str, Path]] = []
        self.front = True

    def scribe_parent(self) -> Any:
        return None

    def scribe_announce(self, text: str) -> None:
        self.said.append(text)

    def scribe_in_front(self) -> bool:
        return self.front

    def scribe_has_sound(self, _event: str) -> bool:
        """No sounds here, whatever another test left in the sound manager: a
        "Play a sound" moment is then spoken (the family rule), so these tests
        hear the result sentences. test_scribe_feedback_routing.py has sounds."""
        return False

    def scribe_open_result(self, job: q.Job, format_id: str, path: Path) -> str:
        self.opened.append((format_id, path))
        return "Word is open in QUILL"


@pytest.fixture
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(scribe, "CLIENT_ID", "test-client")
    return tmp_path


@pytest.fixture
def controller(isolated: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    from quill.ui.scribe_controller import ScribeController

    server = FakeScribe()
    made = ScribeController(Host())
    made._queue = q.FamilyQueue(isolated / "data" / "scribe")

    class Session:
        base_url = BASE

        def is_signed_in(self) -> bool:
            return True

        def access_token(self) -> str:
            return server.access_token

        def force_refresh(self) -> str:
            return server.access_token

    made._session = Session()
    from quill.core.scribe.client import ScribeClient

    monkeypatch.setattr(
        made,
        "client",
        lambda: ScribeClient(StaticTokens(server), base_url=BASE, transport=server.transport),
    )
    monkeypatch.setattr(made, "ensure_service", lambda: None)
    made.server = server
    return made


class Choice:
    formats = ["docx", "brf"]
    settings = ScribeSettings()
    save_as_defaults = False
    password = ""


def _fake_dialog(monkeypatch: pytest.MonkeyPatch, answer: int) -> list[dict]:
    import wx

    import quill.ui.dialog_contract as contract
    import quill.ui.scribe_convert_dialog as convert

    made: list[dict] = []

    class Dialog:
        def __init__(self, *_a: Any, **kw: Any) -> None:
            made.append(kw)

        def result(self) -> Choice:
            return Choice()

        def Destroy(self) -> None:  # noqa: N802 - wx API
            pass

    monkeypatch.setattr(convert, "ScribeConvertDialog", Dialog)
    monkeypatch.setattr(contract, "show_modal_dialog", lambda *_a, **_k: answer)
    assert wx.ID_OK != wx.ID_CANCEL
    return made


def _source(tmp_path: Path, name: str = "Notes.pdf") -> Path:
    path = tmp_path / name
    path.write_bytes(b"%PDF-1.4 fake")
    return path


# ------------------------------------------------------------------ consent


def test_nothing_is_queued_without_send_and_convert(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    shown = _fake_dialog(monkeypatch, wx.ID_CANCEL)
    assert controller.convert_files([_source(isolated)]) == []
    assert shown and controller.queue.jobs() == []
    assert controller.server.requests == []  # and nothing went to Scribe


def test_send_and_convert_queues_one_job_per_file(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    _fake_dialog(monkeypatch, wx.ID_OK)
    jobs = controller.convert_files([_source(isolated), _source(isolated, "b.pdf")])
    queued = controller.queue.jobs()
    assert [j.state for j in queued] == [q.QUEUED, q.QUEUED]  # one after another, unasked
    assert queued[0].batch and queued[0].batch == queued[1].batch
    assert jobs[0].formats == ["docx", "brf"]
    assert controller.options().last_formats == ["docx", "brf"]
    assert controller.options().first_upload_done


def test_safe_mode_says_so_and_shows_nothing(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    shown = _fake_dialog(monkeypatch, wx.ID_OK)
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    assert controller.convert_files([_source(isolated)]) == []
    assert not shown and controller.queue.jobs() == []
    assert "disabled in Safe Mode" in controller.host.said[-1]


def test_a_build_without_a_client_id_says_it_is_not_available(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    shown = _fake_dialog(monkeypatch, wx.ID_OK)
    monkeypatch.setattr(scribe, "CLIENT_ID", "")
    monkeypatch.delenv("QUILL_SCRIBE_CLIENT_ID", raising=False)
    controller.my_documents()
    controller.open_conversions()
    assert not shown
    assert all("not available in this build of QUILL yet" in s for s in controller.host.said)


# ------------------------------------------------------------- who speaks


def _job(**kw: Any) -> q.Job:
    kw.setdefault("file_name", "Notes.pdf")
    return q.Job(formats=["docx"], **kw)


def speak_everything(controller: Any) -> None:
    """Words for every moment, everywhere: for the tests about what is said.
    By default nothing is spoken (test_scribe_feedback.py)."""
    from quill.core.scribe.feedback import EVERYWHERE, FeedbackChoices

    options = controller.options()
    options.feedback = FeedbackChoices(
        started="speech",
        stage="speech",
        finished="speech",
        failed="speech",
        set_finished="speech",
        stage_scope=EVERYWHERE,
    )
    controller.save_options(options)


def test_only_the_holding_app_speaks(controller: Any) -> None:
    speak_everything(controller)
    controller._service = type("S", (), {"holding": False})()
    controller._on_event("started", _job())
    assert controller.host.said == []
    controller._service.holding = True
    controller._on_event("started", _job())
    assert controller.host.said == ["Scribe for Documents: sending Notes.pdf, for Word."]


def test_each_stage_is_said_once_and_errors_name_scribe(controller: Any) -> None:
    speak_everything(controller)
    controller._service = type("S", (), {"holding": True})()
    job = _job(state=q.CONVERTING, format="docx", stage="add_image_descriptions")
    controller._on_event("changed", job)
    controller._on_event("changed", job)
    assert controller.host.said == ["Notes.pdf, adding image descriptions."]
    failed = _job(state=q.FAILED, message="The file is damaged.", error_code="QUILL-SCRIBE-FAILED")
    controller._on_event("error", failed)
    assert controller.host.said[-1] == (
        "Scribe for Documents could not convert Notes.pdf: The file is damaged."
    )
    assert "QUILL-SCRIBE" not in controller.host.said[-1]


def test_a_finished_job_is_one_sentence_and_opens_in_the_app_that_asked(
    controller: Any, isolated: Path
) -> None:
    controller._service = type("S", (), {"holding": True})()
    made = isolated / "Notes.docx"
    made.write_text("x")
    job = _job(state=q.DONE, outputs={"docx": str(made)}, folder=str(isolated))
    controller._on_event("done", job)
    assert controller.host.opened == [("docx", made)]
    assert len(controller.host.said) == 1
    assert controller.host.said[0].startswith("Scribe for Documents made Notes.docx in ")
    assert controller.host.said[0].endswith("Word is open in QUILL.")


def test_a_result_for_another_app_is_offered_not_opened(controller: Any, isolated: Path) -> None:
    controller._service = type("S", (), {"holding": True})()
    made = isolated / "Notes.docx"
    made.write_text("x")
    controller._on_event("done", _job(app="QUILL Lite", outputs={"docx": str(made)}))
    assert controller.host.opened == []
    assert controller.host.said[0].endswith("Open it from the Conversions on This Computer window.")


def test_a_job_that_needs_the_person_says_so_once(controller: Any) -> None:
    controller._service = type("S", (), {"holding": True})()
    job = _job(state=q.NEEDS_PASSWORD)
    controller._on_event("needs_you", job)
    controller._on_event("needs_you", job)
    assert controller.host.said == [
        "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it."
    ]


def test_cancel_waiting_says_what_it_means(controller: Any) -> None:
    (job,) = controller.queue.add([_job()])
    controller.cancel_waiting(job.id)
    assert controller.queue.get(job.id).state == q.STOPPED
    assert "Scribe will still finish it and may use pages" in controller.host.said[-1]


# ------------------------------------------------------------- sign out


def _inline_background(controller: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    def run(work: Any, done: Any, failed: Any = None) -> None:
        try:
            result = work()
        except Exception as error:  # noqa: BLE001 - routed like the task pool does
            (failed or controller._failed)(error)
            return
        done(result)

    monkeypatch.setattr(controller, "_background", run)


@pytest.mark.parametrize("unreadable", [False, True])
def test_a_sign_out_the_vault_cannot_confirm_is_never_said_as_signed_out(
    controller: Any, monkeypatch: pytest.MonkeyPatch, unreadable: bool
) -> None:
    from quill.core.secrets import SecretsWipeIncomplete

    def sign_out() -> None:
        remaining = [] if unreadable else ["tokens"]
        raise SecretsWipeIncomplete("scribe", remaining, 0, index_unreadable=unreadable)

    monkeypatch.setattr(controller._session, "sign_out", sign_out, raising=False)
    _inline_background(controller, monkeypatch)
    refreshed: list[bool] = []

    controller.sign_out(done=lambda: refreshed.append(True))

    said = controller.host.said[-1]
    assert not said.startswith("Signed out")
    assert said.startswith(scribe.PRODUCT_NAME)
    assert ("could not confirm" if unreadable else "Sign Out again") in said
    assert "tokens" not in said  # no secret name, and never a value
    assert refreshed == [True]  # the Options window re-reads where things stand


def test_a_sign_out_that_finishes_is_still_said_once(
    controller: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(controller._session, "sign_out", lambda: None, raising=False)
    _inline_background(controller, monkeypatch)
    controller.sign_out()
    assert controller.host.said == [f"Signed out of {scribe.PRODUCT_NAME}."]


# ------------------------------------------------------------- the dialog


def test_the_convert_dialog_opens_on_what_will_be_sent(controller: Any, isolated: Path) -> None:
    import wx

    from quill.ui.scribe_convert_dialog import ScribeConvertDialog

    dialog = ScribeConvertDialog(
        None,
        controller,
        paths=[_source(isolated, "tax return.pdf")],
        formats=["docx"],
        options=controller.options(),
    )
    try:
        assert wx.Window.FindFocus() in (dialog.consent, None)
        text = dialog.consent.GetValue()
        assert "will be sent to Scribe for Documents (Pneuma Solutions) and converted in" in text
        assert "Caution:" in text and "Before your first upload:" in text
        assert dialog.send.GetLabel() == "Send and Convert"
        assert not dialog.groups.boxes["braille"].GetStaticBox().IsShown()
        dialog.format_boxes["brf"].SetValue(True)
        dialog._formats_changed()
        assert dialog.groups.boxes["braille"].GetStaticBox().IsShown()
        assert "Braille" in dialog.summary.GetValue()
        assert dialog.result().formats == ["docx", "brf"]
    finally:
        dialog.Destroy()


def test_an_encrypted_pdf_asks_for_its_password_at_send(controller: Any, isolated: Path) -> None:
    from quill.ui.scribe_convert_dialog import ScribeConvertDialog

    locked = isolated / "Locked.pdf"
    locked.write_bytes(b"%PDF-1.4\ntrailer << /Encrypt 5 0 R >>")
    dialog = ScribeConvertDialog(
        None, controller, paths=[locked], formats=["docx"], options=controller.options()
    )
    try:
        assert not dialog.password.IsShown()
        dialog._on_send(None)
        assert dialog.password.IsShown() and dialog.IsModal() is False
        dialog.password.SetValue("open sesame")
        dialog.show_password.SetValue(True)
        dialog._swap_password()
        assert dialog.password_plain.GetValue() == "open sesame"
        assert dialog.result().password == "open sesame"
    finally:
        dialog.Destroy()


# ------------------------------------------------------- conversions window


def test_rows_update_in_place_and_keep_focus(controller: Any) -> None:
    from quill.ui.scribe_conversions_window import ScribeConversionsWindow

    a, b = controller.queue.add([_job(), _job(file_name="b.pdf")])
    window = ScribeConversionsWindow(None, controller)
    try:
        assert len(window._items) == 2
        window.tree.SelectItem(window._items[f"job:{b.id}"])
        controller.queue.update(a.id, state=q.CONVERTING, stage="convert", format="docx")
        window.refresh()
        assert window.tree.GetItemText(window._items[f"job:{a.id}"]).endswith("Converting: Word")
        assert window._key_of(window.tree.GetSelection()) == f"job:{b.id}"
        window.run("remove")
        assert len(window._items) == 1 and controller.queue.get(b.id) is None
    finally:
        window.Destroy()


def _count_queue_reads(controller: Any, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every read of the queue file, by the thread that made it."""
    import threading

    reads: list[str] = []
    real = controller.queue._read

    def read() -> dict[str, Any]:
        reads.append(threading.current_thread().name)
        return real()

    monkeypatch.setattr(controller.queue, "_read", read)
    return reads


def test_the_periodic_refresh_reads_the_queue_off_the_ui_thread_once_at_a_time(
    controller: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#4709 row 6: the two-second tick used to read the queue file on the UI
    thread. It now reads on the task pool, never two reads at once, and a read
    begun before a newer one on the UI thread cannot put older rows back."""
    import threading

    from quill.ui.scribe_conversions_window import ScribeConversionsWindow

    a, b = controller.queue.add([_job(), _job(file_name="b.pdf")])
    window = ScribeConversionsWindow(None, controller)
    submitted: list[tuple[Any, Any, Any]] = []

    def background(work: Any, done: Any, failed: Any = None) -> None:
        submitted.append((work, done, failed))

    monkeypatch.setattr(controller, "_background", background)
    reads = _count_queue_reads(controller, monkeypatch)
    try:
        window.tree.SelectItem(window._items[f"job:{b.id}"])
        controller.queue.update(a.id, state=q.CONVERTING, stage="convert", format="docx")
        reads.clear()
        window._timer.Notify()  # what the two-second timer does
        window._timer.Notify()
        assert reads == [] and len(submitted) == 1  # nothing on the UI thread, one read
        work, done, _failed = submitted[0]
        result: list[Any] = []
        worker = threading.Thread(target=lambda: result.append(work()), name="pool")
        worker.start()
        worker.join()
        assert reads == ["pool"]
        done(result[0])
        assert window.tree.GetItemText(window._items[f"job:{a.id}"]).endswith("Converting: Word")
        assert window._key_of(window.tree.GetSelection()) == f"job:{b.id}"  # selection kept
        # The next tick may read again; a UI-thread refresh in between wins.
        window._tick()
        stale = controller.queue.snapshot()
        controller.queue.remove(a.id)
        window.refresh()
        submitted[-1][1](stale)
        assert f"job:{a.id}" not in window._items
        # A failed read does not wedge the refresh.
        window._tick()
        submitted[-1][2](OSError("busy"))
        window._tick()
        assert len(submitted) == 4
    finally:
        window.Destroy()


def test_moving_between_rows_does_not_read_the_queue_file(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.scribe_conversions_window import ScribeConversionsWindow

    made, jobs = _named_set(controller, isolated, q.DONE, q.FAILED)
    window = ScribeConversionsWindow(None, controller)
    reads = _count_queue_reads(controller, monkeypatch)
    try:
        window.tree.SelectItem(window._items[f"job:{jobs[1].id}"])
        assert "d1.pdf" in window.details.GetValue()
        window.tree.SelectItem(window._items[f"set:{made.id}"])
        assert "Folder:" in window.details.GetValue()
        assert window.buttons["retry"]._quill_can_act is True  # one member failed
        assert reads == []
    finally:
        window.Destroy()


# ------------------------------------------------------ QUILL's entry points


class Frame:
    """Just enough of MainFrame for the Scribe mixin's entry points."""

    def __init__(self, path: Path) -> None:
        self.calls: list[tuple] = []
        self.document = type("D", (), {"path": path, "modified": False, "text": "Hello"})()
        self.said: list[str] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)


@pytest.fixture
def frame(isolated: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    from quill.ui.main_frame_scribe import ScribeMixin

    class Mixed(Frame, ScribeMixin):
        pass

    made = Mixed(_source(isolated, "Report.docx"))

    class Recorder:
        #: What convert_files answers: [] is Cancel in the Convert dialog.
        queued: list = []

        def check_available(self) -> bool:
            return True

        def convert_files(self, paths: list, **kw: Any) -> list:
            made.calls.append(("convert_files", [p.name for p in paths], kw))
            made.sent = list(paths)
            return list(self.queued)

        def _background(self, work: Any, done: Any, failed: Any = None) -> None:
            """The task pool: *work* on another thread, *done* back here."""
            import threading

            result: list[Any] = []
            errors: list[BaseException] = []

            def run() -> None:
                try:
                    result.append(work())
                except Exception as error:  # noqa: BLE001
                    errors.append(error)

            worker = threading.Thread(target=run, name="scribe-pool")
            worker.start()
            worker.join()
            made.calls.append(("_background",))
            if errors:
                failed(errors[0])
            else:
                done(result[0])

        def __getattr__(self, name: str) -> Any:
            return lambda *a, **k: made.calls.append((name, a, k))

    monkeypatch.setattr(made, "_scribe", lambda: Recorder())
    return made


def test_export_with_scribe_sends_the_saved_document(frame: Any) -> None:
    frame.scribe_export()
    assert frame.calls == [
        (
            "convert_files",
            ["Report.docx"],
            {"app_formats": ["pdf"], "open_as": "", "title": "Report"},
        )
    ]


def test_translate_with_scribe_asks_for_braille(frame: Any) -> None:
    frame.scribe_braille()
    assert frame.calls[0][2]["app_formats"] == ["brf"]
    assert frame.calls[0][2]["open_as"] == "braille"


def test_import_with_scribe_opens_as_a_new_tab(frame: Any, isolated: Path) -> None:
    frame.scribe_import_file(_source(isolated))
    assert frame.calls == [
        ("convert_files", ["Notes.pdf"], {"app_formats": ["docx"], "open_as": "import"})
    ]


def test_a_markdown_document_goes_as_text_when_pandoc_is_missing(
    frame: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.external_tools as tools

    monkeypatch.setattr(
        tools, "get_external_tool_status", lambda _n: type("S", (), {"installed": False})()
    )
    frame.document.path = isolated / "notes.md"
    frame.document.path.write_text("# Hi")
    frame.scribe_convert_this()
    assert frame.calls[1][1] == ["notes.txt"]


def test_exporting_a_markdown_document_runs_pandoc_off_the_ui_thread_and_leaves_no_copy(
    frame: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#4709 row 7: Pandoc ran on the UI thread, and the copy it made stayed in
    the temporary folder for good. It now runs on the task pool, and the copy
    goes at once on Cancel (the runner removes it after the upload otherwise)."""
    import threading

    import quill.core.external_tools as tools
    import quill.io.pandoc as pandoc

    temp = isolated / "temp"
    temp.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(temp))
    monkeypatch.setattr(
        tools, "get_external_tool_status", lambda _n: type("S", (), {"installed": True})()
    )
    ran_on: list[str] = []

    def fake_pandoc(source: Path, target: Path, **_kw: Any) -> None:
        ran_on.append(threading.current_thread().name)
        target.write_bytes(b"PK fake docx")

    monkeypatch.setattr(pandoc, "convert_file_with_pandoc", fake_pandoc)
    frame.document.path = isolated / "notes.md"
    frame.document.path.write_text("# Hi")
    frame.scribe_export()
    assert ran_on == ["scribe-pool"]
    assert frame.calls[0] == ("_background",)
    assert frame.calls[1] == (
        "convert_files",
        ["notes.docx"],
        {"app_formats": ["pdf"], "open_as": "", "title": "notes"},
    )
    assert not frame.sent[0].exists() and list(temp.iterdir()) == []  # cancelled: gone

    # Queued, the copy stays for the upload; removing the job removes it.
    type(frame._scribe()).queued = [q.Job()]
    frame.scribe_export()
    assert frame.sent[0].exists()
    from quill.ui.scribe_job_commands import ScribeJobCommands

    owner = type("C", (ScribeJobCommands,), {})()
    owner.queue = q.FamilyQueue(isolated / "q")
    (job,) = owner.queue.add([q.Job(source_path=str(frame.sent[0]))])
    owner.remove(job.id)
    assert list(temp.iterdir()) == [] and frame.document.path.exists()


def test_the_commands_go_to_the_shared_controller(frame: Any) -> None:
    for command in (
        frame.scribe_my_documents,
        frame.scribe_conversions,
        frame.scribe_status,
        frame.scribe_repeat,
        frame.scribe_account,
        frame.scribe_options,
    ):
        command()
    assert [c[0] for c in frame.calls] == [
        "my_documents",
        "open_conversions",
        "status",
        "repeat_last",
        "open_account_in_browser",
        "show_options",
    ]


def test_the_scanned_offer_falls_back_when_scribe_is_not_available(
    isolated: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.main_frame_scribe import ScribeMixin

    class Mixed(Frame, ScribeMixin):
        pass

    made = Mixed(_source(isolated))
    monkeypatch.setattr(scribe, "CLIENT_ID", "")
    monkeypatch.delenv("QUILL_SCRIBE_CLIENT_ID", raising=False)
    made.frame = None
    made.settings = object()
    assert made._scribe_scanned_choice(isolated / "Scan.pdf", 4) is None


def test_the_rows_land_in_their_menus(isolated: Path) -> None:
    import wx

    from quill.ui.main_frame_scribe import ROWS, ScribeMixin

    class Commands:
        def __init__(self) -> None:
            self.ids: list[str] = []

        def try_register(self, command_id: str, *_a: Any) -> bool:
            self.ids.append(command_id)
            return True

    class Mixed(Frame, ScribeMixin):
        pass

    made = Mixed(_source(isolated))
    made.frame = wx.Frame(None)
    made.commands = Commands()
    made._menu_label = lambda title, _cid: title
    bar = wx.MenuBar()
    file_menu, tools, window = wx.Menu(), wx.Menu(), wx.Menu()
    file_menu.AppendSubMenu(wx.Menu(), "&Import")
    file_menu.AppendSubMenu(wx.Menu(), "&Export")
    file_menu.AppendSeparator()
    file_menu.Append(wx.ID_EXIT, "E&xit")
    tools.AppendSubMenu(wx.Menu(), "&Braille")
    window.Append(wx.ID_ANY, "&Next Document")
    window.AppendSeparator()
    for menu, title in ((file_menu, "&File"), (tools, "&Tools"), (window, "&Window")):
        bar.Append(menu, title)
    try:
        made._place_scribe_rows(bar)
        assert made.commands.ids == [row[0] for row in ROWS]
        labels = [i.GetItemLabelText() for i in file_menu.GetMenuItems()]
        assert labels[-1] == "Exit" and "Documents in My Scribe Account..." in labels
        assert [i.GetItemLabelText() for i in window.GetMenuItems()][
            1
        ] == "Conversions on This Computer"
        submenu = tools.GetMenuItems()[-1]
        assert submenu.GetItemLabelText() == "Scribe for Documents"
        # The twelve commands and Replace with Finished Document (File has no letter left).
        assert submenu.GetSubMenu().GetMenuItemCount() == 13
    finally:
        made.frame.Destroy()


# ----------------------------------------------------- named sets (2026-11-28)


def _named_set(controller: Any, isolated: Path, *states: str) -> tuple[Any, list[q.Job]]:
    from quill.core.scribe import sets

    jobs = [_job(file_name=f"d{n}.pdf", state=state) for n, state in enumerate(states)]
    folder = isolated / "Board packet"
    folder.mkdir()
    made = sets.start_set("Board packet", folder, jobs, app="QUILL", now=controller.queue.now())
    controller.queue.add(jobs, batch_set=made)
    return made, jobs


def test_a_named_set_is_one_row_with_its_documents_under_it(
    controller: Any, isolated: Path
) -> None:
    from quill.ui.scribe_conversions_window import ScribeConversionsWindow

    made, jobs = _named_set(controller, isolated, q.DONE, q.FAILED)
    window = ScribeConversionsWindow(None, controller)
    try:
        top = window.tree.GetChildrenCount(window._root, recursively=False)
        assert top == 1
        row = window._items[f"set:{made.id}"]
        assert window.tree.GetChildrenCount(row, recursively=False) == 2
        assert window.tree.GetItemText(row).startswith("Board packet")
        window.tree.SelectItem(row)
        assert window.selected()[0] == "set"
        assert "Folder:" in window.details.GetValue()
        assert "Enter opens Set Details" in window.details.GetValue()
    finally:
        window.Destroy()


def test_enter_on_a_set_opens_set_details_and_on_a_document_the_result(
    controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.ui.scribe_conversions_window import ScribeConversionsWindow

    made, jobs = _named_set(controller, isolated, q.DONE, q.DONE)
    window = ScribeConversionsWindow(None, controller)
    opened: list[str] = []
    wx_call_after()
    monkeypatch.setattr(controller, "open_set_details", lambda set_id, _p: opened.append(set_id))
    try:
        window.tree.SelectItem(window._items[f"set:{made.id}"])
        window.activate()
        assert opened == [made.id]
    finally:
        window.Destroy()


def test_retry_failed_and_stop_waiting_act_on_the_whole_set(
    controller: Any, isolated: Path
) -> None:
    made, jobs = _named_set(controller, isolated, q.DONE, q.FAILED, q.FAILED, q.UPLOADING)
    assert controller.retry_failed(made.id) == 2
    assert controller.stop_waiting_set(made.id) >= 1
    log = made.log().read()
    assert "again" in log.lower() or "retry" in log.lower()
    assert "stopped" in log.lower()
    assert controller.retry_failed("nothing-here") == 0


def test_remove_set_takes_it_and_its_documents_off_the_list(
    controller: Any, isolated: Path
) -> None:
    made, jobs = _named_set(controller, isolated, q.DONE, q.DONE)
    controller.remove_set(made.id)
    assert controller.queue.get_set(made.id) is None
    assert controller.queue.jobs() == []
    assert (isolated / "Board packet").is_dir()  # its folder and log stay


def test_a_set_is_told_once_when_all_of_it_is_done(controller: Any, isolated: Path) -> None:
    speak_everything(controller)
    controller._service = type("S", (), {"holding": True})()
    made, jobs = _named_set(controller, isolated, q.DONE, q.FAILED)
    host = controller.host
    host.said.clear()
    controller._on_event("done", jobs[0])
    controller._on_event("error", jobs[1])
    assert host.said == []  # documents of a set are not told one by one
    controller._on_event("set_done", q.Job(id=made.id, batch=made.id))
    assert any("Board packet" in text for text in host.said)


def test_set_details_shows_the_log_and_closes_with_the_buttons_in_order(
    controller: Any, isolated: Path
) -> None:
    from quill.ui.scribe_set_details import ScribeSetDetailsDialog

    made, jobs = _named_set(controller, isolated, q.DONE, q.FAILED)
    dialog = ScribeSetDetailsDialog(None, controller, made)
    try:
        assert "Board packet" in dialog.log.GetValue()
        assert dialog.log.IsEditable() is False
        assert dialog.GetTitle() == "Set Details: Board packet"
        dialog.on_retry()
        assert dialog.log.GetValue()
        made.log().path.unlink() if hasattr(made.log(), "path") else None
        dialog.reload()  # a log that cannot be read says so instead of failing
    finally:
        dialog.Destroy()


def test_several_files_ask_for_a_set_name_and_one_file_does_not(
    controller: Any, isolated: Path
) -> None:
    from quill.ui.scribe_convert_dialog import ScribeConvertDialog

    root = isolated / "out"
    root.mkdir()
    one = ScribeConvertDialog(
        None,
        controller,
        paths=[_source(isolated, "a.pdf")],
        formats=["docx"],
        options=controller.options(),
        set_root=root,
    )
    many = ScribeConvertDialog(
        None,
        controller,
        paths=[_source(isolated, "a.pdf"), _source(isolated, "b.pdf")],
        formats=["docx"],
        options=controller.options(),
        set_root=root,
    )
    try:
        assert one.set_name is None
        assert many.set_name is not None and many.set_name.GetValue().startswith("Set of 2")
        many.set_name.SetValue("Board:packet")  # Windows refuses a colon
        many._on_send(None)
        assert many.set_problem.GetLabel()
        assert many.result().set_folder is None
        many.set_name.SetValue("Board packet")
        assert many._make_set_folder()
        assert (root / "Board packet").is_dir()
        assert many.result().set_name == "Board packet"
    finally:
        one.Destroy()
        many.Destroy()
