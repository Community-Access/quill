"""Standalone QuillPress preflight and confirmed publish results."""

from __future__ import annotations

from typing import Any

from quill.core import action_feedback
from quill.core.wordpress import checks
from quill.ui import wordpress_dialogs as dlg


def confirm(
    host: Any, title: str, site: str, verb: str, findings: list[checks.Finding], problems: list[str]
) -> bool:
    if host.press_preflight and (findings or problems):
        count = len(findings) + len(problems)
        choice = dlg.ask_choice(
            host.parent,
            host.show_modal,
            title="Check Before Publishing",
            prompt=f"{count} {'issue' if count == 1 else 'issues'} in '{title}'. &Choose:",
            rows=["Fix", "Publish Anyway", "Cancel"],
            initial=2,
            help_text="Fix goes to the first issue. Publishing needs confirmation. Escape cancels.",
        )
        if choice == 0:
            first = findings[0] if findings else None
            text = host.current_text()
            if first and first.excerpt and first.excerpt in text:
                start = text.index(first.excerpt)
                if hasattr(host, "press_select"):
                    host.press_select(start, start + len(first.excerpt))
                else:
                    host.go_to_offset(start)
            host.announce(first.message if first else problems[0])
        if choice != 1:
            return False
    return dlg.confirm(
        host.parent,
        host.show_modal,
        title=f"{verb} on {site}",
        message=f"{verb} '{title}' on {site}?",
        yes_label=verb,
    )


def published(
    host: Any, title: str, site: str, link: str, was_public: bool, confirmed_at: str = ""
) -> None:
    verb = "Updated" if was_public else "Published"
    when = f" at {confirmed_at}" if confirmed_at else ""
    message = f"{verb} '{title}' on {site}{when}."
    if getattr(host, "press_copy_link", True):
        if not link or not _copy(host, link):
            host.announce(f"{verb} '{title}' on {site}, but copying failed, so try Copy Address.")
            return
        message += " Link copied."
    if action_feedback.resolve(getattr(host, "press_feedback", "sound"), has_sound=False)[1]:
        host.announce(message)


def _copy(host: Any, link: str) -> bool:
    if hasattr(host, "press_copy_address"):
        return bool(host.press_copy_address(link))
    host.set_clipboard_text(link)
    return True
