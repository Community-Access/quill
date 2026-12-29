"""The Inkwell key (IW-CMD-1), and AI on the selection with saved prompts (IW-WRITE-2/3).

Real frames, never shown; Safe Mode. Windows' own keys are a recording fake
(``_register_or_release``), so the tests see exactly which keys are held and
when, and nothing is ever registered system-wide.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.unit.apps.test_inkwell_tools import FakeRuntime, FakeTarget
from tests.wx_session import patch_call_after

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app):
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    frame.held_keys = {}

    def register(hotkey_id: int, chord: str) -> bool:
        if chord:
            frame.held_keys[hotkey_id] = chord
        else:
            frame.held_keys.pop(hotkey_id, None)
        return True

    frame._register_or_release = register
    frame._start_prefix_timer = lambda: None
    frame.target = FakeTarget()
    frame.runtime = FakeRuntime()
    frame._destination_now = lambda: frame.target
    frame._text_runtime = lambda: frame.runtime
    frame._bring_back = lambda _window: None
    frame._after_focus_settles = lambda action: action()
    frame._inkwell_in_front = lambda: False
    frame.copied = []
    frame._copy_to_clipboard = lambda text: frame.copied.append(text) or True
    yield frame
    frame._preference_saver.flush()
    frame._task_manager.shutdown(wait=True)
    timer = getattr(frame, "_ipc_timer", None)
    if timer is not None:
        timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()


def _tools_file(quill_data_dir: Path) -> dict[str, Any]:
    from quill.core.paths import app_data_dir

    del quill_data_dir
    return json.loads((app_data_dir() / "inkwell_tools.json").read_text(encoding="utf-8"))


# -- the Inkwell key: none until chosen ---------------------------------------- #


def test_there_is_no_inkwell_key_until_one_is_chosen(inkwell) -> None:
    from quill.apps.inkwell_keys import KEY_ROWS
    from quill.apps.inkwell_prefix import PREFIX_FIELD, PREFIX_HOTKEY_ID

    assert PREFIX_FIELD in [row[0] for row in KEY_ROWS]
    assert inkwell.inkwell_key(PREFIX_FIELD) == ""
    inkwell._start_inkwell_prefix()
    assert PREFIX_HOTKEY_ID not in inkwell.held_keys


def test_a_chosen_key_is_registered_at_launch(inkwell) -> None:
    from quill.apps.inkwell_prefix import PREFIX_HOTKEY_ID

    inkwell._tools().prefix_key = "F12"
    inkwell._start_inkwell_prefix()
    assert inkwell.held_keys == {PREFIX_HOTKEY_ID: "F12"}


def test_pressing_it_says_inkwell_and_holds_the_letters_only_then(inkwell) -> None:
    inkwell._start_inkwell_prefix()
    assert inkwell.held_keys == {}
    inkwell.on_prefix_key()
    assert inkwell.said == ["Inkwell"]
    held = set(inkwell.held_keys.values())
    assert {"L", "S", "E", "F1", "Escape", "Delete", "F2"} <= held
    opened: list[bool] = []
    inkwell.open_clipboard_history = lambda: opened.append(True)
    letter_id = next(i for i, key in inkwell._prefix_ids.items() if key == "L")
    inkwell._on_letter_hotkey(letter_id)
    assert opened == [True]
    assert inkwell.held_keys == {}  # every letter given back to typing


def test_f1_or_h_lists_the_letters_and_escape_cancels(inkwell) -> None:
    inkwell.on_prefix_key()
    inkwell.prefix_letter("F1")
    assert inkwell.said[-1].startswith("Inkwell key letters: H List these letters")
    inkwell.on_prefix_key()
    inkwell.prefix_letter("h")
    assert inkwell.said[-1].startswith("Inkwell key letters:")
    inkwell.on_prefix_key()
    inkwell.prefix_letter("Escape")
    assert inkwell.said[-1] == "Cancelled." and inkwell.held_keys == {}


def test_a_key_with_no_command_is_said_and_it_keeps_waiting(inkwell) -> None:
    inkwell.on_prefix_key()
    inkwell.prefix_letter("J")
    assert inkwell.said[-1] == "Nothing is on J. F1 lists the letters."
    assert inkwell._session().armed


def test_a_function_key_pastes_its_clip_slot(inkwell) -> None:
    pasted: list[int] = []
    inkwell.paste_slot = lambda number: pasted.append(number)
    inkwell.on_prefix_key()
    inkwell.prefix_letter("F3")
    inkwell.on_prefix_key()
    inkwell.prefix_letter("1")
    assert pasted == [3, 1]


def test_waiting_too_long_is_a_cancelled_tone(inkwell) -> None:
    tones: list[bool] = []
    inkwell._cancelled_tone = lambda: tones.append(True)
    inkwell.on_prefix_key()
    inkwell.prefix_timed_out()
    assert tones == [True] and inkwell.held_keys == {}
    inkwell.prefix_timed_out()  # nothing waiting: no second tone
    assert tones == [True]


def test_with_sounds_off_the_cancel_is_said(inkwell, monkeypatch) -> None:
    from quill.ui import app_sounds

    monkeypatch.setattr(app_sounds, "sounds_on", lambda _host: False)
    inkwell._cancelled_tone()
    assert inkwell.said == ["Inkwell key cancelled."]


def test_pressing_it_twice_types_the_key_itself(inkwell, monkeypatch) -> None:
    import quill.platform.windows.selection_text as selection_text
    from quill.apps.inkwell_prefix import PREFIX_HOTKEY_ID

    typed: list[str] = []
    later: list[Any] = []
    monkeypatch.setattr(selection_text, "type_chord", lambda chord: typed.append(chord) or True)
    monkeypatch.setattr(wx, "CallLater", lambda _ms, fn, *a: later.append(fn))
    inkwell._tools().prefix_key = "`"
    inkwell._start_inkwell_prefix()
    inkwell.on_prefix_key()
    inkwell.on_prefix_key()
    assert typed == ["`"]
    assert PREFIX_HOTKEY_ID not in inkwell.held_keys  # let go, so the key types
    later[-1]()
    assert inkwell.held_keys == {PREFIX_HOTKEY_ID: "`"}  # and held again


def test_the_chord_of_a_key_is_its_virtual_keys() -> None:
    from quill.platform.windows.selection_text import chord_virtual_keys

    assert chord_virtual_keys("Ctrl+F12") == [0x11, 0x7B]
    assert chord_virtual_keys("Alt+K") == [0x12, ord("K")]
    assert chord_virtual_keys("Win+K") is None
    assert chord_virtual_keys("") is None


# -- choosing it on the Keys page --------------------------------------------- #


def test_choosing_a_key_saves_it_and_registers_it(inkwell, quill_data_dir, monkeypatch) -> None:
    import quill.ui.show_hide_key_picker as picker
    from quill.apps.inkwell_prefix import PREFIX_HOTKEY_ID

    monkeypatch.setattr(picker, "choose_show_hide_key", lambda *_a, **_k: "F12")
    inkwell.choose_inkwell_key("prefix_key")
    assert inkwell.held_keys[PREFIX_HOTKEY_ID] == "F12"
    assert _tools_file(quill_data_dir)["prefix_key"] == "F12"
    assert inkwell.said[-1] == "F12 is the Inkwell key now. Press it, then F1, for the letters."
    inkwell.clear_inkwell_key("prefix_key")
    assert PREFIX_HOTKEY_ID not in inkwell.held_keys
    assert inkwell.said[-1] == "Quill Inkwell has no Inkwell key now."


def test_the_grave_accent_warns_when_a_reader_suite_may_want_it(inkwell, monkeypatch) -> None:
    import quill.ui.show_hide_key_picker as picker

    monkeypatch.setattr(picker, "choose_show_hide_key", lambda *_a, **_k: "`")
    warned: list[str] = []
    inkwell._reader_suite_may_run = lambda: True
    inkwell._confirm_grave = lambda warning: warned.append(warning) or False
    inkwell.choose_inkwell_key("prefix_key")
    assert warned and inkwell.inkwell_key("prefix_key") == ""
    assert inkwell.said[-1] == "The Inkwell key is still none."
    inkwell._confirm_grave = lambda warning: True
    inkwell.choose_inkwell_key("prefix_key")
    assert inkwell.inkwell_key("prefix_key") == "`"
    inkwell._reader_suite_may_run = lambda: False
    warned.clear()
    monkeypatch.setattr(picker, "choose_show_hide_key", lambda *_a, **_k: "F11")
    inkwell.choose_inkwell_key("prefix_key")
    assert warned == [] and inkwell.inkwell_key("prefix_key") == "F11"


def test_the_key_box_takes_a_lone_key_through_its_own_rule(inkwell) -> None:
    from quill.ui.show_hide_key_picker import choose_show_hide_key

    answers = iter(["L", "`"])
    refused: list[str] = []

    def show(dialog: Any, _title: str = "") -> int:
        box = next(c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))
        box.SetValue(next(answers))
        return wx.ID_OK

    inkwell._show_modal_dialog = show
    inkwell._show_message_box = lambda message, *_a: refused.append(message) or wx.OK
    chosen = choose_show_hide_key(
        inkwell, wx, app_id="inkwell", current="", problem=inkwell._prefix_problem
    )
    assert chosen == "`"
    assert refused and "key you type with" in refused[0]


def test_a_key_another_inkwell_key_has_is_refused(inkwell) -> None:
    inkwell._settings.quick_insert_hotkey = "Ctrl+Alt+Shift+Q"
    assert "already" in inkwell._prefix_problem("Ctrl+Alt+Shift+Q")
    assert inkwell._prefix_problem("F12") == ""


def test_the_letters_can_be_changed(inkwell, quill_data_dir) -> None:
    choices = iter(["list", None])
    inkwell._tool_choose = lambda *_a, **_k: next(choices)
    inkwell._ask_text = lambda *_a, **_k: "k"
    inkwell.change_prefix_letters()
    assert inkwell.said[-1] == "Clipboard History is on K now."
    assert inkwell._session().table["K"].command_id == "list"
    assert _tools_file(quill_data_dir)["prefix_letters"] == {"list": "K"}


def test_a_letter_already_taken_is_refused(inkwell) -> None:
    choices = iter(["list", None])
    refused: list[str] = []
    inkwell._tool_choose = lambda *_a, **_k: next(choices)
    inkwell._ask_text = lambda *_a, **_k: "S"
    inkwell._show_message_box = lambda message, *_a: refused.append(message) or wx.OK
    inkwell.change_prefix_letters()
    assert refused == ["S is already Spell check the selection."]


def test_the_keys_page_lists_the_inkwell_key_and_the_letters_button(inkwell) -> None:
    from quill.apps.inkwell_preference_pages import build_keys

    page = wx.Panel(inkwell.frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    kept: dict[str, Any] = {}
    build_keys(inkwell, lambda field, box: kept.__setitem__(field, box))(page, sizer)
    try:
        assert kept["prefix_key"].GetValue() == "None"
        labels = [c.GetLabel() for c in page.GetChildren() if isinstance(c, wx.Button)]
        assert "Change the &Letters After the Inkwell Key..." in labels
        assert "Change Inkwell Key..." in labels
    finally:
        page.Destroy()


# -- AI on the selection (IW-WRITE-2, IW-WRITE-3) ------------------------------- #


def test_ai_stays_off_in_safe_mode(inkwell) -> None:
    sent: list[str] = []
    inkwell._app_ai_request = lambda prompt, *_a, **_k: sent.append(prompt)
    inkwell.ai_on_selection()
    inkwell.run_saved_prompt()
    assert sent == [] and inkwell.said == ["Safe Mode is on, so AI is off."] * 2


@pytest.fixture
def ai_on(inkwell, monkeypatch):
    patch_call_after(monkeypatch)
    inkwell._safe_mode = False
    inkwell.sent = []

    def request(prompt: str, on_answer: Any, **kwargs: Any) -> bool:
        inkwell.sent.append(prompt)
        on_answer(inkwell.ai_answer)
        return True

    inkwell._app_ai_request = request
    inkwell.runtime.selected = "i has went home"
    return inkwell


def test_a_preset_is_sent_with_the_selection_and_replaces_it(ai_on) -> None:
    from quill.apps.inkwell_writing_windows import REPLACE

    ai_on.ai_answer = '"I have gone home."'
    ai_on._tool_choose = lambda *_a, **_k: "grammar"
    ai_on._result_window = lambda title, result, rewrite: (
        ai_on.said.append(f"{title}|{result}|{rewrite}") or REPLACE
    )
    ai_on.ai_on_selection()
    assert ai_on.sent[0].startswith("Correct the grammar")
    assert ai_on.sent[0].endswith("Text:\ni has went home")
    assert "Fix grammar and spelling|I have gone home.|True" in ai_on.said
    assert ai_on.runtime.replaced == [("i has went home", "I have gone home.")]
    assert ai_on.said[-1] == "Replaced."


def test_review_each_change_applies_only_the_accepted_ones(ai_on) -> None:
    from quill.apps.inkwell_writing_windows import REVIEW

    ai_on.ai_answer = "I have went home"
    ai_on._tool_choose = lambda *_a, **_k: "grammar"
    ai_on._result_window = lambda *_a: REVIEW

    def review(dialog: Any, _title: str = "") -> int:
        assert dialog.listbox.GetString(0).startswith("Accepted: Change i to I")
        dialog.toggle(1)  # reject "has" -> "have"
        return wx.ID_OK

    ai_on._show_modal_dialog = review
    ai_on.ai_on_selection()
    assert ai_on.runtime.replaced == [("i has went home", "I has went home")]
    assert ai_on.said[-1] == "Changes applied."


def test_copy_keeps_the_answer_without_touching_the_program(ai_on) -> None:
    from quill.apps.inkwell_writing_windows import COPY

    ai_on.ai_answer = "Gone home."
    ai_on._tool_choose = lambda *_a, **_k: "summarise"
    ai_on._result_window = lambda *_a: COPY
    ai_on.ai_on_selection()
    assert ai_on.copied == ["Gone home."] and ai_on.runtime.replaced == []


def test_your_own_words_and_a_saved_prompt(ai_on) -> None:
    from quill.core.inkwell_tools.settings import SavedPrompt

    ai_on.ai_answer = "x"
    ai_on._result_window = lambda *_a: ""
    ai_on._tool_choose = lambda *_a, **_k: "own"
    ai_on._ask_text = lambda *_a, **_k: "Make it rhyme."
    ai_on.ai_on_selection()
    assert ai_on.sent[-1].startswith("Make it rhyme.")
    ai_on.run_saved_prompt()
    assert ai_on.said[-1] == "No saved prompts yet. Add one in AI, Manage Saved Prompts."
    ai_on._tools().saved_prompts = [SavedPrompt("Pirate", "Say it like a pirate.")]
    offered: list[Any] = []
    ai_on._tool_choose = lambda _t, _l, _h, rows: offered.extend(rows) or rows[0][0]
    ai_on.run_saved_prompt()
    assert offered == [("prompt:0", "Saved prompt: Pirate")]
    assert ai_on.sent[-1].startswith("Say it like a pirate.")


def test_the_result_window_offers_review_only_for_a_rewrite(inkwell) -> None:
    from quill.apps.inkwell_writing_windows import AiResultDialog

    for rewrite, expected in ((True, True), (False, False)):
        dialog = AiResultDialog(inkwell.frame, "Summarise", "Text", rewrite=rewrite)
        try:
            labels = [c.GetLabel() for c in dialog.GetChildren() if isinstance(c, wx.Button)]
            assert ("Review &Each Change..." in labels) is expected
            assert dialog.GetTitle() == "AI: Summarise"
        finally:
            dialog.Destroy()


def test_saved_prompts_are_added_edited_and_deleted(inkwell, quill_data_dir) -> None:
    answers = iter(["Pirate", "Say it like a pirate.", "Say it like a parrot."])

    def manage(dialog: Any, _title: str = "") -> int:
        dialog._ask = lambda *_a: next(answers)
        dialog.add()
        dialog.edit()
        assert [p.text for p in dialog.prompts] == ["Say it like a parrot."]
        return wx.ID_OK

    inkwell._show_modal_dialog = manage
    inkwell.manage_saved_prompts()
    assert _tools_file(quill_data_dir)["saved_prompts"] == [
        {"name": "Pirate", "text": "Say it like a parrot."}
    ]
    assert inkwell.said[-1] == "1 saved prompt."


def test_the_ai_menu_rows_reach_the_commands(inkwell) -> None:
    ran: list[str] = []
    inkwell.ai_on_selection = lambda: ran.append("selection")
    inkwell.run_saved_prompt = lambda: ran.append("prompt")
    inkwell.manage_saved_prompts = lambda: ran.append("prompts")
    inkwell.cmd_inkwell_ai_selection()
    inkwell.cmd_inkwell_run_prompt()
    inkwell.cmd_inkwell_prompts()
    assert ran == ["selection", "prompt", "prompts"]
    for command_id in ("inkwell.ai_selection", "inkwell.ai_prompt", "inkwell.ai_prompts"):
        assert inkwell.commands.get(command_id) is not None
