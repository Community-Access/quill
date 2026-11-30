"""Where each file of a batch export is written, with no two sharing a path.

Extracted from :mod:`quill.core.speech.batch_export` (GATE-11) when the plan
gained collision handling. The output path is built from the source's *stem*
only, so ``notes.md`` and ``notes.txt`` (both in the default extension list),
two folders each holding ``intro.docx`` with ``flatten`` on, or a template with
no ``{index}`` all mapped to one file. With ``on_existing="overwrite"`` each
later file silently re-synthesized over the earlier one, every file reported
``done``, and with several workers two threads wrote the same file at once.

:func:`plan_outputs` computes every path up front, before any synthesis, and
gives a later claimant a distinct name (``notes (txt).wav``), so the parallel
workers cannot race and nothing already synthesized is overwritten.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

__all__ = ["apply_template", "output_path_for", "plan_outputs"]


def apply_template(stem: str, template: str, index: int, total: int) -> str:
    """Render ``filename_template`` for one file, falling back to ``stem`` safely.

    Recognized fields: ``{stem}``, ``{index}`` (1-based), ``{index0}`` (0-based),
    ``{total}``. Zero-padded forms like ``{index:03d}`` work too. A malformed
    template degrades to the original stem rather than raising.
    """
    if not template.strip():
        return stem
    try:
        rendered = template.format(stem=stem, index=index, index0=index - 1, total=total).strip()
    except (KeyError, IndexError, ValueError):
        return stem
    return rendered or stem


def output_path_for(
    source: Path,
    source_root: Path,
    output_root: Path,
    output_format: str = "wav",
    *,
    flatten: bool = False,
    filename_template: str = "",
    index: int = 1,
    total: int = 1,
) -> Path:
    """Resolve the output path for *source*.

    Mirrors *source*'s relative tree under *output_root* (or flattens to a single
    folder when ``flatten``), renames the stem via ``filename_template`` when set,
    and applies the format suffix.
    """
    try:
        rel = source.relative_to(source_root)
    except ValueError:
        rel = Path(source.name)
    stem = apply_template(rel.stem, filename_template, index, total)
    if flatten:
        target = output_root / stem
    else:
        target = output_root / rel.parent / stem
    return target.with_suffix(f".{output_format}")


def _key(path: Path) -> str:
    return str(path).casefold()  # Windows paths are case-insensitive


def plan_outputs(options: Any, results: Sequence[Any]) -> None:
    """Give every result a distinct ``planned_output`` and note any renaming.

    The first file keeps the natural name; a later one that would land on the
    same path takes its source extension (``notes (txt).wav``), then a counter.
    Order is the order of *results*, so a re-run names the same files the same
    way and the ``skip`` resume policy still recognises them.
    """
    total = len(results)
    claimed: set[str] = set()
    for index, res in enumerate(results, start=1):
        natural = output_path_for(
            res.source_path,
            options.source_folder,
            options.output_folder,
            options.output_format,
            flatten=options.flatten,
            filename_template=options.filename_template,
            index=index,
            total=total,
        )
        chosen = natural
        if _key(chosen) in claimed:
            ext = res.source_path.suffix.lstrip(".").lower() or "file"
            base = f"{natural.stem} ({ext})"
            chosen = natural.with_name(f"{base}{natural.suffix}")
            counter = 2
            while _key(chosen) in claimed:
                chosen = natural.with_name(f"{base} ({counter}){natural.suffix}")
                counter += 1
            res.error = (
                f"Another file would have used {natural.name}; saved as {chosen.name} instead"
            )
        claimed.add(_key(chosen))
        res.planned_output = chosen


def unique_path(out: Path) -> Path:
    """Return *out*, or the first free ``name (N).ext`` sibling if it exists."""
    if not out.exists():
        return out
    parent, stem, suffix = out.parent, out.stem, out.suffix
    counter = 2
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def discard_partial(target: Path, existed_before: bool) -> None:
    """Remove *target* when this run created it and then failed."""
    if existed_before:
        return
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass
