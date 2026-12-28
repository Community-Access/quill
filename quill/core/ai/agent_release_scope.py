"""Public release boundary for unfinished agent actions.

The safe read-only previews, native looks and normal task controls are not
part of this gate. There is no settings, environment or developer-mode
override: future capabilities need an intentional code change and acceptance.
"""

from __future__ import annotations

from enum import StrEnum


class PreviewFeature(StrEnum):
    RESTORE = "restore_readiness"
    PR_REPAIR = "pr_repair_setup"
    TEXT_EXCHANGE = "external_fork_and_exchange"


_RELEASED: frozenset[PreviewFeature] = frozenset()


def released(feature: PreviewFeature) -> bool:
    return feature in _RELEASED
