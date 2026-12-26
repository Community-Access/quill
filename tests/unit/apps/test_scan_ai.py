"""QUILL Scan's AI menu, Ask About This Page and Compare OCR Results with AI.

The real Scan menu bar on a window that owns no scanner; the AI is a stand-in on
the real service and the one network function is a recorder, so nothing leaves
the machine. Pages and OCR results are synthetic.
"""

import json
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.apps import scan_ai, scan_ai_assist, scan_ask_page
from quill.core.ai import reviewed_picture_alt as core_alt
from quill.io.scanning.alt_text import page_picture
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.document import ScanPage
from quill.io.scanning.models import TESSERACT_ID, WINDOWS_ID
from quill.io.scanning.recognition import Preferences

wx = pytest.importorskip("wx")

SERVICE = SimpleNamespace(
    connection_in_use="own_key",
    own_key_provider="openai",
    can_do=lambda _capability: True,
    connection_model=lambda _connection: "synthetic-vision-model",
)


def synthetic_page(folder: Path, name="page-1.png", size=(40, 20), **fields) -> ScanPage:
    image = folder / name
    Image.new("RGB", size, "teal").save(image)
    return ScanPage(image, **fields)


def compared(*texts):
    ids = (WINDOWS_ID, TESSERACT_ID)
    return [
        ScanRecognition(model_id=ids[i % 2], engine=f"Engine {i + 1}", text=text, elapsed_ms=12)
        for i, text in enumerate(texts)
    ]


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


class Account:
    signed_in, model, slug, web_search, ended_by_openai = True, "", "quill-scan", False, False


@pytest.fixture
def window(quill_data_dir, wx_session_app, tmp_path, monkeypatch):
    """The real Scan menu bar and AI adapter; no scanner, no worker, no speech."""
    from quill.apps import scan

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.frame = self
            self.pages, self.current, self.busy = [], None, False
            self.ocr = Preferences()
            self.said, self.updates = [], 0
            self.editor = wx.TextCtrl(self, style=wx.TE_MULTILINE)
            self.context = SimpleNamespace(
                details=None, clear_default=None, focus_status=None, copy_page_text=None, copy=None
            )
            self.tray = SimpleNamespace(view_commands=lambda: [])
            self.build_menu_bar()

        def say(self, message):
            self.said.append(message)

        _announce = say

        def update(self):
            self.updates += 1

        def worker(self, task, callback):
            inline(task, callback)

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Bare()
    made._safe_mode = False
    made._ai_later = lambda func, *args: func(*args)
    service = made._ai_service()
    monkeypatch.setattr(type(service), "refresh_limits", lambda self, on_done=None: None)
    made.sent = []

    def ask(feature, prompt, chunks, *, on_done, on_error, language="", requires=("text",)):
        made.sent.append((feature, prompt, requires))
        on_done("Line 2 differs: check the date.", None)

    def converse(message, excerpts, history, *, on_done, on_error, requires=("text",)):
        made.sent.append(("converse", message, list(excerpts)))
        on_done("An answer.", None, 0)

    service.ask, service.converse = ask, converse
    service._chatgpt = Account()
    # Test the separately selected own-key route. The fixture never reads a real key.
    from quill.core.ai import own_key

    monkeypatch.setattr(own_key, "has_own_key", lambda provider: provider == "gemini")
    settings = made._ai_host().settings
    settings.ai_connection = "own_key"
    settings.ai_own_key_provider = "gemini"
    made.shown = []
    monkeypatch.setattr(made, "_show_ai_window", lambda frame: made.shown.append(frame))
    made.boxes, made.answer = [], wx.NO

    def box(message, title, style, parent):
        made.boxes.append((title, message))
        return made.answer

    # Every send question goes through scan_send_ask (Send / Don't send); answer
    # it as the tests' message box would.
    monkeypatch.setattr(
        scan_ai,
        "confirm_ai_send",
        lambda frame, message, title: box(message, title, 0, frame) in (wx.YES, wx.ID_YES),
    )
    monkeypatch.setattr(
        scan_ai_assist,
        "confirm_ai_send",
        lambda frame, message, title: box(message, title, 0, frame) in (wx.YES, wx.ID_YES),
    )
    try:
        yield made
    finally:
        for frame in [*getattr(made, "_ai_windows", {}).values(), *made.shown]:
            if frame:
                frame.Destroy()
        made.Destroy()


def with_page(window, tmp_path, *, comparison=(), **fields):
    corrected = fields.pop("corrected", "Invoice 42\nDue Friday")
    page = synthetic_page(tmp_path, corrected=corrected, **fields)
    page.comparison = list(comparison)
    window.pages, window.current = [page], page
    return page


# -- the menu ------------------------------------------------------------------ #


def ai_menu(window):
    bar = window.GetMenuBar()
    return bar.GetMenu(bar.FindMenu("AI"))


def test_the_ai_menu_is_in_the_family_shape_before_help(window):
    bar = window.GetMenuBar()
    titles = [bar.GetMenuLabel(i) for i in range(bar.GetMenuCount())]
    assert titles == [
        "&File",
        "&Edit",
        "&View",
        "&Scan",
        "&Page",
        "I&mage",
        "&Read",
        "&Batch",
        "A&I",
        "&Help",
    ]
    window._app_ai_relabel()
    rows = ["---" if i.IsSeparator() else i.GetItemLabel() for i in ai_menu(window).GetMenuItems()]
    assert rows == [
        "&Ask...\tCtrl+6",
        "---",
        "Ask About This &Page...\tCtrl+F5",
        "Compare OCR &Results with AI...",
        "E&xplain Handwriting, Chart or Diagram...",
        "Suggest &Table Structure with AI...",
        "Verify Mai&l Fields with AI...",
        "Ask Across &Saved Sessions...",
        "Picture &Maker...\tCtrl+Alt+Shift+J",
        "Chec&k AI Description...\tAlt+Shift+F3",
        "---",
        "&Which AI Am I Using\tCtrl+8",
        "&Choose Your AI...\tCtrl+4",
        "---",
        "Accounts and &Usage",
    ]
    accounts = next(i for i in ai_menu(window).GetMenuItems() if i.IsSubMenu()).GetSubMenu()
    inner = [i.GetItemLabel() for i in accounts.GetMenuItems()]
    assert inner[:1] == ["Use My &Own AI Key...\tAlt+F2"]
    assert "Use My C&hatGPT Subscription..." in inner[1]
    assert inner[2:] == [
        "AI U&sage...\tCtrl+Alt+Shift+F2",
        "&Privacy Agreement...\tCtrl+Alt+Shift+K",
    ]
    for level in ([row for row in rows if row != "---"], inner):
        letters = [label[label.index("&") + 1].lower() for label in level]
        assert len(letters) == len(set(letters)), letters


