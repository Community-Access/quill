"""The choice of scope is separate from approving the resulting write preview."""

from dataclasses import dataclass

from quill.core.github.context_menu import Confirm, Context, resolve


@dataclass(frozen=True)
class Choice:
    number: int
    enabled: bool
    confirm: Confirm
    detail: str
    choices: tuple[str, ...] = ()

    def selection(self, index: int) -> tuple[int, ...]:
        if self.enabled and self.confirm == Confirm.ASK and self.choices and index == 0:
            return (self.number,)
        return ()

    def preview_required(self, index: int) -> bool:
        return self.enabled and len(self.choices) == 3 and index == 1


def choice_for(ctx: Context, command: str) -> Choice:
    verdict = resolve(ctx).by_id(command)
    number = ctx.number
    if not verdict.enabled:
        return Choice(number, False, Confirm.NONE, verdict.reason)
    detail = verdict.label
    choices: tuple[str, ...] = ()
    if verdict.confirm == Confirm.TYPED:
        detail = f"Deleting #{number} loses comments and links forever. Type {number} to confirm."
    elif verdict.confirm == Confirm.PREVIEW:
        detail = "Review each issue and any skipped changes before continuing."
    elif command.endswith(".close_reopen"):
        closing = ctx.state == "open"
        verb = "Close" if closing else "Reopen"
        detail = f"{verb} #{number}?"
        options = [f"{verb} #{number} only"]
        if closing and ctx.linked_prs:
            name = f"pull request #{ctx.linked_number}" if ctx.linked_number else "pull request"
            detail += f" A linked {name} may close this issue when merged."
        if closing and ctx.children_open:
            count = ctx.children_open
            noun = "sub-issue" if count == 1 else "sub-issues"
            options.append(f"Preview closing #{number} and its {count} open {noun}")
        elif not closing and ctx.parent_closed and ctx.parent_number:
            options.append(f"Preview reopening #{number} and its parent #{ctx.parent_number}")
        choices = (*options, "Cancel")
    elif command.endswith(".transfer"):
        detail = f"Transfer #{number}?"
        if ctx.parent_number:
            detail += f" This removes it from the sub-issues of #{ctx.parent_number}."
        choices = (f"Transfer #{number}", "Cancel")
    return Choice(number, True, verdict.confirm, detail, choices)
