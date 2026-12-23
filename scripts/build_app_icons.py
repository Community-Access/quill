"""Generate every QuillVille app icon from one design system.

Why this is a script and not eight committed drawings
-----------------------------------------------------
Before this, **four** of the apps shipped a byte-identical ``.ico`` -- Inkwell,
Audio Studio and Weather all wore Quill Radio's broadcast wave (same SHA-256) --
and two more, Beacon and Social, shipped installers with no icon at all, so they
wore PyInstaller's generic default. On a desktop that means three products
impersonating a fourth in the taskbar, in Alt+Tab, and in the tray, which is
where a tray-resident app lives its whole life. Nobody chose that; it happened
because each new app was scaffolded from the last one and an icon is easy not to
notice.

A generator makes the design system the source of truth, so the next app cannot
inherit somebody else's face by accident: adding one means adding an entry to
:data:`APPS`, and if you do not, ``tests/unit/scripts/test_app_icons.py`` says
so by name.

The system
----------
* **One tile.** Rounded square, corner radius 22% of the edge, full bleed. The
  silhouette is identical across the family, so they read as siblings.
* **One accent.** The family amber, already used by Radio and Cast.
* **One glyph, white, bold.** Two or three shapes at most. Detail that cannot
  survive 16x16 is detail that only exists in a screenshot.
* **Distinct hue *and* value per app.** Not hue alone: a set separated only by
  hue is a set that colour-blind users cannot tell apart. Each background here
  differs from its neighbours in lightness as well.
* **Distinct silhouette per app.** The strongest test is squinting -- if two
  icons blur to the same shape, the colour is doing all the work, and colour is
  the first thing to go at small sizes and for low-vision users.

Everything is drawn at 8x and downsampled with LANCZOS, which is what gives the
edges their antialiasing; PIL's own drawing primitives are hard-edged.

Run
---
    python scripts/build_app_icons.py            # write every app's .ico
    python scripts/build_app_icons.py --check    # fail if any is stale
    python scripts/build_app_icons.py --preview  # also emit 256/16 PNGs

wx-free; Pillow only.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover - the script says so and exits cleanly
    print("Pillow is required: pip install Pillow", file=sys.stderr)
    raise SystemExit(2) from None

#: Draw at this multiple of the final edge, then downsample for clean edges.
SUPERSAMPLE = 8
#: The canvas every glyph is authored against.
CANVAS = 1024
#: Sizes Windows actually asks for, smallest first.
ICON_SIZES: tuple[int, ...] = (16, 24, 32, 48, 64, 128, 256)

#: The family accent. Established by Radio and Cast; kept.
AMBER = (245, 197, 66, 255)
WHITE = (255, 255, 255, 255)


@dataclass(frozen=True)
class App:
    """One product: where its icon lives, its colour, and its glyph."""

    key: str
    ico_path: str
    background: tuple[int, int, int, int]
    #: Why this glyph, in one line -- so the next person changing it knows what
    #: it was trying to say.
    intent: str


def _tile(background: tuple[int, int, int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    drawer = ImageDraw.Draw(image)
    drawer.rounded_rectangle(
        [0, 0, CANVAS - 1, CANVAS - 1], radius=int(CANVAS * 0.22), fill=background
    )
    return image, drawer


# -- the glyphs --------------------------------------------------------------
#
# Each returns a finished 1024x1024 tile. Coordinates are literal on purpose:
# these are drawings, and a drawing expressed as arithmetic is a drawing nobody
# can adjust.


def _radio(background):
    """Broadcast: a source, and waves leaving it. Radio's own, unchanged in
    concept -- it was always the one icon that fitted its app."""
    image, drawer = _tile(background)
    drawer.ellipse([196, 430, 396, 630], fill=WHITE)
    # Two arcs, not three, and thicker with a wider gap: at 16x16 three thin
    # arcs merged into one smear. Fewer, bolder strokes survive the downsample.
    for radius in (300, 470):
        drawer.arc(
            [296 - radius, 530 - radius, 296 + radius, 530 + radius],
            start=-56,
            end=56,
            fill=AMBER,
            width=88,
        )
    return image


def _cast(background):
    """A microphone capsule under two waves: recorded speech, not live air.
    The capsule is what separates it from Radio at a glance."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([420, 452, 604, 828], radius=92, fill=WHITE)
    # Same stroke weight as Radio's arcs -- the two apps are the closest pair in
    # the family, and a thinner line here read as a *different* idea rather than
    # a sibling one.
    for radius in (232, 372):
        drawer.arc(
            [512 - radius, 392 - radius, 512 + radius, 392 + radius],
            start=202,
            end=338,
            fill=AMBER,
            width=84,
        )
    return image


