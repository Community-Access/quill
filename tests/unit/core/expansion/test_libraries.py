"""Shared and subscribed libraries (IW-LIB-1 to IW-LIB-10, IW-ORG-4, IW-WRITE-1, IW-SEL-4).

Behavioural: each test subscribes, checks, updates or removes through the one
service the Libraries window uses, against real files in a temporary folder
and a fake web getter. No test touches the network.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary, try_expand
from quill.core.expansion.conflicts import incoming_conflicts, subscribed_conflicts
from quill.core.expansion.libraries import builtin, community, layering, publish, team, web
from quill.core.expansion.libraries.content import (
    ENTRIES_FILE,
    parse_library_bytes,
    read_library_path,
)
from quill.core.expansion.libraries.manifest import (
    MANIFEST_FILE,
    LibraryRefusedError,
    parse_manifest_text,
    refusal,
)
from quill.core.expansion.libraries.service import LibraryService, describe_subscription
from quill.core.expansion.libraries.store import STORE_FILE, load_subscriptions


def _user(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _mine(trigger: str, text: str = "") -> Abbreviation:
    return Abbreviation(
        id=f"mine-{trigger}", abbreviation=trigger, expansion=text or f"my {trigger}"
    )


def _library_file(path: Path, version: str = "1.0.0", rows: Any = None, **manifest: Any) -> Path:
    payload = {
        "manifest": {"name": "Help desk replies", "version": version, **manifest},
        "abbreviations": rows
        if rows is not None
        else [
            {"abbreviation": "thx", "expansion": "Thank you for writing to us."},
            {"abbreviation": "sig", "expansion": "The help desk"},
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


# -- IW-LIB-1: the manifest ---------------------------------------------------------


def test_the_prd_manifest_reads_and_a_higher_min_inkwell_is_refused_in_words() -> None:
    manifest = parse_manifest_text(
        "name: Accessibility Support Replies\nversion: 1.4.0\nauthor: Community Access\n"
        "description: Stock replies for the help desk\nmin_inkwell: 1.2\nuses: fields, keys\n"
    )
    assert manifest.name == "Accessibility Support Replies"
    assert manifest.uses == ("fields", "keys")
    assert manifest.powerful == ("keys",)
    assert refusal(manifest) == (
        "Accessibility Support Replies needs Quill Inkwell 1.2 or later, and this one "
        "reads libraries up to 1.0.0, so it was not added."
    )


def test_a_feature_inkwell_lacks_and_a_bad_version_are_refused() -> None:
    assert "uses scripts, which Quill Inkwell does not have" in refusal(
        parse_manifest_text("name: X\nversion: 1.0\nuses: scripts")
    )
    assert "no version number" in refusal(parse_manifest_text("name: X\nversion: soon"))
    assert refusal(parse_manifest_text("name: X\nversion: 1.0\nmin_inkwell: 1.0")) == ""


def test_a_refused_library_is_said_and_nothing_is_subscribed(tmp_path: Path) -> None:
    path = _library_file(tmp_path / "lib.inkwell-library.json", min_inkwell="9.0")
    service = LibraryService(tmp_path / "data")
    outcome = service.subscribe("file", str(path), _user())
    assert outcome.status == "refused"
    assert "needs Quill Inkwell 9.0 or later" in outcome.sentence
    assert service.subscriptions == []


def test_a_library_that_presses_keys_is_added_with_those_entries_off_and_asks(
    tmp_path: Path,
) -> None:
    rows = [
        {"abbreviation": "frm", "expansion": "Ana${key:Tab}Smith${key:Enter}"},
        {"abbreviation": "thx", "expansion": "Thanks"},
    ]
    path = _library_file(tmp_path / "lib.json", rows=rows, uses="keys")
    service = LibraryService(tmp_path / "data")
    outcome = service.subscribe("file", str(path), _user())
    assert outcome.status == "added"
    assert outcome.held_back == 1
    assert "1 that press keys stay off until you allow them" in outcome.sentence
    joined = service.layered(_user())
    frm = next(a for a in joined.abbreviations if a.abbreviation == "frm")
    assert frm.enabled is False  # IW-LIB-8: does not fire until allowed
    assert frm not in joined.enabled_only()
    service.set_allow_keys(outcome.subscription.id, True)  # type: ignore[union-attr]
    frm = next(a for a in service.layered(_user()).abbreviations if a.abbreviation == "frm")
    assert frm.enabled is True


# -- IW-LIB-8: data only --------------------------------------------------------------


def test_a_library_carries_no_usage_and_a_bad_file_is_refused() -> None:
    content = parse_library_bytes(
        json.dumps({
            "manifest": {"name": "N", "version": "1"},
            "abbreviations": [{"abbreviation": "a", "expansion": "b", "usage_count": 99}, "junk"],
        }).encode()
    )
    assert [e.usage_count for e in content.entries] == [0]
    assert content.skipped == ["Entry 2 is not an abbreviation."]
    with pytest.raises(LibraryRefusedError, match="not an Inkwell library"):
        parse_library_bytes(b"<html>")


# -- IW-LIB-2 and IW-LIB-3: files and folders, watched ---------------------------------


def test_changing_a_subscribed_file_updates_it_and_says_the_counts(tmp_path: Path) -> None:
    path = _library_file(tmp_path / "lib.json")
    service = LibraryService(tmp_path / "data")
    sub = service.subscribe("file", str(path), _user()).subscription
    assert sub is not None
    assert service.due_for_check() == []  # nothing changed: nothing read
    _library_file(
        path,
        version="1.4",
        rows=[
            {"abbreviation": "thx", "expansion": "Thank you very much."},
            {"abbreviation": "new1", "expansion": "one"},
            {"abbreviation": "new2", "expansion": "two"},
        ],
    )
    import os

    os.utime(path, ns=(1, 10**18))
    assert service.due_for_check() == [sub]
    outcome = service.check(sub.id, _user())
    assert outcome.sentence == "Help desk replies updated to 1.4: 2 new, 1 changed, 1 removed."
    assert sub.last_change == ["New: new1", "New: new2", "Changed: thx", "Removed: sig"]
    # Kept across a restart: the copy and the order are on disk.
    again = LibraryService(tmp_path / "data")
    again.load()
    assert [e.abbreviation for e in again.content(sub.id).entries] == ["thx", "new1", "new2"]  # type: ignore[union-attr]


def test_a_folder_library_reads_its_manifest_and_entries(tmp_path: Path) -> None:
    folder = tmp_path / "share" / "Team"
    folder.mkdir(parents=True)
    (folder / MANIFEST_FILE).write_text("name: Team\nversion: 2.0\n", encoding="utf-8")
    (folder / ENTRIES_FILE).write_text(
        json.dumps({"abbreviations": [{"abbreviation": "addr", "expansion": "1 Main St"}]}),
        encoding="utf-8",
    )
    service = LibraryService(tmp_path / "data")
    outcome = service.subscribe("folder", str(folder), _user())
    assert outcome.sentence == "Subscribed to Team 2.0: 1 entry."
    (folder / MANIFEST_FILE).write_text("name: Team\nversion: 2.1\n", encoding="utf-8")
    (folder / ENTRIES_FILE).write_text(
        json.dumps({"abbreviations": [{"abbreviation": "addr", "expansion": "2 Main St"}]}),
        encoding="utf-8",
    )
    assert service.check(outcome.subscription.id, _user()).sentence == (  # type: ignore[union-attr]
        "Team updated to 2.1: 1 changed."
    )


def test_a_folder_without_a_manifest_is_not_a_library(tmp_path: Path) -> None:
    with pytest.raises(LibraryRefusedError, match="has no inkwell-library.txt"):
        read_library_path(tmp_path)


# -- IW-LIB-4: web addresses, with consent, once a day --------------------------------


class FakeWeb:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.calls: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        return self.data


def _web_bytes(version: str = "1.0.0") -> bytes:
    return json.dumps({
        "manifest": {"name": "Web replies", "version": version},
        "abbreviations": [{"abbreviation": "wr", "expansion": "From the web"}],
    }).encode()


def test_no_request_is_made_before_consent_and_http_is_refused(tmp_path: Path) -> None:
    fake = FakeWeb(_web_bytes())
    service = LibraryService(tmp_path / "data", get=fake)
    refused = service.subscribe("web", "https://example.org/r.json", _user())
    assert refused.status == "refused" and "only after you agree" in refused.sentence
    plain = service.subscribe("web", "http://example.org/r.json", _user(), consented=True)
    assert plain.status == "refused" and "https" in plain.sentence
    assert fake.calls == []
    assert "once a day" in web.consent_sentence("https://example.org/r.json")
    added = service.subscribe("web", "https://example.org/r.json", _user(), consented=True)
    assert added.status == "added" and fake.calls == ["https://example.org/r.json"]


def test_a_web_library_is_checked_at_most_once_a_day_unless_asked(tmp_path: Path) -> None:
    fake, clock = FakeWeb(_web_bytes()), Clock()
    service = LibraryService(tmp_path / "data", get=fake, now=clock)
    sub = service.subscribe(
        "web", "https://example.org/r.json", _user(), consented=True
    ).subscription
    assert sub is not None and len(fake.calls) == 1
    clock.now += timedelta(hours=23)
    assert service.due_for_check() == []
    assert service.check(sub.id, _user()).status == "not_due"
    assert len(fake.calls) == 1
    assert service.check(sub.id, _user(), on_demand=True).status == "unchanged"
    assert len(fake.calls) == 2
    clock.now += timedelta(hours=23)
    assert service.due_for_check() == []  # the on-demand check restarted the day
    clock.now += timedelta(hours=2)
    assert service.due_for_check() == [sub]


def test_a_failed_web_check_keeps_the_copy_and_waits_a_day(tmp_path: Path) -> None:
    fake, clock = FakeWeb(_web_bytes()), Clock()
    service = LibraryService(tmp_path / "data", get=fake, now=clock)
    sub = service.subscribe(
        "web", "https://example.org/r.json", _user(), consented=True
    ).subscription
    assert sub is not None

    def broken(_url: str) -> bytes:
        raise LibraryRefusedError("The address could not be reached.")

    service._get = broken
    clock.now += timedelta(days=2)
    outcome = service.check(sub.id, _user())
    assert outcome.status == "failed" and "could not be checked" in outcome.sentence
    assert [a.abbreviation for a in service.layered(_user()).abbreviations] == ["wr"]
    assert service.due_for_check() == []


def test_safe_mode_checks_no_web_address(tmp_path: Path) -> None:
    fake = FakeWeb(_web_bytes())
    service = LibraryService(tmp_path / "data", get=fake, safe_mode=True)
    assert service.subscribe("web", "https://e.org/r", _user(), consented=True).status == "refused"
    assert fake.calls == []


def test_a_signed_library_is_verified_with_the_feed_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nacl = pytest.importorskip("nacl.signing")
    from quill.core.updater import feed

    key = nacl.SigningKey.generate()
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda *_a: [bytes(key.verify_key)])
    data = _web_bytes()
    good = b"sig: " + base64.b64encode(key.sign(data).signature) + b"\n"
    pages = {"https://e.org/r.json": data, "https://e.org/r.json.sig": good}
    assert web.fetch_signed("https://e.org/r.json", pages.__getitem__) == data
    pages["https://e.org/r.json"] = data + b" "
    with pytest.raises(LibraryRefusedError, match="not signed by QUILL"):
        web.fetch_signed("https://e.org/r.json", pages.__getitem__)


def test_the_web_fetch_is_a_reviewed_egress_site() -> None:
    from quill.tools.network_egress_entries import _REVIEWED_EGRESS

    assert "core/expansion/libraries/web.py::fetch_bytes" in _REVIEWED_EGRESS


# -- IW-LIB-5: the community page --------------------------------------------------------


def test_the_community_list_keeps_only_https_libraries() -> None:
    data = json.dumps({
        "libraries": [
            {"name": "Help desk", "description": "Replies", "address": "https://e.org/h.json"},
            {"name": "Plain", "address": "http://e.org/p.json"},
        ]
    }).encode()
    found = community.parse_community(data)
    assert [c.row for c in found] == ["Help desk: Replies"]


# -- IW-LIB-6: read-only layering, and its precedence ----------------------------------


def test_your_entries_come_first_then_subscriptions_in_your_order(tmp_path: Path) -> None:
    first = _library_file(tmp_path / "a.json", rows=[{"abbreviation": "sig", "expansion": "A"}])
    second = tmp_path / "b.json"
    second.write_text(
        json.dumps({
            "manifest": {"name": "Second", "version": "1"},
            "abbreviations": [
                {"abbreviation": "sig", "expansion": "B"},
                {"abbreviation": "only", "expansion": "only B"},
            ],
        }),
        encoding="utf-8",
    )
    service = LibraryService(tmp_path / "data")
    a = service.subscribe("file", str(first), _user()).subscription
    b = service.subscribe("file", str(second), _user()).subscription
    assert a is not None and b is not None
    lib = service.layered(_user())
    assert [(e.abbreviation, e.expansion) for e in lib.abbreviations] == [
        ("sig", "A"),
        ("only", "only B"),
    ]
    assert all(layering.is_library_entry(e) for e in lib.abbreviations)
    assert service.move(b.id, -1) == "Second is now 1 of 2, after your own entries."
    assert service.layered(_user()).abbreviations[0].expansion == "B"
    mine = service.layered(_user(_mine("sig", "Mine")))
    assert [e.expansion for e in mine.abbreviations if e.abbreviation == "sig"] == ["Mine"]
    hit = try_expand("x sig ", 6, mine)
    assert hit is not None and hit.resolved_text == "Mine"
    assert try_expand("x only ", 7, mine).resolved_text == "only B"  # type: ignore[union-attr]


def test_a_copy_to_my_abbreviations_wins_and_is_yours(tmp_path: Path) -> None:
    path = _library_file(tmp_path / "a.json")
    service = LibraryService(tmp_path / "data")
    service.subscribe("file", str(path), _user())
    user = _user()
    original = next(e for e in service.layered(user).abbreviations if e.abbreviation == "sig")
    copy = layering.copy_to_mine(original, user)
    assert not layering.is_library_entry(copy) and copy in user.abbreviations
    copy.expansion = "Edited"
    joined = service.layered(user)
    assert [e.expansion for e in joined.abbreviations if e.abbreviation == "sig"] == ["Edited"]
    assert layering.subscription_of(original) == service.subscriptions[0].id


def test_conflicts_are_said_on_subscribe_and_on_update(tmp_path: Path) -> None:
    path = _library_file(tmp_path / "a.json")
    service = LibraryService(tmp_path / "data")
    user = _user(_mine("sig"))
    outcome = service.subscribe("file", str(path), user)
    assert outcome.conflicts == [
        "sig from Help desk replies is not used, because your own abbreviations already has sig"
    ]
    assert "trigger is already yours or another library's" in outcome.sentence
    _library_file(path, version="1.1", rows=[{"abbreviation": "sig", "expansion": "x"}])
    import os

    os.utime(path, ns=(1, 10**18))
    updated = service.check(service.subscriptions[0].id, user)
    assert updated.status == "updated" and updated.conflicts
    assert "already taken" in updated.sentence


# -- IW-ORG-4: the subscribed-library conflict, said on save ---------------------------


def test_saving_your_entry_says_a_clash_with_a_subscribed_library() -> None:
    libs = [("Help desk replies", [_mine("sig2"), _mine("addr")])]
    assert subscribed_conflicts(_mine("sig"), libs) == [
        "sig is also the start of sig2 in the Help desk replies library"
    ]
    assert subscribed_conflicts(_mine("addr"), libs) == [
        "addr is also the trigger of another abbreviation in the Help desk replies "
        "library, and yours is the one that expands"
    ]
    assert incoming_conflicts("L", [_mine("a")], [("your own abbreviations", [_mine("ab")])]) == [
        "a from L is the start of ab in your own abbreviations"
    ]


def test_the_edit_window_asks_the_running_apps_subscriptions(tmp_path: Path) -> None:
    from quill.core.expansion.libraries.service import set_active, subscribed_problems

    service = LibraryService(tmp_path / "data")
    service.subscribe("file", str(_library_file(tmp_path / "a.json")), _user())
    assert subscribed_problems(_mine("sig")) == []  # nothing registered: QUILL's case
    set_active(service)
    try:
        assert subscribed_problems(_mine("sig")) == [
            "sig is also the trigger of another abbreviation in the Help desk replies "
            "library, and yours is the one that expands"
        ]
    finally:
        set_active(None)
    assert subscribed_problems(_mine("sig")) == []


# -- IW-LIB-7: pinned, automatic, removal ---------------------------------------------


def test_a_pinned_library_does_not_update_and_removal_leaves_yours(tmp_path: Path) -> None:
    path = _library_file(tmp_path / "a.json")
    data = tmp_path / "data"
    service = LibraryService(data)
    sub = service.subscribe("file", str(path), _user()).subscription
    assert sub is not None
    service.set_pinned(sub.id, True)
    _library_file(path, version="2.0", rows=[{"abbreviation": "z", "expansion": "z"}])
    import os

    os.utime(path, ns=(1, 10**18))
    outcome = service.check(sub.id, _user())
    assert outcome.status == "waiting"
    assert "2.0 is available. It is pinned at 1.0.0" in outcome.sentence
    assert sub.waiting_version == "2.0"
    assert "2.0 is waiting" in describe_subscription(sub, 1)
    assert [e.abbreviation for e in service.layered(_user()).abbreviations] == ["thx", "sig"]
    taken = service.check(sub.id, _user(), take_pinned=True)
    assert taken.status == "updated" and sub.version == "2.0"
    user = _user(_mine("mine"))
    said = service.remove(sub.id)
    assert (
        said == "Removed Help desk replies and its 1 entry. Your own abbreviations are unchanged."
    )
    assert [e.abbreviation for e in service.layered(user).abbreviations] == ["mine"]
    assert load_subscriptions(data) == []
    assert not list((data / "inkwell-libraries").glob("*.json"))


def test_a_damaged_subscriptions_file_is_no_subscriptions(tmp_path: Path) -> None:
    (tmp_path / STORE_FILE).write_text("{nope", encoding="utf-8")
    assert load_subscriptions(tmp_path) == []


# -- IW-LIB-9: publish your own --------------------------------------------------------


def test_an_exported_group_subscribes_cleanly_on_another_computer(tmp_path: Path) -> None:
    user = _user(
        Abbreviation(
            id="1",
            abbreviation="hd1",
            expansion="Hello ${field:Name}",
            category="Desk",
            usage_count=40,
        ),
        Abbreviation(id="2", abbreviation="hd2", expansion="Bye", category="Desk"),
        Abbreviation(id="3", abbreviation="home", expansion="not shared"),
    )
    share = tmp_path / "share"
    folder = publish.export_group(user, "Desk", share, name="Desk replies", version="1.0.0")
    text = (folder / MANIFEST_FILE).read_text(encoding="utf-8")
    assert "uses: fields" in text
    assert "usage_count" not in (folder / ENTRIES_FILE).read_text(encoding="utf-8")
    other = LibraryService(tmp_path / "other-computer")
    outcome = other.subscribe("folder", str(folder), _user())
    assert outcome.sentence == "Subscribed to Desk replies 1.0.0: 2 entries."
    single = next(folder.glob("*.inkwell-library.json"))
    assert len(parse_library_bytes(single.read_bytes()).entries) == 2
    with pytest.raises(LibraryRefusedError, match="Raise the version, to 1.0.1 or later"):
        publish.export_group(user, "Desk", share, name="Desk replies", version="1.0.0")
    user.abbreviations[1].expansion = "Goodbye"
    publish.export_group(user, "Desk", share, name="Desk replies", version="1.1.0")
    sub = other.subscriptions[0]
    assert other.due_for_check() == [sub]
    assert other.check(sub.id, _user()).sentence == "Desk replies updated to 1.1.0: 1 changed."


def test_an_empty_group_and_the_next_version() -> None:
    with pytest.raises(LibraryRefusedError, match="no abbreviations"):
        publish.export_group(_user(), "None", Path("."), name="x", version="1")
    assert publish.next_version("1.4") == "1.4.1"
    assert publish.next_version("") == "1.0.0"


# -- IW-LIB-10: the editable team library ----------------------------------------------


def test_two_people_editing_the_same_entry_are_warned_never_overwritten(tmp_path: Path) -> None:
    user = _user(Abbreviation(id="1", abbreviation="sig", expansion="Team", category="T"))
    folder = publish.export_group(user, "T", tmp_path, name="Team", version="1.0.0")
    ana_base = read_library_path(folder).entries[0]
    ben_base = read_library_path(folder).entries[0]
    from dataclasses import replace

    said = team.save_shared_entry(folder, ana_base, replace(ana_base, expansion="Ana's"))
    assert said == "Saved sig in Team, now version 1.0.1. Everybody subscribed is told."
    with pytest.raises(team.EditConflictError, match="It now says: Ana's"):
        team.save_shared_entry(folder, ben_base, replace(ben_base, expansion="Ben's"))
    assert read_library_path(folder).entries[0].expansion == "Ana's"
    with pytest.raises(team.EditConflictError, match="already has sig"):
        team.save_shared_entry(folder, None, Abbreviation(id="", abbreviation="SIG", expansion="x"))
    assert "Added hi" in team.save_shared_entry(
        folder, None, Abbreviation(id="", abbreviation="hi", expansion="Hello")
    )


# -- IW-WRITE-1 and IW-SEL-4: the built-in libraries -----------------------------------


def test_link_produces_a_correct_markdown_link_from_two_answers() -> None:
    from quill.core.expansion.template_fill import form_specs, render

    content = builtin.builtin_library("markdown")
    assert content is not None and content.manifest.name == "Markdown"
    link = next(e for e in content.entries if e.abbreviation == ";link")
    specs = form_specs(link.expansion)
    assert [s.label for s in specs] == ["Link text", "Address"]
    answers = {specs[0].key: "QUILL", specs[1].key: "https://quillforall.org"}
    assert render(link.expansion, answers) == "[QUILL](https://quillforall.org)"


def test_the_builtin_libraries_have_no_conflicts_among_themselves() -> None:
    from quill.core.expansion.conflicts import library_conflicts

    entries = [e for key in builtin.BUILTIN_KEYS for e in builtin.builtin_library(key).entries]  # type: ignore[union-attr]
    assert library_conflicts(entries) == []


def test_dl_types_the_real_downloads_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import known_folders

    monkeypatch.setattr(known_folders, "known_folder", lambda name: f"D:\\Moved\\{name}")
    service = LibraryService(tmp_path / "data")
    assert service.subscribe("builtin", "folders", _user()).sentence.startswith(
        "Subscribed to Folders 1.0.0: 8 entries."
    )
    hit = try_expand("save to ;dl ", 12, service.layered(_user()))
    assert hit is not None and hit.resolved_text == "D:\\Moved\\Downloads"


def test_folder_tokens_resolve_and_an_unknown_one_stays_visible() -> None:
    from quill.core.expansion.folders import folder_problems, resolve_folders

    look = {"Documents": "C:\\Docs"}.get
    assert resolve_folders("${folder:documents}\\x", look) == "C:\\Docs\\x"
    assert resolve_folders("${folder:Attic}", look) == "${folder:Attic}"
    assert folder_problems("${folder:Attic}")[0].startswith("Attic is not a folder Inkwell knows")


def test_known_folders_off_windows_fall_back_under_home(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import known_folders

    monkeypatch.setattr(known_folders.sys, "platform", "linux")
    assert known_folders.known_folder("Downloads") == str(Path.home() / "Downloads")
    assert known_folders.known_folder("Nowhere") is None
