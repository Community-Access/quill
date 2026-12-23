"""Which apps QuillVille may offer: the owner's roster.

Owner decision (Jeff, 2026-12-23): "QuillVille should only offer Perspective
Meetings and Weather initially", and the same day QUILL Player joined them.
The others are added back one at a time, after he has tested each in
QuillVille, in this order: QUILL Scan (``quillscan``); then Quill Cast
(``cast``) and Quill Radio (``radio``); then Quill Converter (``converter``)
and Quill Transcribe (``transcribe``). Quill Social, Quill Beacon, QUILL Press
and the QUILL Workbench for GitHub are delayed.

An app not in :data:`OFFERED` is dark on QuillVille's street and says "held by
its owner" (:func:`quill.core.quillville.signs.read_signs`), exactly as
``wave="held"`` in :mod:`quill.core.release_catalog` does. It is a separate
lever because ``wave="held"`` reaches past QuillVille: it turns off the app's
release channels and updater profile (``channels_enabled``), and the feed
tools (``publish_release``, the release-feeds and promotion workflows) refuse
a held app. The roster changes only ``signs.json`` and the published
catalogue, so every app keeps its own update feed and Check for Updates.

Being on the roster lights nothing by itself: the app still needs every sign,
and an app whose ``wave`` is still ``"held"`` (QUILL Player, until its owner
releases it) stays dark. Nothing here assumes a Beta release: the signed door
is a Stable listing, or Authenticode subjects named in the feed.

**The roster is data**: the sorted ``offered`` list in ``offered.json`` beside
this module, which ships with every QuillVille (the portable build copies the
whole package; the PyInstaller specs ``collect_all("quill")``). **To offer the
next app**, run the "QuillVille: offer an app" workflow (Actions, choose the
app, Offer): ``scripts/quillville_offer.py`` edits the file and rebuilds the
catalogue, and the pull request it opens says which signs the app still
lacks. Merge it, approve the one ``release-feed-signing`` run the Pages deploy
asks for, and every running QuillVille reads the signed catalogue; no new
QuillVille is built. By hand it is the same: add the key to ``offered.json``
and run ``python scripts/build_quillville_catalog.py``. Withdraw is the
reverse and, like offering, touches only the roster.

A key the release catalogue does not know is refused: :func:`roster_problems`
names it (and a duplicate, or a list out of order), the catalogue builder will
not write, and
``tests/unit/core/quillville/test_quillville_roster_data.py`` fails.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
from collections.abc import Collection
from pathlib import Path

__all__ = [
    "OFFERED",
    "ROSTER_PATH",
    "is_held",
    "load_roster",
    "offerable_keys",
    "roster_problems",
    "unknown_keys",
]

#: The owner's roster file, beside this module.
ROSTER_PATH = Path(__file__).with_name("offered.json")


def load_roster(path: Path = ROSTER_PATH) -> tuple[str, ...]:
    """The ``offered`` keys in *path*, in file order.

    Raises ``ValueError`` when the file is not a JSON object with a list of
    strings under ``offered``: a roster that cannot be read must not quietly
    become "nothing is offered" or "everything is".
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    keys = raw.get("offered") if isinstance(raw, dict) else None
    if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
        raise ValueError(f"{path.name} needs an 'offered' list of release-catalogue keys")
    return tuple(keys)


def offerable_keys() -> frozenset[str]:
    """Every key the roster may name: a release-catalogue app QuillVille lists.

    QuillVille itself is not one: it does not list itself.
    """
    from quill.core.release_catalog import EXTERNAL_PRODUCTS, PRODUCTS

    keys = {item.key for item in PRODUCTS if item.in_quillville}
    keys |= {item.key for item in EXTERNAL_PRODUCTS if item.in_quillville}
    return frozenset(keys - {"quillville"})


def unknown_keys(keys: Collection[str]) -> list[str]:
    """The keys in *keys* that :func:`offerable_keys` does not know, sorted."""
    return sorted(set(keys) - offerable_keys())


def roster_problems(keys: Collection[str]) -> list[str]:
    """What is wrong with a roster: unknown keys, duplicates, or not sorted; [] when fine."""
    ordered = list(keys)
    problems = [
        f"not a release-catalogue app QuillVille lists: {key}" for key in unknown_keys(ordered)
    ]
    duplicates = sorted({key for key in ordered if ordered.count(key) > 1})
    problems += [f"listed more than once: {key}" for key in duplicates]
    if ordered != sorted(ordered):
        problems.append("not sorted")
    return problems


#: The apps QuillVille may offer, by release-catalogue key (``offered.json``).
OFFERED: frozenset[str] = frozenset(load_roster())


def is_held(key: str, wave: str, roster: Collection[str] | None = None) -> bool:
    """Whether its owner keeps *key*'s house dark: ``wave="held"``, or not offered.

    *roster* defaults to :data:`OFFERED`; a test passes its own.
    """
    return wave == "held" or key not in (OFFERED if roster is None else roster)
