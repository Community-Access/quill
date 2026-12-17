"""Unit tests for the wx-free smart-trigger parser and index (=name(args))."""

from __future__ import annotations

import pytest

from quill.core.quillins.smart_triggers import (
    SmartTriggerDef,
    SmartTriggerResolution,
    build_smart_trigger_index,
    parse_smart_trigger_line,
    resolve_smart_trigger,
    smart_trigger_def_from_dict,
)


class TestParseSmartTriggerLine:
    def test_no_args(self) -> None:
        match = parse_smart_trigger_line("=bug()")
        assert match is not None
        assert match.name == "bug"
        assert match.args == []

    def test_with_args(self) -> None:
        match = parse_smart_trigger_line("=rand(10, 10)")
        assert match is not None
        assert match.name == "rand"
        assert match.args == ["10", "10"]

    def test_surrounding_whitespace_allowed(self) -> None:
        match = parse_smart_trigger_line("   =todo(3)  ")
        assert match is not None
        assert match.name == "todo"
        assert match.args == ["3"]

    def test_plain_text_is_not_a_trigger(self) -> None:
        assert parse_smart_trigger_line("just some text") is None

    def test_trigger_with_leading_text_is_rejected(self) -> None:
        # Must be the whole line, not embedded — otherwise typing prose that
        # happens to contain =foo() would fire.
        assert parse_smart_trigger_line("see =rand(2, 2) here") is None

    def test_missing_parens_is_rejected(self) -> None:
        assert parse_smart_trigger_line("=rand") is None

    def test_equation_like_math_is_not_a_trigger(self) -> None:
        # A bare "=5" or "=a+b" must not look like a trigger.
        assert parse_smart_trigger_line("=5") is None
        assert parse_smart_trigger_line("=a + b") is None

    def test_empty_args_are_dropped(self) -> None:
        # "=rand(10,)" yields a single meaningful arg, not ["10", ""].
        match = parse_smart_trigger_line("=rand(10,)")
        assert match is not None
        assert match.args == ["10"]


class TestSmartTriggerDefFromDict:
    def test_minimal_dict(self) -> None:
        d = smart_trigger_def_from_dict(
            {"trigger": "bug", "command": "ext.smartinsert.bug"}, "com.quill.smartinsert"
        )
        assert d == SmartTriggerDef(
            name="bug",
            command_id="ext.smartinsert.bug",
            quillin_id="com.quill.smartinsert",
            enabled_by_default=True,
            min_args=None,
            max_args=None,
        )

    def test_reads_arg_bounds_and_default(self) -> None:
        d = smart_trigger_def_from_dict(
            {
                "trigger": "rand",
                "command": "ext.smartinsert.rand",
                "enabled_by_default": False,
                "min_args": 0,
                "max_args": 2,
            },
            "com.quill.smartinsert",
        )
        assert d is not None
        assert d.min_args == 0
        assert d.max_args == 2
        assert d.enabled_by_default is False

    def test_missing_trigger_or_command_returns_none(self) -> None:
        assert smart_trigger_def_from_dict({"command": "x"}, "q") is None
        assert smart_trigger_def_from_dict({"trigger": "x"}, "q") is None

    def test_non_dict_returns_none(self) -> None:
        assert smart_trigger_def_from_dict("nope", "q") is None


class TestArgBounds:
    def test_within_bounds(self) -> None:
        d = SmartTriggerDef("rand", "c", "q", min_args=0, max_args=2)
        assert d.accepts_arg_count(0)
        assert d.accepts_arg_count(2)

    def test_too_many_args(self) -> None:
        d = SmartTriggerDef("rand", "c", "q", min_args=0, max_args=2)
        assert not d.accepts_arg_count(3)

    def test_too_few_args(self) -> None:
        d = SmartTriggerDef("x", "c", "q", min_args=1, max_args=1)
        assert not d.accepts_arg_count(0)

    def test_no_bounds_accepts_anything(self) -> None:
        d = SmartTriggerDef("x", "c", "q")
        assert d.accepts_arg_count(0)
        assert d.accepts_arg_count(5)


class TestBuildSmartTriggerIndex:
    def test_indexes_by_name_across_manifests(self) -> None:
        triggers_a = [
            {"trigger": "bug", "command": "a.bug"},
            {"trigger": "rand", "command": "a.rand", "min_args": 0, "max_args": 2},
        ]
        triggers_b = [{"trigger": "note", "command": "b.note"}]
        index = build_smart_trigger_index([("com.a", triggers_a), ("com.b", triggers_b)])
        assert set(index) == {"bug", "rand", "note"}
        assert index["rand"].command_id == "a.rand"
        assert index["note"].quillin_id == "com.b"

    def test_first_definition_wins_on_collision(self) -> None:
        index = build_smart_trigger_index([
            ("com.a", [{"trigger": "dup", "command": "a.dup"}]),
            ("com.b", [{"trigger": "dup", "command": "b.dup"}]),
        ])
        assert index["dup"].command_id == "a.dup"

    def test_skips_malformed_entries(self) -> None:
        index = build_smart_trigger_index([
            ("com.a", [{"trigger": "ok", "command": "a.ok"}, {"bad": True}, "junk"])
        ])
        assert set(index) == {"ok"}


