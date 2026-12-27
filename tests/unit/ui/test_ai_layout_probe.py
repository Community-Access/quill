"""GATE-LAYOUT: every AI dialog lays out whole at 100, 150 and 200 percent (#2590).

The probe (:mod:`tests.unit.ui.ai_layout_probe`) builds each AI window on
made-up data, records every control's rectangle as JSON, and this gate fails on
a control that overlaps another, is cut off, or lies outside its window -- at
each scale -- and on a control that set its own colours, which a High Contrast
theme cannot repaint.

**Hooked to the dialog inventory.** Every custom dialog the inventory
(``quill/tools/dialog_inventory.py``) finds in the AI program's shared modules
-- ``quill/ui/agent_*``, ``quill/ui/project_*`` and ``quill/ui/hosted_ai_*``,
which QUILL and QUILL Lite both open -- must have a probe surface here. A new
dialog with none fails the build until somebody gives the probe made-up data
to build it with. The older QUILL-only AI dialogs (``ai_*``, ``assistant_*``)
are a backlog that may only shrink: ``OLDER_BACKLOG`` counts them, and a
new one there fails too.

Set ``QUILL_LAYOUT_PROBE_OUT`` to a folder to keep the geometry JSON.

What a probe cannot see is a written check for a person, in
``docs/qa/screen-reader-checks-2026-10.md``.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.tools import dialog_inventory  # noqa: E402
from tests.unit.ui import agent_voice_layout_builders as voice_layout  # noqa: E402
from tests.unit.ui import ai_layout_probe as layout  # noqa: E402

LONG = (
    "Replace the selection in Quarterly Report.docx with a second-level heading, "
    "then renumber every heading that follows it."
)


def _changes() -> Any:
    from quill.core.ai.change_set import ChangeSet

    changes = ChangeSet()
    old = "".join(f"    value_{n} = {n}\n" for n in range(1, 41))
    changes.propose_edit(
        "src/package/deeply/nested/a_long_module_name.py",
        old,
        old.replace("value_7 = 7", "value_7 = 70"),
        "The total was wrong.",
    )
    changes.propose_create("docs/new_notes.md", "# Notes\n", "Notes were asked for.")
    changes.propose_delete("old/unused.py", "print('x')\n", "Nothing imports it.")
    return changes


def _hooks(kind: Any, **extra: Any) -> Any:
    return kind(
        announce=lambda _text: None,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
        **extra,
    )


def _approval() -> Any:
    from quill.ui.agent_approval import ApprovalDialog

    return ApprovalDialog(None, LONG)


def _command(command: str) -> Callable[[], Any]:
    def build() -> Any:
        from quill.core.ai.command_runner import assess_command
        from quill.ui.project_command_dialog import CommandApprovalDialog

        return CommandApprovalDialog(None, assess_command(command, Path.cwd()), LONG)

    return build


def _allowed_commands(tmp: Path) -> Any:
    from quill.core.ai.command_runner import AllowList
    from quill.ui.project_command_dialog import AllowedCommandsDialog

    allow = AllowList(tmp, "probe")
    return AllowedCommandsDialog(None, allow, "a-project-with-a-long-name")


def _review() -> Any:
    from quill.ui.project_review_dialog import ProjectReviewDialog

    return ProjectReviewDialog(None, _changes(), lambda _text: None)


def _open_project() -> Any:
    from quill.ui.project_open_dialog import OpenProjectDialog

    return OpenProjectDialog(None, [Path("C:/work/one"), Path("C:/work/a much longer name")])


def _instruction_files() -> Any:
    from quill.ui.project_open_dialog import InstructionFilesDialog

    return InstructionFilesDialog(None, ["AGENTS.md", "CLAUDE.md"], lambda: "Notes.\n" * 30)


def _engine_tools() -> Any:
    from quill.ui.project_open_dialog import EngineToolsDialog

    tools = [
        SimpleNamespace(id=f"t{n}", label=f"Engine tool number {n}", description="Does a thing.")
        for n in range(6)
    ]
    return EngineToolsDialog(None, "GitHub Copilot", tools, frozenset({"t1"}))


def _document_task() -> Any:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    return AgentWindow(None, _hooks(AgentTaskHooks))


def _project_task() -> Any:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    return ProjectTaskWindow(None, _hooks(ProjectTaskHooks, project="a-project"))


def _project_task_with_context(tmp: Path) -> Any:
    from quill.core.ai.project import Project
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    root = tmp / "project"
    root.mkdir()
    (root / "notes.txt").write_text("Synthetic context.", encoding="utf-8")
    project = Project(root)
    window = ProjectTaskWindow(
        None,
        _hooks(
            ProjectTaskHooks,
            project=project.name,
            context_project=project,
            current_project=lambda: project,
            context_data=tmp / "private",
        ),
    )
    owner = window._context_owner
    assert owner is not None
    owner.draft.add_file(project, "notes.txt")
    owner.controls.refresh()
    return window


def _project_run_preferences(tmp: Path) -> Any:
    from quill.core.ai.project import Project
    from quill.core.ai.project_run_choices import ProjectRunChoice
    from quill.core.ai.project_run_settings import ProjectRunSettingsStore
    from quill.ui.project_run_settings_dialog import ProjectRunSettingsDialog

    root = tmp / "project"
    root.mkdir()
    store = ProjectRunSettingsStore(tmp / "private", Project(root))
    return ProjectRunSettingsDialog(
        None,
        store,
        (ProjectRunChoice("test", "python -m pytest", "pytest.ini"),),
        announce=lambda _text: None,
    )


def _sign_in_step() -> Any:
    from quill.ui.hosted_ai_connections import SignInStep

    return SignInStep(None, "Your browser will open. Sign in there.", lambda _d: None)


def _sign_in_code() -> Any:
    from quill.ui.hosted_ai_connections import SignInStep

    return SignInStep(None, "Enter this code on the page.", lambda _d: None, with_code=True)


def _ask_image() -> Any:
    from quill.ui.hosted_ai_image import AskImageDialog

    return AskImageDialog(None, destination="Google, billed to your own key")


def _saved_chats(tmp: Path) -> Any:
    from quill.ui.hosted_ai_saved_chats import SavedConversationsDialog

    return SavedConversationsDialog(None, tmp, lambda _text: None, placement_owner=object())


def _usage() -> Any:
    from quill.ui.hosted_ai_usage import UsageFrame

    rows = [
        SimpleNamespace(
            connection="chatgpt",
            sentence="My ChatGPT plan: 3 requests today from QUILL, counted on this computer.",
            detail="This week, 9 requests.",
            manage_url="https://example.invalid/usage",
        )
    ]
    service = SimpleNamespace(
        usage_rows=lambda _quota=None: rows,
        connection_in_use="chatgpt",
        fetch_quota=lambda **_k: None,
    )
    return UsageFrame(None, service, lambda _text: None)


def _reply_links() -> Any:
    from quill.core.ai import reply_links as links
    from quill.core.ai.reply_links import ReplyTarget
    from quill.ui.hosted_ai_reply_links import LinkActions, ReplyLinksDialog

    targets = [
        ReplyTarget(r"C:\work\notes.md", links.DOCUMENT, path=r"C:\work\notes.md"),
        ReplyTarget("https://example.invalid/a", links.WEB, url="https://example.invalid/a"),
    ]
    actions = LinkActions(
        product="QUILL",
        open_document=lambda _p: None,
        open_url=lambda _u: True,
        reveal=lambda _p: None,
        show_folder=lambda _p: None,
        copy=lambda _t: True,
        ask=lambda *_a, **_k: False,
        recheck=lambda target: target,
    )
    return ReplyLinksDialog(None, targets, actions, lambda _text: None)


def _plan_options() -> Any:
    from quill.ui.hosted_ai_plan_options import PlanOptionsDialog

    account = SimpleNamespace(
        signed_in=True, model="", web_search=False, set_web_search=lambda _a: None
    )
    return PlanOptionsDialog(None, account, "QUILL Lite")


def _aside() -> Any:
    from quill.core.ai.aside import AsideHistory
    from quill.core.ai.gateway_client import GatewayLimits
    from quill.core.ai.hosted_chat import Conversation
    from quill.ui.hosted_ai_aside import AsideDialog

    service = SimpleNamespace(
        own_key_active=False,
        limits=GatewayLimits(max_input_tokens=3000),
        unavailable_reason=lambda _feature="": "",
        converse=lambda *_a, **_k: object(),
        cancel=lambda _request: True,
    )
    conversation = Conversation(excerpts=["An excerpt."])
    conversation.add("user", "Refactor cli.py")
    conversation.add("assistant", "Done. I changed the parser.")
    return AsideDialog(
        None, service, conversation, AsideHistory(), lambda _text: None, ceiling=3000
    )


def _own_key() -> Any:
    import quill.ui.hosted_ai_own_key as module

    real = module.has_own_key
    module.has_own_key = lambda *_a: False  # never read this computer's stored keys
    try:
        return module.OwnKeyDialog(None, SimpleNamespace(ai_own_key_model=""))
    finally:
        module.has_own_key = real


def _agent_validator() -> Any:
    from quill.ui.agent_validator_dialog import AgentValidatorDialog

    return AgentValidatorDialog(None, lambda _dialog, _title: wx.ID_CANCEL).dialog


def _privacy() -> Any:
    from quill.ui.hosted_ai_dialogs import ask_ai_privacy_agreement

    return layout.capture_modal(lambda: ask_ai_privacy_agreement(None))()


def _grants() -> Any:
    from quill.core.ai.approvals import TaskGrant
    from quill.ui.agent_grants_dialog import AgentGrantsDialog

    now = 1_798_000_000.0
    rows = [
        TaskGrant("doc.apply_patch", LONG, now - 1800),
        TaskGrant("doc.insert", "Insert a table of contents.", now - 60),
    ]
    gate = SimpleNamespace(grants=lambda: list(rows), revoke=lambda _name: True)
    return AgentGrantsDialog(
        None,
        gate,
        lambda _text: None,
        rule_rows=["Always allowed: pytest -q in this project.", LONG],
        clock=lambda: now,
    )


def _find_chats(tmp: Path) -> Any:
    from quill.core.ai.session_search import ResultCache
    from quill.ui.hosted_ai_find_chats import FindConversationsDialog

    return FindConversationsDialog(
        None, tmp, lambda _text: None, ResultCache(), run=lambda work, done: done(work())
    )


def _second_opinion() -> Any:
    from quill.core.ai.second_opinion import Reviewer
    from quill.ui.hosted_ai_second_opinion import SecondOpinionDialog

    service = SimpleNamespace(
        connection_rows=lambda: [],
        unavailable_reason=lambda _feature="": "",
        converse=lambda *_a, **_k: object(),
        cancel=lambda _request: True,
    )
    choices = [
        Reviewer("chatgpt", "My ChatGPT plan"),
        Reviewer("anthropic", "Anthropic, billed to your own key"),
    ]
    return SecondOpinionDialog(None, service, LONG, "Done. " * 40, choices, lambda _t: None)


def _legacy_answer_review() -> Any:
    from quill.core.ai.conversation_model import ConversationModel, RecordKind
    from quill.ui.agent_legacy_review import show_legacy_answer_review

    model = ConversationModel()
    model.start_turn(LONG)
    model.append(RecordKind.ANSWER, "A synthetic answer. " * 20)
    return layout.capture_modal(
        lambda: show_legacy_answer_review(None, model, lambda _text: None)
    )()


def _plan_review() -> Any:
    from quill.core.ai.plan_first import PlanSnapshot
    from quill.ui.agent_plan_review import AgentPlanReviewDialog

    return AgentPlanReviewDialog(
        None, PlanSnapshot("probe", LONG, "# Proposed plan\n\n1. Review the document.\n2. Edit it.")
    )


def _in_tmp(build: Callable[[Path], Any]) -> Callable[[], Any]:
    import tempfile

    def run() -> Any:
        return build(Path(tempfile.mkdtemp(prefix="quill-probe-")))

    return run


#: Every probe surface: the inventory key it covers ("" for a frame, which the
#: dialog inventory does not list), and how to build it on made-up data.
def _fork_draft_review() -> Any:
    from quill.core.ai.agent_fork import ForkContext
    from quill.core.ai.fork_text_draft import ForkConnection
    from quill.ui.agent_fork_draft_dialog import ForkDraftReviewDialog

    draft = "Reviewed sample conversation. Nothing has been sent.\n" + LONG
    preview = ForkContext("synthetic", 2, ("record",), draft, 0, False)
    choices = [ForkConnection("own_key", "Own key", "Example AI", "Local test model")]
    return ForkDraftReviewDialog(None, draft, choices, preview)


def _text_relay() -> Any:
    from quill.ui.agent_text_relay_dialog import TextRelayDialog
    from tests.unit.core.ai.test_agent_text_relay import relay

    exchange, _service, _model, _allowed = relay()
    return TextRelayDialog(None, exchange, lambda: True, exchange._engines)


def _independent_fork_frame() -> Any:
    from quill.core.ai.agent_fork import prepare_fork
    from quill.core.ai.conversation_model import ConversationModel, RecordKind
    from quill.core.ai.fork_comparison import capture_reviewed_source
    from quill.core.ai.fork_text_draft import fork_draft_text, ready_fork_connections
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame
    from tests.unit.ui.test_independent_fork_review import FakeService

    model = ConversationModel()
    model.start_turn("Review my example")
    answer = model.append(RecordKind.ANSWER, "Completed synthetic answer")
    model.finish("completed")
    preview = prepare_fork(model, 1)
    draft = fork_draft_text(preview)
    reviewed = capture_reviewed_source(model, answer.id, preview, draft)
    service = FakeService()
    from unittest.mock import patch

    from quill.core.ai import agent_release_scope

    with patch.object(
        agent_release_scope,
        "_RELEASED",
        frozenset({agent_release_scope.PreviewFeature.TEXT_EXCHANGE}),
    ):
        return ForkDraftFrame(
            None,
            service,
            ready_fork_connections(service)[0],
            draft,
            consent=lambda: True,
            announce=lambda _text: None,
            source=SimpleNamespace(reviewed=reviewed),
        )


SURFACES: dict[str, tuple[str, Callable[[], Any]]] = {
    "independent-fork-replies": ("", _independent_fork_frame),
    "send-last-answer-to-another-agent": (
        "quill/ui/agent_text_relay_dialog.py::TextRelayDialog::subclass:wx.Dialog",
        _text_relay,
    ),
    "allow-this-step": (
        "quill/ui/agent_approval.py::ApprovalDialog::subclass:wx.Dialog",
        _approval,
    ),
    "run-this-command": (
        "quill/ui/project_command_dialog.py::CommandApprovalDialog::subclass:wx.Dialog",
        _command("pytest -q tests/unit/core/ai/test_a_rather_long_test_module_name.py"),
    ),
    "run-this-command-warned": (
        "quill/ui/project_command_dialog.py::CommandApprovalDialog::subclass:wx.Dialog",
        _command("pip install requests"),
    ),
    "allowed-commands": (
        "quill/ui/project_command_dialog.py::AllowedCommandsDialog::subclass:wx.Dialog",
        _in_tmp(_allowed_commands),
    ),
    "review-changes": (
        "quill/ui/project_review_dialog.py::ProjectReviewDialog::subclass:wx.Dialog",
        _review,
    ),
    "open-project": (
        "quill/ui/project_open_dialog.py::OpenProjectDialog::subclass:wx.Dialog",
        _open_project,
    ),
    "agent-notes": (
        "quill/ui/project_open_dialog.py::InstructionFilesDialog::subclass:wx.Dialog",
        _instruction_files,
    ),
    "engine-tools": (
        "quill/ui/project_open_dialog.py::EngineToolsDialog::subclass:wx.Dialog",
        _engine_tools,
    ),
    "sign-in-step": (
        "quill/ui/hosted_ai_connections.py::SignInStep::subclass:wx.Dialog",
        _sign_in_step,
    ),
    "sign-in-step-code": (
        "quill/ui/hosted_ai_connections.py::SignInStep::subclass:wx.Dialog",
        _sign_in_code,
    ),
    "ask-about-a-picture": (
        "quill/ui/hosted_ai_image.py::AskImageDialog::subclass:wx.Dialog",
        _ask_image,
    ),
    "saved-conversations": (
        "quill/ui/hosted_ai_saved_chats.py::SavedConversationsDialog::subclass:wx.Dialog",
        _in_tmp(_saved_chats),
    ),
    "reply-links": (
        "quill/ui/hosted_ai_reply_links.py::ReplyLinksDialog::subclass:wx.Dialog",
        _reply_links,
    ),
    "plan-options": (
        "quill/ui/hosted_ai_plan_options.py::PlanOptionsDialog::subclass:wx.Dialog",
        _plan_options,
    ),
    "privacy-agreement": (
        "quill/ui/hosted_ai_dialogs.py::ask_ai_privacy_agreement::wx.Dialog",
        _privacy,
    ),
    "side-question": ("quill/ui/hosted_ai_aside.py::AsideDialog::subclass:wx.Dialog", _aside),
    "my-own-key": ("quill/ui/hosted_ai_own_key.py::OwnKeyDialog::subclass:wx.Dialog", _own_key),
    "agent-validator": (
        "quill/ui/agent_validator_dialog.py::AgentValidatorDialog.__init__::wx.Dialog",
        _agent_validator,
    ),
    "allowed-for-this-task": (
        "quill/ui/agent_grants_dialog.py::AgentGrantsDialog::subclass:wx.Dialog",
        _grants,
    ),
    "find-in-saved-conversations": (
        "quill/ui/hosted_ai_find_chats.py::FindConversationsDialog::subclass:wx.Dialog",
        _in_tmp(_find_chats),
    ),
    "second-opinion": (
        "quill/ui/hosted_ai_second_opinion.py::SecondOpinionDialog::subclass:wx.Dialog",
        _second_opinion,
    ),
    "legacy-answer-list-review": (
        "quill/ui/agent_legacy_review.py::show_legacy_answer_review::wx.Dialog",
        _legacy_answer_review,
    ),
    "agent-learning-first-run": (
        "quill/ui/agent_learning_dialog.py::AgentLearningDialog::subclass:wx.Dialog",
        lambda: voice_layout.learning(True),
    ),
    "agent-learning-dynamic-settings": (
        "quill/ui/agent_learning_dialog.py::AgentLearningDialog::subclass:wx.Dialog",
        lambda: voice_layout.learning(False),
    ),
    "agent-voice-aliases": (
        "quill/ui/agent_voice_alias_dialog.py::AgentVoiceAliasDialog::subclass:wx.Dialog",
        voice_layout.aliases,
    ),
    "agent-practice-sample": (
        "quill/ui/agent_practice_dialog.py::AgentPracticeDialog::subclass:wx.Dialog",
        voice_layout.practice("classic", 0),
    ),
    "agent-practice-workbench-conversation": (
        "quill/ui/agent_practice_dialog.py::AgentPracticeDialog::subclass:wx.Dialog",
        voice_layout.practice("workbench", 1),
    ),
    "agent-practice-guided-review": (
        "quill/ui/agent_practice_dialog.py::AgentPracticeDialog::subclass:wx.Dialog",
        voice_layout.practice("guided", 2),
    ),
    "do-a-document-task-with-voice-controls": ("", voice_layout.voice_task),
    "review-fork-draft": (
        "quill/ui/agent_fork_draft_dialog.py::ForkDraftReviewDialog::subclass:wx.Dialog",
        _fork_draft_review,
    ),
    "review-plan": (
        "quill/ui/agent_plan_review.py::AgentPlanReviewDialog::subclass:wx.Dialog",
        _plan_review,
    ),
    "do-a-document-task": ("", _document_task),
    "do-a-project-task": ("", _project_task),
    "do-a-project-task-with-context": ("", _in_tmp(_project_task_with_context)),
    "project-run-preferences": (
        "quill/ui/project_run_settings_dialog.py::ProjectRunSettingsDialog::subclass:wx.Dialog",
        _in_tmp(_project_run_preferences),
    ),
    "ai-usage": ("", _usage),
}

#: Inventory surfaces in the shared AI modules that the probe cannot build yet,
#: each with why. May only shrink.
NO_PROBE_YET: dict[str, str] = {}

_SHARED = ("quill/ui/agent_", "quill/ui/project_", "quill/ui/hosted_ai_")
_OLDER = ("quill/ui/ai_", "quill/ui/assistant_")


def _custom(prefixes: tuple[str, ...]) -> list[str]:
    snapshot = dialog_inventory.load_snapshot()
    return sorted(
        key
        for key, kind in snapshot.items()
        if kind == dialog_inventory.HARDENED_CUSTOM and key.startswith(prefixes)
    )


def _keep(report: dict[str, Any], folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{report['surface']}-{round(report['scale'] * 100)}.json"
    path = folder / name
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return path


@pytest.fixture
def out_folder(tmp_path: Path) -> Path:
    chosen = os.environ.get("QUILL_LAYOUT_PROBE_OUT", "")
    return Path(chosen) if chosen else tmp_path / "layout"


DISPLAY_REQUIRED = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native geometry and High Contrast need a display",
)


@DISPLAY_REQUIRED
@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.parametrize("scale", layout.SCALES, ids=lambda s: f"{round(s * 100)}pct")
def test_every_control_is_whole_at_every_scale(
    wx_session_app: Any, out_folder: Path, surface: str, scale: float
) -> None:
    report = layout.probe(SURFACES[surface][1], surface, scale)
    saved = _keep(report, out_folder)
    assert json.loads(saved.read_text(encoding="utf-8"))["controls"]  # geometry, as JSON
    assert report["client"][0] > 0 and report["client"][1] > 0
    assert layout.problems(report) == []


@DISPLAY_REQUIRED
@pytest.mark.parametrize("scale", layout.SCALES, ids=lambda s: f"{round(s * 100)}pct")
def test_fork_review_scrolls_actual_readers_and_keeps_cancel_default(wx_session_app, scale):
    from quill.ui.dpi import fit_to_work_area

    with layout.at_scale(scale):
        dialog = _fork_draft_review()
        try:
            layout.measure(dialog, "review-fork-draft", scale)
            fit_to_work_area(dialog)
            dialog.Show()
            dialog.Raise()
            dialog.Layout()
            body = dialog.body
            body.Layout()
            assert dialog.chosen() is None
            assert not dialog.FindWindowById(wx.ID_OK).IsEnabled()
            assert dialog.FindWindowById(wx.ID_CANCEL).IsEnabled()
            assert all(rate > 0 for rate in body.GetScrollPixelsPerUnit())
            for control in (dialog.scope, dialog.choice, dialog.destination, dialog.preview):
                control.SetFocus()
                wx.Yield()
                assert wx.Window.FindFocus() is control
                size = control.GetSize()
                needed = layout._needed(control)
                assert size.width + 2 >= needed[0] and size.height + 2 >= needed[1]
                origin = body.ScreenToClient(control.GetScreenPosition())
                viewport = body.GetClientSize()
                assert -2 <= origin.x < viewport.width
                assert -2 <= origin.y < viewport.height
                if size.height <= viewport.height:
                    assert origin.y + size.height <= viewport.height + 2
                if size.width <= viewport.width:
                    assert origin.x + size.width <= viewport.width + 2
            assert dialog.chosen() is None
        finally:
            dialog.Destroy()


@DISPLAY_REQUIRED
@pytest.mark.parametrize("scale", layout.SCALES, ids=lambda s: f"{round(s * 100)}pct")
def test_fork_frame_scrolls_all_native_actions_and_preserves_reading(wx_session_app, scale):
    """A scroll flag alone is not enough: check virtual geometry and actual Tab focus."""
    from quill.ui.dpi import fit_to_work_area, work_area
    from quill.ui.project_task_layout import ProjectTaskPanel

    with layout.at_scale(scale):
        window = _independent_fork_frame()
        try:
            panel = window.message_box.GetParent()
            assert isinstance(panel, ProjectTaskPanel)
            transcript = window._transcript
            original_minimum = transcript.GetMinSize()
            layout.measure(window, "independent-fork-replies", scale)
            fit_to_work_area(window)
            window.Show()
            window.Raise()
            window.Layout()
            panel.Layout()
            wx.Yield()
            virtual, client = panel.GetVirtualSize(), panel.GetClientSize()
            assert all(rate > 0 for rate in panel.GetScrollPixelsPerUnit())
            assert virtual.width >= client.width and virtual.height >= client.height
            assert transcript.GetMinSize() == original_minimum
            assert transcript.GetSize().height >= original_minimum.height - 2
            leaves = []
            for child in layout._descendants(panel):
                if not layout._visible(child, panel) or isinstance(child, layout._CONTAINERS):
                    continue
                size = child.GetSize()
                need_w, need_h = layout._needed(child)
                assert not child.UseForegroundColour() and not child.UseBackgroundColour()
                if need_w or need_h:
                    assert size.width > 0 and size.height > 0, layout._name(child)
                if not size.width or not size.height:
                    continue
                assert size.width + 2 >= need_w and size.height + 2 >= need_h, layout._name(child)
                position = panel.CalcUnscrolledPosition(
                    panel.ScreenToClient(child.GetScreenPosition())
                )
                rect = [position.x, position.y, size.width, size.height]
                assert rect[0] >= -2 and rect[1] >= -2, layout._name(child)
                assert rect[0] + rect[2] <= virtual.width + 2, layout._name(child)
                assert rect[1] + rect[3] <= virtual.height + 2, layout._name(child)
                assert not any(layout._intersects(rect, prior) for prior in leaves), layout._name(
                    child
                )
                leaves.append(rect)
            assert leaves

            names = (
                "Send",
                "New Conversation",
                "Copy Last Reply",
                "Messages...",
                "Export Conversation...",
                "Compare Source and Fork...",
                "Send Last Answer to Another Agent...",
                "Compare Two Independent Fork Replies...",
                "Close",
            )
            buttons = [
                child
                for child in panel.GetChildren()
                if isinstance(child, wx.Button) and child.GetLabelText() in names
            ]
            assert [button.GetLabelText() for button in buttons] == list(names)

            def focused_in_view(target):
                assert wx.Window.FindFocus() is target
                origin = panel.ScreenToClient(target.GetScreenPosition())
                size, viewport = target.GetSize(), panel.GetClientSize()
                assert -2 <= origin.x < viewport.width
                assert -2 <= origin.y < viewport.height
                if size.width <= viewport.width:
                    assert origin.x + size.width <= viewport.width + 2
                if size.height <= viewport.height:
                    assert origin.y + size.height <= viewport.height + 2

            transcript.ChangeValue("Conversation to read.")
            transcript.SetSelection(2, 7)
            window.message_box.ChangeValue("Unsent draft")
            window.message_box.SetSelection(1, 4)
            for target in (transcript, window.message_box, buttons[0]):
                target.SetFocus()
                wx.Yield()
                focused_in_view(target)
            # Use actual native Tab/Shift+Tab traversal, not individual focus calls.
            nav = wx.NavigationKeyEvent
            for current, following in zip(buttons[:-1], buttons[1:], strict=True):
                assert current.Navigate(nav.IsForward | nav.FromTab)
                wx.Yield()
                focused_in_view(following)
            assert buttons[-1].Navigate(nav.IsBackward | nav.FromTab)
            wx.Yield()
            focused_in_view(buttons[-2])
            for target in (window.message_box, transcript):
                target.SetFocus()
                wx.Yield()
                focused_in_view(target)
            assert window.message_box.GetValue() == "Unsent draft"
            assert window.message_box.GetSelection() == (1, 4)
            assert transcript.GetValue() == "Conversation to read."
            assert transcript.GetSelection() == (2, 7)
            area = work_area(window)
            assert window.GetSize().width <= area[2] and window.GetSize().height <= area[3]
        finally:
            window.Destroy()
            wx.Yield()


@DISPLAY_REQUIRED
@pytest.mark.parametrize("surface", ("do-a-project-task", "do-a-project-task-with-context"))
@pytest.mark.parametrize("scale", layout.SCALES, ids=lambda s: f"{round(s * 100)}pct")
def test_project_task_scrolls_whole_controls_into_view(
    wx_session_app: Any, surface: str, scale: float
) -> None:
    """The viewport is real scrolling, not an excuse to clip the content."""
    from quill.ui.dpi import fit_to_work_area, work_area
    from quill.ui.project_task_layout import ProjectTaskPanel

    with layout.at_scale(scale):
        window = SURFACES[surface][1]()
        try:
            panel = window.instruction.GetParent()
            assert isinstance(panel, ProjectTaskPanel)
            # The existing probe enlarges actual native fonts at each scale.
            layout.measure(window, surface, scale)
            fit_to_work_area(window)
            panel.Layout()
            virtual = panel.GetVirtualSize()
            client = panel.GetClientSize()
            assert panel.GetScrollPixelsPerUnit()[0] > 0
            assert panel.GetScrollPixelsPerUnit()[1] > 0
            assert virtual.width >= client.width and virtual.height >= client.height
            leaves = []
            for child in layout._descendants(panel):
                if not layout._visible(child, panel) or isinstance(child, layout._CONTAINERS):
                    continue
                size = child.GetSize()
                need_w, need_h = layout._needed(child)
                if need_w or need_h:
                    assert size.width > 0 and size.height > 0, layout._name(child)
                if not size.width or not size.height:
                    continue
                assert size.width + 2 >= need_w and size.height + 2 >= need_h, layout._name(child)
                origin = panel.CalcUnscrolledPosition(
                    panel.ScreenToClient(child.GetScreenPosition())
                )
                rect = [origin.x, origin.y, size.width, size.height]
                assert rect[0] >= -2 and rect[1] >= -2, layout._name(child)
                assert rect[0] + rect[2] <= virtual.width + 2, layout._name(child)
                assert rect[1] + rect[3] <= virtual.height + 2, layout._name(child)
                assert not any(layout._intersects(rect, prior) for prior in leaves), layout._name(
                    child
                )
                leaves.append(rect)
            assert leaves
            # Explicitly focus the original instruction and the last command
            # below the fold. Native child-focus scrolling keeps them reachable.
            window.Show()
            window.Raise()
            fit_to_work_area(window)
            panel.Layout()
            window.transcript.ChangeValue("Conversation to read.")
            window.transcript.SetSelection(2, 7)
            window.instruction.ChangeValue("Unsent draft")
            window.instruction.SetSelection(1, 4)

            def assert_focused_in_view(target: wx.Window) -> None:
                assert wx.Window.FindFocus() is target
                position = panel.ScreenToClient(target.GetScreenPosition())
                size = target.GetSize()
                viewport = panel.GetClientSize()
                assert -2 <= position.x < viewport.width
                assert -2 <= position.y < viewport.height
                if size.width <= viewport.width:
                    assert position.x + size.width <= viewport.width + 2
                if size.height <= viewport.height:
                    assert position.y + size.height <= viewport.height + 2

            for target in (
                window.transcript,
                window.instruction,
                window.send_button,
                window.instruction,
            ):
                target.SetFocus()
                wx.Yield()
                assert_focused_in_view(target)
            window.send_button.SetFocus()
            wx.Yield()
            assert_focused_in_view(window.send_button)
            # Invoke wx's actual keyboard navigation event with the Tab flags.
            # UIActionSimulator's OS-key injection returns success on unattended
            # Windows CI but sends no key to this window. Navigate is the native
            # traversal path; only initial focus is set explicitly.
            navigation = wx.NavigationKeyEvent
            assert window.send_button.Navigate(navigation.IsForward | navigation.FromTab)
            wx.Yield()
            next_focus = wx.Window.FindFocus()
            assert next_focus is not None and next_focus is not window.send_button
            assert panel.IsDescendant(next_focus)
            assert_focused_in_view(next_focus)
            assert next_focus.Navigate(navigation.IsBackward | navigation.FromTab)
            wx.Yield()
            assert_focused_in_view(window.send_button)
            assert window.instruction.GetValue() == "Unsent draft"
            assert window.instruction.GetSelection() == (1, 4)
            assert window.transcript.GetValue() == "Conversation to read."
            assert window.transcript.GetSelection() == (2, 7)
            area = work_area(window)
            assert window.GetSize().width <= area[2] and window.GetSize().height <= area[3]
        finally:
            window.Destroy()
            wx.Yield()


@DISPLAY_REQUIRED
@pytest.mark.parametrize("surface", sorted(SURFACES))
def test_no_control_chooses_its_own_colours_so_high_contrast_can_repaint(
    wx_session_app: Any, surface: str
) -> None:
    report = layout.probe(SURFACES[surface][1], surface, 1.0)
    assert layout.contrast_problems(report) == []


@DISPLAY_REQUIRED
def test_a_larger_scale_makes_a_larger_window_with_the_same_controls(wx_session_app: Any) -> None:
    reports = [layout.probe(_approval, "allow-this-step", scale) for scale in layout.SCALES]
    widths = [report["client"][0] for report in reports]
    assert widths[0] < widths[1] < widths[2]  # the scale really reached the layout
    names = [[c["name"] for c in report["controls"]] for report in reports]
    assert names[0] == names[1] == names[2]
    heights = [
        next(c["rect"][3] for c in report["controls"] if c["name"] == "Allow once")
        for report in reports
    ]
    assert heights[0] < heights[1] < heights[2]  # and the text grew with it


# -- the hook to the dialog inventory ------------------------------------------------- #


def test_every_shared_ai_dialog_in_the_inventory_has_a_probe_surface() -> None:
    probed = {key for key, _build in SURFACES.values() if key}
    listed = set(_custom(_SHARED))
    missing = sorted(listed - probed - set(NO_PROBE_YET))
    assert not missing, (
        "an AI dialog has no layout probe surface; add one to SURFACES in "
        "tests/unit/ui/test_ai_layout_probe.py:\n" + "\n".join(missing)
    )
    stale = sorted((probed | set(NO_PROBE_YET)) - listed)
    assert not stale, "no longer in the dialog inventory:\n" + "\n".join(stale)
    assert all(len(reason) > 30 for reason in NO_PROBE_YET.values())


def test_the_older_ai_dialogs_are_a_backlog_that_only_shrinks() -> None:
    older = _custom(_OLDER)
    assert len(older) <= OLDER_BACKLOG, (
        "a new dialog in quill/ui/ai_* or assistant_* has no layout probe surface; "
        "give it one in SURFACES rather than raising the ceiling:\n" + "\n".join(older)
    )
    assert len(older) == OLDER_BACKLOG, "the backlog shrank: lower OLDER_BACKLOG to match"


#: How many older QUILL-only AI dialogs have no probe surface yet (2026-12-25).
OLDER_BACKLOG = 25


# -- the probe catches what it is for -------------------------------------------------- #


def _broken(kind: str) -> Callable[[], Any]:
    def build() -> Any:
        dialog = wx.Dialog(None, title="Broken on purpose")
        dialog.SetClientSize(wx.Size(300, 120))
        wx.StaticText(dialog, label=".", pos=wx.Point(2, 100))  # a lone child would fill
        if kind == "overlap":
            wx.Button(dialog, label="One", pos=wx.Point(10, 10), size=wx.Size(120, 40))
            wx.Button(dialog, label="Two", pos=wx.Point(60, 20), size=wx.Size(120, 40))
        elif kind == "cut-off":
            wx.Button(
                dialog,
                label="A label far too long for its button",
                pos=wx.Point(10, 10),
                size=wx.Size(40, 12),
            )
        elif kind == "off-window":
            wx.Button(dialog, label="Gone", pos=wx.Point(280, 100), size=wx.Size(120, 40))
        elif kind == "colour":
            text = wx.StaticText(dialog, label="Red means stop", pos=wx.Point(10, 10))
            text.SetForegroundColour(wx.Colour(200, 0, 0))
        return dialog

    return build


@pytest.mark.parametrize(
    ("kind", "words"),
    [("overlap", "overlaps"), ("cut-off", "is cut off"), ("off-window", "outside the window")],
)
@DISPLAY_REQUIRED
def test_the_probe_reports_each_kind_of_broken_layout(
    wx_session_app: Any, kind: str, words: str
) -> None:
    report = layout.probe(_broken(kind), kind, 1.0)
    found = layout.problems(report)
    assert any(words in line for line in found), found
    assert all(line.startswith(f"{kind} at 100 percent: ") for line in found)


@DISPLAY_REQUIRED
def test_the_probe_reports_a_control_with_its_own_colours(wx_session_app: Any) -> None:
    report = layout.probe(_broken("colour"), "colour", 1.0)
    assert layout.contrast_problems(report) == [
        "colour: StaticText 'Red means stop' sets its own colours"
    ]
    assert layout.problems(report) == []  # colour is not a layout fault


@DISPLAY_REQUIRED
def test_a_fixed_pixel_size_is_caught_at_200_percent(wx_session_app: Any) -> None:
    """Why GATE-DPI and this gate need each other: a raw size does not grow with the text."""

    def build() -> Any:
        dialog = wx.Dialog(None, title="Raw pixels")
        dialog.SetClientSize(wx.Size(260, 60))
        wx.StaticText(dialog, label=".", pos=wx.Point(2, 44))  # a lone child would fill
        wx.Button(dialog, label="Allow for this task", pos=wx.Point(10, 10), size=wx.Size(150, 30))
        return dialog

    assert layout.problems(layout.probe(build, "raw", 1.0)) == []
    assert any("is cut off" in line for line in layout.problems(layout.probe(build, "raw", 2.0)))
