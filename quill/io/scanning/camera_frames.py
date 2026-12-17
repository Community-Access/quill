"""What a camera frame shows, in one spoken sentence (qs.md Part 7.1 and 7.4).

Two looks at a frame, both on a downscaled copy and both wx-free:

- **a page**: the largest four-sided bright outline -- found or not, which
  edges touch the frame, how far it is tilted, whether it is off centre, sharp,
  too dark or catching glare -- and its four corners, for straightening;
- **faces**: where each face is, how big, and whether it is cut off. This is
  face *detection*, never recognition: it finds where a face is, not whose, and
  keeps nothing about it.

Then the pieces that make guidance bearable: one sentence per look, a
``Speaker`` that says a sentence only when it changes and never more than once
every 1.5 seconds, and a ``Steady`` clock that says when a good view has held
still for about a second, for auto-capture.

Frames are analysed and dropped; tests drive everything with drawn frames.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

#: The longest side frames are analysed at.
ANALYSE = 640
#: The outline must cover at least this share of the frame to count as a page.
PAGE_SHARE = 0.12
#: Pixels from the frame's edge within which an outline counts as touching it.
EDGE = 3
#: A page, even one cut off by the picture's edges, is a solid straight-edged
#: shape: its outline fills most of its convex hull (1.0 on every page drawn
#: or held so far). A lit wall, a window or a room seen past the person is a
#: ragged patch (0.56 to 0.64 on a laptop webcam with nothing held up,
#: 2026-12-08), which once became "Page found, top, bottom and right edges cut
#: off" and pulled the guiding tone hard right.
SOLID = 0.8
#: Below this variance of the Laplacian a frame is too blurred to read.
SHARP = 60.0
#: Mean grey below this is too dark.
DARK = 55
#: Share of the page's pixels that are blown-out white, above which there is glare.
GLARE = 0.03
#: A tilt worth correcting, in degrees.
TILT = 6
#: Off centre by more than this share of the frame is worth a move.
OFF_CENTRE = 0.15
#: A face narrower than this share of the frame is small.
SMALL_FACE = 0.18
#: A face wider than this share of the frame is too close for a selfie: it
#: fills the picture and its edges are lost (2026-12-08, with the guiding tone,
#: which says "too close" by loudness and needed the words to match).
LARGE_FACE = 0.55


def downscale(frame: np.ndarray) -> np.ndarray:
    height, width = frame.shape[:2]
    scale = ANALYSE / max(height, width)
    if scale >= 1:
        return frame
    return cv2.resize(
        frame, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA
    )


def preview_of(frame: np.ndarray | None, width: int = 480) -> np.ndarray | None:
    """A small copy of *frame* to show on screen, cheap enough for every frame."""
    if frame is None or frame.shape[1] <= width:
        return frame
    height = max(1, round(frame.shape[0] * width / frame.shape[1]))
    return cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)


def _grey(frame: np.ndarray) -> np.ndarray:
    return frame if frame.ndim == 2 else cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def _region(x: float, y: float) -> str:
    """ "top left", "bottom", "centre" ... for a point given as shares of the frame."""
    row = "top" if y < 1 / 3 else "bottom" if y > 2 / 3 else ""
    col = "left" if x < 1 / 3 else "right" if x > 2 / 3 else ""
    return " ".join(part for part in (row, col) if part) or "centre"


def _join(words: Sequence[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


@dataclass(frozen=True)
class PageView:
    found: bool = False
    cut: tuple[str, ...] = ()
    tilt: int = 0
    move: str = ""  # which way to move the page: "left", "right", "up", "down"
    sharp: bool = True
    dark: bool = False
    glare: str = ""  # where, or ""
    corners: tuple[tuple[float, float], ...] = ()  # four, as shares of the frame

    @property
    def good(self) -> bool:
        return (
            self.found
            and not self.cut
            and abs(self.tilt) < TILT
            and not self.move
            and self.sharp
            and not self.dark
            and not self.glare
        )


def look_at_page(frame: np.ndarray) -> PageView:
    small = downscale(frame)
    grey = _grey(small)
    height, width = grey.shape
    dark = float(grey.mean()) < DARK
    sharp = float(cv2.Laplacian(grey, cv2.CV_64F).var()) >= SHARP
    blurred = cv2.GaussianBlur(grey, (5, 5), 0)
    _threshold, mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Close the gaps lines of print leave, so a page is one outline, not strips.
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    contours, _hierarchy = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return PageView(dark=dark, sharp=sharp)
    outline = max(contours, key=cv2.contourArea)
    if cv2.contourArea(outline) < PAGE_SHARE * width * height:
        return PageView(dark=dark, sharp=sharp)
    hull = cv2.contourArea(cv2.convexHull(outline))
    if hull and cv2.contourArea(outline) / hull < SOLID:
        return PageView(dark=dark, sharp=sharp)  # a ragged bright patch, not a page
    x, y, w, h = cv2.boundingRect(outline)
    cut = tuple(
        edge
        for edge, touching in (
            ("top", y <= EDGE),
            ("bottom", y + h >= height - EDGE),
            ("left", x <= EDGE),
            ("right", x + w >= width - EDGE),
        )
        if touching
    )
    if len(cut) == 4:
        # Bright everywhere: no page against a background to find.
        return PageView(dark=dark, sharp=sharp)
    (_cx, _cy), (_rw, _rh), angle = cv2.minAreaRect(outline)
    tilt = round(angle if angle <= 45 else angle - 90)
    if -45 > tilt or tilt > 45:
        tilt = 0
    centre_x, centre_y = (x + w / 2) / width, (y + h / 2) / height
    move = ""
    if not cut:
        if centre_x > 0.5 + OFF_CENTRE:
            move = "left"
        elif centre_x < 0.5 - OFF_CENTRE:
            move = "right"
        elif centre_y > 0.5 + OFF_CENTRE:
            move = "up"
        elif centre_y < 0.5 - OFF_CENTRE:
            move = "down"
    page_mask = np.zeros_like(grey)
    cv2.drawContours(page_mask, [outline], -1, 255, thickness=cv2.FILLED)
    inside = grey[page_mask > 0]
    glare = ""
    if inside.size:
        bright = (grey >= 252) & (page_mask > 0)
        if bright.sum() / inside.size > GLARE:
            ys, xs = np.nonzero(bright)
            glare = _region(float(xs.mean()) / width, float(ys.mean()) / height)
    corners: tuple[tuple[float, float], ...] = ()
    approx = cv2.approxPolyDP(outline, 0.02 * cv2.arcLength(outline, True), True)
    if len(approx) == 4 and not cut:
        corners = tuple((float(p[0][0]) / width, float(p[0][1]) / height) for p in approx)
    return PageView(True, cut, tilt, move, sharp, dark, glare, corners)


def page_guidance(view: PageView) -> str:
    """The one thing worth saying about this view, most important first."""
    if view.dark:
        return "Too dark."
    if not view.found:
        return "No page found."
    if view.cut:
        plural = "edges" if len(view.cut) > 1 else "edge"
        return f"Page found, {_join(view.cut)} {plural} cut off."
    if view.move:
        return f"Move the page {view.move}."
    if abs(view.tilt) >= TILT:
        return f"Tilted about {abs(view.tilt)} degrees."
    if view.glare:
        return f"Glare at the {view.glare}."
    if not view.sharp:
        return "Hold still."
    return "Page fully in view."


def straighten(frame: np.ndarray, corners: Sequence[tuple[float, float]]) -> np.ndarray | None:
    """The page cut out and squared up from its four corners, or None."""
    if len(corners) != 4:
        return None
    height, width = frame.shape[:2]
    points = np.array([(x * width, y * height) for x, y in corners], dtype=np.float32)
    total = points.sum(axis=1)
    diff = np.diff(points, axis=1).ravel()
    ordered = np.array(
        [
            points[np.argmin(total)],
            points[np.argmin(diff)],
            points[np.argmax(total)],
            points[np.argmax(diff)],
        ],
        dtype=np.float32,
    )
    top_left, top_right, bottom_right, bottom_left = ordered
    out_w = int(
        max(np.linalg.norm(top_right - top_left), np.linalg.norm(bottom_right - bottom_left))
    )
    out_h = int(
        max(np.linalg.norm(bottom_left - top_left), np.linalg.norm(bottom_right - top_right))
    )
    if out_w < 50 or out_h < 50:
        return None
    target = np.array(
        [(0, 0), (out_w - 1, 0), (out_w - 1, out_h - 1), (0, out_h - 1)], dtype=np.float32
    )
    matrix = cv2.getPerspectiveTransform(ordered, target)
    return cv2.warpPerspective(frame, matrix, (out_w, out_h))


# -- faces ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FaceView:
    count: int = 0
    x: float = 0.5  # the face's centre, as shares of the frame
    y: float = 0.5
    size: float = 0.0  # the face's width, as a share of the frame's
    cut: tuple[str, ...] = ()
    dark: bool = False
    sharp: bool = True

    @property
    def good(self) -> bool:
        centred = abs(self.x - 0.5) <= OFF_CENTRE and abs(self.y - 0.45) <= OFF_CENTRE
        return (
            self.count == 1
            and not self.cut
            and SMALL_FACE <= self.size <= LARGE_FACE
            and centred
            and not self.dark
            and self.sharp
        )


def look_at_faces(frame: np.ndarray, detect: Any) -> FaceView:
    """*detect* is a callable taking a BGR frame and returning rows of
    (x, y, w, h, ...) in pixels -- OpenCV's YuNet, or a stand-in in tests."""
    small = downscale(frame)
    grey = _grey(small)
    height, width = grey.shape
    dark = float(grey.mean()) < DARK
    sharp = float(cv2.Laplacian(grey, cv2.CV_64F).var()) >= SHARP / 2
    rows = list(detect(small if small.ndim == 3 else cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)))
    if len(rows) != 1:
        return FaceView(count=len(rows), dark=dark, sharp=sharp)
    x, y, w, h = (float(v) for v in rows[0][:4])
    cut = tuple(
        edge
        for edge, touching in (
            ("top", y <= EDGE),
            ("bottom", y + h >= height - EDGE),
            ("left", x <= EDGE),
            ("right", x + w >= width - EDGE),
        )
        if touching
    )
    return FaceView(1, (x + w / 2) / width, (y + h / 2) / height, w / width, cut, dark, sharp)


