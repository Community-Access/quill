r"""A home folder never reaches a report, whatever its name and wherever it sits.

Two gaps closed 2026-12: a Windows user folder whose name has a space lost
only its first word (C:\Users\John Smith left "Smith"), and the POSIX and
macOS patterns began with a word boundary before "/", which never matches
after a space or at the start of a line -- so a traceback's
``File "/Users/jane/x.py"`` went out whole.
"""

from __future__ import annotations

import pytest

from quill.stability import redaction
from quill.stability.redaction import redact_command_arg, redact_text_for_bundle


@pytest.fixture(autouse=True)
def _unrelated_home(monkeypatch: pytest.MonkeyPatch) -> None:
    # The regexes are under test here, not this machine's own home folder.
    monkeypatch.setattr(redaction.os.path, "expanduser", lambda _p: r"C:\Users\nobody-here")
    monkeypatch.setenv("USERNAME", "nobody-here")
    monkeypatch.setenv("USER", "nobody-here")


@pytest.mark.parametrize(
    "text",
    [
        r"C:\Users\John Smith\AppData\Roaming\Quill\quill.log",
        r"C:\\Users\\John Smith\\AppData\\a.snap",
        "C:/Users/John Smith/AppData/a.snap",
        r'  File "C:\Users\John Smith\AppData\x.py", line 3, in run',
        r"'C:\Users\John Smith'",
        r"C:\Users\Mary Ann Smith\Documents\notes.txt",
        "/Users/John Smith/Library/Logs/quill.log",
        "/home/John Smith/.config/quill",
        '"/Users/John Smith"',
    ],
)
def test_a_name_with_spaces_goes_whole(text: str) -> None:
    for redacted in (redact_command_arg(text), redact_text_for_bundle(text)):
        assert "John" not in redacted and "Smith" not in redacted
        assert "Mary" not in redacted
        assert "[PATH]" in redacted


@pytest.mark.parametrize(
    "text",
    [
        "/Users/jane/Library/x.py",  # start of the text
        "/home/jane/.config/quill",
        "opened /Users/jane/Documents/a.txt",  # after a space
        'File "/Users/jane/x.py", line 9',  # in quotes
        "File '/home/jane/x.py'",
        "(/Users/jane/x.py)",
        "first line\n/home/jane/x.py\nlast line",  # start of a later line
        "file:///Users/jane/a.txt",
    ],
)
def test_a_posix_path_is_caught_wherever_it_starts(text: str) -> None:
    assert "jane" not in redact_text_for_bundle(text)
    assert "jane" not in "\n".join(redact_command_arg(line) for line in text.splitlines())


@pytest.mark.parametrize(
    "text",
    [
        r"C:\Users\zelda\x.txt",  # start of the line
        r"see C:\Users\zelda\x.txt",  # after a space
        r'"C:\Users\zelda\x.txt"',  # in quotes
        "C:/Users/zelda/x.txt",  # forward slashes
    ],
)
def test_a_windows_path_is_caught_wherever_it_starts(text: str) -> None:
    assert "zelda" not in redact_command_arg(text)


@pytest.mark.parametrize(
    "text",
    [
        r"C:\Users\bob is missing a file",
        "the house/home/garden list",
        "https://example.com/Users/guide",
        "src/home/page.py",
        "and/or",
        "Users and home folders are explained in the guide.",
    ],
)
def test_ordinary_text_is_not_over_redacted(text: str) -> None:
    redacted = redact_command_arg(text)
    if text.startswith("C:"):
        assert redacted == "[PATH] is missing a file"
    else:
        assert redacted == text


def test_the_file_name_after_the_user_folder_survives() -> None:
    assert (
        redact_command_arg(r"C:\Users\John Smith\AppData\quill.log") == r"[PATH]\AppData\quill.log"
    )


def test_this_machines_home_is_cut_even_at_the_end_of_a_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(redaction.os.path, "expanduser", lambda _p: r"C:\Users\Ann Lee Ward")
    for text in (
        r"Home folder: C:\Users\Ann Lee Ward",
        r"C:\\Users\\Ann Lee Ward\\x",
        "c:/users/ann lee ward/x" if redaction.os.name == "nt" else "C:/Users/Ann Lee Ward/x",
    ):
        redacted = redact_command_arg(text)
        assert "Ann" not in redacted and "Lee" not in redacted and "Ward" not in redacted, redacted


def test_a_longer_name_sharing_the_homes_prefix_is_not_cut_short(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(redaction.os.path, "expanduser", lambda _p: "/home/ann")
    assert redaction.redact_home_folder("/home/annabel/x") == "/home/annabel/x"
    assert redaction.redact_home_folder("/home/ann/x") == "[PATH]/x"


def test_a_crash_payload_carries_no_home_folder() -> None:
    from quill.stability.crash_submit import build_crash_report_payload

    try:
        raise FileNotFoundError(r"No such file: 'C:\Users\John Smith\AppData\x.json'")
    except FileNotFoundError as exc:
        payload = build_crash_report_payload(
            exc_type=type(exc),
            exc_value=exc,
            exc_tb=exc.__traceback__,
            local_crash_file=None,
            app_version="1.0.0",
            portable=False,
            screen_reader_name=None,
            recent_commands=None,
            active_document=None,
        )
    sent = payload.summary + payload.body + repr(payload.metadata)
    assert "John" not in sent and "Smith" not in sent
