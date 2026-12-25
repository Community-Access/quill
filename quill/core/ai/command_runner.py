"""Running one approved command for an agent (code.md 4.6) -- wx-free.

``project.run`` is where the real risk is, and where Windows gives the least
help. So the rules are plain and live here:

- **The person approves every command,** unless they put that exact command
  (or a prefix they typed, such as ``pytest``) in this project's permission
  rules themselves (``run pytest allow``; :mod:`quill.core.ai.permission_rules`,
  #2616). The rules are stored in QUILL's app data keyed by the project's
  path, never in the repository: a cloned project must not be able to
  pre-approve its own ``rm -rf``. A ``deny`` rule refuses a command outright.
- **QUILL, not the model, works out the warning lines.** "This may reach the
  internet." for installers and network tools; "This deletes files." for
  ``del``, ``rm`` and friends; "This runs outside the project." for a path that
  leaves the root. "Always allow" is never offered with a warning.
- **Some things the person keeps for themselves** in version one: pushing,
  publishing, ``--force`` against a remote, and changing system settings. The
  agent is told so, and can tell the person how. The list is read from the
  command's text, with the shell's quoting and escapes removed first; a
  command that builds itself as it runs (a variable, a substitution, encoded
  text) cannot be read that way, so it is always shown to the person, even
  when Run Commands Without Asking is on.
- **How it runs:** in the project folder, through ``cmd /d /c`` (Windows) or
  ``/bin/sh -c``, in a process tree Stop can kill whole
  (:mod:`quill.stability.process_tree`), with a scrubbed environment -- no
  API key, no GitHub token, no ``QUILL_*`` variable -- and output to a file.

**What QUILL cannot do, said honestly:** an approved command can reach the
network, read files outside the project, and do anything the person's account
can. The approval is the safety boundary, which is why it has to be clear.
"""

from __future__ import annotations

import os
import re
import shlex
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.ai import permission_rules
from quill.core.ai.permission_rules import ACTION_RUN, Effect, Rule
from quill.core.storage import read_json, write_text_atomic

__all__ = [
    "RULES_HEADER",
    "AllowList",
    "CommandAssessment",
    "CommandResult",
    "CommandRunner",
    "assess_command",
    "child_environment",
    "WARN_DELETES",
    "WARN_NETWORK",
    "WARN_OUTSIDE",
    "WARN_UNREADABLE",
]

WARN_NETWORK = "This may reach the internet."
WARN_DELETES = "This deletes files."
WARN_OUTSIDE = "This runs outside the project."
#: The command builds part of itself when it runs, so the text is not all of it.
WARN_UNREADABLE = (
    "QUILL cannot tell everything this command will run, so it shows it to you "
    "even when commands run without asking."
)

#: Said to the agent when a command is one the person keeps for themselves.
KEPT_FOR_PERSON = (
    "The person keeps this step for themselves. Do not try another way to do it; "
    "tell them the exact command, and they will run it if they want to."
)

_NEVER: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bgit\b.*\bpush\b"), "pushing to a remote"),
    (re.compile(r"\b(npm|yarn|pnpm)\s+publish\b"), "publishing a package"),
    (re.compile(r"\btwine\s+upload\b"), "publishing a package"),
    (re.compile(r"\bcargo\s+publish\b"), "publishing a package"),
    (re.compile(r"\bgem\s+push\b"), "publishing a package"),
    (re.compile(r"\b(dotnet\s+)?nuget\s+push\b"), "publishing a package"),
    (re.compile(r"\bgh\s+(release|repo)\s+(create|delete|edit)\b"), "changing a remote repository"),
    (re.compile(r"\bgit\b.*--force\b|\bgit\b.*\s-f\b.*\b(origin|upstream)\b"), "forcing a remote"),
    (re.compile(r"\b(reg|regedit)(\.exe)?\s+(add|delete|import)\b"), "changing system settings"),
    (
        re.compile(r"\b(bcdedit|diskpart|netsh|setx|schtasks|sc)(\.exe)?\b\s+\S"),
        "changing system settings",
    ),
    (re.compile(r"\bset-executionpolicy\b"), "changing system settings"),
    (re.compile(r"\b(shutdown|restart-computer|stop-computer)\b"), "changing system settings"),
    (re.compile(r"\bformat(\.com)?\s+[a-z]:"), "changing system settings"),
)

