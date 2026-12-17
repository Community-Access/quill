"""What the Camera window writes in words: after a picture, for the log, for Check this PC.

Split from ``scan_camera`` under GATE-11. Pure functions over the views
``camera_frames`` makes, so the tests hold every case without a window.
"""

from __future__ import annotations

from quill.io.scanning.camera_devices import ROUTE_NAMES

__all__ = ["opened_sentence", "quality_note", "selfie_caption", "view_summary"]


def quality_note(view, face):
    """What Scan saw in the picture it took, from that frame's own measurements.

    Follows "Selfie taken" or "Page taken", and stays in the guidance box until
    the view changes, so it can be read again. No AI, nothing sent anywhere.
    """
    if view is None:
        return ""
    worries, glare = [], ""
    if getattr(view, "dark", False):
        worries.append("a little dark")
    if not getattr(view, "sharp", True):
        worries.append("a little blurred")
    if face:
        if getattr(view, "count", 1) != 1:
            return " No single face was in view, so check it."
        if view.cut:
            worries.append("cut off at the " + " and ".join(view.cut))
    else:
        if not getattr(view, "found", False):
            return " No page was found in it, so it is the whole picture."
        if view.glare:
            glare = f" There is glare at the {view.glare}."
    if worries:
        return " It may be " + " and ".join(worries) + "." + glare
    if glare:
        return glare
    return " Face centred, well lit and sharp." if face else " Page whole, well lit and sharp."


def view_summary(view):
    """A short, private description of a view for the log: where, how big, how good.

    Positions and sizes only, as shares of the picture; never the picture itself.
    """
    if view is None:
        return "no view"
    parts = [f"good={bool(view.good)}"]
    if hasattr(view, "size"):  # a face
        parts.append(f"faces={view.count}")
        if view.count == 1:
            parts.append(f"x={view.x:.2f} y={view.y:.2f} size={view.size:.2f}")
    else:
        parts.append(f"page={view.found}")
        if view.tilt:
            parts.append(f"tilt={view.tilt}")
        if view.glare:
            parts.append(f"glare={view.glare}")
    if view.cut:
        parts.append("cut=" + "+".join(view.cut))
    if view.dark:
        parts.append("dark")
    if not view.sharp:
        parts.append("blurred")
    return " ".join(parts)


def selfie_caption(path, view, when):
    """The line a selfie's page holds in the main window, where a page's text goes.

    A selfie has nothing on it to read, so without this its page was blank. One
    fact a line, so the arrow keys read them one at a time::

        Selfie
        8 December 2026, 1:30 PM
        Face centred, well lit and sharp.
        Saved in Pictures, Selfies, as Selfie 2026-12-08 13-30-59.jpg
        Ctrl+D describes it.
    """
    hour = when.strftime("%I:%M %p").lstrip("0")
    lines = ["Selfie", f"{when.day} {when:%B %Y}, {hour}"]
    note = quality_note(view, face=True).strip()
    if note:
        lines.append(note)
    lines += [f"Saved in Pictures, Selfies, as {path.name}", "Ctrl+D describes it."]
    return "\n".join(lines)


def opened_sentence(name, opened):
    """For Check this PC: "Integrated Webcam (last opened through DirectShow, 1920 by 1080)"."""
    if not opened or opened.get("route") not in ROUTE_NAMES:
        return f"{name} (not opened yet)"
    size = ""
    if opened.get("width") and opened.get("height"):
        size = f", {opened['width']} by {opened['height']}"
    return f"{name} (last opened through {ROUTE_NAMES[opened['route']]}{size})"