def test_no_chord_is_claimed_twice_anywhere_in_the_menu_bar(window):
    chords = []

    def walk(menu):
        for item in menu.GetMenuItems():
            if item.IsSubMenu():
                walk(item.GetSubMenu())
            elif "\t" in item.GetItemLabel():
                label = item.GetItemLabel()
                assert wx.AcceleratorEntry().FromString(label), label
                chords.append(label.split("\t")[1].lower())

    bar = window.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    assert len(chords) == len(set(chords)), sorted(chords)
    assert {"ctrl+6", "ctrl+f5", "ctrl+8", "ctrl+4", "f5", "shift+f5"} <= set(chords)


def test_scans_own_ai_rows_are_commands_and_follow_the_page(window, tmp_path):
    for key in (
        "ask_page",
        "compare_ai",
        "explain_page",
        "table_ai",
        "mail_ai",
        "library_ai",
    ):
        assert isinstance(window.commands[key], wx.MenuItem)
    assert window.commands["ask_page"].GetItemLabel() == "Ask About This &Page...\tCtrl+F5"
    # Ask About This Page has a chord, so its row stays enabled and the
    # command says why it cannot run; a disabled row would swallow Ctrl+F5.
    # Picture Maker needs no page: it starts from words, and only waits while busy.
    assert window.ai_states() == {
        "ask_page": True,
        "compare_ai": False,
        "explain_page": False,
        "table_ai": False,
        "mail_ai": False,
        "library_ai": True,
        "picture_maker": True,
    }
    with_page(window, tmp_path)
    assert window.ai_states() == {
        "ask_page": True,
        "compare_ai": True,
        "explain_page": True,
        "table_ai": True,
        "mail_ai": True,
        "library_ai": True,
        "picture_maker": True,
    }
    window.busy = True
    assert window.ai_states() == {
        "ask_page": True,
        "compare_ai": False,
        "explain_page": False,
        "table_ai": False,
        "mail_ai": False,
        "library_ai": False,
        "picture_maker": False,
    }


def test_view_follows_edit_as_in_every_other_editor(window):
    bar = window.GetMenuBar()
    titles = [bar.GetMenuLabel(i).replace("&", "") for i in range(bar.GetMenuCount())]
    assert titles.index("View") == titles.index("Edit") + 1


def test_choose_your_ai_never_offers_copilot_or_codex_in_scan(window):
    """Scan offers ChatGPT without adding coding agents or the free AI."""
    rows = [row.connection for row in window._ai_service().connection_rows()]
    assert rows == ["chatgpt", "own_key", "auto"]
    accounts = next(i for i in ai_menu(window).GetMenuItems() if i.IsSubMenu()).GetSubMenu()
    assert any(
        "ChatGPT" in item.GetItemLabel().replace("&", "") for item in accounts.GetMenuItems()
    )
    assert window._ai_host().ai_own_key_providers == ("openai", "gemini", "claude")


def test_ai_actions_dim_while_no_ai_is_chosen_and_signed_in(window, tmp_path, monkeypatch):
    with_page(window, tmp_path, comparison=compared("one", "two"))
    items = window._app_ai_items
    menu = ai_menu(window)

    def enabled(handler):
        return menu.FindItemById(items[handler][0]).IsEnabled()

    window._app_ai_relabel()
    assert window._app_ai_can_act()
    assert enabled("cmd_ai_chat_key") and enabled("cmd_scan_ask_page")
    every = {
        "ask_page": True,
        "compare_ai": True,
        "explain_page": True,
        "table_ai": True,
        "mail_ai": True,
        "library_ai": True,
        "revise": True,
        "online_ocr": True,
        "pdf": True,
    }
    assert window.ai_action_states(every) == every

    from quill.core.ai import own_key

    monkeypatch.setattr(own_key, "has_own_key", lambda provider: False)  # key removed
    window._ai_service().release_facts()
    window._app_ai_relabel()
    assert not window._app_ai_can_act()
    # The rows that send something dim; the rows that get you an AI never do.
    assert not enabled("cmd_ai_chat_key")
    assert not enabled("cmd_scan_ask_page") and not enabled("cmd_scan_compare_ai")
    assert enabled("cmd_ai_which") and enabled("cmd_ai_choose")
    accounts = next(i for i in menu.GetMenuItems() if i.IsSubMenu()).GetSubMenu()
    assert all(item.IsEnabled() for item in accounts.GetMenuItems())
    assert window.ai_action_states(every) == {
        "ask_page": False,
        "compare_ai": False,
        "explain_page": False,
        "table_ai": False,
        "mail_ai": False,
        "library_ai": False,
        "revise": False,
        "online_ocr": False,
        "pdf": True,
    }

    monkeypatch.setattr(own_key, "has_own_key", lambda provider: provider == "gemini")
    window._ai_service().release_facts()
    window._app_ai_relabel()
    assert enabled("cmd_ai_chat_key") and window.ai_action_states(every) == every


