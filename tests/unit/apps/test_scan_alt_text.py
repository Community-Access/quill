"""Scan alternative text for a selected page image (#4032), with synthetic pages only."""

import base64
import io
import json
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, PngImagePlugin

from quill.core.ai import reviewed_picture_alt as core_alt
from quill.io.scanning.alt_text import (
    FIELDS,
    keep_drafts,
    needs_review,
    page_drafts,
    page_picture,
)
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session, write_session

SUGGESTED = {length: f"Suggested {length}" for length in core_alt.LENGTHS}


def synthetic_page(tmp_path: Path, size=(40, 20), **fields) -> ScanPage:
    image = tmp_path / "page-1.png"
    info = PngImagePlugin.PngInfo()
    info.add_text("Comment", "private source path C:/scans/page.png")
    Image.new("RGB", size, "teal").save(image, pnginfo=info)
    return ScanPage(image, **fields)


def test_lengths_match_the_shared_dialog():
    assert list(FIELDS) == list(core_alt.LENGTHS)


def test_picture_is_versioned_rotated_bounded_and_metadata_free(tmp_path):
    page = synthetic_page(tmp_path, size=(3000, 1000))
    before = page.image.read_bytes()
    picture, size = page_picture(page.image, 1)
    assert size == (683, 2048)
    assert page_picture(page.image, 1)[0].version == picture.version
    assert page_picture(page.image, 0)[0].version != picture.version
    with Image.open(io.BytesIO(picture.encoded)) as reviewed:
        assert reviewed.size == size and not reviewed.info
    assert page.image.read_bytes() == before


def test_existing_text_preserved_until_explicitly_changed(tmp_path):
    page = synthetic_page(tmp_path, alt_short="Existing words", alt_version="old")
    drafts = page_drafts(page)
    assert drafts["Short"] == "Existing words" and needs_review(page, "new")
    assert not keep_drafts(page, drafts, "new")
    assert page.alt_version == "old" and needs_review(page, "new")
    drafts["Concise"] = "Map"
    assert keep_drafts(page, drafts, "new")
    assert (page.alt_concise, page.alt_short, page.alt_version) == ("Map", "Existing words", "new")
    assert not needs_review(page, "new")


def test_every_length_persists_per_page_in_a_session(tmp_path):
    first = synthetic_page(tmp_path)
    second = ScanPage(first.image)
    keep_drafts(first, dict(zip(FIELDS, "ABCD", strict=True)), "v1")
    keep_drafts(second, {"Medium": "Only medium"}, "v2")
    target = tmp_path / "document.qscan"
    write_session(target, [first, second], 0)
    restore = tmp_path / "restore"
    restore.mkdir()
    pages, _ = read_session(target, restore)
    assert page_drafts(pages[0]) == {
        **dict(zip(FIELDS, "ABCD", strict=True)),
        "Purpose": "Informative",
    }
    assert pages[0].alt_version == "v1"
    assert page_drafts(pages[1])["Medium"] == "Only medium" and pages[1].alt_version == "v2"


def test_older_session_without_new_lengths_still_opens(tmp_path):
    page = synthetic_page(tmp_path, alt_short="Short words")
    target = tmp_path / "document.qscan"
    write_session(target, [page], 0)
    import zipfile

    with zipfile.ZipFile(target) as archive:
        data = json.loads(archive.read("document.json"))
        image = archive.read("pages/0.png")
    del data["pages"][0]["alternatives"]
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("document.json", json.dumps(data))
        archive.writestr("pages/0.png", image)
    restore = tmp_path / "restore"
    restore.mkdir()
    pages, _ = read_session(target, restore)
    assert pages[0].alt_short == "Short words" and pages[0].alt_concise == ""


# -- the shared dialog hosted by Scan ------------------------------------------ #


