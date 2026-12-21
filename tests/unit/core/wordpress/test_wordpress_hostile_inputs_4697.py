"""WordPress core under hostile input (#4697, group B rows 49-65).

Every case here raised a raw RecursionError, OverflowError, InvalidOperation,
StopIteration or ValueError out of a helper whose contract is a coded refusal,
a result, or a skipped record. Each test is one probe from the issue.
"""

from __future__ import annotations

import io
from typing import Any

import pytest

from quill.core.wordpress import block_settings as bset
from quill.core.wordpress import contrast as con
from quill.core.wordpress import custom_fields as cf
from quill.core.wordpress import query as q
from quill.core.wordpress import schedule as sched
from quill.core.wordpress import site_library as lib
from quill.core.wordpress import workbench_discovered as wd
from quill.core.wordpress import workbench_pmpro_levels as levels
from quill.core.wordpress import workbench_shop_bulk as shop
from quill.core.wordpress import wxr_import
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.blocks import parse, serialize
from quill.core.wordpress.fences import convert_markdown, markdown_to_blocks
from quill.core.wordpress.html_blocks import html_title_and_blocks, html_to_blocks
from quill.core.wordpress.local import LocalStore, WorkingCopy
from quill.core.wordpress.media_scale import ScaleError, change_picture, parse_wanted
from quill.core.wordpress.site import Term
from quill.core.wordpress.wxr_read import WxrFile, WxrItem

# --------------------------------------------------------------------------- #
# Row 49: Block Settings


def _block(markup: str) -> Any:
    return next(b for b in parse(markup) if not b.freeform)


SPACER = '<!-- wp:spacer {"height":"40px"} -->\n<div style="height:40px" aria-hidden="true" class="wp-block-spacer"></div>\n<!-- /wp:spacer -->'  # noqa: E501


@pytest.mark.parametrize("typed", ["nan", "inf", "-Infinity"])
def test_block_settings_refuse_a_number_that_is_not_one(typed: str) -> None:
    block = _block('<!-- wp:paragraph {"size":2.5} -->\n<p>Hi</p>\n<!-- /wp:paragraph -->')
    bset.apply_settings(block, {"size": typed})
    assert block.attrs["size"] == 2.5


def test_block_settings_refuse_a_float_nan_answer() -> None:
    block = _block('<!-- wp:paragraph {"size":2.5} -->\n<p>Hi</p>\n<!-- /wp:paragraph -->')
    bset.apply_settings(block, {"size": float("nan")})
    assert block.attrs["size"] == 2.5


@pytest.mark.parametrize(
    "height", ['40px" onclick="x', "40px;background:url(x)", "40px</div><script>", "1px/*"]
)
def test_spacer_height_that_would_break_out_of_its_style_is_refused(height: str) -> None:
    block = _block(SPACER)
    bset.apply_settings(block, {"height": height})
    assert block.attrs["height"] == "40px"
    assert serialize([block]) == SPACER


def test_colour_slug_with_a_quote_is_refused() -> None:
    block = _block("<!-- wp:paragraph -->\n<p>Hi</p>\n<!-- /wp:paragraph -->")
    bset.apply_settings(block, {"textColor": 'accent" onmouseover="x'})
    assert "textColor" not in block.attrs
    assert "onmouseover" not in serialize([block])


def test_safe_spacer_height_is_still_written() -> None:
    block = _block(SPACER)
    bset.apply_settings(block, {"height": "3rem"})
    assert 'style="height:3rem"' in serialize([block])


# --------------------------------------------------------------------------- #
# Row 50: contrast


@pytest.mark.parametrize(
    "value", ["rgb(1e999,0,0)", "rgb(nan,0,0)", "rgba(0,0,0,inf)", "rgb(1e999%,0,0)"]
)
def test_parse_colour_refuses_non_finite_channels(value: str) -> None:
    with pytest.raises(con.ColourParseError):
        con.parse_colour(value)


