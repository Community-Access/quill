"""Safe, local vCard export for reviewed contacts.

No account writes or network use. Every output is built before publication,
published without replacing an existing path, and rolled back on batch failure.
"""

from __future__ import annotations

import os
import re
import tempfile
import unicodedata
from collections.abc import Sequence
from pathlib import Path

from quill.io.scanning.contact_fields import Contact

_MAX_CONTACTS = 10
_MAX_FIELD = 4096
_MAX_MULTIPLE = 20
#: Windows refuses to rename onto a name that is taken; other systems replace it.
_RENAME_KEEPS_EXISTING = os.name == "nt"
_RESERVED = re.compile(r"(?i)^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)")


def _escape(text: str) -> str:
    if not isinstance(text, str) or len(text) > _MAX_FIELD:
        raise ValueError("A contact field is too long or is not text.")
    if any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} and c not in "\r\n\t" for c in text):
        raise ValueError("A contact field contains an unsupported control character.")
    return (
        text
        .replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\t", " ")
    )


def _fold(line: str) -> str:
    """Fold at 75 UTF-8 octets (continuations include one leading space)."""
    output: list[str] = []
    current = ""
    count = 0
    for char in line:
        width = len(char.encode("utf-8"))
        if count + width > 75:
            output.append(current)
            current = " "
            count = 1
        current += char
        count += width
    output.append(current)
    return "\r\n".join(output)


def _display_name(contact: Contact) -> str:
    """vCard requires FN; use an existing reviewed value, never an invented one."""
    return (
        " ".join(v for v in (contact.first_name.strip(), contact.last_name.strip()) if v)
        or contact.company.strip()
        or next((v for v in contact.emails if v.strip()), "")
        or next(
            (
                v
                for v in (*contact.work_phones, *contact.mobile_phones, *contact.faxes)
                if v.strip()
            ),
            "",
        )
        or contact.website.strip()
        or contact.address.strip()
        or contact.job_title.strip()
    )


def _lines(contact: Contact, version: str) -> list[str]:
    name = _display_name(contact)
    if not name:
        raise ValueError("A contact is empty. Review or skip it before saving.")
    result = [
        "BEGIN:VCARD",
        f"VERSION:{version}",
        "FN:" + _escape(name),
        "N:" + _escape(contact.last_name) + ";" + _escape(contact.first_name) + ";;;",
    ]
    for prefix, value in (
        ("ORG", contact.company),
        ("TITLE", contact.job_title),
        ("NOTE", contact.note),
    ):
        if value.strip():
            result.append(f"{prefix}:{_escape(value)}")
    for kind, values in (
        ("WORK,VOICE", contact.work_phones),
        ("CELL", contact.mobile_phones),
        ("WORK,FAX", contact.faxes),
        ("INTERNET", contact.emails),
    ):
        if not isinstance(values, tuple) or len(values) > _MAX_MULTIPLE:
            raise ValueError("Too many values in a contact field.")
        for value in values:
            if not value.strip():
                continue
            if kind == "INTERNET":
                prefix = "EMAIL;TYPE=INTERNET" if version == "3.0" else "EMAIL"
            else:
                prefix = f"TEL;TYPE={kind}" + (";VALUE=text" if version == "4.0" else "")
            result.append(prefix + ":" + _escape(value))
    if contact.website.strip():
        # URL is a URI property, not TEXT. Refuse newline/control, preserve the
        # reviewed literal, never fetch or complete an address.
        if any(c.isspace() or unicodedata.category(c).startswith("C") for c in contact.website):
            raise ValueError("A website must be a single address without spaces.")
        result.append("URL:" + contact.website)
    if contact.address.strip():
        # Unstructured reviewed address retained exactly in ADR street slot.
        result.append("ADR;TYPE=WORK:;;" + _escape(contact.address) + ";;;;")
    result.append("END:VCARD")
    return result


def render_vcards(contacts: Sequence[Contact], *, version: str = "3.0") -> bytes:
    """Return portable UTF-8 vCard records, with CRLF and octet-aware folding."""
    if version not in {"3.0", "4.0"}:
        raise ValueError("Choose vCard version 3.0 or 4.0.")
    if not 1 <= len(contacts) <= _MAX_CONTACTS:
        raise ValueError("Review between one and ten contacts before saving.")
    return (
        "\r\n".join(_fold(line) for contact in contacts for line in _lines(contact, version))
        + "\r\n"
    ).encode("utf-8")


