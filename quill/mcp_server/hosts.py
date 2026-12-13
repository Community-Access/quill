"""In-memory editor and project adapters for the existing Quill gateways."""

from collections import deque
from difflib import unified_diff
from io import BytesIO

from quill.core.ai.agent import SAFE_TOOL_IDS
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.doc_images import resolve_image_source
from quill.core.ai.project_store import git_status_text
from quill.core.ai.project_task import ProjectTaskRunner, TurnLog
from quill.core.ai.tool_gateway import ToolError
from quill.io.office_text import is_office_path, read_office_text
from quill.mcp_server.scan import thumbnail


def diff(old, new):
    return "\n".join(unified_diff(old.splitlines(), new.splitlines(), lineterm=""))


class Review:
    def __init__(self, confirm):
        self.confirm = confirm
        self.notes = []

    def ask(self, tool, summary):
        return (
            ApprovalChoice.ONCE if self.confirm(f"{tool.name}: {summary}") else ApprovalChoice.DENY
        )

    def note(self, text):
        self.notes.append(text)

    def review(self, changes):
        report = "\n".join(
            f.row_text() + "\n" + diff(f.original, f.proposed) for f in changes.files
        )
        if self.confirm("Apply these project changes?\n" + report):
            changes.accept_all()
            return True
        return False

    def approve_command(self, assessment, question):
        return "once" if self.confirm(question + "\n" + assessment.command) else "deny"

    def keep_waiting(self, seconds):
        return self.confirm(f"Continue the command after {seconds:g} seconds?")

    def plan_ready(self, steps):
        self.note("\n".join(steps))

    def command_done(self, sentence, output, ok):
        self.note(sentence)

    def files_changed(self, paths):
        self.note(f"{len(paths)} files changed.")


class Workspace(ProjectTaskRunner):
    def project_review(self):
        """Show the person pending project edits for approval and apply only accepted edits."""
        return self._review_pending() or "No pending edits."

    def project_discard(self):
        """Discard pending proposals without touching files."""
        self.changes.clear()
        return "Proposals cleared."

    def project_undo(self):
        """Ask the person to restore the last project checkpoint."""
        if not self.ui.confirm("Restore the last Quill project checkpoint?"):
            raise ValueError("Undo declined.")
        return self.undo_last_turn().sentence

    def ask_person(self, question):
        return f"Ask the person in the current conversation: {question}"

    def point_to(self, path, line, note):
        return f"{self.project.relative(self.project.resolve(path))}:{line} — {note}"

    def run_command(self, command, reason):
        if not self.allow_commands:
            raise ToolError("Project commands require the server's --allow-commands option.")
        return super().run_command(command, reason)


def workspace(project, review, scratch, activity, commands):
    runner = Workspace(
        None,
        review,
        project,
        review,
        scratch,
        activity=activity,
        git_reader=(lambda: git_status_text(project.root)) if project.is_git else None,
    )
    runner.allow_commands = commands
    runner.turns.append(TurnLog(1, "Local MCP session"))
    return runner