def test_palette_report_keeps_the_rest_when_one_colour_is_unreadable() -> None:
    lines = con.palette_report(
        [("Ink", "#000000"), ("Broken", "rgb(1e999,0,0)")],
        [("Paper", "#ffffff"), ("Bad", "rgb(inf,0,0)")],
    )
    assert len(lines) == 1
    assert lines[0].startswith("Ink") and "Paper" in lines[0]


# --------------------------------------------------------------------------- #
# Row 51: custom fields


def _form() -> cf.CustomFields:
    schema = {
        "rating": {"type": "number", "minimum": 0, "maximum": 10},
        "copies": {"type": "integer", "minimum": 1},
    }
    return cf.build_form(schema, {"rating": 1.0, "copies": 2}, {})


@pytest.mark.parametrize("typed", ["nan", "inf", "-inf", float("nan"), float("inf")])
def test_custom_number_refuses_non_finite(typed: Any) -> None:
    with pytest.raises(cf.FieldValueError) as caught:
        cf.changes(_form(), {"rating": typed})
    assert caught.value.reason


@pytest.mark.parametrize(("key", "typed"), [("rating", "11"), ("rating", "-1"), ("copies", "0")])
def test_custom_number_keeps_to_the_schema_limits(key: str, typed: str) -> None:
    with pytest.raises(cf.FieldValueError) as caught:
        cf.changes(_form(), {key: typed})
    assert "Enter a value" in caught.value.reason


def test_custom_number_in_range_is_still_typed() -> None:
    assert cf.changes(_form(), {"rating": " 7.5 ", "copies": "3"}) == {"rating": 7.5, "copies": 3}
    assert cf.changes(_form(), {"rating": ""}) == {"rating": None}


# --------------------------------------------------------------------------- #
# Rows 52 and 53: nesting bounded


def test_markdown_deep_quote_is_text_with_a_problem_not_recursion() -> None:
    result = convert_markdown(">" * 5000)
    assert result.html
    assert any("nested too deeply" in p.message for p in result.problems)
    assert markdown_to_blocks("::: group\n" * 3000)


def test_markdown_ordinary_nesting_is_unchanged() -> None:
    result = convert_markdown("> > quoted")
    assert result.problems == []
    assert result.html.count("<!-- wp:quote -->") == 2


@pytest.mark.parametrize("tag", ["div", "blockquote", "b", "ul><li"])
def test_html_deep_nesting_does_not_recurse_out(tag: str) -> None:
    text = f"<{tag}>" * 5000 + "end"
    assert "end" in html_to_blocks(text)
    assert "end" in html_title_and_blocks(text, "Fallback")[1]


# --------------------------------------------------------------------------- #
# Row 54: copy_for_path


def _store_with_file(tmp_path: Any, data: bytes) -> tuple[LocalStore, Any]:
    store = LocalStore(tmp_path)
    copy = WorkingCopy(
        site_id="s", kind="post", remote_id=5, local_id="a1", title="T", text="saved text"
    )
    store.save(copy)
    path = store.write_document(copy)
    path.write_bytes(data)
    return store, path


def test_copy_for_path_drops_a_byte_order_mark(tmp_path: Any) -> None:
    store, path = _store_with_file(tmp_path, b"\xef\xbb\xbfHello")
    found = store.copy_for_path(path)
    assert found is not None and found.text == "Hello"


def test_copy_for_path_keeps_the_saved_text_for_an_undecodable_file(tmp_path: Any) -> None:
    store, path = _store_with_file(tmp_path, b"caf\xe9 \xff")
    found = store.copy_for_path(path)
    assert found is not None and found.text == "saved text"


# --------------------------------------------------------------------------- #
# Row 56: media scale


@pytest.mark.parametrize(
    ("typed", "kind", "amount"),
    [("1,200 wide", "width", 1200), ("1,200", "width", 1200), ("2,048 high", "height", 2048)],
)
def test_parse_wanted_reads_thousands_separators(typed: str, kind: str, amount: float) -> None:
    wanted = parse_wanted(typed)
    assert (wanted.kind, wanted.amount) == (kind, amount)


def test_parse_wanted_crop_still_reads_comma_lists() -> None:
    assert parse_wanted("crop 10,0,80,100").box == (10, 0, 80, 100)