def _converter(background):
    """Two arrows passing in opposite directions: one format becomes another,
    and it goes both ways."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([246, 392, 668, 484], radius=46, fill=WHITE)
    drawer.polygon([(640, 330), (812, 438), (640, 546)], fill=WHITE)
    drawer.rounded_rectangle([356, 560, 778, 652], radius=46, fill=AMBER)
    drawer.polygon([(384, 506), (212, 606), (384, 714)], fill=AMBER)
    return image


def _inkwell(background):
    """A nib dipped into an inkwell: the app is named for the well, and the
    pot is a silhouette nothing else in the family has. Survives 16px, which
    the alternatives (a bare nib, expanding text lines) did not."""
    image, drawer = _tile(background)
    drawer.polygon([(316, 656), (708, 656), (664, 892), (360, 892)], fill=WHITE)
    drawer.rounded_rectangle([292, 606, 732, 682], radius=38, fill=WHITE)
    drawer.polygon([(628, 148), (742, 262), (516, 618), (446, 566)], fill=AMBER)
    drawer.polygon([(516, 618), (446, 566), (452, 660)], fill=AMBER)
    return image


def _studio(background):
    """A waveform: bars of unequal height. Editing audio, not broadcasting it,
    and the only glyph in the set built from repetition."""
    image, drawer = _tile(background)
    # Three bars, not five: five merged into a solid block at 16x16. Wide gaps
    # are what make a waveform read as separate bars rather than as a slab.
    heights = (210, 400, 280)
    for index, half in enumerate(heights):
        left = 286 + index * 190
        colour = AMBER if index == 1 else WHITE
        drawer.rounded_rectangle([left, 512 - half, left + 120, 512 + half], radius=60, fill=colour)
    return image


def _weather(background):
    """Sun behind cloud. The one glyph in the family that is a picture of a
    thing rather than a diagram, because weather is the one app whose subject
    is a thing."""
    image, drawer = _tile(background)
    drawer.ellipse([382, 214, 682, 514], fill=AMBER)
    for angle in range(0, 360, 45):
        radian = math.radians(angle)
        cx, cy = 532, 364
        x1, y1 = cx + math.cos(radian) * 178, cy + math.sin(radian) * 178
        x2, y2 = cx + math.cos(radian) * 240, cy + math.sin(radian) * 240
        drawer.line([(x1, y1), (x2, y2)], fill=AMBER, width=42)
    drawer.ellipse([232, 556, 512, 800], fill=WHITE)
    drawer.ellipse([404, 500, 700, 780], fill=WHITE)
    drawer.rounded_rectangle([256, 654, 796, 806], radius=76, fill=WHITE)
    return image


def _beacon(background):
    """A place-marker with a hole through it. Beacon saves *places within
    things*, and a pin is the one shape in the family with a point -- it cannot
    be confused with anything else here even as a blur."""
    image, drawer = _tile(background)
    drawer.ellipse([300, 196, 724, 620], fill=WHITE)
    drawer.polygon([(370, 552), (654, 552), (512, 872)], fill=WHITE)
    drawer.ellipse([432, 328, 592, 488], fill=background)
    drawer.ellipse([456, 352, 568, 464], fill=AMBER)
    return image


def _social(background):
    """Two speech bubbles, overlapping. Quill Social is feeds and conversations
    from several places at once, which is the overlap; a single bubble would
    say "messaging"."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([196, 236, 700, 596], radius=96, fill=WHITE)
    drawer.polygon([(272, 570), (272, 760), (424, 590)], fill=WHITE)
    drawer.rounded_rectangle([368, 396, 836, 720], radius=88, fill=background)
    drawer.rounded_rectangle([396, 424, 808, 692], radius=76, fill=AMBER)
    drawer.polygon([(736, 666), (736, 838), (600, 686)], fill=AMBER)
    return image


