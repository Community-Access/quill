"""Opt-in, active-window Watch This Pull Request (#5206).

Reuses the Workbench's actual read-only merge readiness API; schedules only
local work tickets, never posts or repairs. Host supplies current signed-in
account, network consent and Safe Mode at dispatch and worker start. Use
monotonic time, one outstanding ticket, and discard late results after close,
completion, unwatch, new opt-in, or account/consent change.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from uuid import uuid4

from quill.core.announce.message import Announcement, Severity
from quill.core.github.merge_readiness import Readiness, load_readiness
from quill.core.github.workbench_api import GitHubApi
from quill.stability.redaction import redact_outbound_line

POLL_SECONDS = 120.0
_MAX_RETRY_SECONDS = 600.0
_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
_HEAD = re.compile(r"(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})\Z")


@dataclass(frozen=True, slots=True)
class PullWatchTarget:
    account: str
    repository: str
    number: int

    def __post_init__(self) -> None:
        if (
            not self.account.strip()
            or not _REPO.fullmatch(self.repository)
            or any(part in (".", "..") for part in self.repository.split("/"))
            or type(self.number) is not int
            or not 0 < self.number <= 2_147_483_647
        ):
            raise ValueError("Choose a real pull request from the signed-in Workbench.")


@dataclass(frozen=True, slots=True)
class PollTicket:
    target: PullWatchTarget
    generation: str
    id: str


@dataclass(frozen=True, slots=True)
class PollObservation:
    ticket: PollTicket
    readiness: Readiness | None
    unavailable: bool = False


@dataclass(frozen=True, slots=True)
class FailureOffer:
    """Exact PR/commit and observed failures; not permission to start a repair."""

    target: PullWatchTarget
    head: str
    failed_names: tuple[str, ...]
    failed_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class WatchNotice:
    sentence: str = ""
    terminal: bool = False
    failure_offer: FailureOffer | None = None

    def announcement(self) -> Announcement | None:
        """The existing announcement service fans this out once to its sinks."""
        if not self.sentence:
            return None
        return Announcement(self.sentence, braille_text=self.sentence, severity=Severity.INFO)


def read_pull_request_watch(
    api: GitHubApi,
    ticket: PollTicket,
    *,
    still_authorized: Callable[[PollTicket], bool],
) -> PollObservation:
    """One existing GraphQL read; never look up logs or invoke an engine.

    The worker must check its ticket immediately before the real read. A
    revoked ticket returns no result; owner rechecks before accepting any
    result, including when a window close overlaps an in-flight request.
    """
    if (
        not still_authorized(ticket)
        or getattr(api, "local_key", ticket.target.account) != ticket.target.account
    ):
        return PollObservation(ticket, None, True)
    try:
        ready = load_readiness(
            api,
            ticket.target.repository,
            ticket.target.number,
            complete_checks=True,
            checks_continue=lambda: still_authorized(ticket),
        )
    except Exception:  # noqa: BLE001 - don't expose provider failure text or terminate other watches
        return PollObservation(ticket, None, True)
    if not still_authorized(ticket):
        return PollObservation(ticket, None, True)
    return PollObservation(ticket, ready)


class PullRequestWatch:
    """One live PR watch. No saved rule and no automatic start on construction."""

    def __init__(self, target: PullWatchTarget) -> None:
        self.target = target
        self.active = False
        self._generation = ""
        self._pending: PollTicket | None = None
        self._next_due = 0.0
        self._failures = 0
        self._signature: tuple[str, str, tuple[str, ...]] | None = None
        self.last_observation: Readiness | None = None
        self.failure_offer: FailureOffer | None = None

    def start(self, now: float, *, opted_in: bool, authorized: bool) -> bool:
        if not opted_in or not authorized or not math.isfinite(now):
            return False
        if self.active:
            return False
        self._generation = uuid4().hex
        self._next_due = now
        self._pending = None
        self._signature = None
        self.last_observation = None
        self.failure_offer = None
        self._failures = 0
        self.active = True
        return True

    def stop(self) -> None:
        self.active = False
        self._pending = None
        self._generation = ""
        self.failure_offer = None

    def close(self) -> None:
        self.stop()

    def begin_poll(self, now: float, *, account: str, authorized: bool) -> PollTicket | None:
        if account != self.target.account or not authorized:
            self.stop()
            return None
        if not self.active or self._pending is not None or not math.isfinite(now):
            return None
        if now < self._next_due:
            return None
        ticket = PollTicket(self.target, self._generation, uuid4().hex)
        self._pending = ticket
        self._next_due = now + POLL_SECONDS
        return ticket

    def is_current(self, ticket: PollTicket) -> bool:
        return self.active and ticket == self._pending and ticket.generation == self._generation

    def finish_poll(
        self, observed: PollObservation, now: float, *, account: str, authorized: bool
    ) -> WatchNotice:
        if account != self.target.account or not authorized:
            self.stop()
            return WatchNotice()
        if not self.is_current(observed.ticket) or not math.isfinite(now):
            return WatchNotice()
        self._pending = None
        self._next_due = max(self._next_due, now + POLL_SECONDS)
        ready = observed.readiness
        if observed.unavailable or ready is None or ready.number != self.target.number:
            self._failures += 1
            self._next_due = max(
                self._next_due,
                now + min(_MAX_RETRY_SECONDS, POLL_SECONDS * (2 ** min(3, self._failures))),
            )
            # One plain warning per contiguous refusal/outage, no raw exception.
            return (
                WatchNotice("Could not check the pull request; will try again.")
                if self._failures == 1
                else WatchNotice()
            )
        self._failures = 0
        self.last_observation = ready
        if ready.state in ("MERGED", "CLOSED"):
            sentence = (
                f"Pull request {self.target.repository}#{self.target.number} "
                f"was {ready.state.lower()}. Watch stopped."
            )
            self.stop()
            return WatchNotice(sentence, terminal=True)
        if ready.state != "OPEN" or not _HEAD.fullmatch(ready.head):
            return WatchNotice()
        prefix = (
            f"Pull request {self.target.repository}#{self.target.number}, "
            f"commit {ready.short_head}: "
        )
        signature: tuple[str, str, tuple[str, ...]]
        if not ready.check_head_matches:
            signature = (ready.head, "incomplete", ())
            if signature != self._signature:
                self._signature = signature
                return WatchNotice(prefix + "Checks have not been verified against this head yet.")
            return WatchNotice()
        check_names = tuple(
            sorted(
                redact_outbound_line(c.name)[:200] or "Unnamed check"
                for c in ready.checks
                if c.state == "failed"
            )
        )
        pending = any(c.state not in ("passed", "failed") for c in ready.checks)
        terminal = (
            ready.checks_complete
            and bool(ready.checks)
            and not pending
            and (
                (not check_names and ready.check_rollup_state == "SUCCESS")
                or (bool(check_names) and ready.check_rollup_state in ("FAILURE", "ERROR"))
            )
        )
        if terminal:
            failed_ids = tuple(sorted(c.id for c in ready.checks if c.state == "failed" and c.id))
            offer = (
                FailureOffer(self.target, ready.head, check_names, failed_ids)
                if check_names
                and len(failed_ids) == len(check_names)
                and len(set(failed_ids)) == len(failed_ids)
                else None
            )
            if check_names:
                summary = _failures_sentence(check_names) + ". Checks finished; watch stopped."
            else:
                summary = f"All {len(ready.checks)} reported checks passed. Watch stopped."
            self.stop()
            self.failure_offer = offer
            return WatchNotice(prefix + summary, terminal=True, failure_offer=offer)
        if check_names:
            signature = (ready.head, "failed", check_names)
            if signature != self._signature:
                self._signature = signature
                return WatchNotice(
                    prefix + _failures_sentence(check_names) + ". More checks may still report."
                )
            return WatchNotice()
        if not ready.checks_complete:
            signature = (ready.head, "incomplete", ())
            if signature != self._signature:
                self._signature = signature
                return WatchNotice(prefix + "The complete check list is not available yet.")
            return WatchNotice()
        # Pending/empty with no failures stays quiet. Clear a previous failure
        # signature so a later reappearance of those failures is meaningful.
        previous = self._signature
        self._signature = (ready.head, "pending", ())
        if previous is not None and previous[0] == ready.head and previous[1] == "failed":
            return WatchNotice(
                prefix + "Earlier failures are no longer reported; checks are not finished."
            )
        return WatchNotice()


def _failures_sentence(names: tuple[str, ...]) -> str:
    count = len(names)
    shown = ", ".join(names[:5]) + (f", and {count - 5} more" if count > 5 else "")
    return f"{count} check{'s' if count != 1 else ''} failed: {shown}"


def repair_offer_is_current(
    offer: FailureOffer,
    target: PullWatchTarget,
    ready: Readiness,
    *,
    explicitly_selected: bool,
) -> bool:
    """Read-only guard for a separate user-selected repair action.

    A true result does not launch an agent or read logs. The actual Workbench
    must next verify its current account/consent, resolve selected failed
    check/run IDs to available logs, and separately review the exact redacted
    material with the person before attaching it to a supervised task.
    """
    failed_ids = tuple(sorted(c.id for c in ready.checks if c.state == "failed" and c.id))
    return (
        explicitly_selected
        and target == offer.target
        and ready.number == target.number
        and ready.state == "OPEN"
        and ready.head == offer.head
        and ready.check_head_matches
        and ready.checks_complete
        and bool(offer.failed_ids)
        and failed_ids == offer.failed_ids
        and len(failed_ids) == sum(c.state == "failed" for c in ready.checks)
    )