def test_parse_wanted_huge_size_is_refused_when_changed() -> None:
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (10, 10)).save(out, "PNG")
    with pytest.raises(ScaleError):
        change_picture(out.getvalue(), parse_wanted("1,000,000 wide"))


def test_animated_gif_keeps_every_frame_and_its_timing() -> None:
    from PIL import Image

    frames = [Image.new("RGB", (40, 20), colour) for colour in ("red", "green", "blue")]
    out = io.BytesIO()
    frames[0].save(
        out, "GIF", save_all=True, append_images=frames[1:], duration=[50, 60, 70], loop=0
    )
    scaled = change_picture(out.getvalue(), parse_wanted("20 wide"))
    result = Image.open(io.BytesIO(scaled.data))
    assert result.size == (20, 10)
    assert result.n_frames == 3
    result.seek(1)
    assert result.info.get("duration") == 60
    assert scaled.frames == 3
    assert "3 frames" in scaled.report()


# --------------------------------------------------------------------------- #
# Row 57: query.build


@pytest.mark.parametrize(
    "condition",
    [
        q.Condition("after", "between", "2020"),
        q.Condition("after", "between", ["a", "b", "c"]),
        q.Condition("after", "in the last days", "abc"),
        q.Condition("after", "in the last days", 1e999),
        q.Condition("after", "in the last days", 10**12),
        q.Condition("order", "is", ["asc", "desc"]),
        q.Condition("menu_order", "is", ""),
        q.Condition("menu_order", "is", float("inf")),
        q.Condition("author", "is any of", [float("inf")]),
    ],
)
def test_query_build_refuses_bad_values_with_query_error(condition: q.Condition) -> None:
    with pytest.raises(q.QueryError):
        q.build([condition])


# --------------------------------------------------------------------------- #
# Row 58: schedule


@pytest.mark.parametrize("offset", [float("inf"), float("-inf"), float("nan"), 24, -30])
def test_offset_key_refuses_what_is_no_offset(offset: float) -> None:
    with pytest.raises(ValueError):
        sched.offset_key(offset)


class _IndexApi:
    def __init__(self, offset: Any) -> None:
        self.offset = offset

    def get(self, route: str, **_params: Any) -> Any:
        return {"timezone_string": "", "gmt_offset": self.offset}


@pytest.mark.parametrize("offset", ["inf", "1e999", "nan", 1e999, 30])
def test_site_time_zone_is_blank_for_a_hostile_offset(offset: Any) -> None:
    assert sched.site_time_zone(_IndexApi(offset)) == ""  # type: ignore[arg-type]


def test_site_time_zone_still_reads_a_real_offset() -> None:
    assert sched.site_time_zone(_IndexApi("5.5")) == "UTC+05:30"  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Row 60: convert_term


class _PostsApi:
    def __init__(self) -> None:
        self.batched: list[Any] = []

    def iter_collection(self, route: str, params: Any = None, **_kw: Any) -> Any:
        return iter([{"id": 9, "categories": [3], "tags": []}])

    def batch(self, requests: list[Any]) -> list[Any]:
        self.batched.extend(requests)
        return [{"status": 200, "body": {}} for _ in requests]


def _convert(monkeypatch: Any, tags: list[Term], error_body: Any = None) -> tuple[Term, Any]:
    deleted: list[int] = []
    monkeypatch.setattr(lib, "list_terms", lambda api, taxonomy, search="": list(tags))

    def refuse(*_a: Any, **_k: Any) -> Term:
        raise WordPressApiError("exists", wp_code="term_exists", body=error_body)

    monkeypatch.setattr(lib, "create_term", refuse)
    monkeypatch.setattr(lib, "delete_term", lambda api, tax, term_id: deleted.append(term_id))
    api = _PostsApi()
    new, _moved = lib.convert_term(api, Term(3, "category", "News", "news", 1))  # type: ignore[arg-type]
    return new, deleted


def test_convert_term_finds_a_case_variant(monkeypatch: Any) -> None:
    new, deleted = _convert(monkeypatch, [Term(7, "post_tag", "NEWS", "news-2", 0)])
    assert new.id == 7
    assert deleted == [3]


