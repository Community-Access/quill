"""QUILL Cast, track 5: making it yours -- and the last lesson of track 3.

Three lessons. A library that has grown past a screenful; what every row says
and what Enter does, and which parts of Cast you see at all; and the backup,
the move to a new computer and the place that follows you between machines --
which you will be glad of exactly once.

This module also holds listening statistics, the last lesson of track 3
(Listening well), because it is about your own data like the backup is; its
``track`` keeps it in Listening well.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="organise-the-library",
        title="Arrange a library that has grown",
        track="yours",
        minutes=10,
        surfaces=("Podcasts", "Move to Folder", "QUILL Cast"),
        summary=(
            "Put your podcasts in folders and in your own order, listen from a "
            "whole folder at once, and hide what you have caught up on. You will "
            "also keep favorites close, and let a podcast go when you are done."
        ),
        steps=(
            Step(
                title="Make a folder",
                body=(
                    "Folders start in the Standard profile, so choose Standard or "
                    "Advanced under View, Interface Profiles for this lesson. Once you "
                    "follow more than a handful, folders help: News, Comedy, Long "
                    "Drives, whatever suits you. New Folder, on the Folder menu, asks "
                    "for a name. Folders live in the Podcasts place."
                ),
                keys=("Ctrl+Shift+E",),
                hear="The new folder, in Podcasts.",
            ),
            Step(
                title="Close a folder without leaving Podcasts",
                body=(
                    "When a folder in the Podcasts tree is open, Left Arrow closes "
                    "it and keeps focus on that folder. Right Arrow opens it again "
                    "when you want its contents."
                ),
                keys=("Left Arrow", "Right Arrow"),
                hear="The folder closes or opens, with focus still on its row.",
            ),
            Step(
                title="File a podcast into it",
                body=(
                    "Go to a podcast, open its menu and choose Move to Folder. Select the "
                    "destination in the tree and press Enter. Enter in "
                    "Find folders lets you review matches first. Clear the search to "
                    "choose Library (top level). If you delete a folder later, its "
                    "podcasts just move out of it, so you never lose one that way."
                ),
                keys=("Shift+F10", "Enter"),
                hear="The podcast in its new folder.",
            ),
            Step(
                title="Put them in your own order",
                body=(
                    "In Podcasts, press Shift+F10 and open Arrange. Use Move to Position "
                    "to choose the top, bottom or a number among the rows at this level. "
                    "Press Tab to type a number and Enter to confirm. Your first move "
                    "starts Custom Order from what you see. To move to another folder, "
                    "pick up a podcast with Ctrl+X, find a row in that folder and press "
                    "Ctrl+Shift+V to drop before it. Escape cancels."
                ),
                keys=(
                    "Alt+Up",
                    "Alt+Down",
                    "Alt+Home",
                    "Alt+End",
                    "Alt+Shift+Home",
                    "Ctrl+X",
                    "Ctrl+V",
                    "Ctrl+Shift+V",
                    "Escape",
                ),
                hear="Where it moved.",
            ),
            Step(
                title="Keep a row at the top",
                body=(
                    "Choose a podcast, folder, episode, playlist, place or Personal Audio "
                    "recording. In Arrange, under More Actions on its menu, choose Pin "
                    "to Top. Use Alt+Up or Alt+Down "
                    "to move it among other pinned rows. Press Alt+Shift+End again to "
                    "unpin it. Ctrl+Z undoes an arrangement in this list. To protect "
                    "files from automatic cleanup, use Keep downloads under Storage in "
                    "Settings for This Podcast."
                ),
                keys=("Alt+Shift+End", "Ctrl+Z"),
                hear="The word pinned in the row, including after a change of sort.",
            ),
            Step(
                title="Save the arrangement as a layout",
                body=(
                    "Saved layouts are in the Advanced profile. Choose View, Layout, "
                    "Save Layout and call it Morning. Change a "
                    "place's column order and save another layout as Evening. Switch "
                    "Layout back to Morning and its columns return. Export Layout "
                    "writes Morning to a JSON file; Import Layout brings it back under "
                    "a new name. The podcasts you follow are not touched."
                ),
                hear="The name of the layout you switched to.",
            ),
            Step(
                title="Make a menu of your own commands",
                body=(
                    "In the Advanced profile, Tools, Edit My Commands opens an ordered "
                    "list. Add two navigation commands, move the second earlier and "
                    "confirm; My Commands, on the Tools menu, shows them in that order. "
                    "On a podcast row, press Shift+F10, open More Actions, then "
                    "Arrange, and choose Pin Context Command to put a "
                    "command first on that kind of row menu. Clear Context Command "
                    "Pins puts the menu back. A saved layout keeps both."
                ),
                keys=("Shift+F10",),
                hear="Your pinned command first on the row menu.",
            ),
            Step(
                title="Put a podcast away without deleting it",
                body=(
                    "In Arrange, Archive Podcast hides a followed podcast from the "
                    "ordinary places; Restore Archived Podcast brings it back. On New "
                    "Episodes, Hide from This Place hides one podcast there only. Show "
                    "or Hide Hidden Rows says how many are hidden, and Restore Hidden "
                    "Row removes the rule. Episodes and downloads are never deleted."
                ),
                hear="How many rows are hidden.",
            ),
            Step(
                title="Give one place its own view",
                body=(
                    "In the Advanced profile, open Downloads, then View, Layout, Place "
                    "View Details. Choose "
                    "Title A to Z, group by publication day, long dates and length in "
                    "words, and turn Announce counts off. New Episodes keeps its own "
                    "view. Place Columns reorders the columns, Place Row Speech chooses "
                    "what a row reads and in which order, and Speak in Column Order "
                    "goes back to reading the columns. Escape in any of them changes "
                    "nothing, and the view is still there after a restart."
                ),
                hear="The rows read the way you chose.",
            ),
            Step(
                title="Listen from a whole folder",
                body=(
                    "On a folder's menu, Play All Unplayed queues the newest unplayed "
                    "episode from each podcast in it and starts playing. Add All to "
                    "Queue adds every unplayed episode instead."
                ),
                keys=("Shift+F10",),
                hear="The first episode playing, and how many were queued.",
                check="playing",
            ),
            Step(
                title="Hide what you have caught up on",
                body=(
                    "Hide Caught-Up Podcasts, on the View menu, hides the podcasts "
                    "with nothing unplayed, so only the ones with something new for you "
                    "are left. Press it again to show them all."
                ),
                keys=("Ctrl+Shift+H",),
                hear="Caught-up podcasts hidden, and how many.",
            ),
            Step(
                title="Keep your favorites close",
                body=(
                    "Favorites start in the Standard profile. "
                    "Select one episode. Press Alt+Shift+G to add it to Favorites. "
                    "Press Alt+Shift+U, choose New Collection and type For the car. "
                    "Press Enter. Open Favorites with Alt+Shift+V. Press Enter on "
                    "For the car to check the episode, then Backspace to go back."
                ),
                keys=("Alt+Shift+G", "Alt+Shift+U", "Alt+Shift+V", "Enter", "Backspace"),
                hear="Your episode in the collection.",
            ),
            Step(
                title="Give a favorite collection a number",
                body=(
                    "On For the car, press Alt+Shift+L to add it to Places. "
                    "Select that shortcut in Places. Pin it with Alt+Shift+End, "
                    "then press Alt+Home. From another place press Alt+1 and Tab. "
                    "The first nine visible places have keys in your order."
                ),
                keys=("Alt+Shift+L", "Alt+Shift+End", "Alt+Home", "Alt+1", "Tab"),
                hear="For the car, followed by the first item when you press Tab.",
            ),
            Step(
                title="Let a podcast go",
                body=(
                    "Unfollow, in the main window, or Delete on a podcast in the "
                    "Podcasts place. Cast asks first, and asks separately about any "
                    "downloads. Changed your mind? Ctrl+Z brings it back with its "
                    "episodes and your place in them."
                ),
                keys=("Alt+U", "Ctrl+Z"),
                hear="A question that starts on No; after Ctrl+Z, the podcast back.",
            ),
        ),
        closing=(
            "Your library is yours to arrange however you like. To share one folder "
            "with another computer or a friend, use Export This Folder as OPML on "
            "the folder's menu."
        ),
        then=("rows-and-actions",),
    ),
    Tutorial(
        slug="rows-and-actions",
        title="Decide what a row says, and what Enter does",
        track="yours",
        minutes=6,
        surfaces=("QUILL Cast", "QUILL Cast Preferences"),
        summary=(
            "Your screen reader reads each row in full, and you get to decide what "
            "goes in it. Choose the columns, how an episode row is spoken, what "
            "Enter and Ctrl+1 to Ctrl+9 do, and which parts of Cast you see at all."
        ),
        steps=(
            Step(
                title="Choose how much of Cast you see",
                body=(
                    "Interface Profiles has Simple for just listening, Standard for "
                    "organizing, and Advanced for everything. Choose Advanced for this "
                    "lesson, because Choose Columns and Quick Actions are Advanced rows. "
                    "Open the same list again to switch back. Your podcasts do not change."
                ),
                keys=("Ctrl+Alt+Shift+G",),
                hear="The profile's name, and where to change it again.",
            ),
            Step(
                title="Choose the columns",
                body=(
                    "In Choose Columns, pick a list in Columns for, then move a column "
                    "up or down, or hide it. A row will read lets you hear what one "
                    "row will sound like before you press OK. Time Left starts hidden "
                    "and is worth a try."
                ),
                keys=("Ctrl+Alt+Shift+C",),
                hear="What one row will sound like.",
            ),
            Step(
                title="Decide how an episode row is spoken",
                body=(
                    "In Preferences, under Telling you, Read each row starting with "
                    "chooses the title, the podcast or the date. Whatever comes first "
                    "is what typing a letter jumps to. Other choices there add the "
                    "length or whether it is downloaded, or leave the description out."
                ),
                keys=("Ctrl+,",),
                hear="The Telling you section, then the first row choice.",
            ),
            Step(
                title="Choose what Enter does",
                body=(
                    "Quick Actions decides what Enter does on a row, what Ctrl+1 to "
                    "Ctrl+9 do, and the order of a row's menu. In Actions for, pick "
                    "episodes, podcasts or the Play Queue. The first action in the "
                    "Order list is what Enter does, and Make Default puts one first."
                ),
                command="podcasts.quick_actions",
                keys=("Ctrl+Alt+Q",),
                hear="Quick Actions, then the actions for episodes.",
            ),
            Step(
                title="Run an action by its number",
                body=(
                    "In any episode list, Ctrl+1 to Ctrl+9 run the first nine Quick "
                    "Actions. Put the action you use most, after Play, second in the "
                    "list, and Ctrl+2 does it from then on. If one cannot run on a "
                    "row, Cast tells you why."
                ),
                keys=("Ctrl+2",),
                hear="What the action did.",
            ),
            Step(
                title="Turn off what you never use",
                body=(
                    "Customize Features lists every feature as a checkbox. Uncheck what "
                    "you do not want, and it leaves the menus, places and Go To. In "
                    "Profile, Just Listen keeps the essentials and takes away chapters, "
                    "transcripts and AI. Everything brings them all back."
                ),
                keys=("Ctrl+Alt+C",),
                hear="Feature settings saved, and what follows them.",
            ),
        ),
        closing=(
            "Forgot where a feature went? The Command Palette still lists its "
            "commands, and tells you they are switched off in Customize Features."
        ),
        then=("keep-it-safe",),
    ),
    Tutorial(
        slug="keep-it-safe",
        title="Back it up, move it, and keep your place",
        track="yours",
        minutes=6,
        surfaces=("QUILL Cast",),
        summary=(
            "Save your whole library in one file and put it back again. Then move "
            "everything to a new computer, and keep your place in step between "
            "computers, and between Quill Radio and Cast."
        ),
        steps=(
            Step(
                title="Make a backup",
                body=(
                    "Back Up My Podcasts saves your whole library in one file: the "
                    "podcasts you follow, folders, playlists, your place in each "
                    "episode, notes, statistics and bookmarks. It asks whether to "
                    "include downloads, and the answer starts on No. You will find it "
                    "once you choose Standard or Advanced in Interface Profiles."
                ),
                keys=("Ctrl+Alt+Shift+B",),
                hear="Cast telling you the backup is written.",
            ),
            Step(
                title="Put it back",
                body=(
                    "Restore from a Backup asks for the file. Before it changes "
                    "anything, it tells you when the backup was made and how many "
                    "podcasts it holds. Leave No selected to cancel. Yes replaces "
                    "your current library. If an error names a recovery folder, "
                    "keep it until you have checked your library."
                ),
                keys=("Ctrl+Alt+F12",),
                hear="When the backup was made, and how many podcasts it holds.",
            ),
            Step(
                title="Move your setup to a new computer",
                body=(
                    "Export My Setup carries what a backup does not: your settings, "
                    "your Go To and Quick Action order, and any keys you changed. On "
                    "the new computer, Import My Setup tells you what the file holds "
                    "and asks before it changes anything. Passwords are never included."
                ),
                command="app.export_setup",
                keys=("Ctrl+Alt+Shift+X", "Ctrl+Alt+Shift+N"),
                hear="What the file holds, before anything changes.",
            ),
            Step(
                title="Export your data to read",
                body=(
                    "Curious what Cast knows about your listening? Export My Data "
                    "writes it all to one file you can read. Cast cannot restore from "
                    "it, so for a copy you can put back, use Back Up My Podcasts."
                ),
                command="podcasts.export_data",
                keys=("Ctrl+Alt+Shift+E",),
                hear="Where the file was written.",
            ),
            Step(
                title="Carry your place between machines",
                body=(
                    "Listen on more than one computer? Carry My Place Between Machines, "
                    "on the Tools menu, keeps your place in step through a folder "
                    "you already sync, such as OneDrive, with no account to make. "
                    "Choose the folder, choose encrypted or a plain file, name this "
                    "computer, and press Sync Now."
                ),
                keys=("Alt+O", "C"),
                hear="Cast saying how the sync went.",
                note=(
                    "If you choose encrypted, write the recovery phrase down. Your "
                    "other computers need it to join."
                ),
            ),
            Step(
                title="Pick up where Quill Radio left off",
                body=(
                    "On the same computer, Quill Radio and Cast remember the same "
                    "place in each episode. Pause an episode in Radio, play it in Cast, "
                    "and it carries on from the same second. An episode you finish in "
                    "either app is finished in both."
                ),
                keys=("Enter",),
                hear="Picking up where you left off in Quill Radio, and the time.",
            ),
        ),
        closing=(
            "Make a backup now, while you think of it, and again whenever you have "
            "spent an evening sorting folders. You will be glad you did."
        ),
    ),
    Tutorial(
        slug="how-much-did-i-listen",
        title="How much did I actually listen?",
        track="listening",
        minutes=4,
        surfaces=("Listening Statistics", "Year in Review"),
        summary=(
            "See how long you have listened, how much time faster playback saved "
            "you, your top podcasts, and the story of your year. It all stays on "
            "your computer."
        ),
        steps=(
            Step(
                title="Open Listening Statistics",
                body=(
                    "Listening Statistics is on the Tools menu. Cast keeps the count "
                    "on your computer and nowhere else, and only for as long as you "
                    "tell it to."
                ),
                command="podcasts.statistics",
                keys=("Ctrl+Alt+Shift+S",),
                hear="Listening Statistics, then the period.",
            ),
            Step(
                title="Choose a period",
                body=(
                    "Period offers this week, this month, this year or all time. The "
                    "report below changes to match as soon as you choose, so arrow "
                    "through the periods and compare."
                ),
                keys=("Alt+P",),
                hear="The period you chose.",
            ),
            Step(
                title="Read the report",
                body=(
                    "Read the Listening report line by line: how long you listened, "
                    "how much time faster playback saved you, how many episodes you "
                    "finished, and your podcasts, most listened first. Times are said "
                    "as words, so they never sound like a time of day."
                ),
                keys=("Alt+R",),
                hear="How long you listened, as words, such as 3 hours, 47 minutes.",
            ),
            Step(
                title="Hear the story of your year",
                body=(
                    "Year in Review tells it in a few friendly sentences: how long you "
                    "listened, your top podcasts and their share of the year, your "
                    "busiest month, and how many days you listened. You can copy it "
                    "or save it."
                ),
                keys=("Alt+Y",),
                hear="Year in Review, then the first sentence of your year.",
            ),
            Step(
                title="Keep it, or clear it",
                body=(
                    "Copy puts the report on the clipboard, and Export CSV saves every "
                    "listening session for a spreadsheet. Clear Statistics deletes "
                    "only the listening record, nothing else. Keep my listening history "
                    "for, in Preferences under Data, decides how much Cast remembers."
                ),
                keys=("Alt+C", "Alt+E", "Alt+S"),
                hear="What Cast copied, saved or cleared.",
                note=(
                    "Show listening streaks in Statistics, in the same section, adds "
                    "your streak to the report and to Year in Review."
                ),
            ),
        ),
        closing="Enjoy the numbers. Nothing in your statistics ever leaves your computer.",
        then=("how-settings-resolve",),
    ),
)
