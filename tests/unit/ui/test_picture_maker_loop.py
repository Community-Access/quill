"""The Picture Maker loop shared by Scan, Studio, QUILLPress and QUILL.

Make or open a picture, have it checked, change it, check again; then the web
tag with Short, Medium or Long alternative text (Try again for new drafts), a
local page to view it, and a copy with its words written inside. Synthetic
pictures and stand-in AI only; nothing reaches a network.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx
from PIL import Image

from quill.core.ai import picture_maker as pm
from quill.core.ai import picture_tag as pt
from quill.io.picture_metadata import DescribedCopyError, write_accessible_copy

DRAFTS = {
    "Concise": "Mrs. Claus",
    "Short": "Mrs. Claus waves from Santa's sleigh.",
    "Medium": "Mrs. Claus waves from the sleigh above a snowy village at night.",
    "Long / extended description": "A watercolour card.\nMrs. Claus waves; Santa holds the reins.",
}


def picture(folder: Path, name: str = "card.png", size=(1600, 900)) -> Path:
    path = folder / name
    Image.new("RGB", size, "navy").save(path)
    return path


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


# --------------------------------------------------------------------------- #
# core: the tag, the page and the questions


def test_the_tag_keeps_proportion_and_shrinks_on_small_screens():
    tag = pt.picture_tag("card.png", (1600, 900), pt.TagChoice('A "red" sleigh', width=800))
    assert 'alt="A &quot;red&quot; sleigh"' in tag
    assert 'width="800" height="450"' in tag and pt.SHRINK_STYLE in tag
    actual = pt.picture_tag("card.png", (1600, 900), pt.TagChoice("x", width=0, shrink=False))
    assert 'width="1600" height="900"' in actual and "style=" not in actual


def test_a_long_description_is_a_caption_with_its_paragraphs_and_never_a_repeat():
    long_tag = pt.picture_tag(
        "card.png", (10, 10), pt.TagChoice("Short words.", "First part.\nSecond part.")
    )
    assert long_tag.startswith("<figure>")
    assert "<figcaption><p>First part.</p><p>Second part.</p></figcaption>" in long_tag
    same = pt.picture_tag("card.png", (10, 10), pt.TagChoice("Same words.", "Same words."))
    assert same.startswith("<img")


def test_the_verdict_is_read_from_its_own_last_line():
    assert pm.check_verdict("It shows Santa.\n\nVerdict: No") == ("No", "It shows Santa.")
    assert pm.check_verdict("**Verdict:** Partly.")[0] == "Partly"
    assert pm.check_verdict("Just words.") == ("", "Just words.")


def test_drafts_are_read_as_short_medium_and_long():
    drafts = pt.read_drafts(json.dumps(DRAFTS))
    assert list(drafts) == ["Short", "Medium", "Long"]
    assert drafts["Long"].startswith("A watercolour card.")
    with pytest.raises(ValueError):
        pt.read_drafts("not json")


def test_the_viewing_page_always_names_the_picture_and_wraps_long_lines(tmp_path):
    page = pt.viewing_page(picture(tmp_path), "", "", "<img src=x>")
    assert "<main>" in page and 'name="viewport"' in page
    assert "card.png (no alternative text written yet)" in page
    assert "overflow-wrap:anywhere" in page and "<pre><code>&lt;img" in page


def test_the_check_question_asks_yes_partly_or_no_and_what_it_shows():
    question = pm.check_question("remove the mustache")
    assert "Verdict: Yes, Verdict: Partly or Verdict: No" in question
    assert pm.check_question("x").index("describe") < pm.check_question("x").index("Verdict")
    assert '"remove the mustache"' in pm.check_question("  remove   the mustache ")
    assert pm.check_question("").startswith("What is in this picture?")


# --------------------------------------------------------------------------- #
# core: changing a file and writing words into a copy


def test_only_openai_changes_a_picture_and_the_original_is_kept(tmp_path):
    source = picture(tmp_path)
    before = source.read_bytes()
    gemini = SimpleNamespace(image_provider="gemini", api_key="k", model="m")
    with pytest.raises(pm.ImageGenerationError, match="OpenAI"):
        pm.revise_picture_file(gemini, source, "darker", tmp_path / "out")

    def edit(provider, key, png, change, *, model):
        assert provider == "openai" and change == "darker" and png.startswith(b"\x89PNG")
        out = tmp_path / "edited.png"
        Image.new("RGB", (8, 8), "black").save(out)
        return out.read_bytes()

    openai = SimpleNamespace(image_provider="openai", api_key="k", model="gpt-image-2.6-flare")
    changed = pm.revise_picture_file(openai, source, "darker", tmp_path / "out", edit=edit)
    assert changed.name == "card - changed.png" and changed.is_file()
    assert source.read_bytes() == before


def test_a_copy_carries_its_alt_text_and_description_for_phones(tmp_path):
    source = picture(tmp_path, size=(40, 30))
    before = source.read_bytes()
    for name in ("card - described.jpg", "card - described.png"):
        saved = write_accessible_copy(source, tmp_path / name, "Mrs. Claus waves.", "Long card.")
        data = saved.read_bytes()
        assert b"AltTextAccessibility" in data and b"dc:description" in data
        assert data.count(b"<x:xmpmeta") == 1  # one packet, not two
    with Image.open(tmp_path / "card - described.jpg") as jpeg:
        assert jpeg.getexif().get(270).startswith("Mrs. Claus waves.")
    assert source.read_bytes() == before
    with pytest.raises(DescribedCopyError, match="alternative text"):
        write_accessible_copy(source, tmp_path / "x.jpg", "   ")
    # Never over the picture itself: the copy takes a free name beside it.
    beside = write_accessible_copy(source, source, "words")
    assert beside != source and source.read_bytes() == before


# --------------------------------------------------------------------------- #
# the window


def test_a_picture_brought_in_is_described_and_every_new_version_is_checked(
    parent, tmp_path, wx_call_after
):
    from quill.ui.studio_picture_maker import PictureMakerDialog

    wx_call_after()
    asked: list[tuple[Path, str]] = []
    pending = []

    def check(path, question, answered, failed):
        asked.append((Path(path), question))
        pending.append(answered)

    def revise(source, words, lifetime, done, failed):
        done(picture(tmp_path, "v2.png"), f"Changed: {words}")

    start = picture(tmp_path, "page.png")
    dialog = PictureMakerDialog(
        parent,
        request=lambda *a, **k: None,
        make_video=None,
        announce=lambda _t: None,
        revise=revise,
        check=check,
        start=start,
    )
    try:
        assert asked[0] == (start, pm.check_question(""))
        pending.pop()("Yes. A navy page.")
        assert "AI check: Yes. A navy page." in dialog.versions[0][1]
        dialog.list.SetSelection(0)
        dialog.words.SetValue("remove the mustache")
        dialog._on_make(None, revision=True)
        assert len(dialog.versions) == 2
        assert asked[-1][1] == pm.check_question("remove the mustache")
        pending.pop()("Her face is clean-shaven.\n\nVerdict: Yes")
        assert dialog.versions[1][1].endswith("AI check: Yes. Her face is clean-shaven.")
        # Open a picture: a file becomes a version and is described too.
        assert dialog.add_picture_file(picture(tmp_path, "mine.png"))
        assert len(dialog.versions) == 3 and asked[-1][1] == pm.check_question("")
    finally:
        dialog.Destroy()


def test_the_tag_window_drafts_tries_again_and_writes_a_figure_for_long(
    parent, tmp_path, wx_call_after, monkeypatch
):
    from quill.ui.picture_tag_dialog import PictureTagDialog

    wx_call_after()
    questions = []
    copied = []
    monkeypatch.setattr(
        "quill.ui.say_commands.set_clipboard_text", lambda t: copied.append(t) or True
    )

    def ask(question, answered, failed):
        questions.append(question)
        answered(json.dumps(DRAFTS))

    spoken: list[str] = []
    dialog = PictureTagDialog(parent, picture(tmp_path), ask=ask, announce=spoken.append)
    try:
        assert questions == [pt.drafts_question()]  # asked on opening
        assert dialog.alt.GetValue() == DRAFTS["Short"]
        assert 'alt="Mrs. Claus waves from Santa' in dialog.tag.GetValue()
        dialog.again.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId))
        dialog.request_drafts()
        assert len(questions) >= 2  # Try again asks afresh
        dialog.length.SetSelection(2)
        dialog._on_length(None)
        assert dialog.tag.GetValue().startswith("<figure>")
        dialog.width.SetSelection(dialog.widths.index(800))
        dialog.refresh_tag()
        assert 'width="800" height="450"' in dialog.tag.GetValue()
        dialog.copy(dialog.tag.GetValue(), "Tag")
        assert copied and copied[0].startswith("<figure>") and "Tag copied." in spoken
    finally:
        dialog.Destroy()


def test_unreadable_drafts_say_so_and_leave_the_words_editable(parent, tmp_path):
    from quill.ui.picture_tag_dialog import PictureTagDialog

    spoken: list[str] = []
    dialog = PictureTagDialog(parent, picture(tmp_path), ask=None, announce=spoken.append)
    try:
        dialog._answered("not json")
        assert "could not be read" in spoken[-1]
        dialog.alt.SetValue("My own words.")
        assert 'alt="My own words."' in dialog.tag.GetValue()
        dialog._failed("No key.")
        assert spoken[-1] == "No alternative text: No key."
    finally:
        dialog.Destroy()


# --------------------------------------------------------------------------- #
# Scan's adapter


class ScanHost:
    def __init__(self, tmp_path):
        from quill.apps.scan_picture_maker import ScanPictureMaker

        class Host(ScanPictureMaker):
            pass

        self.host = Host()
        self.host.busy = False
        self.host.said = []
        self.host.say = self.host.said.append
        self.host.worker = lambda task, callback: pytest.fail("Nothing may be sent")


def test_scan_refuses_a_change_without_openai_and_a_declined_make(tmp_path, monkeypatch):
    import quill.apps.scan_picture_maker as spm

    host = ScanHost(tmp_path).host
    gemini = SimpleNamespace(image_provider="gemini", can_make_transparent=False)
    monkeypatch.setattr(spm.ScanPictureMaker, "picture_connection", lambda self: gemini)
    failed: list[str] = []
    host._change(picture(tmp_path), "darker", None, None, failed.append)
    assert failed == [spm.NO_EDIT]
    monkeypatch.setattr(spm, "confirm_ai_send", lambda *a, **k: False)  # Don't send
    monkeypatch.setattr(pm, "consent_message", lambda connection: "Send?")
    host._make(["A card"], "1024x1024", lambda *a: pytest.fail("made"), failed.append)
    assert failed[-1] == "Nothing was sent."


def test_scan_says_how_to_get_ffmpeg_before_making_a_video(tmp_path, monkeypatch):
    import quill.apps.scan_picture_maker as spm
    from quill.core.speech import ffmpeg

    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: None)
    host = ScanHost(tmp_path).host
    host.make_picture_video(picture(tmp_path))
    assert host.said == [spm.NO_FFMPEG]


class _Done:
    def __init__(self, task):
        self._error = self._value = None
        try:
            self._value = task()
        except Exception as error:  # noqa: BLE001 - the host reads it back
            self._error = error

    def exception(self):
        return self._error

    def result(self):
        return self._value


def _video_host(tmp_path, monkeypatch, make):
    import quill.apps.scan_picture_maker as spm
    from quill.core.speech import ffmpeg
    from quill.platform.windows import picture_video_maker
    from quill.ui import studio_picture_video

    plan = SimpleNamespace(output=tmp_path / "card.mp4")

    class FakeDialog:
        def __init__(self, *args, **kwargs):
            pass

        def GetTitle(self):
            return "Make a video"

        def build_plan(self):
            return plan

        def Destroy(self):
            pass

    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg.exe")
    monkeypatch.setattr(studio_picture_video, "PictureVideoDialog", FakeDialog)
    monkeypatch.setattr(spm, "show_modal_dialog", lambda dialog, title: wx.ID_OK)
    monkeypatch.setattr(picture_video_maker, "make_picture_video", make)
    host = ScanHost(tmp_path).host
    host.ocr_cancel = None
    host.finish = lambda message: (setattr(host, "busy", False), host.said.append(message))
    host.worker = lambda task, callback: callback(_Done(task))
    return host


def test_scan_cancelling_a_picture_video_stops_it_and_says_so(tmp_path, monkeypatch):
    seen = {}

    def make(ffmpeg, plan, token):
        seen["busy"] = host.busy
        seen["cancel_offered"] = host.ocr_cancel is not None
        host.ocr_cancel.set()  # What Escape does
        token.raise_if_cancelled()
        pytest.fail("the encoder was not stopped")

    host = _video_host(tmp_path, monkeypatch, make)
    host.make_picture_video(picture(tmp_path))
    assert seen == {"busy": True, "cancel_offered": True}
    assert host.said[-1] == "Making the video was cancelled."
    assert host.ocr_cancel is None and host.busy is False


def test_scan_picture_video_failure_and_success_stay_distinct(tmp_path, monkeypatch):
    def broken(ffmpeg, plan, token):
        raise RuntimeError("disk full")

    host = _video_host(tmp_path, monkeypatch, broken)
    host.make_picture_video(picture(tmp_path))
    assert host.said[-1] == "The video could not be made: disk full"
    assert host.ocr_cancel is None and host.busy is False

    def fine(ffmpeg, plan, token):
        assert not token.is_cancelled()
        return SimpleNamespace(sentence="The video checks out.")

    host = _video_host(tmp_path, monkeypatch, fine)
    host.make_picture_video(picture(tmp_path))
    assert host.said[-1] == "The video checks out. Saved as card.mp4."


def test_save_as_writes_the_checked_description_into_the_copy(tmp_path):
    from quill.ui.picture_maker_keep import CHECK_MARK, described_words, save_with_words

    source = picture(tmp_path, size=(40, 30))
    text = f"Asked for: a card{CHECK_MARK}Yes. A sleigh over a village. Two people wave."
    assert described_words(text) == (
        "A sleigh over a village.",
        "A sleigh over a village. Two people wave.",
    )
    said = save_with_words(source, tmp_path / "out.jpg", text)
    assert said == "Saved out.jpg, with its description inside."
    data = (tmp_path / "out.jpg").read_bytes()
    assert b"AltTextAccessibility" in data and b"A sleigh over a village." in data
    plain = save_with_words(source, tmp_path / "plain.png", "Asked for: a card")
    assert "no description yet" in plain and (tmp_path / "plain.png").is_file()


def test_a_first_sentence_is_not_cut_short_by_a_title():
    assert pm.first_sentence("Mrs. Claus is clean-shaven. Santa waves.") == (
        "Mrs. Claus is clean-shaven."
    )
    assert pm.first_sentence("Dr. Who waves! Then more.") == "Dr. Who waves!"
    assert pm.first_sentence("No full stop") == "No full stop"


def test_scan_opens_the_window_without_a_picture_making_key(tmp_path, monkeypatch):
    """Bringing a picture in needs no OpenAI or Gemini key; only Make and Revise do."""
    import quill.apps.scan_picture_maker as spm
    from quill.core.ai import picture_maker as core

    host = ScanHost(tmp_path).host
    host.page_list = SimpleNamespace(SetFocus=lambda: None)
    opened = []
    monkeypatch.setattr(spm.ScanPictureMaker, "_picture_ai_on", lambda self: True)
    monkeypatch.setattr("quill.apps.scan_revise.own_key_route", lambda *_: (True, "claude"))
    monkeypatch.setattr(core, "picture_connection", lambda **k: core.NEEDS_OWN_PICTURE_KEY)
    monkeypatch.setattr(
        "quill.ui.studio_picture_maker.open_picture_maker", lambda *a, **k: opened.append(k)
    )
    host.open_picture_maker()
    assert len(opened) == 1 and host.said == []  # opened, and nothing said yet
    failed: list[str] = []
    host._make(["A card"], "square", lambda *a: pytest.fail("made"), failed.append)
    assert host.said == [core.NEEDS_OWN_PICTURE_KEY] and failed == ["Nothing was sent."]


def test_safe_mode_or_ai_off_still_opens_nothing(tmp_path, monkeypatch):
    import quill.apps.scan_picture_maker as spm

    host = ScanHost(tmp_path).host
    monkeypatch.setattr(spm.ScanPictureMaker, "_picture_ai_on", lambda self: False)
    monkeypatch.setattr(
        "quill.ui.studio_picture_maker.open_picture_maker", lambda *a, **k: pytest.fail("opened")
    )
    host.open_picture_maker()
    assert host.said == [spm.OFF]


def test_scan_reads_its_own_ai_choice_not_the_editors(monkeypatch):
    """Gemini chosen and signed in to in Scan, with Auto as the connection: the
    Picture Maker once read the QUILL editor's settings instead, found its OpenAI
    default with no key, and said no picture key was saved (2026-12-08)."""
    from quill.apps import scan_revise
    from quill.core.ai import picture_maker as core

    def never(*_a, **_k):
        raise AssertionError("the editor's settings were read")

    monkeypatch.setattr("quill.core.settings.load_settings", never)
    scan_service = SimpleNamespace(own_key_ready=True, own_key_provider="gemini", connection="auto")
    frame = SimpleNamespace(_ai_service=lambda: scan_service)
    assert scan_revise.own_key_route(frame) == (True, "gemini")

    monkeypatch.setattr(core, "_key_for", lambda provider: "k" if provider == "gemini" else "")
    ready, provider = scan_revise.own_key_route(frame)
    connection = core.picture_connection(
        own_key_provider=provider if ready else "", follows_choice=True
    )
    assert isinstance(connection, core.PictureConnection)
    assert connection.provider_label == "Google Gemini"


def test_scan_without_a_picture_key_still_says_why(monkeypatch):
    from quill.apps import scan_revise
    from quill.core.ai import picture_maker as core

    frame = SimpleNamespace(
        _ai_service=lambda: SimpleNamespace(
            connection="auto", own_key_ready=False, own_key_provider="claude"
        )
    )
    ready, provider = scan_revise.own_key_route(frame)
    assert (ready, provider) == (False, "")
    assert (
        core.picture_connection(own_key_provider=provider if ready else "", follows_choice=True)
        == core.NEEDS_OWN_PICTURE_KEY
    )


@pytest.mark.parametrize(
    ("connection", "ready", "active", "expected"),
    [
        ("auto", True, False, "gemini"),  # Auto with a saved key: the key makes pictures
        ("auto", False, False, ""),  # Auto with no key: nothing to make pictures with
        ("own_key", True, True, "gemini"),  # My own key, chosen and saved
        ("free", True, False, ""),  # another connection chosen on purpose: left as chosen
        ("chatgpt", True, False, ""),
    ],
)
def test_one_rule_for_when_pictures_may_use_the_own_key(connection, ready, active, expected):
    """Scan, Studio and QUILLPress all ask this one function (wordpress_picture_ai)."""
    from quill.apps import scan_revise
    from quill.ui.wordpress_picture_ai import own_key_provider

    service = SimpleNamespace(
        connection=connection,
        own_key_ready=ready,
        own_key_active=active,
        own_key_provider="gemini",
    )
    host = SimpleNamespace(_ai_service=lambda: service)
    assert own_key_provider(host) == expected
    assert scan_revise.own_key_route(host) == (bool(expected), expected)