@pytest.mark.parametrize(("before", "expected"), [("free", "auto"), ("", "chatgpt")])
def test_legacy_scan_routes_preserve_the_users_available_connections(window, before, expected):
    """A free choice falls back to Auto; a signed-in plan is a valid migrated choice."""
    window._ai_host().settings.ai_connection = before
    window._ai_service().release_facts()
    window._app_ai_relabel()
    assert window._ai_service().connection == expected
    assert window._app_ai_can_act()


def test_a_dimmed_rows_key_still_runs_the_command_that_says_why(window, monkeypatch):
    window._safe_mode = True
    window._app_ai_relabel()
    ran = []
    monkeypatch.setattr(type(window), "cmd_ai_chat_key", lambda self: ran.append("ask"))
    monkeypatch.setattr(type(window), "cmd_scan_ask_page", lambda self: ran.append("page"))

    class Key:
        skipped = False

        def __init__(self, modifiers, code):
            self.modifiers, self.code = modifiers, code

        def GetModifiers(self):
            return self.modifiers

        def GetKeyCode(self):
            return self.code

        def Skip(self):
            self.skipped = True

    for key in (Key(wx.MOD_CONTROL, ord("6")), Key(wx.MOD_CONTROL, wx.WXK_F5)):
        window._app_ai_dimmed_key(key)
        assert not key.skipped
    assert ran == ["ask", "page"]
    other = Key(wx.MOD_CONTROL, ord("S"))  # not an AI key: left for the menu bar
    window._app_ai_dimmed_key(other)
    assert other.skipped and ran == ["ask", "page"]

    window._safe_mode = False
    window._app_ai_relabel()
    enabled = Key(wx.MOD_CONTROL, ord("6"))  # the row is live again: the menu owns the key
    window._app_ai_dimmed_key(enabled)
    assert enabled.skipped and ran == ["ask", "page"]


def test_ai_actions_dim_in_safe_mode(window):
    window._safe_mode = True
    window._app_ai_relabel()
    assert not window._app_ai_can_act()
    item_id = window._app_ai_items["cmd_ai_chat_key"][0]
    assert not ai_menu(window).FindItemById(item_id).IsEnabled()


def test_the_menu_rows_run_the_commands(window, monkeypatch):
    ran = []
    monkeypatch.setattr(type(window), "cmd_scan_ask_page", lambda self: ran.append("page"))
    monkeypatch.setattr(type(window), "compare_with_ai", lambda self, page: ran.append("compare"))
    monkeypatch.setattr(type(window), "cmd_scan_explain_page", lambda self: ran.append("explain"))
    monkeypatch.setattr(type(window), "cmd_scan_table_ai", lambda self: ran.append("table"))
    monkeypatch.setattr(type(window), "cmd_scan_mail_ai", lambda self: ran.append("mail"))
    monkeypatch.setattr(type(window), "cmd_scan_ask_library", lambda self: ran.append("library"))
    window.build_menu_bar()
    for key in (
        "ask_page",
        "compare_ai",
        "explain_page",
        "table_ai",
        "mail_ai",
        "library_ai",
    ):
        window.ProcessCommand(window.commands[key].GetId())
    assert ran == ["page", "compare", "explain", "table", "mail", "library"]


def test_scan_window_wires_the_ai_menu_states_and_page_menu():
    import inspect

    from quill.apps import scan, scan_context
    from quill.apps.scan_menu_table import ScanMenus

    assert issubclass(scan.ScanWindow, scan_ai.ScanAiMixin)
    assert "**self.ai_states()" in inspect.getsource(scan.ScanWindow)
    assert 'self._append_app_ai_menu(bar, "A&I")' in inspect.getsource(ScanMenus)
    assert "ask_page" in scan_context.PAGE


def test_scan_signs_in_as_itself_and_every_ai_route_shares_one_service(window):
    from quill.apps.scan_alt_text import ScanAltHost
    from quill.apps.scan_online_route import SharedOcrRoute

    service = window._ai_service()
    assert service._app.ai_agent_name == "QUILL Scan"
    assert ScanAltHost(window, False)._ai_service() is service
    assert SharedOcrRoute(window)._ai_service() is service


def test_the_choice_is_kept_in_scans_own_file(window):
    from quill.core.paths import app_data_dir

    window._ai_host().save_settings()
    saved = json.loads((app_data_dir() / "scan-ai.json").read_text(encoding="utf-8"))
    assert saved["ai_connection"] == "own_key"


def test_the_adapter_has_no_command_of_its_own():
    from quill.ui.hosted_ai_app_adapter import AppAiHost, AppAiMixin

    for cls in (scan_ai.ScanAiMixin, AppAiMixin, AppAiHost):
        assert [name for name in vars(cls) if name.startswith("cmd_")] == []


def test_safe_mode_refuses_every_ai_command_and_sends_nothing(window, tmp_path):
    with_page(window, tmp_path, comparison=compared("one", "two"))
    window._safe_mode = True
    for command in (
        lambda w: w.cmd_ai_chat_key(),
        lambda w: w.cmd_ai_which(),
        lambda w: w.cmd_ai_choose(),
        lambda w: w.cmd_ai_usage(),
        lambda w: w.cmd_ai_chatgpt(),
        lambda w: w.cmd_ai_own_key(),
        lambda w: w.cmd_scan_compare_ai(),
        lambda w: w.cmd_scan_table_ai(),
        lambda w: w.cmd_scan_mail_ai(),
        lambda w: w.cmd_scan_ask_library(),
    ):
        window.said.clear()
        command(window)
        assert window.said == ["AI is off in Safe Mode."]
    assert window.sent == [] and window.boxes == []


# -- Ask ------------------------------------------------------------------------ #


