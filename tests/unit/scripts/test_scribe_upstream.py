"""Offline checks of the weekly Scribe client check (scripts/scribe_upstream.py).

The canned answers are trimmed copies of what GitHub, PyPI and crates.io
returned for PneumaSolutions/scribe-api-client and ``scribe-client`` on
2026-12-23, when 0.6.0 was the newest release. No test touches the network.
"""

from __future__ import annotations

import io
import json
import re
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from quill.core import scribe
from scripts import scribe_upstream as up

REVIEWED_SHA = "576db82c5785f5989127a692bfa1af2bfadd86fa"
WORKFLOW = Path(__file__).resolve().parents[3] / ".github/workflows/scribe-upstream.yml"


def tags(*names):
    return [{"name": n, "commit": {"sha": f"{i:040x}"}} for i, n in enumerate(names, 1)]


def commit(sha, message, date="2026-12-30T10:00:00Z"):
    return {
        "sha": sha,
        "html_url": f"https://github.com/{up.REPO}/commit/{sha}",
        "commit": {"message": message, "committer": {"date": date}},
    }


def comparison(*commits, files=()):
    return {
        "status": "ahead" if commits else "identical",
        "ahead_by": len(commits),
        "html_url": f"https://github.com/{up.REPO}/compare/{REVIEWED_SHA}...main",
        "commits": list(commits),
        "files": [{"filename": f} for f in files],
    }


RELEASE_070 = commit(
    "a" * 40,
    "Release 0.7.0\n\nAdds the spoken math setting. Breaking for Swift\ncallers.\n\n"
    "Addresses Ops Hub ticket #13000.\n\nCo-Authored-By: Someone <someone@example.com>\n",
)


def answers(tag="v0.6.0", pypi="0.6.0", crate="0.6.0", history=None):
    return {
        up.TAGS: tags("v0.5.0", tag, "v0.4.1", "nightly", "v0.8.0-rc.1"),
        up.PYPI: {"info": {"version": pypi}},
        up.CRATES: {"crate": {"max_stable_version": crate, "newest_version": "0.8.0-rc.1"}},
        up.COMPARE.format(base=REVIEWED_SHA): history or comparison(),
    }


def reader(data, **broken):
    """A fetch over *data*; a URL named in *broken* raises its exception."""

    def read(url):
        if url in broken:
            raise broken[url]
        return data[url]

    return read


def http_error(code, why):
    return HTTPError("https://example.invalid", code, why, Message(), None)


def check(read):
    return up.check(read, reviewed="0.6.0", implemented="0.4.1", base=REVIEWED_SHA)


def run(read, monkeypatch, tmp_path):
    monkeypatch.setattr(scribe, "UPSTREAM_REVIEWED", "0.6.0")
    monkeypatch.setattr(scribe, "UPSTREAM_IMPLEMENTED", "0.4.1")
    monkeypatch.setattr(scribe, "UPSTREAM_REVIEWED_COMMIT", REVIEWED_SHA)
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    out, log = io.StringIO(), io.StringIO()
    code = up.main(read, out, log, argv=[])
    return code, json.loads(out.getvalue()), summary.read_text(encoding="utf-8")


# ------------------------------------------------------------ the constants


def test_the_constants_name_a_reviewed_release_and_an_older_or_equal_implemented_one():
    assert scribe.UPSTREAM_CLIENT_VERSION == scribe.UPSTREAM_REVIEWED
    reviewed = up.version(scribe.UPSTREAM_REVIEWED)
    implemented = up.version(scribe.UPSTREAM_IMPLEMENTED)
    assert reviewed and implemented and implemented <= reviewed
    assert re.fullmatch(r"[0-9a-f]{40}", scribe.UPSTREAM_REVIEWED_COMMIT)


# ------------------------------------------------------------ each reader


def test_the_newest_release_tag_wins_and_pre_releases_and_other_names_are_ignored():
    found = up.read_tags(tags("v0.5.0", "v0.10.0", "v0.9.1", "nightly", "v1.0.0-rc.1"))
    assert found["version"] == "0.10.0"
    assert found["tag"] == "v0.10.0"
    assert found["all"] == ["0.5.0", "0.9.1", "0.10.0"]
    with pytest.raises(up.Unreadable, match="no tag looks like a version"):
        up.read_tags(tags("nightly"))
    with pytest.raises(up.Unreadable, match="not a list"):
        up.read_tags({"message": "Not Found"})


def test_pypi_and_crates_read_their_release_version():
    assert up.read_pypi({"info": {"version": "0.6.0"}}) == {"version": "0.6.0"}
    assert up.read_crates({"crate": {"max_stable_version": "0.6.0"}}) == {"version": "0.6.0"}
    with pytest.raises(up.Unreadable, match="info.version"):
        up.read_pypi({"info": {}})
    with pytest.raises(up.Unreadable, match="max_stable_version"):
        up.read_crates({"crate": {"newest_version": "0.7.0-beta"}})


