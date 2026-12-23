"""GATE-USERDOC-DEV: no user guide teaches a developer workflow.

The owner's rule (2026-12-23): "The user guide mentions developer and running
from source, remove that. We should never have this in any of our user
guides." A reader who installed an app is told to ``pip install`` it, to run a
``.bat`` file from a repository root, or to set ``QUILL_DEV_BUILD`` -- none of
which they can do, and all of which make the guide read as if it were written
for someone else.

This gate reads the sources of what users read -- every user guide and its
chapters, the tutorials, the key cards, What's New, the current release notes
and the announcements, for QUILL and for every app under ``standalone/`` --
and fails on a developer marker: running from source, ``python -m``,
``pip install``, ``git clone``, virtual environments, named ``.bat`` and
``.ps1`` scripts, ``pytest``, ``QUILL_DEV_BUILD`` / ``QUILL_DATA_DIR``, "for
developers", the repository root and repository paths. Developer documents
(PRDs, design notes, READMEs, CONTRIBUTING, changelogs and archived release
notes) are not read: they may keep this material, and the sweep that added this
gate moved what was useful there.

HTML comments are stripped first, because a reader never sees them (each key
card carries a generated "To update: python -m ..." comment for maintainers).

:data:`ALLOWED` names every exception with its reason. An entry must be
specific -- one file pattern and one marker -- and an entry nothing uses any
more fails too, so the list cannot quietly grow.
"""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]

#: Marker name -> pattern (case-insensitive).
MARKERS: dict[str, re.Pattern[str]] = {
    name: re.compile(pattern, re.IGNORECASE)
    for name, pattern in {
        "from source": (
            r"\b(?:run|runs|running|start|starting|launch)\b"
            r"(?:\s+\S+){0,2}?\s+from\s+(?:a\s+)?source\b"
        ),
        "source checkout": r"\bsource checkouts?\b|\bsource installs?\b",
        "python -m": r"\bpython3?\s+-m\b",
        "pip install": r"\b(?:uv\s+)?pip\s+install\b",
        "git clone": r"\bgit\s+clone\b",
        "venv": r"\bvenv\b|\bvirtual\s+environments?\b",
        ".bat script": r"[\w-]+\.(?:bat|cmd)\b",
        ".ps1 script": r"[\w-]+\.ps1\b",
        "pytest": r"\bpytest\b",
        "QUILL_DEV_BUILD": r"\bQUILL_DEV_BUILD\b",
        "QUILL_DATA_DIR": r"\bQUILL_DATA_DIR\b",
        "for developers": r"\bfor developers\b|\(developers?\)",
        "repository root": r"\b(?:repository|repo)\s+root\b",
        "build files": r"\bpyproject\.toml\b|\brequirements\.txt\b",
        "repository path": (
            r"`(?:quill|standalone|scripts|tests|tools)/[\w./-]+`|`docs/[\w./ -]+\.md`"
        ),
        "developer flag": r"\bQUILL_[A-Z_]*DEBUG\w*\b|--debug\b",
    }.items()
}

#: Globs (relative, POSIX) of the user-facing sources this gate reads.
USER_DOCS: tuple[str, ...] = (
    "docs/user guide/**/*.md",
    "docs/tutorials/*.md",
    "docs/release/whats-new/*.md",
    "docs/release notes/*.md",
    "docs/audio-studio/userguide.md",
    "docs/audio-studio/release-notes-*.md",
    "standalone/*/docs/userguide*.md",
    "standalone/*/docs/USER-GUIDE*.md",
    "standalone/*/docs/USER_GUIDE.md",
    "standalone/*/docs/ai-guide.md",
    "standalone/*/docs/tutorials.md",
    "standalone/*/docs/key-card.md",
    "standalone/*/docs/whats-new-*.md",
    "standalone/*/docs/release-notes*.md",
    "standalone/*/docs/announcement*.md",
    "standalone/*/docs/guide/**/*.md",
    "standalone/*/docs/developer/**/*.md",
    "standalone/*/docs/wordpress-and-forms/**/*.md",
)

_DEVELOPER_PROFILE = (
    "The Developer profile guide teaches QUILL's coding features, so it names "
    "the commands an agent runs in the reader's own project"
)
_PLAYER_BRANCH = (
    "Player's guide is being rewritten on feat/player-2.0.0-ship, which removes "
    "its From source bullet; drop this entry when that branch lands"
)

