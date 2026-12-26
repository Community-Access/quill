"""Export as KNOBE and Save as KNOBE Adaptation in QUILL (#4155).

The conversation (``run_export``) is driven with stand-ins for each window; the
two windows themselves are built for real on the session wx.App; and QUILL's
mixin is run against a small host that records what it said and opened.
"""

from __future__ import annotations

import datetime
import shutil
from pathlib import Path
from typing import Any

import pytest

from quill.core.knobe import read_knobe
from quill.core.knobe.export import KnobeForm
from quill.ui import knobe_export
from quill.ui.knobe_export import (
    ALREADY_A_KNOBE,
    CANCELLED,
    REVIEW_EDIT,
    REVIEW_SAVE,
    SAME_AS_SOURCE,
    AdaptationContext,
    ExportSteps,
    run_export,
)
from quill.ui.main_frame_knobe import KnobeProvenanceMixin

FIXTURES = Path(__file__).parents[1] / "core" / "fixtures" / "knobe"
SOURCE = FIXTURES / "knobe-v1-white-paper.knobe.md"
DAY = datetime.date(2026, 12, 25)
BODY = "# Lesson\n\nText.\n"

GOOD = KnobeForm(
    title="Lesson",
    summary="A lesson.",
    contributors="Ada Example",
    license="CC BY 4.0",
    privacy_level="public",
)


class _Steps:
    """Answers each window from a script and records what was shown."""

    def __init__(self, tmp: Path, *, forms: list[Any], reviews: list[str], name: str = "") -> None:
        self.forms = list(forms)
        self.reviews = list(reviews)
        self.tmp = tmp
        self.name = name
        self.said: list[str] = []
        self.errors: list[str] = []
        self.shown_forms: list[tuple[KnobeForm, Any]] = []
        self.review_texts: list[str] = []
        self.asked_names: list[str] = []
        self.replace_asked: list[Path] = []
        self.replace_answer = True

    def form(self, form: KnobeForm, context: Any) -> KnobeForm | None:
        self.shown_forms.append((form, context))
        return self.forms.pop(0)

    def destination(self, suggested: str) -> Path | None:
        self.asked_names.append(suggested)
        return self.tmp / (self.name or suggested)

    def review(self, text: str) -> str:
        self.review_texts.append(text)
        return self.reviews.pop(0)

    def confirm(self, path: Path) -> bool:
        self.replace_asked.append(path)
        return self.replace_answer

    def steps(self, **overrides: Any) -> ExportSteps:
        values: dict[str, Any] = {
            "ask_form": self.form,
            "ask_destination": self.destination,
            "review": self.review,
            "confirm_replace": self.confirm,
            "say": self.said.append,
            "error": self.errors.append,
        }
        values.update(overrides)
        return ExportSteps(**values)


def test_form_then_review_then_a_verified_file(tmp_path: Path) -> None:
    run = _Steps(tmp_path, forms=[GOOD], reviews=[REVIEW_SAVE])
    target = run_export(BODY, run.steps(), form=KnobeForm(title="Lesson"), today=DAY)
    assert target == tmp_path / "Lesson.knobe.md"
    assert run.asked_names == ["Lesson.knobe.md"]
    assert f"Destination: {target}" in run.review_texts[0]
    opened = read_knobe(target)
    assert opened.report.integrity == "verified" and opened.text == BODY
    assert run.said == [
        f"Saved the KNOBE file Lesson.knobe.md in {tmp_path.name}. Metadata and document "
        "text verified. Your document is unchanged."
    ]


def test_a_refused_form_comes_back_with_what_was_typed(tmp_path: Path) -> None:
    half = KnobeForm(title="Lesson", summary="A lesson.", contributors="Ada")
    run = _Steps(tmp_path, forms=[half, None], reviews=[])
    assert run_export(BODY, run.steps(), form=KnobeForm(), today=DAY) is None
    assert run.errors and "License is required" in run.errors[0]
    assert run.shown_forms[1][0] == half  # the second showing keeps every value
    assert run.said == [CANCELLED] and list(tmp_path.iterdir()) == []