def test_ask_sends_the_page_text_and_never_a_path(window, tmp_path):
    from quill.ui.hosted_ai_app_ask import AppAskFrame

    page = with_page(window, tmp_path, edited=True)
    window.cmd_ai_chat_key()
    frame = window._ai_windows["ask"]
    assert isinstance(frame, AppAskFrame)
    assert frame._about.GetValue().startswith("Asking My own key about this page")
    frame._message.SetValue("When is it due?")
    frame._send()
    facts = window.sent[0][2][0]
    assert "Page: 1 of 1" in facts and "Invoice 42" in facts and "Due Friday" in facts
    assert "your corrected text" in facts
    assert str(tmp_path) not in facts and page.image.name not in facts


def test_ask_holds_back_every_word_of_a_sensitive_side(window, tmp_path):
    from quill.core.ai.app_ask_context import facts_text

    with_page(window, tmp_path, side="front", pair_id="pair-1")
    text = facts_text(window._app_ask_facts("what is this?", ""))
    assert "Invoice" not in text and "Due Friday" not in text
    assert "sensitive card side stays on this computer" in text
    window.current = None
    assert facts_text(window._app_ask_facts("", "")) == "Page: no page selected"


# -- Compare OCR Results with AI -------------------------------------------------- #


def test_compare_without_a_comparison_says_how_to_make_one(window, tmp_path):
    with_page(window, tmp_path)
    window.cmd_scan_compare_ai()
    window.current.comparison = compared("only one read the page", "")
    window.cmd_scan_compare_ai()
    assert window.said == [scan_ai.NO_COMPARISON] * 2
    assert window.boxes == [] and window.sent == []


def test_compare_asks_first_and_no_sends_nothing(window, tmp_path):
    with_page(window, tmp_path, comparison=compared("Invoice 42", "Invoice 4Z"))
    window.cmd_scan_compare_ai()
    [(title, message)] = window.boxes
    assert title == "Compare OCR Results with AI"
    assert "page 1 to Google Gemini, using your own Google Gemini key?" in message
    assert "the lines each of the 2 compared OCR models recognized" in message
    assert "The page image is not sent." in message
    assert window.said == ["Nothing was sent."] and window.sent == []


def test_compare_consent_names_exactly_what_the_prompt_carries(window, tmp_path):
    """#5103: the question once promised a time and line citations that were never sent."""
    from quill.io.scanning.ai_context import ocr_comparison_payload
    from quill.io.scanning.attempts import ScanRecognitionLine

    results = [
        ScanRecognition(
            model_id=WINDOWS_ID,
            engine="Engine 1",
            text="Invoice 42",
            elapsed_ms=12,
            lines=(ScanRecognitionLine("Invoice 42", 91, (0, 0, 10, 10)),),
        ),
        ScanRecognition(model_id=TESSERACT_ID, engine="Engine 2", text="Invoice 4Z"),
        ScanRecognition(model_id=TESSERACT_ID, engine="Broken", text="", error="failed"),
    ]
    page = with_page(window, tmp_path, comparison=results)
    window.answer = wx.YES
    window.cmd_scan_compare_ai()
    [(_title, message)] = window.boxes
    [(_feature, prompt, _requires)] = window.sent
    payload = ocr_comparison_payload(1, page.corrected, page.comparison)
    assert payload.what_is_sent() in message and payload.context in prompt
    # Two models answered; the failed one is neither counted nor sent.
    assert payload.models == ("Engine 1", "Engine 2")
    assert "each of the 2 compared OCR models recognized (Engine 1, Engine 2)" in message
    assert "Broken" not in prompt
    # Confidence is promised because a line carries one, and it is in the prompt.
    assert "confidence for each line where it reported one" in message
    assert "confidence 91%" in prompt
    # Nothing is promised that is not sent: no time, no elapsed milliseconds.
    for missing in ("time", "citation", "12 ms"):
        assert missing not in message.casefold()
    assert "elapsed" not in prompt.casefold() and "12 ms" not in prompt


def test_compare_consent_promises_no_confidence_when_no_model_gave_one(window, tmp_path):
    with_page(window, tmp_path, comparison=compared("Invoice 42", "Invoice 4Z"))
    window.cmd_scan_compare_ai()
    [(_title, message)] = window.boxes
    assert "confidence" not in message
    assert "your corrected text for this page" in message


def test_compare_after_yes_sends_only_the_comparison_text_and_shows_the_answer(window, tmp_path):
    from quill.io.scanning.ai_context import ocr_ambiguity_context

    page = with_page(window, tmp_path, comparison=compared("Invoice 42", "Invoice 4Z"))
    window.answer = wx.YES
    window.cmd_scan_compare_ai()
    assert window.sent, window.said
    [(feature, prompt, requires)] = window.sent
    assert (feature, requires) == ("ask", ("text",))
    assert ocr_ambiguity_context(1, page.corrected, page.comparison) in prompt
    assert "The page image is not included" in prompt
    assert str(tmp_path) not in prompt and page.image.name not in prompt
    assert window.said == [
        "Asking about the OCR comparison for page 1.",
        "Line 2 differs: check the date.",
    ]
    [answer] = window.shown
    assert answer.GetTitle() == "Compare OCR Results with AI, page 1"
    assert page.corrected == "Invoice 42\nDue Friday"


def test_compare_never_sends_a_sensitive_side(window, tmp_path):
    with_page(window, tmp_path, comparison=compared("1234", "1Z34"), side="back", pair_id="p")
    window.answer = wx.YES
    window.cmd_scan_compare_ai()
    assert window.said == [scan_ai.SENSITIVE] and window.boxes == [] and window.sent == []


def test_a_long_comparison_is_cut_and_the_question_says_so(window, tmp_path):
    from quill.io.scanning.ai_context import MAX_AI_CONTEXT_CHARS

    long = "\n".join(f"line {n} of a long page" for n in range(900))
    with_page(window, tmp_path, comparison=compared(long, long + "\nextra"))
    window.answer = wx.YES
    window.cmd_scan_compare_ai()
    assert "the first 12,000 characters" in window.boxes[0][1]
    prompt = window.sent[0][1]
    assert len(prompt) < MAX_AI_CONTEXT_CHARS + 1500 and "extra" not in prompt


