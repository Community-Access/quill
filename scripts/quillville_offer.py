"""Offer an app in QuillVille, or withdraw it: the owner's roster, one key at a time.

The roster is ``quill/core/quillville/offered.json`` (:mod:`quill.core.quillville.roster`).
The "QuillVille: offer an app" workflow (``.github/workflows/quillville-offer.yml``)
runs this in two steps around the catalogue builder::

    python scripts/quillville_offer.py edit weather --action offer
    python scripts/build_quillville_catalog.py
    python scripts/quillville_offer.py report weather --action offer \\
        --reason "Tested in QuillVille" --title-file title.txt --body-file body.md

``edit`` changes only the roster: never an app's own update feed, release
channels or Check for Updates, which is what makes withdrawing safe. ``report``
reads the ``signs.json`` the builder just wrote and says whether the app will
be lit, or which signs it still lacks, so the owner sees in the pull request
whether it will stay dark. ``edit --dry-run`` prints the new list and writes
nothing.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quill.core.quillville.roster import (  # noqa: E402
    ROSTER_PATH,
    load_roster,
    offerable_keys,
    roster_problems,
)
from quill.core.quillville.signs import SIGNS_PATH  # noqa: E402

ACTIONS = ("offer", "withdraw")
HELD = "held by its owner"


class OfferError(Exception):
    """A request the roster cannot take: an unknown app, or a bad roster file."""


def app_name(key: str) -> str:
    """The app's display name from the release catalogue, e.g. ``Quill Radio``."""
    from quill.core.release_catalog import BY_KEY, EXTERNAL_BY_KEY

    item = BY_KEY.get(key) or EXTERNAL_BY_KEY.get(key)
    return item.name if item is not None else key


def app_wave(key: str) -> str:
    from quill.core.release_catalog import BY_KEY, EXTERNAL_BY_KEY

    item = BY_KEY.get(key) or EXTERNAL_BY_KEY.get(key)
    return item.wave if item is not None else ""


def apply(keys: Sequence[str], app: str, action: str) -> tuple[list[str], bool]:
    """The roster after *action* on *app*, sorted, and whether it changed."""
    if action not in ACTIONS:
        raise OfferError(f"action must be offer or withdraw, not {action!r}")
    if app not in offerable_keys():
        known = ", ".join(sorted(offerable_keys()))
        raise OfferError(f"{app!r} is not an app QuillVille lists. Known: {known}")
    current = sorted(set(keys))
    wanted = sorted(set(current) | {app}) if action == "offer" else [k for k in current if k != app]
    return wanted, wanted != list(keys)


def render_roster(keys: Sequence[str], about: str) -> str:
    """The file's text: ``_about`` then the sorted ``offered`` list, LF endings."""
    return json.dumps({"_about": about, "offered": list(keys)}, indent=2, ensure_ascii=False) + "\n"


def edit(app: str, action: str, *, path: Path = ROSTER_PATH, dry_run: bool = False) -> str:
    """Change the roster at *path*; return a one-line account of what happened."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    about = str(raw.get("_about", "")) if isinstance(raw, dict) else ""
    wanted, changed = apply(load_roster(path), app, action)
    problems = roster_problems(wanted)
    if problems:
        raise OfferError(f"{path.name}: {'; '.join(problems)}")
    name = app_name(app)
    if not changed:
        state = "already offered" if action == "offer" else "already not offered"
        return f"{name} is {state}; {path.name} is unchanged."
    if not dry_run:
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(render_roster(wanted, about))
    verb = "Would write" if dry_run else "Wrote"
    return f"{verb} {path.name}: {', '.join(wanted) or 'nothing offered'}."


def title(app: str, action: str) -> str:
    return f"QuillVille: {action} {app_name(app)}"


def report(
    app: str,
    action: str,
    signs: Mapping[str, Mapping[str, Any]],
    *,
    reason: str = "",
    run_url: str = "",
) -> str:
    """The pull request body: what QuillVille will show once this is signed and live."""
    name = app_name(app)
    entry = signs.get(app, {})
    lit = bool(entry.get("lit", False))
    missing = [str(item) for item in entry.get("missing_signs", [])]
    lines = [
        f"{'Offers' if action == 'offer' else 'Withdraws'} **{name}** (`{app}`) "
        "on QuillVille's street by changing the owner's roster, "
        "`quill/core/quillville/offered.json`, and rebuilding the catalogue.",
        "",
    ]
    if reason.strip():
        lines += [f"Reason: {reason.strip()}", ""]
    lines += ["## What QuillVille will show", ""]
    if action == "withdraw":
        lines.append(
            f'{name} will be dark and say "{HELD}". Its own update feed, release '
            "channels and Check for Updates are untouched: this changes only the roster."
        )
    elif lit:
        lines.append(f"{name} will be lit: it has every sign.")
    else:
        lines += [f"{name} will stay dark. It still lacks:", ""]
        for item in missing:
            if item == HELD and app_wave(app) == "held":
                item = (
                    f'{HELD}: its wave in quill/core/release_catalog.py is still "held", '
                    "which the roster cannot override"
                )
            lines.append(f"- {item}")
        lines += ["", "It lights by itself once the missing signs land; it stays on the roster."]
    lines += [
        "",
        "## To make it live",
        "",
        "1. Merge this pull request. A pull request a workflow opens does not run the "
        "required checks, so it is an admin merge; this workflow already checked the roster "
        "and rebuilt the catalogue.",
        "2. The Pages deploy starts by itself. Approve its one `release-feed-signing` run, "
        "which signs the catalogue.",
        "",
        "Every running QuillVille then reads the signed catalogue; no new QuillVille is built.",
    ]
    if run_url:
        lines += ["", f"Opened by the QuillVille: offer an app workflow ({run_url})."]
    return "\n".join(lines) + "\n"


def _read_signs(path: Path) -> dict[str, dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    apps = raw.get("apps") if isinstance(raw, dict) else None
    return {str(k): dict(v) for k, v in apps.items()} if isinstance(apps, dict) else {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("edit", "report"):
        step = sub.add_parser(command)
        step.add_argument("app", help="release-catalogue key, e.g. radio")
        step.add_argument("--action", choices=ACTIONS, default="offer")
    sub.choices["edit"].add_argument("--roster", type=Path, default=ROSTER_PATH)
    sub.choices["edit"].add_argument("--dry-run", action="store_true")
    rep = sub.choices["report"]
    rep.add_argument("--reason", default="")
    rep.add_argument("--run-url", default="")
    rep.add_argument("--signs", type=Path, default=SIGNS_PATH)
    rep.add_argument("--title-file", type=Path)
    rep.add_argument("--body-file", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "edit":
            print(edit(args.app, args.action, path=args.roster, dry_run=args.dry_run))
            return 0
        if args.app not in offerable_keys():
            raise OfferError(f"{args.app!r} is not an app QuillVille lists.")
    except OfferError as exc:
        print(exc, file=sys.stderr)
        return 2
    body = report(
        args.app, args.action, _read_signs(args.signs), reason=args.reason, run_url=args.run_url
    )
    heading = title(args.app, args.action)
    for target, text in ((args.title_file, heading + "\n"), (args.body_file, body)):
        if target is not None:
            target.write_text(text, encoding="utf-8")
    print(heading)
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
