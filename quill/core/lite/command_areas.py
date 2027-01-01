"""Which QUILL Lite commands belong to which switchable area, and what that hides.

Split out of :mod:`quill.core.lite.commands` under GATE-11. The table there is
the menu bar; this is the *other* question about every row -- whether Tools >
Customize Features can take it away -- and the two have different shapes: the
table is one long literal, and this is three small maps plus the tidying that
has to happen once rows start disappearing from it.

Turning an area off removes its commands from the menus, from the keyboard, and
from the Command Palette -- not just from the menus. A key that still fires for
a feature somebody has switched off is the feature not being off.

Two granularities, because that is how the areas actually fall: some are a whole
menu or submenu (Format is rich text; Edit > Lines is the line tools), and some
are a handful of items scattered through menus that stay (printing, bookmarks,
the editor font).

Submenu *titles* need no entry of their own. A submenu whose rows have all gone
is dropped along with the row that names it (see :func:`visible_commands`), so a
title cannot outlive its contents.
"""

from __future__ import annotations

from collections.abc import Callable

from quill.core.app_launcher import is_app_released
from quill.core.lite.commands import _MENU_ORDER, COMMANDS, SUBMENU_SEP, CommandRow

__all__ = ["COMMAND_AREA", "MENU_AREA", "area_for", "visible_commands"]


# ---------------------------------------------------------------------- #
# Which commands belong to which switchable area
# ---------------------------------------------------------------------- #
#
# Turning an area off in Tools > Customize Features removes its commands from the
# menus, from the keyboard, and from the Command Palette -- not just from the
# menus. A key that still fires for a feature somebody has switched off is the
# feature not being off.
#
# Two granularities, because that is how the areas actually fall: some are a
# whole menu or submenu (Format is rich text; Edit > Lines is the line tools),
# and some are a handful of items scattered through menus that stay (printing,
# bookmarks, the editor font).
#
# Submenu *titles* need no entry of their own. A submenu whose rows have all
# gone is dropped along with the row that names it (see visible_commands), so
# the title cannot outlive its contents.

#: Menus and submenus that belong entirely to one area.
MENU_AREA: dict[str, str] = {
    "F&ormat": "rich_text",
    # Spelled out rather than inherited from the parent: a submenu's rows are
    # looked up by their *own* path, so a submenu left out of this map is a
    # submenu no switch can reach -- which is how Structure survived rich text
    # being turned off, offering to promote headings a plain text document
    # cannot have.
    "F&ormat|Structur&e": "rich_text",
    "F&ormat|&Headings": "rich_text",
    "F&ormat|Line Spacin&g": "rich_text",
    # Not "&Tools" as a whole: since the line work moved to Edit > Lines, what
    # is left directly in Tools is Preferences and Customize Features, which
    # must never be switchable -- switching off the menu that contains the
    # switch is a door that locks from the inside.
    "&Edit|&Lines": "tools",
    "&Tools|&Change Case": "tools",
    "&Edit|Clip&board": "clipboard",
    "&Tools|&Spelling": "spelling",
    # The whole submenu, so switching the area off takes the keys and the
    # Command Palette entries with it and not merely the menu rows. A chord that
    # still fires for a feature somebody has switched off is the feature not
    # being off -- and for this one that would mean a network call they declined.
    "&Tools|&AI": "hosted_ai",
    "&Tools|&AI|Accounts and &Usage": "hosted_ai",
    "&Tools|&AI|Des&cribe": "hosted_ai",
    # The AI dictionary rides with the AI area: every row is a request on the
    # listener's own key or plan, and a row that still fired with AI switched
    # off would be the feature not being off.
    "&Tools|Dictionar&y": "hosted_ai",
    # Both rows, so switching dictation off takes Ctrl+F11 with it: a key that
    # still opened the microphone would be the feature not being off.
    "&Tools|&Dictation": "dictation",
    "&Edit|Selectio&n": "selection",
    # The half of Find that answers "how many" and "where else". Find, Find
    # Next and Replace are in Edit itself and are not switchable: an editor
    # that cannot find is not a small editor.
    "&Edit|&Matches": "matches",
    # Scribe for Documents (PRD 8.2): the whole submenu, so its rows leave the
    # palette too; an off area sends nothing anywhere.
    "&File|Scri&be for Documents": "scribe",
    # Four areas that were in every profile until 2026-12-31, when Notepad still
    # kept half the menus it promises to leave out.
    "&Tools|Share (&V)": "share",
    "&Navigate|&Table": "tables",
    "&Navigate|&Code": "code_tools",
    "&View|&Problems": "code_tools",
    "&Tools|Inline &Notes": "notes",
    "&Navigate|&Highlighted Passages": "notes",
    "&Edit|Replace &Jobs": "matches",
}

