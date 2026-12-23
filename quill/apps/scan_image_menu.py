"""QUILL Scan's Image menu: everything that changes the current page's picture.

It started from a user report that cropping a picture in Scan was hard to find:
Crop lived three levels down at Page > Arrange, with no key, and the best tools
were inside a dialog under the same submenu. The menu bar now has a top-level
**Image** menu (Alt+M, because the AI menu owns Alt+I), right after Page, the
way Paint and most picture viewers have one, and **every row has a key of its
own** (wv.md Q2, the owner's answer). Page > Arrange keeps page order only.

Two commands are new here and need the page's picture history:

* **Undo image change** takes back the last picture change on this page --
  a rotation, a flip, a crop, a clean-up, a replaced picture or a revert -- as
  many steps as the page keeps (:data:`MAX_IMAGE_STEPS`). A picture change that
  makes a new working copy also stays on Ctrl+Z's arrangement history, as it
  always has; whichever undoes it first takes it off both, so one change is
  never undone twice.
* **Revert to original image** goes back to the page as scanned, after asking
  (wv.md Q3), and reads it again. The original is never at risk: every picture
  change writes a new working copy and ``ScanPage.image`` is never written, the
  same way Rescan "retains" it. Revert is undoable too.
"""

import wx

from quill.apps.scan_image_cleanup import ScanImageCleanup
from quill.io.scanning.document import WorkingImageUndo
from quill.ui.dialog_contract import show_message_box

#: How many picture changes one page can undo, newest first.
MAX_IMAGE_STEPS = 32

REVERT_QUESTION = (
    "Revert this page to the image as scanned? Your corrections to this picture are "
    "discarded. Undo image change, Alt+Shift+Z, brings them back."
)

#: (key, label) of every Image menu row, in menu order; ``None`` is a separator.
#: Keys are Scan's own (APP keys, rule 7) and were checked free in Scan: the
#: menu tests fail on any chord claimed twice in the menu bar.
IMAGE_ROWS = (
    ("crop_page", "&Crop...\tCtrl+Shift+X"),
    ("straighten", "S&traighten\tCtrl+Shift+T"),
    None,
    ("left", "Rotate &left\tCtrl+Shift+L"),
    ("right", "Rotate &right\tCtrl+Shift+R"),
    ("half", "Rotate &180 degrees\tCtrl+Shift+U"),
    ("flip_horizontal", "Flip &horizontal\tCtrl+Shift+H"),
    ("flip_vertical", "Flip &vertical\tCtrl+Shift+J"),
    None,
    ("correct_image", "Clean u&p image...\tCtrl+Shift+I"),
    ("split_book", "Split &book spread...\tCtrl+Shift+K"),
    ("replace_page", "Replace image from &file...\tCtrl+Shift+F"),
    None,
    ("undo_image", "Un&do image change\tAlt+Shift+Z"),
    ("revert_image", "Revert to &original image...\tCtrl+Shift+F12"),
)

#: The command keys of the rows above.
IMAGE_KEYS = tuple(row[0] for row in IMAGE_ROWS if row is not None)


