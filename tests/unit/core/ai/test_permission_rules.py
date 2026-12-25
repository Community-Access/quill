"""Permission rules as one readable document (#2616).

One parser and one evaluator: last match wins, deny beats ask beats allow
across several resources, admin policy only tightens, and the floor on
``run_quill_command`` is code no document can loosen. The old allow list is
carried over once into rules that mean the same.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from quill.core.ai import permission_rules as rules_mod
from quill.core.ai.admin_policy import AdminPolicy
from quill.core.ai.agent import SAFE_TOOL_IDS
from quill.core.ai.command_runner import RULES_HEADER, AllowList, assess_command
from quill.core.ai.permission_rules import (
    ACTION_CATEGORY,
    ACTION_RUN,
    ACTION_TOOL,
    Effect,
    Rule,
    RulesError,
    combine,
    evaluate,
    parse,
    parse_strict,
    rule_sentence,
    tighten,
)
from quill.core.ai.permissions import (
    Decision,
    PermissionBroker,
    PermissionCategory,
    PermissionRequest,
    RiskLevel,
    SafetyProfile,
    profile_document,
    profile_rules,
)

# -- the parser ------------------------------------------------------------------


def test_a_document_is_action_resource_effect_with_comments() -> None:
    text = """
    # what this project may run
    run       pytest -q tests   allow
    RUN       rm *              Deny

    tool      doc.run_command   ask
    category  web               deny
    """
    rules, problems = parse(text)
    assert problems == []
    assert [(r.action, r.resource, r.effect) for r in rules] == [
        (ACTION_RUN, "pytest -q tests", Effect.ALLOW),
        (ACTION_RUN, "rm *", Effect.DENY),
        (ACTION_TOOL, "doc.run_command", Effect.ASK),
        (ACTION_CATEGORY, "web", Effect.DENY),
    ]
    assert rules[0].line == 3  # each rule remembers its line, for the person


def test_every_bad_line_is_named_with_its_number_and_a_way_out() -> None:
    text = (
        "run pytest allow\nrun pytest\nlaunch rockets allow\nrun ls maybe\ntool doc.insert allow\n"
    )
    rules, problems = parse(text)
    assert len(rules) == 1
    assert [p.line for p in problems] == [2, 3, 4, 5]
    assert "needs an action, a resource and an effect" in problems[0].reason
    assert "Use run, tool or category" in problems[1].reason
    assert "allow, ask or deny" in problems[2].reason
    assert "A tool rule can be ask or deny" in problems[3].sentence.replace("a tool", "A tool")
    with pytest.raises(RulesError) as caught:
        parse_strict(text)
    assert caught.value.code == "QUILL-AI-RULES-INVALID"
    assert "Line 2:" in str(caught.value) and "Line 5:" in str(caught.value)


def test_a_document_round_trips_through_its_text() -> None:
    rules = [Rule(ACTION_RUN, "pytest", Effect.ALLOW), Rule(ACTION_RUN, "rm *", Effect.DENY)]
    text = rules_mod.format_rules(rules, RULES_HEADER)
    assert text.startswith("# Permission rules for this project")
    again = parse_strict(text)
    assert [(r.action, r.resource, r.effect) for r in again] == [
        (r.action, r.resource, r.effect) for r in rules
    ]


def test_each_rule_reads_as_a_sentence() -> None:
    assert rule_sentence(Rule(ACTION_RUN, "pytest", Effect.ALLOW)) == (
        "Command pytest: allowed without asking."
    )
    assert rule_sentence(Rule(ACTION_RUN, "*", Effect.ALLOW)) == (
        "Every command: allowed without asking."
    )
    assert rule_sentence(Rule(ACTION_TOOL, "doc.insert", Effect.DENY)) == (
        "Tool doc.insert: never allowed."
    )
    assert rule_sentence(Rule(ACTION_CATEGORY, "read_document", Effect.ASK)) == (
        "Category read document: asks first."
    )


# -- the evaluator ----------------------------------------------------------------


def test_the_last_matching_rule_wins() -> None:
    rules = parse_strict("run pytest allow\nrun pytest --pdb ask\nrun pytest --pdb -x deny\n")
    assert evaluate(rules, ACTION_RUN, "pytest -q").effect is Effect.ALLOW
    assert evaluate(rules, ACTION_RUN, "pytest --pdb").effect is Effect.ASK
    assert evaluate(rules, ACTION_RUN, "pytest --pdb -x tests").effect is Effect.DENY
    flipped = parse_strict("run pytest --pdb ask\nrun pytest allow\n")
    assert evaluate(flipped, ACTION_RUN, "pytest --pdb").effect is Effect.ALLOW


def test_silence_asks_and_a_command_is_not_its_lookalike() -> None:
    rules = parse_strict("run pytest allow\n")
    assert evaluate(rules, ACTION_RUN, "pytestx").effect is Effect.ASK
    assert evaluate(rules, ACTION_RUN, "pytestx").rule is None
    assert evaluate(rules, ACTION_TOOL, "pytest").effect is Effect.ASK  # another action
    assert evaluate([], ACTION_RUN, "anything").effect is Effect.ASK


def test_a_star_matches_any_run_of_characters() -> None:
    rules = parse_strict("run git * --force* deny\ncategory read_* allow\n")
    assert evaluate(rules, ACTION_RUN, "git push --force-with-lease").effect is Effect.DENY
    assert evaluate(rules, ACTION_RUN, "git status").effect is Effect.ASK
    assert evaluate(rules, ACTION_CATEGORY, "READ_DOCUMENT").effect is Effect.ALLOW


def test_deny_beats_ask_beats_allow_across_resources() -> None:
    assert combine([Effect.ALLOW, Effect.ASK]) is Effect.ASK
    assert combine([Effect.ASK, Effect.DENY, Effect.ALLOW]) is Effect.DENY
    assert combine([Effect.ALLOW, Effect.ALLOW]) is Effect.ALLOW
    assert combine([]) is Effect.ASK  # nothing named is never allowed


def test_property_deny_always_wins_however_the_rest_is_arranged() -> None:
    """Whatever else is in play, one denied resource denies the operation."""
    rng = random.Random(2616)
    effects = list(Effect)
    for _ in range(500):
        others = [rng.choice(effects) for _ in range(rng.randrange(0, 6))]
        where = rng.randrange(0, len(others) + 1)
        mixed = [*others[:where], Effect.DENY, *others[where:]]
        assert combine(mixed) is Effect.DENY
        # and no policy answer, or absence of one, can loosen a deny
        assert tighten(Effect.DENY, rng.choice([None, *effects])) is Effect.DENY
        # and a policy deny wins over anything the person wrote
        assert tighten(rng.choice(effects), Effect.DENY) is Effect.DENY


def test_property_policy_only_ever_tightens() -> None:
    order = {Effect.ALLOW: 0, Effect.ASK: 1, Effect.DENY: 2}
    for person in Effect:
        assert tighten(person, None) is person
        for policy in Effect:
            assert order[tighten(person, policy)] >= order[person]
            assert order[tighten(person, policy)] >= order[policy]


# -- the project's rules: the old allow list, carried over -----------------------------


def _legacy(tmp_path: Path, commands: list[str], bypass: bool = False) -> AllowList:
    folder = tmp_path / "ai" / "projects" / "key"
    folder.mkdir(parents=True)
    (folder / "allowed_commands.json").write_text(
        json.dumps({"version": 1, "commands": commands, "bypass": bypass}), encoding="utf-8"
    )
    return AllowList(tmp_path, "key")


def test_an_old_allow_list_becomes_rules_that_mean_the_same_and_says_so_once(
    tmp_path: Path,
) -> None:
    allow = _legacy(tmp_path, ["pytest", "ruff check ."])
    assert allow.take_migration_summary() == (
        "This project's allowed commands are now permission rules: 2 commands "
        "allowed without asking. Nothing else changed."
    )
    assert allow.take_migration_summary() == ""  # said once
    assert allow.entries() == ["pytest", "ruff check ."]
    assert not allow.bypass
    assert allow.allows(assess_command("pytest -q tests", tmp_path))
    assert "run  pytest  allow" in allow.path.read_text(encoding="utf-8")
    assert AllowList(tmp_path, "key").take_migration_summary() == ""  # never again


def test_a_migrated_bypass_is_the_first_rule_and_is_named(tmp_path: Path) -> None:
    allow = _legacy(tmp_path, ["pytest"], bypass=True)
    said = allow.take_migration_summary()
    assert "1 command allowed without asking, and every command runs without asking" in said
    assert allow.bypass
    assert [r.resource for r in allow.rules()] == ["*", "pytest"]


def test_nothing_to_migrate_says_nothing(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    assert allow.take_migration_summary() == ""
    assert allow.rules() == [] and allow.entries() == [] and not allow.bypass
    assert allow.text().startswith("# Permission rules for this project")


def test_the_rules_live_in_app_data_never_in_the_project(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    (project / "permission_rules.txt").write_text("run * allow\n", encoding="utf-8")
    allow = AllowList(tmp_path / "data", "key")
    assert project not in allow.path.parents
    assert allow.decide(assess_command("python evil.py", project)) == "ask"


def test_a_deny_rule_refuses_and_a_later_line_is_an_exception(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run pytest allow\nrun pytest --pdb ask\nrun docker * deny\n")
    assert allow.decide(assess_command("pytest -q", tmp_path)) == "allow"
    assert allow.decide(assess_command("pytest --pdb", tmp_path)) == "ask"
    assert allow.decide(assess_command("docker system prune", tmp_path)) == "deny"
    assert allow.decide(assess_command("make", tmp_path)) == "ask"


def test_a_compound_command_is_as_strict_as_its_strictest_part(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run * allow\nrun docker * deny\n")
    assert allow.decide(assess_command("pytest -q", tmp_path)) == "bypass"
    assert allow.decide(assess_command("pytest -q && docker system prune", tmp_path)) == "deny"


def test_run_everything_goes_first_so_later_lines_still_apply(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run make ask\nrun docker * deny\n")
    allow.set_bypass(True)
    assert [r.resource for r in allow.rules()][0] == "*"
    assert allow.decide(assess_command("pytest", tmp_path)) == "bypass"
    assert allow.decide(assess_command("make", tmp_path)) == "ask"
    assert allow.decide(assess_command("docker ps", tmp_path)) == "deny"
    # a command QUILL cannot read in full is shown even then
    assert allow.decide(assess_command("echo %SECRET%", tmp_path)) == "ask"
    allow.set_bypass(False)
    assert not allow.bypass and allow.decide(assess_command("pytest", tmp_path)) == "ask"


def test_always_allow_writes_the_narrowest_rule_and_names_it(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    assert allow.add("pytest  -q   tests") == "run  pytest -q tests  allow"
    assert allow.entries() == ["pytest -q tests"]
    assert allow.decide(assess_command("pytest -q tests", tmp_path)) == "allow"
    assert allow.decide(assess_command("pytest", tmp_path)) == "ask"  # nothing wider


def test_an_allow_rule_never_covers_a_warned_or_chained_command(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run pip install allow\nrun pytest allow\n")
    assert allow.decide(assess_command("pip install requests", tmp_path)) == "ask"
    assert allow.decide(assess_command("pytest -q & del x", tmp_path)) == "ask"


def test_a_document_with_a_bad_line_is_not_saved(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run pytest allow\n")
    with pytest.raises(RulesError):
        allow.set_text("run pytest allow\nrun everything\n")
    assert allow.entries() == ["pytest"]  # the saved document is untouched


def test_editing_the_list_keeps_the_other_rules(tmp_path: Path) -> None:
    allow = AllowList(tmp_path, "key")
    allow.set_text("run docker * deny\nrun pytest allow\ntool doc.insert ask\n")
    allow.add("ruff check .")
    allow.remove("pytest")
    kept = [(r.action, r.resource, r.effect) for r in allow.rules()]
    assert kept == [
        (ACTION_RUN, "docker *", Effect.DENY),
        (ACTION_TOOL, "doc.insert", Effect.ASK),
        (ACTION_RUN, "ruff check .", Effect.ALLOW),
    ]


# -- admin policy: only tighter ----------------------------------------------------------


def test_admin_policy_rules_only_tighten_the_persons(tmp_path: Path) -> None:
    policy = AdminPolicy.from_dict({
        "permissionRules": ["run npm * deny", "run pytest ask", "run make allow", "nonsense"]
    })
    assert [r.resource for r in policy.permission_rules] == ["npm *", "pytest", "make"]
    allow = AllowList(tmp_path, "key", policy_rules=policy.permission_rules)
    allow.set_text("run * allow\nrun pytest allow\n")
    assert allow.decide(assess_command("npm test", tmp_path)) == "deny"
    assert allow.decide(assess_command("pytest -q", tmp_path)) == "ask"
    assert allow.decide(assess_command("ruff check .", tmp_path)) == "bypass"
    allow.set_text("run make ask\n")  # the policy's allow cannot loosen the person's ask
    assert allow.decide(assess_command("make", tmp_path)) == "ask"


# -- the broker's profiles are rule documents, and the floor is not a rule ------------------

_EXPECTED_ASK = {
    SafetyProfile.CAREFUL: {"read_selection": Decision.ALLOW, "terminal": Decision.DENY},
    SafetyProfile.BALANCED: {"read_selection": Decision.ALLOW},
    SafetyProfile.POWER_USER: {
        "read_selection": Decision.ALLOW,
        "read_document": Decision.ALLOW,
        "modify_selection": Decision.ALLOW,
        "web": Decision.ALLOW,
        "memory": Decision.ALLOW,
        "run_command": Decision.ALLOW,
    },
}
_PREVIEWED = {"modify_selection", "modify_document"}
_OFF_EVERYWHERE = {"read_library"}


@pytest.mark.parametrize("profile", list(SafetyProfile))
def test_each_profile_is_a_rule_document_that_decides_as_before(profile: SafetyProfile) -> None:
    assert parse(profile_document(profile))[1] == []  # readable, and every line a rule
    assert all(r.action == ACTION_CATEGORY for r in profile_rules(profile))
    broker = PermissionBroker(profile)
    safe = sorted(SAFE_TOOL_IDS)[0]
    for category in PermissionCategory:
        result = broker.resolve(PermissionRequest(category, "agent", RiskLevel.LOW, safe))
        name = category.value
        if profile is SafetyProfile.LOCKED_DOWN or name in _OFF_EVERYWHERE:
            expected = Decision.DENY
        elif name in _EXPECTED_ASK[profile]:
            expected = _EXPECTED_ASK[profile][name]
        elif name in _PREVIEWED:
            expected = Decision.PREVIEW_REQUIRED
        else:
            expected = Decision.ASK
        assert result.decision is expected, (profile, name)


def test_the_floor_is_not_loosenable_by_any_rule_or_override() -> None:
    assert "nothing.safe" not in SAFE_TOOL_IDS
    for profile in SafetyProfile:
        broker = PermissionBroker(
            profile, overrides={PermissionCategory.RUN_COMMAND: Decision.ALLOW}
        )
        result = broker.resolve(
            PermissionRequest(
                PermissionCategory.RUN_COMMAND, "agent", RiskLevel.LOW, "nothing.safe"
            )
        )
        assert result.decision is Decision.DENY
        assert "no profile can permit it" in result.reason


# -- tool rules at the approval gate -----------------------------------------------------


class _Asker:
    def __init__(self, choice) -> None:
        self.choice = choice
        self.asked: list[str] = []

    def ask(self, tool, summary: str):
        self.asked.append(summary)
        return self.choice


def _tool(name: str = "doc.apply_patch", category=PermissionCategory.MODIFY_DOCUMENT):
    from quill.core.ai.family_tools import FamilyTool

    return FamilyTool(name=name, description="", handler=lambda _a: "", category=category)


def test_a_tool_deny_rule_is_never_asked_about() -> None:
    from quill.core.ai.approvals import ApprovalChoice, ApprovalGate

    asker = _Asker(ApprovalChoice.ONCE)
    gate = ApprovalGate(asker)
    gate.rules = lambda: parse_strict("tool doc.apply_patch deny\n")
    assert gate.check(_tool(), "Change the document.") is False
    assert gate.authorize_ahead(_tool(), "Change the document.") is False
    assert asker.asked == []
    assert gate.check(_tool("doc.insert"), "Insert text.") is True  # another tool: asked
    assert asker.asked == ["Insert text."]


def test_a_tool_ask_rule_asks_every_time_even_after_allow_for_this_task() -> None:
    from quill.core.ai.approvals import ApprovalChoice, ApprovalGate

    asker = _Asker(ApprovalChoice.TASK)
    gate = ApprovalGate(asker)
    read = _tool("doc.read_document", PermissionCategory.READ_DOCUMENT)
    assert gate.check(read, "Read.") is True and asker.asked == []  # reads are not asked
    gate.rules = lambda: parse_strict("tool doc.read_document ask\ntool doc.apply_patch ask\n")
    assert gate.check(read, "Read.") is True and asker.asked == ["Read."]
    gate.check(_tool(), "Change.")
    gate.check(_tool(), "Change again.")
    assert asker.asked == ["Read.", "Change.", "Change again."]


def test_the_organizations_tool_rule_tightens_and_never_loosens() -> None:
    from quill.core.ai.approvals import ApprovalChoice, ApprovalGate

    asker = _Asker(ApprovalChoice.ONCE)
    gate = ApprovalGate(asker)
    gate.policy_rules = parse_strict("tool doc.apply_patch deny\n")
    assert gate.check(_tool(), "Change.") is False and asker.asked == []
    gate.policy_rules = ()
    gate.rules = lambda: parse_strict("tool doc.apply_patch deny\n")
    gate.policy_rules = parse_strict("tool doc.apply_patch ask\n")
    assert gate.check(_tool(), "Change.") is False  # the person's deny stands