def test_change_details_goes_back_to_the_form_and_cancel_saves_nothing(tmp_path: Path) -> None:
    run = _Steps(tmp_path, forms=[GOOD, GOOD], reviews=[REVIEW_EDIT, ""])
    assert run_export(BODY, run.steps(), form=GOOD, today=DAY) is None
    assert len(run.shown_forms) == 2 and len(run.review_texts) == 2
    assert run.said == [CANCELLED] and list(tmp_path.iterdir()) == []


def test_cancelling_the_destination_saves_nothing(tmp_path: Path) -> None:
    run = _Steps(tmp_path, forms=[GOOD], reviews=[])
    steps = run.steps(ask_destination=lambda _name: None)
    assert run_export(BODY, steps, form=GOOD, today=DAY) is None
    assert run.said == [CANCELLED] and not run.review_texts


def test_a_name_that_gained_the_suffix_asks_before_replacing(tmp_path: Path) -> None:
    existing = tmp_path / "notes.knobe.md"
    existing.write_text("keep me", encoding="utf-8")
    run = _Steps(tmp_path, forms=[GOOD, None], reviews=[], name="notes.md")
    run.replace_answer = False
    assert run_export(BODY, run.steps(), form=GOOD, today=DAY) is None
    assert run.replace_asked == [existing]
    assert existing.read_text(encoding="utf-8") == "keep me"


def test_a_failed_write_says_so_and_keeps_what_was_there(tmp_path: Path) -> None:
    existing = tmp_path / "Lesson.knobe.md"
    existing.write_text("keep me", encoding="utf-8")

    def broken(_path: Path, _knobe: Any) -> None:
        raise PermissionError(13, "Access is denied")

    run = _Steps(tmp_path, forms=[GOOD], reviews=[REVIEW_SAVE])
    assert run_export(BODY, run.steps(write=broken), form=GOOD, today=DAY) is None
    assert run.errors == [
        "Lesson.knobe.md could not be saved: Access is denied. Any file already there is "
        "unchanged, and so is your document."
    ]
    assert "Saving replaces it" in run.review_texts[0]
    assert existing.read_text(encoding="utf-8") == "keep me" and not run.said


def test_an_adaptation_cannot_replace_its_source(tmp_path: Path) -> None:
    source_path = tmp_path / "paper.knobe.md"
    shutil.copyfile(SOURCE, source_path)
    source = read_knobe(source_path).report
    form = KnobeForm(**{
        **{f: getattr(GOOD, f) for f in ("title", "summary", "contributors", "license")},
        "privacy_level": "public",
        "adaptation_type": "simplification",
        "adaptation_contributor": "Ada",
        "adaptation_note": "Shorter.",
    })
    run = _Steps(tmp_path, forms=[form, None], reviews=[], name="paper.knobe.md")
    context = AdaptationContext("paper.knobe.md", "terms", "")
    assert (
        run_export(
            BODY,
            run.steps(),
            form=form,
            source=source,
            source_path=source_path,
            context=context,
            today=DAY,
        )
        is None
    )
    assert run.errors == [SAME_AS_SOURCE]
    assert run.shown_forms[0][1] is context
    assert source_path.read_bytes() == SOURCE.read_bytes()


# -- the two windows ------------------------------------------------------------- #


def _all(window: Any) -> list[Any]:
    """Every control under *window*, the scrolled pane's included."""
    found: list[Any] = []
    for child in window.GetChildren():
        found.append(child)
        found.extend(_all(child))
    return found


def _fill_and_press(values: dict[str, str], *, ok: bool = True):
    """A modal stand-in that types into fields by accessible name and closes."""
    seen: dict[str, Any] = {}

    def show(dialog: Any, title: str) -> int:
        import wx

        seen["title"] = title
        seen["labels"] = [
            child.GetLabel()
            for child in _all(dialog)
            if isinstance(child, (wx.StaticText, wx.Button, wx.CheckBox))
        ]
        for child in _all(dialog):
            name = child.GetName()
            if name in values:
                if isinstance(child, wx.Choice) and not isinstance(child, wx.ComboBox):
                    child.SetStringSelection(values[name])
                elif isinstance(child, wx.CheckBox):
                    child.SetValue(values[name] == "yes")
                else:
                    child.SetValue(values[name])
        seen["privacy_start"] = next(
            c.GetString(0) for c in _all(dialog) if c.GetName() == "Privacy label (required)"
        )
        return wx.ID_OK if ok else wx.ID_CANCEL

    return show, seen


