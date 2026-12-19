"""Standalone File command, using real local documents and a synthetic site."""

from types import SimpleNamespace as NS

import pytest


def newsletter(tmp_path):
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from PIL import Image

    doc = Document()
    doc.add_heading("News", 1)
    doc.add_paragraph("Tea", style="List Bullet")
    doc.add_paragraph("Cake", style="List Bullet")
    p = doc.add_paragraph()
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), p.part.relate_to("https://example.org/", RT.HYPERLINK, is_external=True))
    link.append(p.add_run("Read")._r)
    p._p.append(link)
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Time"
    pic = tmp_path / "flower.png"
    Image.new("RGB", (3, 3)).save(pic)
    doc.add_picture(str(pic))
    path = tmp_path / "Spring Newsletter.docx"
    doc.save(path)
    return path


def test_structured_preview(tmp_path):
    from quill.core.wordpress.press_word import read_page

    page = read_page(newsletter(tmp_path))
    assert page.summary() == "Spring Newsletter: 1 heading, 1 list, 1 image."
    assert len(page.pictures) == 1
    for token in ("wp:heading", "wp:list ", "https://example.org/", "wp:table", "Time", "wp:image"):
        assert token in page.blocks or token.rstrip() + " -->" in page.blocks


def test_rtf_uses_sanitized_reader(tmp_path):
    from quill.core.wordpress.press_word import read_page

    path = tmp_path / "Notes.rtf"
    path.write_text(r"{\rtf1\ansi Hello\par}")
    assert "Hello" in read_page(path).blocks


@pytest.mark.parametrize("confirm,changed", [(False, False), (True, True), (True, False)])
def test_file_command_and_guarded_undo(tmp_path, monkeypatch, confirm, changed):
    from quill.core.wordpress import local
    from quill.ui import wordpress_press_word as word

    path = newsletter(tmp_path)
    events = []
    prompts = []
    profile = NS(name="Radio", id="one", site_url="https://example.org", username="editor")

    def ask(*a, **kw):
        prompts.append(kw["message"])
        return confirm

    monkeypatch.setattr(word.dlg, "confirm", ask)
    monkeypatch.setattr(word.ldlg, "pick_file", lambda *a, **kw: path)
    raw = {
        "id": 7,
        "type": "page",
        "modified_gmt": "2026-01-01",
        "title": {"raw": "Spring Newsletter"},
        "status": "draft",
    }

    def upload(*args):
        events.append("upload")
        return {"id": 4, "source_url": "https://example.org/image.png"}

    def post(route, body, **kwargs):
        events.append("create")
        assert route == "wp/v2/pages" and body["status"] == "draft"
        assert "https://example.org/image.png" in body["content"]
        raw["content"] = {"raw": body["content"]}
        return raw.copy()

    def delete(route):
        assert route == "wp/v2/pages/7"
        events.append("trash")
        return dict(raw, status="trash")

    api = NS(upload=upload, post=post, get=lambda *a, **k: raw.copy(), delete=delete)
    opened = []
    host = NS(
        parent=None,
        show_modal=None,
        current_path=lambda: opened[-1] if opened else None,
        current_text=lambda: opened[-1].read_text() if opened else "",
        open_path=opened.append,
        announce=events.append,
        run_task=lambda n, w, d, f: d(w()),
    )
    cmd = NS(
        host=host,
        local=local.LocalStore(tmp_path / "data"),
        need_site=lambda: True,
        pick_site=lambda *a: profile,
        api=lambda p: api,
        cmd_alt_text_review=lambda: events.append("review"),
        current=lambda: (cmd.local.copy_for_path(host.current_path()), profile),
    )
    from quill.apps.quillpress import QuillPressFrame

    frame = NS(_wordpress_commands=cmd, control=NS(IsModified=lambda: False))
    QuillPressFrame._open_document(frame)
    assert "Radio" in prompts[0] and "Spring Newsletter" in prompts[0]
    if not confirm:
        assert not events
        return
    assert events.index("upload") < events.index("create") < events.index("review")
    if changed:
        raw["modified_gmt"] = "2026-01-02"
    QuillPressFrame._undo(frame)
    assert ("trash" in events) is not changed


def test_modified_editor_keeps_the_current_text():
    from quill.apps.quillpress import QuillPressFrame

    events = []
    frame = NS(control=NS(IsModified=lambda: True), _announce=events.append)
    QuillPressFrame._open_document(frame)
    assert events == ["Save your current edits before opening a document as a page."]


def test_no_draft_after_unconfirmed_image():
    from quill.ui.wordpress_press_word import Page, _create

    page = Page("News")
    page.blocks = page.picture(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ValueError, match="Unconfirmed image"):
        _create(NS(upload=lambda *a: {}), page)