def _quilllite(background):
    """A page with a folded corner and two lines of text. QUILL Lite is one
    document per window, and a page is the one silhouette nothing else in the
    family has -- every other glyph is round, pointed, or built from bars, so
    this is the only one that blurs to a rectangle with a bite out of it.
    Two lines, not four: at 16x16 four merged into a grey block."""
    image, drawer = _tile(background)
    # The page, with the top-right corner cut away.
    drawer.polygon(
        [(280, 168), (626, 168), (768, 310), (768, 856), (280, 856)],
        fill=WHITE,
    )
    # The fold itself, in the tile colour, so the corner reads as turned rather
    # than as a chipped rectangle.
    drawer.polygon([(626, 168), (768, 310), (626, 310)], fill=background)
    # Two lines of writing. Amber, the family accent, and the only colour on the
    # page -- which is what makes it read as *text* and not as a blank sheet.
    for top in (470, 620):
        drawer.rounded_rectangle([364, top, 684, top + 76], radius=38, fill=AMBER)
    return image


def _transcribe(background):
    """A text caret with words arriving at it: speech becoming text where the
    cursor is. The tall I-beam is the one upright, serifed silhouette in the
    family; the two amber lines are the words, the second ending at the caret."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([640, 176, 724, 848], radius=36, fill=WHITE)
    drawer.rounded_rectangle([560, 176, 804, 252], radius=36, fill=WHITE)
    drawer.rounded_rectangle([560, 772, 804, 848], radius=36, fill=WHITE)
    drawer.rounded_rectangle([196, 360, 476, 452], radius=46, fill=AMBER)
    drawer.rounded_rectangle([196, 572, 588, 664], radius=46, fill=AMBER)
    return image


def _quillville(background):
    """Three houses, the middle one taller and amber: a town, which is what
    QuillVille is -- the place every other app lives. Pitched roofs are the one
    silhouette in the family with a skyline; at 16x16 it blurs to a zigzag over
    a block, which nothing else here does. The door is cut in the tile colour so
    the amber house reads as a building rather than as a flag."""
    image, drawer = _tile(background)
    for left in (168, 624):
        drawer.polygon([(left - 28, 580), (left + 116, 436), (left + 260, 580)], fill=WHITE)
        drawer.rectangle([left, 560, left + 232, 820], fill=WHITE)
    # A margin in the tile colour, so the middle house stands in front of its
    # neighbours instead of melting into them.
    drawer.polygon([(332, 476), (512, 224), (692, 476)], fill=background)
    drawer.rectangle([376, 440, 648, 840], fill=background)
    drawer.polygon([(364, 460), (512, 264), (660, 460)], fill=AMBER)
    drawer.rectangle([406, 436, 618, 820], fill=AMBER)
    drawer.rounded_rectangle([478, 672, 546, 836], radius=34, fill=background)
    return image


def _quillpress(background):
    """A page and a publication mark: WordPress publishing as a page."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([220, 132, 804, 892], radius=48, fill=WHITE)
    drawer.rounded_rectangle([300, 236, 724, 292], radius=28, fill=AMBER)
    drawer.rounded_rectangle([300, 342, 724, 398], radius=28, fill=AMBER)
    drawer.rounded_rectangle([300, 448, 596, 504], radius=28, fill=AMBER)
    drawer.polygon([(610, 700), (690, 620), (770, 700), (690, 780)], fill=AMBER)
    return image


def _quillgithub(background):
    """A repository branch: GitHub work split between two ends."""
    image, drawer = _tile(background)
    drawer.ellipse([268, 198, 412, 342], fill=WHITE)
    drawer.ellipse([612, 198, 756, 342], fill=WHITE)
    drawer.ellipse([268, 682, 412, 826], fill=WHITE)
    drawer.ellipse([612, 682, 756, 826], fill=WHITE)
    drawer.line([(340, 342), (340, 682)], fill=AMBER, width=72)
    drawer.line([(684, 342), (684, 682)], fill=AMBER, width=72)
    drawer.line([(340, 512), (684, 512)], fill=AMBER, width=72)
    return image


def _runtime(background):
    """A hub with three spokes to smaller nodes: one shared engine, many apps
    drawing from it. The QuillVille Runtime is the only "app" here that is
    infrastructure, and the only glyph built around connection itself."""
    image, drawer = _tile(background)
    for angle in (90, 210, 330):
        radian = math.radians(angle)
        x = 512 + math.cos(radian) * 300
        y = 512 + math.sin(radian) * 300
        drawer.line([(512, 512), (x, y)], fill=AMBER, width=64)
        drawer.ellipse([x - 108, y - 108, x + 108, y + 108], fill=WHITE)
    drawer.ellipse([368, 368, 656, 656], fill=WHITE)
    drawer.ellipse([440, 440, 584, 584], fill=AMBER)
    return image


