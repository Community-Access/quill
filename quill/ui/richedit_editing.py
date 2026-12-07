"""Document-scale editing on top of :class:`~quill.ui.richedit_rtf_surface.QuillRichEdit`.

QUILL's own editor never needed these: it owns one rich surface per tab, in one
text mode, themed by the notebook around it. A *document* window -- one file,
one window, switchable between plain and rich, themed by itself -- needs five
more things from the same native control, and every one of them is a Rich Edit
message or a TOM call rather than anything wx can express:

* **Text mode.** ``EM_SETTEXTMODE`` puts RICHEDIT50W into ``TM_PLAINTEXT`` so it
  behaves like Notepad (one font, paste arrives as plain text) or
  ``TM_RICHTEXT`` so it behaves like WordPad. The control must be empty when the
  mode changes, which is the caller's job and is why the setter says so.
* **Word wrap.** ``EM_SETTARGETDEVICE`` with ``lParam`` 1 turns wrapping off;
  wx has no portable spelling of that for a control that already exists.
* **View colours and zoom.** ``EM_SETBKGNDCOLOR`` and ``EM_SETZOOM``, so a dark
  theme and a text-size control work on the *view* without rewriting a single
  run's point size -- which matters because run point sizes *are* the heading
  ladder, and zooming by editing them would silently re-level every heading.
* **Whole-document recolour.** A theme is presentation, not document content, so
  a themed foreground is applied to the whole story and reset to ``tomAutoColor``
  before every save. Undo is suspended around it: switching theme must never
  land in the user's undo history.
* **Heading enumeration.** :meth:`RichEditDocument.all_headings` reads the same
  size-and-bold ladder :func:`heading_level_for_font` defines, so a headings list
  and heading navigation cannot disagree about what a heading is.

Kept out of ``richedit_rtf_surface`` deliberately: that module is the editor's
surface contract, every document tab in QUILL is built on it, and it sits at its
size budget. This is an *extension* -- a subclass and a factory, no duplicated
plumbing -- so the repository still holds exactly one TOM path, one RTF
reader/writer, and one heading ladder.

Everything Windows/COM is guarded exactly as the base module guards it: this
module imports on every platform, and each capability degrades to a no-op or a
clear :class:`RichEditRtfError` rather than taking the editor down.
"""

from __future__ import annotations

from typing import Any

from quill.ui.richedit_neutral_class import apply_if_wanted
from quill.ui.richedit_rtf_surface import (
    _MAX_HEADING_SCAN_PARAGRAPHS,
    _TOM_AVAILABLE,
    _TOM_FALSE,
    _TOM_TOGGLE,
    _TOM_UNIT_PARAGRAPH,
    BODY_POINT_SIZE,
    QuillRichEdit,
    RichEditRtfError,
    _get_text_document,
    _one_undo_step,
    heading_level_for_font,
)
from quill.ui.richedit_structure import RichEditStructureMixin

__all__ = [
    "LINE_SPACING_DOUBLE",
    "LINE_SPACING_ONE_AND_A_HALF",
    "LINE_SPACING_SINGLE",
    "PLAIN",
    "RICH",
    "RichEditDocument",
    "create_richedit_document",
]

#: The two modes a one-document window can be in.
PLAIN = "plain"
RICH = "rich"

_WM_USER = 0x0400
_EM_SETTEXTMODE = _WM_USER + 89
_EM_GETTEXTMODE = _WM_USER + 90
_EM_SETTARGETDEVICE = _WM_USER + 72
_EM_SETBKGNDCOLOR = _WM_USER + 67
_EM_SETZOOM = _WM_USER + 225

# EM_SETTEXTMODE flags (richedit.h). Multi-level undo and multi-codepage are set
# with either mode: without them the control collapses a paste and the typing
# after it into one undo step, and mishandles non-Latin text on load.
_TM_PLAINTEXT = 1
_TM_RICHTEXT = 2
_TM_MULTILEVELUNDO = 8
_TM_MULTICODEPAGE = 32

# tom.h, for the parts of the object model the base surface has no use for.
_TOM_UNIT_STORY = 6

#: ``tomSelOvertype`` from tom.h: the bit ``ITextSelection.Flags`` carries when
#: typing will overwrite. The control keeps it accurate whoever changed the
#: mode, which is why nothing here needs to mirror it any more.
_TOM_SEL_OVERTYPE = 4
_TOM_AUTOCOLOR = -9999997
_TOM_SUSPEND = -9999995
_TOM_RESUME = -9999994

