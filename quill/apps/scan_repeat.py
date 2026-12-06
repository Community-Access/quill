"""Repeat last message: hear again the last thing QUILL Scan announced.

``ScanWindow._announce`` keeps each message it speaks as ``last_message``,
whether it came through ``say`` or straight from a shared window. This command
hands it to the same announcement engine again, which speaks and brailles it,
and goes around ``say`` and ``_announce`` so a repeat is never itself recorded
as the last message or shown as new activity.

The key is Shift+F12. The family's key for hearing the last result again is F9
(``app.repeat_last_result`` in ``quill/core/keymap.py``), and in QUILL Scan F9
has been Report status since the first release. Shift+F9 is the family's
Activity window, a different command, so it is not taken for this one (family
rule 2: a chord means one thing across the family). Shift+F12 is bound by no
QuillVille app and no editor command, and one modifier suits a command used
while working (rule 3).
"""


class RepeatMessage:
    last_message = ""

    def repeat_commands(self):
        return [("repeat", "&Repeat last message\tShift+F12", self.repeat_last_message)]

    def repeat_last_message(self):
        self.feedback.announce(self.last_message or self.state)