def test_the_form_starts_with_no_license_or_privacy_and_returns_what_was_typed(
    wx_session_app,
) -> None:
    from quill.ui.knobe_export_dialog import ask_knobe_form

    show, seen = _fill_and_press({
        "Summary (required)": "A lesson.",
        "Contributors, one a line (required)": "Ada",
        "License (required)": "CC0 1.0",
        "Privacy label (required)": "Internal: for the author's organization",
        "Consent notes (optional)": "All agreed.",
    })
    form = ask_knobe_form(None, KnobeForm(title="Lesson"), None, title="Export as KNOBE", show=show)
    assert seen["title"] == "Export as KNOBE" and seen["privacy_start"] == "Not chosen"
    assert form == KnobeForm(
        title="Lesson",
        summary="A lesson.",
        contributors="Ada",
        license="CC0 1.0",
        privacy_level="internal",
        consent_notes="All agreed.",
    )
    assert "Review" in seen["labels"] and "Cancel" in seen["labels"]  # no access keys
    assert "Source &record:" not in seen["labels"]


def test_the_form_has_no_repeated_access_key(wx_session_app) -> None:
    from quill.ui.knobe_export_dialog import ask_knobe_form

    show, seen = _fill_and_press({}, ok=False)
    context = AdaptationContext("paper.knobe.md", "Source: paper", "Its text differs.")
    assert (
        ask_knobe_form(None, KnobeForm(), context, title="Save as KNOBE Adaptation", show=show)
        is None
    )
    letters = [label[label.index("&") + 1].lower() for label in seen["labels"] if "&" in label]
    assert len(letters) == len(set(letters)) and len(letters) >= 15
    assert "I have re&ad what this says about the source" in seen["labels"]


def test_the_adaptation_form_returns_its_lineage_fields(wx_session_app) -> None:
    from quill.ui.knobe_export_dialog import ask_knobe_form

    show, _seen = _fill_and_press({
        "Kind of adaptation (required)": "Narration script",
        "Who made the adaptation (required)": "Ada",
        "What changed or was left out (required)": "Read aloud.",
        "I have re&ad what this says about the source": "yes",
    })
    context = AdaptationContext("paper.knobe.md", "Source: paper", "Its text differs.")
    form = ask_knobe_form(None, KnobeForm(), context, title="Save as KNOBE Adaptation", show=show)
    assert form is not None
    assert (form.adaptation_type, form.adaptation_contributor, form.adaptation_note) == (
        "narration-script",
        "Ada",
        "Read aloud.",
    )


@pytest.mark.parametrize(
    ("label", "answer"), [("&Save", REVIEW_SAVE), ("Change &Details", REVIEW_EDIT)]
)
def test_the_review_is_read_only_and_returns_the_choice(wx_session_app, label, answer) -> None:
    import wx

    from quill.ui.knobe_export_dialog import review_knobe

    seen: dict[str, Any] = {}

    def show(dialog: Any, title: str) -> int:
        seen["title"] = title
        box = next(c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))
        seen["editable"], seen["value"] = box.IsEditable(), box.GetValue()
        dialog.EndModal = lambda _code: None
        for child in dialog.GetChildren():
            if isinstance(child, wx.Button) and child.GetLabel() == label:
                child.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, child.GetId()))
        return 0

    assert (
        review_knobe(None, "REVIEW\nDestination: x", title="Export as KNOBE", show=show) == answer
    )
    assert seen["title"] == "Review: Export as KNOBE"
    assert seen["editable"] is False and seen["value"].startswith("REVIEW")


# -- QUILL's commands ------------------------------------------------------------ #


class _Wx:
    ICON_INFORMATION = ICON_WARNING = ICON_QUESTION = OK = YES_NO = NO_DEFAULT = 1
    ID_OK = 5100
    YES = 5103
    FD_OPEN = FD_FILE_MUST_EXIST = FD_SAVE = FD_OVERWRITE_PROMPT = 0