#: ``ITextPara.ListType`` (tom.h). Three of them, since 2026-09-16: no list, a
#: bullet, and arabic numerals. The numbered one was left out on the argument
#: that "numbered lists need a numbering format and a start value to be worth
#: anything" -- which is true of a list *manager* and not of the thing WordPad
#: puts on Ctrl+Shift+L. ``tomListNumberAsArabic`` is exactly that thing: the
#: control numbers the paragraphs, renumbers them when you insert one, and stops
#: when you leave the list. Both editors reach it (bad.md P1.5, R1).
_TOM_LIST_NONE = 0
_TOM_LIST_BULLET = 1
_TOM_LIST_NUMBERED = 2

#: The three, named, in the order Ctrl+Shift+L rings through them.
LIST_STYLE_VALUES: dict[str, int] = {
    "none": _TOM_LIST_NONE,
    "bullet": _TOM_LIST_BULLET,
    "numbered": _TOM_LIST_NUMBERED,
}

#: ``ITextPara.SetLineSpacing`` rules (tom.h). The three WordPad offers, on the
#: three chords WordPad uses (Ctrl+1, Ctrl+5, Ctrl+2).
LINE_SPACING_SINGLE = 0
LINE_SPACING_ONE_AND_A_HALF = 1
LINE_SPACING_DOUBLE = 2

#: Point sizes Grow Font and Shrink Font step through, so the steps land on
#: sizes people recognise instead of drifting one point at a time. WordPad's own
#: ladder, plus the heading ladder's sizes so growing a heading stays on it.
_FONT_SIZE_LADDER: tuple[float, ...] = (
    8.0,
    9.0,
    10.0,
    11.0,
    12.0,
    14.0,
    16.0,
    18.0,
    20.0,
    22.0,
    24.0,
    26.0,
    28.0,
    36.0,
    48.0,
    72.0,
)


def _send(hwnd: int, message: int, wparam: int = 0, lparam: int = 0) -> int:
    """``SendMessageW`` to the control, or 0 with no handle / off Windows."""
    if not (_TOM_AVAILABLE and hwnd):
        return 0
    try:
        from quill.ui.richedit_rtf_surface import _SendMessageW

        return int(_SendMessageW(hwnd, message, wparam, lparam))
    except Exception:  # noqa: BLE001 - a control message must never raise
        return 0


#: Overtype. RICHEDIT50W implements insert-versus-overwrite itself and toggles
#: it on VK_INSERT. There is no message to set the mode and none to read it
#: back, so the only way to move the control is to hand it the key it already
#: listens for, and the only way to *know* the mode is to mirror it.
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_VK_INSERT = 0x2D


def _colorref(red: int, green: int, blue: int) -> int:
    """A Win32 ``COLORREF`` (0x00BBGGRR) from three 0-255 channels."""
    return (int(red) & 0xFF) | ((int(green) & 0xFF) << 8) | ((int(blue) & 0xFF) << 16)


