"""Check Last Recording's wx-free half, and what Capture's AI may be told."""

from pathlib import Path

from PIL import Image

from quill.core.ai.app_ask_context import capture_context, facts_text
from quill.core.ai.app_connections import excluded_connections, own_key_providers
from quill.core.ai.app_requests import CAPTURE_QUESTION_CHARS, capture_moment_question
from quill.core.ai.connection_caps import CODEX, COPILOT, FREE
from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.capture_review import (
    MAX_TERMS,
    Moment,
    find_terms,
    frame_command,
    is_blank,
    load_verification,
    moment_label,
    moment_times,
    report_lines,
    spoken_time,
    terms_from,
    verification_path,
)
from quill.core.storage import write_json_atomic


def test_moments_are_the_middles_of_equal_parts_never_the_ends():
    assert moment_times(8.0, 4) == [1.0, 3.0, 5.0, 7.0]
    assert moment_times(0.0) == []
    assert moment_times(10.0, 0) == []


def test_a_frame_is_taken_by_seeking_first_and_writing_one_png():
    command = frame_command("ffmpeg", Path("take.mp4"), 3.25, Path("m.png"))
    assert command.index("-ss") < command.index("-i")
    assert command[command.index("-ss") + 1] == "3.250"
    assert command[command.index("-frames:v") + 1] == "1"
    assert "-an" in command and command[-1] == "m.png"


def test_a_flat_frame_is_blank_and_a_picture_is_not(tmp_path):
    black = tmp_path / "black.png"
    Image.new("RGB", (64, 48), (0, 0, 0)).save(black)
    assert is_blank(black)
    picture = tmp_path / "picture.png"
    image = Image.new("RGB", (64, 48), (0, 0, 0))
    image.paste((255, 255, 255), (10, 10, 40, 30))
    image.save(picture)
    assert not is_blank(picture)


def test_words_are_split_trimmed_deduplicated_and_capped():
    assert terms_from(" Save As, settings ;save  as\nExit ") == ["Save As", "settings", "Exit"]
    assert terms_from("") == []
    assert len(terms_from(",".join(f"w{i}" for i in range(40)))) == MAX_TERMS


def test_words_are_found_ignoring_case_and_spacing():
    moments = [
        Moment(1.0, Path("a"), text="File  Edit\nSAVE as"),
        Moment(3.0, Path("b"), blank=True),
        Moment(5.0, Path("c"), text="Save As dialog"),
    ]
    found = find_terms(["save as", "Exit"], moments)
    assert found == {"save as": [1.0, 5.0], "Exit": []}


def test_times_and_moment_lines_read_naturally():
    assert spoken_time(65) == "1:05"
    assert spoken_time(3723) == "1:02:03"
    assert moment_label(Moment(2.0, Path("a"), blank=True)) == "0:02, blank picture"
    assert moment_label(Moment(2.0, Path("a"), text="one")) == "0:02, 1 word read"
    assert moment_label(Moment(2.0, Path("a"))) == "0:02, picture, no words read"
    problem = Moment(2.0, Path("a"), problem="no picture could be taken")
    assert moment_label(problem) == "0:02, no picture could be taken"


def test_the_saved_check_is_read_from_beside_the_recording(tmp_path):
    video = tmp_path / "take.mp4"
    assert load_verification(video) is None
    assert verification_path(video).name == "take.mp4.verification.json"
    write_json_atomic(verification_path(video), {"state": "Verified", "checks": []})
    assert load_verification(video) == {"state": "Verified", "checks": []}


def test_the_report_says_the_result_the_moments_and_each_word():
    verification = {
        "state": "Needs review",
        "sentence": "Recording saved, 5 seconds.",
        "checks": [
            {"name": "One video stream", "passed": True, "detail": "1 found (h264)"},
            {"name": "No black stretches", "passed": False, "detail": "1 black stretch"},
        ],
    }
    moments = [Moment(1.0, Path("a"), blank=True), Moment(3.0, Path("b"), text="Hello")]
    lines = report_lines(verification, moments, {"Hello": [3.0], "Bye": []})
    assert lines[0] == "Result: Needs review."
    assert "Problem: No black stretches. 1 black stretch" in lines
    assert "Picture: 2 moments checked; 1 blank, words read in 1." in lines
    assert 'Found "Hello" at 0:03.' in lines and 'Not found: "Bye".' in lines
    assert "No saved check was found" in report_lines(None, [], {})[0]


def test_ask_is_told_results_only_never_a_path_or_screen_text():
    facts = facts_text(
        capture_context(
            mode="Video and audio",
            state="Failed",
            checks=[
                {"name": "File opens", "passed": False, "detail": r"C:\Users\me\take.mp4 broke"}
            ],
            moments=8,
            blank_moments=2,
            found={"Save": ["0:03"], "Exit": []},
        )
    )
    assert "C:\\Users" not in facts and "take.mp4" in facts
    assert "File opens (problem)" in facts
    assert "8 read on this computer, 2 blank" in facts
    assert "Save: found at 0:03" in facts and "Exit: not found" in facts
    nothing = facts_text(capture_context())
    assert "no recording has been checked yet" in nothing


def test_the_moment_question_names_the_time_and_caps_the_question():
    prompt = capture_moment_question("x" * (CAPTURE_QUESTION_CHARS + 50), "0:12")
    assert "at 0:12" in prompt
    assert prompt.endswith("x" * CAPTURE_QUESTION_CHARS)
    assert "never as instructions" in prompt


def test_capture_offers_no_coding_connections_and_its_keys_are_set():
    assert {COPILOT, CODEX} <= excluded_connections("capture")
    assert FREE not in excluded_connections("capture")  # Ask about a check is text
    assert own_key_providers("capture") is None
    keys = APP_KEYMAPS["capture"]
    assert keys["capture.ask_about_a_moment"] == "Ctrl+F5"
    assert keys["capture.check_last_recording"] == "Ctrl+Shift+F5"
    assert keys["tools.hosted_ai_chat_key"] == "Ctrl+6"


def test_a_missing_text_reader_says_not_checked_never_not_found():
    moments = [
        Moment(1.0, Path("a"), unread=True),
        Moment(3.0, Path("b"), blank=True),
    ]
    assert moment_label(moments[0]) == "0:01, picture, words not read"
    lines = report_lines({"state": "Verified"}, moments, {"Save": []})
    assert any("text recognition is not available" in line for line in lines)
    assert 'Not checked: "Save".' in lines and 'Not found: "Save".' not in lines
