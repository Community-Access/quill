"""Static data tables for the settings registry (extracted for GATE-11).

These dataclasses and the ``SETTING_GROUPS`` / ``SETTING_SPECS`` tables were
lifted out of :mod:`quill.core.settings_registry` to keep that module under its
GATE-11 module-size budget. The registry re-exports every name defined here, so
the public import surface is unchanged. No ``wx`` imports; pure data.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.action_feedback import ACTION_FEEDBACK_LABELS
from quill.core.inline_note_cue import NOTE_LINE_CUE_CHOICES, NOTE_LINE_CUE_LABELS
from quill.core.markdown_breaks import HARD_BREAK_LABELS, HARD_BREAK_STYLES
from quill.core.structure_announce import (
    HEADING_POSITION_LABELS as _HEADING_POSITION_LABELS,
)
from quill.core.structure_announce import (
    HEADING_POSITIONS as _HEADING_POSITIONS,
)

#: Bump when the exported document shape changes in a backward-incompatible way.
SCHEMA_VERSION = 1

#: The four feedback modes as a spec's ``choices`` tuple. Derived from the one
#: list rather than retyped, so QUILL's Preferences page and QUILL Lite's cannot
#: end up describing the same four modes in different words -- which reads as
#: two settings rather than one, and sends somebody looking for the other.
_FEEDBACK_CHOICES: tuple[tuple[str, str], ...] = tuple(
    (str(mode), label) for mode, label in ACTION_FEEDBACK_LABELS
)

#: Derived from the shared table rather than retyped, so QUILL's Preferences
#: page and QUILL Lite's cannot describe the same two orders in different words.
_HEADING_POSITION_CHOICES = tuple(
    (key, _HEADING_POSITION_LABELS[key]) for key in _HEADING_POSITIONS
)


@dataclass(frozen=True, slots=True)
class SettingSpec:
    """One tunable setting, mapped to a :class:`Settings` attribute."""

    key: str
    label: str
    group: str
    kind: str  # "bool" | "choice" | "int" | "float" | "text"
    description: str = ""
    choices: tuple[tuple[str, str], ...] = ()  # (stored value, human label)
    minimum: float | None = None
    maximum: float | None = None
    feature_id: str = ""
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SettingGroup:
    """A labelled cluster of settings, surfaced as one tab."""

    id: str
    title: str
    description: str = ""


def _ai_tts_voice_choices() -> tuple[tuple[str, str], ...]:
    """Build the AI Voice choice list (provider-prefixed) from the TTS catalogs.

    Falls back to a minimal pair if the optional AI modules cannot be imported,
    so the settings table never fails to load.
    """
    choices: list[tuple[str, str]] = [("", "Provider default")]
    try:
        from quill.core.ai.cloud_tts import provider_label, voices_for

        for provider in ("openai", "gemini", "elevenlabs"):
            label = provider_label(provider)
            for voice_id, voice_name in voices_for(provider):
                choices.append((voice_id, f"{label}: {voice_name}"))
    except Exception:  # noqa: BLE001 - keep settings loadable without the AI modules
        choices.extend([("nova", "OpenAI: Nova"), ("Kore", "Gemini: Kore")])
    return tuple(choices)


SETTING_GROUPS: tuple[SettingGroup, ...] = (
    SettingGroup("general", "General", "Appearance, window, and startup behavior."),
    SettingGroup("editing", "Editing", "How the editor behaves while you write."),
    SettingGroup(
        "navigation",
        "Navigation and QUILL Key",
        "Structural movement, browse mode, and the QUILL key.",
    ),
    SettingGroup(
        "accessibility",
        "Accessibility and Announcements",
        "Screen-reader announcements and accessibility behavior.",
    ),
    SettingGroup("read_aloud", "Read Aloud", "Spoken playback engine and voice tuning."),
    SettingGroup("ai", "AI and Assistant", "Writing assistant tone and behavior."),
    SettingGroup(
        "performance",
        "Performance and Memory",
        "How QUILL manages model memory on modest machines.",
    ),
    SettingGroup(
        "transcription",
        "Transcription",
        "Offline speech-model and provider behavior.",
    ),
    SettingGroup(
        "watch",
        "Watch Folders",
        "Default behavior for watched-folder automation.",
    ),
    SettingGroup(
        "integration",
        "Integration and Context Menu",
        "File-manager right-click verbs and how QUILL is offered on files.",
    ),
    SettingGroup(
        "admin",
        "Administration",
        "Updates, security, developer tools, and settings management.",
    ),
    SettingGroup(
        "braille",
        "Braille Mode",
        "Page geometry, page-break heuristic, sidecar, and announcements for braille.",
    ),
    SettingGroup(
        "spelling",
        "Spelling",
        "How a misspelling is reported: the F7 review, the letters, and the alert while you type.",
    ),
    SettingGroup(
        "experimental",
        "Experimental",
        (
            "Opt-in, for-testing options that change how the editor is built. "
            "Restart QUILL after changing anything here so it applies everywhere."
        ),
    ),
)

_GROUP_IDS = {group.id for group in SETTING_GROUPS}


SETTING_SPECS: tuple[SettingSpec, ...] = (
    # --- General -----------------------------------------------------------
    SettingSpec(
        "theme",
        "Theme",
        "general",
        "choice",
        "Overall light or dark appearance.",
        choices=(("system", "System"), ("light", "Light"), ("dark", "Dark")),
        keywords=("dark mode", "light", "appearance", "color"),
    ),
    SettingSpec(
        "title_bar_path_mode",
        "Title bar path",
        "general",
        "choice",
        "Show just the file name or the full path in the title bar.",
        choices=(("name", "File name only"), ("full_path", "Full path")),
        keywords=("title", "path", "filename"),
    ),
    SettingSpec(
        "dirty_title_style",
        "Unsaved-change title style",
        "general",
        "choice",
        "How the title bar marks a document with unsaved changes.",
        choices=(
            ("text", "Text"),
            ("asterisk", "Asterisk"),
            ("asterisk_text", "Asterisk and text"),
        ),
        keywords=("modified", "dirty", "asterisk", "unsaved"),
    ),
    SettingSpec(
        "tray_enabled",
        "Enable background mode",
        "general",
        "bool",
        "Keep QUILL available from the system tray (Windows) or menu bar (macOS).",
        keywords=("tray", "notification area", "menu bar", "minimize"),
    ),
    SettingSpec(
        "launch_at_windows_startup",
        "Start QUILL when Windows starts",
        "general",
        "bool",
        "Launch QUILL automatically at login (Windows only). Turns on background "
        "mode too, so there is always a way back into the window.",
        keywords=("startup", "login", "autostart", "boot", "windows"),
    ),
    SettingSpec(
        "start_minimized_at_windows_startup",
        "Start QUILL minimized when Windows starts",
        "general",
        "bool",
        "When Start QUILL when Windows starts is on, keep the editor out of the way and "
        "leave it available from the system tray. Windows only.",
        keywords=("startup", "login", "autostart", "boot", "tray", "minimized"),
    ),
    SettingSpec(
        "show_tab_control",
        "Show tab control",
        "general",
        "bool",
        "Show a tab strip for open documents.",
        keywords=("tabs", "documents"),
    ),
    SettingSpec(
        "show_status_bar",
        "Show status bar",
        "general",
        "bool",
        (
            "Show the status bar at the bottom of the window. This is the whole "
            "bar; which cells it carries is a separate setting, and a bar with "
            "every cell hidden still takes a row of the window. Notepad's View "
            "menu has the same switch, on the same Alt+Shift+B, and so does "
            "QUILL Lite."
        ),
        keywords=("status", "bar", "hide", "show", "bottom", "notepad"),
    ),
    SettingSpec(
        "start_with_no_document_open",
        "Start with no document open",
        "general",
        "bool",
        "Open to an empty workspace instead of restoring a document.",
        keywords=("startup", "blank", "empty"),
    ),
    SettingSpec(
        "preview_browser",
        "Preview browser",
        "general",
        "text",
        "Which browser opens HTML previews.",
        keywords=("preview", "browser", "html"),
    ),
    SettingSpec(
        "auto_side_preview",
        "Open preview beside the editor",
        "general",
        "bool",
        "Show HTML previews in a side pane instead of a separate window.",
        keywords=("preview", "side", "pane", "html"),
    ),
    SettingSpec(
        "recent_files_limit",
        "Recent files to remember",
        "general",
        "int",
        "How many entries the Recent Files list keeps (1 to 50).",
        minimum=1,
        maximum=50,
        keywords=("recent", "history", "files"),
    ),
    SettingSpec(
        "recent_files_auto_clear_missing",
        "Drop missing recent files automatically",
        "general",
        "bool",
        "Remove Recent Files entries whose file no longer exists, but only on "
        "fixed internal drives -- never on removable, USB, or network drives "
        "(where a missing file usually means the drive is disconnected).",
        keywords=("recent", "history", "files", "missing", "clean up"),
    ),
    SettingSpec(
        "first_line_as_title",
        "Suggest a filename from the first line",
        "general",
        "bool",
        "When you save an untitled document, pre-fill the Save dialog with a name "
        "taken from the document's first line. Works across formats and strips "
        "leading markup (a Markdown heading, a quote, or a list bullet). On by "
        "default; it never renames an already-saved document.",
        keywords=("title", "filename", "first line", "save", "name", "heading"),
    ),
    SettingSpec(
        "restore_points_enabled",
        "Keep restore points when saving",
        "general",
        "bool",
        "Each time you save, QUILL keeps a snapshot of the document so File > "
        "Restore Previous Version can bring any earlier save back. Saving "
        "unchanged text stores nothing extra, and keeping a snapshot can never "
        "be the reason a save fails. On by default.",
        keywords=("restore", "version", "history", "snapshot", "save", "backup"),
    ),
    SettingSpec(
        "restore_points_max_mb",
        "Restore point disk limit (MB)",
        "general",
        "int",
        "How much disk space one document's restore-point history may use, in "
        "megabytes. Older versions thin out first (a full week is kept, then "
        "one per day, then one per week), and the newest five versions are "
        "always kept regardless of this limit.",
        minimum=10,
        maximum=5000,
        keywords=("restore", "version", "disk", "space", "limit", "history"),
    ),
    SettingSpec(
        "language",
        "Interface language",
        "general",
        "text",
        "BCP 47 language tag for the UI (e.g. 'en', 'fr', 'es'). "
        "Leave blank to use the operating-system language.",
        keywords=("language", "locale", "translation", "interface"),
    ),
    SettingSpec(
        "confirm_destructive_actions",
        "Confirm destructive actions",
        "general",
        "bool",
        "Ask before actions that discard work, such as clearing or overwriting.",
        keywords=("confirm", "prompt", "destructive", "safety"),
    ),
    SettingSpec(
        "startup_folder",
        "Default document folder",
        "general",
        "text",
        "Initial folder for Open and Save As dialogs. Leave blank to use the Documents folder; "
        "the most recently used folder takes precedence during the current session.",
        keywords=(
            "startup folder",
            "default folder",
            "document folder",
            "save folder",
            "open folder",
            "file dialog",
        ),
    ),
    SettingSpec(
        "use_simple_file_dialog",
        "Use simple file open dialog",
        "general",
        "bool",
        "When enabled, File > Open... opens a keyboard-friendly file picker "
        "with a small filter, recent locations, and a hidden-files toggle, "
        "instead of the standard Windows file open dialog. The simple "
        "dialog includes a Use Windows Dialog button for edge cases.",
        keywords=(
            "simple",
            "open",
            "dialog",
            "file",
            "screen reader",
            "accessibility",
            "keyboard",
        ),
    ),
    SettingSpec(
        "default_new_document_format",
        "Default new-document format",
        "general",
        "choice",
        "The format a brand-new document starts in.",
        choices=(
            ("markdown", "Markdown"),
            ("text", "Plain text"),
            ("html", "HTML"),
        ),
        keywords=("new document", "format", "default"),
    ),
    SettingSpec(
        "default_line_ending",
        "Line endings for new documents",
        "general",
        "choice",
        "How a brand-new document ends its lines. A file you open keeps the "
        "endings it already had, whichever this says.",
        choices=(
            ("crlf", "Windows (CR LF)"),
            ("lf", "Unix (LF)"),
        ),
        keywords=("line ending", "crlf", "newline", "new document"),
    ),
    SettingSpec(
        "restore_session",
        "Reopen last session's documents",
        "general",
        "bool",
        "When on, QUILL reopens the documents that were open when it last "
        "closed. A file you open from Explorer or the command line always "
        "wins: it is opened instead, not on top of.",
        keywords=("session", "restore", "reopen", "startup"),
    ),
    SettingSpec(
        "recover_untitled_documents",
        "Offer untitled unsaved work",
        "general",
        "bool",
        "After an unclean exit, QUILL offers back the work that was never "
        "saved. When this is off, it offers back only documents that had a "
        "file, and the copies of untitled ones are discarded rather than kept "
        "-- keeping something that is never offered is a promise nothing can "
        "redeem. QUILL Lite has the same setting under the same name.",
        keywords=("recovery", "unsaved", "untitled", "crash", "autosave"),
    ),
    SettingSpec(
        "inline_notes_in_file",
        "Write new inline notes into the file",
        "editing",
        "bool",
        "In Markdown and HTML documents, Add Inline Note starts with Write this "
        "note into the file checked, so the note is saved inside the document as "
        "a hidden comment that a colleague or an AI assistant can read. Off, "
        "notes stay private to you. Each document remembers your last choice. "
        "QUILL Lite has the same setting under the same name.",
        keywords=("notes", "inline", "comment", "review", "file"),
    ),
    SettingSpec(
        "inline_note_line_cue",
        "When the caret reaches a line with an inline note",
        "editing",
        "choice",
        "Arrowing onto a line that carries an inline note plays a soft two-tap "
        "sound, or says the word note, or does nothing. It happens once as you "
        "arrive, never while you move along the same line. With the sound chosen "
        "and no clip in your sound pack, the word is said instead, and a braille "
        "display shows note either way. QUILL Lite has the same setting.",
        choices=tuple((key, NOTE_LINE_CUE_LABELS[key]) for key in NOTE_LINE_CUE_CHOICES),
        keywords=("notes", "inline", "sound", "cue", "caret", "braille"),
    ),
    SettingSpec(
        "recovery_keep_days",
        "Days of unsaved work to keep",
        "general",
        "int",
        "How long a copy of unsaved work is kept before it is deleted. Only "
        "the previous session is ever offered back, so older copies are "
        "unreachable and simply accumulate. 0 keeps everything for ever.",
        minimum=0,
        maximum=3650,
        keywords=("recovery", "autosave", "cleanup", "days", "unsaved"),
    ),
    SettingSpec(
        "default_export_preset",
        "Default export preset",
        "general",
        "choice",
        "Format pre-selected in File, Export, Other Pandoc Format, so Enter exports in it.",
        choices=(
            ("html", "HTML"),
            ("markdown", "Markdown"),
            ("pdf", "PDF"),
            ("docx", "Word"),
            ("epub", "EPUB"),
            ("text", "Plain text"),
        ),
        keywords=("export", "preset", "default", "format"),
    ),
    # --- Editing -----------------------------------------------------------
    SettingSpec(
        "soft_wrap",
        "Enable soft wrap",
        "editing",
        "bool",
        "Wrap long lines to the window width.",
        keywords=("wrap", "word wrap", "lines"),
    ),
    SettingSpec(
        "plain_text_with_formatting",
        "Saving formatted text as plain text",
        "editing",
        "choice",
        (
            "What QUILL does when a document that carries hidden formatting (fonts, "
            "colours, alignment) is saved as plain text. An Illumination is a small "
            "<name>.illumination sidecar that keeps the formatting so the clean .txt "
            "round-trips it in QUILL, while staying plain for every other tool."
        ),
        choices=(
            ("ask", "Ask each time (keep formatting, illuminate, or save plain)"),
            ("illuminate", "Always save an Illumination sidecar"),
            ("plain", "Save plain text and drop the formatting"),
        ),
        keywords=("plain text", "illumination", "formatting", "sidecar", "preserve"),
    ),
    SettingSpec(
        "language_detection_mode",
        "Auto-detect document language",
        "editing",
        "choice",
        (
            "Detect the programming or markup language when you paste or type code "
            "into a plain text or untitled document, so you get that language's "
            "editing characteristics. Never overrides a real file extension or a "
            "language you set yourself."
        ),
        choices=(
            ("off", "Off"),
            ("hint", "Hint in the status bar only"),
            ("prompt", "Suggest and announce, you confirm"),
            ("auto", "Switch automatically"),
        ),
        keywords=(
            "language",
            "detect",
            "auto",
            "syntax",
            "paste",
            "html",
            "markdown",
            "code",
            "profile",
        ),
    ),
    SettingSpec(
        "wrap_find",
        "Wrap find searches",
        "editing",
        "bool",
        "Continue a search from the top after reaching the end.",
        keywords=("find", "search", "wrap"),
    ),
    SettingSpec(
        "indent_with_tabs",
        "Indent with tabs",
        "editing",
        "bool",
        "Insert tab characters instead of spaces when indenting.",
        keywords=("tab", "indent", "spaces"),
    ),
    SettingSpec(
        "indent_size",
        "Indent size (spaces)",
        "editing",
        "int",
        "Number of spaces per indent level (1 to 8).",
        minimum=1,
        maximum=8,
        keywords=("indent", "spaces", "width"),
    ),
    SettingSpec(
        "spellcheck_as_you_type",
        "Spell check as you type",
        "editing",
        "bool",
        "Flag misspellings while you write.",
        feature_id="core.spellcheck",
        keywords=("spelling", "spell check", "typos"),
    ),
    SettingSpec(
        "spell_check_before_save",
        "Spell check a document before saving",
        "editing",
        "bool",
        "Open the spelling review (F7) when you save, so you can correct "
        "misspellings before the file is written. Off by default.",
        feature_id="core.spellcheck",
        keywords=("spelling", "spell check", "save", "proofread", "before saving"),
    ),
    SettingSpec(
        "intellisense_as_you_type",
        "Word prediction and tag IntelliSense",
        "editing",
        "bool",
        "Suggest words and tags while you type.",
        feature_id="core.intellisense",
        keywords=("autocomplete", "prediction", "intellisense"),
    ),
    SettingSpec(
        "problems_all_open_files",
        "Problems pane lists all open files at first",
        "editing",
        "bool",
        "The default for View > Problems: every open document's problems, or just "
        "the one in front. View > Problems, the pane's Files chooser and F in its "
        "list switch for now without changing this. QUILL Lite has the same setting.",
        keywords=("problems", "check this file", "all open files", "errors"),
    ),
    SettingSpec(
        "snippet_trigger_expansion",
        "Expand snippet triggers while typing",
        "editing",
        "bool",
        "Expand a snippet trigger when you type its delimiter.",
        keywords=("snippet", "expand", "template"),
    ),
    SettingSpec(
        "abbreviation_expansion",
        "Abbreviation expansion",
        "editing",
        "bool",
        "Automatically expand abbreviations as you type (e.g. 'btw ' becomes 'by the way ').",
        keywords=("abbreviation", "shorthand", "textexpander", "autocorrect", "expand"),
    ),
    SettingSpec(
        "abbreviation_expansion_sound",
        "Play sound on abbreviation expansion",
        "editing",
        "bool",
        "Play a sound each time an abbreviation is expanded.",
        keywords=("abbreviation", "sound", "audio", "beep"),
    ),
    SettingSpec(
        "abbreviation_expansion_sound_file",
        "Abbreviation expansion sound file",
        "editing",
        "text",
        "Path to a .wav file played on expansion. Leave blank for the default system sound.",
        keywords=("abbreviation", "sound", "wav", "audio"),
    ),
    SettingSpec(
        "list_auto_fill_numbers",
        "Auto-fill numbered list markers",
        "editing",
        "bool",
        "When inserting a Markdown numbered list, fill in the leading "
        "'1. ', '2. ', '3. ' markers for each item instead of leaving the "
        "first marker only. Auto-fill is also enabled automatically while "
        "the caret is in a Markdown document, or for 5 minutes after you "
        "toggle a numbered list on the active document.",
        keywords=("list", "numbered", "auto", "fill", "markdown"),
        feature_id="core.format",
    ),
    SettingSpec(
        "abbreviation_backspace_behavior",
        "Backspace after expansion",
        "editing",
        "choice",
        "What to do when you press Backspace immediately after an abbreviation expands.",
        choices=(
            ("delete", "Delete the expanded text"),
            ("revert", "Revert to the typed abbreviation"),
        ),
        keywords=("abbreviation", "backspace", "undo", "delete", "revert"),
    ),
    SettingSpec(
        "persistent_undo",
        "Enable persistent undo",
        "editing",
        "bool",
        "Keep undo history across sessions.",
        keywords=("undo", "history", "persistent"),
    ),
    SettingSpec(
        "markdown_clipboard_format",
        "Markdown clipboard format",
        "editing",
        "choice",
        "Copy With Source in a Markdown document: plain text only, or plain text plus a formatted "
        "HTML or Rich text copy for Word and email.",
        choices=(("text", "Plain text only"), ("html", "HTML"), ("rtf", "Rich text")),
        keywords=("clipboard", "copy", "markdown", "format"),
    ),
    SettingSpec(
        "csv_open_mode",
        "How to open CSV files",
        "editing",
        "choice",
        "Open CSV files as plain text, as a grid, or ask each time.",
        choices=(("prompt", "Ask each time"), ("text", "Plain text"), ("grid", "Grid")),
        keywords=("csv", "open", "grid", "table"),
    ),
    SettingSpec(
        "word_open_mode",
        "How to open Word files",
        "editing",
        "choice",
        "Open Word files as plain text, as structured content, or ask each time.",
        choices=(
            ("prompt", "Ask each time"),
            ("text", "Plain text"),
            ("structured", "Structured"),
        ),
        keywords=("word", "docx", "open", "structured"),
    ),
    SettingSpec(
        "docx_read_engine",
        "Word document reading engine",
        "editing",
        "choice",
        "How QUILL turns a Word document into editable text when you open it. Auto uses "
        "QUILL's own reader (headings, lists, tables, picture descriptions; about a second) "
        "and tries MarkItDown only if it fails. MarkItDown first keeps the same structure, "
        "but the first Word file after starting waits 10 to 20 seconds for it to load. "
        "Neither keeps images, comments, or fonts. Pandoc keeps footnotes and complex "
        "tables better, needs Pandoc installed, and falls back to Auto without it.",
        choices=(
            ("auto", "Auto (QUILL's own reader first)"),
            ("markitdown", "MarkItDown first"),
            ("pandoc", "Pandoc"),
        ),
        keywords=("word", "docx", "converter", "engine", "pandoc", "markitdown", "open"),
    ),
    SettingSpec(
        "docx_write_engine",
        "Word document saving engine",
        "editing",
        "choice",
        "How QUILL converts your text into a Word document when you save as "
        ".docx. Native keeps QUILL formatting codes - fonts, sizes, colors, "
        "highlights, and alignment - and each editor line becomes one Word "
        "paragraph; best for documents written in QUILL. Pandoc maps structure "
        "to Word styles - headings, lists, tables, links, and footnotes - but "
        "drops font, size, and color codes, and needs Pandoc installed.",
        choices=(
            ("auto", "Auto (native writer first)"),
            ("native", "Native (python-docx)"),
            ("pandoc", "Pandoc"),
        ),
        keywords=("word", "docx", "converter", "engine", "pandoc", "save"),
    ),
    SettingSpec(
        "plain_text_link_style",
        "Links in plain-text export",
        "editing",
        "choice",
        "How Markdown links are written when you save or export as plain text. "
        "Keeping the URL avoids losing where a link pointed.",
        choices=(
            ("text", "Link text only"),
            ("text_url", "Link text and URL"),
            ("url", "URL only"),
            ("markdown", "Keep Markdown link"),
        ),
        keywords=("link", "url", "plain text", "export", "convert"),
    ),
    SettingSpec(
        "content_handoff_format",
        "Kept and sent content format",
        "editing",
        "choice",
        "How content is formatted when you keep it in the Clip Library or send "
        "it by email -- plain text, Markdown, or a rich HTML snippet. "
        "Interchangeable at any time; nothing is baked in when you keep or "
        "send it.",
        choices=(("text", "Plain text"), ("markdown", "Markdown"), ("html", "HTML")),
        keywords=("clip library", "email", "send", "format", "html", "markdown"),
    ),
    SettingSpec(
        "auto_outline_style",
        "AutoOutline numbering style",
        "editing",
        "choice",
        "Numbering style used by Format > Update Outline Numbering: numeric "
        "(1, 1.1, 1.1.1) or legal (I, A, 1). The number is inserted as literal "
        "text, so it reads aloud, survives copy/paste, and exports cleanly.",
        choices=(("numeric", "Numeric (1, 1.1, 1.1.1)"), ("legal", "Legal (I, A, 1)")),
        keywords=("outline", "heading", "numbering", "legal", "agenda", "policy"),
    ),
    SettingSpec(
        "clip_library_autocapture",
        "Automatically keep everything you copy in the Clip Library",
        "editing",
        "bool",
        (
            "Off by default. When on, every selection you copy inside QUILL "
            "(Edit > Copy, its keyboard shortcut, or a right-click Copy) is "
            "remembered in the Clip Library automatically, with no separate "
            "'Keep' action needed. This only sees copies made from within QUILL, "
            "never the system clipboard at large, and never anything copied "
            "before you turn this on. Because it means QUILL keeps a running "
            "history of your copies rather than just what you explicitly choose "
            "to keep, it stays off until you decide you want it."
        ),
        keywords=("clip library", "copy", "history", "automatic", "clipboard", "privacy"),
    ),
    SettingSpec(
        "clipboard_collector_saves",
        "Save the document after every clip the clipboard collector adds",
        "editing",
        "bool",
        (
            "On by default. While the clipboard collector is on, each piece of "
            "text it adds is followed by a quiet save, and you hear one "
            "sentence: Collected and saved. Only a document that already has a "
            "file name is saved; an untitled one just collects, and no Save As "
            "window ever opens. If the save cannot happen, QUILL says why and "
            "keeps collecting. Off: collected text waits for you to save. QUILL "
            "Lite has the same setting."
        ),
        keywords=("clipboard collector", "collect", "save", "autosave", "clipboard"),
    ),
    SettingSpec(
        "autosave_interval_seconds",
        "Autosave interval (seconds)",
        "editing",
        "int",
        "How often the editor autosaves the open document (5 to 600).",
        minimum=5,
        maximum=600,
        keywords=("autosave", "interval", "timing", "save"),
    ),
    # #1488. Both spellings are always *read*; this chooses what QUILL writes.
    # The labels come from the one table in quill.core.markdown_breaks so
    # Preferences, the settings documentation and anything that speaks the
    # current value cannot describe the same two choices differently.
    SettingSpec(
        "markdown_hard_break_style",
        "Markdown line break style",
        "editing",
        "choice",
        (
            "How a hard line break is written in Markdown: a backslash at the end "
            "of the line, or the older two-space spelling. A hard break ends the "
            "line without starting a new paragraph. Backslash is the default "
            "because two trailing spaces are invisible on screen, silent to a "
            "screen reader, and stripped by many tools on save."
        ),
        choices=tuple((style, HARD_BREAK_LABELS[style]) for style in HARD_BREAK_STYLES),
        keywords=("markdown", "line break", "hard return", "backslash", "paragraph"),
    ),
    SettingSpec(
        "autoformat_smart_quotes",
        "Autoformat straight quotes to curly",
        "editing",
        "bool",
        "Convert straight quotes to typographic quotes while you type.",
        keywords=("autoformat", "quotes", "typography", "smart quotes"),
    ),
    SettingSpec(
        "autoformat_dashes",
        "Autoformat double hyphen to dash",
        "editing",
        "bool",
        "Convert a double hyphen to an en or em dash while you type.",
        keywords=("autoformat", "dash", "hyphen", "typography"),
    ),
    SettingSpec(
        "autocorrect_misspellings",
        "Correct common misspellings as I type",
        "editing",
        "bool",
        "When you type a space or press Enter after a common misspelling, replace "
        "it with the right word: teh becomes the, recieve becomes receive. You hear "
        "the corrected word. Control Z straight afterwards puts back what you "
        "typed, and that word is then left alone. Never in code or settings "
        "files, web or email addresses, or a word typed all in capitals. Insert, "
        "AutoCorrect Entries (Alt+Shift+9) lists the corrections and adds your own.",
        keywords=("autocorrect", "misspelling", "spelling", "typo", "correct", "teh"),
    ),
    SettingSpec(
        "continue_lists_in_plain_text",
        "Continue lists in plain text",
        "editing",
        "bool",
        "In a plain text document, pressing Enter at the end of a line that starts "
        "with a list marker (a hyphen, an asterisk, 1. or 1)) starts the next line "
        "with the next marker; Enter on an empty item ends the list. Markdown "
        "documents always do this. Off by default, and never in code or settings "
        "files or in rich text, whose lists are formatting.",
        keywords=("list", "numbering", "bullet", "enter", "continue", "plain text"),
    ),
    # #262: Pandoc Import / Export batch conversion defaults. These show in
    # Preferences -> Editing; the wizard reads them as starting values and
    # lets the user override per batch. ``import_export_last_folder`` is
    # intentionally not exposed in Preferences (it is a session memory for
    # the folder picker, not a user-tunable policy).
    SettingSpec(
        "import_export_recursive",
        "Include subfolders in batch conversion",
        "editing",
        "bool",
        "When the Batch Conversion wizard runs over a folder, descend into subfolders.",
        keywords=("pandoc", "batch", "import", "export", "convert", "recursive", "subfolders"),
    ),
    SettingSpec(
        "import_export_overwrite",
        "Overwrite behaviour for batch conversion",
        "editing",
        "choice",
        "What to do when an output file already exists during a batch run.",
        choices=(
            ("ask", "Ask each time"),
            ("never", "Never overwrite"),
            ("always", "Always overwrite"),
        ),
        keywords=("pandoc", "batch", "import", "export", "convert", "overwrite"),
    ),
    SettingSpec(
        "import_export_output_layout",
        "Default output layout for batch conversion",
        "editing",
        "choice",
        "Where the wizard puts converted files by default.",
        choices=(
            ("subfolder", "Output subfolder per source folder"),
            ("same_folder", "Same folder as source"),
        ),
        keywords=("pandoc", "batch", "import", "export", "convert", "output", "layout"),
    ),
    # --- Navigation and QUILL key -----------------------------------------
    SettingSpec(
        "browse_mode_wrap",
        "Wrap QUILL browse navigation",
        "navigation",
        "bool",
        "Wrap to the other end at document boundaries while browsing.",
        feature_id="core.navigate",
        keywords=("browse", "wrap", "navigation"),
    ),
    SettingSpec(
        "browse_mode_feedback",
        "QUILL browse feedback",
        "navigation",
        "choice",
        "How browse-mode movement is signalled.",
        choices=(
            ("speech", "Speech only"),
            ("sound", "Sound only"),
            ("both", "Speech and sound"),
            ("none", "Silent"),
        ),
        feature_id="core.navigate",
        keywords=("browse", "feedback", "sound", "speech"),
    ),
    SettingSpec(
        "browse_mode_move_detail",
        "QUILL browse move detail",
        "navigation",
        "choice",
        "How much detail is spoken after a browse-mode move completes.",
        choices=(
            ("position", "Line and column"),
            ("line", "Line only"),
            ("none", "Say nothing"),
        ),
        feature_id="core.navigate",
        keywords=("browse", "move", "detail", "line", "position", "announcement"),
    ),
    SettingSpec(
        "browse_mode_preload_cache",
        "Preload QUILL browse cache in background",
        "navigation",
        "bool",
        "Build the navigation cache ahead of first use.",
        feature_id="core.navigate",
        keywords=("browse", "cache", "preload", "quick nav"),
    ),
    SettingSpec(
        "quill_key_timeout_seconds",
        "QUILL key prefix timeout (seconds)",
        "navigation",
        "float",
        (
            "How long the QUILL key prefix waits for a follow-on key before "
            "expiring. 0 means no timeout."
        ),
        minimum=0.0,
        maximum=60.0,
        keywords=("quill key", "timeout", "prefix"),
    ),
    SettingSpec(
        "browse_mode_followon_timeout",
        "Browse mode follow-on timeout",
        "navigation",
        "choice",
        (
            "How long browse mode stays active between follow-on keypresses "
            "after entering with N. Pick a preset or choose Custom to set "
            "your own value in milliseconds."
        ),
        choices=(
            ("instant", "Instant (0 ms)"),
            ("fast", "Fast (1500 ms)"),
            ("normal", "Normal (4000 ms)"),
            ("slow", "Slow (8000 ms)"),
            ("custom", "Custom..."),
            ("unlimited", "Unlimited (no timeout)"),
        ),
        feature_id="core.navigate",
        keywords=("quill key", "browse", "timeout", "follow-on"),
    ),
    SettingSpec(
        "browse_mode_followon_custom_ms",
        "Browse mode follow-on timeout — custom value (milliseconds)",
        "navigation",
        "int",
        ("Used when 'Browse mode follow-on timeout' is set to Custom. 0 means no timeout."),
        minimum=0,
        maximum=60000,
        feature_id="core.navigate",
        keywords=("quill key", "browse", "timeout", "custom", "milliseconds"),
    ),
    # --- Accessibility -----------------------------------------------------
    # --- External file-change watch and safe reload (FEAT-19) --------------
    SettingSpec(
        "external_change_watch_enabled",
        "Watch the open file for external changes",
        "general",
        "bool",
        "Notice when another program changes or deletes the file you are editing "
        "and react safely instead of silently losing or overwriting your work.",
        keywords=("watch", "external", "reload", "file change", "conflict"),
    ),
    SettingSpec(
        "external_change_auto_reload_when_clean",
        "Reload automatically when you have no unsaved edits",
        "general",
        "bool",
        "When the file changes on disk and your buffer is unmodified, reload in "
        "place without moving the cursor. Turn off to be prompted instead.",
        keywords=("reload", "auto", "external", "clean"),
    ),
    SettingSpec(
        "external_change_prompt_on_conflict",
        "Ask before discarding unsaved edits on a conflict",
        "general",
        "bool",
        "When the file changes on disk while you have unsaved edits, offer reload, "
        "keep-mine, or compare. Your text is never overwritten silently.",
        keywords=("conflict", "prompt", "unsaved", "external", "reload"),
    ),
    SettingSpec(
        "external_change_debounce_ms",
        "External-change debounce (milliseconds)",
        "general",
        "int",
        "How long to wait after a change is seen before reacting, so a program "
        "writing a file in several steps is handled once (0 to 10000).",
        minimum=0,
        maximum=10000,
        keywords=("debounce", "external", "timing", "watch"),
    ),
    SettingSpec(
        "quick_nav_debounce_ms",
        "Quick Nav debounce (milliseconds)",
        "navigation",
        "int",
        "How long Quick Nav waits between keystrokes before searching (0 to 2000).",
        minimum=0,
        maximum=2000,
        feature_id="core.navigate",
        keywords=("quick nav", "debounce", "timing"),
    ),
    SettingSpec(
        "quick_nav_min_chars",
        "Quick Nav minimum characters",
        "navigation",
        "int",
        "How many characters Quick Nav needs before it starts matching (1 to 5).",
        minimum=1,
        maximum=5,
        feature_id="core.navigate",
        keywords=("quick nav", "threshold", "characters"),
    ),
    SettingSpec(
        "browse_mode_sticky",
        "Sticky browse mode",
        "navigation",
        "bool",
        "Keep browse mode active after moving instead of returning to editing.",
        feature_id="core.navigate",
        keywords=("browse", "sticky", "navigation"),
    ),
    SettingSpec(
        "quill_key_sound_enter",
        "Custom sound for browse mode entry (WAV file)",
        "navigation",
        "text",
        "WAV file played when entering QUILL browse mode. Blank for default beep.",
        keywords=("quill key", "sound", "earcon", "browse", "enter"),
    ),
    SettingSpec(
        "quill_key_sound_exit",
        "Custom sound for browse mode exit (WAV file)",
        "navigation",
        "text",
        "WAV file played when exiting QUILL browse mode. Blank for default beep.",
        keywords=("quill key", "sound", "earcon", "browse", "exit"),
    ),
    SettingSpec(
        "quill_key_sound_move",
        "Custom sound for browse navigation (WAV file)",
        "navigation",
        "text",
        "WAV file played on each QUILL browse move. Blank for default beep.",
        keywords=("quill key", "sound", "earcon", "browse", "move"),
    ),
    SettingSpec(
        "quill_key_sound_error",
        "Custom sound for browse not-found (WAV file)",
        "navigation",
        "text",
        "WAV file played when a QUILL browse target is not found. Blank for beep.",
        keywords=("quill key", "sound", "earcon", "browse", "error"),
    ),
    SettingSpec(
        "quick_nav_include_headings",
        "Include headings in Quick Nav",
        "navigation",
        "bool",
        "Offer headings as Quick Nav targets.",
        feature_id="core.navigate",
        keywords=("quick nav", "headings", "elements"),
    ),
    SettingSpec(
        "quick_nav_include_links",
        "Include links in Quick Nav",
        "navigation",
        "bool",
        "Offer links as Quick Nav targets.",
        feature_id="core.navigate",
        keywords=("quick nav", "links", "elements"),
    ),
    SettingSpec(
        "quick_nav_include_lists",
        "Include lists in Quick Nav",
        "navigation",
        "bool",
        "Offer lists as Quick Nav targets.",
        feature_id="core.navigate",
        keywords=("quick nav", "lists", "elements"),
    ),
    # --- Accessibility -----------------------------------------------------
    SettingSpec(
        "announcement_braille",
        "Show announcements in braille",
        "accessibility",
        "bool",
        "Send status and informational announcements to a connected braille "
        "display as well as speaking them.",
        feature_id="core.accessibility",
        keywords=("braille", "display", "announcement", "screen reader"),
    ),
    SettingSpec(
        "announcement_braille_style",
        "Braille announcement style",
        "accessibility",
        "choice",
        "Send the spoken wording to the display, or compact position-first labels.",
        choices=(
            ("speech", "Same wording as speech"),
            ("compact", "Compact (p7/87 l14 c3)"),
        ),
        feature_id="core.accessibility",
        keywords=("braille", "compact", "display"),
    ),
    SettingSpec(
        "announcement_braille_sticky_errors",
        "Hold errors on the braille display",
        "accessibility",
        "bool",
        "Keep an error message on the display instead of flashing past it.",
        feature_id="core.accessibility",
        keywords=("braille", "error", "sticky"),
    ),
    SettingSpec(
        "announcement_sounds_in_apps",
        "Sound cues in the companion apps",
        "accessibility",
        "bool",
        "Play earcons in Quill Radio, Cast, Audio Studio and the other apps.",
        feature_id="core.accessibility",
        keywords=("sound", "earcon", "cue", "apps"),
    ),
    SettingSpec(
        "announcement_sound_instead_of_speech_when_quiet",
        "Confirm with a sound in Quiet Mode",
        "accessibility",
        "bool",
        "Play the cue for an action while Quiet Mode keeps speech silent.",
        feature_id="core.accessibility",
        keywords=("quiet", "sound", "cue"),
    ),
    SettingSpec(
        "announcement_echo_history",
        "Keep an announcement history",
        "accessibility",
        "bool",
        "Keep recent announcements for the Spoken Echo. Off keeps nothing and clears the list.",
        feature_id="core.accessibility",
        keywords=("echo", "history", "repeat"),
    ),
    SettingSpec(
        "announcement_severity_interrupt",
        "Interrupt speech for",
        "accessibility",
        "choice",
        "Which announcements cut across the screen reader. Warnings and errors (the default) "
        "includes replies to a command you just gave.",
        choices=(
            ("errors", "Errors only"),
            ("warnings", "Warnings and errors"),
            ("never", "Never interrupt"),
        ),
        feature_id="core.accessibility",
        keywords=("interrupt", "severity", "announcement"),
    ),
    SettingSpec(
        "announcement_backend",
        "Announcement backend",
        "accessibility",
        "choice",
        "How spoken status announcements are delivered.",
        choices=(
            ("auto", "Automatic"),
            ("prism", "PRISM bridge"),
            ("status_only", "Status bar only"),
        ),
        feature_id="core.accessibility",
        keywords=("announcement", "screen reader", "speech"),
    ),
    SettingSpec(
        "find_use_quill_dialog",
        "Use QUILL's own Find dialog",
        "navigation",
        "bool",
        "Ctrl+F and Ctrl+H open QUILL's accessible Find and Replace dialog — "
        "special-character search, a spoken match count as you type, and results "
        "you can review — instead of the standard Windows one. Off by default "
        "while it is validated with every screen reader; the Windows dialog "
        "remains available by turning this off.",
        feature_id="core.app",
        keywords=("find", "replace", "search", "dialog", "special characters"),
    ),
    SettingSpec(
        "announce_dialog_transitions",
        "Announce entering and leaving dialogs",
        "accessibility",
        "bool",
        'Speak "Entered"/"Exited" when a dialog box opens and closes. Off by '
        "default (your screen reader already announces dialogs); turn it on for the cue.",
        feature_id="core.accessibility",
        keywords=("dialog", "announcement", "entered", "exited", "leaving"),
    ),
    SettingSpec(
        "low_resource_mode",
        "Low-resource mode (one model at a time)",
        "performance",
        "bool",
        "Keep only one AI or speech engine loaded at a time and prefer the smallest "
        "model that fits. Trades speed when you switch features for a much smaller "
        "memory footprint. Never turns AI or speech off — it just loads them one at a "
        "time. Helpful on machines with limited RAM.",
        feature_id="core.performance",
        keywords=("memory", "ram", "low", "resource", "footprint", "unload", "model"),
    ),
    SettingSpec(
        "idle_unload_minutes",
        "Unload idle models after (minutes)",
        "performance",
        "int",
        "Free the memory of an AI or speech model that has not been used for this "
        "many minutes; the next use reloads it automatically. Set to 0 to keep models "
        "loaded until you close QUILL.",
        minimum=0,
        maximum=240,
        feature_id="core.performance",
        keywords=("memory", "ram", "idle", "unload", "timeout", "model"),
    ),
    SettingSpec(
        "announce_indent_depth",
        "Announce indentation depth on Tab",
        "accessibility",
        "bool",
        'Speak the new indent depth ("4 spaces" or "1 tab") when Tab or Shift+Tab '
        'indents, instead of just "Indented lines".',
        feature_id="core.accessibility",
        keywords=("indent", "tab", "spaces", "announcement", "depth"),
    ),
    SettingSpec(
        "spoken_echo_on_double_press",
        "Double-press to show the Spoken Echo",
        "accessibility",
        "bool",
        "Double-press an informational command (Describe Formatting, Document "
        "Summary, Context Help, Announce Contrast) to open the Spoken Echo review "
        "dialog instead of re-speaking. The dedicated Echo key always works.",
        feature_id="core.accessibility",
        keywords=("echo", "double-press", "review", "announcement", "virtualize"),
    ),
    SettingSpec(
        "announcement_trace_enabled",
        "Record announcement trace",
        "accessibility",
        "bool",
        "Log announcements for diagnostics (no document content is captured).",
        feature_id="core.accessibility",
        keywords=("trace", "diagnostics", "announcement"),
    ),
    SettingSpec(
        "announcement_startup_tips_enabled",
        "Speak startup readiness and theme contrast announcements",
        "accessibility",
        "bool",
        "When enabled, QUILL speaks the 'Ready' tip after startup and the "
        "contrast ratio after each theme change. Off by default to keep "
        "startup quiet; the announcements still appear in the status bar.",
        feature_id="core.accessibility",
        keywords=("announcement", "startup", "speech", "contrast"),
    ),
    SettingSpec(
        "verbosity_speech_enabled",
        "Speech channel (verbosity)",
        "accessibility",
        "bool",
        "Master gate for the speech output channel. When off, spoken "
        "announcements from built-in startup events and Quillin extensions "
        "are suppressed. The status bar still receives the same text so "
        "sighted and low-vision users see the information. Used as the "
        "shim for the 0.7.1 verbosity rebuild.",
        feature_id="core.accessibility",
        keywords=("speech", "verbosity", "channel", "announcement", "quiet"),
    ),
    SettingSpec(
        "announce_screen_reader_detected",
        "Speak screen-reader detection result at startup",
        "accessibility",
        "bool",
        "When enabled, speaks 'Detected screen reader: <name>. Adaptive "
        "hints enabled.' after the screen-reader probe finishes. Off by "
        "default to keep startup quiet; the result is still placed in the "
        "status bar.",
        feature_id="core.accessibility",
        keywords=("screen reader", "detection", "JAWS", "NVDA", "Narrator"),
    ),
    # --- Sound notifications (QSP) ----------------------------------------
    SettingSpec(
        "sound_enabled",
        "Enable sound notifications",
        "accessibility",
        "bool",
        "Play short earcon sounds for editing events (abbreviation expansion, save, search, etc.).",
        keywords=("sound", "audio", "earcon", "notification", "beep"),
    ),
    SettingSpec(
        "sound_pack_path",
        "Sound pack path",
        "accessibility",
        "text",
        "Path to a .qsp file or folder. Leave blank to use the bundled Ink pack.",
        keywords=("sound", "pack", "qsp", "earcon", "theme"),
    ),
    SettingSpec(
        "sound_volume",
        "Sound notification volume (percent)",
        "accessibility",
        "int",
        "Volume for earcon sounds (0 = silent, 100 = full).",
        minimum=0,
        maximum=100,
        keywords=("sound", "volume", "audio", "earcon"),
    ),
    SettingSpec(
        "sound_keepalive_enabled",
        "Keep the sound device awake",
        "accessibility",
        "bool",
        "Play a silent clip every 20 seconds so USB and Bluetooth audio devices "
        "never power down and clip the start of the next sound. Turn this on if "
        "the first moment of earcons or speech is cut off after a quiet pause.",
        keywords=("sound", "keepalive", "usb", "bluetooth", "clipping", "audio"),
    ),
    SettingSpec(
        "action_feedback",
        "When a command does something, give me",
        "accessibility",
        "choice",
        (
            "How a copy, paste, undo or started selection reports back. A sound "
            "is what QUILL has always done and stays the default. Speak the "
            "action says the word instead, which is what you want before you "
            "have learned the tones. A moment with no sound in the pack speaks "
            "whichever you pick, and a command that could not do what you asked "
            "always says so in words -- this chooses between two kinds of "
            "feedback, never a way to end up with none."
        ),
        choices=_FEEDBACK_CHOICES,
        keywords=("feedback", "earcon", "sound", "speech", "copy", "paste", "undo", "silent"),
    ),
    SettingSpec(
        "find_not_found_feedback",
        "When a search finds nothing, give me",
        "accessibility",
        "choice",
        (
            "Asked separately from the setting above because F3 is pressed in "
            'runs: hearing "Not found" spoken on every press is the '
            "fastest way to end up turning speech off altogether. The status "
            "bar carries the words whichever you pick."
        ),
        choices=_FEEDBACK_CHOICES,
        keywords=("find", "search", "not found", "feedback", "sound", "speech", "f3"),
    ),
    SettingSpec(
        "heading_announce_position",
        "Say a heading's level",
        "accessibility",
        "choice",
        (
            "Where the level goes relative to the heading itself. Before the "
            'text is one sentence QUILL says on its own -- "Heading 2, '
            'Installing" -- and it is the one that survives a jump: pressing '
            "Ctrl+Home or landing on a search hit makes a screen reader cancel "
            "whatever it was about to say, and a level waiting its turn behind "
            "that is never heard at all. After the text lets your reader read "
            "the line and adds the level behind it, which is quieter on "
            "ordinary line-by-line reading. Shared with QUILL Lite."
        ),
        choices=_HEADING_POSITION_CHOICES,
        keywords=("heading", "level", "announce", "before", "after", "order", "speech"),
    ),
    SettingSpec(
        "announce_lists",
        "Say what list the cursor is in",
        "accessibility",
        "bool",
        (
            'Say "Bulleted list, 5 items" entering a list, "Level 2, 3 items" a '
            'rung down, and "Out of list" leaving one -- in Markdown and HTML, '
            "over ul, ol and dl alike. This is the one cue a screen reader gives "
            "you everywhere else: a browser hands it a list with a count, and an "
            "editor hands it characters. Switched separately from the heading "
            "cue (Ctrl+Alt+F5) because reorganising an outline the list level is "
            "the work, and proof-reading the same file it is a phrase between "
            "you and every item."
        ),
        keywords=("list", "bullet", "numbered", "outline", "announce", "level", "nesting"),
    ),
    SettingSpec(
        "sound_events_disabled",
        "Silenced sound events",
        "accessibility",
        "text",
        "Comma-separated list of sound event IDs to silence, e.g. transcription_word_inserted.",
        keywords=("sound", "disable", "mute", "earcon", "events"),
    ),
    SettingSpec(
        "voice_preview_announce_generating",
        'Announce "Generating preview, please wait" for slow voice previews',
        "accessibility",
        "bool",
        (
            "When a voice preview (Voice Browser, or Test in Download Optional "
            "Components) takes a moment to synthesize, speak a short heads-up "
            "so it's clear something is happening. The matching earcon is "
            "configured separately in the Sound Events dialog."
        ),
        keywords=("voice", "preview", "generating", "please wait", "announce", "sound"),
    ),
    SettingSpec(
        "verbosity_collapse_repeats",
        "Collapse repeated announcements",
        "accessibility",
        "bool",
        "Skip speaking the same announcement again when it repeats within a moment "
        "(for example, holding a key at a boundary). The status bar still updates.",
        keywords=("verbosity", "announcement", "repeat", "collapse", "spam", "duplicate"),
    ),
    SettingSpec(
        "verbosity_max_announcements_per_window",
        "Announcement budget (per 5 seconds)",
        "accessibility",
        "int",
        "Cap how many announcements are spoken in a 5-second window to avoid floods "
        "(0 means no cap). Suppressed announcements still appear on the status bar.",
        minimum=0,
        maximum=1000,
        keywords=("verbosity", "announcement", "budget", "limit", "flood", "throttle"),
    ),
    SettingSpec(
        "indent_tone_scale",
        "Indentation tones",
        "accessibility",
        "choice",
        "Play a pitched tone as the caret moves across indent levels. The tone rises "
        "as you go deeper and falls as you come back out. Choose the musical scale, or "
        "Off to disable.",
        choices=(
            ("", "Off"),
            ("pentatonic", "Pentatonic (no dissonance)"),
            ("whole_tone", "Whole tone (even steps)"),
            ("diatonic", "Diatonic C major (familiar)"),
            ("chromatic", "Chromatic (one semitone per level)"),
        ),
        keywords=("sound", "indent", "indentation", "tone", "pitch", "code", "earcon"),
    ),
    # --- Read Aloud --------------------------------------------------------
    SettingSpec(
        "announcement_verbosity",
        "Announcement verbosity",
        "accessibility",
        "choice",
        "Overall chattiness of spoken status announcements.",
        choices=(
            ("minimal", "Minimal"),
            ("normal", "Normal"),
            ("verbose", "Verbose"),
        ),
        feature_id="core.accessibility",
        keywords=("verbosity", "announcements", "chatty", "speech"),
    ),
    SettingSpec(
        "announce_wrap",
        "Announce search and navigation wrap",
        "accessibility",
        "bool",
        "Speak a notice when a search or navigation wraps around.",
        feature_id="core.accessibility",
        keywords=("announce", "wrap", "navigation"),
    ),
    SettingSpec(
        "announce_counts",
        "Announce word and character counts",
        "accessibility",
        "bool",
        "Speak word and character counts when they are requested.",
        feature_id="core.accessibility",
        keywords=("announce", "counts", "words"),
    ),
    SettingSpec(
        "announce_mode_changes",
        "Announce mode entry and expiry",
        "accessibility",
        "bool",
        "Speak when a mode such as browse or the QUILL key is entered or expires.",
        feature_id="core.accessibility",
        keywords=("announce", "mode", "browse", "quill key"),
    ),
    SettingSpec(
        "announce_spelling",
        "Announce spelling results",
        "accessibility",
        "bool",
        "Speak spelling feedback such as misspelling counts.",
        feature_id="core.accessibility",
        keywords=("announce", "spelling", "spell check"),
    ),
    SettingSpec(
        "announce_punctuation_level",
        "Spoken punctuation level",
        "accessibility",
        "choice",
        "How much punctuation announcements include.",
        choices=(
            ("none", "None"),
            ("some", "Some"),
            ("most", "Most"),
            ("all", "All"),
        ),
        feature_id="core.accessibility",
        keywords=("punctuation", "announce", "speech"),
    ),
    SettingSpec(
        "font_name",
        "Editor font",
        "editing",
        "str",
        (
            "The typeface the editor draws in. Empty means whatever the system "
            "picks, which is the right answer for anybody who has never chosen. "
            "It changes what you see and nothing about the file: the face is "
            "never written into a document. Format > Font... is the chooser, "
            "and QUILL Lite reads the same setting."
        ),
        keywords=("font", "typeface", "face", "editor", "low vision", "size"),
    ),
    SettingSpec(
        "font_size",
        "Editor text size (points)",
        "editing",
        "int",
        (
            "How big the editor's text is, in points, from 6 to 72. Control "
            "plus, Control minus and Control 0 change it without leaving the "
            "document -- Notepad's own three keys. In a rich text document the "
            "same keys zoom the view instead of resizing the runs, because run "
            "sizes are the heading ladder and resizing them would re-level "
            "every heading."
        ),
        minimum=6,
        maximum=72,
        keywords=("font", "size", "zoom", "text size", "low vision", "bigger"),
    ),
    SettingSpec(
        "announcement_throttle_ms",
        "Announcement throttle (milliseconds)",
        "accessibility",
        "int",
        "Minimum gap between spoken announcements; 0 means no throttle (0 to 2000).",
        minimum=0,
        maximum=2000,
        feature_id="core.accessibility",
        keywords=("throttle", "announcements", "timing"),
    ),
    # --- Background monitors (the shared policy triple) ---------------------
    # Every background watcher exposes the same three controls: how often it
    # checks, whether the check itself is audible, and whether a result
    # interrupts speech. See quill/core/monitor_policy.py. The watched-folder
    # trio lives in the Watch Folders group beside its siblings; the rest live
    # here, because until now none of them had a home at all.
    SettingSpec(
        "weather_monitor_audible_tick",
        "Weather check: play a sound on each check",
        "accessibility",
        "bool",
        "Play a short tick every time weather monitoring checks for alerts, so "
        "you can hear that the watch is still running.",
        keywords=("weather", "monitor", "tick", "sound", "earcon", "check"),
    ),
    SettingSpec(
        "weather_monitor_interrupt_speech",
        "Weather check: let results interrupt speech",
        "accessibility",
        "bool",
        "Announce weather changes immediately, cutting across whatever is being "
        "spoken. Off means they wait their turn. Severe alerts always interrupt.",
        keywords=("weather", "monitor", "interrupt", "speech", "announce"),
    ),
    SettingSpec(
        "podcast_check_enabled",
        "Check podcast feeds in the background",
        "accessibility",
        "bool",
        "Look for new episodes on a timer, not only when you ask. Off by default; feeds "
        "are read, never audio. Quill Radio checks too; whichever is first, the other skips.",
        keywords=("podcast", "feed", "check", "background", "new episodes"),
    ),
    SettingSpec(
        "podcast_check_interval_minutes",
        "Podcast check: how often (minutes)",
        "accessibility",
        "int",
        "How often feeds are checked. Reads episode lists only, and skips paused shows.",
        minimum=5,
        maximum=1440,
        keywords=("podcast", "feed", "interval", "minutes", "poll", "check"),
    ),
    SettingSpec(
        "podcast_check_audible_tick",
        "Podcast check: play a sound on each check",
        "accessibility",
        "bool",
        "Play a short tick every time podcast feeds are checked, so silence "
        "means the check stopped rather than found nothing.",
        keywords=("podcast", "tick", "sound", "earcon", "check", "monitor"),
    ),
    SettingSpec(
        "podcast_check_interrupt_speech",
        "Podcast check: let results interrupt speech",
        "accessibility",
        "bool",
        "Announce new episodes immediately, cutting across whatever is being "
        "spoken. Off means the notice waits its turn.",
        keywords=("podcast", "interrupt", "speech", "announce", "new episodes"),
    ),
    # --- Read Aloud --------------------------------------------------------
    SettingSpec(
        "read_aloud_engine",
        "Read Aloud engine",
        "read_aloud",
        "choice",
        "Speech engine used for read aloud.",
        choices=(
            ("sapi5", "Windows (SAPI 5)"),
            ("dectalk", "DECtalk"),
            ("piper", "Piper"),
            ("kokoro", "Kokoro"),
            ("phonon", "Phonon"),
            ("espeak", "eSpeak"),
            ("macos", "macOS (system voice)"),
            ("elevenlabs", "ElevenLabs (premium cloud)"),
        ),
        feature_id="core.read_aloud",
        keywords=("read aloud", "tts", "voice", "engine", "elevenlabs"),
    ),
    SettingSpec(
        "read_aloud_elevenlabs_voice",
        "ElevenLabs Read Aloud voice",
        "read_aloud",
        "text",
        "The ElevenLabs voice id used when Read Aloud is set to the ElevenLabs engine. "
        "Pick one in the Voice Browser; blank uses the default voice.",
        feature_id="core.read_aloud",
        keywords=("read aloud", "elevenlabs", "voice", "cloud"),
    ),
    SettingSpec(
        "read_aloud_elevenlabs_model",
        "ElevenLabs Read Aloud model",
        "read_aloud",
        "text",
        "The ElevenLabs model id used for Read Aloud (blank uses the high-quality "
        "multilingual default; eleven_flash_v2_5 is faster and cheaper).",
        feature_id="core.read_aloud",
        keywords=("read aloud", "elevenlabs", "model", "cloud"),
    ),
    SettingSpec(
        "ai_tts_provider",
        "AI Voice provider",
        "read_aloud",
        "choice",
        "Cloud provider for the AI Voice read-aloud and audio export actions. "
        "ElevenLabs is audio-export only and needs the optional elevenlabs extra.",
        choices=(
            ("openai", "OpenAI"),
            ("gemini", "Google Gemini"),
            ("elevenlabs", "ElevenLabs (export only)"),
        ),
        feature_id="core.read_aloud",
        keywords=("ai voice", "cloud tts", "openai", "gemini", "elevenlabs", "provider"),
    ),
    SettingSpec(
        "ai_tts_model",
        "AI Voice model",
        "read_aloud",
        "choice",
        "Model used by the selected AI Voice provider (blank uses the provider default).",
        choices=(
            ("", "Provider default"),
            ("tts-1", "OpenAI: tts-1 (fast)"),
            ("tts-1-hd", "OpenAI: tts-1-hd (higher quality)"),
            ("gemini-2.5-flash-preview-tts", "Gemini: 2.5 Flash (fast)"),
            ("gemini-2.5-pro-preview-tts", "Gemini: 2.5 Pro (higher quality)"),
            ("eleven_multilingual_v2", "ElevenLabs: Multilingual v2 (high quality)"),
            ("eleven_flash_v2_5", "ElevenLabs: Flash v2.5 (fast)"),
        ),
        feature_id="core.read_aloud",
        keywords=("ai voice", "cloud tts", "model"),
    ),
    SettingSpec(
        "ai_tts_voice",
        "AI Voice",
        "read_aloud",
        "choice",
        "Voice for the AI Voice provider (blank uses the provider default). "
        "Pick a voice that matches the selected provider.",
        choices=_ai_tts_voice_choices(),
        feature_id="core.read_aloud",
        keywords=("ai voice", "cloud tts", "voice"),
    ),
    SettingSpec(
        "ai_voice_reply_mode",
        "Voice question reply",
        "ai",
        "choice",
        "How Ask Quill delivers a reply when you asked by voice (Ctrl+F9). "
        "Announcement and text stay offline and cost nothing. AI voice reads the "
        "reply with the cloud voice above, which is billed per character and "
        "sends the reply text to that provider.",
        choices=(
            ("announce", "Announce a short summary (default, offline)"),
            ("text", "Show as text only, do not speak"),
            ("local_tts", "Read aloud with QUILL's own voice (offline)"),
            ("ai_voice", "Read aloud with the AI voice (cloud, billed)"),
        ),
        feature_id="core.ai",
        keywords=("voice", "reply", "spoken", "ask quill", "ai voice", "tts"),
    ),
    SettingSpec(
        "ai_voice_reply_announce_limit",
        "Announcement length limit (characters)",
        "ai",
        "int",
        "Characters spoken when the reply mode is an announcement. The full "
        "reply is always in the transcript. 0 announces the whole reply.",
        minimum=0,
        maximum=2000,
        feature_id="core.ai",
        keywords=("voice", "reply", "announcement", "length", "truncate"),
    ),
    SettingSpec(
        "read_aloud_rate",
        "Read Aloud rate (words per minute)",
        "read_aloud",
        "int",
        "Words per minute for the system engine (80 to 450).",
        minimum=80,
        maximum=450,
        feature_id="core.read_aloud",
        keywords=("read aloud", "rate", "speed"),
    ),
    SettingSpec(
        "read_aloud_volume",
        "Read Aloud volume (percent)",
        "read_aloud",
        "int",
        "Playback volume percentage (0 to 100).",
        minimum=0,
        maximum=100,
        feature_id="core.read_aloud",
        keywords=("read aloud", "volume"),
    ),
    SettingSpec(
        "read_aloud_pitch",
        "Read Aloud pitch",
        "read_aloud",
        "int",
        "Voice pitch (0 to 100).",
        minimum=0,
        maximum=100,
        feature_id="core.read_aloud",
        keywords=("read aloud", "pitch"),
    ),
    SettingSpec(
        "read_aloud_sentence_pause_ms",
        "Read Aloud sentence pause (milliseconds)",
        "read_aloud",
        "int",
        "Extra pause inserted between sentences during read aloud (0 to 2000).",
        minimum=0,
        maximum=2000,
        feature_id="core.read_aloud",
        keywords=("read aloud", "pause", "pacing", "timing"),
    ),
    SettingSpec(
        "read_aloud_follow_cursor",
        "Move cursor to follow Read Aloud",
        "read_aloud",
        "bool",
        "Select each sentence in the editor as it is spoken so you can follow "
        "along. Off by default, because with a screen reader running this makes "
        "it announce the selection over the Read Aloud voice. Turn it on if you "
        "want the cursor to track what is being read.",
        feature_id="core.read_aloud",
        keywords=("read aloud", "follow", "cursor", "highlight", "selection", "screen reader"),
    ),
    # --- AI and assistant --------------------------------------------------
    SettingSpec(
        "assistant_enabled",
        "Enable writing assistant",
        "ai",
        "bool",
        "Turn the local writing assistant on.",
        feature_id="future.ai",
        keywords=("assistant", "ai", "writing"),
    ),
    SettingSpec(
        "assistant_prompt_style",
        "Assistant prompt style",
        "ai",
        "choice",
        "The tone the assistant uses.",
        choices=(
            ("balanced", "Balanced"),
            ("concise", "Concise"),
            ("gentle", "Gentle"),
            ("technical", "Technical"),
        ),
        feature_id="future.ai",
        keywords=("assistant", "tone", "style", "prompt"),
    ),
    SettingSpec(
        "ai_chat_default_provider",
        "Ask AI default provider",
        "ai",
        "choice",
        "Default provider selected when the Ask AI dialog opens.",
        choices=(
            ("", "First available provider"),
            ("ollama", "Ollama (local)"),
            ("openai", "OpenAI"),
            ("claude", "Claude (Anthropic)"),
            ("openrouter", "OpenRouter"),
            ("gemini", "Google Gemini"),
            ("custom", "Custom endpoint"),
        ),
        keywords=("ai", "chat", "provider", "ollama", "openai", "claude", "openrouter", "gemini"),
    ),
    SettingSpec(
        "ai_chat_default_model",
        "Ask AI default model",
        "ai",
        "text",
        "Default model ID selected when the Ask AI dialog opens."
        " Leave blank to use the first model in the list.",
        keywords=("ai", "chat", "model"),
    ),
    SettingSpec(
        "ollama_base_url",
        "Ollama base URL",
        "ai",
        "text",
        "Base URL for the Ollama server. Default: http://localhost:11434",
        keywords=("ollama", "ai", "local", "url"),
    ),
    SettingSpec(
        "ai_prompt_default_model",
        "AI prompt default model",
        "ai",
        "text",
        "Default model ID used when running prompt-library prompts."
        " Leave blank to fall back to the Ask AI default model.",
        keywords=("ai", "prompt", "model", "prompt library", "grammar"),
    ),
    SettingSpec(
        "vision_default_prompt_style",
        "Default image description style",
        "ai",
        "text",
        "The prompt style used when describing images with AI. Defaults to 'accessibility'.",
        keywords=("vision", "image", "description", "prompt", "style", "accessibility"),
    ),
    SettingSpec(
        "vision_prompt_picker_enabled",
        "Show style picker before image description",
        "ai",
        "bool",
        "When enabled, a style picker appears before each image description"
        " so you can choose a different prompt style each time.",
        keywords=("vision", "image", "description", "picker", "style"),
    ),
    SettingSpec(
        "vision_disabled_builtin_styles",
        "Disabled built-in image prompt styles",
        "ai",
        "text",
        "List of built-in style IDs to hide from the style picker.",
        keywords=("vision", "image", "description", "disabled", "hidden"),
    ),
    SettingSpec(
        "vision_custom_prompts",
        "Custom image prompt styles",
        "ai",
        "text",
        "User-defined image description prompt styles.",
        keywords=("vision", "image", "description", "custom", "prompt"),
    ),
    # #622: when an unhandled exception crashes QUILL, offer a dialog
    # that lets the user review a redacted preview and choose whether to
    # email it to support. When disabled the local crash file is still
    # saved to app_data_dir()/crash-reports. The field name predates the
    # 2026-09-26 move from GitHub issues to email and is kept so existing
    # settings files keep their choice.
    SettingSpec(
        "auto_ask_crash_submit",
        "Offer to email crash reports to support",
        "general",
        "bool",
        "When an unhandled exception closes QUILL, show a dialog that "
        "lets you review a redacted summary (recent commands, "
        "environment, last frames of the traceback) and choose whether "
        "to email it to support@community-access.org. Email support "
        "opens your own mail program with the report written; nothing "
        "is sent until you send it there, and personal data is scrubbed "
        "first. The local crash file is always saved even when this "
        "option is off.",
        keywords=("crash", "report", "support", "email", "send", "diagnostics"),
    ),
    # --- Transcription -----------------------------------------------------
    SettingSpec(
        "notify_transcription_finished",
        "Notify when a transcription finishes",
        "transcription",
        "bool",
        "A Windows notification, Transcript ready, when a transcription or a model "
        "download finishes while QUILL is not in front; choosing it opens the result. "
        "Off, QUILL says the result instead. A failure is always told.",
        keywords=("notification", "toast", "transcription", "transcript", "download"),
    ),
    SettingSpec(
        "toasts_enabled",
        "Show Windows notifications for transcriptions and downloads",
        "transcription",
        "bool",
        "Off, QUILL shows no Windows notification for a transcription or a model "
        "download, failures included, and says the result aloud instead.",
        keywords=("notification", "toast", "desktop", "pop-up"),
    ),
    SettingSpec(
        "bw_provider_mode",
        "Transcription provider preference",
        "transcription",
        "choice",
        "Prefer on-device or cloud transcription providers.",
        choices=(("local_first", "Local first"), ("cloud_first", "Cloud first")),
        feature_id="core.bw_providers",
        keywords=("transcription", "whisper", "provider", "cloud", "local"),
    ),
    SettingSpec(
        "bw_show_cloud_providers",
        "Show cloud transcription providers",
        "transcription",
        "bool",
        "List cloud providers alongside on-device ones.",
        feature_id="core.bw_providers",
        keywords=("transcription", "cloud", "providers"),
    ),
    SettingSpec(
        "bw_auto_open_status_page_on_download_start",
        "Auto-open Status Page on model download",
        "transcription",
        "bool",
        "Open the Status Page when a speech-model download starts.",
        feature_id="core.bw_transcription",
        keywords=("transcription", "status page", "download"),
    ),
    SettingSpec(
        "status_page_refresh_announcement_cadence",
        "Status page refresh announcements",
        "transcription",
        "choice",
        "How often the Status Page speaks refresh updates.",
        choices=(
            ("quiet", "Quiet"),
            ("normal", "Normal"),
            ("verbose", "Verbose"),
        ),
        feature_id="core.bw_transcription",
        keywords=("status page", "announcements", "cadence"),
    ),
    SettingSpec(
        "bw_safe_mode_lock",
        "QUILL Whisperer safe mode lock",
        "transcription",
        "bool",
        "Block download and retry actions while keeping status surfaces.",
        feature_id="core.bw_transcription",
        keywords=("transcription", "safe mode", "lock"),
    ),
    SettingSpec(
        "voice_commands_enabled",
        "Voice commands (push-to-talk)",
        "transcription",
        "bool",
        "Enable the offline Voice Command tool: run it, speak one command "
        "(like 'save file' or 'word count'), and QUILL acts. Commands are "
        "limited to a safe, non-destructive allowlist. Disabled in Safe Mode.",
        feature_id="core.voice_commands",
        keywords=("voice commands", "hey quill", "push to talk", "speech"),
    ),
    SettingSpec(
        "voice_conversation_enabled",
        "Voice conversation mode",
        "transcription",
        "bool",
        "Turn one Voice Command into a hands-free conversation: after each "
        "command QUILL keeps listening for a short follow-up window, with warm "
        "audio cues for every state. Requires voice commands; off in Safe Mode.",
        feature_id="core.voice_commands",
        keywords=("voice conversation", "hey quill", "hands-free", "follow-up"),
    ),
    SettingSpec(
        "voice_conversation_silence_ms",
        "Conversation: pause before a command ends (ms)",
        "transcription",
        "int",
        "How long a pause ends what you are saying, in milliseconds. Longer "
        "gives you more time to think; shorter feels snappier. 0 uses the "
        "engine default.",
        feature_id="core.voice_commands",
        minimum=0,
        maximum=10000,
        keywords=("voice conversation", "silence", "timing"),
    ),
    SettingSpec(
        "voice_conversation_review_ms",
        "Conversation: cancel window before acting (ms)",
        "transcription",
        "int",
        "A brief beat after QUILL recognizes a command during which you can "
        "say 'cancel' before it runs, in milliseconds. 0 acts immediately.",
        feature_id="core.voice_commands",
        minimum=0,
        maximum=5000,
        keywords=("voice conversation", "cancel", "review", "timing"),
    ),
    SettingSpec(
        "voice_conversation_followup_ms",
        "Conversation: keep listening after a command (ms)",
        "transcription",
        "int",
        "How long QUILL stays listening for a follow-up command after acting, "
        "in milliseconds, so you can chain commands without re-arming. "
        "0 turns off the follow-up window.",
        feature_id="core.voice_commands",
        minimum=0,
        maximum=60000,
        keywords=("voice conversation", "follow-up", "timing"),
    ),
    SettingSpec(
        "voice_conversation_thinking_ms",
        "Conversation: 'still working' tick interval (ms)",
        "transcription",
        "int",
        "How often a soft tick plays while QUILL is working, in milliseconds, "
        "so a wait is never silent. 0 turns off the tick.",
        feature_id="core.voice_commands",
        minimum=0,
        maximum=10000,
        keywords=("voice conversation", "thinking", "tick", "timing"),
    ),
    SettingSpec(
        "voice_recognition_engine",
        "Voice recognition engine",
        "transcription",
        "choice",
        "Which on-device engine powers the voice features (Voice Command, "
        "Conversation Mode, Hey QUILL). 'Follow main engine' uses your usual "
        "speech engine; 'whisper.cpp' favors accuracy; 'Moonshine tiny' is fast, "
        "light and built in (English only), best for the always-listening wake "
        "word. Falls back to your main engine if the chosen one is missing.",
        feature_id="core.voice_commands",
        choices=(
            ("", "Follow main engine"),
            ("whispercpp", "whisper.cpp (accurate)"),
            ("moonshine_tiny", "Moonshine tiny (fast, light)"),
        ),
        keywords=("voice engine", "moonshine", "whisper", "recognition", "wake word"),
    ),
    SettingSpec(
        "voice_conversation_user_name",
        "Conversation: your name (optional)",
        "transcription",
        "str",
        "An optional name QUILL uses in spoken prompts, like 'Listening, Jeff.' "
        "Leave blank for neutral prompts.",
        feature_id="core.voice_commands",
        keywords=("voice conversation", "name", "personalize"),
    ),
    SettingSpec(
        "voice_conversation_spoken_cues",
        "Conversation: speak prompts aloud",
        "transcription",
        "bool",
        "Speak the welcome and follow-up prompts aloud with the read-aloud "
        "voice. Off by default when a screen reader is running so QUILL does "
        "not talk over it; the audio cues and status still convey each state.",
        feature_id="core.voice_commands",
        keywords=("voice conversation", "spoken", "prompts", "text to speech"),
    ),
    SettingSpec(
        "voice_wakeword_enabled",
        "Listen for 'Hey QUILL' (wake word)",
        "transcription",
        "bool",
        "Listen continuously, on-device, for 'Hey QUILL' so you can start a command without the "
        "keyboard. The same switch as Tools, Speech, Listen for Hey QUILL. Needs voice commands; "
        "off in Safe Mode. The microphone stays on while this is on.",
        feature_id="core.voice_commands",
        keywords=("wake word", "hey quill", "always listening", "hands-free"),
    ),
    SettingSpec(
        "voice_wakeword_persist",
        "Keep listening for 'Hey QUILL' across restarts",
        "transcription",
        "bool",
        "By default, always-listening turns itself off when QUILL closes, so a "
        "live microphone is never a surprise on the next launch. Turn this on "
        "to have QUILL resume listening automatically at startup.",
        feature_id="core.voice_commands",
        keywords=("wake word", "persist", "startup", "always listening"),
    ),
    # --- Watch Folders -----------------------------------------------------
    SettingSpec(
        "watch_folder_enabled",
        "Enable folder watching by default",
        "watch",
        "bool",
        "Start watching your enabled watch folder profiles each time QUILL starts.",
        feature_id="core.watch",
        keywords=("watch", "folder", "automation", "monitor"),
    ),
    SettingSpec(
        "watch_folder_path",
        "Default watch folder",
        "watch",
        "text",
        "A folder QUILL watches without a profile; each new supported file in it is opened.",
        feature_id="core.watch",
        keywords=("watch", "folder", "path", "directory"),
    ),
    SettingSpec(
        "watch_folder_include_subfolders",
        "Include subfolders",
        "watch",
        "bool",
        "Also open files in folders inside the default watch folder.",
        feature_id="core.watch",
        keywords=("watch", "subfolders", "recursive"),
    ),
    SettingSpec(
        "watch_folder_process_existing",
        "Process existing files on start",
        "watch",
        "bool",
        "Also open files already in the default watch folder when watching begins.",
        feature_id="core.watch",
        keywords=("watch", "existing", "backlog"),
    ),
    SettingSpec(
        "watch_folder_auto_start",
        "Start watching automatically",
        "watch",
        "bool",
        "Watch the default watch folder from launch for as long as QUILL runs. Not in Safe Mode.",
        feature_id="core.watch",
        keywords=("watch", "auto start", "startup"),
    ),
    SettingSpec(
        "watch_folder_poll_interval_seconds",
        "Poll interval (seconds)",
        "watch",
        "int",
        "How often the watched folder is checked for changes (2 to 300).",
        feature_id="core.watch",
        minimum=2,
        maximum=300,
        keywords=("watch", "poll", "interval", "seconds"),
    ),
    SettingSpec(
        "watch_folder_audible_tick",
        "Watch folder: play a sound on each check",
        "watch",
        "bool",
        "Play a short tick every time the watched folder is checked, so "
        "silence means the watcher stopped rather than found nothing.",
        feature_id="core.watch",
        keywords=("watch", "tick", "sound", "earcon", "monitor"),
    ),
    SettingSpec(
        "watch_folder_interrupt_speech",
        "Watch folder: let results interrupt speech",
        "watch",
        "bool",
        "Announce a newly opened file immediately, cutting across whatever is "
        "being spoken. Off means the notice waits its turn.",
        feature_id="core.watch",
        keywords=("watch", "interrupt", "speech", "announce"),
    ),
    # --- Updates -----------------------------------------------------------
    SettingSpec(
        "auto_check_updates",
        "Check for updates on startup",
        "admin",
        "bool",
        "Look for a newer release each time QUILL starts. This check also "
        "delivers signed safety advisories - the rare notice that temporarily "
        "disables a specific shipped feature if the community reports it is "
        "misbehaving - so leaving it on keeps that protection current. On by "
        "default; the check fetches QUILL's own signed feed and sends nothing "
        "about you or your documents.",
        feature_id="core.updates",
        keywords=("updates", "startup", "check", "safety", "advisory"),
    ),
    SettingSpec(
        "beta_updates",
        "Release channel",
        "admin",
        "bool",
        "Stable, Beta or Dev. Change it with the button here or Help, Release Channel.",
        feature_id="core.updates",
        keywords=("updates", "beta", "dev", "stable", "channel", "release", "prerelease"),
    ),
    # --- Integration and Context Menu --------------------------------------
    SettingSpec(
        "shell_integration_enabled",
        "Show QUILL in the file-manager right-click menu",
        "integration",
        "bool",
        "Add QUILL's enabled verbs to the file manager context menu.",
        keywords=("context menu", "right click", "explorer", "send to", "shell"),
    ),
    SettingSpec(
        "shell_file_types",
        "File types offered to QUILL",
        "integration",
        "choice",
        "Which files get QUILL's right-click commands (audio and video follow Convert).",
        choices=(
            ("images", "Images only"),
            ("images_pdf", "Images and PDF"),
            ("images_pdf_docs", "Images, PDF, and text documents"),
        ),
        keywords=("file types", "images", "pdf", "documents"),
    ),
    SettingSpec(
        "shell_verb_open",
        "Offer \u201cOpen in QUILL\u201d",
        "integration",
        "bool",
        "Add an \u201cOpen in QUILL\u201d verb for supported text documents.",
        keywords=("open", "context menu", "verb"),
    ),
    SettingSpec(
        "shell_verb_ocr",
        "Offer \u201cOCR with QUILL\u201d",
        "integration",
        "bool",
        "Add an OCR-to-text verb for images and PDF files.",
        feature_id="core.ocr",
        keywords=("ocr", "image", "pdf", "context menu", "verb"),
    ),
    SettingSpec(
        "shell_verb_ocr_structured",
        "Offer \u201cOCR with QUILL (structured Markdown)\u201d",
        "integration",
        "bool",
        "Add an AI-assisted OCR verb that returns structured Markdown.",
        feature_id="core.ocr",
        keywords=("ocr", "markdown", "structured", "ai", "context menu"),
    ),
    SettingSpec(
        "shell_verb_read",
        "Offer \u201cRead aloud in QUILL\u201d",
        "integration",
        "bool",
        "Add a verb that opens a file and starts reading it aloud.",
        feature_id="read_aloud",
        keywords=("read aloud", "speech", "context menu", "verb"),
    ),
    SettingSpec(
        "shell_verb_convert",
        "Offer \u201cConvert with QUILL\u201d",
        "integration",
        "bool",
        "Add a verb that opens an audio or video file in Quill Converter to change its format.",
        keywords=("convert", "audio", "video", "context menu", "verb"),
    ),
    # --- Multi-press -------------------------------------------------------
    SettingSpec(
        "multi_press_window_ms",
        "Multi-press time window (ms)",
        "editing",
        "int",
        "How long QUILL waits for a second or third keypress before treating "
        "the first as a single press. Applies to Copy Tray and Command Palette "
        "multi-press actions, and Document Statistics' second press. 300 ms "
        "suits fast typists; 500 ms helps motor control differences. Default: 400.",
        minimum=100,
        maximum=1000,
        keywords=("multi press", "double press", "copy tray", "keyboard", "timer"),
    ),
    # --- Administration: developer tools, security, updates, and settings management ---
    SettingSpec(
        "console_enabled",
        "Enable Developer Console",
        "admin",
        "bool",
        "When on, the Python and TypeScript developer consoles are available "
        "under Tools > Advanced > Developer Console. Off by default for "
        "Essential and Writer profiles.",
        keywords=("developer console", "qdc", "scripting", "python", "automation"),
        feature_id="core.developer_console",
    ),
    SettingSpec(
        "console_python_timeout",
        "Python console execution timeout (seconds)",
        "admin",
        "int",
        "Seconds a Python console command may run before QUILL stops it. Default: 30.",
        minimum=5,
        maximum=300,
        keywords=("developer console", "python", "timeout"),
        feature_id="core.developer_console",
    ),
    SettingSpec(
        "console_typescript_timeout",
        "TypeScript console execution timeout (seconds)",
        "admin",
        "int",
        "Maximum seconds a TypeScript console command may run before the "
        "Node worker is restarted. Default: 30.",
        minimum=5,
        maximum=300,
        keywords=("developer console", "typescript", "node", "timeout"),
        feature_id="core.developer_console.typescript",
    ),
    SettingSpec(
        "ssh_trust_first_use",
        "Trust SSH hosts on first connection",
        "admin",
        "bool",
        "When on, QUILL remembers a host key the first time it is seen "
        "(paramiko AutoAddPolicy). When off, the safer default, an "
        "unknown host key rejects the connection so you notice the "
        "mismatch. Off unless you have a specific reason to change it.",
        keywords=("ssh", "host key", "trust", "paramiko", "security"),
    ),
    # --- Braille editor fix (#616/#813) --------------------------------------
    # The QuillRichEdit braille fix, promoted from the Experimental tab after
    # live JAWS + braille testing confirmed it (2026-07). Two checkboxes own the
    # whole fix; both default ON and are forced on for upgraders (the retired
    # experimental overrides are dropped on load). No feature_id: the fix applies
    # to the editor itself, so the checkboxes are always visible.
    SettingSpec(
        "braille_editor_system_edit_fix",
        "Fix braille cell alignment and selection dots (recommended)",
        "braille",
        "bool",
        (
            "Applies the system-edit emulation to the editor so braille displays "
            "show text from cell 1 and mark selections with dots 7-8. Leave on "
            "unless a specific display misbehaves. Windows only. RESTART QUILL "
            "to apply everywhere."
        ),
        keywords=("braille", "cell", "alignment", "selection", "dots", "jaws", "fix", "editor"),
    ),
    SettingSpec(
        "braille_editor_hide_border",
        "Hide editor border (required for braille cell alignment)",
        "braille",
        "bool",
        (
            "Draws the editor with no border. Warning: showing the editor border "
            "breaks braille cell alignment — text will no longer start at cell 1. "
            "Leave this checked unless you do not use a braille display. RESTART "
            "QUILL after changing this."
        ),
        keywords=("braille", "border", "cell", "alignment", "frame", "editor"),
    ),
    # --- Braille Mode (BR-008) ---------------------------------------------
    SettingSpec(
        "braille_cells_per_line",
        "Cells per line",
        "braille",
        "int",
        "How many characters a single braille line holds. NABCC literature "
        "ranges from 28 (jumbo) to 42 (wide). 40 matches BANA and is the default.",
        minimum=28,
        maximum=42,
        keywords=("braille", "cells", "line width", "page width", "brf"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_lines_per_page",
        "Lines per page",
        "braille",
        "int",
        "How many lines fit on one braille page. BANA hard copy is 25, "
        "Braille Blaster sized embosser paper is 20-30.",
        minimum=20,
        maximum=30,
        keywords=("braille", "lines", "page height", "brf"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_use_form_feeds",
        "Use form feeds for page breaks",
        "braille",
        "bool",
        "When on (the default), form-feed characters in a BRF file are page breaks. Off counts "
        "pages by page size alone.",
        keywords=("braille", "form feed", "page break", "brf"),
        feature_id="core.braille",
    ),
    # --- Page indicator (#872) ---------------------------------------------
    SettingSpec(
        "page_estimate_words_per_page",
        "Estimated words per page",
        "navigation",
        "int",
        "Used only for documents without real page breaks (plain text, "
        "Markdown, most DOCX files) to estimate a page count from word "
        "count. This is an approximation, not an exact printed page count -- "
        "it does not account for fonts, margins, or paper size.",
        minimum=150,
        maximum=600,
        keywords=("page", "page count", "page number", "status bar", "estimate"),
        feature_id="core.editor",
    ),
    SettingSpec(
        "braille_calculate_pages",
        "Calculate pages from geometry",
        "braille",
        "bool",
        "When a braille file has no page breaks, work out its pages from your page size. Off "
        "reads such a file as one long page.",
        keywords=("braille", "calculate", "geometry", "page break", "brf"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_save_sidecar",
        "Write sidecar on save",
        "braille",
        "bool",
        "When on, saving a BRF file also writes a matching .brf.json sidecar "
        "stamping the profile, line-ending report, and BOM presence so other "
        "tools can recover the reading context.",
        keywords=("braille", "sidecar", "json", "save", "brf"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_status_verbosity",
        "Status verbosity",
        "braille",
        "choice",
        "How much of the braille position to announce and display. "
        "'brief' is page + line + cell; 'normal' adds print page; "
        "'detailed' adds continuation, running head, and proofing status.",
        choices=(
            ("brief", "Brief"),
            ("normal", "Normal"),
            ("detailed", "Detailed"),
        ),
        keywords=("braille", "status", "verbosity", "announce", "speech"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_auto_announce_page_changes",
        "Announce page changes automatically",
        "braille",
        "bool",
        "When on, QUILL says the new braille page number as your cursor moves onto it.",
        keywords=("braille", "announce", "page", "speech"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_auto_announce_print_page_changes",
        "Announce print page changes",
        "braille",
        "bool",
        "When on, QUILL speaks when the implied print page changes "
        "(requires a print page map; otherwise the announcement is skipped).",
        keywords=("braille", "announce", "print page", "speech"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_auto_announce_line_overflow",
        "Announce line overflow",
        "braille",
        "bool",
        "When on, QUILL says when the line you move to or type on is longer than Cells per line.",
        keywords=("braille", "announce", "overflow", "line", "speech"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_include_proofing_status",
        "Include proofing status in status string",
        "braille",
        "bool",
        "When on, the detailed status string includes the last proofed "
        "page and the number of pages that still need review.",
        keywords=("braille", "proofing", "status", "review"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_include_running_head",
        "Include running head in status string",
        "braille",
        "bool",
        "When on, the detailed status string includes the current running "
        "head (page header) when one is present in the sidecar.",
        keywords=("braille", "running head", "header", "status"),
        feature_id="core.braille",
    ),
    SettingSpec(
        "braille_include_continuation",
        "Include continuation in status string",
        "braille",
        "bool",
        "When on, the detailed status string announces the continuation "
        "letter (a, b, c) when a page overflows onto a continuation page.",
        keywords=("braille", "continuation", "status", "speech"),
        feature_id="core.braille",
    ),
    # --- Spelling Review (F7) ---------------------------------------------
    SettingSpec(
        "spell_review_ranked",
        "Review most-frequent words first",
        "spelling",
        "bool",
        "Walk the F7 spelling review by how often each word recurs rather than "
        "by where it appears, so fixing one repeated typo or OCR error clears "
        "the bulk of a long list first. The review dialog carries the same "
        "checkbox and writes this setting, so whichever way you set it is the "
        "way it opens next time.",
        keywords=("spelling", "review", "ranked", "frequency", "f7", "order"),
        feature_id="core.spellcheck",
    ),
    SettingSpec(
        "spell_review_verbosity",
        "Spelling review announcement verbosity",
        "spelling",
        "choice",
        "How much information is spoken during the F7 spelling review. "
        "Concise gives progress only. Balanced includes the issue type and word. "
        "Detailed adds scope reminders and keyboard hints.",
        choices=(
            ("concise", "Concise"),
            ("balanced", "Balanced"),
            ("detailed", "Detailed"),
        ),
        keywords=("spelling", "review", "verbosity", "speech", "announcement", "f7"),
    ),
    SettingSpec(
        "spell_review_spell_word",
        "Spell out the misspelled word letter by letter",
        "spelling",
        "bool",
        "After announcing each misspelled word, spell it out letter by letter "
        "after a short pause. Useful when the word is hard to parse from speech alone.",
        keywords=("spelling", "spell out", "letters", "review", "f7"),
    ),
    SettingSpec(
        "spell_review_spell_word_pause_ms",
        "Pause before spelling the word (milliseconds)",
        "spelling",
        "int",
        "How long to wait after announcing the misspelled word before spelling it "
        "out letter by letter (100 to 3000). Default is 800.",
        minimum=100,
        maximum=3000,
        keywords=("spelling", "pause", "spell out", "timing", "review", "f7"),
    ),
    SettingSpec(
        "spell_review_wrap_to_beginning",
        "Wrap spelling review to the beginning",
        "spelling",
        "bool",
        "When spelling review reaches the end of the document, offer to continue "
        "checking from the beginning back to the original caret position.",
        keywords=("spelling", "wrap", "review", "f7"),
    ),
    SettingSpec(
        "spell_review_context_mode",
        "Spelling review context display mode",
        "spelling",
        "choice",
        "The F7 review's Context field: nearby sentences, or the whole paragraph.",
        choices=(
            ("sentence", "Sentence with adjacent sentences"),
            ("paragraph", "Full paragraph"),
        ),
        keywords=("spelling", "context", "review", "f7", "sentence", "paragraph"),
    ),
    SettingSpec(
        "open_blank_document_at_startup",
        "Open a blank document at startup",
        "general",
        "bool",
        "Start with an empty Untitled document when nothing else is being opened. "
        "Turn it off if you always open an existing file: without this you are "
        "handed a blank document to close on every launch. Files named on the "
        "command line, a restored session and recovered work all still open.",
        keywords=("startup", "blank", "untitled", "new", "document", "launch"),
    ),
    # --- Spelling voicing: the letters, the timings, the alert -------------
    # Why any of this is tunable: a misspelling is the one thing in an editor
    # that speech alone cannot convey -- "receive" and "recieve" are the same
    # sound -- so the letters are the answer, and how fast somebody wants that
    # answer is a fact about them and their synthesiser rather than about the
    # program. See quill/core/spelling/voicing.py.
    SettingSpec(
        "spell_aloud_enabled",
        "Spell misspelled words out letter by letter",
        "spelling",
        "bool",
        "After a misspelled word is announced, spell it out after a short pause. "
        "Without this a listener is told a word they cannot tell from the correct "
        "one, because the two sound identical. Turn it off if you would rather "
        "read the word in braille or on screen.",
        keywords=("spelling", "spell out", "letters", "speech", "announce"),
    ),
    SettingSpec(
        "spell_aloud_delay_ms",
        "Pause before spelling a word (milliseconds)",
        "spelling",
        "int",
        "How long to wait after a word is announced before spelling it out (100 to "
        "5000). The pause is what lets you move on before the spelling starts: "
        "press the next key and it is cancelled unheard. Default is 800.",
        minimum=100,
        maximum=5000,
        keywords=("spelling", "pause", "delay", "timing", "spell out"),
    ),
    SettingSpec(
        "spell_aloud_on_navigation",
        "Spell the word when you move to a misspelling",
        "spelling",
        "bool",
        "Spell out each misspelling you reach with Next or Previous Misspelling. "
        "Your screen reader reads the word itself because it is selected; this "
        "adds the part it cannot know, which is which letters are wrong.",
        keywords=("spelling", "navigate", "next misspelling", "spell out"),
    ),
    SettingSpec(
        "spell_aloud_navigation_delay_ms",
        "Pause before spelling when moving between misspellings (milliseconds)",
        "spelling",
        "int",
        "A separate, shorter pause for Next and Previous Misspelling (100 to 5000), "
        "because you may be travelling through a document rather than stopped and "
        "deciding. Default is 600.",
        minimum=100,
        maximum=5000,
        keywords=("spelling", "pause", "delay", "timing", "navigate"),
    ),
    SettingSpec(
        "spell_aloud_suggestions",
        "Spell each suggestion as you arrow through them",
        "spelling",
        "bool",
        "In the spelling review and the suggestions window, spell out whichever "
        "correction you land on. Choosing between two spellings by ear is exactly "
        "as impossible in a list as it is in the document.",
        keywords=("spelling", "suggestions", "spell out", "review"),
    ),
    SettingSpec(
        "spell_aloud_suggestion_delay_ms",
        "Pause before spelling a suggestion (milliseconds)",
        "spelling",
        "int",
        "How long to wait after landing on a suggestion before spelling it out "
        "(100 to 5000). Arrowing on cancels it. Default is 600.",
        minimum=100,
        maximum=5000,
        keywords=("spelling", "suggestions", "pause", "delay", "timing"),
    ),
    SettingSpec(
        "spell_aloud_first_suggestion",
        "Spell the first suggestion on arrival",
        "spelling",
        "bool",
        "When the review reaches a new misspelling, spell out the top suggestion as "
        "well as the word. Off by default: it doubles the arrival announcement, "
        "which is welcome when you are learning a word and noise when you are "
        "checking one.",
        keywords=("spelling", "suggestions", "review", "spell out"),
    ),
    SettingSpec(
        "spell_aloud_style",
        "How letters are spoken",
        "spelling",
        "choice",
        "Plain letters are fastest. The phonetic alphabet is unambiguous where B, "
        "D, E, P, T and V are one sound with a rumour attached -- a fast voice, a "
        "poor speaker, a noisy room. Both is for learning a word rather than "
        "checking one.",
        choices=(
            ("letters", "Letters (R, E, C)"),
            ("phonetic", "Phonetic alphabet (romeo, echo, charlie)"),
            ("both", "Letters, then the phonetic alphabet"),
        ),
        keywords=("spelling", "phonetic", "nato", "letters", "alphabet"),
    ),
    SettingSpec(
        "spell_aloud_capitals",
        "Say which letters are capitals",
        "spelling",
        "bool",
        'Prefix an upper-case letter with "cap", so MacDonald and Macdonald are '
        "told apart. Letters are spoken in upper case whatever the word does, "
        "because several voices read a lone lower-case letter as a word.",
        keywords=("spelling", "capitals", "case", "letters"),
    ),
    SettingSpec(
        "spelling_alert_sound",
        "Play a sound when you type a misspelling",
        "spelling",
        "bool",
        "A short falling blip when a completed word is not in the dictionary. It is "
        "a sound rather than speech on purpose: speaking it would interrupt the "
        "sentence it is commenting on. Turn it off for silence; the status bar "
        "still says so and F7 still finds everything.",
        keywords=("spelling", "sound", "earcon", "alert", "typing", "silence"),
    ),
    SettingSpec(
        "spelling_alert_speech",
        "Also say the word when you type a misspelling",
        "spelling",
        "bool",
        "Speak the misspelling as you type, as well as the sound. Off by default, "
        "and deliberately: an interruption while you are composing costs more than "
        "it tells you, and the same word is one keystroke away with Shift+F7.",
        keywords=("spelling", "speech", "announce", "typing", "alert"),
    ),
    SettingSpec(
        "spelling_alert_repeat_ms",
        "Shortest gap between two alerts for the same word (milliseconds)",
        "spelling",
        "int",
        "Stops one stubborn name becoming a drum while you edit around it (0 to "
        "10000). Zero means alert every time. Default is 750.",
        minimum=0,
        maximum=10000,
        keywords=("spelling", "alert", "throttle", "repeat", "timing"),
    ),
    # --- Quill Eraser (read by main_frame_hygiene._hygiene_settings) ---------
    SettingSpec(
        "hygiene_min_confidence",
        "Quill Eraser: findings to show",
        "spelling",
        "choice",
        "How sure Quill Eraser must be before it reports something. High shows "
        "only the clear cases; Medium and Low show more, with more false alarms.",
        choices=(
            ("high", "Only high-confidence findings (default)"),
            ("medium", "Medium confidence and above"),
            ("low", "Everything, including low confidence"),
        ),
        keywords=("quill eraser", "hygiene", "tidy", "confidence", "cleanup"),
    ),
    SettingSpec(
        "hygiene_allow_double_space_after_period",
        "Quill Eraser: allow two spaces after a full stop",
        "spelling",
        "bool",
        "Do not report exactly two spaces after a full stop, question mark or "
        "exclamation mark, for people who were taught to type that way.",
        keywords=("quill eraser", "hygiene", "double space", "period", "spaces"),
    ),
    SettingSpec(
        "hygiene_max_blank_lines",
        "Quill Eraser: blank lines allowed in a row",
        "spelling",
        "int",
        "How many blank lines may sit together before Quill Eraser reports them "
        "(1 to 10). Default is 2.",
        minimum=1,
        maximum=10,
        keywords=("quill eraser", "hygiene", "blank lines", "empty lines"),
    ),
    SettingSpec(
        "hygiene_rules_disabled",
        "Quill Eraser: rules to skip",
        "spelling",
        "text",
        "Rule names Quill Eraser should never report, separated by commas, for "
        "example prose.lowercase_sentence_start. Leave blank to use every rule.",
        keywords=("quill eraser", "hygiene", "rules", "disable", "skip"),
    ),
    # --- Administration: upgrade and migration behavior --------------------
    SettingSpec(
        "apply_recommended_keymap_updates",
        "Apply recommended keyboard-shortcut updates",
        "admin",
        "bool",
        "Let QUILL apply important shortcut corrections once on upgrade (for "
        "example, restoring Find to Ctrl+F). Each fix is applied a single time, "
        "so you can always rebind it afterward. Turn this off to keep your "
        "shortcuts exactly as you set them.",
        keywords=("upgrade", "shortcut", "keymap", "recommended", "find", "ctrl+f", "migration"),
    ),
    SettingSpec(
        "migration_notice",
        "Upgrade notice",
        "admin",
        "choice",
        "How QUILL tells you when it has migrated your settings or shortcuts "
        "after an update. A backup is always saved first regardless of this "
        "choice.",
        choices=(
            ("silent", "Silent"),
            ("announce", "Brief announcement"),
            ("prompt", "Summary with Undo"),
        ),
        keywords=("upgrade", "migration", "notice", "announce", "undo", "settings"),
    ),
    # --- Experimental (opt-in features still maturing) ----------------------
    SettingSpec(
        "experimental_acknowledged",
        "Enable experimental features (the master switch for everything on this tab)",
        "experimental",
        "bool",
        (
            "The required master gate for ALL experimental features. Experimental "
            "features work, but they are still maturing and may change or have rough "
            "edges. While this is OFF, every experimental option below is ignored and "
            "its controls are disabled (they leave the tab order), so an accidental "
            "change can never affect QUILL. Check it to unlock the individual "
            "experiments below — each one still has its own switch."
        ),
        keywords=(
            "experimental",
            "enable",
            "master",
            "acknowledge",
            "understand",
            "risk",
            "testing",
        ),
    ),
    SettingSpec(
        "glow_experimental_enabled",
        "GLOW accessibility review and repair (experimental)",
        "experimental",
        "bool",
        (
            "Adds the Tools > GLOW menu: plain-language accessibility audits of the "
            "document or selection in front of you, safe deterministic fixes with a "
            "before/after compare, and scored, graded audits and non-destructive "
            "repairs of Word, PowerPoint, Excel, PDF, and EPUB files on disk. "
            "Everything runs on your machine by default. Off while GLOW matures; "
            "requires the master switch above. Takes effect as soon as you apply "
            "Settings — no restart."
        ),
        keywords=("experimental", "glow", "accessibility", "audit", "fix", "review"),
    ),
    SettingSpec(
        "table_studio_experimental_enabled",
        "Table Studio — accessible table and CSV editing (experimental)",
        "experimental",
        "bool",
        (
            "Adds Table Studio (Tools menu): build a new table or open a CSV/TSV "
            "file in one fully keyboard-accessible grid where the arrow keys move "
            "by cell and speak the column. Insert the result into your document as "
            "Markdown or HTML, or save it back out as CSV. Requires the master "
            "switch above. Takes effect as soon as you apply Settings — no restart."
        ),
        keywords=("experimental", "table", "csv", "studio", "grid", "accessible"),
    ),
    SettingSpec(
        "edge_read_aloud_enabled",
        "Read the document aloud in your browser (experimental)",
        "experimental",
        "bool",
        (
            "Adds a Read Document in Browser command (menu and command palette) "
            "that opens an accessible reader page in your browser with a voice "
            "picker and Play/Pause/Stop. A real browser exposes its full voice "
            "set — including Edge's Online (Natural) voices — which the in-app "
            "engine cannot. Requires the master switch above. QUILL makes no "
            "network call and no audio file is produced; on-device voices stay "
            "local. Note: the Online (Natural) voices synthesize in Microsoft's "
            "cloud, so choosing one sends the text to that service — pick an "
            "on-device voice to keep everything local. Availability varies with "
            "your browser and network. Set your browser under Preferences > "
            "Preview. Takes effect as soon as you apply Settings — no restart."
        ),
        keywords=(
            "experimental",
            "browser",
            "edge",
            "chrome",
            "voice",
            "read aloud",
            "speech",
            "web speech",
            "natural",
        ),
    ),
)