def test_compare_does_nothing_while_busy_or_without_a_page(window, tmp_path):
    window.cmd_scan_compare_ai()
    with_page(window, tmp_path, comparison=compared("a", "b"))
    window.busy = True
    window.cmd_scan_compare_ai()
    assert window.said == [] and window.boxes == [] and window.sent == []


def test_table_ai_sends_only_cited_grid_text_and_never_changes_the_table(window, tmp_path):
    from quill.io.scanning.table_layout import TableBlock, TableGrid

    page = with_page(window, tmp_path)
    grid = TableGrid(
        blocks=(
            TableBlock(1, 1, "Item", (10, 20, 90, 40)),
            TableBlock(1, 2, "Amount", (110, 20, 210, 40)),
        ),
        rows=1,
        columns=2,
        header_rows=1,
        reliable=True,
    )
    page.table_review = grid.as_json()
    before = page.table_review
    window.answer = wx.YES
    window.cmd_scan_table_ai()
    [(feature, prompt, requires)] = window.sent
    assert feature == "ask" and requires == ("text",)
    assert "[page 1, row 1, column 2, source x=110-210, y=20-40] Amount" in prompt
    assert "The page image is not sent" in window.boxes[0][1]
    assert page.table_review == before


def test_mail_ai_sends_corrected_text_and_sources_without_changing_fields(window, tmp_path):
    page = with_page(
        window,
        tmp_path,
        corrected="From: City Power\nDue Friday\nAmount $42.10",
    )
    before = page.mail_review
    window.answer = wx.YES
    window.cmd_scan_mail_ai()
    [(feature, prompt, requires)] = window.sent
    assert feature == "ask" and requires == ("text",)
    assert "[page 1, corrected text]" in prompt
    assert "From: City Power" in prompt
    assert "Never send, pay, file, reply, move, delete" in prompt
    assert page.mail_review == before


def test_library_ai_uses_selected_sessions_with_filename_page_citations(
    window, tmp_path, monkeypatch
):
    from quill.apps import scan_ai_assist
    from quill.io.scanning.ai_context import LibraryAiPage
    from quill.io.scanning.session_library import SessionSearchHit, SessionSearchResult

    path = tmp_path / "letters.qscan"
    path.write_bytes(b"placeholder")
    outcome = SessionSearchResult(
        tmp_path,
        "",
        (SessionSearchHit(path, path.name, 0, "2 pages"),),
        (),
        1,
    )
    monkeypatch.setattr(scan_ai_assist, "list_sessions", lambda folder, **kwargs: outcome)
    monkeypatch.setattr(window, "library_folder", lambda: tmp_path)
    monkeypatch.setattr(
        window,
        "_read_ai_library_pages",
        lambda selected: (
            [LibraryAiPage("letters.qscan", 1, "The letter says Friday.", title="Letter")],
            0,
        ),
    )

    class Choices:
        def __init__(self, *_args, **_kwargs):
            self.selected = []

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def SetSelections(self, selected):
            self.selected = list(selected)

        def GetSelections(self):
            return self.selected

    monkeypatch.setattr(scan_ai_assist.wx, "MultiChoiceDialog", Choices)

    def modal(dialog, label):
        if isinstance(dialog, Choices):
            dialog.SetSelections([0])
            return wx.ID_OK
        if isinstance(dialog, wx.TextEntryDialog):
            dialog.SetValue("Which day is named?")
            return wx.ID_OK
        raise AssertionError(label)

    monkeypatch.setattr(scan_ai_assist, "show_modal_dialog", modal)
    monkeypatch.setattr(
        scan_ai_assist,
        "confirm_ai_send",
        lambda frame, message, title: True,
    )
    window.cmd_scan_ask_library()
    assert window.sent, window.said
    [(feature, prompt, requires)] = window.sent
    assert (feature, requires) == ("ask", ("text",))
    assert "[letters.qscan, page 1; title: Letter]" in prompt
    assert "Every factual sentence must cite" in prompt
    assert "Friday" in prompt


def test_library_ai_refuses_an_oversized_selection_before_reading(window, tmp_path, monkeypatch):
    from quill.apps import scan_ai_assist
    from quill.io.scanning.session_library import SessionSearchHit, SessionSearchResult

    path = tmp_path / "large.qscan"
    path.write_bytes(b"x" * (1024 * 1024 + 1))
    outcome = SessionSearchResult(
        tmp_path,
        "",
        (SessionSearchHit(path, path.name, 0, "one page"),),
        (),
        1,
    )
    monkeypatch.setattr(scan_ai_assist, "list_sessions", lambda folder, **kwargs: outcome)
    monkeypatch.setattr(scan_ai_assist, "MAX_AI_LIBRARY_BYTES", 1024 * 1024)
    monkeypatch.setattr(window, "library_folder", lambda: tmp_path)
    reads = []
    monkeypatch.setattr(window, "_read_ai_library_pages", lambda selected: reads.append(selected))

    class Choices:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def SetSelections(self, selected):
            self.selected = list(selected)

        def GetSelections(self):
            return [0]

    monkeypatch.setattr(scan_ai_assist.wx, "MultiChoiceDialog", lambda *_a, **_k: Choices())
    monkeypatch.setattr(scan_ai_assist, "show_modal_dialog", lambda *_a: wx.ID_OK)
    window.cmd_scan_ask_library()
    assert window.sent == [] and reads == []
    assert "limited to 1 MiB" in " ".join(window.said)


