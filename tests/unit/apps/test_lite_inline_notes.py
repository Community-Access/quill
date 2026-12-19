"""Inline notes in QUILL Lite: QUILL's six commands, shared, on QUILL's chords.

Every handler is *called* here (GATE-LITE-COVER): Add, Next, Previous, Speak,
Delete and List, for both kinds of note -- the private sidecar, and the note
written into a Markdown file as a ``quill-note`` comment, which is an ordinary
edit and so goes through the undo stack.
"""

from __future__ import annotations

import json

import pytest
import wx

from quill.core.inline_notes_file import parse_file_notes

DOC = "# Plan\n\nBack up the uploads folder.\n\n- [ ] Write the tests\n- [ ] Ship it\n"


def _markdown(win) -> None:
    win._language_override = "markdown"


@pytest.fixture
def note_dialog(monkeypatch):
    """Answer the note dialog: ``answers`` is a list of (action, text, in_file)."""
    calls: list[dict] = []
    answers: list[tuple[str, str, bool]] = []

    def fake(_wx, _parent, _show, **kwargs):
        calls.append(kwargs)
        return answers.pop(0) if answers else ("cancel", "", False)

    monkeypatch.setattr("quill.ui.inline_note_dialog.show_inline_note_dialog", fake)
    return calls, answers


def test_add_a_private_note_on_the_caret_line(lite_window, note_dialog) -> None:
    calls, answers = note_dialog
    win = lite_window(DOC, cursor=DOC.index("Back up"))
    answers.append(("save", "And the database.", False))

    win.cmd_add_inline_note()

    assert calls[0]["note_on"] == "Back up the uploads folder."
    assert win.control.GetValue() == DOC, "a private note never touches the file"
    assert [n.text for n in win._inline_notes] == ["And the database."]
    assert win.announcements[-1] == "Inline note added."


def test_add_a_note_into_a_markdown_file_is_an_edit(lite_window, note_dialog) -> None:
    calls, answers = note_dialog
    win = lite_window(DOC, cursor=DOC.index("Write the tests"))
    _markdown(win)
    answers.append(("save", "Use -- the real data.", True))

    win.cmd_add_inline_note()

    assert calls[0]["in_file_available"] is True
    text = win.control.GetValue()
    assert "  <!-- quill-note: Use -&#45; the real data. -->\n- [ ] Ship it" in text
    notes = parse_file_notes(text)
    assert [n.text for n in notes] == ["Use -- the real data."]
    assert win.modified is True
    win.control.Undo()
    assert win.control.GetValue() == DOC, "Ctrl+Z takes the note back"


def test_the_setting_decides_the_check_box_until_the_document_chooses(
    lite_window, note_dialog
) -> None:
    calls, answers = note_dialog
    win = lite_window(DOC, cursor=0)
    _markdown(win)
    win.app.settings.inline_notes_in_file = True
    answers.append(("save", "x", False))
    win.cmd_add_inline_note()
    assert calls[0]["in_file"] is True
    win.cmd_add_inline_note()  # cancelled: the document's last choice holds
    assert calls[1]["in_file"] is False
    assert win.announcements[-1] == "Add inline note cancelled"


def test_plain_documents_cannot_take_notes_in_the_file(lite_window, note_dialog) -> None:
    calls, answers = note_dialog
    win = lite_window(DOC, cursor=0)
    answers.append(("save", "kept private", True))
    win.cmd_add_inline_note()
    assert calls[0]["in_file_available"] is False
    assert win.control.GetValue() == DOC
    assert len(win._inline_notes) == 1


def _with_both_kinds(lite_window):
    text = DOC.replace("folder.\n", "folder.\n<!-- quill-note: in the file -->\n")
    win = lite_window(text, cursor=0)
    _markdown(win)
    from quill.core.inline_notes import make_inline_note

    start = text.index("Ship it")
    win._inline_notes = [make_inline_note("private one", text, start, start + 7)]
    return win, text


def test_next_and_previous_walk_both_kinds_and_wrap(lite_window) -> None:
    win, text = _with_both_kinds(lite_window)

    win.cmd_next_inline_note()
    assert win.control.GetInsertionPoint() == text.index("Back up")
    assert win.announcements[-1] == "Inline note 1 of 2: in the file"
    win.cmd_next_inline_note()
    assert win.announcements[-1] == "Inline note 2 of 2: private one"
    win.cmd_next_inline_note()
    assert win.announcements[-1].startswith("Inline note 1 of 2"), "wraps"
    win.cmd_previous_inline_note()
    assert win.announcements[-1] == "Inline note 2 of 2: private one"