@pytest.fixture
def scan(wx_app, tmp_path, monkeypatch):
    import wx

    from quill.apps.scan_alt_text import ScanAltText

    class Window(ScanAltText, wx.Frame):
        def __init__(self, page):
            wx.Frame.__init__(self, None)
            self.pages, self.current, self.busy, self.unsaved, self.said = [page], page, 0, 0, []

        def say(self, message):
            self.said.append(message)

        _announce = say

        def worker(self, task, callback):
            future = Future()
            try:
                future.set_result(task())
            except Exception as error:  # noqa: BLE001 - delivered like the pool does
                future.set_exception(error)
            callback(future)

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    window = Window(synthetic_page(tmp_path, alt_short="Existing words"))
    yield window
    window.Destroy()


@pytest.fixture
def egress(monkeypatch):
    from quill.core.ai import own_key

    sent = []

    def post(endpoint, headers, body, provider, **kwargs):
        sent.append((endpoint, json.loads(body)))
        return json.dumps(SUGGESTED), None

    monkeypatch.setattr(core_alt, "_post_chat", post)
    monkeypatch.setattr(core_alt, "load_provider_api_key", lambda _provider: "synthetic-key")
    monkeypatch.setattr(own_key, "has_own_key", lambda _provider: True)
    return sent


def run_dialog(monkeypatch, scan, act, *, service=None, consent=None):
    import wx

    from quill.apps import scan_alt_text

    if service is not None:
        monkeypatch.setattr(scan_alt_text.ScanAltHost, "_ai_service", lambda self: service)
    boxes = []

    def message_box(self, message, title, style):
        boxes.append(message)
        return consent

    monkeypatch.setattr(scan_alt_text.ScanAltHost, "_show_message_box", message_box)

    def ask_before_sending(self, message, title):  # Scan's Send / Don't send question
        boxes.append(message)
        return consent in (wx.ID_YES, wx.YES, wx.ID_OK, wx.OK)

    monkeypatch.setattr(scan_alt_text.ScanAltHost, "_confirm_ai_send", ask_before_sending)
    seen = {}

    def modal(dialog, _label):
        seen["suggest_enabled"] = dialog.suggest.IsEnabled()
        act(dialog)
        return wx.ID_CANCEL

    monkeypatch.setattr(scan_alt_text, "show_modal_dialog", modal)
    scan.review_alt_text()
    return boxes, seen


SERVICE = SimpleNamespace(
    connection_in_use="own_key",
    own_key_provider="openai",
    can_do=lambda _capability: True,
    connection_model=lambda _connection: "synthetic-vision-model",
)


def test_key_absence_offers_manual_text_and_sends_nothing(
    scan, egress, monkeypatch, quill_data_dir
):
    from quill.core.ai import own_key

    monkeypatch.setattr(own_key, "has_own_key", lambda _provider: False)
    boxes, _ = run_dialog(monkeypatch, scan, lambda dialog: dialog._suggest(None))
    # The reason is a dialog to close, not only a sentence that was easy to miss.
    assert len(boxes) == 1 and not egress
    assert "My ChatGPT plan" in boxes[0] and "My own key" in boxes[0]
    assert "offline" in boxes[0] and "Nothing was sent" in boxes[0]
    assert not any("Send the reviewed" in box for box in boxes)
    assert scan.current.alt_short == "Existing words"


def test_declined_consent_sends_nothing(scan, egress, monkeypatch):
    import wx

    boxes, _ = run_dialog(
        monkeypatch, scan, lambda d: d._suggest(None), service=SERVICE, consent=wx.ID_NO
    )
    picture, _ = page_picture(scan.current.image, 0)
    assert len(boxes) == 1 and not egress
    assert "page 1 working image, 40 by 20 pixels" in boxes[0]
    assert picture.version in boxes[0] and "OpenAI" in boxes[0]
    assert "billing-enabled" in boxes[0]


