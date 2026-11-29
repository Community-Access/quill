"""``check_owners`` and ``summary`` on their own, with the lookups passed in (CO)."""

from __future__ import annotations

from quill.core.github.codeowners_check import check_owners, summary

_TEXT = """\
# comment
*.py @alice @acme/core
docs/ @bob dev@example.com
/src @alice nobody
"""


def _check(text: str = _TEXT, **kw):
    kw.setdefault("user_permission", lambda login: "write")
    kw.setdefault("team_can_push", lambda org, slug: True)
    return check_owners(text, **kw)


def _by_owner(results):
    return {r.owner: r for r in results}


def test_each_owner_is_judged_once_at_the_line_that_first_names_it() -> None:
    results = _check()

    assert [r.owner for r in results] == [
        "@alice",
        "@acme/core",
        "@bob",
        "dev@example.com",
        "nobody",
    ]
    assert _by_owner(results)["@alice"].line == 2


def test_a_user_needs_write_maintain_or_admin() -> None:
    perms = {"alice": "admin", "bob": "read"}
    results = _by_owner(_check("* @alice @bob\n", user_permission=lambda login: perms[login]))

    assert results["@alice"].state == "ok"
    assert results["@bob"].state == "problem"
    assert "read access, not write" in results["@bob"].sentence


def test_an_unknown_account_and_an_unknown_team_are_problems() -> None:
    results = _by_owner(
        _check(
            "* @ghost @acme/gone\n",
            user_permission=lambda login: None,
            team_can_push=lambda org, slug: None,
        )
    )

    assert "no such account" in results["@ghost"].sentence
    assert "no such team in acme" in results["@acme/gone"].sentence
    assert {r.state for r in results.values()} == {"problem"}


def test_a_team_without_push_is_a_problem_with_a_cure() -> None:
    results = _by_owner(_check("* @acme/core\n", team_can_push=lambda o, s: False))

    assert results["@acme/core"].state == "problem"
    assert "Give the team write access" in results["@acme/core"].sentence


def test_an_email_is_unchecked_and_a_bare_word_is_a_problem() -> None:
    results = _by_owner(_check())

    assert results["dev@example.com"].state == "unchecked"
    assert results["nobody"].state == "problem"
    assert "start a person or team with @" in results["nobody"].sentence


def test_a_lookup_that_fails_is_never_a_pass() -> None:
    def boom(login: str) -> str:
        raise TimeoutError("network down")

    result = _check("* @alice\n", user_permission=boom)[0]

    assert result.state == "unchecked"
    assert "network down" in result.sentence


def test_the_team_lookup_receives_the_org_and_slug() -> None:
    seen: list[tuple[str, str]] = []
    _check("* @acme/core\n", team_can_push=lambda o, s: seen.append((o, s)) or True)

    assert seen == [("acme", "core")]


def test_no_owners_checks_nothing() -> None:
    assert _check("# only a comment\n") == []
    assert summary([]) == "There are no owners to check."


def test_the_summary_counts_fixes_and_unchecked() -> None:
    assert summary(_check("* @a @b\n")) == "2 owners checked, all can write."
    assert summary(_check("* @a\n")) == "1 owner checked, all can write."
    mixed = _check("* @a x@y.z nobody\n")
    assert summary(mixed) == "3 owners checked, 1 needs fixing, 1 could not be checked."
