"""Splicing real Word (OMML) equations into the native docx writer.

The native writer (:mod:`quill.io.docx_writer`) has no math model of its own;
this module finds \\(...\\) / $$...$$ spans in plain paragraph text and turns
each into a real <m:oMath> fragment by batching equations
through QUILL's existing Pandoc bridge (Pandoc already produces correct OMML
from LaTeX math). When Pandoc is unavailable or a specific equation fails to
convert, the caller keeps the literal delimited text instead of hard-failing
the whole docx write.
"""

from __future__ import annotations

import re
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

from quill.io.pandoc import PandocConversionError, PandocUnavailableError, convert_file_with_pandoc

_MATH_OMML_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
_MATH_SPAN_RE = re.compile(r"\$\$(.+?)\$\$|\\\((.+?)\\\)", re.DOTALL)


@dataclass(frozen=True, slots=True)
class MathSegment:
    """One piece of a run's text: plain, or a single LaTeX equation."""

    is_math: bool
    content: str
    display: bool = False


def split_math_segments(text: str) -> list[MathSegment]:
    """Split *text* into plain-text and math segments.

    Recognizes ``$$...$$`` (display) and ``\\(...\\)`` (inline) only — matching
    the delimiters every Insert Equation writes (``quill.core.math.equation_text``,
    shared by the core command and the Math Equations Quillin). A bare
    ``$`` (e.g. an ordinary dollar amount) is never treated as math.
    """
    segments: list[MathSegment] = []
    pos = 0
    for match in _MATH_SPAN_RE.finditer(text):
        if match.start() > pos:
            segments.append(MathSegment(is_math=False, content=text[pos : match.start()]))
        display_latex, inline_latex = match.group(1), match.group(2)
        if display_latex is not None:
            segments.append(MathSegment(is_math=True, content=display_latex, display=True))
        else:
            segments.append(MathSegment(is_math=True, content=inline_latex, display=False))
        pos = match.end()
    if pos < len(text):
        segments.append(MathSegment(is_math=False, content=text[pos:]))
    if not segments:
        segments.append(MathSegment(is_math=False, content=text))
    return segments


#: Conversions that worked, newest last. Only successes are kept: a failure
#: is often temporary (Pandoc not installed yet, one slow run), and remembering
#: it left every such formula as plain text until QUILL restarted (#2866).
_FRAGMENT_CACHE: dict[tuple[str, bool], str] = {}
_FRAGMENT_CACHE_SIZE = 256


def omml_fragment_for_latex(latex: str, *, display: bool) -> str | None:
    """Return an ``<m:oMath>``/``<m:oMathPara>`` XML fragment for *latex*, or None.

    Returns None (never raises) when Pandoc is unavailable, fails, or the
    conversion produces no math element — callers fall back to plain text.
    A successful conversion is remembered, so a formula repeated across saves
    costs one Pandoc run; a failed one is tried again next time it is asked for.
    """
    key = (latex, display)
    cached = _FRAGMENT_CACHE.get(key)
    if cached is not None:
        return cached
    fragment = convert_equations([key]).get(key)
    if fragment is not None:
        if len(_FRAGMENT_CACHE) >= _FRAGMENT_CACHE_SIZE:
            del _FRAGMENT_CACHE[next(iter(_FRAGMENT_CACHE))]
        _FRAGMENT_CACHE[key] = fragment
    return fragment


def clear_fragment_cache() -> None:
    """Forget every remembered conversion."""
    _FRAGMENT_CACHE.clear()


# Kept for callers written against the old ``functools.lru_cache`` wrapper.
omml_fragment_for_latex.cache_clear = clear_fragment_cache  # type: ignore[attr-defined]


def convert_equations(keys: list[tuple[str, bool]]) -> dict[tuple[str, bool], str]:
    """One conversion in source order. Refuse to guess at missing fragments."""
    if not keys:
        return {}
    wrapped = "\n\n".join(f"$${tex}$$" if block else f"${tex}$" for tex, block in keys)
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            source = Path(tmpdir) / "eq.md"
            target = source.with_suffix(".docx")
            source.write_text(wrapped, encoding="utf-8")
            convert_file_with_pandoc(
                source, target, from_format="gfm", to_format="docx", timeout_seconds=10.0
            )
            with zipfile.ZipFile(target) as archive:
                xml = archive.read("word/document.xml")
    except (PandocUnavailableError, PandocConversionError, OSError, KeyError, zipfile.BadZipFile):
        return {}

    try:
        from quill.core.safe_xml import fromstring

        root = fromstring(xml)
    except Exception:  # noqa: BLE001 - preserve literal formulas on conversion failure
        return {}

    inline, block_tag = _MATH_OMML_NS + "oMath", _MATH_OMML_NS + "oMathPara"
    nested = {item for block in root.iter(block_tag) for item in block.iter(inline)}
    fragments = [e for e in root.iter() if e.tag in (inline, block_tag) and e not in nested]
    if len(fragments) != len(keys):
        return {}
    result = {}
    for key, element in zip(keys, fragments, strict=True):
        if (element.tag == block_tag) != key[1]:
            return {}
        result[key] = ET.tostring(element, encoding="unicode")
    return result
