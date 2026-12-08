"""Describe this page: types, wording, keeping the description, and a second one (stage 9)."""

from pathlib import Path

from quill.apps import scan_describe
from quill.io.scanning.document import ScanPage

DRAFTS = {
    "Concise": "A bill.",
    "Short": "A Consumers Energy bill.",
    "Medium": "A Consumers Energy bill with a logo and an amount due of $84.12.",
    "Long / extended description": "A full description.",
}


class Window(scan_describe.ScanDescribe):
    def __init__(self, tmp_path):
        self.settings_path = tmp_path / "scanner.json"
        self.said, self.unsaved = [], False

    def say(self, message):
        self.said.append(message)


def test_each_type_keeps_its_own_length():
    assert scan_describe.pick_description(DRAFTS, "Accessible") == DRAFTS["Medium"]
    assert scan_describe.pick_description(DRAFTS, "Brief") == DRAFTS["Short"]
    assert (
        scan_describe.pick_description(DRAFTS, "Diagram") == DRAFTS["Long / extended description"]
    )
    only_short = {"Short": "Just this."}
    assert scan_describe.pick_description(only_short, "Detailed") == "Just this."
    assert scan_describe.pick_description({}, "Accessible") == ""


def test_the_context_carries_the_wording_and_the_start_of_the_text():
    context = scan_describe.description_context("Describe it.", "Dear   reader,\nhello " * 100)
    assert context.startswith("Describe it. The page's read text begins: Dear reader, hello")
    assert len(context) < 450
    assert scan_describe.description_context("Describe it.", "") == "Describe it."


def test_type_and_wording_are_saved_and_only_changes_are_written(tmp_path):
    window = Window(tmp_path)
    kind, wording = window.describe_settings()
    assert kind == "Accessible" and wording["Brief"] == scan_describe.TYPES["Brief"][1]
    wording["Diagram"] = "Read the chart as a table."
    assert window.save_describe_settings("Diagram", wording)
    kind, wording = window.describe_settings()
    assert kind == "Diagram" and wording["Diagram"] == "Read the chart as a table."
    assert '"Brief"' not in window.describe_path().read_text(encoding="utf-8")


def test_a_new_description_is_said_with_its_caution_and_the_old_one_kept(tmp_path):
    window = Window(tmp_path)
    page = ScanPage(Path("p.png"))
    assert window.keep_description(page, 2, DRAFTS)
    assert page.description == DRAFTS["Medium"]
    assert window.said[-1] == f"Page 2 described. {scan_describe.CAUTION} {DRAFTS['Medium']}"
    assert not window.keep_description(page, 2, DRAFTS)  # the same words again
    window.save_describe_settings("Brief", window.describe_settings()[1])
    assert window.keep_description(page, 2, DRAFTS)
    assert page.description == DRAFTS["Short"]
    assert page.notes == (f"Earlier description: {DRAFTS['Medium']}",)
