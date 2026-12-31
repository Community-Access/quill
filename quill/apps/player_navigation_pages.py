"""Create presentation-only chapter and bookmark pages on demand."""

from __future__ import annotations

import wx

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_listbox_activation
from quill.ui.spoken_name import set_spoken_name


def add_navigation_pages(self, notebook, *, defer=False):
    self._chapter_page = wx.Panel(notebook)
    self._chapter_page.SetName("Chapters")
    self._chapter_tree = None
    notebook.AddPage(self._chapter_page, "Chapters")
    self._bookmark_page = wx.Panel(notebook)
    self._bookmark_page.SetName("Bookmarks")
    self._bookmarks_list = None
    notebook.AddPage(self._bookmark_page, "Bookmarks")
    if not defer:
        ensure_chapter_tree(self)
        ensure_bookmark_list(self)


def ensure_chapter_tree(self):
    if self._chapter_tree is not None:
        return
    ch_page = self._chapter_page
    ch_sizer = wx.BoxSizer(wx.VERTICAL)
    self._chapter_tree = wx.TreeCtrl(
        ch_page,
        name="Chapters",
        style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_SINGLE,
    )
    set_accessible_name(self._chapter_tree, "Chapters")
    set_spoken_name(self._chapter_tree, "Chapters")
    self._chapter_tree.SetHelpText(
        "The book's table of contents. Enter on a heading jumps playback "
        "there -- a seek within the current file, or the right section "
        "file of a multi-file book. DAISY books keep their heading "
        "levels; flat MP3 or M4B chapters are a single level."
    )
    self._chapter_root = self._chapter_tree.AddRoot("Chapters")
    self._chapter_tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._on_chapter_activate)
    ch_sizer.Add(self._chapter_tree, 1, wx.EXPAND | wx.ALL, 6)
    ch_page.SetSizer(ch_sizer)
    ch_page.Layout()


def ensure_bookmark_list(self):
    if self._bookmarks_list is not None:
        return
    bm_page = self._bookmark_page
    bm_sizer = wx.BoxSizer(wx.VERTICAL)
    self._bookmarks_list = wx.ListBox(bm_page, name="Bookmarks")
    set_accessible_name(self._bookmarks_list, "Bookmarks")
    set_spoken_name(self._bookmarks_list, "Bookmarks")
    self._bookmarks_list.SetHelpText(
        "Your bookmarks in this book, each with its note and position. "
        "Enter jumps playback to the highlighted bookmark; a bookmark "
        "with a note is read aloud when playback reaches it again."
    )
    apply_listbox_activation(self._bookmarks_list, self._on_bookmark_activate)
    bm_sizer.Add(self._bookmarks_list, 1, wx.EXPAND | wx.ALL, 6)
    bm_row = wx.BoxSizer(wx.HORIZONTAL)
    self._add_bm_btn = wx.Button(bm_page, label="Add Book&mark")
    self._add_bm_btn.SetHelpText(
        "Drop a bookmark here. Add Bookmark with Note (Bookmarks menu, "
        "Ctrl+Shift+B) adds words to it."
    )
    self._remove_bm_btn = wx.Button(bm_page, label="Remove Boo&kmark")
    self._remove_bm_btn.SetHelpText(
        "Delete the highlighted bookmark from this book; the audio and your place stay."
    )
    self._add_bm_btn.Bind(wx.EVT_BUTTON, self._on_add_bookmark)
    self._remove_bm_btn.Bind(wx.EVT_BUTTON, self._on_remove_bookmark)
    bm_row.Add(self._add_bm_btn, 0, wx.RIGHT, 6)
    bm_row.Add(self._remove_bm_btn, 0)
    bm_sizer.Add(bm_row, 0, wx.ALL, 6)
    bm_page.SetSizer(bm_sizer)
    bm_page.Layout()