class RichEditDocument(RichEditStructureMixin, QuillRichEdit):
    """A :class:`QuillRichEdit` that also owns its mode, its view, and its theme."""

    def __init__(self, surface: Any, mode: str = PLAIN) -> None:
        super().__init__(surface)
        #: The mode the *document* is in. :meth:`current_text_mode` reports what
        #: the control actually answers, which is how a probe tells them apart.
        self.mode = RICH if mode == RICH else PLAIN

    # -- overtype ----------------------------------------------------------- #

    def overtype_active(self) -> bool | None:
        """Whether typing will overwrite. ``None`` when the control cannot say.

        Reported as "insert and typeover are being reversed on me -- the status
        bar shows insert when it is overwrite and vice versa". The status bar was
        reading a **mirror**: a flag this side of the wall, flipped by whichever
        routes into the control somebody had thought of. Every route that was not
        thought of -- a screen reader passing the Insert key through in its own
        way, a key repeat, anything reaching the control without going past the
        flag -- leaves the mirror describing a mode the control is not in. And a
        mirror that is wrong is wrong in *both* directions at once, which is
        exactly what "reversed" describes.

        The mirror existed because :meth:`toggle_overtype` says the control "will
        not report which mode it is in". That is not true, and this is the
        method that proves it: ``ITextSelection.Flags`` carries ``tomSelOvertype``
        and the control keeps it accurate whoever changed the mode. Measured on
        the live RICHEDIT50W -- false while inserting, true after one toggle,
        false again after another.

        So nothing needs to guess any more. Asking costs one COM call on a
        status refresh that already reads the document, and it cannot disagree
        with the control because it *is* the control.

        ``None`` rather than ``False`` where there is no native control: "I
        cannot tell" and "it is inserting" are different answers, and a status
        cell that turns the first into the second is the misreporting this
        method exists to end.
        """
        if not self.rtf_available():
            return None
        try:
            document = _get_text_document(self.hwnd())
            return bool(int(document.Selection.Flags) & _TOM_SEL_OVERTYPE)
        except Exception:  # noqa: BLE001 - a readback must never break a keypress
            return None

    def toggle_overtype(self) -> bool:
        """Flip the control between inserting and overwriting, and say whether it took.

        Here rather than in either product because neither may own it alone:
        QUILL binds ``view.toggle_overwrite_mode``, QUILL Lite
        ``cmd_toggle_overwrite``, and both render the mode in a status cell.
        Until 2026-09-09 QUILL's command flipped a display flag and told the
        control nothing at all, so the cell could read "Overwrite" while typing
        still inserted -- the worst shape a bug can take in this product, a
        status readout that misreports what typing is about to do to somebody
        who cannot check by looking. One implementation, called by both, is what
        keeps that from being re-invented differently twice.

        Verified on the live RICHEDIT50W: typing after one call overwrites, and
        a second call restores insert. The control will not report which mode it
        is in, so every caller keeps a mirror -- and every other route that
        reaches the control, notably the Insert key it answers on its own, has
        to move that mirror too.

        Returns ``False`` when there is no native control to tell -- off Windows,
        or the plain ``wx.TextCtrl`` fallback -- so a caller can decline to
        announce a change it did not make.
        """
        hwnd = self.hwnd()
        if not (_TOM_AVAILABLE and hwnd):
            return False
        try:
            from quill.ui.richedit_rtf_surface import _SendMessageW

            _SendMessageW(hwnd, _WM_KEYDOWN, _VK_INSERT, 0)
            _SendMessageW(hwnd, _WM_KEYUP, _VK_INSERT, 0)
        except Exception:  # noqa: BLE001 - the caller's mirror stays honest
            return False
        return True

    # -- text mode ---------------------------------------------------------- #

    def set_text_mode(self, mode: str) -> None:
        """Record the document's mode; the *control* stays in rich text mode.

        ``EM_SETTEXTMODE`` is refused by the control unless the document is
        empty, so the caller saves the text, calls this, and puts the text back.
        Off Windows the control is a stock ``wx.TextCtrl`` with one mode, and
        this records the intent without changing anything.

        **``TM_PLAINTEXT`` is never sent, and that is a bug fix rather than an
        oversight.** In plain-text mode RICHEDIT50W does not treat the position
        after a trailing line break as a line of its own: type "This is a
        test.", press Enter, and the control answers ``EM_LINEFROMCHAR`` with
        the *previous* line. A screen reader asks the control which line the
        caret is on, so JAWS said "This is a test." where it should have said
        "blank" -- on every empty line at the end of every plain text document,
        which in a Notepad replacement is most of them. Measured on wxWidgets
        3.3.3 / RICHEDIT50W: plain-text mode reports row 0, rich-text mode and
        an untouched control both report row 1 and an empty line. There is
        nothing to correct after the fact, either: the control puts the caret at
        its own reported end of text and still calls that the line above.

        Nothing is lost by staying in rich text mode. ``mode`` is the
        *document's* kind and still decides everything that matters -- which
        commands the Format menu allows, what a save writes, what the status bar
        says -- and a plain document pastes as plain text
        (:meth:`~quill.apps.lite_window_commands.DocumentCommandsMixin.cmd_paste`)
        so it cannot pick up formatting it would then silently drop.
        """
        self.mode = RICH if mode == RICH else PLAIN
        _send(
            self.hwnd(),
            _EM_SETTEXTMODE,
            _TM_RICHTEXT | _TM_MULTILEVELUNDO | _TM_MULTICODEPAGE,
            0,
        )

    def current_text_mode(self) -> str:
        """What the control says its mode is: ``plain``, ``rich`` or ``unknown``."""
        value = _send(self.hwnd(), _EM_GETTEXTMODE)
        if value & _TM_PLAINTEXT:
            return PLAIN
        if value & _TM_RICHTEXT:
            return RICH
        return "unknown"

    # -- view: wrap, background, zoom --------------------------------------- #

    def set_word_wrap(self, wrap: bool) -> None:
        """Wrap to the window (``lParam`` 0) or never wrap (``lParam`` 1)."""
        _send(self.hwnd(), _EM_SETTARGETDEVICE, 0, 0 if wrap else 1)

    def set_background_color(self, red: int, green: int, blue: int) -> None:
        """Paint the control's background. ``wParam`` 0 means "use my colour"."""
        _send(self.hwnd(), _EM_SETBKGNDCOLOR, 0, _colorref(red, green, blue))

    def set_zoom(self, numerator: float, denominator: float) -> None:
        """Scale the *view* by ``numerator/denominator``; ``0, 0`` restores 100%.

        Used in rich mode so a text-size control enlarges the document without
        touching any run's point size -- the sizes are the heading ladder, and
        rewriting them would re-level every heading in the document.
        """
        if numerator <= 0 or denominator <= 0:
            _send(self.hwnd(), _EM_SETZOOM, 0, 0)
            return
        _send(
            self.hwnd(),
            _EM_SETZOOM,
            int(round(numerator * 100)),
            int(round(denominator * 100)),
        )

    # -- theme -------------------------------------------------------------- #

    def set_document_color(self, rgb: tuple[int, int, int] | None) -> None:
        """Colour every run in the story, or reset to automatic when *rgb* is None.

        A theme is presentation, so it is applied across the whole story and
        removed again (``tomAutoColor``) before a save -- a dark theme must never
        leak light grey text into somebody's file. Undo is suspended around the
        change, because a theme switch is not an edit and has no business in the
        undo history.
        """
        document = _get_text_document(self.hwnd())
        try:
            try:
                document.Undo(_TOM_SUSPEND)
            except Exception:  # noqa: BLE001 - suspending undo is best effort
                pass
            story = document.Range(0, 0)
            story.Expand(_TOM_UNIT_STORY)
            if rgb is None:
                story.Font.ForeColor = _TOM_AUTOCOLOR
                self._theme_colorref = None
            else:
                story.Font.ForeColor = _colorref(*rgb)
                self._theme_colorref = _colorref(*rgb)
        except Exception as exc:  # noqa: BLE001 - map COM failure to our error
            raise RichEditRtfError(f"Could not recolour the document: {exc}") from exc
        finally:
            try:
                document.Undo(_TOM_RESUME)
            except Exception:  # noqa: BLE001
                pass

    # -- formatting readback ------------------------------------------------ #

    def clear_formatting(self) -> None:
        """Put the selection back to plain body text -- Word's Normal style.

        Asked for directly: "we also need a normal text command ... something
        like Word's Ctrl+Shift+N to set text to normal mode in an RTF
        document." There was no way back. Every formatting command in a rich
        document was a *toggle* or a *set*: bold off needed you to know bold was
        on, a twenty-point run needed the size ladder walked back down by hand,
        and a colour, a highlight or a list had no "none" at all. For somebody
        who cannot glance at the page to see what is still applied, one key
        meaning "whatever is on this, take it off" is not a convenience -- it is
        the only reliable way to know what the text now looks like.

        Character formatting and paragraph formatting both, which is what Word's
        Normal style does and what a person means by "make this normal": bold,
        italic, underline and strikethrough off; the size back to the ladder's
        body size; colour and highlight back to automatic; left aligned, single
        spaced, and out of any list.

        The **face is deliberately left alone**. A document's typeface is part
        of the document rather than a stray attribute, and a command that
        silently retyped somebody's Georgia into Segoe UI would be an edit
        nobody asked for -- Editor Font is where a face is chosen.

        One undo step, because the user did one thing (bad.md R14): nine
        assignments as nine undo entries would take nine Ctrl+Z presses to walk
        back through, each landing on a state nobody ever chose.
        """
        try:
            with _one_undo_step(self.hwnd()):
                font = self._selection().Font
                for attr in ("Bold", "Italic", "Underline", "StrikeThrough"):
                    try:
                        setattr(font, attr, _TOM_FALSE)
                    except Exception:  # noqa: BLE001 - an older control may lack one
                        continue
                font.Size = BODY_POINT_SIZE
                font.ForeColor = _TOM_AUTOCOLOR
                try:
                    font.BackColor = _TOM_AUTOCOLOR
                except Exception:  # noqa: BLE001 - highlight is not on every build
                    pass
                # The three paragraph resets go through the methods the menu
                # commands use, so "normal" cannot come to mean something
                # different from what Align Left and Single Spacing mean.
                self.set_alignment("left")
                self.set_line_spacing(LINE_SPACING_SINGLE)
                self.set_list_style("none")
        except RichEditRtfError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RichEditRtfError(f"Could not return the text to normal: {exc}") from exc

    def toggle_font_attr(self, attr: str) -> bool:
        """Toggle ``Bold``/``Italic``/``Underline`` and report the resulting state.

        The base surface's ``apply_bold`` and friends toggle without answering,
        which is right for a toolbar that re-reads the caret afterwards. A window
        that *speaks* the outcome ("Bold on") needs the answer in the same
        breath, so what it announces is the state the control ended in rather
        than the state the caller assumed.
        """
        self._apply_font(attr, _TOM_TOGGLE)
        try:
            return int(getattr(self._selection().Font, attr) or 0) != 0
        except RichEditRtfError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RichEditRtfError(f"Could not read {attr} back: {exc}") from exc

    def set_alignment_justify(self) -> None:
        """Justify the paragraph. ``set_alignment("justify")`` by another name.

        Present so the command layer never has to know the vocabulary string,
        and so justify sits beside the other three alignments at this level
        rather than being the one that goes through a different door.
        """
        self.set_alignment("justify")

    def set_list_style(self, style: str) -> None:
        """Make the selected paragraphs a bulleted list, a numbered one, or neither.

        ``ITextPara.ListType``, which is how a rich document holds a list: the
        control draws the marker, renumbers when a paragraph is inserted, and
        stops at the end of the run. That is why nothing here writes characters
        into the text -- a bullet you can select and delete is not a list.
        """
        value = LIST_STYLE_VALUES.get(style)
        if value is None:
            raise RichEditRtfError(f"Unknown list style: {style}")
        try:
            span = self._selection().Duplicate
            span.Expand(_TOM_UNIT_PARAGRAPH)
            span.Para.ListType = value
        except RichEditRtfError:
            raise
        except Exception as exc:  # noqa: BLE001 - map COM failure to our error
            raise RichEditRtfError(f"Could not change the list: {exc}") from exc

    def list_style_at_caret(self) -> str:
        """``"none"``, ``"bullet"`` or ``"numbered"`` at the caret. Never raises."""
        try:
            para = self._format_range().Duplicate
            para.Expand(_TOM_UNIT_PARAGRAPH)
            value = int(para.Para.ListType or 0)
        except Exception:  # noqa: BLE001 - a readback must never break a keypress
            return "none"
        for name, number in LIST_STYLE_VALUES.items():
            if number == value:
                return name
        return "none"

    def set_bullets(self, enabled: bool) -> None:
        """Turn a bullet list on or off. :meth:`set_list_style` by another name.

        Kept because QUILL's rich bullet command calls it, and because "make
        this a bulleted list" is a thing a caller legitimately means.
        """
        self.set_list_style("bullet" if enabled else "none")

    def bullets_at_caret(self) -> bool:
        """True when the caret is in a bulleted paragraph. Never raises."""
        return self.list_style_at_caret() == "bullet"

    def set_line_spacing(self, rule: int) -> None:
        """Single, one-and-a-half or double spacing on the selected paragraphs.

        ``ITextPara.SetLineSpacing(rule, spacing)``. The three rules here ignore
        the second argument, so it is passed as 0; the rules that do use it
        (at-least, exactly, multiple) are not offered.
        """
        try:
            span = self._selection().Duplicate
            span.Expand(_TOM_UNIT_PARAGRAPH)
            span.Para.SetLineSpacing(int(rule), 0.0)
        except RichEditRtfError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RichEditRtfError(f"Could not set the line spacing: {exc}") from exc

    def step_font_size(self, *, larger: bool) -> float:
        """Move the selection one step along the size ladder; returns the new size.

        A ladder rather than plus-or-minus-one point, because stepping by a
        point takes eight presses to get anywhere and lands on sizes nobody
        chose. The ladder includes the heading sizes, so growing a heading stays
        on the heading ladder rather than falling off it.
        """
        try:
            font = self._selection().Font
            current = float(getattr(font, "Size", 0) or 0) or 11.0
            if larger:
                nxt = next((s for s in _FONT_SIZE_LADDER if s > current + 0.01), current)
            else:
                nxt = next((s for s in reversed(_FONT_SIZE_LADDER) if s < current - 0.01), current)
            font.Size = nxt
            return float(nxt)
        except RichEditRtfError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RichEditRtfError(f"Could not change the font size: {exc}") from exc

    def heading_level_at_caret(self) -> int | None:
        """The heading level the caret is in, or ``None``. Never raises."""
        try:
            font = self._format_range().Font
            return heading_level_for_font(
                float(getattr(font, "Size", 0) or 0), int(getattr(font, "Bold", 0) or 0) != 0
            )
        except Exception:  # noqa: BLE001 - a readback must never break a keypress
            return None

    def all_headings(self) -> list[tuple[int, int, str]]:
        """Every heading as ``(start_offset, level, text)``, in document order.

        The same ladder :meth:`next_heading` walks, read in one pass, so a
        headings list and Next Heading cannot disagree. Best effort: an empty (or
        partial) list off Windows or on any TOM error, never an exception.
        """
        if not self.rtf_available():
            return []
        results: list[tuple[int, int, str]] = []
        try:
            document = _get_text_document(self.hwnd())
            probe = document.Range(0, 0)
            probe.StartOf(_TOM_UNIT_PARAGRAPH, 0)
            for _ in range(_MAX_HEADING_SCAN_PARAGRAPHS):
                para = probe.Duplicate
                para.Expand(_TOM_UNIT_PARAGRAPH)
                font = para.Font
                level = heading_level_for_font(
                    float(getattr(font, "Size", 0) or 0), int(getattr(font, "Bold", 0) or 0) != 0
                )
                if level is not None:
                    text = str(para.Text or "").strip()
                    if text:
                        results.append((int(para.Start), level, text))
                if int(probe.Move(_TOM_UNIT_PARAGRAPH, 1)) == 0:
                    break
        except Exception:  # noqa: BLE001 - enumeration is best effort
            return results
        return results

    def paragraph_text_at(self, offset: int) -> str:
        """The text of the paragraph containing *offset* ("" on any failure).

        What heading navigation speaks once it has moved: the level alone
        ("Heading 2") tells a listener the shape of the document but not where in
        it they have landed.
        """
        try:
            document = _get_text_document(self.hwnd())
            para = document.Range(int(offset), int(offset))
            para.Expand(_TOM_UNIT_PARAGRAPH)
            return str(para.Text or "").strip()
        except Exception:  # noqa: BLE001 - a readback must never break a keypress
            return ""


