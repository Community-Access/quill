"""Approved suggestions become catalogue entries, and bad ones do not.

The pipeline behind Community Picks: `docs/picks-source.json` for bulk
curation plus reviewed revisions labelled `pick:approved`, merged into one document
and validated against the schema before it can be published.

This is the step where public text becomes something Radio will act on, so the
tests are mostly about what it refuses.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts" / "build_community_picks.py"


def _module() -> Any:
    spec = importlib.util.spec_from_file_location("build_community_picks", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _issue(number: int, body: str, closed: str = "2026-08-25T12:00:00Z") -> dict[str, Any]:
    return {
        "number": number,
        "body": body,
        "closed_at": closed,
        "updated_at": closed,
        "last_edited_at": None,
        "timelineItems": {"nodes": [_event("LabeledEvent", "2026-01-01T00:00:00Z")]},
    }


def _event(kind: str, at: str, name: str = "pick:approved") -> dict[str, Any]:
    return {"__typename": kind, "createdAt": at, "label": {"name": name}}


def _titles(document: dict[str, Any]) -> list[str]:
    return [item["title"] for c in document["collections"] for item in c["items"]]


@pytest.mark.parametrize("edited", ["2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"])
def test_rebuild_holds_edits_until_explicit_reapproval(edited: str) -> None:
    module = _module()
    revised = _issue(1, _suggestion_body(title="Revised suggestion"))
    revised["last_edited_at"] = edited
    history = revised["timelineItems"]["nodes"]
    history.append(_event("LabeledEvent", "2026-01-03T00:00:00Z", "other"))
    fresh = _issue(2, _suggestion_body(title="Other suggestion", url="http://example.org/other"))
    titles = _titles(module.build([revised, fresh]))
    assert "Revised suggestion" not in titles
    assert "Other suggestion" in titles
    history.append(_event("UnlabeledEvent", "2026-01-04T00:00:00Z"))
    assert "Revised suggestion" not in _titles(module.build([revised]))
    history.append(_event("LabeledEvent", "2026-01-05T00:00:00Z"))
    assert "Revised suggestion" in _titles(module.build([revised]))


def test_public_description_edits_are_bound_to_the_reviewed_issue_and_text(
    tmp_path, monkeypatch
) -> None:
    builder = _module()
    edits = tmp_path / "edits.json"
    edits.write_text(
        json.dumps({
            "1": {
                "description_sha256": hashlib.sha256(b"Original").hexdigest(),
                "published_description": "Edited",
            }
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(builder, "EDITS", edits)

    def description(number, text, edited=None):
        from quill.core.pick_suggestion import Suggestion, issue_body

        body = issue_body(
            Suggestion(
                type="stream", title="Sample station", url="https://example.org/a", description=text
            )
        )
        issue = _issue(number, body)
        issue["last_edited_at"] = edited
        return next(
            (
                i["description"]
                for c in builder.build([issue])["collections"]
                for i in c["items"]
                if i["title"] == "Sample station"
            ),
            None,
        )

    assert description(1, "Original") == "Edited"
    assert description(2, "Original") == "Original"
    assert description(1, "Different") == "Different"
    assert description(1, "Original", "2026-02-01T00:00:00Z") is None


def test_issue_metadata_changes_do_not_revoke_approval() -> None:
    issue = _issue(1, _suggestion_body(), closed="")
    issue["updated_at"] = "2026-03-01T00:00:00Z"
    issue["last_edited_at"] = "2025-12-31T19:59:59-04:00"
    assert "A Brand New Show" in _titles(_module().build([issue]))


@pytest.mark.parametrize("missing", ["last_edited_at", "timelineItems"])
def test_unverified_legacy_issue_input_cannot_publish(missing: str) -> None:
    issue = _issue(1, _suggestion_body())
    del issue[missing]
    assert "A Brand New Show" not in _titles(_module().build([issue]))


@pytest.mark.parametrize("stamp", ["", "not a timestamp", "2026-01-01T00:00:00"])
def test_invalid_approval_time_is_not_review_evidence(stamp: str) -> None:
    issue = _issue(1, _suggestion_body())
    issue["timelineItems"]["nodes"][0]["createdAt"] = stamp
    assert "A Brand New Show" not in _titles(_module().build([issue]))


def test_an_invalid_edit_stamp_does_not_mean_unedited() -> None:
    issue = _issue(1, _suggestion_body())
    issue["last_edited_at"] = ""
    assert "A Brand New Show" not in _titles(_module().build([issue]))


def test_missing_or_removed_label_history_is_not_an_approval() -> None:
    issue = _issue(1, _suggestion_body())
    module = _module()
    history = issue["timelineItems"]["nodes"]
    history.append(_event("UnlabeledEvent", "2026-01-05T00:00:00Z"))
    assert "A Brand New Show" not in _titles(module.build([issue]))
    history.clear()
    assert "A Brand New Show" not in _titles(module.build([issue]))


def _suggestion_body(**over: Any) -> str:
    from quill.core.pick_suggestion import Suggestion, issue_body

    fields = {
        "type": "podcast",
        "title": "A Brand New Show",
        "url": "https://example.org/feed",
        "description": "Something worth hearing.",
        "language": "en",
    }
    fields.update(over)
    return issue_body(Suggestion(**fields))


# -- the happy path ------------------------------------------------------------


def test_the_source_alone_builds_and_validates() -> None:
    module = _module()
    document = module.build([])
    module.validate(document)

    assert document["format"] == "quillville-picks"
    assert sum(len(c["items"]) for c in document["collections"]) >= 40


def test_an_approved_issue_becomes_a_catalogue_entry() -> None:
    module = _module()

    document = module.build([_issue(1, _suggestion_body())])
    module.validate(document)

    titles = [item["title"] for c in document["collections"] for item in c["items"]]
    assert "A Brand New Show" in titles


def test_a_suggested_collection_is_created_when_it_is_new() -> None:
    module = _module()

    document = module.build([_issue(1, _suggestion_body(collection="Reading Services"))])

    assert "Reading Services" in [c["title"] for c in document["collections"]]


def test_the_added_date_comes_from_the_issue_not_from_now() -> None:
    """So a rebuild does not make every entry look new again, which would
    make "new since you last looked" useless the first time it mattered."""
    module = _module()

    document = module.build([_issue(1, _suggestion_body(), closed="2026-01-02T03:04:05Z")])
    item = next(
        i for c in document["collections"] for i in c["items"] if i["title"] == "A Brand New Show"
    )

    assert item["added"] == "2026-01-02"


# -- what it refuses -----------------------------------------------------------


def test_an_issue_with_no_pick_block_is_skipped() -> None:
    """Somebody labelling a conversation `pick:approved` must not publish it."""
    module = _module()
    before = module.build([])

    after = module.build([_issue(1, "Looks good to me, let's add it!")])

    assert len(after["collections"]) == len(before["collections"])


def test_a_plain_http_address_is_published() -> None:
    """41% of the stations Radio can already play are http-only. Refusing them
    here would make the catalogue useless for small community stations."""
    module = _module()

    document = module.build([_issue(1, _suggestion_body(url="http://example.org/feed"))])

    titles = [item["title"] for c in document["collections"] for item in c["items"]]
    assert "A Brand New Show" in titles


def test_a_scheme_that_is_not_the_web_never_reaches_the_catalogue() -> None:
    """The guard that does matter, at the one place public text becomes
    something the app will fetch."""
    module = _module()

    for bad in ("javascript:alert(1)", "file:///etc/passwd"):
        document = module.build([_issue(1, _suggestion_body(url=bad))])
        titles = [item["title"] for c in document["collections"] for item in c["items"]]
        assert "A Brand New Show" not in titles, bad


def test_a_duplicate_address_is_skipped_rather_than_listed_twice() -> None:
    module = _module()
    body = _suggestion_body()

    document = module.build([_issue(1, body), _issue(2, body)])

    titles = [item["title"] for c in document["collections"] for item in c["items"]]
    assert titles.count("A Brand New Show") == 1


def test_two_shows_with_the_same_name_get_different_ids() -> None:
    """ids are identity -- a clash would make two picks look like one, and
    "already added" would then hide the second forever."""
    module = _module()

    document = module.build([
        _issue(1, _suggestion_body(url="https://example.org/one")),
        _issue(2, _suggestion_body(url="https://example.org/two")),
    ])

    ids = [item["id"] for c in document["collections"] for item in c["items"]]
    assert len(ids) == len(set(ids))


def test_the_built_catalogue_always_validates() -> None:
    """The publish step refuses anything the schema does not accept, so a bad
    suggestion cannot reach an app even if it survived everything else."""
    pytest.importorskip("jsonschema")
    module = _module()

    document = module.build([
        _issue(1, _suggestion_body(title="Podcasts en Español de la ACB", url="https://e.org/es")),
        _issue(2, _suggestion_body(url="https://example.org/two")),
    ])

    module.validate(document)


# -- ids ------------------------------------------------------------------------


def test_ids_are_ascii_even_when_the_title_is_not() -> None:
    """str.isalnum() is true for "n with tilde"; the schema caught this the
    first time the catalogue was generated."""
    module = _module()

    assert module.slug("Podcasts en Español de la ACB") == "podcasts-en-espanol-de-la-acb"
    assert module.slug("ACB Media 1").isascii()


# -- the two outputs -------------------------------------------------------------


def test_the_shipped_and_served_copies_are_written_from_one_document() -> None:
    """They cannot disagree: one build, two writes of the same text."""
    source = _SCRIPT.read_text(encoding="utf-8")

    assert "for target in (SITE, BUNDLED)" in source
    assert "docs" in source and "site" in source


def test_the_workflow_publishes_approved_issues_whether_open_or_closed() -> None:
    """An approved issue left open must still publish, or a pick silently
    depends on somebody remembering to close it."""
    workflow = (_ROOT / ".github" / "workflows" / "picks-build.yml").read_text(encoding="utf-8")

    assert 'labels: ["pick:approved"]' in workflow
    assert "states: [OPEN, CLOSED]" in workflow
    assert "last_edited_at: lastEditedAt" in workflow
    assert "itemTypes: [LABELED_EVENT, UNLABELED_EVENT]" in workflow
    assert "gh api graphql --paginate --slurp" in workflow


def test_pull_request_comparison_uses_the_same_collector_without_publication() -> None:
    import yaml

    workflow = yaml.safe_load((_ROOT / ".github/workflows/picks-build.yml").read_text("utf-8"))
    build = workflow["jobs"]["build"]
    compare = workflow["jobs"]["compare"]
    assert workflow["permissions"] == {"contents": "read", "issues": "read"}
    assert "permissions" not in compare
    assert compare["if"] == "github.event_name == 'pull_request'"
    assert build["if"].startswith("github.event_name != 'pull_request' &&")
    collector = next(s for s in build["steps"] if s.get("name") == "Collect approved suggestions")
    assert collector in compare["steps"]
    assert "git diff --exit-code" in compare["steps"][-1]["run"]
    sign = workflow["jobs"]["sign"]
    assert "SIGNING_KEY" not in str(compare) + str(build)
    assert sign["needs"] == "build"
    assert sign["environment"] == "release-feed-signing"
    assert "github.ref == 'refs/heads/main'" in sign["if"]
    runs = [step.get("run", "") for step in sign["steps"]]
    verify_at = next(i for i, run in enumerate(runs) if "--verify" in run)
    assert "sign_community_picks.py" in runs[verify_at - 1]
    assert verify_at < next(i for i, run in enumerate(runs) if "gh pr create" in run)
    assert "git push" not in str(compare)


def test_the_workflow_validates_and_signs_before_it_publishes() -> None:
    workflow = (_ROOT / ".github" / "workflows" / "picks-build.yml").read_text(encoding="utf-8")

    assert workflow.index("build_community_picks.py") < workflow.index("sign_community_picks.py")
    assert workflow.index("sign_community_picks.py") < workflow.index("git commit")
    assert "jsonschema" in workflow


def test_the_workflow_opens_a_pull_request_rather_than_pushing_to_main() -> None:
    """main requires a PR and github-actions[bot] is not a bypass actor --
    deliberately. Found by running the pipeline end to end: the build was
    correct and only the push was refused."""
    workflow = (_ROOT / ".github" / "workflows" / "picks-build.yml").read_text(encoding="utf-8")

    assert "gh pr create" in workflow
    assert "pull-requests: write" in workflow
    assert "git push --set-upstream origin" in workflow


def test_the_source_file_validates_as_written() -> None:
    """Jeff edits this by hand for bulk work, so a typo here is worth catching
    in the test suite rather than in a workflow run."""
    pytest.importorskip("jsonschema")
    module = _module()
    source = json.loads((_ROOT / "docs" / "picks-source.json").read_text(encoding="utf-8"))

    module.validate({
        "format": "quillville-picks",
        "version": 1,
        "collections": source["collections"],
    })


# --------------------------------------------------------------------------- #
# A rebuild with nothing new keeps the published timestamp (#1659)
# --------------------------------------------------------------------------- #


def test_an_unchanged_catalogue_keeps_its_published_stamp(tmp_path: Path) -> None:
    builder = _module()
    published = builder.build([])
    published["updated"] = "2026-01-01T00:00:00Z"
    previous = tmp_path / "picks.json"
    previous.write_text(json.dumps(published), encoding="utf-8")

    rebuilt = builder.keep_unchanged_timestamp(builder.build([]), previous)

    assert rebuilt["updated"] == "2026-01-01T00:00:00Z"
    assert json.dumps(rebuilt) == json.dumps(published)  # byte-identical: no PR


def test_a_changed_catalogue_gets_a_new_stamp(tmp_path: Path) -> None:
    builder = _module()
    published = builder.build([])
    published["updated"] = "2026-01-01T00:00:00Z"
    published["description"] = "An older description."
    previous = tmp_path / "picks.json"
    previous.write_text(json.dumps(published), encoding="utf-8")

    rebuilt = builder.keep_unchanged_timestamp(builder.build([]), previous)

    assert rebuilt["updated"] != "2026-01-01T00:00:00Z"


def test_no_published_catalogue_means_a_fresh_stamp(tmp_path: Path) -> None:
    builder = _module()
    document = builder.build([])
    assert builder.keep_unchanged_timestamp(document, tmp_path / "missing.json") is document


def _page(issues: list[dict[str, Any]], more: bool) -> dict[str, Any]:
    connection = {"nodes": issues, "pageInfo": {"hasNextPage": more}}
    return {"data": {"repository": {"issues": connection}}}


def test_cli_collects_only_reviewed_revisions_across_pages(tmp_path, monkeypatch):
    import sys

    builder = _module()
    old = _issue(1, _suggestion_body(title="Updated podcast"))
    old["last_edited_at"] = "2026-02-01T00:00:00Z"
    other = _issue(2, _suggestion_body(title="Different podcast"))
    path = tmp_path / "approved.json"
    path.write_text(json.dumps([_page([old], True), _page([other], False)]), encoding="utf-8")
    builder.SITE = tmp_path / "site.json"
    builder.BUNDLED = tmp_path / "app.json"
    builder._ROOT = tmp_path
    monkeypatch.setattr(sys, "argv", ["builder", "--issues-json", str(path)])
    assert builder.main() == 0
    assert builder.SITE.read_bytes() == builder.BUNDLED.read_bytes()
    titles = _titles(json.loads(builder.SITE.read_text(encoding="utf-8")))
    assert "Different podcast" in titles
    assert "Updated podcast" not in titles


@pytest.mark.parametrize("pages", [[], [_page([], True)], [dict(_page([], False), errors=[{}])]])
def test_missing_or_partial_pages_cannot_replace_the_catalogue(tmp_path, pages):
    path = tmp_path / "approved.json"
    path.write_text(json.dumps(pages), encoding="utf-8")
    with pytest.raises(ValueError):
        _module().read_issues(path)


def test_a_title_with_no_latin_letters_gets_a_stable_non_empty_id() -> None:
    """#4704 Row 31: slug() returned "" and the whole build failed validation."""
    module = _module()
    body = _suggestion_body(title="日本のラジオ", url="https://example.jp/feed")
    first = module.build([_issue(7, body)])
    module.validate(first)
    again = module.build([_issue(7, body)])
    ids = [i["id"] for c in first["collections"] for i in c["items"] if i["title"].startswith("日")]
    assert ids and ids[0].startswith("pick-")
    assert ids == [
        i["id"] for c in again["collections"] for i in c["items"] if i["title"].startswith("日")
    ]


def test_backticks_in_free_text_cannot_close_the_json_block() -> None:
    """Row 26 (#4714): a description quoting code must not truncate the block."""
    from quill.core.pick_suggestion import Suggestion, issue_body, parse_issue_body

    tick3 = "`" * 3
    suggestion = Suggestion(
        type="stream",
        title="Code Radio",
        url="https://stream.example.org/code",
        description=f"Plays {tick3}json pick{tick3} jokes and {tick3} fences",
    )
    payload = parse_issue_body(issue_body(suggestion))
    assert payload is not None
    assert payload["description"] == suggestion.description
    assert payload["stream_url"] == suggestion.url
