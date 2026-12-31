"""Offline, conservative suggestions from OCR and printed contact QR codes.

No networking, account access, or automatic contact writes. Suggestions retain
field provenance for review. A guess is never a verified contact.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, fields
from itertools import islice
from pathlib import Path

_MAX_PAYLOAD = 65536
_MAX_ITEMS = 20
_MAX_VALUE = 4096
_EMAIL = re.compile(r"(?<![\w.+-])[\w.!#$%&'*+/=?^`{|}~-]+@[\w.-]+\.[A-Za-z]{2,63}", re.UNICODE)
_WEB = re.compile(r"(?<![@\w])(?:https?://|www\.)[^\s<>\[\]{}]+", re.IGNORECASE)
_PHONE = re.compile(
    r"(?<!\w)(?:\+?\d|\(\d)[\d .()/-]{5,}\d(?:\s*(?:ext\.?|x)\s*\d{1,8})?", re.IGNORECASE
)
_LABEL = re.compile(r"^\s*(?P<label>[\w ]{1,24})\s*:\s*(?P<value>.+)$")
_ORG = re.compile(r"\b(?:Inc\.?|LLC|Ltd\.?|Corporation|Corp\.?|Company|GmbH|PLC)\.?$", re.I)
_TITLE = re.compile(
    r"\b(?:manager|director|engineer|president|consultant|specialist|officer|architect|designer|developer|coordinator|professor|founder|owner|analyst|lead)\b",
    re.I,
)
_STREET = re.compile(
    r"^\d+\s+.+\b(?:street|st\.?|road|rd\.?|avenue|ave\.?|boulevard|blvd\.?|drive|dr\.?|lane|ln\.?|way|court|ct\.?|place|pl\.?)\b",
    re.I,
)
_POSTCODE = re.compile(
    r"(?:\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b|\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b|\b[A-Z]\d[A-Z]\s*\d[A-Z]\d\b)",
    re.I,
)
_NAMES = re.compile(
    r"[^\W\d_]+(?:[-’'][^\W\d_]+)*(?:\s+[^\W\d_]+(?:[-’'][^\W\d_]+)*){1,3}", re.UNICODE
)


@dataclass(frozen=True, slots=True)
class Contact:
    first_name: str = ""
    last_name: str = ""
    job_title: str = ""
    company: str = ""
    work_phones: tuple[str, ...] = ()
    mobile_phones: tuple[str, ...] = ()
    faxes: tuple[str, ...] = ()
    emails: tuple[str, ...] = ()
    website: str = ""
    address: str = ""
    note: str = ""


@dataclass(frozen=True, slots=True)
class ContactSuggestions:
    contact: Contact
    provenance: dict[str, str]
    warnings: tuple[str, ...] = ()


def _clean(value: str) -> str:
    """Bound and remove control characters from untrusted decoded card text."""
    return "".join(ch for ch in value if ch in "\r\n\t" or ch.isprintable()).strip()[:_MAX_VALUE]


def _unique(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(v for s in values if (v := _clean(s))))[:_MAX_ITEMS]


def _split_escaped(text: str, delim: str = ";") -> list[str]:
    parts: list[str] = []
    start = 0
    escape = False
    for i, ch in enumerate(text):
        if escape:
            escape = False
        elif ch == "\\":
            escape = True
        elif ch == delim:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def _unescape(text: str) -> str:
    return _clean(re.sub(r"\\([nN,;\\:])", lambda m: "\n" if m[1].lower() == "n" else m[1], text))


def _name_parts(value: str) -> tuple[str, str]:
    """Only split the printed text; do not add, transliterate or rearrange words."""
    value = _clean(value)
    if "," in value:
        last, first = value.split(",", 1)
        return first.strip(), last.strip()
    words = value.split(maxsplit=1)
    return (words[0], words[1] if len(words) > 1 else "") if words else ("", "")


def _contact_from_parts(
    data: dict[str, str],
    multi: dict[str, tuple[str, ...]],
) -> Contact:
    return Contact(
        first_name=data.get("first_name", ""),
        last_name=data.get("last_name", ""),
        job_title=data.get("job_title", ""),
        company=data.get("company", ""),
        work_phones=multi.get("work_phones", ()),
        mobile_phones=multi.get("mobile_phones", ()),
        faxes=multi.get("faxes", ()),
        emails=multi.get("emails", ()),
        website=data.get("website", ""),
        address=data.get("address", ""),
    )


def _parse_vcard(payload: str) -> Contact | None:
    payload = payload.replace("\r\n", "\n").replace("\r", "\n")
    # RFC 2426/6350 folding, before interpreting lines.
    lines = re.sub(r"\n[ \t]", "", payload).strip().splitlines()
    if not lines or lines[0].upper() != "BEGIN:VCARD" or lines[-1].upper() != "END:VCARD":
        return None
    if sum(line.upper() == "BEGIN:VCARD" for line in lines) != 1:
        return None
    data: dict[str, str] = {}
    multi: dict[str, list[str]] = {
        "work_phones": [],
        "mobile_phones": [],
        "faxes": [],
        "emails": [],
    }
    for line in lines[1:-1]:
        head, sep, value = line.partition(":")
        if not sep:
            continue
        key, *params = head.upper().split(";")
        key = key.rsplit(".", 1)[-1]
        # Do not misinterpret a transfer-encoded, URI or binary field as plain text.
        if any(
            p.startswith(("ENCODING=", "CHARSET=")) and p not in {"CHARSET=UTF-8"} for p in params
        ):
            continue
        text = _unescape(value)
        if not text:
            continue
        if key == "N":
            parts = _split_escaped(value)
            if len(parts) >= 2:
                data.setdefault("last_name", _unescape(parts[0]))
                data.setdefault("first_name", _unescape(parts[1]))
        elif key == "FN":
            data.setdefault("_formatted", text)
        elif key in ("TITLE", "ORG", "URL", "ADR"):
            field = {"TITLE": "job_title", "ORG": "company", "URL": "website", "ADR": "address"}[
                key
            ]
            if key in ("ADR", "ORG"):
                text = ", ".join(v for p in _split_escaped(value) if (v := _unescape(p)))
            data.setdefault(field, text)
        elif key == "TEL":
            if text.lower().startswith("tel:"):
                text = text[4:]
            types = set(re.split(r"[,=;]", ";".join(params).replace('"', "")))
            field = (
                "faxes"
                if "FAX" in types
                else "mobile_phones"
                if types & {"CELL", "MOBILE"}
                else "work_phones"
            )
            if text:
                multi[field].append(text)
        elif key == "EMAIL":
            multi["emails"].append(text)
        # Notes, UID, photos, links to external content, and unknown properties
        # are intentionally not imported. The review note starts empty.
    formatted = data.pop("_formatted", "")
    if formatted and not (data.get("first_name") or data.get("last_name")):
        data["first_name"], data["last_name"] = _name_parts(formatted)
    return _contact_from_parts(data, {key: _unique(values) for key, values in multi.items()})


def _parse_mecard(payload: str) -> Contact | None:
    if not payload.upper().startswith("MECARD:") or not payload.endswith(";;"):
        return None
    data: dict[str, str] = {}
    emails: list[str] = []
    phones: list[str] = []
    for part in _split_escaped(payload[7:]):
        key, sep, raw = part.partition(":")
        if not sep:
            continue
        value = _unescape(raw)
        if not value:
            continue
        key = key.upper()
        if key == "N":
            data.setdefault("first_name", _name_parts(value)[0])
            data.setdefault("last_name", _name_parts(value)[1])
        elif key == "TEL":
            phones.append(value)
        elif key == "EMAIL":
            emails.append(value)
        elif key in {"ORG", "TITLE", "URL", "ADR"}:
            data.setdefault(
                {"ORG": "company", "TITLE": "job_title", "URL": "website", "ADR": "address"}[key],
                value,
            )
    return _contact_from_parts(data, {"emails": _unique(emails), "work_phones": _unique(phones)})


def parse_contact_qr(payload: str) -> Contact | None:
    """Parse a bounded raw contact QR payload, never follow a URI."""
    if not isinstance(payload, str) or not payload or len(payload) > _MAX_PAYLOAD:
        return None
    payload = payload.strip()
    if payload.upper().startswith("BEGIN:VCARD"):
        result = _parse_vcard(payload)
    elif payload.upper().startswith("MECARD:"):
        result = _parse_mecard(payload)
    else:
        return None
    return result if result and any(getattr(result, f.name) for f in fields(result)) else None


def read_contact_qr_payloads(picture: Path | str) -> tuple[str, ...]:
    """Read raw multiline contact QR codes offline using Scan's zxing backend.

    Scan's spoken barcode API intentionally flattens text for accessibility;
    here the line breaks are structural and must be retained. No contact
    content is logged on failure.
    """
    try:
        import zxingcpp
        from PIL import Image

        with Image.open(picture) as image:
            codes = zxingcpp.read_barcodes(image.convert("L"))
        results = []
        for result in codes[:8]:
            kind = getattr(getattr(result, "format", None), "name", "")
            if kind not in {"QRCode", "MicroQRCode", "RMQRCode"}:
                continue
            # zxing text rendering can transform vCard/ECI payloads, so prefer
            # actual bytes if valid UTF-8, otherwise use its decoded text.
            raw = getattr(result, "bytes", None)
            try:
                text = raw.decode("utf-8-sig") if isinstance(raw, bytes) else result.text
            except UnicodeError:
                text = result.text
            if isinstance(text, str) and len(text) <= _MAX_PAYLOAD and parse_contact_qr(text):
                results.append(text)
        return tuple(dict.fromkeys(results))
    except Exception:  # noqa: BLE001 - an unreadable QR never prevents OCR review
        return ()


def _from_text(text: str) -> ContactSuggestions:
    lines = [_clean(line) for line in text[:_MAX_PAYLOAD].splitlines() if line.strip()]
    data: dict[str, str] = {}
    provenance: dict[str, str] = {}
    warnings: list[str] = []
    phones: dict[str, list[str]] = {"work_phones": [], "mobile_phones": [], "faxes": []}
    emails: list[str] = []
    address: list[str] = []
    possible_names: list[str] = []

    def put(field: str, value: str, *, guessed: bool = False) -> None:
        if value and field not in data:
            data[field] = value
            provenance[field] = "OCR suggestion: check card" if guessed else "OCR text: check card"

    for line in lines:
        match = _LABEL.match(line)
        label = match["label"].lower() if match else ""
        value = match["value"] if match else line
        if label in {"name", "contact", "first name", "last name"}:
            if label in {"first name", "last name"}:
                put(label.replace(" ", "_"), value)
            else:
                first, last = _name_parts(value)
                put("first_name", first)
                put("last_name", last)
            continue
        if label in {"company", "organization", "organisation", "org"}:
            put("company", value)
            continue
        if label in {"title", "position", "job title", "role"}:
            put("job_title", value)
            continue
        if label in {"address", "mailing address"}:
            address.append(value)
            continue
        found_emails = _EMAIL.findall(line)
        urls = _WEB.findall(line)
        emails.extend(found_emails)
        for url in urls:
            put("website", url.rstrip(".,;:)"))
        if found_emails or urls:
            continue
        if _STREET.match(line) or _POSTCODE.search(line):
            address.append(line)
            continue
        if label in {"tel", "telephone", "phone", "work", "office", "mobile", "cell", "fax"}:
            phone_field = (
                "faxes"
                if label == "fax"
                else "mobile_phones"
                if label in {"mobile", "cell"}
                else "work_phones"
            )
            phones[phone_field].extend(
                p for p in _PHONE.findall(value) if 7 <= sum(c.isdigit() for c in p) <= 20
            )
            continue
        if line and (
            line[0] in "+("
            or line[0].isdigit()
            or re.match(r"^(?:tel|phone|mobile|cell|fax)\b", line, re.I)
        ):
            phone_field = (
                "faxes"
                if re.match(r"^fax\b", line, re.I)
                else "mobile_phones"
                if re.match(r"^(?:cell|mobile)\b", line, re.I)
                else "work_phones"
            )
            numbers = [p for p in _PHONE.findall(line) if 7 <= sum(c.isdigit() for c in p) <= 20]
            if numbers:
                phones[phone_field].extend(numbers)
                continue
        if _ORG.search(line):
            put("company", line, guessed=True)
        elif _TITLE.search(line) and len(line) <= 100:
            put("job_title", line, guessed=True)
        elif _NAMES.fullmatch(line) and len(line) <= 100:
            possible_names.append(line)

    if not (data.get("first_name") or data.get("last_name")) and len(possible_names) == 1:
        first, last = _name_parts(possible_names[0])
        put("first_name", first, guessed=True)
        put("last_name", last, guessed=True)
    elif len(possible_names) > 1:
        warnings.append("Several possible names; check recognized text and enter the name.")
    if address:
        put("address", "\n".join(_unique(address)))
    multi = {key: _unique(values) for key, values in phones.items()}
    multi["emails"] = _unique(emails)
    provenance.update({key: "OCR text: check card" for key, values in multi.items() if values})
    return ContactSuggestions(_contact_from_parts(data, multi), provenance, tuple(warnings))


def suggest_contact(text: str, qr_payloads: Iterable[str] = ()) -> ContactSuggestions:
    """Return conservative, editable field suggestions. A valid QR field wins.

    Conflicting contact codes are ambiguous, so don't choose one or combine two
    identities; keep only OCR suggestions and ask the user to check the card.
    """
    ocr = _from_text(text)
    unique_qr = tuple(
        dict.fromkeys(c for p in islice(qr_payloads, 8) if (c := parse_contact_qr(p)) is not None)
    )
    if len(unique_qr) != 1:
        if len(unique_qr) > 1:
            return ContactSuggestions(
                ocr.contact,
                ocr.provenance,
                (
                    *ocr.warnings,
                    "Conflicting contact QR codes; review the card. QR fields were not copied.",
                ),
            )
        return ocr
    qr = unique_qr[0]
    values: dict[str, str] = {}
    multi: dict[str, tuple[str, ...]] = {}
    provenance = dict(ocr.provenance)
    for f in fields(Contact):
        qr_value = getattr(qr, f.name)
        value = qr_value or getattr(ocr.contact, f.name)
        if isinstance(value, str):
            values[f.name] = value
        else:
            multi[f.name] = value
        if qr_value:
            provenance[f.name] = "Contact QR code: check card"
    return ContactSuggestions(_contact_from_parts(values, multi), provenance, ocr.warnings)