def _quillscan(background):
    """A raised flatbed lid above a scanner base."""
    image, drawer = _tile(background)
    drawer.line([(210, 468), (750, 235)], fill=WHITE, width=62)
    drawer.rounded_rectangle([170, 515, 850, 760], radius=55, fill=WHITE)
    drawer.line([(250, 600), (690, 600)], fill=background, width=36)
    return image


def _capture(background):
    """A recording dot between two viewfinder brackets."""
    image, drawer = _tile(background)
    for x, end in ((224, 383), (800, 641)):
        drawer.line([(end, 276), (x, 276), (x, 748), (end, 748)], fill=WHITE, width=70)
    drawer.ellipse((385, 385, 639, 639), fill=AMBER)
    return image


def _player(background):
    """A play triangle over a progress bar with the playhead part-way along:
    listening to something long and knowing where you are in it, which is what
    the Media Player is for. The triangle is the one silhouette in the family
    with a single point facing right; the bar under it keeps it from reading as
    Converter's arrowheads."""
    image, drawer = _tile(background)
    drawer.polygon([(356, 196), (356, 636), (736, 416)], fill=WHITE)
    drawer.rounded_rectangle([196, 744, 828, 820], radius=38, fill=WHITE)
    drawer.rounded_rectangle([196, 744, 540, 820], radius=38, fill=AMBER)
    drawer.ellipse([490, 712, 630, 852], fill=AMBER)
    return image


def _perspectivemeetings(background):
    """A calendar page with one meeting marked in amber: Perspective Meetings
    keeps meeting links on a calendar of their own. Two ring tabs on top make
    it a page that hangs rather than another grid; the one amber square is the
    meeting. Perspective Meetings is released from its own repository, and
    this icon is what QuillVille and its download page show for it."""
    image, drawer = _tile(background)
    drawer.rounded_rectangle([196, 268, 828, 812], radius=72, fill=WHITE)
    drawer.rectangle([196, 404, 828, 444], fill=background)
    for x in (372, 652):
        drawer.rounded_rectangle([x - 40, 176, x + 40, 352], radius=40, fill=AMBER)
    for row in range(2):
        for col in range(3):
            x0, y0 = 262 + col * 176, 500 + row * 160
            fill = AMBER if (row, col) == (1, 1) else background
            drawer.rounded_rectangle([x0, y0, x0 + 148, y0 + 116], radius=24, fill=fill)
    return image


_GLYPHS = {
    "capture": _capture,
    "quillscan": _quillscan,
    "radio": _radio,
    "quillpress": _quillpress,
    "quillgithub": _quillgithub,
    "cast": _cast,
    "converter": _converter,
    "player": _player,
    "inkwell": _inkwell,
    "studio": _studio,
    "weather": _weather,
    "beacon": _beacon,
    "social": _social,
    "quilllite": _quilllite,
    "transcribe": _transcribe,
    "quillville": _quillville,
    "runtime": _runtime,
    "perspectivemeetings": _perspectivemeetings,
}


#: Backgrounds are spread across hue *and* lightness -- see the module
#: docstring on why hue alone is not enough.
APPS: tuple[App, ...] = (
    App(
        "capture",
        "standalone/capture/assets/quill-capture.ico",
        (59, 107, 31, 255),
        "a recording dot between viewfinder brackets",
    ),
    App(
        "quillscan",
        "standalone/quillscan/assets/quill-scan.ico",
        (30, 91, 130, 255),
        "a raised flatbed scanner lid",
    ),
    App(
        "radio",
        "standalone/radio/assets/quill-radio.ico",
        (43, 47, 126, 255),
        "broadcast waves leaving a source",
    ),
    App(
        "quillpress",
        "standalone/quillpress/assets/quill-press.ico",
        (151, 66, 35, 255),
        "a page for WordPress publishing",
    ),
    App(
        "quillgithub",
        "standalone/quillgithub/assets/quill-github.ico",
        (42, 74, 128, 255),
        "a repository branch",
    ),
    App(
        "cast",
        "standalone/cast/assets/quill-cast.ico",
        (18, 102, 94, 255),
        "a microphone capsule under waves",
    ),
    App(
        "converter",
        "standalone/converter/assets/quill-converter.ico",
        (107, 63, 228, 255),
        "two arrows passing in opposite directions",
    ),
    App(
        "player",
        "standalone/player/assets/quill-player.ico",
        (33, 33, 41, 255),
        "a play triangle over a progress bar: a long listen, and where you are in it",
    ),
    App(
        "inkwell",
        "standalone/inkwell/assets/quill-inkwell.ico",
        (168, 69, 42, 255),
        "a nib dipped into an inkwell",
    ),
    App(
        "studio",
        "standalone/studio/assets/quill-audio-studio.ico",
        (55, 71, 79, 255),
        "an audio waveform",
    ),
    App(
        "weather",
        "standalone/weather/assets/quill-weather.ico",
        (30, 136, 199, 255),
        "sun behind cloud",
    ),
    App(
        "beacon",
        "standalone/beacon/assets/quill-beacon.ico",
        (155, 32, 60, 255),
        "a place-marker pin",
    ),
    App(
        "social",
        "standalone/social/assets/quill-social.ico",
        (124, 40, 110, 255),
        "two overlapping speech bubbles",
    ),
    App(
        "quilllite",
        "standalone/quilllite/assets/quill-lite.ico",
        (34, 96, 52, 255),
        "a page with a folded corner and two lines of text",
    ),
    App(
        "transcribe",
        "standalone/transcribe/assets/quill-transcribe.ico",
        (150, 52, 150, 255),
        "a text caret with words arriving at it",
    ),
    App(
        "quillville",
        "standalone/quillville/assets/quillville.ico",
        (14, 138, 98, 255),
        "three houses, the middle one taller: the town every app lives in",
    ),
    App(
        "runtime",
        "standalone/runtime/assets/quillville-runtime.ico",
        (94, 110, 30, 255),
        "a hub with spokes to smaller nodes: one shared engine, many apps",
    ),
    App(
        "perspectivemeetings",
        "docs/site/meetings/perspective-meetings.ico",
        (92, 46, 140, 255),
        "a calendar page with one meeting marked",
    ),
)


