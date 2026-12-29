"""What the shared editing-tool windows are for: the F1 help's closing paragraph.

Paste Copied Files, the saved replace jobs, the fill-in form and the blog
windows (WriteFreely, Micropub, Ghost) are shared by QUILL and QUILL Lite
(``quill/ui/paste_file.py``, ``quill/ui/replace_jobs*.py``,
``quill/ui/fill_in_dialog.py``, ``quill/ui/writefreely_*.py``,
``quill/ui/micropub_*.py``), so their purposes are written once, here, and
merged into QUILL Lite's catalogue (:mod:`quill.core.lite_surface_help`) with the
project-task windows -- whose gate (GATE-LITE-HELP) scans those modules -- and
listed in its ``SHARED_WITH_QUILL``, so QUILL's F1 reads the same paragraph.
Keyed by window title, as every catalogue in the family is; the same wording
rules: one to three sentences, to the listener, no key tours.

wx-free.
"""

from __future__ import annotations

from quill.core.ai.conversation_surface_help import CONVERSATION_PURPOSES
from quill.core.project_surface_help import PROJECT_PURPOSES

__all__ = ["EDITOR_TOOL_PURPOSES", "SHARED_TOOL_PURPOSES"]

EDITOR_TOOL_PURPOSES: dict[str, str] = {
    "Paste Copied Files": (
        "Choose what goes in for the files you copied in File Explorer: each "
        "file's text, read the way the editor opens it, or each file's full path. "
        "Files that are too large or are not text are left out and named."
    ),
    "Run Replace Job": (
        "Your saved find-and-replace jobs. Enter runs the one you are on, every "
        "step in order, on the selection or the whole document, as one change "
        "that Control Z takes back."
    ),
    "Manage Replace Jobs": (
        "Make, edit, rename and delete saved replace jobs. Every change is kept "
        "when this window closes."
    ),
    "Edit Replace Job": (
        "A replace job's name and its steps, in the order they run. Each step "
        "runs on the result of the one before."
    ),
    "Replace Step": (
        "One find-and-replace step: what to find, what it becomes, and whether "
        "to read it as a regular expression or match capital letters."
    ),
    "Fill In": (
        "This text asks for something before it goes in. Fill in each box or "
        "choose from each list, then press Enter; Escape puts nothing in."
    ),
    # The abbreviation windows QUILL, QUILL Lite and Quill Inkwell share
    # (quill/ui/abbreviation_*.py, quill/ui/quick_insert_dialog.py).
    "Insert Variable": (
        "Name the part of the expansion you are inserting, such as what a box is "
        "called or how far from today a date starts. Each box starts with a "
        "suggestion; Insert puts it in the expansion at the caret."
    ),
    "Programs": (
        "The programs this abbreviation, or every abbreviation in a group, expands "
        "in: type a name or pick one that is running, then Add. An empty list means "
        "every program. Quill Inkwell honours it when it types into other programs."
    ),
    "Abbreviation Groups": (
        "Every group, which is the Category you give an abbreviation, with whether it "
        "is on and where it works. Space turns a whole group off or on without "
        "deleting anything; Programs sets where every entry in it works. Conflicts "
        "lists every trigger two abbreviations share, or that starts another."
    ),
    "Import Abbreviations": (
        "Choose where to import from: any supported file, a Quill Inkwell or QUILL "
        "backup, one of the listed programs, or Microsoft Word's AutoCorrect list. "
        "A program marked needs a sample file cannot be imported yet, and says why. "
        "Nothing changes until you press Import on the preview."
    ),
    "Import Preview": (
        "What the import will do before it does it: the summary first, then every "
        "entry left out and why, and every trigger you already have. Choose the group "
        "they go into and what to do about a trigger you already use, then Import. "
        "Undo Last Import in Manage Abbreviations takes it all back in one step."
    ),
    "Review Before Typing": (
        "The abbreviation you chose, exactly as it will be typed: dates worked out, "
        "and keys, waits and the cursor said in brackets. Insert types it, asking any "
        "questions first; Back returns to the list with nothing typed."
    ),
    # WriteFreely publishing, Tools > Share in both editors (quill/ui/writefreely_*).
    "Sign In to WriteFreely": (
        "Sign in to Write.as or your own WriteFreely instance, once. QUILL keeps "
        "only the sign-in the instance gives back, never your password, and Sign "
        "Out forgets it."
    ),
    "Publish to WriteFreely": (
        "Send this document as a post: check its title, then choose one of your "
        "blogs to publish it for readers now, or Drafts to keep it where only you "
        "can see it. Nothing is sent until you press Publish or Save Draft."
    ),
    "WriteFreely Post": (
        "Where the post went and its address. Copy Link puts the address on the "
        "clipboard; Open in Browser shows the post."
    ),
    # Micropub publishing, Tools > Share in both editors (quill/ui/micropub_*).
    "Sign In to Micro.blog or Micropub": (
        "Sign in to Micro.blog or your own IndieWeb site, once: paste an app token, "
        "or approve QUILL in your browser. QUILL saves the token, never a "
        "password, and Sign Out forgets it."
    ),
    "Publish to Micro.blog or Micropub": (
        "Send this document as a post: check its title, then choose a blog to "
        "publish it on now, or its drafts to keep it where only you can see it. "
        "Nothing is sent until you press Publish or Save Draft."
    ),
    "Micropub Post": (
        "Where the post went and its address, and whether a draft stayed a draft. "
        "Copy Link puts the address on the clipboard; Open in Browser shows the post."
    ),
    # Ghost publishing, Tools > Share in both editors (quill/ui/ghost_*).
    "Sign In to Ghost": (
        "Sign in to your Ghost site, once: its address and an Admin API key from a "
        "custom integration in Ghost Admin. QUILL saves the key, never a "
        "password, and Sign Out forgets it."
    ),
    "Publish to Ghost": (
        "Send this document as a post: check its title, then choose to publish it "
        "now, or to keep it as a draft only you can see. Nothing is sent until you "
        "press Publish or Save Draft."
    ),
    "Ghost Post": (
        "Where the post went and its address: the post itself, or for a draft its "
        "place in Ghost's editor. Copy Link puts the address on the clipboard; Open "
        "in Browser opens it."
    ),
}

#: Every shared window purpose QUILL Lite's catalogue merges in.
SHARED_TOOL_PURPOSES: dict[str, str] = {
    **PROJECT_PURPOSES,
    **EDITOR_TOOL_PURPOSES,
    **CONVERSATION_PURPOSES,
}