#: Individual handlers whose area is not their menu's.
COMMAND_AREA: dict[str, str] = {
    # Payments are their own area, off until turned on, as QUILL's Form Payments
    # feature is (UX review item 35: QUILL Lite may never be ahead of QUILL).
    "cmd_scribe_window": "scribe",  # Window > Conversions on This Computer
    "cmd_page_setup": "printing",
    "cmd_print": "printing",
    # With the rest of the spelling submenu, which is one switchable area.
    "cmd_misspelling_list": "spelling",
    # In the Tools menu, its own area: Look Up (the dictionary without AI),
    # the thesaurus and the word summary it speaks.
    "cmd_look_up": "dictionary",
    "cmd_thesaurus": "dictionary",
    "cmd_word_summary": "dictionary",
    "cmd_next_heading": "headings",
    "cmd_previous_heading": "headings",
    "cmd_list_headings": "headings",
    "cmd_set_bookmark": "bookmarks",
    "cmd_list_bookmarks": "bookmarks",
    "cmd_next_bookmark": "bookmarks",
    "cmd_previous_bookmark": "bookmarks",
    "cmd_clear_bookmarks": "bookmarks",
    "cmd_set_temp_bookmark": "bookmarks",
    "cmd_go_to_temp_bookmark": "bookmarks",
    "cmd_paste_from_tray": "clipboard",
    "cmd_copy_to_tray": "clipboard",
    "cmd_copy_to_tray_slot": "clipboard",
    "cmd_clear_copy_tray": "clipboard",
    "cmd_collect_selection": "clipboard",
    "cmd_clipboard_collector": "clipboard",
    "cmd_paste_collected": "clipboard",
    "cmd_clear_collected": "clipboard",
    "cmd_remember_clip": "clipboard",
    "cmd_paste_clip": "clipboard",
    # In the Tools menu, but its own area: somebody can keep the tools and drop
    # expansion, or the other way round. The Expand Abbreviations *switch* has
    # no area at all, deliberately -- a switch that disappears with the thing it
    # switches can only ever be moved one way.
    "cmd_manage_abbreviations": "abbreviations",
    # The corrections are the Autocorrect area's, like the rules that use them.
    "cmd_autocorrect_entries": "autoformat",
    # Not the line tools' any more. It sat there because it was the last row
    # left in the old Tools menu, and the Notepad profile is what made the cost
    # visible: encoding and line endings are the two facts that decide whether
    # a file round-trips byte-for-byte, which for a Notepad replacement is most
    # of the job, and they are invisible everywhere else in the app except the
    # status bar that reads them. Losing that dialog along with Sort Lines was
    # never a trade anybody would have chosen. "" is "always present"; see
    # area_for on why the empty string has to be written down.
    "cmd_file_format": "",
    # In Format beside Lists, and not rich text: a task line is Markdown text,
    # and the plain-text documents are exactly where AI-written plans arrive.
    "cmd_toggle_task_done": "",
    # In the Format menu and *not* rich text: it sets the face the whole editor
    # draws in, plain text included, which is why it is the one item the Format
    # menu keeps when rich text is switched off. "" means always present; the
    # membership test in area_for is what makes an explicit empty string mean
    # "asked and answered" rather than "not listed".
    "cmd_editor_font": "",
    # In the Edit menu and always present. It is not a clipboard *feature*, it
    # is Copy over the whole document, and an editor that cannot copy its own
    # text because somebody switched off the numbered slots would be broken
    # rather than small -- the same argument that keeps Select All in Edit.
    "cmd_copy_all": "",
    "cmd_go_to_anything": "go_to_anything",
    # Rows of Edit itself since 2026-10-16, so a listener arrowing Edit hears
    # them, but still the Matches area's: "how many, and where else" is one
    # switch, and the Notepad and WordPad profiles promise to leave it out.
    # The area is on in a new install, so moving them changed where they are,
    # not who has them.
    "cmd_find_open_docs": "matches",
    "cmd_search_in_files": "matches",
    "cmd_replace_in_files": "matches",
    # The Insert menu belongs to no single area, so its rows say so one at a
    # time. The two tag pickers ride with rich_text's opposite number -- they are
    # markup, which is what a *plain* document has instead of formatting -- and
    # the emoji picker is neither: it inserts a character, and a character is
    # available in every document there is.
    "cmd_insert_markdown_tag": "markup",
    "cmd_insert_html_tag": "markup",
    "cmd_set_language": "markup",
    "cmd_insert_emoji": "",
    # A table in every kind of document: pipe rows, or <table> in HTML. With
    # the keys that move around one, so neither outlives the other.
    "cmd_insert_table": "tables",
    # Folding a section or a block is for long structured files.
    "cmd_toggle_fold": "code_tools",
    "cmd_next_fold": "code_tools",
    "cmd_previous_fold": "code_tools",
    "cmd_unfold_all": "code_tools",
    # Saved text to insert, like the clip library; and a word tool, like the
    # thesaurus. Not "abbreviations": Alt+Shift+A flips that area while typing,
    # and a quick key must not take Snippets off the menu with it.
    "cmd_snippet_gallery": "clipboard",
    "cmd_word_prediction": "dictionary",
    # Both caret cues are always present. They are the app's answer to something
    # the screen reader cannot do, and each already has its own toggle one
    # keystroke away -- putting them behind a second switch in Customize
    # Features would be two ways to turn off one thing and no way to discover
    # either.
    "cmd_toggle_heading_announcements": "",
    "cmd_toggle_list_announcements": "",
    # Five areas that used to belong to none, which is what "not everything is
    # in the list" meant: each is a real feature somebody may not want, and
    # each was unreachable from the Customize Features dialog because the menu
    # it sits in is not switchable as a whole.
    "cmd_back_location": "history",
    "cmd_forward_location": "history",
    "cmd_command_palette": "command_palette",
    "cmd_describe_character": "character_info",
    "cmd_describe_character_detail": "character_info",
    "cmd_zoom_in": "zoom",
    "cmd_zoom_out": "zoom",
    "cmd_zoom_reset": "zoom",
    # Reading a backup belongs to the same switch that writes them: an area that
    # is off must own nothing, and a browser over a store nothing is writing to
    # would only ever be able to say "no earlier versions".
    "cmd_browse_backups": "backups",
}
# Always present, even with the AI area switched off -- the one row in that
# submenu that is not gated by it. Somebody has to be able to read what they
# would be agreeing to *before* agreeing, and somebody who has switched the area
# off has to be able to check what they once agreed to and take it back. A
# consent control that disappears with the feature it governs is a consent
# control you cannot withdraw from.
#
# Membership with "" rather than absence: absence would fall through to
# MENU_AREA and be hidden with the rest of the submenu.
COMMAND_AREA["cmd_ai_privacy"] = ""
# Set Up Cloud Transcription sits with the AI accounts but serves Transcribe a
# Recording, so it goes with dictation, not with the AI area.
COMMAND_AREA["cmd_cloud_transcription_setup"] = "dictation"