class ScanImageMenu(ScanImageCleanup):
    image_steps = None  # page_id -> [undo, ...], oldest first; made on first use

    def image_menu_rows(self):
        """The Image menu, as ``ScanMenus.menu_table`` rows."""
        actions = {
            "crop_page": self.choose_crop,
            "straighten": self.straighten,
            "left": lambda: self.rotate_image("left"),
            "right": lambda: self.rotate_image("right"),
            "half": lambda: self.rotate_image("half"),
            "flip_horizontal": lambda: self.flip_image("horizontal"),
            "flip_vertical": lambda: self.flip_image("vertical"),
            "correct_image": self.correct_image,
            "split_book": self.split_book_spread,
            "replace_page": lambda: self.assembly_import(True),
            "undo_image": self.undo_image_change,
            "revert_image": self.revert_to_original,
        }
        return [None if row is None else (row[0], row[1], actions[row[0]]) for row in IMAGE_ROWS]

    def image_states(self):
        page_ready = self.current is not None and not self.busy
        states = dict.fromkeys(IMAGE_KEYS, page_ready)
        states["undo_image"] = page_ready and self.image_change_to_undo(self.current)
        states["revert_image"] = page_ready and image_changed(self.current)
        return states

    # -- history ----------------------------------------------------------- #

    def image_step(self, page, revert, *, arrangement=True):
        """Keep *revert* as *page*'s newest picture change; return its undo.

        With *arrangement* (a change that made a new working copy) the undo is
        what Ctrl+Z's arrangement history keeps too, and running it from either
        place takes it off both.
        """
        if self.image_steps is None:
            self.image_steps = {}
        steps = self.image_steps.setdefault(page.page_id, [])

        def undo():
            if undo in steps:
                steps.remove(undo)
            self.move_history = tuple(
                entry for entry in getattr(self, "move_history", ()) if entry is not undo
            )
            revert()

        steps.append(undo)
        del steps[:-MAX_IMAGE_STEPS]
        return undo

    def image_change_to_undo(self, page):
        steps = (self.image_steps or {}).get(page.page_id, ())
        return bool(steps or page.history or page.image_undo)

    def undo_image_change(self):
        page = self.current
        if page is None or self.busy:
            return
        steps = (self.image_steps or {}).get(page.page_id, [])
        if steps:
            steps[-1]()
        elif page.image_undo is not None:
            # A session reopened from disk keeps the last working image only.
            self.restore_working_image(page, page.image_undo)
        elif page.history:
            self.turn_page("undo")
        else:
            self.say("This page's picture has not changed, so there is nothing to undo.")
        self.update()

    # -- the commands ------------------------------------------------------ #

    def rotate_image(self, action):
        page = self.current
        if page is None or self.busy:
            return
        before = page.turns
        self.turn_page(action)
        if page.turns != before:
            self.image_step(page, lambda: self.turn_page("undo"), arrangement=False)
        self.update()

    def flip_image(self, axis):
        from quill.io.scanning.image_correction import CorrectionOptions

        page = self.current
        if page is None or self.busy:
            return
        self.correct_working_image(
            page,
            CorrectionOptions(inversion="off", flip=axis),
            f"Picture flipped {axis}ly. Read this page again for its text, "
            "or press Alt+Shift+Z to undo the flip.",
        )

    def straighten(self):
        from quill.io.scanning.image_correction import CorrectionOptions

        page = self.current
        if page is None or self.busy:
            return
        self.correct_working_image(
            page,
            CorrectionOptions(inversion="off", deskew=True),
            "Picture straightened. Read this page again for text from the straight page, "
            "or press Alt+Shift+Z to undo it.",
        )

    def revert_to_original(self):
        """Back to the page as scanned, after asking; then read it again."""
        page = self.current
        if page is None or self.busy:
            return
        if not image_changed(page):
            self.say("This page already shows the image as scanned.")
            return
        answer = show_message_box(
            REVERT_QUESTION,
            "Revert to original image",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer != wx.YES:
            return
        previous, old = page.image_undo, WorkingImageUndo.of(page)
        self.remember(
            self.image_step(page, lambda: self.restore_working_image(page, old, previous))
        )
        page.image_undo = old
        page.replacement, page.geometry = None, None
        page.turns, page.history, page.candidate, page.problem = 0, (), None, ""
        page.text_image_stale = bool(page.corrected or page.reading)
        page.reading, page.comparison = None, []
        page.mail_review = page.table_review = None
        page.table_review_stale = False
        self.unsaved = True
        self.redraw_pages(page)
        # The text is read again from the original; your own edits are kept
        # beside the new reading (Read > Use the second reading), never replaced.
        self.recognize_page(
            page,
            retry=True,
            lead="Reverted to the image as scanned. Alt+Shift+Z undoes it. ",
        )


def image_changed(page):
    """Whether *page*'s picture differs from the scan: a working copy or a turn."""
    return page is not None and (page.replacement is not None or bool(page.turns))
