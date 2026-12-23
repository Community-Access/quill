"""What each app offers on a finished Scribe result: one table (PRD 9, Appendix A).

The phase-one audit (2026-11-23) found the answers app by app, in prose. This is
the same answer as data, so a new format, a new app or a new offer cannot be
added without somebody deciding what every other cell says. The table is read
by one parametrised test (``tests/unit/ui/test_scribe_offer_table.py``) that
builds each app's real host and compares the Next Steps it offers with the row
here, and by a gate in the same file that fails when a format, an app or an
enhancement has no row.

**Rows are kinds, not labels.** A kind names what a Next Step does ("open in
QUILL Lite", "send to Media Player"); :data:`KIND_LABELS` is the one place that
maps a label's opening words to its kind, and a label it does not know raises,
so a new Next Step must be named here before it can ship.

**Two installs.** A hand-off app opens a document in QUILL when QUILL is
installed and in QUILL Lite when only Lite is, and an EPUB, which Lite cannot
read, goes to QUILL or to the person's own ebook reader. So each hand-off app has
its :data:`WITH_QUILL` row and, where Lite-only differs, a :data:`LITE_ONLY`
override (QUILL itself has no Lite-only case).

**Enhancements** (Describe the pictures, large print, braille) are Scribe
settings or formats, not Next Steps: each is chosen in the Convert dialog, which
every app that can convert shows with every format and setting. They are rows
here so the answer for an app is written down, and a future Next Step that offers
one directly has a place to say so (``route``).

wx-free.
"""

from __future__ import annotations

#: The apps that receive a Scribe result, in the PRD's order (section 8).
APPS: tuple[str, ...] = (
    "quill",
    "lite",
    "player",
    "converter",
    "studio",
    "cast",
    "social",
    "beacon",
)
#: What is installed beside the app: QUILL, or only QUILL Lite.
INSTALLS: tuple[str, ...] = ("with_quill", "lite_only")

#: A Next Step's opening words and the kind they name. Longest, most specific first.
KIND_LABELS: tuple[tuple[str, str], ...] = (
    ("Read Aloud", "read_aloud"),
    ("Check Accessibility", "glow"),
    ("Summarize", "summarize"),
    ("Save a Beacon Place", "beacon_place"),
    ("Open in the Braille View", "braille_view"),
    ("Open in QUILL (Braille View)", "quill_braille_view"),
    ("Open in QUILL Lite", "open_lite"),
    ("Open the Kindle Book in QUILL Lite", "open_lite"),
    ("Open in QUILL", "open_quill"),
    ("Open the Kindle Book", "open_quill"),
    ("Open in Your Browser (Accessible", "browser_html"),
    ("Open in Your Browser (Web page", "browser_offline"),
    ("Open in Your Ebook Reader", "ebook_reader"),
    ("Send to Media Player", "player"),
    ("Play in Media Player", "player"),
    ("Play in QUILL Player", "player"),
    ("Add to the Converter Queue", "converter_queue"),
    ("Open in the Chapter Workbench", "workbench"),
)
KINDS: frozenset[str] = frozenset(kind for _prefix, kind in KIND_LABELS)


def kind_of(label: str) -> str:
    """The kind a Next Step's *label* names; ``KeyError`` for one not in the table."""
    for prefix, kind in KIND_LABELS:
        if label.startswith(prefix):
            return kind
    raise KeyError(label)


_Row = dict[str, tuple[str, ...]]

#: QUILL: its own commands on what it made. A Word, HTML or EPUB document is read
#: aloud, checked and summarised; Word and HTML can be saved as a Beacon place.
_QUILL: _Row = {
    "html": ("read_aloud", "glow", "summarize", "beacon_place"),
    "docx": ("read_aloud", "glow", "summarize", "beacon_place"),
    "pdf": ("open_quill",),
    "epub": ("read_aloud", "glow", "summarize"),
    "mobi": ("open_quill",),
    "daisy": ("player",),
    "mp3": ("player",),
    "brf": ("braille_view",),
    "offline_html": ("browser_offline",),
}