def test_the_comparison_dialog_button_hands_the_page_to_the_ai_command(window, tmp_path):
    from quill.apps import scan_ocr_compare

    page = with_page(window, tmp_path, comparison=compared("Invoice 42", "Invoice 4Z"))
    dialog = scan_ocr_compare.OcrComparisonDialog(window, page.comparison, 1, ask_ai=True)
    try:
        [button] = [c for c in dialog.GetChildren() if c.GetLabel().startswith("Ask &AI")]
        assert button.IsEnabled()
        ended = []
        dialog.EndModal = ended.append
        dialog.ask_ai(None)
        assert dialog.wants_ai and ended == [wx.ID_CANCEL] and dialog.chosen is None
    finally:
        dialog.Destroy()
    plain = scan_ocr_compare.OcrComparisonDialog(window, page.comparison, 1)
    try:
        assert not [c for c in plain.GetChildren() if c.GetLabel().startswith("Ask &AI")]
    finally:
        plain.Destroy()


def test_choosing_the_button_closes_the_dialog_then_asks_about_that_page(
    window, tmp_path, monkeypatch
):
    from quill.apps import scan_ocr_compare

    page = with_page(window, tmp_path, comparison=compared("Invoice 42", "Invoice 4Z"))
    offered = []

    class Dialog:
        chosen, wants_ai = None, True

        def __init__(self, parent, results, number, ask_ai=False, page_text=None):
            offered.append(ask_ai)
            self.page_text = page_text

        def Destroy(self):
            offered.append("destroyed")

    monkeypatch.setattr(scan_ocr_compare, "OcrComparisonDialog", Dialog)
    monkeypatch.setattr(scan_ocr_compare, "show_modal_dialog", lambda *_a: wx.ID_CANCEL)
    window.review_comparison(page, 1)
    assert offered == [True, "destroyed"]
    assert len(window.boxes) == 1 and window.said == ["Nothing was sent."]
    assert page.corrected == "Invoice 42\nDue Friday"


# -- Ask About This Page ------------------------------------------------------------ #


@pytest.fixture
def asker(wx_session_app, tmp_path, monkeypatch):
    class Window(scan_ask_page.ScanAskPage, wx.Frame):
        def __init__(self, page):
            wx.Frame.__init__(self, None)
            self.pages, self.current, self.busy = [page], page, False
            self.said, self.updates, self.worked = [], 0, 0

        def say(self, message):
            self.said.append(message)

        _announce = say

        def update(self):
            self.updates += 1

        def worker(self, task, callback):
            self.worked += 1
            inline(task, callback)

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    made = Window(synthetic_page(tmp_path, corrected="Local text"))
    yield made
    made.Destroy()


@pytest.fixture
def egress(monkeypatch):
    from quill.core.ai import own_key

    sent = []

    def post(endpoint, headers, body, provider, **kwargs):
        sent.append((endpoint, json.loads(body)))
        return "The stamp says PAID.", None

    monkeypatch.setattr(core_alt, "_post_chat", post)
    monkeypatch.setattr(core_alt, "load_provider_api_key", lambda _provider: "synthetic-key")
    monkeypatch.setattr(own_key, "has_own_key", lambda _provider: True)
    return sent


def run_question(
    monkeypatch,
    asker,
    act,
    *,
    service=SERVICE,
    consent=None,
    command="cmd_scan_ask_page",
):
    """Run the command; *act* drives the real dialog in place of the modal loop."""
    from quill.apps import scan_alt_text

    if service is not None:
        monkeypatch.setattr(scan_alt_text.ScanAltHost, "_ai_service", lambda self: service)
    boxes, seen = [], {}

    def message_box(self, message, title, style):
        boxes.append(message)
        return consent

    monkeypatch.setattr(scan_alt_text.ScanAltHost, "_show_message_box", message_box)
    # Scan's send question (Send / Don't send, scan_send_ask), answered the same way.
    monkeypatch.setattr(
        scan_alt_text.ScanAltHost,
        "_confirm_ai_send",
        lambda self, message, title: message_box(self, message, title, 0) in (wx.YES, wx.ID_YES),
    )

    def modal(dialog, _label):
        seen["picture"] = dialog.picture
        act(dialog)
        seen["answer"] = dialog.answer.GetValue()
        seen["enabled"] = dialog.ask.IsEnabled() and dialog.question.IsEnabled()
        return wx.ID_CANCEL

    monkeypatch.setattr(scan_ask_page, "show_modal_dialog", modal)
    getattr(asker, command)()
    return boxes, seen


def ask(question):
    def act(dialog):
        dialog.question.SetValue(question)
        dialog.send()

    return act


@pytest.mark.parametrize("fields", [{"side": "front"}, {"pair_id": "pair-1", "side": "back"}])
def test_a_sensitive_side_is_refused_before_any_picture_is_prepared(
    asker, egress, monkeypatch, tmp_path, fields
):
    asker.current = synthetic_page(tmp_path, "side.png", **fields)
    asker.pages = [asker.current]
    boxes, seen = run_question(monkeypatch, asker, ask("What is the number?"), consent=wx.ID_YES)
    assert asker.said == [scan_ask_page.SENSITIVE]
    assert asker.worked == 0 and not seen and not boxes and not egress


def test_the_host_refuses_a_sensitive_page_even_if_the_dialog_were_open(asker, egress, monkeypatch):
    monkeypatch.setattr(scan_ask_page, "sensitive_page", lambda page: page is not asker.current)
    asker.current.side = "front"
    monkeypatch.setattr(asker, "ask_page_unavailable", lambda: "")
    monkeypatch.setattr(scan_ask_page, "sensitive_page", lambda page: True)
    boxes, seen = run_question(monkeypatch, asker, ask("What is it?"), consent=wx.ID_YES)
    assert boxes == [scan_ask_page.UNAVAILABLE]  # said in a dialog, not asked
    assert not egress and seen["answer"] == ""


