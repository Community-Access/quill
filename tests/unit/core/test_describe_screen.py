"""Describe the Screen's words, its default system-wide key and its capture rules (#2282)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core import describe_screen as ds


def test_every_kind_has_a_title_and_one_command_in_each_editor() -> None:
    assert ds.MODES == ("screen", "window", "focus", "clipboard")
    assert set(ds.MODE_TITLES) == set(ds.MODES) == set(ds.MODE_COMMANDS)
    ids = [ids[0] for ids in ds.MODE_COMMANDS.values()]
    handlers = [ids[1] for ids in ds.MODE_COMMANDS.values()]
    assert all(cid.startswith("tools.describe_") for cid in ids)
    assert all(handler.startswith("cmd_describe_") for handler in handlers)


def test_a_few_words_are_not_a_screen_of_text() -> None:
    assert not ds.is_text_heavy("OK Cancel Apply Help")
    assert ds.is_text_heavy(" ".join(["word"] * ds.TEXT_HEAVY_WORDS))
    assert ds.word_count("It's 3 o'clock -- *done*") == 4


def test_the_prompt_asks_for_a_description_and_exact_text_when_text_is_light() -> None:
    prompt = ds.describe_prompt("window", label="Settings (File Explorer)")
    assert "the active window" in prompt
    assert "Settings (File Explorer)" in prompt
    assert "text exactly as written" in prompt
    assert "do not transcribe" not in prompt
    assert "no Markdown" in prompt


def test_a_text_heavy_capture_tells_the_ai_not_to_invent_text() -> None:
    prompt = ds.describe_prompt("screen", screen_text=" ".join(["word"] * 80))
    assert "do not transcribe, quote or guess at any words" in prompt
    assert "text exactly as written" not in prompt


def test_the_focused_items_role_and_name_go_with_the_picture() -> None:
    prompt = ds.describe_prompt("focus", focus_role="check box", focus_name="Remember me")
    assert 'check box "Remember me"' in prompt
    assert "accessibility tree" not in ds.describe_prompt("window", focus_role="button")


def test_the_summary_is_the_first_sentence_and_is_cut_when_long() -> None:
    assert ds.spoken_summary("A login form.  It has two fields.") == "A login form."
    long = " ".join(f"w{n}" for n in range(50)) + "."
    cut = ds.spoken_summary(long, limit=10)
    assert cut.endswith("...")
    assert len(cut.split(" ")) == 10
    assert ds.spoken_summary("   ") == ""


def test_the_result_labels_the_ai_part_and_puts_a_screen_of_text_first() -> None:
    light = ds.result_text("window", "A dialog.", screen_text="OK Cancel", label="Save")
    assert light.startswith("Description of the active window, Save, written by AI.")
    assert light.index("A dialog.") < light.index("Text read on this computer")
    heavy_text = " ".join(["line"] * 60)
    heavy = ds.result_text("screen", "A web page.", screen_text=heavy_text)
    assert heavy.startswith("Text read on this computer from the whole screen")
    assert heavy.index(heavy_text) < heavy.index("written by AI")
    assert ds.result_text("clipboard", "") == "The AI sent back no description."


# -- the system-wide key -------------------------------------------------------


def test_describe_the_active_window_has_the_one_free_three_modifier_key() -> None:
    from quill.core.family_chords import DEFAULT_GLOBAL_HOTKEYS, default_system_wide_keys

    assert DEFAULT_GLOBAL_HOTKEYS == {"tools.describe_window": "Ctrl+Alt+Shift+F11"}
    keys = {key.chord for key in default_system_wide_keys() if key.app_id == "quill"}
    assert "Ctrl+Alt+Shift+F11" in keys


def test_every_ctrl_alt_shift_letter_was_already_taken() -> None:
    """Why the default is F11 and not the letter the issue asked for: each letter
    is a key somewhere in the family, which a system-wide key would silently take."""
    import string

    from quill.core.family_chords import every_default_chord
    from quill.core.lite.keymap import chord_identity

    used = {chord_identity(row.chord) for row in every_default_chord()}
    free = [
        letter
        for letter in string.ascii_uppercase
        if chord_identity(f"Ctrl+Alt+Shift+{letter}") not in used
    ]
    # Q and R are QUILL's and Radio's own show-and-hide keys, not menu keys.
    assert set(free) <= {"Q", "R"}
    assert chord_identity("Ctrl+Alt+Shift+F11") not in used


@pytest.mark.parametrize(
    ("chord", "warned"),
    [
        ("Ctrl+Alt+Shift+A", True),
        ("Ctrl+Alt+7", True),
        ("Ctrl+Alt+Shift+F11", False),
        ("Ctrl+Shift+D", False),
        ("Alt+Shift+D", False),
    ],
)
def test_altgr_letters_and_digits_are_cautioned_about(chord: str, warned: bool) -> None:
    from quill.core.family_chords import system_key_warning

    said = system_key_warning(chord)
    assert bool(said) is warned
    if warned:
        assert "AltGr" in said


def test_a_cleared_default_is_not_a_system_wide_key() -> None:
    from quill.core.family_chords import GLOBAL_HOTKEY_OFF
    from quill.core.lite.keymap import normalise_chord

    assert not normalise_chord(GLOBAL_HOTKEY_OFF)


# -- the clipboard sentence ----------------------------------------------------


def test_say_clipboard_points_a_picture_at_describe() -> None:
    from quill.core.say_commands import ClipboardContents, describe_clipboard

    said = describe_clipboard(ClipboardContents(other=True))
    assert "not text" in said
    assert "Describe the Clipboard Picture" in said


# -- the capture's housekeeping (no screen is grabbed) ---------------------------


def test_discard_removes_only_what_the_capture_made(tmp_path: Path) -> None:
    from quill.platform.windows.describe_capture import Captured, discard

    folder = tmp_path / "quill-describe-abc"
    folder.mkdir()
    made = folder / "capture.png"
    made.write_bytes(b"x")
    own = tmp_path / "mine.png"
    own.write_bytes(b"y")

    discard(Captured("screen", made))
    discard(Captured("clipboard", own, temporary=False))
    discard(None)

    assert not folder.exists()
    assert own.exists()


def test_a_copied_picture_file_is_the_persons_own(monkeypatch, tmp_path: Path) -> None:
    import quill.platform.windows.describe_capture as capture

    own = tmp_path / "photo.jpg"
    own.write_bytes(b"jpeg")
    made: list[Path] = []

    def fake_folder() -> Path:
        folder = tmp_path / f"quill-describe-{len(made)}"
        folder.mkdir()
        made.append(folder)
        return folder

    monkeypatch.setattr(capture, "_new_folder", fake_folder)
    monkeypatch.setattr(capture, "capture_clipboard_image", lambda _folder: own)

    result = capture._capture_clipboard()

    assert result.path == own
    assert result.temporary is False
    assert not made[0].exists(), "the unused folder is not left behind"


def test_an_empty_clipboard_is_a_sentence(monkeypatch, tmp_path: Path) -> None:
    import quill.platform.windows.describe_capture as capture
    from quill.platform.windows.screen_capture import ClipboardImageEmpty, ScreenCaptureError

    monkeypatch.setattr(capture, "_new_folder", lambda: tmp_path / "quill-describe-x")
    (tmp_path / "quill-describe-x").mkdir()

    def empty(_folder: Path) -> Path:
        raise ClipboardImageEmpty("nothing")

    monkeypatch.setattr(capture, "capture_clipboard_image", empty)
    with pytest.raises(ScreenCaptureError, match="holds no picture"):
        capture._capture_clipboard()
    assert not (tmp_path / "quill-describe-x").exists()


def test_a_control_half_off_screen_is_cut_to_the_desktop() -> None:
    from quill.platform.windows.describe_capture import _clamped

    assert _clamped((-50, 10, 200, 3000), (0, 0, 1920, 1080)) == (0, 10, 200, 1080)


def test_a_capture_no_request_deleted_is_swept_before_the_next(tmp_path: Path) -> None:
    import os

    from quill.platform.windows.describe_capture import sweep_stale

    old = tmp_path / "quill-describe-old"
    fresh = tmp_path / "quill-describe-new"
    other = tmp_path / "somebody-else"
    for folder in (old, fresh, other):
        folder.mkdir()
    os.utime(old, (1_000, 1_000))
    os.utime(other, (1_000, 1_000))

    assert sweep_stale(root=tmp_path, now=fresh.stat().st_mtime + 5) == 1
    assert not old.exists()
    assert fresh.exists()
    assert other.exists()
