"""Many unfollows at once wait for the listener (and are answered here).

One damaged or mistaken file could say "unfollowed" for everything somebody
follows, and Cast did as it was told. Up to :data:`AT_ONCE` unfollows in one
pass still happen by themselves, as the setting asks. More than that, and none
happens: the podcasts are kept, the listener is told, and Sync Now offers the
list. An answer is remembered for that unfollow, so it is asked once; a later
unfollow of the same podcast is a new question.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.sync.subscriptions_state import load_state, save_state

__all__ = ["AT_ONCE", "HeldUnfollow", "answer_unfollows", "held_unfollows"]

#: The most podcasts one pass unfollows without asking.
AT_ONCE = 5


@dataclass(frozen=True, slots=True)
class HeldUnfollow:
    record_id: str
    title: str
    device: str
    at: str


def held_unfollows(data_dir: Path | str) -> list[HeldUnfollow]:
    """The unfollows the last pass left for the listener, by title."""
    held: list[HeldUnfollow] = []
    for record_id, item in load_state(Path(data_dir))["held"].items():
        if isinstance(item, dict):
            held.append(
                HeldUnfollow(
                    record_id,
                    str(item.get("title", "")) or "A podcast",
                    str(item.get("device", "")),
                    str(item.get("at", "")),
                )
            )
    return sorted(held, key=lambda one: one.title.casefold())


def answer_unfollows(
    data_dir: Path | str, held: Iterable[HeldUnfollow], unfollow: set[str]
) -> None:
    """Remember the answer for each of *held*; the next pass acts on it."""
    data = Path(data_dir)
    state = load_state(data)
    for item in held:
        state["answers"][item.record_id] = {"at": item.at, "unfollow": item.record_id in unfollow}
        state["held"].pop(item.record_id, None)
    save_state(data, state)


def answer_for(state: dict[str, Any], record_id: str, at: str) -> bool | None:
    """True to unfollow, False to keep, None when this one was never answered."""
    answer = state["answers"].get(record_id)
    if not isinstance(answer, dict) or answer.get("at") != at:
        return None
    return bool(answer.get("unfollow"))