_NETWORK = re.compile(
    r"\b(pip3?|uv|poetry|pipx|conda|mamba)\b.*\b(install|add|sync|update|upgrade)\b"
    r"|\bpython[0-9.]*\s+-m\s+pip\b"
    r"|\b(npm|pnpm|yarn|bun)\b\s+(i|install|ci|add|update|upgrade|dlx|create)\b|\bnpx\b"
    r"|\b(curl|wget|invoke-webrequest|iwr|invoke-restmethod|irm|ssh|scp|ftp|sftp)\b"
    r"|\bgit\b\s+(clone|fetch|pull|submodule|ls-remote)\b"
    r"|\b(winget|choco|scoop|brew|apt|apt-get|dnf|yum)\b"
    r"|\bcargo\s+(install|add|update|fetch)\b|\bgo\s+(get|install|mod\s+download)\b"
    r"|\bdotnet\s+(add\s+package|restore|tool\s+install)\b|\bgem\s+install\b"
    r"|\bhttps?://"
)
_DELETES = re.compile(
    r"(^|[\s;&|(])(del|erase|rm|rmdir|rd|remove-item|ri|clear-content|unlink)(\.exe)?\b"
    r"|\bgit\s+(clean|rm)\b|\bshutil\.rmtree\b"
)


#: Where a command line decides what it runs only when it runs: a variable
#: (``%X%``, ``!X!``, ``$X``), a substitution (``$(...)``, backticks), encoded
#: or evaluated text, or the output of another command. The never-list reads
#: text, and this is text it cannot read.
_UNREADABLE = re.compile(
    r"%[^%\s]+%|%~|![^!\s]+!|\$[\w({]|`"
    r"|\b(powershell|pwsh)(\.exe)?\b.*\s-(e|ec|en[a-z]*)\b"
    r"|\b(iex|invoke-expression|eval)\b"
    r"|\bfor\s+/f\b"
)


def _readings(low: str) -> tuple[str, ...]:
    """*low* as the shell will read it, once its quoting and escapes are gone.

    cmd drops a caret and joins quoted pieces, so ``g^it pu^sh`` and
    ``git "pu"sh`` are both ``git push``; a POSIX shell does the same with a
    backslash. The never-list is tried on every reading, in every launch
    context, because the same text may be handed to either shell
    (#4714 row 3).
    """
    plain = low.replace("^", "").replace('"', "").replace("'", "")
    return (low, plain, plain.replace("\\", ""))


@dataclass(frozen=True, slots=True)
class CommandAssessment:
    """What QUILL makes of a command before anyone is asked."""

    command: str
    kept_for_person: str = ""  # a reason, when the command is never run for an agent
    warnings: tuple[str, ...] = ()

    @property
    def runnable(self) -> bool:
        return not self.kept_for_person

    @property
    def may_always_allow(self) -> bool:
        return self.runnable and not self.warnings

    @property
    def unreadable(self) -> bool:
        """True when the text is not all of what will run: the person must see it."""
        return WARN_UNREADABLE in self.warnings


def _tokens(command: str) -> list[str]:
    try:
        return shlex.split(command, posix=os.name != "nt")
    except ValueError:
        return command.split()


def _leaves_root(command: str, root: Path) -> bool:
    """True when an argument names a path outside *root*.

    The first token is the program itself: running the person's own Python
    from where it is installed is not acting outside the project, while
    deleting a file on another drive is.
    """
    for token in _tokens(command)[1:]:
        token = token.strip("\"'")
        if not token or token.startswith("-") and "=" not in token:
            continue
        candidate = token.split("=", 1)[-1]
        looks_absolute = bool(re.match(r"^[A-Za-z]:[\\/]", candidate)) or candidate.startswith((
            "\\\\",
            "/",
            "~",
        ))
        if looks_absolute or ".." in re.split(r"[\\/]", candidate):
            target = Path(candidate).expanduser()
            target = target if target.is_absolute() else root / target
            try:
                resolved = target.resolve()
            except OSError:
                return True
            if resolved != root and root not in resolved.parents:
                return True
    return False


#: Characters that chain, pipe, redirect or substitute under cmd.exe and POSIX shells.
_CHAINING = re.compile(r"[&|;<>^`$%\n\r]")