def test_no_notes_is_said_plainly(lite_window) -> None:
    win = lite_window(DOC, cursor=0)
    for command in (
        lambda w: w.cmd_next_inline_note(),
        lambda w: w.cmd_previous_inline_note(),
        lambda w: w.cmd_speak_inline_note(),
        lambda w: w.cmd_delete_inline_note(),
        lambda w: w.cmd_list_inline_notes(),
    ):
        command(win)
        assert win.announcements[-1] == "No inline notes in this document"


def test_speak_says_the_note_and_twice_edits_it(lite_window, note_dialog) -> None:
    calls, answers = note_dialog
    win, text = _with_both_kinds(lite_window)
    win.control.SetInsertionPoint(text.index("Back up") + 2)

    win.cmd_speak_inline_note()
    assert win.announcements[-1] == "Inline note: in the file"
    answers.append(("save", "changed", False))
    win.cmd_speak_inline_note()
    assert calls[-1]["title"] == "Edit Inline Note"
    assert [n.text for n in parse_file_notes(win.control.GetValue())] == ["changed"]
    assert win.announcements[-1] == "Inline note updated."


def test_edit_delete_path_uses_the_shared_confirmation() -> None:
    from pathlib import Path

    source = Path("quill/ui/inline_notes_commands.py").read_text(encoding="utf-8")
    edit_block = source.split('if action == "delete":', 1)[1].split("if not body.strip()", 1)[0]
    assert "self._confirm_and_delete(row)" in edit_block


def test_delete_asks_and_no_keeps_the_note(lite_window, monkeypatch) -> None:
    win, text = _with_both_kinds(lite_window)
    win.control.SetInsertionPoint(text.index("Back up"))
    asked: list[str] = []
    monkeypatch.setattr(win, "_host_ask_yes_no", lambda m, _c: asked.append(m) or False)

    win.cmd_delete_inline_note()
    assert 'Delete the note "in the file"?' in asked[0]
    assert win.control.GetValue() == text

    monkeypatch.setattr(win, "_host_ask_yes_no", lambda _m, _c: True)
    win.cmd_delete_inline_note()
    assert "quill-note" not in win.control.GetValue()
    assert win.announcements[-1] == "Inline note deleted."


def test_list_goes_to_the_chosen_note(lite_window, monkeypatch) -> None:
    win, text = _with_both_kinds(lite_window)
    seen: dict = {}

    def fake_list(_wx, _parent, _show, host):
        rows = host.rows()
        seen["rows"] = [(r.text, r.line, r.kind_label()) for r in rows]
        return rows[1]

    monkeypatch.setattr("quill.ui.inline_notes_list_dialog.show_inline_notes_list", fake_list)
    win.cmd_list_inline_notes()

    assert seen["rows"] == [("in the file", 3, "In the file"), ("private one", 7, "Private")]
    assert win.control.GetInsertionPoint() == text.index("Ship it")


def test_list_remove_all_copy_and_export(lite_window, monkeypatch, fake_wx_dialog, tmp_path):
    win, _text = _with_both_kinds(lite_window)
    target = tmp_path / "notes.json"
    fake_wx_dialog("FileDialog", wx.ID_OK, GetPath=str(target), GetFilterIndex=1)
    monkeypatch.setattr(win, "_host_ask_yes_no", lambda _m, _c: True)

    def fake_list(_wx, _parent, _show, host):
        rows = host.rows()
        host.copy_all(rows)
        host.export(rows)
        assert host.remove_all() == 2
        assert host.rows() == []
        return None

    monkeypatch.setattr("quill.ui.inline_notes_list_dialog.show_inline_notes_list", fake_list)
    win.cmd_list_inline_notes()

    assert 'Note 1, line 3, on "Back up the uploads folder."' in win.control.clipboard
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert [n["note"] for n in payload["notes"]] == ["in the file", "private one"]
    assert "quill-note" not in win.control.GetValue()
    assert win._inline_notes == []
    assert "2 notes removed" in win.announcements


