"""Classic-only bindings used by dispatch and searchable keyboard help."""

from __future__ import annotations

from dataclasses import dataclass

DECK, PLAYLIST, EQ, LIBRARY, CHAPTERS = "Deck", "Playlist", "Equalizer", "Library", "Chapters"
ALL = "All classic windows"
RECOVERY = "Ctrl+Alt+Shift+F6"


@dataclass(frozen=True)
class Command:
    key: str
    action: str
    description: str
    context: str = ALL


COMMANDS = (
    Command(RECOVERY, "restore", "Leave Classic and go back to the normal window."),
    Command("Alt+W", "deck", "Go to the Deck."),
    Command("Ctrl+Alt+P", "deck", "Go to the Deck."),
    Command("Alt+E", "playlist", "Open or close the Playlist."),
    Command("Alt+G", "equalizer", "Open or close the Equalizer."),
    Command("Alt+L", "library", "Open the Book Library."),
    Command("Ctrl+Alt+Shift+F5", "chapters", "Open Play Checked Chapters."),
    Command("Ctrl+Alt+T", "chapters", "Open Play Checked Chapters."),
    Command("Ctrl+Tab", "cycle", "Go to the next open window."),
    Command("Ctrl+Shift+Tab", "cycle_back", "Go to the previous open window."),
    Command("Ctrl+F4", "close_aux", "Close this window and go to the Deck."),
    Command("Escape", "close_aux", "Close this window and go to the Deck."),
    Command("Alt+F", "menu", "Open the menu."),
    Command("F10", "menu", "Open the menu."),
    Command("F1", "help", "Search the keys for this window."),
    Command("Ctrl+F1", "help_all", "Search the keys for every Classic window."),
    Command("Ctrl+P", "preferences", "Open Preferences."),
    Command("Ctrl+Comma", "preferences", "Open Preferences."),
    Command("Alt+M", "minimize", "Minimize Player."),
    Command("Ctrl+A", "ontop", "Turn Always on Top on or off.", DECK),
    Command("Ctrl+O", "open_playlist", "Open a playlist.", PLAYLIST),
    Command("Ctrl+N", "clear_playlist", "Clear the playlist, with Undo.", PLAYLIST),
    Command("Ctrl+S", "save_playlist", "Save the playlist.", PLAYLIST),
    Command("Ctrl+Z", "first", "Play the first track. Undo is Alt+Backspace.", PLAYLIST),
    Command("Ctrl+B", "last", "Play the last track. Add Bookmark is Ctrl+Alt+B.", PLAYLIST),
    Command("Alt+Backspace", "undo", "Undo the last change to the playlist.", PLAYLIST),
    Command("Ctrl+Alt+B", "bookmark", "Add a bookmark where you are."),
    Command("Alt+I", "bookmark", "Add a bookmark where you are.", PLAYLIST),
    Command("Ctrl+A", "select_all", "Select every track.", PLAYLIST),
    Command("Ctrl+I", "invert", "Select the other tracks instead.", PLAYLIST),
    Command("L", "add_files", "Add files.", PLAYLIST),
    Command("Shift+L", "add_folder", "Add a folder.", PLAYLIST),
    Command("Insert", "add_folder", "Add a folder.", PLAYLIST),
    Command("Shift+Insert", "add_files", "Add files.", PLAYLIST),
    Command("Ctrl+L", "add_location", "Add an https address without playing it.", PLAYLIST),
    Command("Delete", "remove", "Remove the selected tracks. Your files stay.", PLAYLIST),
    Command("Ctrl+Delete", "crop", "Keep only the selected tracks. Your files stay.", PLAYLIST),
    Command("Ctrl+Shift+Delete", "clear_playlist", "Clear the playlist, with Undo.", PLAYLIST),
    Command(
        "Alt+Delete",
        "remove_missing",
        "Remove tracks whose files have gone, after asking.",
        PLAYLIST,
    ),
    Command("Ctrl+R", "reverse", "Reverse the order, with Undo.", PLAYLIST),
    Command("Ctrl+Alt+A", "top", "Go to the first track without playing it.", PLAYLIST),
    Command("Alt+Up", "up", "Move the selected tracks up.", PLAYLIST),
    Command("Alt+Down", "down", "Move the selected tracks down.", PLAYLIST),
    Command("Alt+3", "row_info", "Read the details of this file.", PLAYLIST),
    Command("N", "eq_toggle", "Turn the equalizer on or off.", EQ),
    Command("A", "eq_auto", "Stop or start loading the sound you saved for each item.", EQ),
    Command("S", "eq_presets", "Choose an equalizer preset.", EQ),
    Command("Ctrl+S", "eq_presets", "Choose an equalizer preset.", EQ),
    Command("Ctrl+Alt+S", "eq_presets", "Choose an equalizer preset.", EQ),
    Command("Backquote", "eq_boost_up", "Raise the volume boost one step.", EQ),
    Command("Shift+Backquote", "eq_boost_down", "Lower the volume boost one step.", EQ),
    Command("Tab", "eq_boost_down", "Lower the volume boost one step.", EQ),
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
            Command("Tab", "", "Move to the next control. Shift+Tab moves back.", context),
            Command("Up/Down", "", "Move through a list or a set of choices.", context),
            Command("Enter", "", "Choose the selected item or press the button.", context),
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
            and (override := key_command(c.key, context)) is not None
            and override.context == context
            and c not in COMMANDS
        )
    ]
    return sorted(rows, key=lambda c: (c.context != context, c.context != ALL))