def _safe_stem(contact: Contact) -> str:
    name = (
        " ".join(v for v in (contact.first_name.strip(), contact.last_name.strip()) if v)
        or contact.company.strip()
    )
    cleaned = "".join(ch if ch.isalnum() or ch in " _-" else "_" for ch in name).strip(" ._-")[:80]
    if not cleaned or _RESERVED.match(cleaned):
        return "Contact"
    return cleaned


def _targets(contacts: Sequence[Contact], destination: Path, separate: bool) -> list[Path]:
    if separate:
        if not destination.is_dir():
            raise ValueError("Choose an existing folder for separate contact files.")
        seen: set[str] = set()
        targets = []
        for contact in contacts:
            stem = _safe_stem(contact)
            candidate = stem + ".vcf"
            suffix = 2
            while candidate.casefold() in seen:
                candidate = f"{stem}-{suffix}.vcf"
                suffix += 1
            seen.add(candidate.casefold())
            targets.append(destination / candidate)
        return targets
    if destination.suffix.lower() != ".vcf":
        raise ValueError("Choose a .vcf filename.")
    if not destination.parent.is_dir():
        raise ValueError("Choose an existing destination folder.")
    return [destination]


def _identity(path: Path) -> tuple[int, int]:
    stat = path.lstat()
    return stat.st_dev, stat.st_ino


def _publish(temporary: Path, target: Path, payload: bytes) -> None:
    """Give a complete staged file its final name; never replace an existing file.

    A hard link refuses a name that is taken, but exFAT and FAT32, which most USB
    sticks use, and some network folders have no hard links: Windows answers
    "Incorrect function". There, Windows' own rename refuses a taken name just as
    firmly. Elsewhere rename would replace, so the file is created exclusively.
    """
    try:
        os.link(temporary, target)
        return
    except FileExistsError:
        raise
    except OSError:
        pass
    if _RENAME_KEEPS_EXISTING:
        os.rename(temporary, target)
    else:
        _create_new(target, payload)


def _create_new(target: Path, payload: bytes) -> None:
    """Write *payload* to a name nobody has; take back our own file if that fails."""
    with open(target, "xb") as handle:
        stat = os.fstat(handle.fileno())
        try:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
            return
        except BaseException:
            handle.close()
            if _identity(target) == (stat.st_dev, stat.st_ino):
                target.unlink()
            raise


def export_contacts(
    contacts: Sequence[Contact],
    destination: Path,
    *,
    separate: bool = False,
    version: str = "3.0",
) -> tuple[Path, ...]:
    """Write reviewed contacts only; fail closed if destination exists.

    Each complete file is staged next to its final name, then published by
    :func:`_publish`, which cannot overwrite a pre-existing file, even during a
    race or on a drive without hard links. A batch failure removes only files
    published by this operation whose identities still match.
    """
    payloads = (
        [render_vcards([c], version=version) for c in contacts]
        if separate
        else [render_vcards(contacts, version=version)]
    )
    if not 1 <= len(contacts) <= _MAX_CONTACTS:
        raise ValueError("Review between one and ten contacts before saving.")
    targets = _targets(contacts, Path(destination), separate)
    if any(os.path.lexists(path) for path in targets):
        raise FileExistsError(
            "A contact file already exists; choose a different filename or folder."
        )
    staged: list[tuple[Path, Path, tuple[int, int]]] = []
    published: list[tuple[Path, tuple[int, int]]] = []
    try:
        for target, payload in zip(targets, payloads, strict=True):
            fd, tmp = tempfile.mkstemp(prefix=".quill-contact-", suffix=".tmp", dir=target.parent)
            temporary = Path(tmp)
            try:
                identity = _identity(temporary)
                staged.append((temporary, target, identity))
                with os.fdopen(fd, "wb") as handle:
                    fd = -1
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
            finally:
                if fd != -1:
                    os.close(fd)
        for (temporary, target, _), payload in zip(staged, payloads, strict=True):
            _publish(temporary, target, payload)
            published.append((target, _identity(target)))
    except BaseException:
        for target, identity in reversed(published):
            try:
                if _identity(target) == identity:
                    target.unlink()
            except OSError:
                # Never remove a replacement, and retain the original exception.
                pass
        raise
    finally:
        for temporary, _, identity in staged:
            try:
                if _identity(temporary) == identity:
                    temporary.unlink()
            except OSError:
                pass
    return tuple(targets)
