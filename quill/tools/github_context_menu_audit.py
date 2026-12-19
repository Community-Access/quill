"""Check the offline issue-tree action matrix and generate its reference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from quill.core.github.context_menu import Context, NodeKind, resolve
from quill.core.github.context_reasons import REASONS
from quill.core.github.context_rules import RULES
from quill.core.github.item_action_tree_rows import LEVELS, PREFIX
from quill.core.github.item_actions import TREE_ACTIONS
from quill.core.github.write_requirements import requirement_for
from quill.core.workbench.actions import Tier

ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "tests/unit/core/github/fixtures/context_matrix.json"
GUIDE = ROOT / "docs/github/workbench-context-menus.md"


def examples():
    for kind in NodeKind:
        if kind == NodeKind.ISSUE:
            for depth in (0, 1):
                for count in (0, 2):
                    yield (
                        ("Child" if depth else "Top-level")
                        + " issue"
                        + (" with children" if count else ""),
                        Context(kind, depth=depth, children_total=count),
                    )
        else:
            yield (
                kind.name.replace("_", " ").title(),
                Context(kind, state="error" if kind == NodeKind.PLACEHOLDER else "open"),
            )


def artifacts():
    matrix = {}
    words = [
        "# GitHub Workbench issue tree menus",
        "",
        "Use Shift+F10 on a row to open its menu. "
        "Enter runs the first command. A disabled command gives its reason before its help.",
        "",
    ]
    for title, ctx in examples():
        entries = resolve(ctx).rows
        matrix[title] = [entry.action.command_id for entry in entries]
        words.extend(["## " + title, ""])
        for entry in entries:
            row = entry.action
            group = row.group + " > " if row.group else ""
            words.append(f"- **{group}{row.label}**. {row.help}")
        words.append("")
    return {
        MATRIX.with_name("context_reasons.json"): json.dumps(REASONS, indent=2, sort_keys=True)
        + "\n",
        MATRIX: json.dumps(matrix, indent=2) + "\n",
        GUIDE: "\n".join(words),
    }


def problems():
    issues = []
    verbs = set()
    for kind in NodeKind:
        if kind not in TREE_ACTIONS.row_types:
            issues.append(f"No menu for {kind}")
            continue
        for row in TREE_ACTIONS.rows_for(kind):
            cmd = row.command_id
            verb = cmd.removeprefix(PREFIX)
            verbs.add(verb)
            need = requirement_for(cmd)
            if not row.help.strip() or not row.label.strip():
                issues.append(f"Missing label or F1 help for {cmd}")
            if (need and row.tier != LEVELS[need[1]]) or (not need and row.tier != Tier.READ):
                issues.append(f"Missing or inconsistent tier for {cmd}")
            if not RULES.get(verb):
                issues.append(f"No rule for {cmd}")
    for verb in RULES.keys() - verbs:
        issues.append(f"Unused rule for {verb}")
    import ast
    import inspect

    from quill.core.github import context_menu, context_rules

    used = set()
    for module in (context_rules, context_menu):
        tree = ast.parse(inspect.getsource(module))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Subscript)
                and isinstance(node.value, ast.Name)
                and node.value.id == "REASONS"
                and isinstance(node.slice, ast.Constant)
            ):
                used.add(node.slice.value)
            if module is context_rules and isinstance(node, ast.Return):
                result = node.value
                values = (
                    (result.body, result.orelse) if isinstance(result, ast.IfExp) else (result,)
                )
                used.update(
                    c.value
                    for c in values
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value
                )
    for key in used ^ REASONS.keys():
        issues.append(f"Missing or unused reason {key}")
    for key, text in REASONS.items():
        if not text.endswith(".") or len(text.split()) > 28 or "viewerCan" in text:
            issues.append(f"Check the wording of {key}")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    errors = problems()
    for path, text in artifacts().items():
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        elif not path.is_file() or path.read_text(encoding="utf-8") != text:
            errors.append(
                f"Regenerate {path.name} with "
                "python -m quill.tools.github_context_menu_audit --write"
            )
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