def test_commits_carry_release_notes_without_trailers_and_files_are_sorted_by_area():
    history = up.read_commits(
        comparison(
            commit("b" * 40, "Read the spoken math setting (#4)"),
            RELEASE_070,
            files=(
                "crates/scribe-client/src/model.rs",
                "crates/scribe-client/src/client.rs",
                "crates/scribe-client-py/src/model.rs",
                "crates/scribe-client/README.md",
                "crates/scribe-client-ffi/src/model.rs",
                "Cargo.lock",
            ),
        )
    )
    first, release = history["commits"]
    assert first["release"] is None and first["notes"] == ""
    assert release["release"] == "0.7.0"
    assert release["short"] == "aaaaaaa" and release["date"] == "2026-12-30"
    assert release["notes"] == (
        "Adds the spoken math setting. Breaking for Swift callers.\n\n"
        "Addresses Ops Hub ticket #13000."
    )
    assert history["files"] == {
        "formats and settings": ["crates/scribe-client/src/model.rs"],
        "endpoints": ["crates/scribe-client/src/client.rs"],
        "Python binding": ["crates/scribe-client-py/src/model.rs"],
        "documentation": ["crates/scribe-client/README.md"],
    }
    assert history["other_files"] == 2
    with pytest.raises(up.Unreadable, match="no commit list"):
        up.read_commits({"message": "Not Found"})


# ------------------------------------------------------------ comparing


def test_everything_at_the_reviewed_version_is_clean_and_still_says_what_is_unbuilt(
    monkeypatch, tmp_path
):
    code, report, summary = run(reader(answers()), monkeypatch, tmp_path)
    assert code == 0
    assert report["clean"] is True
    assert report["changes"] == [] and report["unchecked"] == []
    assert report["checked"] == 4
    assert report["versions"] == {"tag": "0.6.0", "pypi": "0.6.0", "crates": "0.6.0"}
    assert report["newer"] == {"tag": False, "pypi": False, "crates": False}
    assert report["pending_implementation"] is True
    assert any(n.startswith("Reviewed but not yet implemented") for n in report["notes"])
    assert "Every source is at the reviewed version, 0.6.0." in summary


def test_a_new_release_is_a_change_with_its_notes_links_and_what_to_review():
    history = comparison(
        commit("b" * 40, "Read the spoken math setting (#4), thanks @someone"),
        RELEASE_070,
        files=("crates/scribe-client/src/model.rs", "crates/scribe-client/src/client.rs"),
    )
    data = answers(tag="v0.7.0", pypi="0.7.0", crate="0.6.0", history=history)
    report = check(reader(data))
    assert report["clean"] is False
    assert report["latest"] == "0.7.0"
    assert report["newer"] == {"tag": True, "pypi": True, "crates": False}
    assert report["changes"] == [
        "The newest tag on GitHub is 0.7.0, newer than the reviewed 0.6.0.",
        "The PyPI package is 0.7.0, newer than the reviewed 0.6.0.",
    ]
    body = up.issue_body(report)
    assert "## What is new" in body
    assert "### Release 0.7.0 (2026-12-30, [`aaaaaaa`](" in body
    # The notes are fenced, so Pneuma's "#13000" is not QUILL's issue 13000.
    assert "```text\nAdds the spoken math setting." in body
    assert "Co-Authored-By" not in body
    # A commit title's "#4" points at Pneuma's repository; "@someone" notifies nobody.
    assert f"setting ({up.REPO}#4), thanks `@someone`" in body
    assert "**Release 0.7.0**" in body
    assert "- **Formats and settings** (`crates/scribe-client/src/model.rs`)" in body
    assert "`quill/core/scribe/client.py`" in body
    assert "docs/design/scribe-api-coverage.md" in body
    assert "raise `UPSTREAM_CLIENT_VERSION`" in body
    assert report["compare_url"] in body
    assert "Reviewed but not yet implemented" in body


def test_a_release_commit_with_no_tag_or_package_yet_is_still_a_change():
    data = answers(history=comparison(RELEASE_070, files=("crates/scribe-client/src/model.rs",)))
    report = check(reader(data))
    assert report["changes"] == [
        'Commit aaaaaaa says "Release 0.7.0", but no tag or package has that version yet.'
    ]
    assert report["latest"] == "0.7.0"


def test_an_older_release_commit_that_has_a_tag_is_not_a_change():
    data = answers(tag="v0.7.0", pypi="0.7.0", crate="0.7.0")
    data[up.TAGS] = tags("v0.6.1", "v0.7.0")
    data[up.COMPARE.format(base=REVIEWED_SHA)] = comparison(
        commit("c" * 40, "Release 0.6.1\n\nA fix."), RELEASE_070
    )
    report = check(reader(data))
    assert len(report["changes"]) == 3
    assert not any("no tag or package" in c for c in report["changes"])