def test_one_approved_request_carries_exact_pixels_and_never_replaces_text_unasked(
    scan, egress, monkeypatch
):
    """One box (2026-12-09): the suggestion fills the empty lengths; the person's
    own words stay unless they say Yes to replacing them."""
    import wx

    asked = []

    def act(dialog):
        dialog.host._show_message_box = lambda message, *_: asked.append(message) or wx.ID_NO
        dialog._suggest(None)
        assert dialog.text.GetValue() == "Existing words"
        assert not hasattr(dialog, "proposal")  # no second, read-only box

    run_dialog(monkeypatch, scan, act, service=SERVICE, consent=wx.ID_YES)
    picture, _ = page_picture(scan.current.image, 0)
    assert asked == [core_alt.REPLACE_QUESTION] and len(egress) == 1
    content = egress[0][1]["messages"][0]["content"]
    assert base64.b64decode(content[1]["image_url"]["url"].split(",")[1]) == picture.encoded
    assert content[0]["text"] == core_alt.alt_prompt("Informative", "")
    assert page_drafts(scan.current) == {
        **SUGGESTED,
        "Short": "Existing words",
        "Purpose": "Informative",
    }
    assert core_alt.SUGGESTION_KEPT_YOURS in scan.said


def test_a_suggestion_replaces_the_shown_words_when_the_person_says_yes(scan, egress, monkeypatch):
    import wx

    run_dialog(monkeypatch, scan, lambda d: d._suggest(None), service=SERVICE, consent=wx.ID_YES)
    picture, _ = page_picture(scan.current.image, 0)
    assert scan.current.alt_short == SUGGESTED["Short"]
    assert scan.current.alt_version == picture.version and scan.unsaved
    assert core_alt.SUGGESTION_IN_BOX in scan.said


def test_sensitive_card_side_is_never_sent(scan, egress, monkeypatch):
    import wx

    scan.current.pair_id = "card-1"
    boxes, seen = run_dialog(
        monkeypatch, scan, lambda d: d._suggest(None), service=SERVICE, consent=wx.ID_YES
    )
    assert not seen["suggest_enabled"] and not egress
    assert not any("Send the reviewed" in box for box in boxes)  # never even asked
    assert any("sensitive card side" in said for said in scan.said)


def test_rotated_page_marks_existing_text_for_review(scan, egress, monkeypatch):
    keep_drafts(scan.current, {"Short": "Upright words"}, "an earlier version")
    run_dialog(monkeypatch, scan, lambda dialog: None)
    assert any("different version of the page image" in said for said in scan.said)
    assert scan.current.alt_short == "Upright words"
    assert scan.current.alt_version == "an earlier version"


def test_a_replaced_working_image_is_the_picture_that_is_described(scan, tmp_path, monkeypatch):
    from PIL import Image

    replacement = tmp_path / "fictional-replacement.png"
    Image.new("RGB", (30, 10), "navy").save(replacement)
    scan.current.replacement = replacement
    seen = []
    monkeypatch.setattr(
        scan,
        "edit_alt_text",
        lambda page, number, picture, size, describe=False: seen.append((picture, size)),
    )
    scan.review_alt_text()
    [(picture, size)] = seen
    assert size == (30, 10)
    assert picture.version == page_picture(replacement, 0)[0].version


# -- Describe (Ctrl+D) with no AI that can see pictures --------------------------- #


def describer(scan, monkeypatch, service):
    from quill.apps import scan_alt_text, scan_describe
    from quill.apps.scan_describe import ScanDescribe

    monkeypatch.setattr(scan_alt_text.ScanAltHost, "_ai_service", lambda self: service)
    boxes, opened = [], []
    monkeypatch.setattr(
        scan_describe, "show_message_box", lambda message, title, *a, **k: boxes.append(title)
    )
    monkeypatch.setattr(
        type(scan), "review_alt_text", lambda self, describe=False: opened.append(describe)
    )
    monkeypatch.setattr(type(scan), "describe_page", ScanDescribe.describe_page, raising=False)
    monkeypatch.setattr(
        type(scan), "describing_possible", ScanDescribe.describing_possible, raising=False
    )
    return boxes, opened