def create_richedit_document(wx_module: Any, parent: Any, style: int, mode: str = PLAIN) -> Any:
    """Build a document-scale Rich Edit surface wrapped in :class:`RichEditDocument`.

    Mirrors :func:`~quill.ui.richedit_rtf_surface.create_richedit_rtf` -- the same
    control, the same fallback, the same ``surface_kind`` tag -- and additionally
    puts the control into *mode* before returning it. The wrapper is attached at
    ``quill_richedit``, exactly where the base factory puts it, so anything that
    already talks to a QUILL rich surface talks to this one unchanged.
    """
    from quill.ui.richedit_rtf_surface import SURFACE_KIND

    try:
        surface = wx_module.TextCtrl(
            parent, style=style | wx_module.TE_RICH2 | wx_module.TE_NOHIDESEL
        )
    except Exception:  # noqa: BLE001 - hosting is best effort; fall back to wx
        surface = wx_module.TextCtrl(parent, style=style)
    try:
        apply_if_wanted(surface)  # experiment: a class JAWS does not special-case
        surface.surface_kind = SURFACE_KIND
        wrapper = RichEditDocument(surface, mode)
        surface.quill_richedit = wrapper
        wrapper.set_text_mode(mode)
    except Exception:  # noqa: BLE001 - tagging is best effort; the control works
        pass
    return surface
