"""What Scan says names Scan's own menus, as they are labelled (2026-12-09 review).

Sentences sent people to "Batch Inbox page review", "OCR settings", "Recognize
current page", "Scan > Get Tesseract" and "Undo last page assembly change", none
of which is anything on Scan's menus. Each sentence here is checked against the
labels in ``scan_menu_table`` and the AI menu's rows, so a rename that leaves a
sentence behind fails.
"""

import ast
import inspect
import re
from types import SimpleNamespace

import pytest

from quill.apps import (
    scan_assembly,
    scan_get_tesseract,
    scan_menu_table,
    scan_revise,
)
from quill.apps import scan_why_not as why_not
from quill.apps.scan_ai import AI_ROWS
from quill.io.scanning import recognition
from quill.io.scanning.recognition import Preferences


def plain(label):
    return label.split("\t")[0].replace("&", "").removesuffix("...").strip()


def menu_labels():
    tree = ast.parse(inspect.getsource(scan_menu_table))
    found = {
        plain(node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    return found | {plain(label) for _key, label, _handler in AI_ROWS if label}


#: Old names that are nothing on Scan's menus.
STALE = (
    "Batch Inbox",
    "OCR settings",
    "Recognize current page",
    "Scan > Get Tesseract",
    "Undo last page assembly change",
    "QUILL settings",
    "Retry OCR",
)


def menu_paths(sentence):
    """Every "Menu, Row" pair a sentence names after Choose or in."""
    pattern = r"(Read|Batch|Page|AI), ([A-Z][A-Za-z ]+?)(?= \(|[.,]| to | for |$)"
    return re.findall(pattern, sentence)


def test_tesseract_sentences_name_real_rows(monkeypatch):
    monkeypatch.setattr(scan_get_tesseract, "installed_engine", lambda _exe: None)
    ready, missing = scan_get_tesseract.installation_status(Preferences())
    assert not ready and "Read, Get Tesseract" in missing
    assert "Read, Reading models and settings" in missing

    class Done:
        returncode, stdout, stderr = 0, "tesseract 5.4.0\neng\n", ""

    exe = SimpleNamespace(is_absolute=lambda: True, is_file=lambda: True)
    monkeypatch.setattr(scan_get_tesseract, "installed_engine", lambda _exe: exe)
    monkeypatch.setattr(scan_get_tesseract, "run_subprocess_safely", lambda *a, **k: Done())
    ready, message = scan_get_tesseract.installation_status(Preferences(language="eng"))
    assert ready and "Read, Read this page again" in message
    monkeypatch.setattr(recognition, "installed_engine", lambda _exe: None)
    with pytest.raises(recognition.RecognitionError, match="Read, Get Tesseract"):
        recognition._page_arguments(SimpleNamespace(), Preferences(executable=""))


@pytest.mark.parametrize(
    "sentence",
    [
        why_not.NO_PAGE,
        scan_revise.NO_ROUTE,
        scan_revise.AI_OFF,
        "Complete or cancel Windows setup, then choose Read, Get Tesseract to check again.",
    ],
)
def test_every_menu_path_a_sentence_names_is_on_the_menus(sentence):
    labels = menu_labels()
    for _menu, row in menu_paths(sentence):
        assert row in labels, f"{row!r} is not a Scan menu row"
    assert not any(stale in sentence for stale in STALE)


def test_no_scan_sentence_names_a_stale_command():
    from pathlib import Path

    import quill.apps

    folder = Path(quill.apps.__file__).parent
    mine = (
        "scan.py",
        "scan_assembly.py",
        "scan_get_tesseract.py",
        "scan_inbox.py",
        "scan_ocr_compare.py",
        "scan_menu_table.py",
        "scan_revise.py",
        "scan_why_not.py",
    )
    for name in mine:
        tree = ast.parse((folder / name).read_text(encoding="utf-8"))
        # Docstrings may tell the history; only strings the program uses count.
        docs = {
            id(node.body[0].value)
            for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef))
            and node.body
            and isinstance(node.body[0], ast.Expr)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) in docs:
                    continue
                for stale in STALE:
                    assert stale not in node.value, f"{name}: {node.value!r}"


def test_the_undo_row_is_named_as_the_menu_names_it():
    class Window(scan_assembly.AssemblyCommands):
        def pair_commands(self):
            return []

    rows = {key: label for key, label, _action in Window().assembly_commands()}
    assert plain(rows["undo_move"]) in menu_labels()
