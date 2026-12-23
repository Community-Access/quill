"""Quill Converter's Auphonic account view and production list: two read-only calls.

The post-MVP account view (``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``,
section 14) shows who the stored token belongs to, the credits left -- split
into one-time and recurring hours when Auphonic says so -- and the plan the
recurring hours come from. Production History's **Refresh from Auphonic**
reads the account's recent productions to bring their status up to date.

Both are explicit, user-initiated reads through the shared client's one
reviewed egress site (:func:`quill.core.publish.auphonic._request`, via
``_json``); neither uploads anything, starts anything, or uses credits.
The field names (``onetime_credits``, ``recurring_credits``,
``recharge_recurring_credits``, ``recharge_date``; a production's
``creation_time`` and ``status_string``) were written against Auphonic's
published API pages and recorded fakes, and are listed in the PRD for a live
check; a field Auphonic leaves out is simply not shown. wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.publish import auphonic
from quill.core.publish.auphonic import API_BASE, AuphonicError

#: How many productions Refresh from Auphonic and Load Older ask for at a time
#: (Auphonic's page limit is 100).
RECENT_LIMIT = 100


@dataclass(frozen=True, slots=True)
class AccountDetails:
    """Everything the account view shows; ``None`` means Auphonic did not say."""

    username: str
    email: str = ""
    credits: float | None = None
    onetime_credits: float | None = None
    recurring_credits: float | None = None
    recharge_hours: float | None = None
    recharge_date: str = ""
    #: ``is_paying_user``; ``None`` when Auphonic did not say.
    paying: bool | None = None

    def plan(self) -> str:
        """The plan in plain words, from the recurring hours Auphonic reports."""
        if self.recharge_hours:
            when = f", next added on {self.recharge_date}" if self.recharge_date else ""
            return f"A recurring plan: {self.recharge_hours:g} hours each month{when}."
        # Seen live (2026-12-22, #2200): a free account reports
        # recharge_recurring_credits 0 and is_paying_user false, yet holds
        # recurring credits Auphonic renews each month -- not "one-time only".
        if self.paying is False and (self.recurring_credits or 0) > 0:
            return "Auphonic's free plan: free recurring credits, renewed each month."
        if self.recharge_hours is None:
            return "Auphonic did not say which plan this account has."
        return "No recurring plan: one-time credits only."

    def lines(self) -> list[str]:
        """The account, one fact a line, for the read-only account box."""
        lines = [f"Account: {self.username or '(no name)'}"]
        if self.email:
            lines.append(f"Email: {self.email}")
        if self.credits is None:
            lines.append("Auphonic did not report the remaining credits.")
        else:
            lines.append(f"Credits left: {self.credits:g} hours of processing.")
        if self.onetime_credits is not None:
            lines.append(f"  One-time credits: {self.onetime_credits:g} hours.")
        if self.recurring_credits is not None:
            lines.append(f"  Recurring credits: {self.recurring_credits:g} hours.")
        lines.append(f"Plan: {self.plan()}")
        return lines


@dataclass(frozen=True, slots=True)
class RemoteProduction:
    """One production as the account's list reports it."""

    uuid: str
    title: str
    status: int
    status_string: str
    created: str = ""


def _number(value: object) -> float | None:
    return auphonic.credit_number(value)


def parse_account(data: dict[str, object]) -> AccountDetails:
    """``user.json``'s ``data`` block as :class:`AccountDetails` (pure; unit-tested)."""
    user = data.get("data")
    if not isinstance(user, dict):
        raise AuphonicError("Auphonic returned an unexpected response.")
    paying = user.get("is_paying_user")
    return AccountDetails(
        username=str(user.get("username", "") or ""),
        email=str(user.get("email", "") or ""),
        credits=_number(user.get("credits")),
        onetime_credits=_number(user.get("onetime_credits")),
        recurring_credits=_number(user.get("recurring_credits")),
        recharge_hours=_number(user.get("recharge_recurring_credits")),
        recharge_date=str(user.get("recharge_date", "") or "")[:10],
        paying=paying if isinstance(paying, bool) else None,
    )


def account_details(token: str) -> AccountDetails:
    """The account behind *token* (``GET /api/user.json``). Uploads nothing."""
    return parse_account(auphonic._json(f"{API_BASE}/user.json", token))


def credit_balance(token: str) -> float | None:
    """Credits left in hours, or ``None`` when Auphonic does not say.

    An absent or unreadable balance is *unknown*: the credit gate must never
    treat "not supplied" as "none left".
    """
    user = auphonic._json(f"{API_BASE}/user.json", token).get("data")
    value = user.get("credits") if isinstance(user, dict) else None
    return auphonic.credit_number(value)


def parse_productions(data: dict[str, object]) -> list[RemoteProduction]:
    """``productions.json``'s list as :class:`RemoteProduction` rows (pure)."""
    rows = data.get("data")
    found: list[RemoteProduction] = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("uuid"), str):
            continue
        uuid = str(row["uuid"])
        if not uuid.replace("-", "").isalnum():
            continue  # never a production id QUILL would put in a URL
        metadata = row.get("metadata")
        title = str(metadata.get("title", "") or "") if isinstance(metadata, dict) else ""
        status = auphonic.status_number(row.get("status"))
        found.append(
            RemoteProduction(
                uuid=uuid,
                title=title or uuid,
                status=status,
                status_string=str(row.get("status_string", "") or ""),
                created=str(row.get("creation_time", "") or "")[:16].replace("T", " "),
            )
        )
    return found


def list_productions(
    token: str, *, limit: int = RECENT_LIMIT, offset: int = 0
) -> list[RemoteProduction]:
    """One page of the account's productions, newest first (``GET /api/productions.json``).

    *offset* skips that many newer ones, so Load Older asks for the next page.
    """
    count = max(1, min(int(limit), 100))
    skip = max(0, int(offset))
    url = f"{API_BASE}/productions.json?limit={count}&offset={skip}"
    return parse_productions(auphonic._json(url, token))
