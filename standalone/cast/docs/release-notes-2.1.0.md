# QUILL Cast 2.1.0 release notes

QUILL Cast 2.1.0 combines independently editable interface profiles (Simple includes chapters), public podcast Collections, safe local collection episode playback and manual queue, optional manual metadata synchronization, and consistent episode transcription. The normal Cast library and existing Radio/QUILL readers remain independent of restricted collection memberships.

## Mark Episodes (Windows wxPython 4.4+)

On Windows with wxPython 4.4 or newer, use **Mark Episodes...** on an ordinary episode list (under More Actions in a compact profile). Tab into the native checkbox list, move with arrows, and press Space to check or clear any episode, even nonadjacent episodes. Filter by title or podcast; hidden checks are retained. Check All Shown, Clear All and Invert Shown operate explicitly, and the read-only summary lists every checked episode. Choose Apply to select, add to a manual playlist (including a new one), queue, download, copy downloaded files or mark played/unplayed. Cancel changes nothing. If the library list changes and a checked episode no longer resolves, Cast refuses the action. Smart Playlist show rules and Move Podcasts also offer native checkable lists on the same verified platform. Guarded Collections, ordinary playlist navigation and normal playback remain unchanged. Older wxPython and other platforms keep existing selection controls. The combined source review uses wxPython 4.4; it is not a published update.

## Play Checked Chapters

Press Ctrl+Alt+Shift+F5 on a fully downloaded supported episode. Choose any
non-contiguous chapters, finish the current chapter or start the checked set
now, then pause without advancing at the last checked chapter.

## Carry My Place Between Machines opens again

In Cast 2.0.0 and 2.0.1, Tools > Carry My Place Between Machines
(Ctrl+Alt+F10) failed before its window opened, and could close Cast. It opens
now. Places and settings already saved are not changed.

## A newer toolkit, and two fixes

- QUILL Cast is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close QUILL Cast from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.