#: Where the two rows above sit while AI help is off: (the row each follows,
#: its menu, its label). In the AI submenu they were one or two rows behind two
#: submenu titles. Dictionary's "y" is free because it goes with AI help.
_WITHOUT_AI: dict[str, tuple[str, str, str]] = {
    "cmd_ai_privacy": ("cmd_say_time", "&Tools", "AI Privac&y Agreement..."),
    "cmd_cloud_transcription_setup": (
        "cmd_dictation_review",
        "&Tools|&Dictation",
        "Set &Up Cloud Transcription...",
    ),
}

# Project tasks, wherever their rows sit: the Developer profile's Coding area.
COMMAND_AREA.update({
    handler: "coding"
    for handler in (
        "cmd_open_project_folder",
        "cmd_close_project",
        "cmd_undo_agent_turn",
        "cmd_stop_agent",
        "cmd_project_transcript",
        "cmd_open_command_output",
        "cmd_project_allowed_commands",
        "cmd_project_task",
        "cmd_explain_agent_turn",
        "cmd_project_engine_tools",
    )
})

COMMAND_AREA.update({f"cmd_set_bookmark_{n}": "bookmarks" for n in range(1, 10)})


#: An area whose rows also need another area on: Form Payments lives inside Forms.
_NEEDS: dict[str, str] = {}


