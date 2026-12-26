"""The GitHub Workbench provider's help: the catalogue, Help and Learning, the guide.

GitHub PRD section 7 and Part D, for
:class:`quill.ui.github_workbench_window.GitHubWorkbenchProvider`. Every word
comes from the wx-free catalogue :mod:`quill.core.github.workbench_help`, so
F1, Shift+F1, Search Help, the Words node and the generated reference say the
same thing (D19). The frame's help keys
(:mod:`quill.ui.workbench_frame_help`) ask the hooks here.

- **Help and Learning** (D11): ``help:`` nodes list topics as rows (Do
  Something's tasks, the guide's chapters, Words, Keys, What Changed, Ask a
  Person). Enter on a topic reads it, or opens the chapter or the address it
  names; Take Me There goes to the place a task is about (D12).
- **Ctrl+F1** opens the GitHub Guide that ships with the editor at the
  chapter for this node, or its contents page when that chapter is missing.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from quill.core.github import workbench_help as catalogue
from quill.core.github.explore_models import ExploreRow
from quill.core.workbench.menus import MenuSub, all_rows
from quill.core.workbench.tree import NodeSpec
from quill.ui.github_workbench_why import GitHubWorkbenchWhyMixin

__all__ = ["HELP_PREFIX", "HELP_VERBS", "GitHubWorkbenchHelpMixin"]

HELP_PREFIX = "help:"

#: The help rows' own verbs, for the actions mixin's table of native verbs.
HELP_VERBS = {
    verb: frozenset({"help_topic"})
    for verb in ("open_topic", "take_me_there", "walk_me_through", "do_it")
} | {"why": frozenset({"view"})}


class GitHubWorkbenchHelpMixin(GitHubWorkbenchWhyMixin):
    """Help hooks for the GitHub provider. Runs on the UI thread except :meth:`load_help`."""

    frame: Any
    _guide_product: str

    def help_purpose(self) -> str:
        return catalogue.SURFACE_PURPOSES["GitHub Workbench"]

    def help_example(self) -> str:
        """F1's example from the person's own data (D14, GH-R-109); "" when too little is known."""
        from quill.core.github.help_examples import Situation, example_for

        frame = self.frame
        row = frame.selected_row() if frame is not None else None
        kind = ""
        if row is not None and frame.current is not None:
            kind = str(self.row_type(frame.node(frame.current), row))  # type: ignore[attr-defined]
        return example_for(
            Situation(
                repository=self.current_repository_name(),  # type: ignore[attr-defined]
                login=self.account_name(),  # type: ignore[attr-defined]
                row_kind=kind,
                row=_row_name(row),
            )
        )

    def catalogue_node_help(self, template: str, key: str) -> str:
        return catalogue.node_help_for(template, key)

    def glossary_for(self, row_type: str) -> tuple[str, str]:
        return catalogue.word_for(row_type)

    def empty_text(self, ref: Any, _node: NodeSpec) -> str:
        return catalogue.empty_text_for(ref.template, ref.key)

    def key_text(self) -> str:
        keys = getattr(self.frame, "_keys", {}) if self.frame is not None else {}
        lines = [f"{name}: {text}" for name, text in catalogue.KEY_FAMILIES]
        lines.append("")
        for spec in getattr(self, "menu", ()):
            lines.append(spec.title.replace("&", "") + " menu:")
            for row in spec.rows:
                if isinstance(row, MenuSub):
                    lines.append(f"  {row.title.replace('&', '')}: a submenu")
                elif row is not None:
                    key = keys.get(row.command_id, row.key)
                    lines.append(f"  {row.label.replace('&', '').rstrip('.')}: {key}")
        return "\n".join(lines)

    def search_help(
        self, words: str, commands: Mapping[str, tuple[str, str]]
    ) -> list[catalogue.HelpHit]:
        labels: dict[str, str] = {}
        for template, node in self.tree.all_nodes():
            labels[f"{template}:{node.key}"] = node.label
        return catalogue.search_help(words, commands, labels)

    def load_help(self, node: NodeSpec) -> list[ExploreRow]:
        """A Help and Learning node's topics, as rows."""
        view = node.loader.removeprefix(HELP_PREFIX)
        keys: dict[str, tuple[str, str]] = {}
        if view == "keys":
            bound = getattr(self.frame, "_keys", {}) if self.frame is not None else {}
            for _spec, row in all_rows(getattr(self, "menu", ())):
                label = row.label.replace("&", "").rstrip(".")
                keys[row.command_id] = (label, bound.get(row.command_id, row.key))
        if view in ("tutorials", "tips"):
            return self._learning_rows(view)
        from quill.core.github.workbench_prefs import load_prefs
        from quill.core.github.workbench_tips import BEE, voice

        # Words are QUILLBee's to explain (D16), or plain help when chosen.
        plain = load_prefs().plain_help
        return [
            ExploreRow(
                topic.title,
                voice(BEE, topic.body, plain=plain) if view == "words" else topic.body,
                "",
                "",
                "help_topic",
                topic.target,
            )
            for topic in catalogue.help_rows(view, keys)
        ]

    def _learning_rows(self, view: str) -> list[ExploreRow]:
        """Tutorials (with your progress in QUILL) and Tips (D11, D16)."""
        from quill.core.github import workbench_learning as learning

        if view == "tips":
            from quill.core.github.workbench_prefs import load_prefs

            return [
                ExploreRow(tip, detail, "", "", "help_topic", "")
                for tip, detail in learning.tip_rows(plain=load_prefs().plain_help)
            ]
        lessons = _lessons()
        store = self._tutorial_progress()
        self.local_note = learning.tutorials_note(lessons, store)
        return [
            ExploreRow(label, detail, "", "", "help_topic", target)
            for label, detail, target in learning.tutorial_rows(lessons, store)
        ]

    def _tutorial_progress(self) -> Any:
        """QUILL's lesson progress; QUILL Lite has no GitHub lessons, so none."""
        if getattr(self, "_guide_product", "quill") != "quill":
            return None
        try:
            from quill.core.paths import data_dir
            from quill.core.tutorials.progress import load_progress

            return load_progress(data_dir(), "quill_tutorials.json")
        except Exception:  # noqa: BLE001 - no progress is an empty one, never a failure
            return None

    # -- the guide ------------------------------------------------------------

    def open_guide(self, ref: Any, chapter: str = "") -> None:
        """Ctrl+F1: the GitHub Guide at the chapter for *ref* (or *chapter*)."""
        from quill.core.guide_locations import find_guide

        number = chapter or catalogue.chapter_for(ref.template, ref.key)
        product = getattr(self, "_guide_product", "quill")
        contents = find_guide(product, "github")  # type: ignore[arg-type]
        if contents is None:
            self._say("The GitHub Guide is not in this copy. Reinstalling puts it back.")
            return
        page = _chapter_page(contents, number) or contents
        if not webbrowser.open(page.as_uri()):
            self._say(f"The GitHub Guide is at {page}")

    # -- the topic rows' actions -------------------------------------------------

    def _do_open_topic(self, ref: Any, row: object) -> None:
        assert isinstance(row, ExploreRow)
        target = row.key
        if target.startswith("tutorial:"):
            self._open_tutorial(row)
        elif target.startswith("chapter:"):
            self.open_guide(ref, target.removeprefix("chapter:"))
        elif target.startswith("mailto:"):
            from quill.core.mail_drafts import draft_from_mailto

            self._send_mail(draft_from_mailto(target))
        elif target == catalogue.REPORT_TARGET:
            self._report_help_problem()
        else:
            self.frame.details.SetFocus()

    def _report_help_problem(self) -> None:
        """A message in the person's own email, saying where they were (GH-R-117)."""
        from quill import __version__

        frame = self.frame
        history = list(getattr(frame, "history", []))
        place = next((r for r in reversed(history) if not r.key.startswith("help")), None)
        where = ""
        if place is not None:
            try:
                label = (
                    self.tree.template_node(place.template, place.key)
                    if place.template
                    else self.tree.node(place.key)
                ).label
            except (KeyError, AttributeError):
                label = place.key
            where = f"{label}{f', {place.instance}' if place.instance else ''}"
        self._send_mail(
            catalogue.help_report_draft(where, getattr(frame, "last_result", ""), __version__)
        )

    def _send_mail(self, draft: Any) -> None:
        """The family's mail handoff: the clipboard first, then the mail program, one sentence.

        Windows can say a mail program answered when none did, so the address,
        the subject and the message are on the clipboard before it is asked
        (quill.ui.mail_handoff). The handoff speaks through this window's voice.
        """
        from types import SimpleNamespace

        from quill.ui.mail_handoff import send_mail

        send_mail(SimpleNamespace(_announce=self._say, frame=self.frame), draft, title="Email")

    def _do_take_me_there(self, _ref: Any, row: object) -> None:
        from quill.ui.workbench_frame import NodeRef

        assert isinstance(row, ExploreRow)
        template, _, key = row.key.partition(":")
        if not _place(row.key):
            self._say("This topic is not about one place.")
            return
        instance = next(iter(self.instances(template)), "") if template else ""  # type: ignore[attr-defined]
        if template and not instance:
            self._say("Open a repository first. Ctrl+L opens one by name or link.")
            return
        if self.frame.select(NodeRef(template, key, instance)):
            self.frame.tree.SetFocus()

    def _open_tutorial(self, row: ExploreRow) -> None:
        """Enter on a lesson: the editor's Tutorials window at it, or a walk here."""
        slug = row.key.removeprefix("tutorial:")
        editor = getattr(self.frame, "_editor", None)
        opener = getattr(editor, "open_quill_tutorials", None)
        if getattr(self, "_guide_product", "quill") == "quill" and callable(opener):
            opener(slug)
            return
        self._do_walk_me_through(None, row)

    def _do_walk_me_through(self, ref: Any, row: object) -> None:
        """Walk Me Through It: go where the task starts, then say its steps one at a time."""
        assert isinstance(row, ExploreRow)
        if row.key.startswith("tutorial:"):
            from quill.core.github.workbench_learning import lesson_steps

            lesson = next((t for t in _lessons() if f"tutorial:{t.slug}" == row.key), None)
            if lesson is not None:
                keys = getattr(self.frame, "_keys", {})
                self.frame.start_walk(
                    lesson.title, "", lesson_steps(lesson, lambda c: keys.get(c, ""))
                )
            return
        if _place(row.key):
            self._go_quietly(row.key)
        self.frame.start_walk(row.label, row.detail)

    def _fits_do_it(self, row: object) -> bool:
        return isinstance(row, ExploreRow) and bool(catalogue.do_it_command(row.label))

    def _do_do_it(self, ref: Any, row: object) -> None:
        """Do It: the one command the task comes down to, where it belongs."""
        assert isinstance(row, ExploreRow)
        command = catalogue.do_it_command(row.label)
        template, _, _key = row.key.partition(":")
        if template and not self._go_quietly(row.key):
            self._say("Open a repository first. Ctrl+L opens one by name or link.")
            return
        self.frame.run(command)

    def _go_quietly(self, target: str) -> bool:
        """Select the node *target* names, in the first open repository; False if none."""
        from quill.ui.workbench_frame import NodeRef

        template, _, key = target.partition(":")
        instance = next(iter(self.instances(template)), "") if template else ""  # type: ignore[attr-defined]
        if template and not instance:
            return False
        return bool(self.frame.select(NodeRef(template, key, instance)))

    def _say(self, text: str) -> None:  # replaced by the actions mixin's, which comes first
        if self.frame is not None:
            self.frame._say(text)


def _chapter_page(contents: Path, number: str) -> Path | None:
    """The chapter file numbered *number* beside the guide's contents page."""
    stem = contents.stem  # github-guide
    found = sorted(contents.parent.glob(f"{stem}-{number}-*{contents.suffix}"))
    return found[0] if found else None


def _place(target: str) -> bool:
    """Whether a topic's target names a place in the tree ("repository:issues")."""
    _template, colon, key = target.partition(":")
    return bool(colon and key) and not target.startswith((
        "chapter:",
        "mailto:",
        "report:",
        "tutorial:",
    ))


def _lessons() -> tuple[Any, ...]:
    from quill.core.tutorials.github_lessons import github_lessons

    return github_lessons()


def _row_name(row: object) -> str:
    """A row as the list names it: "#42 Crash on start", "main", "abc1234"."""
    if row is None:
        return ""
    number, title = getattr(row, "number", None), getattr(row, "title", "")
    if isinstance(number, int) and number and title:
        return f"#{number} {title}"
    for name in ("label", "name", "short_sha", "tag"):
        value = getattr(row, name, "")
        if isinstance(value, str) and value:
            return value
    return ""
