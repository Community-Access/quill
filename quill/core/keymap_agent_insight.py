"""The chords for seeing what an AI task is doing: QUILL's leader, and why.

They were Alt+Shift+3, 4, 7 and 8 in both editors for a day: "measured free"
against ``DEFAULT_KEYMAP``, ``DEFAULT_ALIASES`` and QUILL Lite's command
table, none of which holds the Open Recent rows, which are built when the menu
opens and have carried Alt+Shift+1 to Alt+Shift+8 in both editors far longer.
Recent files keep those keys (rules 2 and 4), and
``quill/core/editor_numbered_rows.py`` now counts such rows as bound, so the
same measurement cannot hand them out again.

Measured again on 2026-12-25 with those rows and every system-wide key in the
family counted (``family_chords.default_system_wide_keys``). No plain chord is
free in both editors: every function-key chord is taken or is a system-wide
key, Alt+Shift+\\ is QUILL Transcribe's start and stop key, and what is left
is a bare Ctrl+Alt with ``;``, ``'``, ``[``, ``]`` or ``\\`` -- AltGr, which on
German, French, Spanish, Polish and Nordic keyboards is how ``[``, ``]`` and
``\\`` are typed, so those chords would take characters away from the people
typing them.

So, as with Stop Agent and Undo Last Agent Turn (``keymap.py``, the project
rows): QUILL Lite reaches these from Tools > AI with no key, and rule 6 then
lets QUILL put them on its leader, where a second key costs nothing to find.
The second keys are free there: Shift+U for T**u**rn Status (N is reserved
for the leader itself), Shift+W for Answer **W**aiting Request, E for Ag**e**nt
Activity, and Shift+Y for What Shapes the AI -- wh**y** it does what it does.
Find in Saved Conversations is beside them on J (``keymap.py``).

A leader chord is the editor's: a task window and Agent Activity cannot bind
one, so there the commands are the windows' own buttons.
"""


def default_bindings() -> dict[str, str]:
    """One row a command. QUILL Lite's rows carry no key (``lite/commands_insight.py``)."""
    return {
        # Turn Status (#2607) and Answer Waiting Request (#2576): the two a
        # person wants while a task runs.
        "tools.ai_turn_status": "Ctrl+Shift+Grave, Shift+U",
        "tools.ai_answer_waiting": "Ctrl+Shift+Grave, Shift+W",
        # Agent Activity (#2576) and What Shapes the AI (#2538): the two windows.
        "tools.ai_agent_activity": "Ctrl+Shift+Grave, E",
        "tools.ai_what_shapes": "Ctrl+Shift+Grave, Shift+Y",
        # The one-use Workbench return receipt is an occasional menu action,
        # with no default editor chord in either editor (rules 2, 8 and 9).
        "tools.ai_return_to_agent": "",
        # These scoped read/navigation actions are explicit menu choices only.
        "tools.ai_find_open_tasks": "",
        "tools.ai_originating_agent_status": "",
    }