#: (file glob, marker) -> why that marker is right in that file.
ALLOWED: dict[tuple[str, str], str] = {
    # QUILL's Developer profile guide (and QUILL Lite's copy of it) is a user
    # guide for people who write code: its subject is the reader's project.
    ("docs/user guide/developer/*.md", "pytest"): _DEVELOPER_PROFILE,
    ("docs/user guide/developer/*.md", "pip install"): _DEVELOPER_PROFILE,
    ("docs/user guide/developer/*.md", "git clone"): _DEVELOPER_PROFILE,
    ("docs/user guide/developer/*.md", "venv"): _DEVELOPER_PROFILE,
    ("docs/user guide/developer/*.md", "python -m"): _DEVELOPER_PROFILE,
    ("docs/user guide/developer/*.md", "build files"): (
        "Code editing explains that a pyproject.toml in the reader's project marks its folder"
    ),
    ("docs/user guide/developer/*.md", "for developers"): (
        "the guide is titled QUILL for Developers, after the Developer profile"
    ),
    ("standalone/quilllite/docs/developer/*.md", "pytest"): _DEVELOPER_PROFILE,
    ("standalone/quilllite/docs/developer/*.md", "pip install"): _DEVELOPER_PROFILE,
    ("standalone/quilllite/docs/developer/*.md", "git clone"): _DEVELOPER_PROFILE,
    ("standalone/quilllite/docs/developer/*.md", "venv"): _DEVELOPER_PROFILE,
    ("standalone/quilllite/docs/developer/*.md", "python -m"): _DEVELOPER_PROFILE,
    ("standalone/quilllite/docs/developer/*.md", "for developers"): (
        "the guide is titled QUILL for Developers, after the Developer profile"
    ),
    # The AI chapters describe the same agent feature: Run This Command? and
    # the allowed-commands list quote commands from the reader's project.
    ("docs/user guide/quill-guide/quill-guide-10-ai-when-you-want-it.md", "pytest"): (
        "Run This Command? and Commands Allowed in This Project quote the reader's own test command"
    ),
    ("docs/user guide/quill-guide/quill-guide-10-ai-when-you-want-it.md", "pip install"): (
        "Run This Command? warns before an installer such as pip install, and "
        "LibreTranslate is a third-party server the reader installs for themselves"
    ),
    ("standalone/quilllite/docs/guide/lite-guide-10-ai-help.md", "pytest"): (
        "Commands Allowed in This Project quotes the reader's own test command"
    ),
    ("standalone/player/docs/userguide.md", "for developers"): _PLAYER_BRANCH,
    ("standalone/player/docs/userguide.md", "python -m"): _PLAYER_BRANCH,
    ("standalone/player/docs/userguide.md", "pip install"): _PLAYER_BRANCH,
    ("standalone/player/docs/userguide.md", "repository root"): _PLAYER_BRANCH,
}

_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def _user_docs() -> list[Path]:
    found: set[Path] = set()
    for pattern in USER_DOCS:
        found.update(p for p in _ROOT.glob(pattern) if p.is_file())
    return sorted(found)


def _rel(path: Path) -> str:
    return path.relative_to(_ROOT).as_posix()


def _allowed(rel: str, marker: str) -> tuple[str, str] | None:
    for key in ALLOWED:
        pattern, name = key
        if name == marker and fnmatch.fnmatch(rel, pattern):
            return key
    return None


def _scan() -> tuple[list[str], set[tuple[str, str]]]:
    failures: list[str] = []
    used: set[tuple[str, str]] = set()
    for path in _user_docs():
        rel = _rel(path)
        text = _COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), path.read_text("utf-8"))
        for number, line in enumerate(text.splitlines(), start=1):
            for marker, pattern in MARKERS.items():
                match = pattern.search(line)
                if match is None:
                    continue
                key = _allowed(rel, marker)
                if key is not None:
                    used.add(key)
                    continue
                failures.append(f"{rel}:{number}: {marker}: {match.group(0)!r}")
    return failures, used


def test_the_gate_reads_the_guides() -> None:
    rels = {_rel(p) for p in _user_docs()}
    # A glob that silently stopped matching would pass every guide unread.
    for expected in (
        "docs/user guide/userguide.md",
        "standalone/quilllite/docs/userguide.md",
        "standalone/studio/docs/userguide.md",
        "standalone/radio/docs/key-card.md",
        "docs/release/whats-new/whats-new-quill-1.0.0.md",
        "docs/tutorials/01-your-first-hour.md",
    ):
        assert expected in rels, expected
    assert len(rels) > 150


def test_user_guides_have_no_developer_content() -> None:
    failures, _used = _scan()
    assert not failures, (
        "A user guide carries developer material (the owner's rule of "
        "2026-12-23: never in a user guide). Rewrite it in user terms, or move "
        "it to the app's README or CONTRIBUTING:\n" + "\n".join(failures)
    )


def test_every_allowance_is_still_used() -> None:
    _failures, used = _scan()
    stale = sorted(
        f"{pattern} / {marker}" for pattern, marker in ALLOWED if (pattern, marker) not in used
    )
    assert not stale, "Remove these ALLOWED entries; nothing needs them:\n" + "\n".join(stale)