def assess_command(command: str, root: Path) -> CommandAssessment:
    """The warning lines and the never-list, worked out by QUILL."""
    text = " ".join(command.split())
    low = text.lower()
    for reading in _readings(low):
        for pattern, what in _NEVER:
            if pattern.search(reading):
                return CommandAssessment(text, kept_for_person=what)
    warnings: list[str] = []
    if _NETWORK.search(low):
        warnings.append(WARN_NETWORK)
    if _DELETES.search(low):
        warnings.append(WARN_DELETES)
    if _leaves_root(text, Path(root).resolve()):
        warnings.append(WARN_OUTSIDE)
    if _UNREADABLE.search(low):
        warnings.append(WARN_UNREADABLE)
    return CommandAssessment(text, warnings=tuple(warnings))


def child_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    """The scrubbed environment a command runs with: no keys, tokens or QUILL_*."""
    from quill.core.ai.harness_credentials import scrubbed_child_env

    env = dict(base) if base is not None else scrubbed_child_env()
    secretish = re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY|ACCESS_?KEY|CREDENTIAL)", re.I)
    for name in list(env):
        if name.upper().startswith("QUILL_") or secretish.search(name):
            del env[name]
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    env["FORCE_COLOR"] = "0"
    return env


#: The comment lines at the top of every project's rules document.
RULES_HEADER = """Permission rules for this project, kept in QUILL and never in the project folder.
One rule per line: action, resource, effect. The effect is allow, ask or deny.
The last rule that matches wins, so a later line is an exception to an earlier one.
run pytest allow      lets "pytest" and "pytest -q tests" run without asking.
run * allow           runs every command without asking; put it first so later lines still apply.
run rm * deny         never runs a command that starts with rm.
tool doc.run_command deny   never lets a task use that tool. A tool rule is ask or deny.
A command with a warning line always asks, unless every command is allowed.
Commands QUILL keeps for you, such as pushing or publishing, are never run by a task."""

_PARTS = re.compile(r"&&|\|\||[&|;\n\r]")


