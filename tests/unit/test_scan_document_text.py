import pytest

from quill.io.scanning.text_export import write_document_text


def test_order_unicode_empty_and_existing_destination(tmp_path):
    target = tmp_path / "fiction.txt"
    write_document_text(target, ("Corrected café", "", "Last"))
    value = "Corrected café\n\f\n\n\f\nLast".encode()
    assert target.read_bytes() == value
    with pytest.raises(FileExistsError):
        write_document_text(target, ("Different",))
    assert target.read_bytes() == value
    assert list(tmp_path.iterdir()) == [target]


def test_a_replacement_the_person_agreed_to_is_written_whole(tmp_path):
    target = tmp_path / "fiction.txt"
    target.write_text("old", encoding="utf-8")
    write_document_text(target, ("New", "Last"), overwrite=True)
    assert target.read_bytes() == b"New\n\f\nLast"
    assert list(tmp_path.iterdir()) == [target]  # no staged file left behind


def test_searchable_pdf_replaces_only_when_agreed(tmp_path, monkeypatch):
    pytest.importorskip("pypdf")
    from threading import Event

    from quill.io.scanning import searchable_pdf
    from quill.io.scanning.recognition import Preferences

    def reached(*_args):
        raise ValueError("reached the reading")

    monkeypatch.setattr(searchable_pdf, "searchable_page", reached)
    monkeypatch.setattr(searchable_pdf, "working_image", lambda *_: _Here(tmp_path))
    target = tmp_path / "old.pdf"
    target.write_bytes(b"old")
    pages = ((tmp_path / "page.png", 0),)
    with pytest.raises(FileExistsError):
        searchable_pdf.export_pdf(pages, target, Preferences(), Event())
    with pytest.raises(ValueError, match="reached the reading"):
        searchable_pdf.export_pdf(pages, target, Preferences(), Event(), overwrite=True)
    assert target.read_bytes() == b"old"  # nothing replaced until the PDF is whole


class _Here:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self.path

    def __exit__(self, *_exc):
        return False
