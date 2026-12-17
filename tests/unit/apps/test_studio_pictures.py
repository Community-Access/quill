"""Describe a Folder, Describe Again and Save Described Copies in the real Studio window.

The AI is a stand-in on the real service, so nothing leaves the machine; the
task manager runs each task at once, the way the UI would see it finish.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

_DIALOGS = "quill.ui.audio_studio.studio_picture_dialogs"


class _Account:
    def __init__(self) -> None:
        self.signed_in = True
        self.model = ""
        self.slug = "quill-studio"
        self.web_search = False
        self.ended_by_openai = False


class _Tasks:
    def submit(self, name, work, *, on_success=None, on_failure=None, **_kw):
        from quill.stability.task_manager import CancellationToken

        handle = SimpleNamespace(cancellation_token=CancellationToken())
        try:
            result = work(cancellation_token=handle.cancellation_token)
        except Exception as error:  # noqa: BLE001 - delivered like the real one
            if on_failure is not None:
                on_failure(name, error)
            return handle
        if on_success is not None:
            on_success(name, result)
        return handle


def _jpeg(path: Path, *, gps: bool = False, colour=(10, 120, 200)) -> Path:
    from PIL import Image

    image = Image.new("RGB", (900, 600), colour)
    exif = image.getexif()
    exif[0x010F] = "Canon"
    exif[0x0110] = "Canon EOS R6"
    exif.get_ifd(0x8769)[0x9003] = "2023:12:25 09:30:00"
    if gps:
        place = exif.get_ifd(0x8825)
        place.update({1: "N", 2: (40.0, 0.0, 0.0), 3: "W", 4: (75.0, 0.0, 0.0)})
    out = io.BytesIO()
    image.save(out, format="JPEG", exif=exif.tobytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out.getvalue())
    return path


@pytest.fixture
def studio(quill_data_dir: Path, wx_session_app, monkeypatch: pytest.MonkeyPatch):
    from quill.apps.studio import StudioAppFrame
    from quill.ui.dialog_contract import set_transition_announcement_policy

    monkeypatch.setattr("quill.core.ai.model_manager.load_ai_enabled", lambda: True)
    frame = StudioAppFrame()
    frame.said = []
    frame._announce = lambda message, **_kw: frame.said.append(str(message))
    frame.boxes = []
    frame.box_answer = wx.YES

    def box(message, _caption, _style=None, parent=None):
        frame.boxes.append(str(message))
        return frame.box_answer

    frame._show_message_box = box
    service = frame._ai_service()
    service._chatgpt = _Account()
    frame._ai_host().settings.ai_connection = ""
    monkeypatch.setattr(type(service), "refresh_limits", lambda self, on_done=None: None)
    frame._task_manager = _Tasks()
    frame.opened = []
    frame.open_in_quill = lambda *paths: frame.opened.extend(paths)
    frame.asked = []

    def describe(path, question, *, on_done, on_error, requires):
        frame.asked.append((Path(path).name, question, requires))
        hook = getattr(frame, "on_describe", None)
        if hook is not None:
            hook()
        on_done(f"Description {len(frame.asked)}.")

    service.describe_image = describe
    frame._show_modal_dialog = lambda dialog, title=None: wx.ID_OK
    try:
        yield frame
    finally:
        for window in list(getattr(frame, "_ai_windows", {}).values()):
            if window:
                window.Destroy()
        remove = getattr(frame, "_remove_tray_icon", None)
        if callable(remove):
            remove()
        set_transition_announcement_policy(None)
        frame.frame.Destroy()


def _choices(folder: Path | str = "", **changes):
    from quill.core.ai.vision_prompts import PROMPT_ACCESSIBILITY
    from quill.ui.audio_studio.studio_picture_dialogs import PictureChoices

    values = {
        "style": "accessibility",
        "style_title": "Accessibility",
        "prompt": PROMPT_ACCESSIBILITY,
        "details": True,
        "location": False,
        "ceiling": 25,
        "folder": str(folder),
    }
    values.update(changes)
    return PictureChoices(**values)


def _fake_dialog(monkeypatch, name: str, choices) -> list:
    made: list = []

    class Dialog:
        def __init__(self, _parent, **kwargs) -> None:
            made.append(kwargs)

        def choices(self):
            return choices

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(f"{_DIALOGS}.{name}", Dialog)
    return made


def _results(quill_data_dir: Path) -> list[dict]:
    return [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (quill_data_dir / "studio-descriptions").rglob("*.json")
    ]


def _ai_menu(frame) -> list[str]:
    bar = frame.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu("AI"))
    return [item.GetItemLabel() for item in menu.GetMenuItems() if not item.IsSeparator()]


def test_the_four_rows_are_on_the_ai_menu_with_their_keys(studio) -> None:
    studio._ai_connection_refresh()
    labels = _ai_menu(studio)
    for label in (
        "Describe a &Folder...\tCtrl+Shift+F5",
        "Stop Describing the Fo&lder\tAlt+Shift+F5",
        "Describ&e Again...\tCtrl+Alt+F5",
        "Sa&ve Described Copies...\tCtrl+Alt+F6",
    ):
        assert label in labels


def test_a_folder_is_described_after_one_question_naming_count_and_receiver(
    studio, monkeypatch, tmp_path: Path, quill_data_dir: Path
) -> None:
    folder = tmp_path / "Holiday"
    for n in range(3):
        _jpeg(folder / f"p{n}.jpg", gps=True)
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    assert studio.boxes[0].startswith("Pictures you ask about in QUILL Studio go to OpenAI")
    assert studio.boxes[1] == (
        "3 pictures will go to OpenAI on your ChatGPT plan, with each picture's date, camera "
        "and lens, one at a time. Send them?"
    )
    assert [name for name, _q, _r in studio.asked] == ["picture.jpg"] * 3
    _name, prompt, requires = studio.asked[0]
    assert requires == ("text", "pictures")
    assert prompt.startswith("Photo details, read from the file: taken 25 December 2023")
    assert "latitude" not in prompt  # GPS stays here unless the box is checked
    kept = _results(quill_data_dir)
    assert len(kept) == 3 and all(len(r["descriptions"]) == 1 for r in kept)
    assert kept[0]["descriptions"][0]["style"] == "accessibility"
    assert studio.opened and studio.opened[0].endswith("Holiday - descriptions.md")
    assert "Described 3 pictures. The descriptions open in QUILL." in studio.said
    assert "## p0.jpg" in Path(studio.opened[0]).read_text(encoding="utf-8")


def test_running_the_folder_again_sends_only_what_is_new(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    _jpeg(folder / "b.jpg")
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 2
    assert "1 is described already and not sent again." in studio.boxes[-1]


def test_saying_no_to_the_question_sends_nothing(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio._ai_host().settings.ai_picture_consent = ["chatgpt"]
    studio.box_answer = wx.NO
    studio.cmd_studio_describe_folder()
    assert studio.asked == [] and studio.opened == []


def test_the_ceiling_stops_a_run_and_says_what_is_left(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    for n in range(4):
        _jpeg(folder / f"p{n}.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, ceiling=2))
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 2
    assert "This run stops after 2 described; 2 are left for the next run." in studio.boxes[-1]
    assert any("2 still to describe" in s for s in studio.said)


def test_location_goes_only_when_its_box_is_checked(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg", gps=True)
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, location=True))
    studio.cmd_studio_describe_folder()
    assert "place it was taken" in studio.boxes[-1]
    assert "at latitude 40.0, longitude -75.0" in studio.asked[0][1]


def test_photo_details_unchecked_sends_only_the_style_prompt(studio, monkeypatch, tmp_path) -> None:
    from quill.core.ai.vision_prompts import PROMPT_ACCESSIBILITY

    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg", gps=True)
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, details=False))
    studio.cmd_studio_describe_folder()
    assert studio.asked[0][1] == PROMPT_ACCESSIBILITY


def test_stop_ends_the_run_after_the_picture_in_hand(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    for n in range(3):
        _jpeg(folder / f"p{n}.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.on_describe = studio.cmd_studio_describe_folder_stop
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 1
    assert "Stopping after the picture being described." in studio.said
    assert any(s.startswith("Stopped. Described 1 picture.") for s in studio.said)
    assert studio.opened == []  # the document is written, not opened, after a Stop


def test_stop_with_nothing_running_says_so(studio) -> None:
    studio.cmd_studio_describe_folder_stop()
    assert studio.said == ["No folder is being described."]


def test_an_unreadable_picture_is_skipped_by_name(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    (folder / "broken.jpg").write_bytes(b"not a picture")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 1
    assert any("1 picture could not be read: broken.jpg." in s for s in studio.said)


def test_the_free_ai_sends_nothing_and_opens_no_window(studio, monkeypatch, tmp_path) -> None:
    studio._ai_host().settings.ai_connection = "free"
    monkeypatch.setattr(type(studio._ai_service()), "signed_in", property(lambda self: True))
    monkeypatch.setattr("quill.ui.hosted_ai_connections.ask_yes_no", lambda *a, **k: False)
    made = _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(tmp_path))
    again = _fake_dialog(monkeypatch, "DescribeAgainDialog", _choices())
    for command in (studio.cmd_studio_describe_folder, studio.cmd_studio_describe_again):
        command()
    assert made == [] and again == [] and studio.asked == []


def test_safe_mode_refuses_the_picture_commands(studio, monkeypatch, tmp_path) -> None:
    studio._safe_mode = True
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(tmp_path))
    for command in (
        lambda s: s.cmd_studio_describe_folder(),
        lambda s: s.cmd_studio_describe_again(),
    ):
        studio.said.clear()
        command(studio)
        assert studio.said == ["AI is off in Safe Mode."]
    assert studio.asked == []


def test_describe_again_keeps_the_last_picture_s_descriptions_side_by_side(
    studio, monkeypatch, tmp_path
) -> None:
    from quill.core.ai.vision_prompts import PROMPT_TECHNICAL

    picture = _jpeg(tmp_path / "frame.jpg")
    monkeypatch.setattr(type(studio), "_studio_choose_picture", lambda self: picture)
    shown: list[str] = []
    monkeypatch.setattr(
        "quill.ui.hosted_ai_app_ask.show_picture_answer", lambda _host, text: shown.append(text)
    )
    studio.cmd_studio_describe_picture()
    made = _fake_dialog(
        monkeypatch,
        "DescribeAgainDialog",
        _choices(style="technical", style_title="Technical", prompt=PROMPT_TECHNICAL),
    )
    studio.cmd_studio_describe_again()
    assert made[0]["targets"][0] == "The picture you described last, frame.jpg"
    assert studio.asked[-1][1].endswith(PROMPT_TECHNICAL)
    both = shown[-1]
    assert both.startswith("Description 2: Technical style, My ChatGPT plan")
    assert "Description 1: Describe a Picture, My ChatGPT plan" in both
    studio.cmd_studio_describe_again()  # the same style again: from the cache
    assert len(studio.asked) == 2
    assert "Nothing was sent: this was asked already." in shown[-1]


def test_describe_again_over_a_folder_adds_a_second_description(
    studio, monkeypatch, tmp_path, quill_data_dir: Path
) -> None:
    from quill.core.ai.vision_prompts import PROMPT_CONCISE

    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _jpeg(folder / "b.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    made = _fake_dialog(
        monkeypatch,
        "DescribeAgainDialog",
        _choices(style="concise", style_title="Concise", prompt=PROMPT_CONCISE, target=0),
    )
    studio.cmd_studio_describe_again()
    assert made[0]["targets"][:3] == ["Every picture in pics", "a.jpg, in pics", "b.jpg, in pics"]
    assert len(studio.asked) == 4
    kept = _results(quill_data_dir)
    assert all(
        [d["style"] for d in r["descriptions"]] == ["accessibility", "concise"] for r in kept
    )
    text = Path(studio.opened[-1]).read_text(encoding="utf-8")
    assert "### Description 2: Concise style, My ChatGPT plan" in text


def test_describe_again_on_one_picture_of_the_folder(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _jpeg(folder / "b.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    _fake_dialog(monkeypatch, "DescribeAgainDialog", _choices(style="mood", target=2))
    studio.cmd_studio_describe_again()
    assert len(studio.asked) == 3
    assert studio.boxes[-1].startswith("1 picture will go to OpenAI on your ChatGPT plan")


def test_save_described_copies_writes_copies_and_never_into_the_folder(
    studio, monkeypatch, tmp_path
) -> None:
    from PIL import Image

    folder = tmp_path / "pics"
    original = _jpeg(folder / "a.jpg")
    before = original.read_bytes()
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    copies = tmp_path / "copies"
    copies.mkdir()
    answers = iter([str(folder), str(folder)])
    monkeypatch.setattr(
        type(studio), "_studio_choose_folder", lambda self, *_a, **_k: next(answers)
    )
    studio.cmd_studio_save_described_copies()
    assert any("different folder" in b for b in studio.boxes)
    answers = iter([str(folder), str(copies)])
    studio.cmd_studio_save_described_copies()
    assert original.read_bytes() == before
    with Image.open(copies / "a.jpg") as opened:
        assert opened.getexif()[0x010E] == "Description 1."
    assert studio.said[-1] == "Saved 1 described copy in copies."


def test_save_described_copies_on_a_folder_never_described(studio, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        type(studio), "_studio_choose_folder", lambda self, *_a, **_k: str(tmp_path)
    )
    studio.cmd_studio_save_described_copies()
    assert studio.said[-1].startswith(f"No descriptions were found for {tmp_path.name}.")


def _own_key_settings(provider: str, model: str):
    from quill.core.ai.vision_prompts import PROMPT_ACCESSIBILITY
    from quill.ui.audio_studio.studio_picture_run import RunSettings

    return RunSettings(
        connection="own_key",
        model=model,
        provider=provider,
        style="accessibility",
        style_title="Accessibility",
        prompt=PROMPT_ACCESSIBILITY,
        details=False,
        location=False,
    )


def _confirm_on_own_key(studio, monkeypatch, tmp_path, provider: str, model: str) -> list:
    from quill.core.ai.picture_batch import plan_batch

    folder = tmp_path / "pics"
    for n in range(2):
        _jpeg(folder / f"p{n}.jpg")
    plan = plan_batch(folder, tmp_path / "results", ceiling=25)
    started: list = []
    monkeypatch.setattr(type(studio), "_studio_start_run", lambda self, p, s: started.append(p))
    route = SimpleNamespace(host="OpenAI with your own key")
    studio._studio_confirm_run(plan, route, _own_key_settings(provider, model), again=False)
    return started


def test_on_the_persons_own_key_the_question_says_what_it_may_cost(
    studio, monkeypatch, tmp_path
) -> None:
    started = _confirm_on_own_key(studio, monkeypatch, tmp_path, "openai", "gpt-6.1-terra")
    question = studio.boxes[-1]
    assert question.startswith("2 pictures will go to OpenAI with your own key, one at a time.")
    assert (
        "Estimated cost: " in question and "on your OpenAI account with gpt-6.1-terra" in question
    )
    assert question.endswith("It is an estimate, not a bill. Send them?")
    assert len(started) == 1


def test_an_unknown_model_says_no_price_known_and_still_runs(studio, monkeypatch, tmp_path) -> None:
    started = _confirm_on_own_key(studio, monkeypatch, tmp_path, "openai", "gpt-4.1-nano")
    assert "Cost: no price known for gpt-4.1-nano." in studio.boxes[-1]
    assert len(started) == 1


def test_a_broken_cost_line_never_blocks_the_run(studio, monkeypatch, tmp_path) -> None:
    def boom(*_a, **_k):
        raise RuntimeError("no table")

    monkeypatch.setattr("quill.core.ai.picture_cost.cost_line", boom)
    started = _confirm_on_own_key(studio, monkeypatch, tmp_path, "openai", "gpt-6-luna")
    assert studio.boxes[-1].endswith("one at a time. Send them?")
    assert len(started) == 1


# -- Check AI Description (#2284) ------------------------------------------------- #


def test_check_ai_description_describes_the_sample_and_says_it_passed(
    studio, monkeypatch, quill_data_dir
) -> None:
    from quill.core.ai.description_check import CHECK_QUESTION, load_result

    service = studio._ai_service()
    record = service.describe_image  # the fixture's recorder, which answers "Description 1."

    def describe(path, question, *, on_done, on_error, requires):
        record(path, question, on_done=lambda _t: None, on_error=on_error, requires=requires)
        on_done("Red circle, blue square, green triangle.")

    service.describe_image = describe
    studio.cmd_ai_check_description()
    assert studio.boxes[0].startswith("Pictures you ask about in QUILL Studio go to OpenAI")
    assert studio.boxes[1].startswith("Check AI Description sends one small sample picture")
    assert studio.asked == [("shapes.png", CHECK_QUESTION, ("text", "pictures"))]
    results = [s for s in studio.said if s.startswith("Check AI Description")]
    assert len(results) == 1 and results[0].startswith("Check AI Description passed.")
    assert load_result()["connection"] == "My ChatGPT plan"


def test_check_ai_description_no_sends_nothing(studio) -> None:
    studio._ai_host().settings.ai_picture_consent = ["chatgpt"]
    studio.box_answer = wx.NO
    studio.cmd_ai_check_description()
    assert studio.asked == []
    assert studio.said[-1] == "Nothing was sent."


def test_check_ai_description_says_when_its_sample_is_missing(
    studio, monkeypatch, tmp_path
) -> None:
    monkeypatch.setattr("quill.core.ai.description_check.SAMPLE_PATH", tmp_path / "missing.png")
    studio.cmd_ai_check_description()
    assert studio.asked == [] and studio.boxes == []
    assert studio.said[-1].endswith("Reinstall to put it back. Nothing was sent.")


# -- declined pictures (#2277) ------------------------------------------------------ #

_REFUSAL = "I'm sorry, but I can't help with that."


def _answers(studio, replies):
    """The stand-in AI answers from *replies* in order, then describes as usual."""
    queue = list(replies)

    def describe(path, question, *, on_done, on_error, requires):
        studio.asked.append((Path(path).name, question, requires))
        reply = queue.pop(0) if queue else f"Description {len(studio.asked)}."
        if reply.startswith("ERROR:"):
            on_error(reply[6:])
        else:
            on_done(reply)

    studio._ai_service().describe_image = describe


def test_a_declined_picture_is_its_own_state_and_never_counts_toward_the_ceiling(
    studio, monkeypatch, tmp_path, quill_data_dir: Path
) -> None:
    folder = tmp_path / "pics"
    for n in range(3):
        _jpeg(folder / f"p{n}.jpg")
    _answers(studio, [_REFUSAL])
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, ceiling=2))
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 3  # the declined one let the next picture in
    end = next(s for s in studio.said if s.startswith("Described"))
    assert end.startswith("Described 2 pictures. The AI declined 1 picture. p0.jpg: ")
    assert "still to describe" not in end
    kept = {r["picture"]["relative"]: r for r in _results(quill_data_dir)}
    assert kept["p0.jpg"]["descriptions"][0]["declined"] is True
    text = Path(studio.opened[-1]).read_text(encoding="utf-8")
    assert "The AI declined: I'm sorry, but I can't help with that." in text


def test_a_retry_in_the_technical_style_describes_a_declined_picture(
    studio, monkeypatch, tmp_path, quill_data_dir: Path
) -> None:
    from quill.core.ai.vision_prompts import PROMPT_TECHNICAL

    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _answers(studio, [_REFUSAL, "A camera on a tripod."])
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, retry_declined=True))
    studio.cmd_studio_describe_folder()
    assert "asked again in the Technical style, then the Artistic style" in studio.boxes[-1]
    assert studio.asked[1][1].endswith(PROMPT_TECHNICAL)
    assert any(
        s.startswith(
            "Described 1 picture. 1 picture was described after a retry: a.jpg in the "
            "Technical style."
        )
        for s in studio.said
    )
    (kept,) = _results(quill_data_dir)
    declined, described = kept["descriptions"]
    assert declined["declined"] and declined["style"] == "accessibility"
    assert described["style"] == "technical" and described["retried_after"] == "Accessibility"


def test_a_picture_still_declined_after_every_retry_is_counted_declined(
    studio, monkeypatch, tmp_path
) -> None:
    from quill.core.ai.vision_prompts import PROMPT_ARTISTIC

    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _answers(studio, [_REFUSAL, _REFUSAL, "ERROR:Blocked by the content policy."])
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder, retry_declined=True))
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 3 and studio.asked[2][1].endswith(PROMPT_ARTISTIC)
    end = next(s for s in studio.said if s.startswith("Described"))
    assert end.startswith("Described 0 pictures. The AI declined 1 picture. a.jpg: Blocked")


def test_a_custom_prompt_is_never_retried(studio, monkeypatch, tmp_path) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _answers(studio, [_REFUSAL])
    choices = _choices(
        folder, style="mine", style_title="Mine", prompt="Name the birds.", retry_declined=True
    )
    _fake_dialog(monkeypatch, "DescribeFolderDialog", choices)
    studio.cmd_studio_describe_folder()
    assert len(studio.asked) == 1
    assert "asked again" not in studio.boxes[-1]


# -- edited by you (#2281) ---------------------------------------------------------- #


def _edit_document(studio, old: str, new: str) -> None:
    document = Path(studio.opened[-1])
    document.write_text(document.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_describe_again_asks_before_a_new_description_replaces_your_edit(
    studio, monkeypatch, tmp_path, quill_data_dir: Path
) -> None:
    from quill.core.ai.vision_prompts import PROMPT_CONCISE
    from quill.io.picture_description_read import read_description

    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    _edit_document(studio, "Description 1.", "Grandma's blue door.")
    _fake_dialog(
        monkeypatch,
        "DescribeAgainDialog",
        _choices(style="concise", style_title="Concise", prompt=PROMPT_CONCISE, target=0),
    )
    replies = iter([wx.YES, wx.NO])  # send them; no, keep my edit

    def box(message, *_args, **_kwargs):
        studio.boxes.append(str(message))
        return next(replies)

    studio._show_message_box = box
    studio.cmd_studio_describe_again()
    assert "a description you edited: a.jpg" in studio.boxes[-1]
    assert "No keeps your edit." in studio.boxes[-1]
    (kept,) = _results(quill_data_dir)
    edited, newer = kept["descriptions"]
    assert edited["edited_text"] == "Grandma's blue door." and edited["edited_at"]
    assert newer["held"] is True
    copies = tmp_path / "copies"
    answers = iter([str(folder), str(copies)])
    monkeypatch.setattr(
        type(studio), "_studio_choose_folder", lambda self, *_a, **_k: next(answers)
    )
    studio.cmd_studio_save_described_copies()
    found = read_description(copies / "a.jpg")
    assert found.alt == "Grandma's blue door." and found.provenance.origin == "edited"
    assert studio.said[-1] == "Saved 1 described copy in copies. 1 holds a description you edited."


def test_save_described_copies_asks_before_replacing_words_quill_did_not_write(
    studio, monkeypatch, tmp_path
) -> None:
    from PIL import Image

    folder = tmp_path / "pics"
    picture = _jpeg(tmp_path / "plain.jpg")
    folder.mkdir()
    with Image.open(picture) as opened:
        exif = opened.getexif()
        exif[0x9C9C] = "Taken by my sister".encode("utf-16-le") + b"\x00\x00"
        opened.save(folder / "b.jpg", exif=exif.tobytes())
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    text = Path(studio.opened[-1]).read_text(encoding="utf-8")
    assert "- Already in the picture file: Taken by my sister" in text
    copies = tmp_path / "copies"
    answers = iter([str(folder), str(copies)])
    monkeypatch.setattr(
        type(studio), "_studio_choose_folder", lambda self, *_a, **_k: next(answers)
    )
    studio.box_answer = wx.NO
    studio.cmd_studio_save_described_copies()
    assert (
        "1 picture already carries a description in the file that QUILL did not write"
        in (studio.boxes[-1])
    )
    assert not (copies / "b.jpg").exists()
    assert "left out, keeping the description already in its file" in studio.said[-1]


def _copied(monkeypatch) -> list:
    from quill.ui import picture_copy

    made: list = []
    monkeypatch.setattr(
        picture_copy,
        "copy_picture_with_description",
        lambda *args, **kwargs: made.append((args, kwargs)) or True,
    )
    return made


def test_copy_picture_with_description_is_on_the_ai_menu_with_its_key(studio) -> None:
    studio._ai_connection_refresh()
    assert "Cop&y Picture with Description...\tCtrl+Shift+F6" in _ai_menu(studio)


def test_copy_picture_with_description_copies_a_folder_picture_with_its_latest_words(
    studio, monkeypatch, tmp_path
) -> None:
    folder = tmp_path / "pics"
    original = _jpeg(folder / "a.jpg")
    before = original.read_bytes()
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    copied = _copied(monkeypatch)
    studio.cmd_studio_copy_described_picture()
    (args, kwargs) = copied[0]
    assert args[2][:3] == b"\xff\xd8\xff" and args[3] == "Description 1."
    assert kwargs["file"] == original and kwargs["name"] == "a"
    assert original.read_bytes() == before  # read for the copy, never changed
    assert len(studio.asked) == 1  # nothing more was sent


def test_copy_picture_with_description_asks_which_picture_when_there_are_several(
    studio, monkeypatch, tmp_path
) -> None:
    folder = tmp_path / "pics"
    _jpeg(folder / "a.jpg")
    _jpeg(folder / "b.jpg", colour=(200, 10, 10))
    _fake_dialog(monkeypatch, "DescribeFolderDialog", _choices(folder))
    studio.cmd_studio_describe_folder()
    copied = _copied(monkeypatch)
    offered: list = []

    class Chooser:
        def __init__(self, _parent, message, title, choices) -> None:
            offered.append((message, title, list(choices)))

        def GetSelection(self) -> int:  # noqa: N802 - wx's name
            return 1

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(wx, "SingleChoiceDialog", Chooser)
    studio.cmd_studio_copy_described_picture()
    assert offered == [
        ("Which picture?", "Copy Picture with Description", ["a.jpg, in pics", "b.jpg, in pics"])
    ]
    assert copied[0][1]["file"].name == "b.jpg"


def test_copy_picture_with_description_with_nothing_described_says_how(studio) -> None:
    studio.cmd_studio_copy_described_picture()
    assert studio.said[-1] == (
        "No described picture yet. Describe a picture or a folder first (Ctrl+F5 or Ctrl+Shift+F5)."
    )


def test_copy_picture_with_description_copies_the_picture_described_last(
    studio, monkeypatch
) -> None:
    studio._studio_last_picture = (b"\x89PNG data", None, "shot.png")
    studio._studio_last_answers = [
        ("Describe a Picture, ChatGPT", "A red mug."),
        ("Again", "A red mug on a desk. Nothing was sent: this was asked already."),
    ]
    copied = _copied(monkeypatch)
    studio.cmd_studio_copy_described_picture()
    (args, kwargs) = copied[0]
    assert args[2] == b"\x89PNG data" and args[3] == "A red mug on a desk."
    assert kwargs["file"] is None and kwargs["name"] == "shot"