def test_convert_term_finds_the_id_wordpress_names(monkeypatch: Any) -> None:
    tags = [Term(7, "post_tag", "Other", "other", 0), Term(8, "post_tag", "Nouvelles", "x", 0)]
    new, _deleted = _convert(monkeypatch, tags, {"data": {"term_id": 8}})
    assert new.id == 8


def test_convert_term_refuses_clearly_when_nothing_matches(monkeypatch: Any) -> None:
    with pytest.raises(WordPressApiError) as caught:
        _convert(monkeypatch, [Term(7, "post_tag", "Other", "other", 0)])
    assert "Nothing was changed" in str(caught.value)


# --------------------------------------------------------------------------- #
# Row 61: ability input typing


@pytest.mark.parametrize(
    ("typed", "kind", "sent"),
    [("-5", "integer", -5), ("+7", "integer", 7), ("2.5", "number", 2.5)],
)
def test_ability_input_types_real_numbers(typed: Any, kind: str, sent: Any) -> None:
    assert wd._typed(typed, {"type": kind}, "n") == sent


@pytest.mark.parametrize(
    ("typed", "kind"),
    [
        ("--5", "integer"),
        ("nan", "number"),
        ("inf", "number"),
        (float("nan"), "number"),
        ("²", "integer"),
        ("1" * 5000, "integer"),
    ],
)
def test_ability_input_refuses_what_is_not_a_number_with_a_named_error(
    typed: Any, kind: str
) -> None:
    from quill.core.wordpress.custom_fields import FieldValueError

    with pytest.raises(FieldValueError):
        wd._typed(typed, {"type": kind}, "n")


# --------------------------------------------------------------------------- #
# Rows 63 and 64: money and percentages


@pytest.mark.parametrize("typed", ["NaN", "sNaN", "-nan", "Infinity", "-inf"])
def test_level_money_refuses_non_finite_with_a_coded_error(typed: str) -> None:
    with pytest.raises(levels.LevelValueError):
        levels.money(typed, "initial payment")


def test_level_from_a_site_price_of_nan_is_a_coded_refusal() -> None:
    with pytest.raises(levels.LevelValueError):
        levels.level_from({"name": "Gold", "initial_payment": "NaN"})


@pytest.mark.parametrize("typed", ["nan", "sNaN", "inf", "-Infinity"])
@pytest.mark.parametrize("negative", [True, False])
def test_shop_percent_refuses_non_finite(typed: str, negative: bool) -> None:
    with pytest.raises(shop.ShopValueError):
        shop.parse_percent(typed, allow_negative=negative)


@pytest.mark.parametrize("price", ["NaN", "Infinity", "sNaN"])
def test_shop_price_that_is_no_number_is_no_price(price: str) -> None:
    assert shop._price(price) is None


# --------------------------------------------------------------------------- #
# Row 65: WXR thumbnail id


def _item(thumb: str) -> WxrItem:
    return WxrItem(
        post_id=1,
        post_type="post",
        title="T",
        link="",
        status="publish",
        creator="",
        content="",
        excerpt="",
        slug="t",
        date="",
        parent=0,
        menu_order=0,
        meta={"_thumbnail_id": thumb},
    )


@pytest.mark.parametrize("thumb", ["²", "١٢", "12abc", "9" * 40, ""])
def test_wxr_thumbnail_id_that_is_not_ascii_digits_is_no_thumbnail(thumb: str) -> None:
    plan = wxr_import.ImportPlan(wxr=WxrFile("1.2", "Old", "", ""))
    body = wxr_import._body(_item(thumb), plan, {12: ("u", 40, "v")}, "https://new.example")
    assert "featured_media" not in body


def test_wxr_thumbnail_id_still_moves() -> None:
    plan = wxr_import.ImportPlan(wxr=WxrFile("1.2", "Old", "", ""))
    body = wxr_import._body(_item(" 12 "), plan, {12: ("u", 40, "v")}, "https://new.example")
    assert body["featured_media"] == 40