class _Document:
    def __init__(self, path: Path | None, text: str = "") -> None:
        self.path = path
        self.text = text


class _Frame(KnobeProvenanceMixin):
    def __init__(self, path: Path | None, text: str = BODY) -> None:
        self._wx = _Wx
        self.frame = object()
        self.document = _Document(path, text)
        self.boxes: list[str] = []
        self.status: list[str] = []
        self.runs: list[dict[str, Any]] = []

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.boxes.append(message)
        return 0

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _power_tools_text_cursor(self) -> tuple[str, int]:
        return self.document.text, 0

    def _power_tools_open_text_in_new_buffer(self, text: str, status: str) -> None:
        self.document = _Document(None, text)
        self.status.append(status)

    def _file_dialog_default_dir(self) -> str:
        return ""


@pytest.fixture
def recorded(monkeypatch) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    monkeypatch.setattr(
        knobe_export, "run_export", lambda body, steps, **kw: runs.append({"body": body, **kw})
    )
    return runs


def test_export_starts_from_the_text_and_its_first_heading(recorded) -> None:
    frame = _Frame(Path("C:/work/notes.md"), "intro\n# Branches\n")
    frame.export_knobe()
    [run] = recorded
    assert run["body"] == "intro\n# Branches\n"
    assert run["form"] == KnobeForm(title="Branches")
    assert "source" not in run


def test_export_on_a_knobe_points_to_adaptation(recorded) -> None:
    frame = _Frame(SOURCE)
    frame.export_knobe()
    assert frame.status == [ALREADY_A_KNOBE] and not recorded


def test_adaptation_opens_a_linked_copy_then_the_form(tmp_path: Path, recorded) -> None:
    source_path = tmp_path / "paper.knobe.md"
    shutil.copyfile(SOURCE, source_path)
    frame = _Frame(source_path)
    frame.save_knobe_adaptation()
    copy = frame.document
    assert copy.path is None and copy.text == read_knobe(source_path).text
    assert frame.status[-1].startswith("Opened an editable copy of paper.knobe.md")
    assert not recorded

    copy.text = "# Plain\n\nShorter.\n"
    frame.save_knobe_adaptation()
    [run] = recorded
    assert run["body"] == "# Plain\n\nShorter.\n"
    assert run["source_path"] == source_path
    assert run["source"].stored_hash == read_knobe(source_path).report.stored_hash
    assert run["form"].license == "" and "David Kyle" in run["form"].contributors
    assert run["context"].source_name == "paper.knobe.md"
    assert source_path.read_bytes() == SOURCE.read_bytes()


def test_a_failed_source_is_refused_before_any_copy(tmp_path: Path, recorded) -> None:
    bad = tmp_path / "bad.knobe.md"
    shutil.copyfile(FIXTURES / "vectors" / "payload-modified.knobe.md", bad)
    frame = _Frame(bad)
    frame.save_knobe_adaptation()
    [message] = frame.boxes
    assert message.startswith("bad.knobe.md cannot be the verified source of an adaptation")
    assert "use Export as KNOBE" in message
    assert frame.document.path == bad and not recorded


# -- layout at 100, 150 and 200 percent ------------------------------------------ #


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
@pytest.mark.parametrize("which", ["export", "adaptation", "review"])
def test_the_windows_lay_out_whole_at_every_scale(wx_session_app, which: str, scale: float) -> None:
    from quill.ui.knobe_export_dialog import ask_knobe_form, review_knobe
    from tests.unit.ui import ai_layout_probe as layout

    context = AdaptationContext("paper.knobe.md", "Source: paper\nLicense: CC BY 4.0", "Differs.")
    runs = {
        "export": lambda: ask_knobe_form(None, GOOD, None, title="Export as KNOBE"),
        "adaptation": lambda: ask_knobe_form(None, GOOD, context, title="Save as KNOBE Adaptation"),
        "review": lambda: review_knobe(None, "REVIEW\n" * 40, title="Export as KNOBE"),
    }
    report = layout.probe(layout.capture_modal(runs[which]), which, scale)
    assert layout.problems(report) == []
    assert layout.contrast_problems(report) == []