def test_export_confirms_the_normalized_existing_target(
    lite_window, monkeypatch, fake_wx_dialog, tmp_path
) -> None:
    win, _text = _with_both_kinds(lite_window)
    target = tmp_path / "notes.json"
    target.write_text("keep me", encoding="utf-8")
    fake_wx_dialog("FileDialog", wx.ID_OK, GetPath=str(tmp_path / "notes"), GetFilterIndex=1)
    asked: list[str] = []
    monkeypatch.setattr(win, "_host_ask_yes_no", lambda m, _c: asked.append(m) or False)

    def fake_list(_wx, _parent, _show, host):
        host.export(host.rows())
        return None

    monkeypatch.setattr("quill.ui.inline_notes_list_dialog.show_inline_notes_list", fake_list)
    win.cmd_list_inline_notes()
    assert target.read_text(encoding="utf-8") == "keep me"
    assert 'Replace the existing file "notes.json"' in asked[0]
    assert win.announcements[-1] == "Inline notes export cancelled."


def test_an_orphaned_note_is_listed_last_and_cannot_be_gone_to(lite_window, monkeypatch):
    from quill.core.inline_notes import InlineNote

    win = lite_window(DOC, cursor=0)
    win._inline_notes = [InlineNote("x", "orphan", "NOT HERE", "", "", 0, 0)]

    def fake_list(_wx, _parent, _show, host):
        rows = host.rows()
        assert rows[0].on_label() == "the text it was on is gone"
        return rows[0]

    monkeypatch.setattr("quill.ui.inline_notes_list_dialog.show_inline_notes_list", fake_list)
    win.cmd_list_inline_notes()
    assert win.announcements[-1] == "Nothing to go to: the text it was on is gone."


def test_private_notes_persist_per_file(lite_window, note_dialog, tmp_path) -> None:
    _calls, answers = note_dialog
    win = lite_window(DOC, cursor=0)
    win.path = tmp_path / "plan.md"
    answers.append(("save", "remember me", False))
    win.cmd_add_inline_note()

    again = lite_window(DOC, cursor=0)
    again.path = tmp_path / "plan.md"
    again.cmd_speak_inline_note()
    assert again.announcements[-1] == "Inline note: remember me"


# -- the cue on arriving at a noted line (2026-10-17) -------------------------- #


def _cue_recorder(win, monkeypatch, *, has_sound: bool = True) -> dict[str, list[str]]:
    heard: dict[str, list[str]] = {"sound": [], "braille": []}
    monkeypatch.setattr(win, "_host_cue", heard["sound"].append)
    monkeypatch.setattr(win, "_host_has_sound", lambda _event: has_sound)
    monkeypatch.setattr(win, "_host_braille", heard["braille"].append)
    return heard


def _caret_to(win, position: int) -> None:
    win.control.SetInsertionPoint(position)
    win.cue_inline_note_line()  # what DocumentFrame._on_caret_moved calls


def test_the_document_window_asks_on_every_caret_move() -> None:
    """The key-up and click handler is where the cue rides (lite_window.py)."""
    from types import SimpleNamespace

    from quill.apps.lite_window import DocumentFrame

    asked: list[str] = []
    window = SimpleNamespace(
        _touch_status=lambda: None,
        check_spelling_at_caret=lambda _code: None,
        announce_structure_at_caret=lambda: None,
        cue_inline_note_line=asked.append,
    )
    DocumentFrame._on_caret_moved(window, wx.KeyEvent(wx.wxEVT_KEY_UP))
    assert asked == ["inline_note_line"]


def _noted_window(lite_window):
    from quill.core.inline_notes import make_inline_note

    win = lite_window(DOC, cursor=0)
    line = DOC.index("Back up")
    win._set_sidecar_notes([make_inline_note("Check sizes.", DOC, line, line)])
    return win, line


def test_arriving_on_a_noted_line_plays_the_cue_once(lite_window, monkeypatch) -> None:
    win, line = _noted_window(lite_window)
    heard = _cue_recorder(win, monkeypatch)

    _caret_to(win, 2)
    assert heard["sound"] == []
    _caret_to(win, line)
    assert heard["sound"] == ["inline_note_line"]
    assert heard["braille"] == ["note"], "braille gets the word when the cue is a tone"
    _caret_to(win, line + 5)  # moving along the same line
    _caret_to(win, line + 12)
    assert heard["sound"] == ["inline_note_line"]
    assert "note" not in win.announcements


