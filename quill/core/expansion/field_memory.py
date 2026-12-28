"""Remembered field values: ``${field:Name; remember}`` starts with last time's answer.

Only a field whose template says ``remember`` is ever stored, and only the
answer given in the fill-in form -- never anything typed in another program,
which the expansion engine does not keep at all. The file is
``expansion_field_memory.json`` in the app's data folder, written atomically,
one answer per field label, so two entries that both ask "Name" share it the
way a person would expect.

A remembered answer is capped at :data:`MAX_VALUE_CHARS` and the file at
:data:`MAX_FIELDS` labels, oldest dropped first, so it can never grow into a
store of everything somebody has ever written.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

from quill.core.expansion.template import FieldSpec
from quill.core.storage import read_json, write_json_atomic

FILE_NAME = "expansion_field_memory.json"
MAX_VALUE_CHARS = 2000
MAX_FIELDS = 200
_VERSION = 1


def memory_path(data_dir: Path | None = None) -> Path:
    if data_dir is None:
        from quill.core.paths import app_data_dir

        # Beside abbreviations.json, which is where every product finds it.
        data_dir = app_data_dir()
    return data_dir / FILE_NAME


def load_memory(path: Path | None = None) -> dict[str, str]:
    """Every remembered answer, by folded field label. Unreadable means empty."""
    raw = read_json(path or memory_path(), {})
    values = raw.get("values") if isinstance(raw, dict) else None
    if not isinstance(values, dict):
        return {}
    return {str(k): str(v)[:MAX_VALUE_CHARS] for k, v in values.items() if isinstance(v, str)}


def save_memory(values: Mapping[str, str], path: Path | None = None) -> None:
    kept = dict(list(values.items())[-MAX_FIELDS:])
    write_json_atomic(path or memory_path(), {"version": _VERSION, "values": kept})


def remembered_defaults(specs: Iterable[FieldSpec], memory: Mapping[str, str]) -> list[FieldSpec]:
    """*specs* with each remembering field starting on its remembered answer."""
    from dataclasses import replace

    out: list[FieldSpec] = []
    for spec in specs:
        value = memory.get(spec.base_key) if spec.remember else None
        out.append(replace(spec, default=value) if value is not None else spec)
    return out


def remember_answers(
    specs: Iterable[FieldSpec],
    answers: Mapping[str, str],
    memory: Mapping[str, str],
) -> dict[str, str]:
    """*memory* updated with the answers of every remembering field.

    The most recently answered label moves to the end, so the cap drops the
    longest-unused first.
    """
    updated = dict(memory)
    for spec in specs:
        if not spec.remember or spec.key not in answers:
            continue
        updated.pop(spec.base_key, None)
        updated[spec.base_key] = str(answers[spec.key])[:MAX_VALUE_CHARS]
    return updated


def apply_memory(specs: list[FieldSpec], path: Path | None = None) -> list[FieldSpec]:
    """:func:`remembered_defaults` from the stored file, when any field remembers."""
    if not any(spec.remember for spec in specs):
        return specs
    return remembered_defaults(specs, load_memory(path))


def store_answers(
    specs: list[FieldSpec], answers: Mapping[str, str], path: Path | None = None
) -> None:
    """Save the remembering fields' answers, when there are any. Never raises."""
    if not any(spec.remember for spec in specs):
        return
    try:
        save_memory(remember_answers(specs, answers, load_memory(path)), path)
    except OSError:
        return
