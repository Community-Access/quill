"""#4706 row 19: Notebook Go to Heading reads the entry files on a worker.

It read every entry file in the menu handler, so a notebook of many entries
froze the window in silence before the heading tree appeared. Synthetic
notebooks only; the task manager here runs nothing until the test says so.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.main_frame_notebook import NotebookUIMixin, scan_notebook_headings


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)


class _Host(NotebookUIMixin):
    def __init__(self, notebook: Any) -> None:
        self.later: list[tuple[Any, ...]] = []
        self._wx = SimpleNamespace(
            OK=4, ICON_INFORMATION=0x800, CallAfter=lambda *call: self.later.append(call)
        )
        self.frame = object()
        self._active_notebook = notebook
        self._task_manager = _Tasks()
        self.statuses: list[str] = []
        self.boxes: list[str] = []
        self.navigators: list[dict[str, Any]] = []
        self.pick: Any = None
        self.opened: list[Path] = []

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _show_message_box(self, message: str, _caption: str, _style: int) -> int:
        self.boxes.append(message)
        return 0

    def _show_tree_navigator(self, *, title: str, root_label: str, nodes: Any) -> Any:
        self.navigators.append({"title": title, "root_label": root_label, "nodes": nodes})
        return self.pick

    def open_file(self, path: Path, **_kw: Any) -> None:
        self.opened.append(path)

    def _jump_to(self, *_args: Any) -> None:
        pass


def _notebook(tmp_path: Path, count: int) -> Any:
    entries = []
    for index in range(count):
        name = f"entry-{index:04d}.md"
        (tmp_path / name).write_text(
            f"# Chapter {index}\n\nbody\n\n## Section {index}\n", encoding="utf-8"
        )
        entries.append(SimpleNamespace(path=name, title=f"Entry {index}"))
    return SimpleNamespace(name="Synthetic", root_dir=str(tmp_path), entries=entries)


def test_many_entries_are_not_read_in_the_menu_handler(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(_notebook(tmp_path, 400))
    reads: list[Path] = []
    real_read = Path.read_text

    def counting_read(self: Path, *args: Any, **kwargs: Any) -> str:
        reads.append(self)
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", counting_read)

    host.go_to_heading_in_notebook()

    assert reads == []  # nothing read on the UI thread
    assert host.navigators == []
    assert [job[0] for job in host._task_manager.jobs] == ["notebook-headings"]
    assert host.statuses == ["Reading the notebook's headings..."]

    host._task_manager.finish()

    assert len(reads) == 400
    assert len(host.navigators) == 1
    shown = host.navigators[0]
    assert shown["title"] == "Headings in Notebook"
    assert shown["root_label"] == "Synthetic"
    assert len(shown["nodes"]) == 400
    assert [child.label for child in shown["nodes"][7].children] == ["Chapter 7", "Section 7"]


def test_choosing_a_heading_opens_the_entry_and_jumps(tmp_path: Path) -> None:
    host = _Host(_notebook(tmp_path, 3))
    target = tmp_path / "entry-0001.md"
    offset = target.read_text(encoding="utf-8").index("## Section 1")
    host.pick = (str(target), offset)

    host.go_to_heading_in_notebook()
    host._task_manager.finish()

    assert host.opened == [target]
    assert host.later == [(host._jump_to, offset, "Jumped to heading")]


def test_a_second_request_while_reading_does_not_start_a_second_scan(tmp_path: Path) -> None:
    host = _Host(_notebook(tmp_path, 3))

    host.go_to_heading_in_notebook()
    host.go_to_heading_in_notebook()

    assert len(host._task_manager.jobs) == 1
    assert host.statuses[-1] == "Still reading the notebook's headings."

    host._task_manager.finish()
    assert len(host.navigators) == 1

    host.go_to_heading_in_notebook()  # and it can be asked again afterwards
    assert len(host._task_manager.jobs) == 1


def test_a_notebook_closed_while_reading_shows_nothing(tmp_path: Path) -> None:
    host = _Host(_notebook(tmp_path, 3))

    host.go_to_heading_in_notebook()
    host._active_notebook = None  # closed before the worker finished
    host._task_manager.finish()

    assert host.navigators == []
    assert host.statuses == ["Reading the notebook's headings..."]


def test_a_replaced_notebook_gets_its_own_scan_not_the_old_result(tmp_path: Path) -> None:
    first_dir = tmp_path / "one"
    second_dir = tmp_path / "two"
    first_dir.mkdir()
    second_dir.mkdir()
    host = _Host(_notebook(first_dir, 2))
    host.go_to_heading_in_notebook()

    second = _notebook(second_dir, 5)
    second.name = "Second"
    host._active_notebook = second
    host.go_to_heading_in_notebook()
    host._task_manager.finish()  # the first notebook's answer: dropped
    assert host.navigators == []
    host._task_manager.finish()

    assert [shown["root_label"] for shown in host.navigators] == ["Second"]
    assert len(host.navigators[0]["nodes"]) == 5


def test_no_headings_is_reported_after_the_scan(tmp_path: Path) -> None:
    (tmp_path / "plain.md").write_text("no headings here\n", encoding="utf-8")
    notebook = SimpleNamespace(
        name="Plain",
        root_dir=str(tmp_path),
        entries=[
            SimpleNamespace(path="plain.md", title="Plain"),
            SimpleNamespace(path="missing.md", title="Missing"),
        ],
    )
    host = _Host(notebook)

    host.go_to_heading_in_notebook()
    host._task_manager.finish()

    assert host.navigators == []
    # The missing entry is named, as #4711 B05 has it.
    assert host.statuses[-1] == (
        "No headings found in notebook entries. Skipped: 1 entry could not be read (Missing)."
    )


def test_no_notebook_still_says_so_at_once() -> None:
    host = _Host(None)
    host.go_to_heading_in_notebook()
    assert host.boxes == ["No notebook is open."]
    assert host._task_manager.jobs == []


def test_the_scan_itself_touches_no_frame_state(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("# One\r\ntext\r\n## Two\r\n", encoding="utf-8")
    nodes = scan_notebook_headings([("A", "a.md", tmp_path / "a.md")])
    assert [(child.label, child.payload[1]) for child in nodes[0].children] == [
        ("One", 0),
        ("Two", len("# One\r\ntext\r\n")),
    ]