class Editor:
    def __init__(self, project, review):
        self.project = project
        self.review = review
        self.doc_new()

    def doc_new(self, text: str = ""):
        """Start a temporary text buffer. Export the previous buffer first if needed."""
        self.text = text
        self.path = None
        self.start = self.end = 0
        self.undo = deque(maxlen=20)
        self.redo = deque(maxlen=20)
        return {"characters": len(text)}

    def doc_open(self, path: str):
        """Load text, Markdown, HTML or modern Office text into the working editor."""
        source = self.project.resolve(path)
        if source.suffix.lower() in {".docx", ".odt", ".xlsx", ".ods", ".pptx", ".odp"}:
            text = read_office_text(source).text
        elif is_office_path(source):
            raise ValueError("Convert legacy Office files to a modern format first.")
        else:
            text = self.project.read_text(path)
        result = self.doc_new(text)
        self.path = source
        return result

    def doc_save_as(self, path: str):
        """Write the current buffer to a new UTF-8 .txt, .md, or .html file. Never replaces."""
        target = self.project.resolve(path)
        if target.suffix.lower() not in {".txt", ".md", ".html", ".htm"}:
            raise ValueError("Use .txt, .md or .html.")
        with target.open("x", encoding="utf-8") as stream:
            stream.write(self.text)
        return path

    def doc_select(self, start: int, end: int):
        """Select a zero-based half-open character range or place the cursor at equal offsets."""
        if not 0 <= start <= end <= len(self.text):
            raise ValueError("Selection outside document.")
        self.start, self.end = start, end
        return self.get_selection()

    def doc_statistics(self):
        """Return word, line and character counts and selection offsets."""
        return dict(
            words=len(self.text.split()),
            characters=len(self.text),
            lines=len(self.text.splitlines()),
            start=self.start,
            end=self.end,
        )

    def get_document(self):
        return self.text

    def get_selection(self):
        return self.text[self.start : self.end]

    def get_outline(self):
        return [line for line in self.text.splitlines() if line.startswith("#")]

    def get_file_type(self):
        return self.path.suffix.lower()[1:] if self.path else "markdown"

    def get_cursor_position(self):
        return self.text.count("\n", 0, self.end) + 1, self.end - self.text.rfind("\n", 0, self.end)

    def get_current_section(self):
        import re

        starts = [m.start() for m in re.finditer(r"^#{1,6} ", self.text, re.M)]
        left = max((x for x in starts if x <= self.start), default=0)
        right = min((x for x in starts if x > self.start), default=len(self.text))
        return self.text[left:right]

    def load_image(self, image):
        if image.source.startswith("data:"):
            content = resolve_image_source(image.source, None)
            if isinstance(content, bytes):
                return thumbnail(BytesIO(content))
            raise ToolError("Invalid inline picture.")
        base = self.path.parent if self.path else self.project.root
        relative = base.relative_to(self.project.root) / image.source
        return thumbnail(self.project.resolve(str(relative)))

    def preview_diff(self, review):
        return self.review.confirm(
            "Apply this buffer edit?\n" + diff(review.original, review.revised)
        )

    def announce(self, message):
        self.review.note(message)

    def create_undo_checkpoint(self, label):
        self.undo.append((self.text, self.start, self.end))
        self.redo.clear()

    def apply_document_text(self, text):
        self.text = text
        self.start = self.end = 0

    def apply_replacement(self, text):
        self.text = self.text[: self.start] + text + self.text[self.end :]
        self.start = self.end = self.start + len(text)

    def apply_insert(self, text):
        self.start = self.end
        self.apply_replacement(text)

    def run_command(self, command_id):
        actions = {
            "format.bold": lambda s: f"**{s}**",
            "format.italic": lambda s: f"*{s}*",
            "format.upper_case": str.upper,
            "format.lower_case": str.lower,
            "format.sentence_case": str.capitalize,
            "format.title_case": str.title,
            "format.insert_bullet_list": lambda s: "\n".join("- " + x for x in s.splitlines()),
            "format.insert_numbered_list": lambda s: "\n".join(
                f"{i}. {x}" for i, x in enumerate(s.splitlines(), 1)
            ),
        }
        if command_id not in SAFE_TOOL_IDS:
            raise ToolError("Command unavailable.")
        if command_id in actions:
            self.create_undo_checkpoint(command_id)
            self.apply_replacement(actions[command_id](self.get_selection()))
        elif command_id == "edit.select_all":
            self.doc_select(0, len(self.text))
        elif command_id in ("edit.undo", "edit.redo"):
            src, dest = (
                (self.undo, self.redo) if command_id == "edit.undo" else (self.redo, self.undo)
            )
            if not src:
                raise ToolError("No earlier state available.")
            dest.append((self.text, self.start, self.end))
            self.text, self.start, self.end = src.pop()
        elif command_id == "tools.word_count":
            self.review.note(str(self.doc_statistics()))
        else:
            raise ToolError("This command needs the desktop editor. Use doc_save_as to save.")