#: A camera facing you sees your right on its left: to bring a face that is
#: near the picture's left edge to the middle, move the camera to your right.
_CAMERA_MOVE = {"left": "to your right", "right": "to your left", "top": "up", "bottom": "down"}


def face_guidance(view: FaceView) -> str:
    if view.dark:
        return "Too dark."
    if view.count == 0:
        return "No face in view."
    if view.count > 1:
        return "Two faces in view." if view.count == 2 else f"{view.count} faces in view."
    if view.cut:
        return f"Face is cut off at the {view.cut[0]}."
    if view.size < SMALL_FACE:
        return "Face is small; move closer."
    if view.size > LARGE_FACE:
        return "Too close; move back."
    if view.x < 0.5 - OFF_CENTRE:
        return f"Face near the left of the picture. Move the camera {_CAMERA_MOVE['left']}."
    if view.x > 0.5 + OFF_CENTRE:
        return f"Face near the right of the picture. Move the camera {_CAMERA_MOVE['right']}."
    if view.y < 0.45 - OFF_CENTRE:
        return "Face near the top of the picture. Move the camera up."
    if view.y > 0.45 + OFF_CENTRE:
        return "Face near the bottom of the picture. Move the camera down."
    if not view.sharp:
        return "Hold still."
    return "Face centered."


