"""Reviewable, local extraction fields for letters, bills and receipts.

The values are suggestions only. Every field carries bounded source text and
confidence; nothing is sent to a network service and no field is accepted
silently. The module is wx-free.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.io.scanning.summary import summarize

MAX_FIELD = 500
MAX_SOURCE = 2000


@dataclass(frozen=True, slots=True)
class MailField:
    value: str = ""
    source: str = ""
    confidence: int = 0

    def as_json(self) -> dict[str, object]:
        return {
            "value": self.value[:MAX_FIELD],
            "source": self.source[:MAX_SOURCE],
            "confidence": max(0, min(100, int(self.confidence))),
        }

    @classmethod
    def from_json(cls, value: object) -> MailField:
        if not isinstance(value, dict):
            return cls()
        raw_value = value.get("value", "")
        raw_source = value.get("source", "")
        raw_confidence = value.get("confidence", 0)
        if not isinstance(raw_value, str) or not isinstance(raw_source, str):
            return cls()
        if type(raw_confidence) is not int:
            raw_confidence = 0
        return cls(
            raw_value[:MAX_FIELD],
            raw_source[:MAX_SOURCE],
            max(0, min(100, raw_confidence)),
        )


@dataclass(frozen=True, slots=True)
class MailReview:
    kind: MailField
    sender: MailField
    recipient: MailField
    dated: MailField
    due: MailField
    amount: MailField
    category: MailField
    signed: MailField = MailField()
    minimum: MailField = MailField()

    def as_json(self) -> dict[str, dict[str, object]]:
        return {
            "kind": self.kind.as_json(),
            "sender": self.sender.as_json(),
            "recipient": self.recipient.as_json(),
            "dated": self.dated.as_json(),
            "due": self.due.as_json(),
            "amount": self.amount.as_json(),
            "category": self.category.as_json(),
            "signed": self.signed.as_json(),
            "minimum": self.minimum.as_json(),
        }

    @classmethod
    def from_json(cls, value: object) -> MailReview | None:
        if not isinstance(value, dict):
            return None
        names = ("kind", "sender", "recipient", "dated", "due", "amount", "category")
        if any(name not in value for name in names):
            return None
        fields = {name: MailField.from_json(value[name]) for name in names}
        return cls(
            kind=fields["kind"],
            sender=fields["sender"],
            recipient=fields["recipient"],
            dated=fields["dated"],
            due=fields["due"],
            amount=fields["amount"],
            category=fields["category"],
            signed=MailField.from_json(value.get("signed", {})),
            minimum=MailField.from_json(value.get("minimum", {})),
        )


_RECIPIENT = re.compile(r"(?im)^\s*(?:to|bill to|ship to|recipient)\s*:\s*(.+?)\s*$")
_CATEGORY = re.compile(
    r"(?i)\b(rent|utilities?|insurance|medical|tax|travel|grocer(?:y|ies)|"
    r"subscription|invoice|statement|account|payment)\b"
)


def extract_mail_review(text: str) -> MailReview:
    """Create reviewable fields and source/confidence metadata without acceptance."""
    summary = summarize(text)
    kind = MailField(summary.kind, summary.kind, 65 if summary.kind else 0)
    sender = MailField(summary.sender, summary.sender, 70 if summary.sender else 0)

    recipient_match = _RECIPIENT.search(text)
    recipient = (
        MailField(
            recipient_match.group(1).strip()[:MAX_FIELD], recipient_match.group(0).strip(), 75
        )
        if recipient_match
        else MailField()
    )

    category_match = _CATEGORY.search(text)
    category_value = category_match.group(1).lower() if category_match else ""
    category = (
        MailField(category_value, category_match.group(0), 55) if category_match else MailField()
    )

    return MailReview(
        kind=kind,
        sender=sender,
        recipient=(
            recipient
            if recipient.value
            else MailField(summary.recipient, summary.recipient, 65 if summary.recipient else 0)
        ),
        dated=MailField(summary.dated, summary.dated, 75 if summary.dated else 0),
        due=MailField(summary.due, summary.due, 70 if summary.due else 0),
        amount=MailField(summary.amount, summary.amount, 75 if summary.amount else 0),
        category=category,
        signed=MailField(summary.signed, summary.signed, 60 if summary.signed else 0),
        minimum=MailField(summary.minimum, summary.minimum, 75 if summary.minimum else 0),
    )