def test_unreleased_commits_on_main_are_a_note_not_a_change():
    history = comparison(
        commit("d" * 40, "Start on spoken math"), files=("crates/scribe-client/src/model.rs",)
    )
    report = check(reader(answers(history=history)))
    assert report["clean"] is True
    assert report["unreleased"] == 1
    assert any("not published yet" in n and "formats and settings" in n for n in report["notes"])


def test_a_source_that_is_down_is_unchecked_and_the_others_still_compare(monkeypatch, tmp_path):
    data = answers(tag="v0.7.0")
    read = reader(data, **{up.CRATES: http_error(503, "Service Unavailable")})
    code, report, summary = run(read, monkeypatch, tmp_path)
    assert code == 1
    assert report["unchecked"] == [
        "the crates.io package could not be read: HTTP 503 Service Unavailable."
    ]
    assert report["checked"] == 3 and "crates" not in report["versions"]
    assert report["changes"] == [
        "The newest tag on GitHub is 0.7.0, newer than the reviewed 0.6.0."
    ]
    assert report["clean"] is False
    assert "## Not read this week" in report["body"]
    assert "### Could not read" in summary


def test_nothing_readable_fails_and_writes_no_change(monkeypatch, tmp_path):
    down = TimeoutError()
    read = reader({}, **{url: down for url in answers()})
    code, report, summary = run(read, monkeypatch, tmp_path)
    assert code == 1
    assert report["checked"] == 0 and report["changes"] == []
    assert len(report["unchecked"]) == 4
    assert all("no answer within 25 seconds" in x for x in report["unchecked"])
    assert "No source could be read" in summary


# ------------------------------------------------------------ fetching


class Response:
    def __init__(self, body, kind):
        self.body = body
        self.headers = {"Content-Type": kind}

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener(seen, body=b'{"ok": true}', kind="application/json"):
    class Opener:
        def open(self, request, timeout):
            seen.append((request, timeout))
            return Response(body, kind)

    return lambda *handlers: Opener()


def test_fetch_names_a_generic_client_and_sends_the_token_to_github_only(monkeypatch):
    seen = []
    monkeypatch.setattr(up, "build_opener", opener(seen))
    monkeypatch.setenv("GITHUB_TOKEN", "t0ken")
    assert up.fetch(up.TAGS) == {"ok": True}
    assert up.fetch(up.CRATES) == {"ok": True}
    github, crates = ({k.lower(): v for k, v in r.header_items()} for r, _ in seen)
    assert github["authorization"] == "Bearer t0ken"
    assert github["accept"] == "application/vnd.github+json"
    assert "authorization" not in crates
    assert crates["user-agent"] == up.USER_AGENT
    assert "@" not in up.USER_AGENT
    assert all(timeout == up.TIMEOUT for _, timeout in seen)


def test_fetch_refuses_other_sites_and_answers_that_are_not_json(monkeypatch):
    monkeypatch.setattr(up, "build_opener", opener([], b"<html></html>", "text/html"))
    with pytest.raises(up.Unreadable, match="served text/html, not JSON"):
        up.fetch(up.PYPI)
    with pytest.raises(ValueError, match="unknown source"):
        up.fetch("https://example.com/scribe.json")
    with pytest.raises(ValueError, match="unknown source"):
        up.fetch("http://pypi.org/pypi/scribe-client/json")


def test_redirect_to_another_site_is_refused_and_named():
    request = Request(up.PYPI)
    with pytest.raises(up.Unreadable, match=r"another site \(example\.com\)"):
        up.SameSite().redirect_request(request, None, 302, "Found", {}, "https://example.com/x")


# ------------------------------------------------------------ the workflow


def test_the_workflow_reads_with_no_write_and_keeps_report_text_out_of_the_script():
    import yaml

    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    trigger = workflow.get("on", workflow.get(True))
    assert sorted(trigger) == ["schedule", "workflow_dispatch"]
    assert trigger["schedule"] == [{"cron": "17 15 * * 1"}]  # Mondays, 15:17 UTC
    assert workflow["permissions"] == {}
    compare, report = (workflow["jobs"][key] for key in ("compare", "report"))
    assert compare["permissions"] == {"contents": "read"}
    assert "python3 -m scripts.scribe_upstream" in compare["steps"][-1]["run"]
    assert report["permissions"] == {"issues": "write"}
    assert report["needs"] == "compare"
    assert "needs.compare.outputs.report != ''" in report["if"]
    assert len(report["steps"]) == 1
    script = report["steps"][0]["with"]["script"]
    assert "${{" not in script
    assert "github-actions[bot]" in script
    assert '"accesswatch"' in script
    assert "<!-- quill-scribe-upstream-v1 -->" in script
    # The issue's title is the one the script reports.
    assert '"Scribe for Documents: Pneuma\'s client library changed"' in script
    assert 'state: "open"' in script and 'state: "closed"' in script