def closeness(view: PageView | FaceView) -> float:
    """0 to 1: how close the view is to good, for the position tone."""
    if isinstance(view, FaceView):
        if view.count != 1:
            return 0.0
        off = abs(view.x - 0.5) + abs(view.y - 0.45)
        return max(0.0, min(1.0, 1 - off * 1.5)) * (0.5 if view.cut else 1.0)
    if not view.found:
        return 0.0
    score = 1.0 - 0.25 * len(view.cut) - (0.2 if view.move else 0) - min(abs(view.tilt), 30) / 60
    return max(0.0, min(1.0, score))


# -- speaking and steadiness --------------------------------------------------------

#: Said when nothing has been found for a while: how to start, not only what is wrong.
PAGE_HELP = (
    "Nothing that looks like a page yet. Hold the page flat in front of the camera, "
    "about a forearm's length away, in good light. A dark surface behind it helps."
)
FACE_HELP = (
    "No face yet. Hold the camera level with your face, about an arm's length away, and face it."
)


def nothing_in_view(view: PageView | FaceView) -> bool:
    """True when there is light enough to see, and still nothing to guide towards."""
    if view.dark:
        return False  # "Too dark." is the more useful thing to hear
    return view.count == 0 if isinstance(view, FaceView) else not view.found


class EmptyHelp:
    """How to start, said once nothing has been found for *wait* seconds, then
    every *again* seconds while that lasts; anything found starts it over."""

    def __init__(self, wait: float = 4.0, again: float = 15.0) -> None:
        self.wait, self.again = wait, again
        self.since: float | None = None
        self.said: float | None = None

    def next(self, empty: bool, now: float, help_text: str) -> str:
        if not empty:
            self.since = self.said = None
            return ""
        if self.since is None:
            self.since = now
        due = now - self.since >= self.wait if self.said is None else now - self.said >= self.again
        if not due:
            return ""
        self.said = now
        return help_text


class Speaker:
    """Say a sentence only when it changes, and not more than once every *gap* seconds."""

    def __init__(self, gap: float = 1.5) -> None:
        self.gap = gap
        self.said = ""
        self.when = -1e9

    def next(self, sentence: str, now: float) -> str:
        if sentence == self.said or now - self.when < self.gap:
            return ""
        self.said, self.when = sentence, now
        return sentence


class Steady:
    """True once a good view has lasted *hold* seconds without moving much."""

    def __init__(self, hold: float = 1.0, drift: float = 0.03) -> None:
        self.hold, self.drift = hold, drift
        self.since: float | None = None
        self.where: tuple[float, float] | None = None

    def update(self, good: bool, where: tuple[float, float], now: float) -> bool:
        moved = self.where is not None and (
            abs(where[0] - self.where[0]) > self.drift or abs(where[1] - self.where[1]) > self.drift
        )
        self.where = where
        if not good or moved:
            self.since = None if not good else now
            return False
        if self.since is None:
            self.since = now
        return now - self.since >= self.hold

    def reset(self) -> None:
        self.since = None
        self.where = None


def where_of(view: PageView | FaceView) -> tuple[float, float]:
    if isinstance(view, FaceView):
        return view.x, view.y
    if view.corners:
        xs = [c[0] for c in view.corners]
        ys = [c[1] for c in view.corners]
        return sum(xs) / 4, sum(ys) / 4
    return 0.5, 0.5
