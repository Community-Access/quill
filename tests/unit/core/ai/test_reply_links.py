"""Paths and links in an AI reply (#2533): what each is, and what is offered.

The classifier is the safety design: a program, a script or a shortcut never
gets Open; a network path is never touched while listing; and everything is
classified again at the moment of use, so a file swapped after the list was
built is judged as what it is now.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from quill.core.ai import reply_links as links
from quill.core.ai.reply_links import (
    COPY,
    DOCUMENT,
    FOLDER,
    MISSING,
    NETWORK,
    OPEN,
    OTHER_LINK,
    PROGRAM,
    REVEAL,
    SCRIPT,
    SHORTCUT,
    UNSAFE,
    WEB,
    WEB_REFUSED,
    ReplyTarget,
    actions_for,
    classify_path,
    describe,
    find_in_messages,
    find_targets,
    open_question,
    recheck,
    refusal,
)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows paths")


def _local(_drive: str) -> str:
    return ""


def _make(tmp_path: Path, name: str, data: bytes = b"hello") -> str:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return str(path)


# -- the classifier ----------------------------------------------------------- #


def test_a_document(tmp_path) -> None:
    assert classify_path(_make(tmp_path, "notes.md"), drive_kind=_local) == DOCUMENT


def test_a_folder(tmp_path) -> None:
    (tmp_path / "src").mkdir()
    assert classify_path(str(tmp_path / "src"), drive_kind=_local) == FOLDER


@pytest.mark.parametrize("name", ["setup.exe", "tool.MSI", "lib.dll", "x.scr", "page.hta", "a.reg"])
def test_a_program(tmp_path, name) -> None:
    assert classify_path(_make(tmp_path, name), drive_kind=_local) == PROGRAM


@pytest.mark.parametrize(
    "name", ["run.bat", "go.cmd", "x.ps1", "a.vbs", "tool.pyw", "x.pyc", "app.mjs", "a.jse"]
)
def test_a_script(tmp_path, name) -> None:
    assert classify_path(_make(tmp_path, name), drive_kind=_local) == SCRIPT


@pytest.mark.parametrize("name", ["cli.py", "app.js", "CLI.PY"])
def test_python_and_javascript_source_opens_as_a_document(tmp_path, name) -> None:
    """Owner decision 2026-12-25: .py and .js open in the editor as text. Open
    still asks and re-checks, and nothing is run."""
    path = _make(tmp_path, name, b"#!/usr/bin/env python3\nprint(1)\n")
    assert classify_path(path, drive_kind=_local) == DOCUMENT
    assert classify_path(path, sniff=True, drive_kind=_local) == DOCUMENT  # a #! line is source
    assert OPEN in actions_for(ReplyTarget(name, DOCUMENT, path=path))


@pytest.mark.parametrize("name", ["cli.py", "app.js"])
def test_a_program_named_like_source_is_still_refused_at_the_moment_of_use(tmp_path, name) -> None:
    path = _make(tmp_path, name, b"MZ\x90\x00a program wearing a source file's name")
    assert classify_path(path, sniff=True, drive_kind=_local) == PROGRAM


@pytest.mark.parametrize("name", ["Word.lnk", "site.url"])
def test_a_shortcut(tmp_path, name) -> None:
    assert classify_path(_make(tmp_path, name), drive_kind=_local) == SHORTCUT


def test_a_second_extension_does_not_hide_a_program(tmp_path) -> None:
    assert classify_path(_make(tmp_path, "invoice.pdf.exe"), drive_kind=_local) == PROGRAM


def test_a_missing_path(tmp_path) -> None:
    assert classify_path(str(tmp_path / "gone.txt"), drive_kind=_local) == MISSING


def test_a_network_path_is_not_touched_while_listing(monkeypatch) -> None:
    touched: list[str] = []
    monkeypatch.setattr(Path, "exists", lambda self: touched.append(str(self)) or False)
    assert classify_path(r"\\server\share\plan.docx", drive_kind=_local) == NETWORK
    assert classify_path(r"Z:\plan.docx", drive_kind=lambda _d: "remote") == NETWORK
    assert touched == []


def test_a_network_path_is_looked_at_only_when_asked(tmp_path) -> None:
    path = _make(tmp_path, "plan.txt")
    remote = lambda _drive: "remote"  # noqa: E731 - every drive is the network here
    assert classify_path(path, drive_kind=remote) == NETWORK
    assert classify_path(path, drive_kind=remote, look_at_network=True) == DOCUMENT


@pytest.mark.parametrize(
    "path",
    [
        r"C:\dir\notes.txt:hidden.exe",  # an alternate data stream
        r"C:\dir\CON",
        r"C:\dir\nul.txt",
        r"\\?\C:\dir\a.txt",
        r"\\.\PhysicalDrive0",
        "C:\\dir\\invoice\u202efdp.exe",  # right-to-left override in the name
        r"C:\dir\run.exe.",  # Windows drops the dot and runs run.exe
        r"relative\path.txt",
        "",
    ],
)
def test_what_is_not_an_ordinary_path(path) -> None:
    assert classify_path(path, drive_kind=_local) == UNSAFE


def test_a_program_renamed_as_a_document_is_caught_at_the_moment_of_use(tmp_path) -> None:
    path = _make(tmp_path, "notes.txt", b"MZ\x90\x00rest of a program")
    assert classify_path(path, drive_kind=_local) == DOCUMENT  # listing does not open files
    assert classify_path(path, drive_kind=_local, sniff=True) == PROGRAM


# -- what is offered ------------------------------------------------------------ #


@pytest.mark.parametrize("kind", [PROGRAM, SCRIPT, SHORTCUT])
def test_programs_scripts_and_shortcuts_offer_only_folder_and_copy(kind) -> None:
    target = ReplyTarget("x", kind, path=r"C:\dl\setup.exe")
    assert actions_for(target) == {REVEAL, COPY}
    said = refusal(target, OPEN)
    assert "setup.exe" in said and "Open Folder" in said and "Copy" in said


def test_documents_and_folders_offer_all_three() -> None:
    assert actions_for(ReplyTarget("x", DOCUMENT, path=r"C:\a.md")) == {OPEN, REVEAL, COPY}
    assert actions_for(ReplyTarget("x", FOLDER, path=r"C:\a")) == {OPEN, REVEAL, COPY}


def test_missing_and_unsafe_offer_only_copy() -> None:
    for kind in (MISSING, UNSAFE, WEB_REFUSED, OTHER_LINK):
        assert actions_for(ReplyTarget("x", kind, path=r"C:\a.md")) == {COPY}


def test_each_refusal_is_a_sentence_naming_the_reason() -> None:
    assert "is a program" in refusal(ReplyTarget("x", PROGRAM, path=r"C:\a.exe"), OPEN)
    assert "is a script" in refusal(ReplyTarget("x", SCRIPT, path=r"C:\a.bat"), OPEN)
    assert "is a shortcut" in refusal(ReplyTarget("x", SHORTCUT, path=r"C:\a.lnk"), OPEN)
    assert "was not found" in refusal(ReplyTarget("x", MISSING, path=r"C:\a.md"), OPEN)
    assert "private network" in refusal(ReplyTarget("x", WEB_REFUSED, url="http://10.0.0.1/"), OPEN)
    assert "http or https" in refusal(ReplyTarget("x", OTHER_LINK, url="ftp://a.example/x"), OPEN)
    assert "no folder" in refusal(ReplyTarget("x", WEB, url="https://example.com/"), REVEAL)


def test_a_row_says_the_name_the_kind_and_the_folder() -> None:
    assert describe(ReplyTarget("x", PROGRAM, path=r"C:\dl\setup.exe")) == (
        r"setup.exe, program, in C:\dl"
    )
    assert describe(ReplyTarget("x", WEB, url="https://example.com/a")) == (
        "https://example.com/a, web link"
    )


def test_the_question_shows_the_whole_target() -> None:
    link = open_question(ReplyTarget("x", WEB, url="https://example.com/a?b=1"))
    assert "https://example.com/a?b=1" in link and "example.com" in link
    doc = open_question(ReplyTarget("x", DOCUMENT, path=r"C:\a\notes.md"), "QUILL Lite")
    assert r"C:\a\notes.md" in doc and "QUILL Lite" in doc and "Nothing is run" in doc


# -- checked again at the moment of use ----------------------------------------- #


def test_a_file_replaced_by_a_program_after_listing_is_refused(tmp_path) -> None:
    path = _make(tmp_path, "report.txt")
    (target,) = find_targets(f"See {path}", drive_kind=_local)
    assert target.kind == DOCUMENT and OPEN in actions_for(target)

    Path(path).write_bytes(b"MZ this is now a program")
    now = recheck(target, drive_kind=_local)

    assert now.kind == PROGRAM and now.changed
    assert OPEN not in actions_for(now)
    assert refusal(now, OPEN).startswith("It has changed since it was listed.")


def test_a_file_deleted_after_listing_is_missing(tmp_path) -> None:
    path = _make(tmp_path, "report.txt")
    (target,) = find_targets(f"See {path}", drive_kind=_local)
    Path(path).unlink()
    assert recheck(target, drive_kind=_local).kind == MISSING


def test_an_unchanged_document_stays_openable(tmp_path) -> None:
    path = _make(tmp_path, "report.txt")
    (target,) = find_targets(f"See {path}", drive_kind=_local)
    assert recheck(target, drive_kind=_local) is target


def test_a_network_document_checked_on_request_is_not_called_changed(tmp_path) -> None:
    path = _make(tmp_path, "plan.txt")
    remote = lambda _drive: "remote"  # noqa: E731
    target = ReplyTarget(path, NETWORK, path=path)
    now = recheck(target, drive_kind=remote)
    assert now.kind == DOCUMENT and not now.changed


def test_a_link_whose_name_resolves_to_a_private_address_is_refused_at_use() -> None:
    target = ReplyTarget("u", WEB, url="https://intranet.example.com/x")
    now = recheck(target, host_is_private=lambda host: host == "intranet.example.com")
    assert now.kind == WEB_REFUSED and OPEN not in actions_for(now)
    assert recheck(target, host_is_private=lambda _host: False) is target


# -- finding them ---------------------------------------------------------------- #


def test_urls_are_found_and_sentence_punctuation_left_behind() -> None:
    found = find_targets("Read https://example.com/guide. Then (see http://example.org/a).")
    assert [(t.url, t.kind) for t in found] == [
        ("https://example.com/guide", WEB),
        ("http://example.org/a", WEB),
    ]


@pytest.mark.parametrize(
    "url",
    ["http://localhost:8080/admin", "http://192.168.1.1/", "http://127.0.0.1/x", "http://router/"],
)
def test_links_into_this_computer_or_a_home_network_are_refused(url) -> None:
    (target,) = find_targets(f"Open {url} now")
    assert target.kind == WEB_REFUSED


def test_other_schemes_are_listed_and_never_opened() -> None:
    found = find_targets("Try ftp://files.example.com/a.zip or ms-settings://privacy")
    assert [t.kind for t in found] == [OTHER_LINK, OTHER_LINK]


def test_a_link_with_a_password_in_it_is_refused() -> None:
    (target,) = find_targets("https://user:secret@example.com/x")
    assert target.kind == WEB_REFUSED


def test_drive_unc_and_file_paths_are_found(tmp_path) -> None:
    doc = _make(tmp_path, "notes.md")
    as_url = "file:///" + doc.replace(chr(92), "/")
    text = f"I changed {doc}, and \\\\server\\share\\plan.docx, and {as_url}."
    found = find_targets(text, drive_kind=_local)
    assert [(t.kind, t.path) for t in found] == [
        (DOCUMENT, doc),
        (NETWORK, r"\\server\share\plan.docx"),
    ]  # the file: address is the same file, listed once


def test_a_file_url_on_a_server_is_a_network_path() -> None:
    (target,) = find_targets("file://server/share/a.txt", drive_kind=_local)
    assert target.kind == NETWORK and target.path == r"\\server\share\a.txt"


def test_a_path_with_spaces_is_found_inside_backticks_or_a_markdown_link(tmp_path) -> None:
    doc = _make(tmp_path, "my notes/chapter one.md")
    found = find_targets(f"Open `{doc}` or [the chapter]({doc}).", drive_kind=_local)
    assert [(t.kind, t.path) for t in found] == [(DOCUMENT, doc)]


def test_a_markdown_link_is_judged_by_its_target_not_its_label(tmp_path) -> None:
    exe = _make(tmp_path, "setup.exe")
    (target,) = find_targets(f"[Read the report.pdf]({exe})", drive_kind=_local)
    assert target.kind == PROGRAM and target.path == exe


def test_relative_paths_are_read_against_the_project_and_must_exist(tmp_path) -> None:
    _make(tmp_path, "src/cli.py")
    _make(tmp_path, "README.md")
    text = "I edited src/cli.py and `README.md`; and/or see docs/missing.md and example.com/a.html."
    found = find_targets(text, base=tmp_path, drive_kind=_local)
    assert [(t.text, t.kind) for t in found] == [("src/cli.py", DOCUMENT), ("README.md", DOCUMENT)]


def test_a_relative_path_that_climbs_out_of_the_project_is_not_followed(tmp_path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    _make(tmp_path, "secret.txt")
    assert find_targets("`../secret.txt`", base=project, drive_kind=_local) == []


def test_with_no_project_relative_paths_are_not_listed(tmp_path) -> None:
    assert find_targets("see src/cli.py", drive_kind=_local) == []


def test_a_project_on_the_network_is_not_looked_at(tmp_path, monkeypatch) -> None:
    _make(tmp_path, "a.md")
    assert find_targets("`a.md`", base=tmp_path, drive_kind=lambda _d: "remote") == []


def test_prose_with_no_paths_or_links_finds_nothing() -> None:
    assert find_targets('He said "hello world" at 3:15, about TCP/IP and 1/2.') == []


def test_quoted_prose_with_a_link_inside_still_gives_the_link() -> None:
    (target,) = find_targets('She wrote "see https://example.com/a for more".')
    assert target.url == "https://example.com/a"


def test_the_newest_reply_comes_first_and_nothing_is_listed_twice() -> None:
    found = find_in_messages([
        "Old: https://example.com/a",
        "New: https://example.com/b and https://example.com/a",
    ])
    assert [t.url for t in found] == ["https://example.com/b", "https://example.com/a"]


def test_the_list_is_capped() -> None:
    text = " ".join(f"https://example.com/{n}" for n in range(links.MAX_TARGETS + 50))
    assert len(find_targets(text)) == links.MAX_TARGETS
