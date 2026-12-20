"""Use the same numeric rules at three WordPress field entry points."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from quill.core.wordpress import block_settings, custom_fields
from quill.core.wordpress.abilities import Ability
from quill.core.wordpress.blocks import parse, serialize
from quill.core.wordpress.workbench_discovered import ability_input


def test_invalid_block_setting_keeps_the_saved_type_and_style():
    block = parse('<!-- wp:latest-posts {"ratio":1.5,"count":3} /-->')[0]
    for value in ("NaN", "Infinity", float("-inf")):
        block_settings.apply_settings(block, {"ratio": value, "count": "2.5"})
        assert block.attrs == {"ratio": 1.5, "count": 3}
    block_settings.apply_settings(block, {"ratio": "2.25"})
    assert block.attrs["ratio"] == 2.25


def test_spacer_and_column_preserve_style_when_the_dimension_is_not_a_length():
    for name, key in (("spacer", "height"), ("column", "width")):
        block = parse(f"<!-- wp:{name} -->\n<div></div>\n<!-- /wp:{name} -->")[0]
        block_settings.apply_settings(block, {key: "25%"})
        saved = serialize([block])
        for value in ('12"', "not a size", "NaNpx"):
            block_settings.apply_settings(block, {key: value})
            assert serialize([block]) == saved and block.attrs[key] == "25%"


def test_custom_field_limits_cover_text_and_already_typed_answers():
    schema = {"rating": {"type": "number", "minimum": 0, "maximum": 5}}
    form = custom_fields.build_form(schema, {"rating": 1}, {})
    for value in ("NaN", "-Infinity", float("inf"), "-0.1", 6):
        with pytest.raises(custom_fields.FieldValueError):
            custom_fields.changes(form, {"rating": value})
    assert form.site_values == {"rating": 1}
    for value in (0, 5):
        assert custom_fields.changes(form, {"rating": str(value)}) == {"rating": value}


def _ability():
    return Ability(
        "demo/count",
        "Count",
        "Count entries.",
        readonly=True,
        input_schema={
            "properties": {"limit": {"type": ["integer", "null"]}, "rate": {"type": "number"}}
        },
    )


def test_ability_rejects_bad_numbers_before_preparing_the_request():
    for data in ({"limit": "--5"}, {"rate": "NaN"}, {"rate": float("inf")}):
        with pytest.raises(custom_fields.FieldValueError):
            ability_input(_ability(), data)
    assert ability_input(_ability(), {"limit": "-5", "rate": "2.5"}) == {"limit": -5, "rate": 2.5}


def test_invalid_ability_input_is_announced_before_preview_or_dispatch():
    from quill.ui.wordpress_workbench_discovered import WorkbenchDiscoveredCommands

    command = Mock()
    command.frame._wx.ID_OK = 1

    def open_sheet(*args, on_save, **kwargs):
        on_save(SimpleNamespace(pending=lambda: [SimpleNamespace(key="limit", after="--5")]))
        return SimpleNamespace(show=lambda: 1)

    with (
        patch("quill.ui.workbench_sheet_editor.WorkbenchSheetEditor", open_sheet),
        patch("quill.ui.wordpress_workbench_dialogs.ask_preview") as preview,
    ):
        WorkbenchDiscoveredCommands._ability_sheet(
            command, SimpleNamespace(site="Demo"), Mock(), _ability()
        )
    assert "limit" in command.say.call_args.args[0]
    preview.assert_not_called()
    command.background.assert_not_called()
