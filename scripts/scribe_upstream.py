"""Compare Pneuma's published Scribe client with what QUILL has reviewed.

QUILL writes its own Scribe for Documents client (``quill/core/scribe/``) from
Pneuma Solutions' library, https://github.com/PneumaSolutions/scribe-api-client,
and pins no version of it. The constants in ``quill/core/scribe/__init__.py``
stand in for the pin: :data:`UPSTREAM_CLIENT_VERSION` is the newest release
QUILL's model has been reviewed against, and ``UPSTREAM_IMPLEMENTED`` the
newest whose wire changes QUILL builds.

This reads, without any key (a ``GITHUB_TOKEN``, when set, only raises the
GitHub rate limit):

* the newest semver tag of the repository (Pneuma publishes tags, not
  GitHub Releases; the "Release x.y.z" commits are the notes);
* the ``scribe-client`` version on PyPI and on crates.io;
* the commits on ``main`` since the reviewed release's commit, with the
  files they touch in the Rust model and API, the Python binding and the
  documentation.

What counts, as in ``scripts/model_prices.py``:

* A **change** is a release newer than the reviewed one: a tag, a package, or
  a "Release x.y.z" commit. Only changes open, update or reopen the issue.
* A source that **could not be read** is named with the reason, and the
  others still compare. That is not a change, so on its own it writes no
  issue; it fails the run instead, so the job summary is seen.
* **Notes** are worth a look but are not changes: commits on ``main`` after
  the newest release (not published yet), and the releases reviewed but not
  yet implemented.

Standard output carries the JSON report (``--pretty`` indents it). The exit
code is 1 when a source could not be read or nothing was, else 0. The job
downloads no package and runs none of Pneuma's code.
"""

from __future__ import annotations

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from quill.core import scribe

REPO = "PneumaSolutions/scribe-api-client"
PACKAGE = "scribe-client"
TAGS = f"https://api.github.com/repos/{REPO}/tags?per_page=100"
PYPI = f"https://pypi.org/pypi/{PACKAGE}/json"
CRATES = f"https://crates.io/api/v1/crates/{PACKAGE}"
COMPARE = f"https://api.github.com/repos/{REPO}/compare/{{base}}...main"
#: The pages a person reads, cited in the issue.
PAGES = {
    "repository": f"https://github.com/{REPO}",
    "commits": f"https://github.com/{REPO}/commits/main",
    "pypi": f"https://pypi.org/project/{PACKAGE}/",
    "crates": f"https://crates.io/crates/{PACKAGE}",
}
HOSTS = {"api.github.com", "pypi.org", "crates.io"}
LIMIT = 5_000_000
TIMEOUT = 25
# A generic client name: no person, address or account goes in a request.
# crates.io refuses a request without one.
USER_AGENT = "quill-scribe-upstream-check/1.0 (+https://github.com/Community-Access/quill)"
#: Commits listed in the issue before the rest are left to the compare link.
COMMIT_LIMIT = 40

SOURCE_NAMES = {
    "tag": "the newest tag on GitHub",
    "pypi": "the PyPI package",
    "crates": "the crates.io package",
    "commits": "the commits on main",
}

#: Watched files, by what QUILL must review when they change. First match wins.
AREAS = (
    (
        "formats and settings",
        r"crates/scribe-client/src/model\.rs",
        "output formats, settings and the server's shapes: compare with "
        "`quill/core/scribe/model.py` (`FORMATS`, `ScribeSettings`)",
    ),
    (
        "endpoints",
        r"crates/scribe-client/src/client\.rs",
        "REST endpoints, fields and request headers: compare with `quill/core/scribe/client.py`",
    ),
    (
        "document channel",
        r"crates/scribe-client/src/channel\.rs",
        "Phoenix channel events: compare with `quill/core/scribe/channel.py`",
    ),
    (
        "sign-in",
        r"crates/scribe-client/src/auth\.rs",
        "OAuth and PKCE: compare with `quill/core/scribe/auth.py`",
    ),
    (
        "errors",
        r"crates/scribe-client/src/error\.rs",
        "error kinds: compare with `quill/core/scribe/errors.py`",
    ),
    (
        "Python binding",
        r"crates/scribe-client-py/.*",
        "the `scribe-client` wheel's surface, which QUILL does not use but "
        "reads for what Python callers are offered",
    ),
    (
        "documentation",
        r"(?:.*/)?[^/]+\.md",
        "the README and notes Pneuma publishes with the library",
    ),
)

