"""Smart-trigger parsing for Quillin ``=name(args)`` commands (wx-free).

A *smart trigger* is a line the user types that is exactly ``=name(arg, arg)``
and activates on Enter, dispatching to a Quillin-contributed command. This
module is pure and unit-tested: it parses a line into a :class:`SmartTriggerMatch`
and builds an index of contributed :class:`SmartTriggerDef` definitions. The
wxPython host (``main_frame``) consumes both to detect and dispatch a trigger.

The parser deliberately requires the trigger to occupy the whole line (bar
surrounding whitespace) so ordinary prose containing ``=foo()`` never fires, and
requires a name-then-parens shape so a bare ``=5`` or spreadsheet-style ``=a+b``
is never mistaken for a trigger.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

# The one trigger-name grammar. Manifest validation (``validation.py``) and the
# runtime parser and index below all use it, so a name the linter accepts is a
# name a user can type, and a name the runtime cannot resolve fails the lint.
# Declared names are lowercase; what the user types is matched case-insensitively
# and lowered before lookup, so ``=RAND(5)`` reaches the ``rand`` trigger.
_NAME_GRAMMAR = r"[a-z][a-z0-9._-]*"
SMART_TRIGGER_NAME_RULE = f"^{_NAME_GRAMMAR}$"
SMART_TRIGGER_NAME_PATTERN = re.compile(rf"\A{_NAME_GRAMMAR}\Z")

# ^=name(...)$ — the name follows the grammar above in any case; args are
# captured raw for later split.
_LINE_RE = re.compile(rf"^\s*=({_NAME_GRAMMAR})\((.*)\)\s*$", re.IGNORECASE)


def is_valid_smart_trigger_name(name: str) -> bool:
    """Return True when *name* is a declarable trigger name (the shared rule)."""
    return SMART_TRIGGER_NAME_PATTERN.match(name) is not None


@dataclass(frozen=True, slots=True)
class SmartTriggerMatch:
    """A parsed ``=name(args)`` line."""

    name: str
    args: list[str]


@dataclass(frozen=True, slots=True)
class SmartTriggerDef:
    """A smart trigger contributed by a Quillin manifest."""

    name: str
    command_id: str
    quillin_id: str
    enabled_by_default: bool = True
    min_args: int | None = None
    max_args: int | None = None

    def accepts_arg_count(self, count: int) -> bool:
        """Return True when *count* satisfies the declared ``min``/``max`` bounds."""
        if self.min_args is not None and count < self.min_args:
            return False
        if self.max_args is not None and count > self.max_args:
            return False
        return True


@dataclass(frozen=True, slots=True)
class SmartTriggerResolution:
    """A matched trigger ready to dispatch: its definition plus parsed args."""

    definition: SmartTriggerDef
    args: list[str]


def parse_smart_trigger_line(line: str) -> SmartTriggerMatch | None:
    """Parse *line* as ``=name(args)``; return None when it is not a trigger.

    Arguments are comma-separated and individually stripped; empty arguments
    (e.g. a trailing comma) are dropped so ``=rand(10,)`` yields one argument.
    """
    match = _LINE_RE.match(line)
    if match is None:
        return None
    name = match.group(1).lower()
    raw_args = match.group(2).strip()
    if not raw_args:
        return SmartTriggerMatch(name, [])
    args = [part.strip() for part in raw_args.split(",")]
    args = [part for part in args if part]
    return SmartTriggerMatch(name, args)


def _is_arg_bound(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def smart_trigger_contract_problems(data: dict[object, object]) -> list[str]:
    """Return what is wrong with a trigger's argument bounds and default state.

    The one rule for ``min_args``, ``max_args`` and ``enabled_by_default``:
    manifest validation reports each problem (prefixed with the entry's label),
    and the runtime index skips an entry with any problem rather than dropping
    the bound or guessing the default. Bounds are nonnegative integers (``True``
    is not ``1``) with ``min_args <= max_args``; ``enabled_by_default`` is a real
    boolean, so ``"false"`` or ``0`` can never turn a trigger on.
    """
    problems: list[str] = []
    for key in ("min_args", "max_args"):
        if key in data and not _is_arg_bound(data[key]):
            problems.append(f"{key} must be a nonnegative integer (got {data[key]!r})")
    min_args = data.get("min_args")
    max_args = data.get("max_args")
    if (
        _is_arg_bound(min_args)
        and _is_arg_bound(max_args)
        and isinstance(min_args, int)
        and isinstance(max_args, int)
        and min_args > max_args
    ):
        problems.append(f"min_args ({min_args}) must not exceed max_args ({max_args})")
    if "enabled_by_default" in data and not isinstance(data["enabled_by_default"], bool):
        problems.append(
            f"enabled_by_default must be a boolean (got {data['enabled_by_default']!r})"
        )
    return problems


def smart_trigger_def_from_dict(data: object, quillin_id: str) -> SmartTriggerDef | None:
    """Build a :class:`SmartTriggerDef` from a raw manifest dict, or None if invalid."""
    if not isinstance(data, dict):
        return None
    name = str(data.get("trigger", "")).strip()
    command_id = str(data.get("command", "")).strip()
    if not command_id or not is_valid_smart_trigger_name(name):
        return None
    if smart_trigger_contract_problems(data):
        return None
    enabled_by_default = data.get("enabled_by_default", True)
    min_args = data.get("min_args")
    max_args = data.get("max_args")
    return SmartTriggerDef(
        name=name,
        command_id=command_id,
        quillin_id=quillin_id,
        enabled_by_default=enabled_by_default is True,
        min_args=min_args if isinstance(min_args, int) else None,
        max_args=max_args if isinstance(max_args, int) else None,
    )


def build_smart_trigger_index(
    contributions: Iterable[tuple[str, Iterable[object]]],
) -> dict[str, SmartTriggerDef]:
    """Index contributed smart triggers by name across manifests.

    *contributions* pairs a ``quillin_id`` with that manifest's raw smart-trigger
    dicts. On a name collision the first definition wins (load order), matching
    the command-id collision policy in the registry. Malformed entries are
    skipped rather than raising, so one bad Quillin never breaks the others.
    """
    index: dict[str, SmartTriggerDef] = {}
    for quillin_id, triggers in contributions:
        for raw in triggers:
            definition = smart_trigger_def_from_dict(raw, quillin_id)
            if definition is None or definition.name in index:
                continue
            index[definition.name] = definition
    return index


def resolve_smart_trigger(
    match: SmartTriggerMatch,
    index: dict[str, SmartTriggerDef],
    *,
    is_enabled: Callable[[SmartTriggerDef], bool],
) -> SmartTriggerResolution | None:
    """Resolve a parsed *match* to a dispatchable trigger, or None.

    Returns None when the name is unknown, the trigger is disabled (per
    *is_enabled*, which the host wires to the feature gate and per-Quillin
    settings), or the argument count is outside the declared bounds.
    """
    definition = index.get(match.name)
    if definition is None:
        return None
    if not is_enabled(definition):
        return None
    if not definition.accepts_arg_count(len(match.args)):
        return None
    return SmartTriggerResolution(definition, match.args)