def render(app: App) -> Image.Image:
    """The finished 1024x1024 tile for *app*."""
    return _GLYPHS[app.key](app.background)


def write_ico(app: App, root: Path) -> Path:
    """Write *app*'s multi-resolution ``.ico``. Returns the path written."""
    tile = render(app)
    target = root / app.ico_path
    target.parent.mkdir(parents=True, exist_ok=True)
    largest = tile.resize((CANVAS // SUPERSAMPLE * 2, CANVAS // SUPERSAMPLE * 2), Image.LANCZOS)
    largest.save(target, format="ICO", sizes=[(size, size) for size in ICON_SIZES])
    return target


def ico_pixels_match(app: App, target: Path) -> bool:
    """Compare all decoded icon frames, not platform-dependent PNG compression."""
    import io

    largest = render(app).resize(
        (CANVAS // SUPERSAMPLE * 2, CANVAS // SUPERSAMPLE * 2), Image.LANCZOS
    )
    dimensions = {(size, size) for size in ICON_SIZES}
    buffer = io.BytesIO()
    largest.save(buffer, format="ICO", sizes=sorted(dimensions))
    try:
        with Image.open(buffer) as expected, Image.open(target) as actual:
            return (
                actual.format == "ICO"
                and actual.ico.sizes() == dimensions
                and all(
                    actual.ico.getimage(size).convert("RGBA").tobytes()
                    == expected.ico.getimage(size).convert("RGBA").tobytes()
                    for size in dimensions
                )
            )
    except (OSError, ValueError):
        return False


def write_previews(app: App, out_dir: Path) -> None:
    """256px and a magnified 16px, for eyeballing legibility before shipping."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tile = render(app).resize((256, 256), Image.LANCZOS)
    tile.save(out_dir / f"{app.key}_256.png")
    tile.resize((16, 16), Image.LANCZOS).resize((160, 160), Image.NEAREST).save(
        out_dir / f"{app.key}_16.png"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the QuillVille app icons.")
    parser.add_argument("--check", action="store_true", help="fail if any icon is stale")
    parser.add_argument("--preview", action="store_true", help="also write preview PNGs")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    if args.check:
        stale: list[str] = []
        for app in APPS:
            target = root / app.ico_path
            if not target.is_file():
                stale.append(f"{app.ico_path} (missing)")
                continue
            if not ico_pixels_match(app, target):
                stale.append(app.ico_path)
        if stale:
            print("Icons are stale; run python scripts/build_app_icons.py:", file=sys.stderr)
            for name in stale:
                print(f"  {name}", file=sys.stderr)
            return 1
        print(f"App icons: OK ({len(APPS)} up to date).")
        return 0

    for app in APPS:
        written = write_ico(app, root)
        print(f"  {app.key:<10} {written.relative_to(root)}  -- {app.intent}")
        if args.preview:
            write_previews(app, root / "build" / "_icons")
    print(f"Wrote {len(APPS)} app icons.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
