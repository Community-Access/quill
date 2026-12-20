"""Clipboard text is data in the editor's abbreviation command."""

from unittest.mock import Mock

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.ui import abbreviation_expansion_apply as apply
from quill.ui.main_frame_abbreviations import AbbreviationsMixin


@pytest.mark.parametrize("explicit", [False, True])
def test_typed_abbreviation_keeps_clipboard_literal(monkeypatch, explicit):
    clipboard = "😀 ${date} ${cursor} ${clipboard} ${year}"
    marker = "${cursor}" if explicit else ""
    template = "${clipboard}:" + marker + "[${clipboard}]"
    host = AbbreviationsMixin()
    host._pending_undo = None
    host.editor = Mock()
    host.editor.GetSelection.return_value = (3, 3)
    host.editor.GetInsertionPoint.return_value = 3
    host._abbreviation_library = AbbreviationLibrary(
        version=1,
        abbreviations=[Abbreviation(id="1", abbreviation="xx", expansion=template)],
    )
    host._get_clipboard_text_for_abbreviation = Mock(return_value=clipboard)
    commit = Mock()
    monkeypatch.setattr(apply, "apply_abbreviation_expansion", commit)
    assert host._expand_abbreviation_if_match("xx ")
    host._get_clipboard_text_for_abbreviation.assert_called_once_with()
    expected = clipboard + ":[" + clipboard + "] "
    assert commit.call_args.args[2] == expected
    assert commit.call_args.args[3] == (len(clipboard) + 1 if explicit else len(expected))
