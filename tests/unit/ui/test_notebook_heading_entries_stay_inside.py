"""Go to Heading in Notebook reads only the notebook's own files (#4711 B05).

An entry is a path relative to the notebook's folder, in a JSON file anybody
can edit. ``../`` and absolute entries used to be read and offered like any
other, and an entry that could not be read vanished without a word.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.core.notebook_entries import owned_entry_path, problems_sentence
from quill.ui.main_frame_notebook import NotebookUIMixin


def _notebook(root: Path, *paths: str) -> SimpleNamespace:
    return SimpleNamespace(
        name="Book",
        root_dir=str(root),
        entries=[SimpleNamespace(path=path, title=Path(path).stem) for path in paths],
    )


class _Host(NotebookUIMixin):
    def __init__(self, notebook: object, pick=None) -> None:
        self._active_notebook = notebook
        self._wx = SimpleNamespace(
            OK=0, ICON_INFORMATION=0, CallAfter=lambda fn, *a: self.later.append((fn, a))
        )
        self.status: list[str] = []
        self.opened: list[Path] = []
        self.offered: list[list[object]] = []
        self.later: list[tuple[object, tuple]] = []
        self._pick = pick

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def open_file(self, path: Path, **_kw: object) -> None:
        self.opened.append(path)

    def _jump_to(self, *_a: object) -> None:
        pass

    def _show_tree_navigator(self, *, title: str, root_label: str, nodes: list) -> object:
        self.offered.append(nodes)
        return self._pick(nodes) if self._pick else None


def _tree(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "book"
    root.mkdir()
    (root / "inside.md").write_text("# Inside heading\ntext\n", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / "deep.md").write_text("intro\n## Deep heading\n", encoding="utf-8")
    secret = tmp_path / "secret.md"
    secret.write_text("# Private heading\n", encoding="utf-8")
    return root, secret


def test_only_files_inside_the_notebook_are_owned(tmp_path: Path) -> None:
    root, secret = _tree(tmp_path)
    notebook = _notebook(root)

    assert owned_entry_path(notebook, "inside.md") == (root / "inside.md").resolve()
    assert owned_entry_path(notebook, "sub/deep.md") == (root / "sub" / "deep.md").resolve()
    assert owned_entry_path(notebook, "../secret.md") is None
    assert owned_entry_path(notebook, "sub/../../secret.md") is None
    assert owned_entry_path(notebook, str(secret)) is None
    assert owned_entry_path(notebook, "") is None
    assert owned_entry_path(SimpleNamespace(root_dir=None), "inside.md") is None


def test_outside_and_broken_entries_are_left_out_and_said(tmp_path: Path) -> None:
    root, secret = _tree(tmp_path)
    notebook = _notebook(root, "inside.md", "../secret.md", str(secret), "sub/deep.md", "gone.md")
    host = _Host(notebook)

    host.go_to_heading_in_notebook()

    labels = [node.label for node in host.offered[0]]
    assert labels == ["inside", "deep"]
    headings = [child.label for node in host.offered[0] for child in node.children]
    assert headings == ["Inside heading", "Deep heading"]
    assert "Private heading" not in headings
    said = host.status[-1]
    assert said.startswith("Skipped: 2 entries point outside the notebook and were not opened")
    assert "1 entry could not be read" in said
    assert host.opened == []


def test_a_chosen_heading_opens_only_the_owned_file(tmp_path: Path) -> None:
    root, _secret = _tree(tmp_path)
    notebook = _notebook(root, "../secret.md", "sub/deep.md")
    host = _Host(notebook, pick=lambda nodes: nodes[0].children[0].payload)

    host.go_to_heading_in_notebook()

    assert host.opened == [(root / "sub" / "deep.md").resolve()]
    assert len(host.later) == 1, "the jump to the heading is queued"


def test_nothing_but_rejected_entries_says_why_there_is_nothing(tmp_path: Path) -> None:
    root, _secret = _tree(tmp_path)
    host = _Host(_notebook(root, "../secret.md"))

    host.go_to_heading_in_notebook()

    assert host.offered == []
    assert host.status[-1].startswith("No headings found in notebook entries. Skipped: 1 entry")
    assert "points outside the notebook and was not opened" in host.status[-1]


def test_a_file_that_went_away_after_the_scan_is_reported_not_opened(tmp_path: Path) -> None:
    root, _secret = _tree(tmp_path)

    def pick(nodes):
        (root / "inside.md").unlink()
        return nodes[0].children[0].payload

    host = _Host(_notebook(root, "inside.md"), pick=pick)

    host.go_to_heading_in_notebook()

    assert host.opened == []
    assert host.status[-1] == "Entry file not found: inside.md"


def test_the_sentence_is_empty_when_nothing_was_left_out() -> None:
    assert problems_sentence([], []) == ""
