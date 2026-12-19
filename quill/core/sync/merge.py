"""Reusable merge helpers for QuillSync adapters (PRD 45.6, 23.5).

Adapters build their :class:`~quillsync.protocol.MergeFn` from these primitives
so the merge policy is consistent across Beacon, Quill, Quill Radio, and Quill
Cast. Two policies are provided:

- :func:`union_lists`: order-preserving union for set-like fields (tags,
  collections, favorites). Used by every adapter.
- :func:`three_way_note`: line-based three-way merge for prose fields (notes,
  descriptions) against the common ancestor the engine passes as ``base``;
  overlapping edits become a :class:`~quillsync.protocol.Conflict` for
  accessible two-version review, never inline markers the user must parse.
"""

from __future__ import annotations

import difflib

from quill.core.sync.protocol import Conflict


def union_lists(a: list[str], b: list[str]) -> list[str]:
    """Order-preserving union of two string lists (dedup)."""
    return list(dict.fromkeys(list(a) + list(b)))


def three_way_note(
    local: str,
    remote: str,
    *,
    entity_id: str,
    field: str = "note",
    base: str | None = None,
) -> tuple[str, Conflict | None]:
    """Line-based three-way merge of two text fields.

    Returns ``(merged_text, conflict_or_None)``. ``base`` is the common
    ancestor both edits started from, when the engine knows it: a side equal
    to the base did not edit, so the other side's text is taken outright, and
    edits to different lines combine. Without a base, a pure addition on one
    side is taken and anything else is a conflict.

    On a conflict the returned text is the **local** text, unchanged: the two
    versions and a marked merge travel in the :class:`Conflict` for review, so
    marker lines never land in the stored note and never stack on the next
    sync (review #2488).
    """
    if local == remote:
        return local, None
    if base is not None:
        if local == base:
            return remote, None
        if remote == base:
            return local, None
        combined = _merge3(base.splitlines(), local.splitlines(), remote.splitlines())
        if combined is not None:
            return "\n".join(combined), None
    else:
        if not local:
            return remote, None
        if not remote:
            return local, None
        tags = {line[:2] for line in difflib.ndiff(local.splitlines(), remote.splitlines())}
        if "- " not in tags:
            return remote, None  # the other device only added lines
        if "+ " not in tags:
            return local, None  # this device only added lines
    return local, Conflict(
        entity_id=entity_id,
        field=field,
        local=local,
        remote=remote,
        merged=_marked_merge(local, remote),
        message=f"{field} edited on two devices. Review both versions.",
    )


def _marked_merge(local: str, remote: str) -> str:
    """Both versions in one text, this device's removed lines behind a marker.

    What Use Merged applies; never stored until the user chooses it.
    """
    merged_lines = list(difflib.ndiff(local.splitlines(), remote.splitlines()))
    # ndiff's "? " lines are intra-line hints, not text: keeping them wrote a
    # literal marker line into the note.
    kept = [line for line in merged_lines if not line.startswith("? ")]
    return "\n".join(_resolve_line(line) for line in kept)


def _merge3(base: list[str], ours: list[str], theirs: list[str]) -> list[str] | None:
    """A diff3 merge of line lists, or ``None`` when the two sides' edits touch.

    Each side's changes against the base are hunks over base line ranges.
    Hunks that overlap or touch form a cluster; a cluster edited by one side
    takes that side's lines, one edited identically by both takes them once,
    and anything else is a conflict.
    """
    hunks: list[tuple[int, int, list[str], int]] = []
    for side, text in enumerate((ours, theirs)):
        matcher = difflib.SequenceMatcher(None, base, text, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != "equal":
                hunks.append((i1, i2, text[j1:j2], side))
    hunks.sort(key=lambda h: (h[0], h[1], h[3]))
    out: list[str] = []
    pos = 0
    i = 0
    while i < len(hunks):
        start, end = hunks[i][0], hunks[i][1]
        cluster = [hunks[i]]
        j = i + 1
        while j < len(hunks) and hunks[j][0] <= end:
            end = max(end, hunks[j][1])
            cluster.append(hunks[j])
            j += 1
        out.extend(base[pos:start])
        versions: list[list[str]] = []
        for side in (0, 1):
            mine = [h for h in cluster if h[3] == side]
            if not mine:
                continue
            region: list[str] = []
            cursor = start
            for h_start, h_end, lines, _side in mine:
                region.extend(base[cursor:h_start])
                region.extend(lines)
                cursor = h_end
            region.extend(base[cursor:end])
            versions.append(region)
        if len(versions) == 2 and versions[0] != versions[1]:
            return None
        out.extend(versions[0])
        pos = end
        i = j
    out.extend(base[pos:])
    return out


def _resolve_line(diff_line: str) -> str:
    """Resolve an ndiff line. Conflicting changes become a marked block."""
    tag = diff_line[:2]
    text = diff_line[2:]
    if tag == "  ":
        return text
    if tag == "+ ":
        return text
    if tag == "- ":
        # A line removed locally that was also changed remotely -> conflict.
        return f"<<<<<< local removed: {text}"
    return text