class AllowList:
    """This project's permission rules, and the commands they let run unasked (#2616).

    The rules are one text document (:mod:`quill.core.ai.permission_rules`):
    ``run pytest allow``. The last matching rule wins; a compound command is as
    strict as its strictest part; admin policy can only tighten. The older
    list-shaped API (:meth:`entries`, :meth:`add`, :meth:`remove`,
    :attr:`bypass`) reads and writes ``run`` rules in that one document, so the
    Allowed Commands editor and the text are two views of the same thing.

    An ``allow`` rule the person wrote covers the exact command, or that
    command followed by a space ("pytest" allows "pytest -q tests"). Never a
    pattern the model proposed, and never a command with a warning line --
    except under ``run * allow`` (Run Commands Without Asking), which covers
    everything QUILL can read in full.

    A project's old ``allowed_commands.json`` is carried over once, into rules
    that mean the same; :meth:`take_migration_summary` is the sentence to say.
    """

    def __init__(
        self,
        data_dir: Path,
        project_key: str,
        *,
        policy_rules: tuple[Rule, ...] = (),
    ) -> None:
        folder = Path(data_dir) / "ai" / "projects" / project_key
        self._path = folder / "permission_rules.txt"
        self._legacy = folder / "allowed_commands.json"
        self._policy = tuple(policy_rules)
        self._lock = threading.RLock()
        self._migration = ""

    @property
    def path(self) -> Path:
        return self._path

    # -- the document ---------------------------------------------------------

    def rules(self) -> list[Rule]:
        """The person's rules, in order. A line that is not a rule is skipped."""
        with self._lock:
            self._migrate()
            try:
                text = self._path.read_text(encoding="utf-8")
            except OSError:
                return []
        rules, _problems = permission_rules.parse(text)
        return rules

    def text(self) -> str:
        """The rules document as the person edits it, header and all."""
        with self._lock:
            self._migrate()
            try:
                return self._path.read_text(encoding="utf-8")
            except OSError:
                return permission_rules.format_rules([], RULES_HEADER)

    def set_text(self, text: str) -> list[Rule]:
        """Save an edited document; :class:`RulesError` names every line that is not a rule."""
        rules = permission_rules.parse_strict(text)
        with self._lock:
            self._migrate()
            write_text_atomic(self._path, text if text.endswith("\n") else text + "\n")
        return rules

    def policy_rules(self) -> tuple[Rule, ...]:
        """The organization's rules, which can only tighten the person's."""
        return self._policy

    def _migrate(self) -> None:
        """Carry an old allow list over, once, into rules that mean the same."""
        if self._path.exists():
            return
        raw = read_json(self._legacy, default={})
        if not isinstance(raw, dict):
            return
        items = raw.get("commands", [])
        commands = (
            [" ".join(i.split()) for i in items if isinstance(i, str) and i.strip()]
            if isinstance(items, list)
            else []
        )
        bypass = raw.get("bypass") is True
        if not commands and not bypass:
            return
        rules = [Rule(ACTION_RUN, "*", Effect.ALLOW)] if bypass else []
        rules.extend(Rule(ACTION_RUN, c, Effect.ALLOW) for c in dict.fromkeys(commands))
        write_text_atomic(self._path, permission_rules.format_rules(rules, RULES_HEADER))
        count = len(rules) - (1 if bypass else 0)
        said = "This project's allowed commands are now permission rules: "
        said += "1 command" if count == 1 else f"{count} commands"
        said += " allowed without asking"
        if bypass:
            said += ", and every command runs without asking"
        self._migration = said + ". Nothing else changed."

    def take_migration_summary(self) -> str:
        """The sentence to say after an old allow list was carried over; once."""
        with self._lock:
            self._migrate()
            said, self._migration = self._migration, ""
        return said

    def _save(self, rules: list[Rule]) -> None:
        write_text_atomic(self._path, permission_rules.format_rules(rules, RULES_HEADER))

    # -- the list-shaped view --------------------------------------------------

    @staticmethod
    def _is_entry(rule: Rule) -> bool:
        return rule.action == ACTION_RUN and rule.effect is Effect.ALLOW and rule.resource != "*"

    @staticmethod
    def _is_bypass(rule: Rule) -> bool:
        return rule.action == ACTION_RUN and rule.effect is Effect.ALLOW and rule.resource == "*"

    def entries(self) -> list[str]:
        """The commands allowed without asking, as the Allowed Commands editor lists them."""
        return list(dict.fromkeys(r.resource for r in self.rules() if self._is_entry(r)))

    @property
    def bypass(self) -> bool:
        """Run Commands Without Asking (decision 7): off unless the person turned it on."""
        return any(self._is_bypass(r) for r in self.rules())

    def set_bypass(self, on: bool) -> None:
        with self._lock:
            rules = [r for r in self.rules() if not self._is_bypass(r)]
            if on:
                # First, so every later line -- a deny, an ask -- is still an exception.
                rules.insert(0, Rule(ACTION_RUN, "*", Effect.ALLOW))
            self._save(rules)

    def add(self, command: str) -> str:
        """Always allow *command*: the narrowest rule, the exact text. Returns its line."""
        clean = " ".join(command.split())
        rule = Rule(ACTION_RUN, clean, Effect.ALLOW)
        if not clean:
            return ""
        with self._lock:
            rules = self.rules()
            if not any(self._is_entry(r) and r.resource == clean for r in rules):
                rules.append(rule)
                self._save(rules)
        return permission_rules.format_rule(rule)

    def remove(self, command: str) -> None:
        with self._lock:
            self._save([
                r for r in self.rules() if not (self._is_entry(r) and r.resource == command)
            ])

    def replace(self, commands: list[str]) -> None:
        """Set the allowed commands, leaving every other rule where it is."""
        wanted = list(dict.fromkeys(" ".join(c.split()) for c in commands if c.strip()))
        with self._lock:
            kept = [r for r in self.rules() if not self._is_entry(r)]
            kept.extend(Rule(ACTION_RUN, c, Effect.ALLOW) for c in wanted)
            self._save(kept)

    # -- deciding ----------------------------------------------------------------

    def decide(self, assessment: CommandAssessment) -> str:
        """``"deny"``, ``"bypass"``, ``"allow"`` or ``"ask"`` for one command.

        The whole command and each chained part are evaluated, and the
        strictest answer stands (deny beats ask beats allow); the
        organization's rules can only tighten it.
        """
        text = assessment.command
        rules = self.rules()
        whole = permission_rules.evaluate(rules, ACTION_RUN, text)
        parts = [part.strip() for part in _PARTS.split(text) if part.strip()]
        effects = [whole.effect]
        if len(parts) > 1:
            effects.extend(permission_rules.evaluate(rules, ACTION_RUN, p).effect for p in parts)
        effect = permission_rules.combine(effects)
        for candidate in [text, *parts] if self._policy else []:
            found = permission_rules.evaluate(self._policy, ACTION_RUN, candidate)
            effect = permission_rules.tighten(effect, found.effect if found.rule else None)
        if effect is Effect.DENY:
            return "deny"
        if effect is not Effect.ALLOW or whole.rule is None:
            return "ask"
        if self._is_bypass(whole.rule):
            # A command QUILL cannot read in full is never covered: the
            # never-list could not have refused it, so the person sees it.
            return "ask" if assessment.unreadable else "bypass"
        if not assessment.may_always_allow:
            return "ask"
        # A remembered command approves that command, not whatever is chained after it.
        return "ask" if _CHAINING.search(text) else "allow"

    def allows(self, assessment: CommandAssessment) -> bool:
        """True when a rule the person wrote lets this exact command run unasked."""
        return self.decide(assessment) == "allow"