def test_speech_says_note_and_off_says_nothing(lite_window, monkeypatch) -> None:
    win, line = _noted_window(lite_window)
    heard = _cue_recorder(win, monkeypatch)
    win.app.settings.inline_note_line_cue = "speech"
    _caret_to(win, line)
    assert win.announcements[-1] == "note" and heard["sound"] == []

    win.app.settings.inline_note_line_cue = "off"
    _caret_to(win, 0)
    _caret_to(win, line)
    assert win.announcements.count("note") == 1


def test_a_sound_with_no_clip_says_the_word(lite_window, monkeypatch) -> None:
    win, line = _noted_window(lite_window)
    heard = _cue_recorder(win, monkeypatch, has_sound=False)
    _caret_to(win, line)
    assert heard["sound"] == [] and win.announcements[-1] == "note"


def test_a_note_in_the_file_cues_and_next_note_does_not_double_up(
    lite_window, monkeypatch, note_dialog
) -> None:
    _calls, answers = note_dialog
    win = lite_window(DOC, cursor=DOC.index("Write the tests"))
    _markdown(win)
    answers.append(("save", "Use real data.", True))
    win.cmd_add_inline_note()
    heard = _cue_recorder(win, monkeypatch)
    _caret_to(win, 0)
    win.cmd_next_inline_note()  # says the note itself
    _caret_to(win, win.control.GetInsertionPoint())
    assert heard["sound"] == []
    _caret_to(win, 0)
    _caret_to(win, win.control.GetValue().index("Write the tests") + 3)
    assert heard["sound"] == ["inline_note_line"]


def test_retry_private_note_keeps_the_text(lite_window, note_dialog, monkeypatch, tmp_path):
    from quill.core import inline_notes

    win = lite_window(DOC, cursor=0)
    win.path = tmp_path / "plan.md"
    vault = inline_notes.InlineNoteVault(path=tmp_path / "notes.json")
    win._inline_note_vault = vault
    calls, answers = note_dialog
    answers.extend([("save", "keep this", False)] * 2)
    write = inline_notes.write_json_atomic
    attempts = []

    def retry(*args, **kwargs):
        attempts.append(1)
        if len(attempts) == 1:
            raise OSError("full")
        return write(*args, **kwargs)

    monkeypatch.setattr(inline_notes, "write_json_atomic", retry)
    win.cmd_add_inline_note()
    assert calls[1]["initial"] == "keep this"
    assert [
        n.text
        for n in inline_notes.InlineNoteVault.load(vault.path).notes_for(vault.key_for(win.path))
    ] == ["keep this"]
    assert win.announcements.count("Inline note added.") == 1
    assert win.control.GetValue() == DOC


def test_typing_does_not_rescan_the_document_for_notes(lite_window, monkeypatch) -> None:
    """#4516: every typed character changed the length, invalidated the noted
    stretches and re-read and re-scanned the whole document from the caret
    cue. An edit now only marks them stale; the first plain move rescans once."""
    import quill.ui.inline_notes_commands as commands

    win, line = _noted_window(lite_window)
    heard = _cue_recorder(win, monkeypatch)
    scans: list[int] = []
    real_collect = commands.collect_rows

    def counting_collect(*args, **kwargs):
        scans.append(1)
        return real_collect(*args, **kwargs)

    monkeypatch.setattr(commands, "collect_rows", counting_collect)
    _caret_to(win, 2)
    assert scans == [1]

    for _ in range(5):  # five typed characters on the first line
        win.control.WriteText("x")
        win.doc_text.invalidate()  # the window's text hook (DocumentFrame._on_text)
        win.cue_inline_note_line()  # the key-up after each one
    win.cue_inline_note_line()  # a modifier key-up: nothing moved
    assert scans == [1], "the document was re-scanned while typing"
    assert heard["sound"] == []

    line += 5  # the noted line moved down by what was typed
    _caret_to(win, line)
    assert scans == [1, 1], "the first plain move rescans once"
    assert heard["sound"] == ["inline_note_line"], "arriving still cues after typing"
    _caret_to(win, line + 4)
    assert scans == [1, 1] and heard["sound"] == ["inline_note_line"]

    # A same-length edit is still seen: overtype the line's first letter.
    _caret_to(win, 0)
    win.control.Replace(0, 1, "%")
    win.doc_text.invalidate()
    win.cue_inline_note_line()
    _caret_to(win, line)
    assert len(scans) == 3
    assert heard["sound"] == ["inline_note_line"] * 2