def area_for(menu: str, handler: str) -> str:
    """The area a row belongs to, or "" when it is always present.

    Membership rather than truthiness: a handler mapped to ``""`` is saying
    "always present, whatever menu it is in", which is how Editor Font sits in
    the rich-text Format menu without being rich text.
    """
    if handler in COMMAND_AREA:
        return COMMAND_AREA[handler]
    return MENU_AREA.get(menu, "")


def _placed(is_enabled: Callable[[str], bool]) -> list[CommandRow]:
    """The table, with the rows of :data:`_WITHOUT_AI` moved while AI help is off."""
    if is_enabled("hosted_ai"):
        return list(COMMANDS)
    moved = {row[3]: row for row in COMMANDS if row[3] in _WITHOUT_AI}
    placed: list[CommandRow] = []
    for row in COMMANDS:
        if row[3] in moved:
            continue
        placed.append(row)
        for handler, (after, menu, label) in _WITHOUT_AI.items():
            if row[3] == after and handler in moved:
                placed.append((menu, label, *moved[handler][2:]))
    return placed


def visible_commands(is_enabled: Callable[[str], bool]) -> list[CommandRow]:
    """The table with every switched-off area removed, and tidied afterwards.

    Tidying is the part that is easy to forget and obvious when missing: taking
    rows out leaves separators with nothing between them, separators at the top
    or bottom of a menu, and -- when a whole menu goes -- a menu with nothing in
    it at all. Each of those is a thing a screen reader dutifully reads out.
    """
    kept: list[CommandRow] = []
    for row in _placed(is_enabled):
        menu, _label, _key, handler, kind = row
        if handler == "cmd_open_studio" and not is_app_released("studio"):
            continue
        if kind not in {"sep", "sub"}:
            area = area_for(menu, handler)
            if area and not is_enabled(area):
                continue
            if area in _NEEDS and not is_enabled(_NEEDS[area]):
                continue  # Form Payments' rows go with Forms, whatever their own switch
        if kind == "sep" and not is_enabled(MENU_AREA.get(menu, "")) and MENU_AREA.get(menu):
            continue
        kept.append(row)
    # Two passes, because a submenu's title lives in its parent and its rows do
    # not: the first tidy is what decides whether the submenu has anything left,
    # and only then can a title with nothing behind it be dropped -- which may
    # in turn leave the separator that framed it doubled, hence the second.
    tidied = _tidy(kept)
    while True:
        live = {row[0] for row in tidied}
        pruned = [r for r in tidied if r[4] != "sub" or f"{r[0]}{SUBMENU_SEP}{r[1]}" in live]
        pruned = _tidy(pruned)
        if pruned == tidied:
            return pruned
        tidied = pruned


def _tidy(rows: list[CommandRow]) -> list[CommandRow]:
    """Drop empty menus, leading and trailing separators, and doubled ones."""
    by_menu: dict[str, list[CommandRow]] = {}
    for row in rows:
        by_menu.setdefault(row[0], []).append(row)
    out: list[CommandRow] = []
    for menu in _MENU_ORDER:
        items = by_menu.get(menu, [])
        cleaned: list[CommandRow] = []
        for row in items:
            if row[4] == "sep" and (not cleaned or cleaned[-1][4] == "sep"):
                continue
            cleaned.append(row)
        while cleaned and cleaned[-1][4] == "sep":
            cleaned.pop()
        if any(row[4] != "sep" for row in cleaned):
            out.extend(cleaned)
    return out