#: An app with no editor: documents go to QUILL, the accessible HTML to the
#: browser (QUILL and Lite would show its markup), audio to Media Player.
_HAND_OFF: _Row = {
    "html": ("browser_html",),
    "docx": ("open_quill",),
    "pdf": ("open_quill",),
    "epub": ("open_quill",),
    "mobi": ("open_quill",),
    "daisy": ("player",),
    "mp3": ("player",),
    "brf": ("open_quill",),
    "offline_html": ("browser_offline",),
}
#: ...and the same app when only QUILL Lite is installed: EPUB, which Lite cannot
#: read, goes to the person's own ebook reader.
_HAND_OFF_LITE: _Row = {
    **_HAND_OFF,
    "docx": ("open_lite",),
    "pdf": ("open_lite",),
    "epub": ("ebook_reader",),
    "mobi": ("open_lite",),
    "brf": ("open_lite",),
}

WITH_QUILL: dict[str, _Row] = {
    "quill": _QUILL,
    "lite": {
        "html": ("open_lite",),
        "docx": ("open_lite",),
        "pdf": ("open_lite",),
        "epub": ("open_quill",),
        "mobi": ("open_lite",),
        "daisy": ("player",),
        "mp3": ("player",),
        # Lite shows a BRF as plain text; QUILL's braille view reads it by page and cell.
        "brf": ("open_lite", "quill_braille_view"),
        "offline_html": ("browser_offline",),
    },
    # The Player plays in itself ("Play in QUILL Player") and hands the rest on.
    "player": _HAND_OFF,
    "converter": {
        **_HAND_OFF,
        "daisy": ("converter_queue", "player"),
        "mp3": ("converter_queue", "player"),
    },
    "studio": {**_HAND_OFF, "mp3": ("workbench", "player")},
    "cast": _HAND_OFF,
    "social": _HAND_OFF,
    "beacon": _HAND_OFF,
}

#: Only where QUILL Lite is the one editor installed. QUILL has no such case.
LITE_ONLY: dict[str, _Row] = {
    "lite": {
        **WITH_QUILL["lite"],
        "epub": ("ebook_reader",),
        "brf": ("open_lite",),
    },
    "player": _HAND_OFF_LITE,
    "converter": {
        **WITH_QUILL["converter"],
        **{k: _HAND_OFF_LITE[k] for k in ("docx", "pdf", "epub", "mobi", "brf")},
    },
    "studio": {
        **WITH_QUILL["studio"],
        **{k: _HAND_OFF_LITE[k] for k in ("docx", "pdf", "epub", "mobi", "brf")},
    },
    "cast": _HAND_OFF_LITE,
    "social": _HAND_OFF_LITE,
    "beacon": _HAND_OFF_LITE,
}


def expected_kinds(app: str, install: str, format_id: str) -> tuple[str, ...]:
    """The Next Step kinds *app* offers on *format_id*, as the table says."""
    if install == "lite_only" and app in LITE_ONLY:
        return LITE_ONLY[app][format_id]
    return WITH_QUILL[app][format_id]


# -- the enhancements ---------------------------------------------------------

#: What an enhancement is in Scribe: (kind of thing, its id in ``quill.core.scribe.model``).
ENHANCEMENTS: dict[str, tuple[str, str]] = {
    "describe_pictures": ("setting", "add_image_descriptions"),
    "large_print": ("setting", "large_print"),
    "braille_export": ("format", "brf"),
}

#: How each app reaches each enhancement. ``convert_dialog``: its Convert dialog
#: shows every format and setting, so the choice is one tick; ``not_offered``
#: names a written reason in :data:`NOT_OFFERED`. Every app here converts a
#: document and shows that dialog, so none is yet ``not_offered``; the route is
#: a column, not an assumption, so a Next Step that offers one directly (it would
#: re-upload for the settings, which are fixed at upload) is a one-cell change.
ENHANCEMENT_ROUTES: dict[str, dict[str, str]] = {
    app: {name: "convert_dialog" for name in ENHANCEMENTS} for app in APPS
}
NOT_OFFERED: dict[tuple[str, str], str] = {}
ROUTES: frozenset[str] = frozenset({"convert_dialog", "next_step", "not_offered"})

__all__ = [
    "APPS",
    "ENHANCEMENTS",
    "ENHANCEMENT_ROUTES",
    "INSTALLS",
    "KINDS",
    "KIND_LABELS",
    "LITE_ONLY",
    "NOT_OFFERED",
    "ROUTES",
    "WITH_QUILL",
    "expected_kinds",
    "kind_of",
]