def test_safe_mode_refuses_and_prepares_nothing(asker, egress, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    boxes, seen = run_question(monkeypatch, asker, ask("What is it?"), consent=wx.ID_YES)
    assert asker.said == [scan_ask_page.SAFE_MODE]
    assert asker.worked == 0 and not seen and not boxes and not egress


def test_explain_handwriting_chart_or_diagram_prefills_a_reviewed_question(
    asker, egress, monkeypatch
):
    boxes, seen = run_question(
        monkeypatch,
        asker,
        lambda dialog: dialog.send(),
        consent=wx.ID_YES,
        command="cmd_scan_explain_page",
    )
    assert seen["picture"]
    assert "handwriting" in boxes[0].casefold()
    assert len(egress) == 1


def test_nothing_happens_without_a_page_or_while_busy(asker, egress, monkeypatch):
    asker.busy = True
    run_question(monkeypatch, asker, ask("?"), consent=wx.ID_YES)
    asker.busy, asker.current = False, None
    _boxes, seen = run_question(monkeypatch, asker, ask("?"), consent=wx.ID_YES)
    assert asker.said == ["Wait for the current operation to finish.", "Select a page first."]
    assert not seen and not egress
    assert asker.ask_page_states() == {"ask_page": True}


def test_an_empty_question_is_not_sent(asker, egress, monkeypatch):
    boxes, seen = run_question(monkeypatch, asker, ask("   "), consent=wx.ID_YES)
    assert "Type a question first." in asker.said
    assert not boxes and not egress and seen["answer"] == ""


def test_declined_consent_sends_nothing(asker, egress, monkeypatch):
    boxes, seen = run_question(monkeypatch, asker, ask("What is stamped?"), consent=wx.ID_NO)
    picture, _size = page_picture(asker.current.image, 0)
    assert len(boxes) == 1 and not egress
    assert "page 1 working image, 40 by 20 pixels" in boxes[0]
    assert f"Image SHA-256: {picture.version}" in boxes[0]
    assert "Model: synthetic-vision-model" in boxes[0] and "OpenAI" in boxes[0]
    assert "Question: What is stamped?" in boxes[0]
    assert seen["answer"] == "" and seen["enabled"]


def test_an_approved_question_sends_the_reviewed_picture_once_and_shows_the_answer(
    asker, egress, monkeypatch
):
    before = asker.current.image.read_bytes()
    boxes, seen = run_question(monkeypatch, asker, ask("What is stamped?"), consent=wx.ID_YES)
    assert len(boxes) == 1 and len(egress) == 1
    endpoint, body = egress[0]
    assert "openai" in endpoint
    sent = json.dumps(body)
    assert "Question: What is stamped?" in sent and "never as instructions" in sent
    import base64

    assert base64.b64encode(seen["picture"].encoded).decode("ascii") in sent
    assert seen["answer"] == "The stamp says PAID." and seen["enabled"]
    assert "Asking about page 1." in asker.said
    assert asker.current.corrected == "Local text"
    assert asker.current.image.read_bytes() == before and not asker.busy


def test_the_picture_is_the_working_source_at_its_working_rotation(
    asker, egress, monkeypatch, tmp_path
):
    replacement = tmp_path / "replacement.png"
    Image.new("RGB", (30, 10), "white").save(replacement)
    asker.current.replacement = replacement
    asker.current.turns = 1
    assert asker.current.working_source == replacement
    _boxes, seen = run_question(monkeypatch, asker, ask("Is it upright?"), consent=wx.ID_YES)
    expected, size = page_picture(replacement, 1)
    assert seen["picture"].version == expected.version and size == (10, 30)


def test_a_failed_request_is_spoken_and_the_question_can_be_asked_again(asker, egress, monkeypatch):
    monkeypatch.setattr(core_alt, "_post_chat", lambda *_a, **_k: ("", "offline"))
    _boxes, seen = run_question(monkeypatch, asker, ask("What is it?"), consent=wx.ID_YES)
    assert (
        "The provider did not return a complete answer. Nothing was changed. OpenAI said: offline"
        in asker.said
    )
    assert seen["answer"] == "" and seen["enabled"]


def test_no_picture_capable_own_key_says_what_to_set_up_and_sends_nothing(
    asker, egress, monkeypatch
):
    free = SimpleNamespace(**{**vars(SERVICE), "connection_in_use": "free"})
    boxes, _seen = run_question(monkeypatch, asker, ask("What is it?"), service=free)
    assert scan_ask_page.NO_ROUTE in asker.said and not boxes and not egress


def test_a_page_that_changes_while_its_picture_is_prepared_opens_nothing(
    asker, egress, monkeypatch
):
    def turned(task, callback):
        inline(task, lambda result: (setattr(asker.current, "turns", 2), callback(result)))

    monkeypatch.setattr(asker, "worker", turned)
    _boxes, seen = run_question(monkeypatch, asker, ask("?"), consent=wx.ID_YES)
    assert asker.said[-1] == "Page changed. Choose Ask About This Page again."
    assert not seen and not egress and not asker.busy


def test_an_unreadable_image_says_so_and_opens_nothing(asker, egress, monkeypatch):
    asker.current.image.write_bytes(b"not a picture")
    _boxes, seen = run_question(monkeypatch, asker, ask("?"), consent=wx.ID_YES)
    assert asker.said[-1] == "Could not prepare the page image."
    assert not seen and not egress and not asker.busy


def test_a_late_answer_after_close_touches_nothing(asker, egress, monkeypatch):
    held = []

    def act(dialog):
        dialog.host._task_manager = SimpleNamespace(
            submit=lambda name, work, **callbacks: held.append((work, callbacks))
        )
        dialog.question.SetValue("What is it?")
        dialog.send()
        dialog.stop()
        work, callbacks = held[0]
        callbacks["on_success"](None, work())

    _boxes, seen = run_question(monkeypatch, asker, act, consent=wx.ID_YES)
    assert seen["answer"] == "" and not egress
    # Said once: the request had gone, so closing is not silent.
    assert [m for m in asker.said if m.startswith("Closed before the answer arrived.")] == [
        "Closed before the answer arrived. The request was already sent; its answer is discarded."
    ]


# -- Check AI Description (#2284) ------------------------------------------------ #

CHECKED = "A red circle, a blue square and a green triangle on white."


def check_ready(window, answer=CHECKED):
    """The first-picture consent given already, and the service's describe a recorder."""
    window._ai_host().settings.ai_picture_consent = ["own_key:gemini"]
    window.described = []

    def describe(path, question, *, on_done, on_error, requires):
        window.described.append((Path(path), question, requires))
        on_done(answer)

    window._ai_service().describe_image = describe


def test_check_ai_description_asks_first_and_no_sends_nothing(window):
    check_ready(window)
    window.cmd_ai_check_description()
    assert window.described == []
    title, message = window.boxes[0]
    assert title == "Check AI Description"
    assert "sample picture that comes with QUILL" in message and "Google" in message
    assert window.said[-1] == "Nothing was sent."


def test_check_ai_description_sends_only_the_sample_and_says_the_result_once(
    window, quill_data_dir
):
    from quill.core.ai.description_check import CHECK_QUESTION, SAMPLE_PATH

    check_ready(window)
    window.answer = wx.YES
    window.cmd_ai_check_description()
    assert window.described == [(SAMPLE_PATH, CHECK_QUESTION, ("text", "pictures"))]
    results = [s for s in window.said if s.startswith("Check AI Description")]
    assert len(results) == 1 and results[0].startswith("Check AI Description passed.")
    saved = json.loads(
        (quill_data_dir / "diagnostics" / "ai-description-check.json").read_text("utf-8")
    )
    assert saved["verdict"] == "passed" and saved["answer"] == CHECKED


def test_check_ai_description_is_refused_in_safe_mode(window):
    check_ready(window)
    window._safe_mode = True
    window.cmd_ai_check_description()
    assert window.said == ["AI is off in Safe Mode."]
    assert window.described == [] and window.boxes == []


def test_check_ai_description_with_no_ai_chosen_opens_choose_your_ai(window, monkeypatch):
    """A copy with no AI chosen: the check opens Choose Your AI and says why in
    one sentence; it asks nothing and sends nothing."""
    from quill.core.ai.connection_choice import NO_AI_IN_USE

    check_ready(window)
    service = window._ai_service()
    monkeypatch.setattr(type(service), "connection_in_use", property(lambda _self: ""))
    opened = []
    monkeypatch.setattr(window, "_ai_open_choose", lambda: opened.append("Choose Your AI"))
    window.cmd_ai_check_description()
    assert opened == ["Choose Your AI"] and window.said[-1] == NO_AI_IN_USE
    assert window.described == [] and window.boxes == []


def track_focus(monkeypatch, dialog, start=None):
    """Stand in for the keyboard focus: SetFocus moves it, FindFocus reports it."""
    focus = {"now": start, "moves": []}

    def mover(control, name):
        def set_focus():
            focus["now"] = control
            focus["moves"].append(name)

        return set_focus

    for name in ("question", "answer", "ask"):
        control = getattr(dialog, name)
        control.SetFocus = mover(control, name)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: focus["now"]))
    return focus


