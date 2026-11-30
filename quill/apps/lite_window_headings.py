"""Structure in QUILL Lite: the heading you arrived at, and the list you are in.

QUILL Lite's headings are real in every way that matters to a document and
invisible in the one way that matters to a listener. In rich text they are the
point-size ladder (:mod:`quill.ui.richedit_rtf_surface`); in plain markup they
are Markdown hashes. Neither is a paragraph style, and a Windows edit control
has no way to tell JAWS or NVDA that a paragraph is a heading -- so the reader
says nothing, and a listener arrowing down a document hears a line of text with
no clue that it is a title.

That is squarely GATE-13's "only what the reader cannot know", so QUILL Lite says
it: "Heading 2", once, on arrival. The rules and the latch live in the shared
:mod:`quill.core.structure_announce`, because QUILL announces the same thing the
same way and two copies would drift apart within a release.

**Lists are the second half, and the case for them is even plainer.** A
screen reader in a browser says "list with 5 items", "level 2" and "out of
list", because the browser hands it an ``<ul>`` with a count. An editor hands it
characters. So a listener writing a nested bullet list hears "dash space item"
over and over with nothing to separate the second level from the third but the
number of spaces they can count by ear. The reading is
:mod:`quill.core.list_structure`; the deciding is the same shared announcer, on
the same latch, under a toggle of its own (Ctrl+Alt+F5).

The two toggles are separate on purpose. They answer different questions and
people want different answers: editing a report the heading level is the whole
point, and reorganising an outline the list level is. Folding both into one
switch would mean giving up the half you wanted to keep.

Two suppressions do most of the work here, and both were learned the hard way
from over-announcing:

* **An edit is not an arrival.** Deleting the line above a heading changes which
  line the heading is on, and a naive latch reads that as "you have arrived at a
  heading" and says so in the middle of typing. So a move that follows a change
  in the text only re-latches; it never speaks.
* **Tables ride with the heading switch, as in QUILL** (since 2026-10-25). They
  were left out while cell navigation was QUILL's alone, because announcing the
  edge of a grid the small editor could not navigate advertised something that
  was not there; QUILL Lite has had the table keys since 2026-10-17.
"""

from __future__ import annotations

from typing import Any

from quill.apps.lite_dialogs import choose_heading
from quill.core.heading_levels import heading_level_at, heading_text_at
from quill.core.list_structure import supports_lists
from quill.core.markdown_sections import parse_heading_blocks
from quill.core.structure_announce import (
    StructureAnnouncer,
    describe_heading_arrival,
    heading_first_from,
    point_from_text,
)
from quill.ui.atomic_edit import replace_as_one_undo
from quill.ui.richedit_editing import RICH


