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
