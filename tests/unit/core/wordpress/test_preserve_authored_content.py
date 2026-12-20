"""Keep authored data when moving, reading or updating a site."""

import io
from unittest.mock import Mock

import pytest
from PIL import Image

from quill.core.wordpress import cross_site, link_targets, media_tools, wxr_import
from quill.core.wordpress import field_plugins_cmb2 as cmb
from quill.core.wordpress import workbench_read_site as read
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.workbench_rows import WbRow
from quill.core.wordpress.workbench_site_editor import css_problem
from quill.core.wordpress.wxr_read import WxrFile, WxrTerm


def test_image_copy_preserves_unrelated_text_and_escapes_attributes():
    outside = '<p class="wp-image-3">wp-image-3</p>'
    image = (
        '<!-- wp:image {"id":3,"alt":"A  & B--C"} -->'
        '<img class="left wp-image-3"><!-- /wp:image -->'
    )
    assert (
        cross_site.strip_image_ids(outside + image)
        == outside
        + r'<!-- wp:image {"alt":"A  \u0026 B\u002d\u002dC"} -->'
        '<img class="left"><!-- /wp:image -->'
    )


@pytest.mark.parametrize(
    "source",
    [
        '[old](<https://example.org> "Book")',
        """<a class="x" href='https://example.org' rel="help">old</a>""",
    ],
)
def test_link_label_preserves_attributes(source):
    link = link_targets.links_in(source, "markdown")[0]
    assert link.with_words("new") == source.replace("old", "new")


def test_smaller_copy_orientation_profile_and_alpha():
    stream = io.BytesIO()
    image = Image.new("RGBA", (8, 4), (0, 0, 0, 0))
    exif = Image.Exif()
    exif[274] = 6
    image.save(stream, "PNG", exif=exif, icc_profile=b"synthetic")
    copy = media_tools.make_smaller_copy(stream.getvalue(), 4, "JPEG")
    with Image.open(io.BytesIO(copy.data)) as made:
        assert made.size == (4, 8)
        assert made.info["icc_profile"] == b"synthetic"
        assert min(made.getpixel((0, 0))) > 245


def test_fenced_headings_stay_literal(monkeypatch):
    monkeypatch.setattr(
        read, "html_to_markdown", lambda _: "# Title\n~~~text\n# Example\n~~~\n```\n# Example\n```"
    )
    doc = read.site_document("Site", [{"content": "example"}])
    assert "### Title" in doc and doc.count("\n# Example") == 2


def test_menu_limit_keeps_skipped_note():
    api = Mock()
    api.iter_collection.return_value = [
        dict(id=1, title="Outside", type="custom", menu_order=1),
        *[dict(id=i, type="post_type", object="page", object_id=i, menu_order=i) for i in (2, 3)],
    ]
    api.get.return_value = {"id": 2}
    pages, notes = read.document_pages(api, read.ReadScope("menu", 1), limit=1)
    assert len(pages) == 1 and "Outside" in " ".join(notes)


def test_css_literal_braces_and_malformed_values():
    assert not css_problem('a { content: "}"; background: url(icon}.png) }')
    assert css_problem('a { content: "oops; }')
    assert css_problem("a { /* unfinished }")


def test_import_creates_ancestors_first_and_skips_unresolved():
    api = Mock()
    api.get.return_value = {}
    api.iter_collection.return_value = []
    api.post.side_effect = [{"id": i} for i in (1, 2, 3)]
    terms = [
        WxrTerm("category", name, name, parent)
        for name, parent in [("leaf", "mid"), ("mid", "root"), ("root", ""), ("lost", "unknown")]
    ]
    plan = wxr_import.plan_import(api, WxrFile("1.2", "Site", "", "", terms=terms))
    result = wxr_import.send_import(api, plan, here="https://example.org")
    assert [(c.args[1]["slug"], c.args[1].get("parent")) for c in api.post.call_args_list] == [
        ("root", None),
        ("mid", 1),
        ("leaf", 2),
    ]
    assert "lost" in str(result.lines + plan.left_out)


@pytest.mark.parametrize("stage", ["post", "get"])
def test_cmb_partial_save_undo_only_confirmed(stage):
    api = Mock()
    api.get.side_effect = [{"value": "kept"}, WordPressApiError("Try again.")]
    if stage == "post":
        api.post.side_effect = [{}, WordPressApiError("Try again.")]
    row = WbRow("item", "S", "7", {"title": "Book"}, "", subkind="book")
    result = cmb.save_with_cmb2(
        api,
        row,
        {"cmb2": {"b.a": "kept", "b.b": "other"}},
        before={"cmb2": {"b.a": "old", "b.b": "before"}},
    )
    assert result.undo == {"cmb2": {"b.a": "old"}}
    assert result.not_kept == ("cmb2.b.b",)
    assert "1 change" in result.sentence
