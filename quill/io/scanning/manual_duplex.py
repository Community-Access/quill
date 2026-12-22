"""Arrange a two-pass flatbed capture without guessing a page count."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ManualDuplexPlan:
    front: tuple[Path, ...]
    back: tuple[Path, ...]
    paths: tuple[Path, ...]


def plan_manual_duplex(
    front: list[Path] | tuple[Path, ...],
    back: list[Path] | tuple[Path, ...],
    *,
    back_from_bottom: bool = False,
) -> ManualDuplexPlan:
    """Interleave front/back passes for one physical sheet per pair."""
    front_paths = tuple(front)
    back_paths = tuple(reversed(back)) if back_from_bottom else tuple(back)
    if len(front_paths) != len(back_paths):
        raise ValueError(
            f"Front and back page counts differ: {len(front_paths)} fronts and "
            f"{len(back_paths)} backs."
        )
    paths = tuple(item for pair in zip(front_paths, back_paths, strict=True) for item in pair)
    return ManualDuplexPlan(front_paths, back_paths, paths)