class TestResolveSmartTrigger:
    def _index(self) -> dict[str, SmartTriggerDef]:
        return {"rand": SmartTriggerDef("rand", "c.rand", "q", min_args=0, max_args=2)}

    def test_resolves_when_enabled_and_in_bounds(self) -> None:
        match = parse_smart_trigger_line("=rand(2, 3)")
        assert match is not None
        result = resolve_smart_trigger(match, self._index(), is_enabled=lambda d: True)
        assert result == SmartTriggerResolution(self._index()["rand"], ["2", "3"])

    def test_unknown_name_returns_none(self) -> None:
        match = parse_smart_trigger_line("=nope()")
        assert match is not None
        assert resolve_smart_trigger(match, self._index(), is_enabled=lambda d: True) is None

    def test_disabled_trigger_returns_none(self) -> None:
        match = parse_smart_trigger_line("=rand()")
        assert match is not None
        assert resolve_smart_trigger(match, self._index(), is_enabled=lambda d: False) is None

    def test_out_of_bounds_returns_none(self) -> None:
        match = parse_smart_trigger_line("=rand(1, 2, 3)")
        assert match is not None
        assert resolve_smart_trigger(match, self._index(), is_enabled=lambda d: True) is None


# ---------------------------------------------------------------------------
# One name rule for validation and runtime (finding #3283)
# ---------------------------------------------------------------------------


def _manifest_with_trigger(name: str, **extra: object) -> dict[str, object]:
    trigger: dict[str, object] = {
        "trigger": name,
        "command": "ext.triggers.insert",
        "syntax": f"={name}(count)",
        "description": "Inserts something.",
    }
    trigger.update(extra)
    return {
        "schema": "quill.extension/1",
        "id": "com.example.triggers",
        "name": "Triggers",
        "version": "1.0.0",
        "capabilities": ["editor.write", "ui.announce", "ui.command"],
        "main": "extension.py",
        "contributes": {
            "commands": [
                {
                    "id": "ext.triggers.insert",
                    "title": "Insert From Trigger",
                    "run": {"handler": "on_trigger"},
                }
            ],
            "smart_triggers": [trigger],
        },
    }


def _index_for(manifest: dict[str, object]) -> dict[str, SmartTriggerDef]:
    from quill.core.quillins.validation import parse_manifest

    parsed = parse_manifest(manifest)
    return build_smart_trigger_index([(parsed.id, parsed.contributes.smart_triggers)])


def _resolve_typed(manifest: dict[str, object], line: str) -> SmartTriggerResolution | None:
    index = _index_for(manifest)
    match = parse_smart_trigger_line(line)
    if match is None:
        return None
    return resolve_smart_trigger(match, index, is_enabled=lambda d: True)


# Every separator the validator allows (".", "-", "_") plus digits.
_ACCEPTED_NAMES = ["rand", "my-tool", "a.b", "snake_case", "x1", "a.b-c_d9"]
# Names the runtime cannot resolve, which validation must therefore reject.
_REJECTED_NAMES = ["Rand", "RAND", "1rand", "_x", "-x", ".x", "my tool", "a/b", "a+b", "a(b"]


class TestValidatorAndRuntimeShareOneNameRule:
    def test_validator_uses_the_runtime_pattern(self) -> None:
        from quill.core.quillins import smart_triggers, validation

        assert validation._SMART_TRIGGER_NAME_PATTERN is smart_triggers.SMART_TRIGGER_NAME_PATTERN

    @pytest.mark.parametrize("name", _ACCEPTED_NAMES)
    def test_accepted_name_resolves_when_typed(self, name: str) -> None:
        from quill.core.quillins.validation import validate_manifest

        manifest = _manifest_with_trigger(name)
        assert validate_manifest(manifest) == []
        result = _resolve_typed(manifest, f"={name}(3)")
        assert result is not None
        assert result.definition.name == name
        assert result.args == ["3"]

    @pytest.mark.parametrize("name", _ACCEPTED_NAMES)
    def test_typed_name_is_case_insensitive(self, name: str) -> None:
        manifest = _manifest_with_trigger(name)
        for typed in (name.upper(), name.title()):
            result = _resolve_typed(manifest, f"={typed}()")
            assert result is not None, typed
            assert result.definition.name == name

    @pytest.mark.parametrize("name", _REJECTED_NAMES)
    def test_rejected_name_fails_validation(self, name: str) -> None:
        from quill.core.quillins.validation import validate_manifest

        errors = validate_manifest(_manifest_with_trigger(name))
        assert any("trigger must match" in e for e in errors), errors

    @pytest.mark.parametrize("name", _REJECTED_NAMES)
    def test_rejected_name_never_enters_the_runtime_index(self, name: str) -> None:
        index = build_smart_trigger_index([("com.a", [{"trigger": name, "command": "a.x"}])])
        assert index == {}