SEMVER = re.compile(r"v?([0-9]+)\.([0-9]+)\.([0-9]+)")
RELEASE = re.compile(r"Release v?([0-9]+\.[0-9]+\.[0-9]+)\b")
TRAILER = re.compile(r"(?:Co-Authored-By|Signed-off-by|Reviewed-by):", re.IGNORECASE)
#: The most of one release commit's notes the issue quotes.
NOTES_LIMIT = 2000


def cap(text):
    """*text* with its first letter raised, leaving names like PyPI alone."""
    return text[:1].upper() + text[1:]


class Unreadable(Exception):
    """The source answered, but not with the shape this reader expects."""


# ---------------------------------------------------------------- fetching


class SameSite(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc != req.host:
            raise Unreadable(f"redirected to another site ({target.netloc}), not followed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    """The JSON at *url*, one of the sources above; nothing else is fetched."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in HOSTS:
        raise ValueError("unknown source")
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if parts.netloc == "api.github.com":
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    with build_opener(SameSite).open(Request(url, headers=headers), timeout=TIMEOUT) as response:
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise Unreadable("the answer is larger than 5 MB")
        kind = response.headers.get("Content-Type", "")
        if "json" not in kind:
            raise Unreadable(f"served {kind or 'no content type'}, not JSON")
        return json.loads(data.decode("utf-8"))


def reason(exc):
    """One plain sentence fragment saying why a source could not be read."""
    if isinstance(exc, HTTPError):
        return f"HTTP {exc.code} {exc.reason}".strip()
    if isinstance(exc, TimeoutError):
        return f"no answer within {TIMEOUT} seconds"
    if isinstance(exc, URLError):
        return f"network error ({exc.reason})"
    if isinstance(exc, Unreadable):
        return str(exc)
    if isinstance(exc, ValueError):  # json.JSONDecodeError and UnicodeDecodeError
        return "the answer is not readable JSON"
    return f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__


# ---------------------------------------------------------------- reading


def version(text):
    """``(0, 6, 0)`` for ``"0.6.0"`` or ``"v0.6.0"``; None for anything else
    (a pre-release such as ``0.7.0-rc.1`` is not a release)."""
    match = SEMVER.fullmatch(str(text or "").strip())
    return tuple(int(part) for part in match.groups()) if match else None


def plain(parts):
    return ".".join(str(part) for part in parts)


def read_tags(data):
    """``{"version", "tag", "sha"}`` of the newest semver tag."""
    if not isinstance(data, list):
        raise Unreadable("the tag list is not a list")
    tags = [
        (version(item.get("name")), item)
        for item in data
        if isinstance(item, dict) and version(item.get("name"))
    ]
    if not tags:
        raise Unreadable("no tag looks like a version (v0.6.0)")
    parts, item = max(tags, key=lambda pair: pair[0])
    sha = (item.get("commit") or {}).get("sha", "")
    every = sorted({plain(found) for found, _ in tags}, key=version)
    return {"version": plain(parts), "tag": item["name"], "sha": sha, "all": every}


def read_pypi(data):
    found = version(((data or {}).get("info") or {}).get("version"))
    if not found:
        raise Unreadable("info.version is missing or not a release version")
    return {"version": plain(found)}


def read_crates(data):
    crate = (data or {}).get("crate") or {}
    found = version(crate.get("max_stable_version") or crate.get("newest_version"))
    if not found:
        raise Unreadable("crate.max_stable_version is missing or not a release version")
    return {"version": plain(found)}


def release_notes(message):
    """The notes under a "Release x.y.z" title: paragraphs unwrapped, trailers
    dropped, cut to :data:`NOTES_LIMIT` characters."""
    kept = []
    for paragraph in re.split(r"\n\s*\n", message.strip())[1:]:
        lines = [x.strip() for x in paragraph.splitlines()]
        lines = [x for x in lines if x and not TRAILER.match(x)]
        if lines:
            kept.append(" ".join(lines))
    text = "\n\n".join(kept).replace("`", "'")  # it is quoted in a code fence
    return text if len(text) <= NOTES_LIMIT else text[: NOTES_LIMIT - 3].rstrip() + "..."


def area_of(path):
    for name, pattern, _ in AREAS:
        if re.fullmatch(pattern, path):
            return name
    return None


def read_commits(data):
    """The commits after the reviewed one, oldest first, and the files touched."""
    if not isinstance(data, dict) or not isinstance(data.get("commits"), list):
        raise Unreadable("the comparison has no commit list")
    commits = []
    for item in data["commits"]:
        detail = item.get("commit") or {}
        message = detail.get("message") or ""
        title = message.splitlines()[0:1] or [""]
        release = RELEASE.match(title[0])
        when = (detail.get("committer") or detail.get("author") or {}).get("date", "")
        commits.append({
            "sha": item.get("sha", ""),
            "short": item.get("sha", "")[:7],
            "title": title[0],
            "date": when[:10],
            "url": item.get("html_url", ""),
            "release": release[1] if release else None,
            "notes": release_notes(message) if release else "",
        })
    files = {}
    other = 0
    for item in data.get("files") or []:
        path = item.get("filename", "")
        area = area_of(path)
        if area:
            files.setdefault(area, []).append(path)
        else:
            other += 1
    return {
        "status": data.get("status", ""),
        "ahead_by": data.get("ahead_by", len(commits)),
        "url": data.get("html_url", ""),
        "commits": commits,
        "files": files,
        "other_files": other,
    }


# ---------------------------------------------------------------- comparing


def check(read, reviewed=None, implemented=None, base=None):
    """The report: versions per source, what is newer, and what was not read."""
    reviewed = reviewed or scribe.UPSTREAM_REVIEWED
    implemented = implemented or scribe.UPSTREAM_IMPLEMENTED
    base = base or scribe.UPSTREAM_REVIEWED_COMMIT
    floor = version(reviewed)
    readers = {
        "tag": (TAGS, read_tags),
        "pypi": (PYPI, read_pypi),
        "crates": (CRATES, read_crates),
        "commits": (COMPARE.format(base=base), read_commits),
    }
    found, unchecked = {}, []
    for source, (url, reader) in readers.items():
        try:
            found[source] = reader(read(url))
        except Exception as exc:
            unchecked.append(f"{SOURCE_NAMES[source]} could not be read: {reason(exc)}.")

    versions = {s: found[s]["version"] for s in ("tag", "pypi", "crates") if s in found}
    newer = {s: version(v) > floor for s, v in versions.items()}
    changes = []
    for source, value in versions.items():
        if newer[source]:
            changes.append(
                f"{cap(SOURCE_NAMES[source])} is {value}, newer than the reviewed {reviewed}."
            )
    history = found.get("commits")
    commits = history["commits"] if history else []
    released = [c for c in commits if c["release"] and version(c["release"]) > floor]
    published = {*versions.values(), *(found.get("tag") or {}).get("all", ())}
    for commit in released:
        if commit["release"] not in published:
            changes.append(
                f'Commit {commit["short"]} says "{commit["title"]}", but no tag or '
                "package has that version yet."
            )
    last_release = max((i for i, c in enumerate(commits) if c["release"]), default=-1)
    unreleased = commits[last_release + 1 :]
    notes = []
    if unreleased and history and any(history["files"].values()):
        notes.append(
            f"{len(unreleased)} commit(s) on main after the newest release, not "
            "published yet; they touch: " + ", ".join(sorted(history["files"])) + "."
        )
    pending = version(implemented) < floor
    if pending:
        notes.append(
            f"Reviewed but not yet implemented: QUILL's model implements {implemented}; "
            f"what {reviewed} and the releases before it added is reviewed but not "
            "built (docs/design/scribe-api-coverage.md)."
        )
    seen = [version(v) for v in versions.values()] + [version(c["release"]) for c in released]
    latest = plain(max([floor, *seen]))
    return {
        "reviewed": reviewed,
        "reviewed_commit": base,
        "implemented": implemented,
        "pending_implementation": pending,
        "versions": versions,
        "tag": found.get("tag"),
        "newer": newer,
        "latest": latest,
        "commits": commits,
        "unreleased": len(unreleased),
        "files": history["files"] if history else {},
        "other_files": history["other_files"] if history else 0,
        "compare_url": history["url"] if history else "",
        "changes": changes,
        "notes": notes,
        "checked": len(found),
        "read": sorted(found),
        "unchecked": unchecked,
        "clean": not changes and not unchecked,
        "sources": {**PAGES, "tags": TAGS, "pypi_json": PYPI, "crates_json": CRATES},
    }


# ---------------------------------------------------------------- writing


def safe(title):
    """A commit title as Markdown that points where Pneuma meant: ``#2`` is
    their pull request, not QUILL's issue 2, and ``@name`` notifies nobody."""
    title = re.sub(r"(?<![\w/])#([0-9]+)\b", rf"{REPO}#\1", title)
    return re.sub(r"(?<![\w`])@([A-Za-z0-9][A-Za-z0-9-]*)", r"`@\1`", title)


def issue_body(report):
    """The issue's Markdown, after the marker lines the workflow adds."""
    reviewed, latest = report["reviewed"], report["latest"]
    lines = []
    if report["changes"]:
        lines += [
            f"Pneuma's Scribe for Documents client library has a release newer than "
            f"the one QUILL was reviewed against: {latest}, against {reviewed}.",
            "",
            "## What is new",
            "",
            *(f"- {x}" for x in report["changes"]),
            "",
        ]
        # Pneuma's release notes are the "Release x.y.z" commit messages. They
        # are quoted as plain text in a code fence, so a "#123" or an "@name"
        # in them neither links to an issue here nor notifies anybody.
        for c in report["commits"]:
            if c["release"] and version(c["release"]) > version(reviewed):
                link = f"[`{c['short']}`]({c['url']})"
                lines += [f"### Release {c['release']} ({c['date']}, {link})", ""]
                if c["notes"]:
                    lines += ["```text", c["notes"], "```", ""]
                else:
                    lines += ["The release commit has no notes.", ""]
    else:
        lines += [
            f"Every source matches the reviewed version, {reviewed}. Nothing to review.",
            "",
        ]
    versions = report["versions"]
    lines += [
        "## Versions",
        "",
        f"- Reviewed against: {reviewed}",
        f"- Implemented: {report['implemented']}",
        *(f"- {cap(SOURCE_NAMES[s])}: {v}" for s, v in versions.items()),
        "",
    ]
    commits = report["commits"]
    if commits:
        lines += [f"## Commits on main since {reviewed}", ""]
        for c in commits[:COMMIT_LIMIT]:
            title = f"**{safe(c['title'])}**" if c["release"] else safe(c["title"])
            lines.append(f"- [`{c['short']}`]({c['url']}) {c['date']}: {title}")
        if len(commits) > COMMIT_LIMIT:
            lines.append(f"- and {len(commits) - COMMIT_LIMIT} more, in the comparison below.")
        lines.append("")
    if report["files"]:
        lines += ["## What QUILL must review", ""]
        hints = {name: hint for name, _, hint in AREAS}
        for name, _, _ in AREAS:
            paths = report["files"].get(name)
            if paths:
                lines.append(
                    f"- **{cap(name)}** ({', '.join(f'`{p}`' for p in paths)}): {hints[name]}."
                )
        if report["other_files"]:
            lines.append(
                f"- {report['other_files']} other file(s): build files, tests and the "
                "Swift, Kotlin and Android bindings, which QUILL does not use."
            )
        lines.append("")
    if report["notes"]:
        lines += ["## Notes", "", *(f"- {x}" for x in report["notes"]), ""]
    if report["unchecked"]:
        lines += [
            "## Not read this week",
            "",
            *(f"- {x}" for x in report["unchecked"]),
            "",
        ]
    lines += [
        "## Links",
        "",
        f"- Repository: {PAGES['repository']}",
        *(
            [f"- Changes since {reviewed}: {report['compare_url']}"]
            if report["compare_url"]
            else []
        ),
        f"- Commits on main: {PAGES['commits']}",
        f"- PyPI: {PAGES['pypi']}",
        f"- crates.io: {PAGES['crates']}",
        "- QUILL's coverage audit: `docs/design/scribe-api-coverage.md`",
        "",
        "## How to close this",
        "",
        "1. Read each **Release** commit and the files above against QUILL's model: "
        "formats and settings (`model.py`), endpoints and headers (`client.py`), the "
        "channel (`channel.py`) and sign-in (`auth.py`).",
        "2. Record what is new, and what QUILL needs, in "
        "`docs/design/scribe-api-coverage.md`; open issues for the work.",
        "3. In `quill/core/scribe/__init__.py`, raise `UPSTREAM_CLIENT_VERSION` and "
        "`UPSTREAM_REVIEWED_COMMIT` to the reviewed release. Raise "
        "`UPSTREAM_IMPLEMENTED` only once what it added is built.",
        "4. The next weekly run closes this issue by itself. Closing it by hand without "
        "raising the version keeps it closed until a still newer release appears.",
    ]
    return "\n".join(lines) + "\n"


def summary(report):
    """The run's own account, for the job summary and the log."""
    lines = [
        "## Weekly Scribe client check",
        "",
        f"Read {report['checked']} of {len(SOURCE_NAMES)} sources "
        f"({', '.join(report['read']) or 'none'}). Reviewed {report['reviewed']}, "
        f"implemented {report['implemented']}, newest seen {report['latest']}.",
        "",
    ]
    for title, key in (
        ("Could not read", "unchecked"),
        ("Changes", "changes"),
        ("Notes (not changes)", "notes"),
    ):
        if report.get(key):
            lines += [f"### {title}", "", *(f"- {x}" for x in report[key]), ""]
    if report["changes"]:
        lines.append("A newer release is published, so the review issue is written.")
    elif not report["checked"]:
        lines.append("No source could be read, so nothing was compared and no issue is written.")
    elif report["unchecked"]:
        lines.append("Nothing newer in what could be read. No issue is written; rerun later.")
    else:
        lines.append(f"Every source is at the reviewed version, {report['reviewed']}.")
    return "\n".join(lines) + "\n"


def main(read=fetch, out=sys.stdout, log=sys.stderr, argv=None):
    argv = sys.argv[1:] if argv is None else argv
    report = check(read)
    report["title"] = "Scribe for Documents: Pneuma's client library changed"
    report["body"] = issue_body(report)
    text = summary(report)
    print(text, file=log)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)
    indent = 2 if "--pretty" in argv else None
    print(json.dumps(report, ensure_ascii=True, indent=indent), file=out)
    return int(bool(report["unchecked"]) or not report["checked"])


if __name__ == "__main__":
    raise SystemExit(main())
