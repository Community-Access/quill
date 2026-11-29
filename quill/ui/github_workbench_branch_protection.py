"""Protect Branch and Remove Protection, from a branch's row (GitHub PRD 18.3.1; RS-3).

Classic branch protection used to be reachable only through the editor's
Configure Branch Protection dialog. A branch row now makes the first protection
(a pull request, with a number of approvals) and removes it, each confirmed from
what GitHub says afterwards. Every other setting is on the protection's sheet.
The engine is :mod:`quill.core.github.branch_protection`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.github.items_provider import GitHubBranch

__all__ = ["BRANCH_PROTECTION_REASONS", "BRANCH_PROTECTION_VERBS", "GitHubWorkbenchProtectionMixin"]

BRANCH_PROTECTION_VERBS: dict[str, frozenset[str]] = {
    "protect_branch": frozenset({"branch"}),
    "remove_protection": frozenset({"branch"}),
}
BRANCH_PROTECTION_REASONS: dict[str, str] = {
    "protect_branch": "This branch is already protected; Alt+Enter opens its protection sheet.",
    "remove_protection": "This branch has no classic protection to remove.",
}


class GitHubWorkbenchProtectionMixin:
    frame: Any
    signed_in: bool
    _say: Callable[[str], None]
    _background: Callable[[str, Callable[[], Any], Callable[[Any], None]], None]
    _confirm: Callable[[str, str], bool]
    _ask_text: Callable[..., str]
    _repo_for: Callable[[Any], str]

    def github_api(self) -> Any:
        raise NotImplementedError

    def _fits_protect_branch(self, row: object) -> bool:
        return self.signed_in and isinstance(row, GitHubBranch) and not row.protected

    def _fits_remove_protection(self, row: object) -> bool:
        return self.signed_in and isinstance(row, GitHubBranch) and row.protected

    def _do_protect_branch(self, ref: Any, row: object) -> None:
        assert isinstance(row, GitHubBranch)
        from quill.core.github.branch_protection import (
            ProtectionRefused,
            protect_branch,
            starter_body,
        )

        repo, name, title = self._repo_for(ref), row.name, "Protect Branch"
        answer = self._ask_text(
            title, f"Approvals each pull request into {name} needs, 0 to 10:", value="1"
        )
        if not answer:
            return
        if not answer.isdigit() or int(answer) > 10:
            self._say("Approvals are a whole number, 0 to 10. Nothing was protected.")
            return
        approvals = int(answer)
        try:
            starter_body(approvals)
        except ProtectionRefused as exc:
            self._say(str(exc))
            return
        needs = "a pull request" + (
            f" with {approvals} approval{'s' if approvals != 1 else ''}" if approvals else ""
        )
        question = (
            f"Protect {name} in {repo}? Changes would need {needs}, and force pushes and "
            "deletion would be blocked. Everything else is on its protection sheet."
        )
        if not self._confirm(title, question):
            return
        api = self.github_api()
        self._background(
            f"protect {name}",
            lambda: protect_branch(api, repo, name, approvals=approvals),
            lambda said: (self._say(str(said)), self.frame.reload()),
        )

    def _do_remove_protection(self, ref: Any, row: object) -> None:
        assert isinstance(row, GitHubBranch)
        from quill.core.github.branch_protection import read_protection, remove_protection
        from quill.core.github.rulesets import classic_as_rules, summary

        repo, name, title = self._repo_for(ref), row.name, "Remove Protection"
        api = self.github_api()

        def ask(seen: Any) -> None:
            if seen is None:
                self._say(f"{name} in {repo} has no protection; there is nothing to remove.")
                self.frame.reload()
                return
            what = summary(classic_as_rules(seen, name))
            question = f"Remove all protection from {name} in {repo}? It has: {what}"
            if not self._confirm(title, question):
                return
            self._background(
                f"remove the protection of {name}",
                lambda: remove_protection(api, repo, name, seen=seen),
                lambda said: (self._say(str(said)), self.frame.reload()),
            )

        self._background(
            f"read the protection of {name}", lambda: read_protection(api, repo, name), ask
        )