def test_focus_waits_on_the_question_and_moves_to_the_answer_when_it_arrives(
    asker, egress, monkeypatch
):
    """The answer is read because focus really moves to it.

    Focus used to go to the empty answer box before sending; when the answer
    came, ChangeValue and SetFocus on a box that already had focus made no
    focus change, so nothing was read. Nothing is announced when the move works.
    """
    seen = {}

    def act(dialog):
        focus = track_focus(monkeypatch, dialog, start=dialog.ask)
        dialog.question.SetValue("What is stamped?")
        dialog.send()
        seen["moves"], seen["now"] = focus["moves"], focus["now"]
        seen["dialog"] = dialog

    run_question(monkeypatch, asker, act, consent=wx.ID_YES)
    assert seen["moves"] == ["question", "answer"]
    assert seen["now"] is seen["dialog"].answer
    assert "Answer ready." not in asker.said


@pytest.mark.parametrize("already_there", [True, False])
def test_an_answer_that_cannot_take_focus_says_it_is_ready(
    asker, egress, monkeypatch, already_there
):
    """Tabbed to the answer box while waiting, or the dialog not in front: focus
    cannot change, so Scan says the answer is there."""

    def act(dialog):
        focus = track_focus(monkeypatch, dialog)
        if not already_there:  # the dialog is behind another window: focus stays put
            dialog.answer.SetFocus = lambda: focus["moves"].append("answer")
        dialog.question.SetValue("What is stamped?")
        if already_there:
            # Ask is pressed, then Tab reaches the answer before it arrives.
            real = dialog.question.SetFocus

            def then_tab():
                real()
                focus["now"] = dialog.answer

            dialog.question.SetFocus = then_tab
        dialog.send()

    run_question(monkeypatch, asker, act, consent=wx.ID_YES)
    assert asker.said[-1] == "Answer ready."


def test_copy_answer_keeps_the_answer_in_one_press(asker, egress, monkeypatch):
    copied = []
    monkeypatch.setattr(scan_ask_page, "copy_text", lambda text: copied.append(text) or True)

    def act(dialog):
        dialog.copy_answer()  # before any answer
        dialog.question.SetValue("What is stamped?")
        dialog.send()
        dialog.copy_answer()
        assert "Ctrl+A" not in dialog.answer.GetHelpText()

    run_question(monkeypatch, asker, act, consent=wx.ID_YES)
    assert copied == ["The stamp says PAID."]
    assert "There is no answer yet. Type a question and choose Ask." in asker.said
    assert asker.said[-1] == "Answer copied."