class DocumentHeadingsMixin:
    """Heading navigation and caret-move heading cues for :class:`DocumentFrame`."""

    control: Any
    editor: Any
    _announce: Any
    _go_to: Any

    _structure_announcer: StructureAnnouncer | None = None
    _structure_text_length: int | None = None

    def reset_structure_announcer(self) -> None:
        """Forget where the caret was: a new document, or a format switch.

        Called on open and on a mode change so the first position in the new
        document is not announced -- opening a file whose first line is its own
        title should not greet every user with "Heading 1" over the reader's
        own reading of the line.
        """
        self._structure_announcer = StructureAnnouncer()
        self._structure_revision = None

    def _structure_point(self):
        """Where the caret is, structurally, or ``None`` if that is unknowable."""
        try:
            text = self.doc_text.text
            caret = int(self.control.GetInsertionPoint())
        except (AttributeError, RuntimeError):
            return None
        surface = self.markup_surface()
        if self.editor.mode == RICH:
            # The ladder, read from the control's own Text Object Model, so the
            # announcement and the status bar's Heading cell cannot disagree.
            try:
                level = int(self.editor.heading_level_at_caret() or 0)
            except Exception:  # noqa: BLE001 - a TOM failure must not break typing
                level = 0
        elif surface is not None:
            level = heading_level_at(text, caret, markup_kind=surface)
        else:
            # A ``#`` in a shell script, a Python file or an ini is a comment.
            # Announcing "Heading 1" on most lines of a build script is the
            # over-announcement that makes an app tiring to use.
            level = 0
        settings = self.app.settings
        if not bool(getattr(settings, "announce_headings", True)):
            level = 0
        # ``None`` when list cues are off, which is deliberate rather than lazy:
        # it skips the scan as well as the sentence, and it makes switching the
        # cue back on announce the list you are already standing in on the very
        # next keypress instead of staying silent until you leave and return.
        list_markup = (
            surface
            if surface is not None
            and supports_lists(surface)
            and bool(getattr(settings, "announce_lists", True))
            else None
        )
        return point_from_text(
            text,
            caret,
            heading_level=level,
            # The words as well as the level, so the cue can lead with the level
            # and carry the line with it. In rich mode the buffer line *is* the
            # heading's text; in markup it is the line with its marker taken off.
            heading_text=(
                heading_text_at(text, caret, markup_kind=surface or "plain") if level else ""
            ),
            # "Table, 4 rows, 3 columns" on the way in, "Out of table" on the way
            # out -- with the heading switch, as in QUILL, since QUILL Lite has
            # had the table keys to act on it (Navigate > Table) since 2026-10-17.
            include_tables=bool(getattr(settings, "announce_headings", True)),
            list_markup=list_markup,
        )

    def announce_structure_at_caret(self) -> None:
        """Speak the heading the caret has just entered, if it has entered one.

        Fed on every caret move, including the quiet ones: the latch needs every
        position to know which of them is a crossing.
        """
        if self._structure_announcer is None:
            self.reset_structure_announcer()
        announcer = self._structure_announcer
        assert announcer is not None
        point = self._structure_point()
        if point is None:
            return
        if not self._structure_cues_on():
            # Both switched off. The latch is still fed, so switching either back
            # on mid-document announces the next thing you arrive at rather than
            # staying quiet until you happen to leave one and return.
            announcer.sync(point)
            self._structure_revision = self.doc_text.revision
            return
        # The revision, not the length. This ran on every caret move and read
        # the whole buffer to measure it -- twice, counting the sync below --
        # which is the second half of what an arrow key cost in a large file
        # (bad.md V3). The mirror's revision answers the same question ("has the
        # text changed since I last looked?") for nothing, and answers it
        # correctly for an edit that happens to leave the length unchanged,
        # which the old test could not see at all.
        try:
            revision = self.doc_text.revision
        except (AttributeError, RuntimeError):
            return
        edited = self._structure_revision is not None and revision != self._structure_revision
        self._structure_revision = revision
        if edited:
            # The text changed under the caret. Re-latch silently: a line index
            # that moved because a line was deleted is not an arrival.
            announcer.sync(point)
            return
        message = announcer.update(point, heading_first=heading_first_from(self.app.settings))
        if message:
            # Queued unless the phrase already contains the line's own text.
            # Queuing is right for "Heading 2" on its own -- the reader is
            # speaking the line and cutting across it would take away the text
            # the user moved there to hear. It is wrong for "Heading 2,
            # Installing", which *is* that text: there, interrupting is what
            # makes the cue survive a Ctrl+Home, where the reader cancels
            # everything pending and our queued phrase is simply never heard.
            self._announce(message, interrupt=announcer.replaces_reader)

    def _structure_cues_on(self) -> bool:
        """Whether either caret cue is switched on.

        Either, not both: the point built above already zeroes the half that is
        off, so one being on is enough reason to run the latch. Checking for
        both would silence lists whenever headings were off, which is exactly
        the coupling the two separate toggles exist to avoid.
        """
        settings = self.app.settings
        return bool(getattr(settings, "announce_headings", True)) or bool(
            getattr(settings, "announce_lists", True)
        )

    def sync_structure_announcer(self) -> None:
        """Latch the caret's surroundings without speaking.

        For the commands that have already said it themselves -- applying
        Heading 2 announces "Heading 2", and the caret hook that fires a moment
        later must not repeat it.
        """
        if self._structure_announcer is None:
            self.reset_structure_announcer()
        announcer = self._structure_announcer
        assert announcer is not None
        point = self._structure_point()
        if point is not None:
            announcer.sync(point)
            try:
                self._structure_revision = self.doc_text.revision
            except (AttributeError, RuntimeError):
                pass

    def _plain_headings(self) -> list[tuple[int, int, str]]:
        """Markdown headings in a plain-text document, as ``(start, level, title)``.

        The same shape :meth:`RichEditDocument.all_headings` returns for the
        rich ladder, so heading navigation and the headings list take one code
        path in both modes. Parsed by
        :func:`~quill.core.markdown_sections.parse_heading_blocks`, which knows
        to skip a ``#`` inside a fenced code block -- a plain regex does not,
        and a shell comment in a code sample is not a heading.
        """
        surface = self.markup_surface()
        if surface is None:
            return []
        blocks = parse_heading_blocks(self.doc_text.text, surface)
        return [(block.start, block.level, block.title) for block in blocks]

    def _navigate_heading(self, *, reverse: bool) -> None:
        # Plain text has headings too -- they are Markdown hashes rather than
        # the point-size ladder. Refusing here told a listener the document had
        # no structure when the very next command (Alt+Shift+Right) would
        # happily change a heading's level.
        if self.editor.mode != RICH:
            self._navigate_plain_heading(reverse=reverse)
            return
        found = self.editor.next_heading(self.control.GetInsertionPoint(), reverse=reverse)
        if found is None:
            self._announce("No previous heading" if reverse else "No next heading")
            return
        start, level = found
        self._go_to(start)
        # The level *and* the text: the level alone says what shape the document
        # is, not where in it the caret has landed.
        self._announce(describe_heading_arrival(level, self.editor.paragraph_text_at(start)))
        # Latch the arrival, as the plain path does: the caret hook fires on key
        # release and would otherwise say the same heading a second time.
        self.sync_structure_announcer()

    def cmd_next_heading(self) -> None:
        self._navigate_heading(reverse=False)

    def cmd_previous_heading(self) -> None:
        self._navigate_heading(reverse=True)

    def _navigate_plain_heading(self, *, reverse: bool) -> None:
        """Next / previous Markdown heading, announced exactly as the rich one."""
        caret = self.control.GetInsertionPoint()
        headings = self._plain_headings()
        candidates = (
            [h for h in reversed(headings) if h[0] < caret]
            if reverse
            else [h for h in headings if h[0] > caret]
        )
        if not candidates:
            self._announce("No previous heading" if reverse else "No next heading")
            return
        start, level, title = candidates[0]
        self._go_to(start)
        # The level *and* the text, for the same reason the rich path gives both.
        self._announce(describe_heading_arrival(level, title))
        self.sync_structure_announcer()

    def _organize_rich_headings(self, organize: Any) -> None:
        """The rich half of :meth:`cmd_heading_organizer`.

        Separate only because the two halves have nothing in common past the
        dialog: one hands a string in and puts a string back, the other hands
        the control in and lets formatted ranges move inside it.
        """
        from quill.ui.richedit_rtf_surface import RichEditRtfError

        if not self.editor.rtf_available():
            self._announce("The Heading Organizer needs the Windows Rich Edit control")
            return
        try:
            changed = organize(
                self,
                wrapper=self.editor,
                text=self.control.GetValue(),
                say=self._announce,
                warn_duplicate_h1=bool(
                    getattr(self.app.settings, "heading_organizer_warn_duplicate_h1", False)
                ),
            )
        except RichEditRtfError as exc:
            self._announce(str(exc))
            return
        if not changed:
            return
        self.doc_text.invalidate()
        self._set_modified(True)
        self.reset_structure_announcer()
        # Latched, like the markup path: the caret is inside a heading whose
        # level may have changed, and the hook that fires next must not read it
        # out on top of the sentence below.
        self.sync_structure_announcer()
        self._touch_status()
        # The markup path's wording, not a second phrasing of it. One outcome
        # said two ways is how a listener starts wondering whether the two
        # branches did two different things.
        self._announce("Applied heading organizer changes")

    def cmd_heading_organizer(self) -> None:
        """Ctrl+Alt+Shift+O: every heading in one list, reordered with arrows.

        QUILL Lite could already list headings and already move a section up or
        down; what it could not do was see both at once. Restructuring with four
        separate commands means holding the shape of the document in your head
        while you change it, because nothing reads the result back -- and in the
        organizer the list *is* the shape (bad.md P2.13, Tier 2).

        The window is :mod:`quill.ui.heading_organizer_dialog`, shared with
        QUILL rather than written a second time -- and since 2026-09-22 shared
        with **rich text** as well. It used to refuse there, on the grounds that
        a rich heading is a point size on a run and reordering it means moving a
        formatted range rather than a line. That was true about the mechanism
        and wrong about the conclusion: those documents have headings, the list
        was already there, and the answer was to move formatted ranges
        (:mod:`quill.ui.heading_organizer_rich`), not to withhold the window.
        """
        from quill.ui.heading_organizer_dialog import (
            ORGANIZER_KINDS,
            organize_headings,
            organize_rich_headings,
        )

        if self.editor.mode == RICH:
            self._organize_rich_headings(organize_rich_headings)
            return
        surface = self.markup_surface()
        if surface not in ORGANIZER_KINDS:
            self._announce("The Heading Organizer needs a Markdown or HTML document")
            return
        transformed = organize_headings(
            self,
            markup_kind=surface,
            text=self.control.GetValue(),
            say=self._announce,
            warn_duplicate_h1=bool(
                getattr(self.app.settings, "heading_organizer_warn_duplicate_h1", False)
            ),
        )
        if transformed is None:
            return
        # One Replace over the whole document, which is one undo step: the
        # organizer's changes are a single edit as far as the person is
        # concerned, and Ctrl+Z should treat them that way.
        replace_as_one_undo(self.control, 0, self.control.GetLastPosition(), transformed)
        self.doc_text.invalidate()
        self._set_modified(True)
        self.reset_structure_announcer()
        self.sync_structure_announcer()
        self._touch_status()
        self._announce("Applied heading organizer changes")

    def all_document_headings(self) -> list[tuple[int, int, str]]:
        """Every heading as ``(start, level, title)``, whichever kind of document.

        One accessor rather than the ``if RICH`` every caller was writing: the
        headings list had it, the Go To dialog needs it, and the two asking the
        question differently is how one of them ends up blind in half the
        documents somebody opens (bad.md R13 was that, from the other end).
        """
        if self.editor.mode == RICH:
            return list(self.editor.all_headings())
        return self._plain_headings()

    def cmd_list_headings(self) -> None:
        if self.editor.mode != RICH:
            headings = self._plain_headings()
            if not headings:
                self._announce("No headings in this document")
                return
            target = choose_heading(self, headings)
            if target is None:
                self.control.SetFocus()
                return
            self._go_to(target)
            self.sync_structure_announcer()
            return
        headings = self.editor.all_headings()
        if not headings:
            self._announce("No headings in this document")
            return
        target = choose_heading(self, headings)
        if target is None:
            self.control.SetFocus()
            return
        self._go_to(target)
        self.sync_structure_announcer()

    def cmd_toggle_list_announcements(self) -> None:
        """Ctrl+Alt+F5: stop (or resume) saying what list the caret is in.

        Its own switch rather than a share of the heading one, because the two
        answer different questions. Reorganising an outline, the level is the
        work; proof-reading the same file, it is a phrase between you and every
        item. Ctrl+Alt+F4 was the obvious neighbour to Ctrl+Alt+F3 and was passed
        over deliberately: a finger that misses the Control key on a chord you
        press this often finds Alt+F4, and the cost of that is the document.

        The message names the consequence rather than the state, as its sibling
        does -- "Lists will not be announced" beats "off", which leaves you
        working out what was off and what it did.
        """
        settings = self.app.settings
        settings.announce_lists = not getattr(settings, "announce_lists", True)
        self.app._queue_settings_save()
        if settings.announce_lists:
            self.sync_structure_announcer()
            self._announce("Lists announced as you enter them")
        else:
            self._announce("Lists will not be announced")

    def cmd_toggle_heading_announcements(self) -> None:
        """Ctrl+Alt+F3: stop (or resume) saying "Heading 2" on arrival.

        A toggle rather than a buried preference because it is a decision per
        document and per task. Editing a report, the level is the whole point;
        reading a file *as text*, it is one sentence between you and the line.

        The message names the consequence rather than the state -- "Headings
        will not be announced" beats "off", which leaves you working out what
        was off and what it did.
        """
        settings = self.app.settings
        settings.announce_headings = not settings.announce_headings
        self.app._queue_settings_save()
        if settings.announce_headings:
            self.sync_structure_announcer()
            self._announce("Headings announced on arrival")
        else:
            self._announce("Headings will not be announced")