def test_describe_with_no_key_says_so_in_a_dialog_and_opens_nothing(scan, egress, monkeypatch):
    from quill.core.ai import own_key

    monkeypatch.setattr(own_key, "has_own_key", lambda _provider: False)
    boxes, opened = describer(scan, monkeypatch, SimpleNamespace(connection_in_use="free"))
    scan.describe_page()
    assert boxes == ["Describing needs an AI that sees pictures"] and opened == []
    assert not egress


def test_describe_on_a_signed_in_chatgpt_plan_opens_the_window(scan, egress, monkeypatch):
    """A plan-only user was told a key was needed (Scan 1.2); the plan describes too."""
    from quill.core.ai import own_key, plan_pictures

    monkeypatch.setattr(own_key, "has_own_key", lambda _provider: False)
    service = SimpleNamespace(connection_in_use="chatgpt")
    monkeypatch.setattr(
        plan_pictures, "plan_picture_route", lambda svc: "plan" if svc is service else None
    )
    boxes, opened = describer(scan, monkeypatch, service)
    scan.describe_page()
    assert boxes == [] and opened == [True] and not egress


def test_describe_with_a_key_opens_the_window_as_before(scan, egress, monkeypatch):
    boxes, opened = describer(scan, monkeypatch, SERVICE)
    scan.describe_page()
    assert boxes == [] and opened == [True]


def test_describe_in_safe_mode_says_it_is_off(scan, egress, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    boxes, opened = describer(scan, monkeypatch, SERVICE)
    scan.describe_page()
    assert boxes == ["Describing is off"] and opened == []


def test_decorative_is_kept_with_the_page_and_its_words_stay(scan, egress, monkeypatch):
    import wx

    def decorative(dialog):
        dialog.purpose.SetStringSelection("Decorative")
        dialog._on_purpose(wx.CommandEvent())
        dialog.purpose_settled()
        assert not dialog.suggest.IsEnabled()
        assert dialog.text.IsEnabled() and not dialog.text.IsEditable()  # reachable
        dialog._suggest(None)  # never sent

    run_dialog(monkeypatch, scan, decorative, service=SERVICE)
    assert not egress
    assert scan.current.alt_purpose == "Decorative"
    assert scan.current.alt_short == "Existing words"  # set aside, not thrown away
    assert any("kept with the page" in said for said in scan.said)


def test_opening_and_closing_changes_nothing(scan, monkeypatch):
    run_dialog(monkeypatch, scan, lambda _dialog: None)
    assert scan.current.alt_purpose == "" and not scan.unsaved
    assert scan.said[-1] == "Alternative text unchanged."


def test_a_sensitive_card_stays_unsendable_whatever_the_purpose(scan, monkeypatch):
    import wx

    scan.current.pair_id = "card-1"

    def flip(dialog):
        for purpose in ("Decorative", "Complex"):
            dialog.purpose.SetStringSelection(purpose)
            dialog._on_purpose(wx.CommandEvent())
        assert not dialog.suggest.IsEnabled()

    _boxes, seen = run_dialog(monkeypatch, scan, flip, service=SERVICE)
    assert seen["suggest_enabled"] is False


def test_the_purpose_survives_a_session_and_old_sessions_read_as_informative(tmp_path):
    page = synthetic_page(tmp_path)
    keep_drafts(page, {"Short": "", "Purpose": "Decorative"}, "v1")
    target = tmp_path / "document.qscan"
    write_session(target, [page], 0)
    restore = tmp_path / "restore"
    restore.mkdir()
    pages, _ = read_session(target, restore)
    assert pages[0].alt_purpose == "Decorative"
    assert page_drafts(pages[0])["Purpose"] == "Decorative"
    assert page_drafts(ScanPage(page.image))["Purpose"] == "Informative"


def test_a_decorative_page_is_never_described():
    from quill.apps.scan_describe import pick_description

    drafts = {"Short": "Words", "Purpose": "Decorative"}
    assert pick_description(drafts, "Photo") == ""
    assert pick_description({"Purpose": "Informative"}, "Photo") == ""
