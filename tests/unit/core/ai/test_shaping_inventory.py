"""What Shapes the AI (#2538): the inventory, on a fixture project and a fake engine.

Two scopes that must never be confused: what is *set up* on this computer, and
what the task's latest turn was actually *sent*. The loaded scope is read from
the record the runner made while it built the turn, so these tests drive a real
:class:`ProjectTaskRunner` and compare the list with the text the engine got.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ai import shaping_inventory as inventory
from quill.core.ai.harness import HarnessCapabilities, HarnessResult
from quill.core.ai.project import Project
from quill.core.ai.project_store import (
    MAX_INSTRUCTION_CHARS,
    find_instruction_files,
    instruction_parts,
    instructions_text,
    set_instruction_choice,
)
from quill.core.ai.project_task import ProjectTaskRunner


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("QUILL_DATA_DIR", str(data))
    return data


@pytest.fixture
def project(tmp_path: Path) -> Project:
    root = tmp_path / "proj"
    (root / ".github").mkdir(parents=True)
    (root / "src" / "cli").mkdir(parents=True)
    (root / "AGENTS.md").write_text("Run pytest before you finish.\n", encoding="utf-8")
    (root / ".github" / "copilot-instructions.md").write_text(
        "Use British spelling.\n", encoding="utf-8"
    )
    (root / "src" / "cli" / "AGENTS.md").write_text(
        "In this folder, never print; log.\n", encoding="utf-8"
    )
    (root / "src" / "cli" / "main.py").write_text("print(1)\n", encoding="utf-8")
    return Project(root)


class _Session:
    session_id = "s"

    def run(self) -> HarnessResult:
        return HarnessResult("completed", "Done.")

    def cancel(self) -> None:
        pass

    def send(self, _text: str) -> None:
        pass

    def end(self) -> None:
        pass


class _Harness:
    id = "copilot"

    def __init__(self) -> None:
        self.contexts: list[Any] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw):
        self.contexts.append(ctx)
        return _Session()


class _Ui:
    def __getattr__(self, _name: str) -> Any:
        return lambda *_a, **_k: None


def _runner(project: Project, data_dir: Path) -> tuple[ProjectTaskRunner, _Harness]:
    harness = _Harness()
    runner = ProjectTaskRunner(
        harness=harness, approver=object(), project=project, ui=_Ui(), data_dir=data_dir
    )
    return runner, harness


def _sentences(rows: list[inventory.ShapingRow], kind: str = "") -> list[str]:
    return [row.sentence for row in rows if not kind or row.kind == kind]


# -- set up on this computer ------------------------------------------------------ #


def test_a_fresh_computer_says_what_is_absent_rather_than_listing_nothing(data_dir: Path) -> None:
    rows = inventory.available_rows(
        inventory.InventoryRequest(
            data_dir=data_dir, settings=SimpleNamespace(ai_connection="free")
        )
    )

    said = " ".join(_sentences(rows))
    assert "AI in use: QUILL's free AI." in said
    assert "Custom instructions: none changed." in said
    assert "Writing instructions for every document: none written." in said
    assert "Saved prompts: none of your own." in said
    assert "Memory: QUILL keeps no memory of earlier conversations." in said
    assert all(row.scope == inventory.AVAILABLE for row in rows)
    assert all(row.sentence.endswith(".") for row in rows)  # rows read as sentences


def test_changed_instructions_and_writing_files_are_rows_with_their_files(
    data_dir: Path, tmp_path: Path
) -> None:
    from quill.core.ai import custom_instructions, writing_instructions

    saved = custom_instructions.load_instructions()
    first = next(iter(saved.values()))
    first.user_prompt = "Always answer in one short paragraph."
    custom_instructions.save_instructions(saved)
    writing_instructions.save_global_instructions("Write for a general reader.")
    document = tmp_path / "essay.md"
    document.write_text("# Essay\n", encoding="utf-8")
    writing_instructions.save_document_instructions(document, "This essay is formal.")

    rows = inventory.available_rows(
        inventory.InventoryRequest(data_dir=data_dir, document_path=document)
    )

    custom = [row for row in rows if row.kind == "custom_instruction"]
    assert [row.sentence for row in custom] == [
        f"Custom instruction for {first.title}: yours replaces the built-in one."
    ]
    assert "one short paragraph" in custom[0].detail
    assert custom[0].path is not None and not custom[0].editable  # QUILL's own store
    everywhere = next(row for row in rows if row.kind == "writing_global")
    assert (
        everywhere.editable and everywhere.path == writing_instructions.global_instructions_path()
    )
    this_one = next(row for row in rows if row.kind == "writing_document")
    assert "essay.md.quill-instructions.md" in this_one.sentence
    assert this_one.path is not None and this_one.path.is_file()


def test_the_project_rows_name_every_instruction_file_and_its_scope(
    data_dir: Path, project: Project
) -> None:
    rows = inventory.available_rows(inventory.InventoryRequest(data_dir=data_dir, project=project))

    summary = next(row for row in rows if row.kind == "project_notes")
    assert "3 agent instruction files" in summary.sentence
    assert "You have not been asked yet, so no task has been sent them." in summary.sentence
    notes = {row.path.relative_to(project.root).as_posix(): row for row in rows if row.path}
    assert set(notes) >= {"AGENTS.md", ".github/copilot-instructions.md", "src/cli/AGENTS.md"}
    assert "for the whole project" in notes["AGENTS.md"].sentence
    # Nearest wins: the nested file says which folder it is for.
    assert "for files under src/cli/ (the nearest AGENTS.md wins)" in (
        notes["src/cli/AGENTS.md"].sentence
    )
    assert notes["AGENTS.md"].editable and "Run pytest" in notes["AGENTS.md"].detail
    assert any("Engine tools for this project: none turned on." in s for s in _sentences(rows))
    assert any(s.endswith("in this project: none.") for s in _sentences(rows))


def test_the_stored_answer_and_the_permissions_change_the_project_rows(
    data_dir: Path, project: Project
) -> None:
    from quill.core.ai.command_runner import AllowList
    from quill.core.ai.vendor_tools import VendorToolChoices

    set_instruction_choice(data_dir, project, False)
    VendorToolChoices(data_dir, project.key).set_enabled("copilot", {"view"})
    allow = AllowList(data_dir, project.key)
    allow.add("pytest -q")
    allow.set_bypass(True)

    rows = inventory.available_rows(
        inventory.InventoryRequest(data_dir=data_dir, project=project, connection="copilot")
    )
    said = " ".join(_sentences(rows))

    assert "You chose not to use them, so no task is sent them." in said
    assert "GitHub Copilot's own tools" in said
    assert "Commands in this project run without asking." in said
    allowed = next(row for row in rows if row.kind == "commands_allowed")
    assert allowed.sentence.endswith("in this project: 1.") and "pytest -q" in allowed.detail


def test_a_secret_named_file_is_never_read_into_the_list(data_dir: Path, project: Project) -> None:
    (project.root / ".github" / "instructions").mkdir()
    (project.root / ".github" / "instructions" / "keys.instructions.md").write_text(
        "token = ghp_" + "a" * 36 + "\n", encoding="utf-8"
    )

    rows = inventory.available_rows(inventory.InventoryRequest(data_dir=data_dir, project=project))

    assert not any("ghp_" + "a" * 36 in row.detail for row in rows)


# -- loaded by the current task ---------------------------------------------------- #


def test_with_no_task_open_the_loaded_list_says_so_and_claims_nothing() -> None:
    rows = inventory.loaded_rows(None)

    assert _sentences(rows) == [inventory.NO_TASK]


def test_a_task_with_no_turn_yet_has_loaded_nothing(data_dir: Path, project: Project) -> None:
    runner, _harness = _runner(project, data_dir)
    load = inventory.task_load_from_runner(
        runner, kind="project", title="Do a Project Task", connection="copilot", data_dir=data_dir
    )

    rows = inventory.loaded_rows(load)

    assert len(rows) == 1 and "nothing has been loaded" in rows[0].sentence


def test_files_that_are_only_available_are_not_listed_as_loaded(
    data_dir: Path, project: Project
) -> None:
    """The person has not said yes: the files exist, and no turn was sent them."""
    runner, harness = _runner(project, data_dir)
    runner.start("Add a flag.")
    load = inventory.task_load_from_runner(
        runner, kind="project", title="Do a Project Task", connection="copilot", data_dir=data_dir
    )

    rows = inventory.loaded_rows(load)

    assert "AGENTS.md" not in harness.contexts[0].context_text
    assert not [row for row in rows if row.kind == "loaded_note"]
    assert any("you have not been asked about this project's yet" in s for s in _sentences(rows))


def test_the_loaded_list_is_exactly_what_the_engine_was_sent(
    data_dir: Path, project: Project
) -> None:
    set_instruction_choice(data_dir, project, True)
    runner, harness = _runner(project, data_dir)
    runner.start("Add a flag.")
    load = inventory.task_load_from_runner(
        runner,
        kind="project",
        title="Do a Project Task",
        connection="copilot",
        running=True,
        data_dir=data_dir,
    )

    rows = inventory.loaded_rows(load)
    sent = harness.contexts[0].context_text

    loaded = [row for row in rows if row.kind == "loaded_note"]
    assert [row.path.relative_to(project.root).as_posix() for row in loaded] == [
        "AGENTS.md",
        ".github/copilot-instructions.md",
        "src/cli/AGENTS.md",
    ]
    for row in loaded:
        assert f"--- {row.path.relative_to(project.root).as_posix()}" in sent
    assert "for files under src/cli/ (the nearest AGENTS.md wins)" in loaded[2].sentence
    assert rows[0].sentence == "Do a Project Task, turn 1, running now, on GitHub Copilot."
    assert any("this is the first turn of the task" in s for s in _sentences(rows))
    assert all(row.scope == inventory.LOADED for row in rows)


def test_a_file_past_the_cap_is_not_listed_and_a_cut_one_says_so(
    data_dir: Path, project: Project
) -> None:
    long_notes = "Keep every function short.\n" * (MAX_INSTRUCTION_CHARS // 20)
    assert len(long_notes) > MAX_INSTRUCTION_CHARS
    (project.root / "AGENTS.md").write_text(long_notes, encoding="utf-8")
    set_instruction_choice(data_dir, project, True)
    runner, harness = _runner(project, data_dir)
    runner.start("Add a flag.")
    load = inventory.task_load_from_runner(
        runner, kind="project", title="Do a Project Task", data_dir=data_dir
    )

    loaded = [row for row in inventory.loaded_rows(load) if row.kind == "loaded_note"]

    assert len(loaded) == 1  # the cap was spent on the first file
    assert "Only the start was sent; the rest did not fit." in loaded[0].sentence
    assert "copilot-instructions.md" not in harness.contexts[0].context_text


def test_a_later_turn_lists_the_earlier_turns_it_was_told_about(
    data_dir: Path, project: Project
) -> None:
    runner, _harness = _runner(project, data_dir)
    runner.finish(runner.start("Add a flag.").run())
    runner.start("Now test it.")
    load = inventory.task_load_from_runner(
        runner, kind="project", title="Do a Project Task", data_dir=data_dir
    )

    said = _sentences(inventory.loaded_rows(load))

    assert any("what the 1 earlier turn of this task did" in s for s in said)


def test_instructions_text_and_its_record_cannot_disagree(project: Project) -> None:
    files = find_instruction_files(project)
    sent: list[Any] = []

    text = instructions_text(project, files, sent)

    assert [part.rel for part in sent] == [
        part.rel for part, _t in instruction_parts(project, files)
    ]
    for part in sent:
        assert f"--- {part.rel}" in text and not part.cut


def test_a_document_task_says_what_is_true_of_every_task_and_no_more() -> None:
    runner = SimpleNamespace(turns=[object()])
    load = inventory.task_load_from_runner(
        runner, kind="document", title="Do a Document Task", connection="codex"
    )

    said = " ".join(_sentences(inventory.loaded_rows(load)))

    assert "No instruction file, custom instruction, saved prompt or memory was loaded." in said
    assert "this engine has not reported how much it has read" in said


# -- context fill and compaction ---------------------------------------------------- #


def test_context_fill_is_only_a_percentage_when_both_numbers_are_reported() -> None:
    assert "about 85 percent full" in inventory.context_fill_sentence(85_000, 100_000)
    unknown = inventory.context_fill_sentence(85_000, 0)
    assert "percent" not in unknown and "is not known" in unknown
    assert "has not reported" in inventory.context_fill_sentence(0, 0)


def test_crossing_eighty_percent_is_said_once_a_turn_and_only_when_reliable() -> None:
    watch = inventory.ContextFillWatch()

    assert watch.update(70_000, 100_000) is None  # below the line
    assert watch.update(90_000, 0) is None  # the engine did not say how much it holds
    assert watch.update(81_000, 100_000) == "The task's context is about 81 percent full."
    assert watch.update(95_000, 100_000) is None  # already said this turn
    watch.reset()
    assert watch.update(95_000, 100_000) is not None  # a new turn may say it again


def test_a_compaction_is_logged_with_its_time_and_announced_by_nobody_twice() -> None:
    from quill.core.ai import compaction

    compaction.clear_compaction_history()
    try:
        assert "nothing has been condensed" in inventory.compaction_rows()[0].sentence

        compaction.note_compaction(12, datetime(2026, 12, 25, 14, 32))

        rows = inventory.compaction_rows()
        assert [row.sentence for row in rows] == [
            "Conversation condensed. At 14:32, 12 earlier turns became one summary."
        ]
    finally:
        compaction.clear_compaction_history()


def test_a_chat_that_compacts_records_it_once(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.ai import compaction
    from quill.core.ai.chat_session import ChatSession

    class _Backend:
        def respond(self, _prompt: str) -> str:
            return "A short answer."

    compaction.clear_compaction_history()
    try:
        events: list[Any] = []
        session = ChatSession(_Backend(), emit=events.append, token_budget=40, keep_recent=1)
        for index in range(6):
            session.send(f"Question number {index} " + "word " * 30)

        history = compaction.compaction_history()
        summaries = [e for e in events if e.summary == "Summarized earlier turns."]
        assert history and len(history) == len(summaries)  # one record per telling
    finally:
        compaction.clear_compaction_history()
