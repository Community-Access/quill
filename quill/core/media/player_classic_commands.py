"""Classic-only bindings used by dispatch and searchable keyboard help."""

from __future__ import annotations

from dataclasses import dataclass

DECK, PLAYLIST, EQ, LIBRARY, CHAPTERS = "Deck", "Playlist", "Equalizer", "Library", "Chapters"
ALL = "All classic windows"
RECOVERY = "Ctrl+Alt+Shift+K"


@dataclass(frozen=True)
class Command:
    key: str
    action: str
    description: str
    context: str = ALL


COMMANDS = (
    Command(RECOVERY, "restore", "Restore the normal Player layout."),
    Command("Alt+W", "deck", "Focus Deck; keep a reachable recovery window."),
    Command("Ctrl+Alt+P", "deck", "Unconditionally return to Deck."),
    Command("Alt+E", "playlist", "Open or close Playlist editor."),
    Command("Alt+G", "equalizer", "Open or close Equalizer."),
    Command("Alt+L", "library", "Open Book Library."),
    Command("Ctrl+Alt+Shift+X", "chapters", "Open the checked chapter picker, when installed."),
    Command("Ctrl+Tab", "cycle", "Cycle forwards through open classic windows."),
    Command("Ctrl+Shift+Tab", "cycle_back", "Cycle backwards through open classic windows."),
    Command("Ctrl+F4", "close_aux", "Close auxiliary window and return to Deck."),
    Command("Escape", "close_aux", "Close auxiliary window and return to Deck."),
    Command("Alt+F", "menu", "Open temporary command menu."),
    Command("F10", "menu", "Open temporary menu."),
    Command("F1", "help", "Search keyboard help for this window."),
    Command("Ctrl+F1", "help_all", "Search shortcuts from all classic contexts."),
    Command("Ctrl+P", "preferences", "Open Player Preferences."),
    Command("Ctrl+Comma", "preferences", "Open Player Preferences (QUILL family key)."),
    Command("Alt+M", "minimize", "Minimize Player."),
    Command("Ctrl+A", "ontop", "Toggle Always on Top.", DECK),
    Command("Ctrl+O", "open_playlist", "Open a playlist.", PLAYLIST),
    Command("Ctrl+N", "clear_playlist", "Clear the playlist, with Undo.", PLAYLIST),
    Command("Ctrl+S", "save_playlist", "Save the playlist.", PLAYLIST),
    Command("Ctrl+Z", "first", "Play first entry; Undo is Alt+Backspace.", PLAYLIST),
    Command("Ctrl+B", "last", "Play last entry; bookmark is Ctrl+Alt+B.", PLAYLIST),
    Command("Alt+Backspace", "undo", "Undo last playlist edit.", PLAYLIST),
    Command("Ctrl+Alt+B", "bookmark", "Add bookmark to current track."),
    Command("Alt+I", "bookmark", "Add bookmark to current track.", PLAYLIST),
    Command("Ctrl+A", "select_all", "Select all playlist rows.", PLAYLIST),
    Command("Ctrl+I", "invert", "Invert selected rows.", PLAYLIST),
    Command("L", "add_files", "Add files.", PLAYLIST),
    Command("Shift+L", "add_folder", "Add a folder.", PLAYLIST),
    Command("Insert", "add_folder", "Add a folder.", PLAYLIST),
    Command("Shift+Insert", "add_files", "Add files.", PLAYLIST),
    Command("Ctrl+L", "add_location", "Add a supported HTTPS location, without playing.", PLAYLIST),
    Command("Delete", "remove", "Remove references, never files.", PLAYLIST),
    Command("Ctrl+Delete", "crop", "Keep selected rows; Undo restores other references.", PLAYLIST),
    Command(
        "Ctrl+Shift+Delete", "clear_playlist", "Clear playlist references, with Undo.", PLAYLIST
    ),
    Command(
        "Alt+Delete", "remove_missing", "Review removal of missing local references.", PLAYLIST
    ),
    Command("Ctrl+R", "reverse", "Reverse playlist order, with Undo.", PLAYLIST),
    Command("Ctrl+Alt+A", "top", "Focus first row without playing.", PLAYLIST),
    Command("Alt+Up", "up", "Move selected rows up.", PLAYLIST),
    Command("Alt+Down", "down", "Move selected rows down.", PLAYLIST),
    Command("Alt+3", "row_info", "Show information for focused playlist row.", PLAYLIST),
    Command("N", "eq_toggle", "Toggle equalizer.", EQ),
    Command("A", "eq_auto", "Toggle auto-load of explicitly remembered sound setups.", EQ),
    Command("S", "eq_presets", "Choose equalizer preset.", EQ),
    Command("Ctrl+S", "eq_presets", "Choose equalizer preset.", EQ),
    Command("Ctrl+Alt+S", "eq_presets", "Choose equalizer preset.", EQ),
    Command("Backquote", "eq_boost_up", "Raise volume boost one step.", EQ),
    Command("Shift+Backquote", "eq_boost_down", "Lower volume boost one step.", EQ),
    Command("Tab", "eq_boost_down", "Lower boost (keyboard-only EQ, no Tab ring).", EQ),
    *(Command(key, f"eq_up_{i}", f"Raise band {i + 1}.", EQ) for i, key in enumerate("1234567890")),
    *(
        Command(key, f"eq_down_{i}", f"Lower band {i + 1}.", EQ)
        for i, key in enumerate("QWERTYUIOP")
    ),
)


def key_command(key: str, context: str) -> Command | None:
    """Exact context wins over universal key."""
    for scope in (context, ALL):
        for command in COMMANDS:
            if command.context == scope and command.key.casefold() == key.casefold():
                return command
    return None


def guide_rows(
    context: str, all_contexts: bool, query: str, extra: tuple[Command, ...] = ()
) -> list[Command]:
    """Current context first; effective Classic overrides supersede inherited rows."""
    overrides = {(c.context, c.key.casefold()) for c in COMMANDS}
    rows = list(COMMANDS)
    rows.extend(c for c in extra if (c.context, c.key.casefold()) not in overrides)
    if context not in (DECK, PLAYLIST, EQ):
        modal_actions = {
            "restore",
            "deck",
            "playlist",
            "equalizer",
            "cycle",
            "cycle_back",
            "close_aux",
            "menu",
            "help",
            "help_all",
            "preferences",
        }
        if context == LIBRARY:
            modal_actions.update(("library", "minimize", "chapters", "bookmark"))
        if not all_contexts:
            rows = [c for c in COMMANDS if c.context == ALL and c.action in modal_actions]
        rows.extend((
            Command("Tab", "", "Move to next control; Shift+Tab moves back.", context),
            Command("Up/Down", "", "Move through list or choices.", context),
            Command("Enter", "", "Activate selected item or dialog action.", context),
        ))
    elif not all_contexts:
        rows = [c for c in rows if c.context in (context, ALL)]
    needle = query.strip().casefold()
    rows = [
        c
        for c in rows
        if needle in f"{c.key} {c.description} {c.context}".casefold()
        and not (
            c.context == ALL
            and key_command(c.key, context) is not None
            and key_command(c.key, context).context == context
            and c not in COMMANDS
        )
    ]
    return sorted(rows, key=lambda c: (c.context != context, c.context != ALL))