@dataclass(frozen=True, slots=True)
class CommandResult:
    command: str
    exit_code: int | None
    output_path: Path
    seconds: float
    stopped: bool = False
    could_not_start: str = ""

    def output(self, limit: int = 2_000_000) -> str:
        try:
            data = self.output_path.read_bytes()[-limit:]
        except OSError:
            return ""
        return data.decode("utf-8", errors="replace")


@dataclass
class CommandRunner:
    """Runs approved commands for one project, one at a time, stoppably."""

    root: Path
    output_dir: Path
    #: Seconds before the person is asked whether to keep waiting.
    notice_after: float = 300.0
    #: ``(seconds_so_far) -> keep_waiting``; asked on the runner's thread.
    keep_waiting: Callable[[float], bool] | None = None
    env: dict[str, str] | None = None
    _current: object | None = field(default=None, init=False, repr=False)
    _stop: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _count: int = field(default=0, init=False, repr=False)

    def shell_args(self, command: str) -> str | list[str]:
        """How *command* is handed to the shell, exactly as the person approved it.

        On Windows this is one command line: ``cmd /s /c "..."`` strips the
        outer quotes and runs the rest verbatim, so the quotes inside the
        command survive. An argv list would be re-quoted with backslashes.
        """
        if os.name == "nt":
            comspec = os.environ.get("COMSPEC") or r"C:\Windows\System32\cmd.exe"
            return f'"{comspec}" /d /s /c "{command}"'
        return ["/bin/sh", "-c", command]

    def stop(self) -> None:
        """Stop the running command, tree and all. Safe from any thread."""
        self._stop.set()
        current = self._current
        kill = getattr(current, "kill_tree", None)
        if callable(kill):
            kill()

    def run(self, command: str) -> CommandResult:
        """Run *command* to the end (or Stop). Blocks: call on a worker."""
        from quill.stability.process_tree import start_tree_process

        self._stop.clear()
        self._count += 1
        stamp = time.strftime("%Y%m%d-%H%M%S")
        output_path = Path(self.output_dir) / f"command-{stamp}-{self._count}.txt"
        started = time.monotonic()
        try:
            process = start_tree_process(
                self.shell_args(command),
                cwd=str(self.root),
                env=child_environment(self.env),
                output_path=output_path,
            )
        except (OSError, ValueError) as error:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(str(error), encoding="utf-8")
            return CommandResult(command, None, output_path, 0.0, could_not_start=str(error))
        self._current = process
        next_notice = self.notice_after
        stopped = False
        try:
            while process.poll() is None:
                if self._stop.wait(0.2):
                    process.kill_tree()
                    stopped = True
                    break
                elapsed = time.monotonic() - started
                if self.keep_waiting is not None and elapsed >= next_notice:
                    if not self.keep_waiting(elapsed):
                        process.kill_tree()
                        stopped = True
                        break
                    next_notice += self.notice_after
            code = process.poll()
        finally:
            process.close()
            self._current = None
        return CommandResult(
            command, code, output_path, time.monotonic() - started, stopped=stopped
        )
