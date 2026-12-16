"""Score QUILL's chapter finding against chapters publishers wrote.

Offline and repeatable: reads a corpus built by
:mod:`quill.tools.chapter_eval_corpus`, runs a finder on every case with the
published chapters hidden from it, and prints how close it came. See
``docs/design/chapter-eval.md`` for how to read the numbers.

Usage::

    python -m quill.tools.chapter_eval run [--corpus DIR]
        [--tier transcript|silence|cascade] [--candidate NAME ...] [--json]
    python -m quill.tools.chapter_eval list

``--tier`` picks the baseline (default ``transcript``, the shipped tier 3).
Each ``--candidate`` is another finder from the registry in
:mod:`quill.core.podcasts.chapter_finders_experimental`, printed beside the
baseline with the difference. Plain text, one row per line, no box drawing --
the table is read with a screen reader as often as it is looked at.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from quill.core.podcasts.chapter_eval import (
    DEFAULT_TOLERANCE_MS,
    REPORTED_TOLERANCES_MS,
    Aggregate,
    CaseScore,
    aggregate,
    score_case,
)
from quill.core.podcasts.chapter_eval_cases import (
    EvalCase,
    LoadedCorpus,
    default_corpus_dir,
    load_corpus,
)
from quill.core.podcasts.chapter_finders_experimental import FINDERS, Finder

#: The tiers ``--tier`` may name, all of them finders in the registry.
TIERS: tuple[str, ...] = ("transcript", "silence", "cascade")

#: Cases with fewer published chapters than this are not scored.
MIN_REFERENCE_CHAPTERS = 3


@dataclass(frozen=True, slots=True)
class FinderRun:
    """One finder over a corpus: every case it could run on, scored."""

    name: str
    scores: tuple[CaseScore, ...]
    #: Cases the finder declined (returned ``None``), by case id.
    declined: tuple[str, ...]

    @property
    def total(self) -> Aggregate:
        return aggregate(self.scores)

    def by_show(self) -> dict[str, Aggregate]:
        shows: dict[str, list[CaseScore]] = {}
        for s in self.scores:
            shows.setdefault(s.show, []).append(s)
        return {show: aggregate(rows) for show, rows in sorted(shows.items())}


def run_finder(name: str, finder: Finder, cases: Sequence[EvalCase]) -> FinderRun:
    """Run *finder* on every case and score what it proposes."""
    scores: list[CaseScore] = []
    declined: list[str] = []
    for case in cases:
        predicted = finder(case)
        if predicted is None:
            declined.append(case.case_id)
            continue
        scores.append(
            score_case(
                case.chapters,
                predicted,
                case.duration_ms,
                case_id=case.case_id,
                show=case.show_title,
            )
        )
    return FinderRun(name, tuple(scores), tuple(declined))


# -- plain-text report -------------------------------------------------------------


def _pct(value: float) -> str:
    return f"{value * 100:.1f}"


def _signed(value: float, *, scale: float = 100.0, digits: int = 1) -> str:
    return f"{value * scale:+.{digits}f}"


def _summary_line(label: str, agg: Aggregate) -> str:
    """One row: F1 at each tolerance, the headline P/R, offset, Pk, WindowDiff."""
    parts = [f"{label}: {agg.cases} episodes"]
    for tol in REPORTED_TOLERANCES_MS:
        if tol in agg.by_tolerance:
            parts.append(f"F1 at {tol // 1000} s {_pct(agg.by_tolerance[tol].micro_f1)}")
    head = agg.by_tolerance.get(DEFAULT_TOLERANCE_MS)
    if head is not None:
        parts.append(f"precision {_pct(head.micro_precision)}")
        parts.append(f"recall {_pct(head.micro_recall)}")
        parts.append(f"{head.predicted_count} breaks proposed, {head.reference_count} published")
        parts.append(f"mean offset {head.mean_offset_ms / 1000:.1f} s")
    parts.append(f"Pk {agg.pk:.3f}")
    parts.append(f"WindowDiff {agg.window_diff:.3f}")
    return ", ".join(parts)


def _total_block(name: str, agg: Aggregate) -> list[str]:
    lines = [f"Totals for {name}, {agg.cases} episodes:"]
    for tol in REPORTED_TOLERANCES_MS:
        t = agg.by_tolerance.get(tol)
        if t is None:
            continue
        lines.append(
            f"  Within {tol // 1000} seconds: micro precision {_pct(t.micro_precision)}, "
            f"recall {_pct(t.micro_recall)}, F1 {_pct(t.micro_f1)}; "
            f"macro F1 {_pct(t.macro_f1)}; "
            f"{t.matched} matched of {t.predicted_count} proposed and "
            f"{t.reference_count} published; mean offset {t.mean_offset_ms / 1000:.1f} s."
        )
    lines.append(f"  Pk {agg.pk:.3f}, WindowDiff {agg.window_diff:.3f} (lower is better).")
    if agg.title_overlap is not None:
        lines.append(f"  Title word overlap on matched breaks: {_pct(agg.title_overlap)}.")
    return lines


def _comparison(base: FinderRun, cand: FinderRun) -> list[str]:
    """Baseline and candidate side by side, over the cases both could run on."""
    shared = {s.case_id for s in base.scores} & {s.case_id for s in cand.scores}
    b = aggregate([s for s in base.scores if s.case_id in shared])
    c = aggregate([s for s in cand.scores if s.case_id in shared])
    lines = [f"{cand.name} against {base.name}, {len(shared)} episodes both could run on:"]
    for tol in REPORTED_TOLERANCES_MS:
        bt, ct = b.by_tolerance.get(tol), c.by_tolerance.get(tol)
        if bt is None or ct is None:
            continue
        lines.append(
            f"  F1 within {tol // 1000} s: {base.name} {_pct(bt.micro_f1)}, "
            f"{cand.name} {_pct(ct.micro_f1)}, change {_signed(ct.micro_f1 - bt.micro_f1)} points "
            f"(macro {_signed(ct.macro_f1 - bt.macro_f1)})."
        )
    bh, ch = b.by_tolerance.get(DEFAULT_TOLERANCE_MS), c.by_tolerance.get(DEFAULT_TOLERANCE_MS)
    if bh is not None and ch is not None:
        lines.append(
            f"  Within 30 s: precision change {_signed(ch.micro_precision - bh.micro_precision)}, "
            f"recall change {_signed(ch.micro_recall - bh.micro_recall)}; "
            f"breaks proposed {bh.predicted_count} then {ch.predicted_count}; "
            f"mean offset {bh.mean_offset_ms / 1000:.1f} s then {ch.mean_offset_ms / 1000:.1f} s."
        )
    lines.append(
        f"  Pk {b.pk:.3f} then {c.pk:.3f}, change {_signed(c.pk - b.pk, scale=1, digits=3)}; "
        f"WindowDiff {b.window_diff:.3f} then {c.window_diff:.3f}, "
        f"change {_signed(c.window_diff - b.window_diff, scale=1, digits=3)} (lower is better)."
    )
    return lines


def render_text(runs: Sequence[FinderRun], corpus: LoadedCorpus) -> str:
    lines: list[str] = []
    base = runs[0]
    lines.append(f"Chapter finding, {len(corpus.cases)} episodes in the corpus.")
    if corpus.skipped:
        lines.append(f"{len(corpus.skipped)} case files skipped.")
    lines.append("")
    lines.append(f"Baseline: {base.name}. Per podcast:")
    for show, agg in base.by_show().items():
        lines.append("  " + _summary_line(show, agg))
    if base.declined:
        lines.append(f"  {len(base.declined)} episodes could not be run (no audio, or no ffmpeg).")
    lines.append("")
    lines.extend(_total_block(base.name, base.total))
    for cand in runs[1:]:
        lines.append("")
        lines.extend(_total_block(cand.name, cand.total))
        lines.extend(_comparison(base, cand))
    return "\n".join(lines) + "\n"


def _agg_json(agg: Aggregate) -> dict[str, object]:
    return {
        "cases": agg.cases,
        "pk": agg.pk,
        "window_diff": agg.window_diff,
        "title_overlap": agg.title_overlap,
        "by_tolerance_s": {
            str(tol // 1000): {
                "matched": t.matched,
                "predicted": t.predicted_count,
                "reference": t.reference_count,
                "micro_precision": t.micro_precision,
                "micro_recall": t.micro_recall,
                "micro_f1": t.micro_f1,
                "macro_precision": t.macro_precision,
                "macro_recall": t.macro_recall,
                "macro_f1": t.macro_f1,
                "mean_offset_ms": t.mean_offset_ms,
            }
            for tol, t in agg.by_tolerance.items()
        },
    }


def render_json(runs: Sequence[FinderRun]) -> str:
    out: dict[str, object] = {}
    for r in runs:
        out[r.name] = {
            "total": _agg_json(r.total),
            "by_show": {show: _agg_json(a) for show, a in r.by_show().items()},
            "declined": list(r.declined),
            "cases": [
                {
                    "case": s.case_id,
                    "show": s.show,
                    "f1_30s": s.at().f1,
                    "predicted": s.at().predicted_count,
                    "reference": s.at().reference_count,
                    "pk": s.pk,
                    "window_diff": s.window_diff,
                }
                for s in r.scores
            ],
        }
    return json.dumps(out, indent=2) + "\n"


def run(
    corpus_dir: Path,
    *,
    tier: str = "transcript",
    candidates: Sequence[str] = (),
    as_json: bool = False,
    out: TextIO | None = None,
) -> int:
    """The ``run`` command. Returns the exit code."""
    stream = out or sys.stdout
    unknown = [n for n in (tier, *candidates) if n not in FINDERS]
    if unknown:
        print(f"Unknown finder: {', '.join(unknown)}. Known: {', '.join(FINDERS)}.", file=stream)
        return 2
    corpus = load_corpus(corpus_dir, min_chapters=MIN_REFERENCE_CHAPTERS)
    if not corpus.cases:
        print(f"No cases found in {corpus_dir}.", file=stream)
        return 1
    runs = [run_finder(name, FINDERS[name], corpus.cases) for name in (tier, *candidates)]
    stream.write(render_json(runs) if as_json else render_text(runs, corpus))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m quill.tools.chapter_eval",
        description="Score inferred chapters against published ones (offline).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("run", help="score a finder, and any candidates against it")
    cmd.add_argument("--corpus", type=Path, default=None)
    cmd.add_argument("--tier", choices=TIERS, default="transcript")
    cmd.add_argument("--candidate", action="append", default=[], metavar="NAME")
    cmd.add_argument("--json", action="store_true")
    sub.add_parser("list", help="list the finders")
    args = parser.parse_args(argv)
    if args.command == "list":
        for name in FINDERS:
            print(name)
        return 0
    return run(
        args.corpus or default_corpus_dir(),
        tier=args.tier,
        candidates=args.candidate,
        as_json=args.json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
