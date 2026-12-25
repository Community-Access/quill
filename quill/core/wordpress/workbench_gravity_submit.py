"""Test This Form for Gravity Forms, through its REST API v2 (complete.md 10B.3).

Split from :mod:`quill.core.wordpress.workbench_gravity` (GATE-11). Test values
QUILL can fill for each common field (:func:`sample_inputs`), read back from
the ``input_1: value`` lines the person edits (:func:`parse_inputs`), checked
by ``POST gf/v2/forms/{id}/submissions/validation`` -- which saves nothing --
and then sent by ``POST gf/v2/forms/{id}/submissions`` (:func:`submit`).
Gravity Forms answers a refused submission with HTTP 400 and its
``validation_messages``; :class:`~quill.core.wordpress.api.WordPressApiError`
keeps that body, so each refused field is named. Wx-free.
"""

from __future__ import annotations

import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any
from urllib.parse import urlsplit

from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.workbench_gravity import NS, _text, truthy

__all__ = [
    "SubmitAnswer",
    "TestInput",
    "is_practice_site",
    "is_test_entry",
    "parse_inputs",
    "sample_inputs",
    "submit",
]


@dataclass(frozen=True)
class TestInput:
    name: str
    label: str
    value: str


@dataclass(frozen=True)
class SubmitAnswer:
    valid: bool
    messages: dict[str, str] = field(default_factory=dict)
    entry_id: str = ""
    confirmation: str = ""
    problem: str = ""

    def lines(self, labels: Mapping[str, str]) -> list[str]:
        found = [f"{labels.get(k, 'Field ' + k)}: {_text(v)}" for k, v in self.messages.items()]
        if self.problem:
            found.append(self.problem)
        return found or ["Gravity Forms did not say which field it refused."]


def _date_sample(spec: Mapping[str, Any]) -> str:
    now = time.localtime()
    fmt = str(spec.get("dateFormat", "") or "mdy")
    y, m, d = f"{now.tm_year:04d}", f"{now.tm_mon:02d}", f"{now.tm_mday:02d}"
    sep = "-" if fmt.endswith("dash") else "." if fmt.endswith("dot") else "/"
    if fmt.startswith("dmy"):
        return sep.join((d, m, y))
    if fmt.startswith("ymd"):
        return sep.join((y, m, d))
    return sep.join((m, d, y))


_SAMPLES = {
    "text": "QUILL test",
    "hidden": "QUILL test",
    "textarea": "A test submission sent from QUILL's WordPress Workbench.",
    # Not example.com: Gravity Forms 2.9.15 and later reject an address at example.com or
    # domain.com as spam ("The email address entered is invalid", seen on the test site,
    # Gravity Forms 3.2.3.1, 2026-11-20). example.org is reserved as well and is not refused.
    "email": "quill-test@example.org",
    "phone": "555-0100",
    "website": "https://example.com",
    "number": "1",
}
_ADDRESS = {"1": "1 Test Street", "3": "Testville", "4": "Test State", "5": "12345"}
_SKIP = frozenset({"html", "section", "page", "captcha", "fileupload", "post_image", "signature"})


def sample_inputs(form: Mapping[str, Any]) -> tuple[list[TestInput], list[str]]:
    """Test values for each field QUILL can fill, and the labels of those it cannot."""
    found: list[TestInput] = []
    skipped: list[str] = []
    for spec in form.get("fields") or []:
        if not isinstance(spec, dict):
            continue
        kind = str(spec.get("inputType", "") or spec.get("type", ""))
        fid = str(spec.get("id", ""))
        label = str(spec.get("label", "") or f"Field {fid}")
        if kind in _SKIP or str(spec.get("visibility", "")) == "administrative":
            if kind not in ("html", "section", "page"):
                skipped.append(label)
            continue
        inputs = [
            i for i in spec.get("inputs") or [] if isinstance(i, dict) and not i.get("isHidden")
        ]
        choices = [c for c in spec.get("choices") or [] if isinstance(c, dict)]
        first = str(choices[0].get("value", "") or choices[0].get("text", "")) if choices else ""
        if kind == "checkbox" and inputs:
            name = "input_" + str(inputs[0].get("id", f"{fid}.1")).replace(".", "_")
            found.append(TestInput(name, f"{label}, {inputs[0].get('label', '')}", first or "1"))
        elif kind == "consent":
            found.append(TestInput(f"input_{fid}_1", label, "1"))
        elif kind in ("select", "radio", "multiselect", "poll", "survey", "quiz") and first:
            found.append(TestInput(f"input_{fid}", label, first))
        elif kind in ("name", "address") and inputs:
            for sub in inputs:
                part = str(sub.get("id", "")).partition(".")[2]
                value = _ADDRESS.get(part, "United States" if part == "6" else "")
                if kind == "name":
                    value = {"3": "Quill", "6": "Tester"}.get(part, "")
                if value:
                    name = "input_" + str(sub.get("id", "")).replace(".", "_")
                    found.append(TestInput(name, f"{label}, {sub.get('label', '')}", value))
        elif kind == "email" and inputs:
            for sub in inputs:
                name = "input_" + str(sub.get("id", "")).replace(".", "_")
                found.append(TestInput(name, f"{label}, {sub.get('label', '')}", _SAMPLES["email"]))
        elif kind == "time":
            # One string, not its three inputs: input_N_1..3 are refused with no message,
            # while "10:30 am" is stored as given (live, Gravity Forms 3.2.3.1, 2026-11-20).
            clock = "10:30" if str(spec.get("timeFormat", "") or "12") == "24" else "10:30 am"
            found.append(TestInput(f"input_{fid}", label, clock))
        elif kind == "date":
            found.append(TestInput(f"input_{fid}", label, _date_sample(spec)))
        elif kind == "phone" and str(spec.get("phoneFormat", "") or "standard") == "standard":
            # Gravity Forms' default phone format refuses "555-0100" ("Phone format:
            # (###) ###-####", live on the test site, 3.2.3.1, 2026-11-20).
            found.append(TestInput(f"input_{fid}", label, "(555) 555-0100"))
        elif kind == "number" and spec.get("rangeMin") not in (None, ""):
            found.append(TestInput(f"input_{fid}", label, str(spec["rangeMin"])))
        elif kind in _SAMPLES:
            found.append(TestInput(f"input_{fid}", label, _SAMPLES[kind]))
        elif spec.get("isRequired"):
            skipped.append(label)
    return found, skipped


