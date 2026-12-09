"""Decorative pictures and purpose-aware alternative text, everywhere the family writes it.

A decorative picture's alternative text is empty on purpose (``alt=""``), so a
screen reader skips it; a *missing* alt is the opposite, read as the file name.
The purpose is chosen once and carried through: the tag, the browser page,
Copy, Save with description, the AI question (never asked) and a Scan page.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import wx
from PIL import Image

from quill.core.ai import picture_tag as pt
from quill.core.ai import reviewed_picture_alt as alt

DRAFTS = {
    "Concise": "Holly",
    "Short": "A sprig of holly.",
    "Medium": "A sprig of holly with two red berries.",
    "Long / extended description": "A sprig of holly.\nTwo red berries and three leaves.",
}


def picture(folder: Path) -> Path:
    path = folder / "holly.png"
    Image.new("RGB", (1200, 600), "darkgreen").save(path)
    return path


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


# --------------------------------------------------------------------------- #
# core


def test_purposes_are_the_w3c_five_in_its_order():
    assert list(alt.PURPOSES) == [
        "Informative",
        "Decorative",
        "Functional",
        "Image of text",
        "Complex",
    ]


@pytest.mark.parametrize(
    ("purpose", "words"),
    [
        ("Functional", "what it does or where it goes"),
        ("Image of text", "exactly as written"),
        ("Complex", "data or detail"),
        ("Informative", "Never begin with 'image of'"),
    ],
)
def test_each_purpose_steers_the_question(purpose, words):
    assert words in alt.alt_prompt(purpose, "")


def test_a_decorative_picture_can_never_be_asked_about():
    with pytest.raises(ValueError, match="never sent"):
        alt.alt_prompt("decorative", "")


def test_an_unknown_purpose_is_informative():
    assert alt.known_purpose("image OF text") == "Image of text"
    assert alt.known_purpose("banner") == "Informative"
    assert alt.known_purpose(None) == "Informative"


def test_a_decorative_tag_is_empty_alt_and_never_a_figure():
    choice = pt.TagChoice("Holly", "A long caption.", 0, True, decorative=True)
    tag = pt.picture_tag("holly.png", (1200, 600), choice)
    assert 'alt=""' in tag and "<figure>" not in tag and "Holly" not in tag


def test_an_empty_alt_that_is_not_decorative_is_still_written_as_empty():
    tag = pt.picture_tag("x.png", (10, 10), pt.TagChoice(""))
    assert 'alt=""' in tag  # never a missing attribute


def test_the_browser_page_says_why_the_alt_is_empty(tmp_path):
    page = pt.viewing_page(picture(tmp_path), "", "", '<img alt="">', decorative=True)
    assert "decorative" in page and 'alt=""' in page and "None written yet" not in page


# --------------------------------------------------------------------------- #
# the Picture tag window


def open_tag_window(parent, tmp_path, monkeypatch, **kwargs):
    from quill.ui.picture_tag_dialog import PictureTagDialog

    questions: list[str] = []
    spoken: list[str] = []
    copied: list[str] = []
    monkeypatch.setattr(
        "quill.ui.say_commands.set_clipboard_text", lambda t: copied.append(t) or True
    )

    def ask(question, answered, _failed):
        questions.append(question)
        answered(json.dumps(DRAFTS))

    dialog = PictureTagDialog(parent, picture(tmp_path), ask=ask, announce=spoken.append, **kwargs)
    return dialog, questions, spoken, copied


def choose(dialog, purpose, settle=True):
    dialog.purpose.SetStringSelection(purpose)
    dialog._on_purpose(None)
    if settle:  # the half second's rest, without waiting for it
        dialog._settle.Stop()
        dialog.purpose_settled()


def test_choosing_decorative_empties_the_tag_and_keeps_the_words(
    parent, tmp_path, monkeypatch, wx_call_after
):
    wx_call_after()
    dialog, questions, spoken, copied = open_tag_window(parent, tmp_path, monkeypatch)
    try:
        assert dialog.alt.GetValue() == DRAFTS["Short"]
        choose(dialog, "Decorative")
        assert 'alt=""' in dialog.tag.GetValue()
        # Read only, not disabled: the kept words stay reachable with Tab.
        assert dialog.alt.IsEnabled() and not dialog.alt.IsEditable()
        assert dialog.length.IsEnabled() and not dialog.again.IsEnabled()
        assert dialog.note.IsShown()
        assert spoken[-1] == alt.DECORATIVE_NOTE and '"' not in spoken[-1]
        dialog.request_drafts()  # never sent
        assert len(questions) == 1
        dialog.copy_alt()
        assert copied == [] and "empty on purpose" in spoken[-1]
        dialog.save_described()
        assert "Nothing was saved" in spoken[-1]
        choose(dialog, "Informative")  # the words come back
        assert 'alt="A sprig of holly."' in dialog.tag.GetValue()
        dialog.copy_alt()
        assert copied == [DRAFTS["Short"]]
    finally:
        dialog.Destroy()


def test_opened_as_decorative_nothing_is_asked(parent, tmp_path, monkeypatch, wx_call_after):
    wx_call_after()
    dialog, questions, _spoken, _copied = open_tag_window(
        parent, tmp_path, monkeypatch, purpose="Decorative"
    )
    try:
        assert questions == []
        assert 'alt=""' in dialog.tag.GetValue()
    finally:
        dialog.Destroy()


def test_complex_picks_long_and_try_again_asks_for_the_purpose_with_its_context(
    parent, tmp_path, monkeypatch, wx_call_after
):
    wx_call_after()
    dialog, questions, spoken, _copied = open_tag_window(parent, tmp_path, monkeypatch)
    try:
        choose(dialog, "Complex")
        assert dialog.length.GetStringSelection() == "Long"
        assert dialog.tag.GetValue().startswith("<figure>")
        assert "Try again" in spoken[-1]  # drafts were for Informative
        dialog.context.SetValue("A chart in the December newsletter")
        dialog.request_drafts()
        assert questions[-1] == pt.drafts_question("A chart in the December newsletter", "Complex")
        choose(dialog, "Image of text")
        assert dialog.length.GetStringSelection() == "Short"
    finally:
        dialog.Destroy()


def test_the_browser_page_is_told_the_picture_is_decorative(
    parent, tmp_path, monkeypatch, wx_call_after
):
    import quill.ui.picture_tag_dialog as ptd

    wx_call_after()
    seen = {}
    monkeypatch.setattr(
        ptd, "view_in_browser", lambda *a, **k: seen.update(k) or "Opened the picture."
    )
    dialog, *_ = open_tag_window(parent, tmp_path, monkeypatch)
    try:
        choose(dialog, "Decorative")
        dialog.open_page()
        assert seen == {"decorative": True}
    finally:
        dialog.Destroy()


def test_arrowing_past_decorative_and_complex_does_nothing_until_it_rests(
    parent, tmp_path, monkeypatch, wx_call_after
):
    """A closed choice fires on every arrow press (accessibility review, 2026-12-09)."""
    wx_call_after()
    dialog, _questions, spoken, _copied = open_tag_window(parent, tmp_path, monkeypatch)
    try:
        before = list(spoken)
        for purpose in ("Decorative", "Functional", "Image of text", "Complex"):
            choose(dialog, purpose, settle=False)
        assert spoken == before and dialog.length.GetStringSelection() == "Short"
        choose(dialog, "Informative")  # rests where it started: nothing to say
        assert spoken == before
    finally:
        dialog.Destroy()