# ---------------------------------------------------------------------------
# Argument bounds and boolean defaults (finding #3285)
# ---------------------------------------------------------------------------

# Values a JSON manifest could carry that are not a nonnegative integer bound.
_BAD_BOUNDS: list[object] = ["1", True, False, -3, 1.5, None, [1]]
# Values that look like a boolean but are not one.
_BAD_BOOLS: list[object] = ["false", "true", 0, 1, "", None]


class TestArgumentBoundsAndBooleanDefaults:
    @pytest.mark.parametrize("key", ["min_args", "max_args"])
    @pytest.mark.parametrize("value", _BAD_BOUNDS, ids=repr)
    def test_bad_bound_fails_validation(self, key: str, value: object) -> None:
        from quill.core.quillins.validation import validate_manifest

        errors = validate_manifest(_manifest_with_trigger("rand", **{key: value}))
        assert any(f".{key} must be a nonnegative integer" in e for e in errors), errors

    @pytest.mark.parametrize("key", ["min_args", "max_args"])
    @pytest.mark.parametrize("value", _BAD_BOUNDS, ids=repr)
    def test_bad_bound_never_enters_the_runtime_index(self, key: str, value: object) -> None:
        # Dropping a bad bound silently would dispatch with any argument count;
        # the runtime skips the malformed trigger instead.
        raw = {"trigger": "rand", "command": "c.rand", key: value}
        assert smart_trigger_def_from_dict(raw, "q") is None

    @pytest.mark.parametrize("value", [0, 1, 7])
    def test_good_bound_validates(self, value: int) -> None:
        from quill.core.quillins.validation import validate_manifest

        manifest = _manifest_with_trigger("rand", min_args=value, max_args=value)
        assert validate_manifest(manifest) == []

    def test_min_above_max_fails_validation(self) -> None:
        from quill.core.quillins.validation import validate_manifest

        errors = validate_manifest(_manifest_with_trigger("rand", min_args=3, max_args=1))
        assert any("must not exceed max_args" in e for e in errors), errors

    def test_min_above_max_never_enters_the_runtime_index(self) -> None:
        raw = {"trigger": "rand", "command": "c.rand", "min_args": 3, "max_args": 1}
        assert smart_trigger_def_from_dict(raw, "q") is None

    def test_declared_limits_hold_at_runtime(self) -> None:
        manifest = _manifest_with_trigger("rand", min_args=1, max_args=2)
        assert _resolve_typed(manifest, "=rand()") is None
        assert _resolve_typed(manifest, "=rand(1)") is not None
        assert _resolve_typed(manifest, "=rand(1, 2)") is not None
        assert _resolve_typed(manifest, "=rand(1, 2, 3)") is None

    def test_zero_max_args_holds_at_runtime(self) -> None:
        manifest = _manifest_with_trigger("bug", min_args=0, max_args=0)
        assert _resolve_typed(manifest, "=bug()") is not None
        assert _resolve_typed(manifest, "=bug(x)") is None

    @pytest.mark.parametrize("value", _BAD_BOOLS, ids=repr)
    def test_non_bool_enabled_by_default_fails_validation(self, value: object) -> None:
        from quill.core.quillins.validation import validate_manifest

        errors = validate_manifest(_manifest_with_trigger("rand", enabled_by_default=value))
        assert any(".enabled_by_default must be a boolean" in e for e in errors), errors

    @pytest.mark.parametrize("value", _BAD_BOOLS, ids=repr)
    def test_non_bool_enabled_by_default_never_enables(self, value: object) -> None:
        raw = {"trigger": "rand", "command": "c.rand", "enabled_by_default": value}
        definition = smart_trigger_def_from_dict(raw, "q")
        assert definition is None or definition.enabled_by_default is False

    def test_explicitly_disabled_trigger_stays_disabled(self) -> None:
        from quill.core.quillins.validation import validate_manifest

        manifest = _manifest_with_trigger("rand", enabled_by_default=False)
        assert validate_manifest(manifest) == []
        index = _index_for(manifest)
        assert index["rand"].enabled_by_default is False
        match = parse_smart_trigger_line("=rand()")
        assert match is not None
        # The host's is_enabled falls back to the manifest default when the
        # user has no per-Quillin setting; mirror that here.
        result = resolve_smart_trigger(match, index, is_enabled=lambda d: d.enabled_by_default)
        assert result is None

    def test_enabled_by_default_omitted_means_enabled(self) -> None:
        index = _index_for(_manifest_with_trigger("rand"))
        assert index["rand"].enabled_by_default is True