def parse_inputs(text: str) -> dict[str, str]:
    """``input_1: value`` lines back into the body Gravity Forms takes."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        name, sep, value = line.partition(":")
        name = name.strip()
        if sep and re.fullmatch(r"input_\d+(_\d+)?", name):
            values[name] = value.strip()
    return values


def _answer(payload: Any, problem: str = "") -> SubmitAnswer:
    data = payload if isinstance(payload, dict) else {}
    messages = data.get("validation_messages") or {}
    messages = messages if isinstance(messages, dict) else {}
    valid = truthy(data.get("is_valid", False)) and not problem
    return SubmitAnswer(
        valid,
        {str(k): str(v) for k, v in messages.items()},
        str(data.get("entry_id", "") or ""),
        _text(data.get("confirmation_message", "")),
        problem,
    )


#: How many of the form's newest entries are read to find the test one.
_NEWEST = 20


def _entry_id(entry: Mapping[str, Any]) -> int:
    text = str(entry.get("id", "") or "")
    return int(text) if text.isdigit() else 0


def _newest_entries(api: Any, form_id: str, *, whole: bool) -> list[Mapping[str, Any]] | None:
    """The form's newest entries, newest first; ``None`` when they cannot be read."""
    params: dict[str, Any] = {
        "sorting[key]": "id",
        "sorting[direction]": "DESC",
        "paging[page_size]": _NEWEST if whole else 1,
    }
    if not whole:
        params["_field_ids"] = "id"
    try:
        found = api.get(f"{NS}/forms/{form_id}/entries", **params)
    except WordPressApiError:
        return None
    rows = found.get("entries") if isinstance(found, Mapping) else found
    return [row for row in rows if isinstance(row, Mapping)] if isinstance(rows, list) else []


def _same_words(kept: Any, sent: str) -> bool:
    return " ".join(str(kept or "").split()).casefold() == " ".join(sent.split()).casefold()


def is_test_entry(entry: Mapping[str, Any], form_id: str, values: Mapping[str, str]) -> bool:
    """Whether *entry* is the one this submission made, never merely the newest.

    A visitor can send the form in the same second. Two things mark ours: it
    came in through the submissions route (a visitor's ``source_url`` is the
    page the form is on), or every value sent is the value it holds.
    """
    path = urlsplit(str(entry.get("source_url", "") or "")).path.rstrip("/")
    if path.endswith(f"/forms/{form_id}/submissions"):
        return True
    sent = {
        name.removeprefix("input_").replace("_", "."): value
        for name, value in values.items()
        if value.strip()
    }
    return bool(sent) and all(_same_words(entry.get(key), value) for key, value in sent.items())


def _test_entry(api: Any, form_id: str, values: Mapping[str, str], before: int) -> str:
    """The id of the one new entry that is provably the test's, or ``""``."""
    newer = [
        entry
        for entry in _newest_entries(api, form_id, whole=True) or []
        if _entry_id(entry) > before and is_test_entry(entry, form_id, values)
    ]
    return str(_entry_id(newer[0])) if len(newer) == 1 else ""


def submit(
    api: Any, form_id: str, values: Mapping[str, str], *, validate_only: bool
) -> SubmitAnswer:
    """Validate (no entry is made) or submit *values*; a refusal comes back as the answer.

    Gravity Forms' submissions route does not say which entry it made (3.2.3.1 on
    the test site answers ``is_valid`` and the confirmation, no ``entry_id``), so a
    real submission reads the form's newest entry before, and afterwards looks
    among the newer ones for the single entry that :func:`is_test_entry` proves
    is the test's. Only that one is the entry Ctrl+Z moves to the Trash: "the
    newest" may be a visitor's (#4689 row 52). When the entries could not be
    read beforehand, or none or several qualify, no entry is named and nothing
    can be undone.
    """
    route = f"{NS}/forms/{form_id}/submissions" + ("/validation" if validate_only else "")
    seen = None if validate_only else _newest_entries(api, form_id, whole=False)
    try:
        answer = _answer(api.post(route, dict(values)))
    except WordPressApiError as exc:
        if exc.status == 400 and isinstance(exc.body, dict):
            return _answer(exc.body)
        if exc.status == 400:
            return _answer({}, exc.plain)
        raise
    if validate_only or not answer.valid or answer.entry_id or seen is None:
        return answer
    before = _entry_id(seen[0]) if seen else 0
    return replace(answer, entry_id=_test_entry(api, form_id, values, before))


def is_practice_site(url: str, name: str = "") -> bool:
    """A site on this computer, or the Practice Site, where a test entry costs nothing."""
    from quill.core.wordpress.workbench_practice import PRACTICE_NAME

    host = (urlsplit(url).hostname or "").lower()
    return (
        name == PRACTICE_NAME
        or host in ("localhost", "127.0.0.1", "::1")
        or host.endswith((".localhost", ".test"))
    )
