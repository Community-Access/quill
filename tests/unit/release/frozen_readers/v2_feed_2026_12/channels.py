"""FROZEN EXCERPT of ``quill/core/updater/channels.py`` at tag
``quill-weather-v3.0.0-build.2``: only what :mod:`.policy` imports, plus a
stand-in for ``quill.core.error_codes.CodedError`` that ``feed.py`` raises.
Never edit to make a test pass (see ``__init__``)."""

# ruff: noqa
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


class CodedError(Exception):
    """Stand-in for quill.core.error_codes.CodedError (only the class is used)."""

    code = "FROZEN"


Channel = Literal["stable", "beta", "dev"]

STABLE: Channel = "stable"
BETA: Channel = "beta"
DEV: Channel = "dev"


def normalize_channel(value: object) -> Channel:
    text = str(value or "").strip().lower()
    if text == BETA:
        return BETA
    if text == DEV:
        return DEV
    return STABLE


@dataclass(frozen=True)
class ChannelState:
    """One app's channel and the facts that go with it."""

    channel: Channel = STABLE
    #: On Beta or Dev, asked to come back to Stable, and waiting for Stable to
    #: reach the version installed (plan 5.3). Offers stop meanwhile.
    pending_return: bool = False
    #: While waiting, keep taking Beta fixes anyway (plan 5.3; off by default).
    keep_beta_while_waiting: bool = False
    joined_at: str = ""
    joined_from: str = ""
    #: The copy of this app's settings saved when it joined Beta or Dev.
    snapshot: str = ""
    #: Who set it: "you" (the Release Channel dialog), "installed" (the app
    #: found it was a pre-release with nothing stored), "legacy" (QUILL's old
    #: Get beta updates box).
    set_by: str = ""

    @property
    def is_stable(self) -> bool:
        return self.channel == STABLE


def includes_prereleases(state: ChannelState) -> bool:
    """Whether an update check on *state* may offer a pre-release build.

    Stable never does. Beta and Dev do -- unless the person asked to come back
    to Stable and is waiting for it to catch up, when offers stop unless they
    checked "keep getting Beta fixes while I wait".
    """
    if state.channel == STABLE:
        return False
    if state.pending_return:
        return state.keep_beta_while_waiting
    return True
