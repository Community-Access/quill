"""Read-only transcript commands shared by the editors, Transcribe, Cast and Radio."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from quill.core.transcription import edit, navigate, speaker_list
from quill.core.transcription import reader_keys as keys
from quill.core.transcription.options import TIMESTAMP_CHOICES, TranscriptRenderOptions
from quill.core.transcription.reader_session import ReaderSession
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.radio.bounded_playback_ui import spoken_duration

TIME_NAMES = (
    "None",
    "Section headings only",
    "Each speaker turn",
    "Each paragraph",
    "Every N minutes",
)


def choose(
    parent: Any,
    title: str,
    prompt: str,
    labels: list[str],
    current: int = 0,
    *,
    modal: Any = show_modal_dialog,
) -> int | None:
    import wx

    with wx.SingleChoiceDialog(parent, prompt, title, labels) as dialog:
        dialog.SetSelection(current)
        dialog.SetHelpText(prompt)
        if modal(dialog, title) == wx.ID_OK:
            return int(dialog.GetSelection())
    return None


def prompt_for_text(
    parent: Any, title: str, prompt: str, value: str = "", *, modal: Any = show_modal_dialog
) -> str | None:
    import wx

    with wx.TextEntryDialog(parent, prompt, title, value) as dialog:
        dialog.SetHelpText(prompt)
        if modal(dialog, title) == wx.ID_OK:
            return str(dialog.GetValue()).strip()
    return None


def with_time(
    parent: Any, chosen: TranscriptRenderOptions, mode: str, *, modal: Any = show_modal_dialog
) -> TranscriptRenderOptions | None:
    """A cancelled or invalid interval never changes a preference."""
    minutes = chosen.interval_minutes
    if mode == "interval":
        import wx

        while True:
            answer = prompt_for_text(
                parent,
                "Timestamp Interval",
                "Minutes between timestamps, from 1 to 1440:",
                str(minutes),
                modal=modal,
            )
            if answer is None:
                return None
            if answer.isdecimal() and len(answer) <= 4 and 1 <= int(answer) <= 1440:
                minutes = int(answer)
                break
            show_message_box(
                "Enter a whole number of minutes from 1 to 1440.",
                "Timestamp Interval",
                wx.OK | wx.ICON_INFORMATION,
                parent,
            )
    return replace(chosen, timestamps=mode, interval_minutes=minutes)


def time_description(chosen: TranscriptRenderOptions) -> str:
    if chosen.timestamps == "none":
        return "Timestamps hidden."
    if chosen.timestamps == "interval":
        count = chosen.interval_minutes
        return "Timestamps every minute." if count == 1 else f"Timestamps every {count} minutes."
    return "Timestamps at " + TIME_NAMES[TIMESTAMP_CHOICES.index(chosen.timestamps)].lower() + "."


class ReaderCommands:
    """Bindings only while the read-only text control has focus."""

    _session: ReaderSession
    _describing = False
    _query = ""

    def _current(self) -> int:
        return self._caret_index(self._session.view.text)

    def _go(self, index: int) -> None:
        pos = self._coordinates(self._session.view.text).to_control(index)
        self._text.SetInsertionPoint(pos)
        self._text.ShowPosition(pos)

    def _redraw(self, anchor: Any) -> None:
        self._text.ChangeValue(self._session.view.text)
        self._go(self._session.restore(anchor))

    def _on_char_hook(self, event: Any) -> None:
        wx = self._wx
        code = event.GetKeyCode()
        names = {
            wx.WXK_RETURN: "Enter",
            wx.WXK_NUMPAD_ENTER: "Enter",
            wx.WXK_ESCAPE: "Escape",
            wx.WXK_F2: "F2",
            wx.WXK_F3: "F3",
            wx.WXK_DOWN: "Down",
            wx.WXK_UP: "Up",
        }
        key = names.get(code, chr(code) if 32 <= code < 127 else "")
        if not key or event.MetaDown():
            event.Skip()
            return
        chord = keys.chord_for(
            key, ctrl=event.ControlDown(), shift=event.ShiftDown(), alt=event.AltDown()
        )
        command = keys.command_for_chord(chord)
        if self._describing:
            if chord == "Escape" or command == "toggle_key_describer":
                self.toggle_key_describer()
            elif command or chord in ("Down", "Up"):
                self._announce(keys.describe_key(chord))
            else:
                event.Skip()  # Tab, F1 and unrelated app shortcuts remain available.
            return
        if chord == "Escape" and self._session.view.speaker_filter is not None:
            self.toggle_speaker_filter()
        elif command:
            self.run_reader_command(command)
        else:
            event.Skip()

    def run_reader_command(self, command: str) -> None:
        if command in (
            "next_speaker_change",
            "previous_speaker_change",
            "next_same_speaker",
            "previous_same_speaker",
            "next_section",
            "previous_section",
        ):
            target = self._session.move(self._current(), command)
            if target is None:
                if self._session.view.speaker_filter and not command.endswith("same_speaker"):
                    self._announce("Only one speaker is shown. Press F to show everyone.")
                else:
                    direction = "next" if command.startswith("next") else "previous"
                    what = (
                        "section"
                        if command.endswith("section")
                        else (
                            "turn by this speaker"
                            if command.endswith("same_speaker")
                            else "speaker change"
                        )
                    )
                    self._announce(f"No {direction} {what}.")
            else:
                self._go(target)
        elif any(row.command == command and not row.native and row.key for row in keys.READER_KEYS):
            getattr(self, command)()

    def navigate_menu(self) -> None:
        """Show real shortcuts without registering single letters on a host frame."""
        wx = self._wx
        menu = wx.Menu()
        commands: dict[int, str] = {}
        options = self._session.options
        checked = {
            "toggle_speakers": options.show_speakers,
            "toggle_timestamps": options.timestamps != "none",
            "toggle_repeat_speaker": options.repeat_speaker_on_continuation,
            "toggle_speaker_filter": self._session.view.speaker_filter is not None,
            "toggle_key_describer": self._describing,
        }
        try:
            for row in keys.READER_KEYS:
                if row.native:
                    continue
                if row.command == keys.SEPARATOR:
                    menu.AppendSeparator()
                    continue
                kind = wx.ITEM_CHECK if row.check else wx.ITEM_NORMAL
                item = menu.Append(wx.ID_ANY, keys.menu_label(row), row.help, kind)
                if row.check:
                    item.Check(checked[row.command])
                commands[item.GetId()] = row.command
            selected = self._text.GetPopupMenuSelectionFromUser(menu)
        finally:
            menu.Destroy()
        self._text.SetFocus()
        if selected in commands:
            self.run_reader_command(commands[selected])

    def toggle_key_describer(self) -> None:
        self._describing = not self._describing
        self._announce(
            "Key Describer on. Press a reader key to hear what it does. Escape exits."
            if self._describing
            else "Key Describer off."
        )

    def show_sections(self) -> None:
        view = self._session.view
        rows = view.heading_lines()
        if not rows:
            self._announce(
                "Press F to show everyone's sections."
                if view.speaker_filter
                else "This transcript has no section headings."
            )
            return
        labels = []
        for row in rows:
            section = view.doc.sections[view.lines[row].section]
            labels.append(f"{section.title}, {spoken_duration(section.start_ms)}")
        offset = self._current()
        current = max(0, sum(view.starts[r] <= offset for r in rows) - 1)
        picked = choose(
            self._dialog,
            "Sections",
            "Select a section to read:",
            labels,
            current,
            modal=self._show_modal_dialog,
        )
        if picked is not None:
            self._go(view.starts[rows[picked]])

    def show_speakers(self) -> None:
        """Speakers List: talk time per speaker; Enter goes to their next turn."""
        s = self._session
        rows = speaker_list.speaker_rows(s.doc)
        if len(rows) < 2:
            self._announce(
                f"{rows[0].name} is the only speaker."
                if rows
                else "This transcript has no speaker labels."
            )
            return
        offset = self._current()
        here = s.speaker(offset)
        current = next((i for i, row in enumerate(rows) if row.speaker_id == here), 0)
        picked = choose(
            self._dialog,
            "Speakers",
            "Select a speaker to go to their next turn:",
            [row.text(s.timed) for row in rows],
            current,
            modal=self._show_modal_dialog,
        )
        if picked is None:
            return
        row = rows[picked]
        found = speaker_list.next_turn_of(s.doc, row.speaker_id, s.position(offset))
        if found is None:
            self._announce(f"{row.name} speaks only in short asides.")
            return
        target, wrapped = found
        said = []
        if s.view.speaker_filter not in (None, row.speaker_id):
            s.filter_to(None)  # the chosen speaker's turns are hidden; show everyone
            self._text.ChangeValue(s.view.text)
            said.append("Showing all speakers.")
        line = s.view.line_of(target)
        if line is not None:
            self._go(s.view.starts[line])
        if wrapped:
            said.append(f"Back to {row.name}'s first turn.")
        if said:  # the line itself, and so the name, the reader already says
            self._announce(" ".join(said))

    def go_to_time(self) -> None:
        if not self._session.timed:
            self._announce("This transcript has no timings.")
            return
        answer = prompt_for_text(
            self._dialog,
            "Go to Time",
            "Enter minutes, minutes and seconds, or hours, minutes and seconds. "
            "For example, 10, 10:00 or 1:02:30.",
            modal=self._show_modal_dialog,
        )
        if answer is None:
            return
        try:
            ms = navigate.parse_time(answer)
        except navigate.TranscriptTimeError as error:
            self._announce(str(error))
            return
        self._read_at(ms)

    def _read_at(self, ms: int) -> None:
        target = self._session.offset_for_time(ms)
        if target is None:
            self._announce("There is no timed speech to read.")
            return
        self._go(target)
        self.where_am_i()

    def go_to_playing(self) -> None:
        now = self._position_ms() if self._position_ms and self._session.timed else None
        if now is None or now < 0:
            self._announce("This transcript has no active player.")
            return
        self._read_at(now)

    def where_am_i(self) -> None:
        self._announce(self._session.where(self._current()))

    def find_next(self) -> None:
        self.find(self._query)

    def find_previous(self) -> None:
        self.find(self._query, reverse=True)

    def _update(self, chosen: TranscriptRenderOptions, message: str) -> None:
        anchor = self._session.anchor(self._current())
        try:
            self._session.apply_options(chosen)
        except OSError:
            message += " Could not remember this setting for next time."
        self._redraw(anchor)
        self._announce(message)

    def toggle_repeat_speaker(self) -> None:
        settings = self._session.options
        on = not settings.repeat_speaker_on_continuation
        self._update(
            replace(settings, repeat_speaker_on_continuation=on),
            "Speaker names on each paragraph." if on else "Speaker names on each turn.",
        )

    def toggle_speakers(self) -> None:
        on = not self._session.options.show_speakers
        self._update(
            replace(self._session.options, show_speakers=on),
            "Speakers shown." if on else "Speakers hidden.",
        )

    def choose_timestamps(self) -> None:
        settings = self._session.options
        selection = choose(
            self._dialog,
            "Timestamps",
            "Show timestamps at:",
            list(TIME_NAMES),
            TIMESTAMP_CHOICES.index(settings.timestamps),
            modal=self._show_modal_dialog,
        )
        if selection is not None:
            chosen = with_time(
                self._dialog, settings, TIMESTAMP_CHOICES[selection], modal=self._show_modal_dialog
            )
            if chosen:
                self._update(chosen, time_description(chosen))

    def toggle_timestamps(self) -> None:
        settings = self._session.options
        mode = self._session.previous_mode if settings.timestamps == "none" else "none"
        chosen = replace(settings, timestamps=mode)
        self._update(chosen, time_description(chosen))

    def toggle_speaker_filter(self) -> None:
        s = self._session
        offset = self._current()
        anchor = s.anchor(offset)
        speaker = None if s.view.speaker_filter is not None else s.speaker(offset)
        if speaker is not None and speaker not in s.doc.speakers:
            self._announce("Move to a line with a speaker first.")
            return
        if speaker and not anchor.position:
            anchor = anchor._replace(position=s.position(offset), section=None, body_offset=0)
        s.filter_to(speaker)
        self._redraw(anchor)
        self._announce(
            f"Showing only {s.doc.display_name(speaker)}. Escape shows everyone."
            if speaker
            else "Showing all speakers."
        )

    def rename_speaker(self, *, pick: bool = False) -> None:
        wx = self._wx
        s = self._session
        offset = self._current()
        speaker = s.speaker(offset)
        if not s.doc.speakers:
            self._announce("This transcript has no identified speakers.")
            return
        if pick or speaker not in s.doc.speakers:
            people = list(s.doc.speakers_in_order())
            selected = choose(
                self._dialog,
                "Rename Speakers",
                "Choose a speaker to rename everywhere:",
                [person.display_name for person in people],
                modal=self._show_modal_dialog,
            )
            if selected is None:
                return
            speaker = people[selected].id
        person = s.doc.speakers[speaker]
        initial = person.name
        hints = getattr(self, "_speaker_names", ())
        if hints:
            hint = choose(
                self._dialog,
                "Rename Speaker",
                f"Use an episode credit for {person.display_name}, or type a name.",
                ["Type a name or restore the label", *hints],
                0,
                modal=self._show_modal_dialog,
            )
            if hint is None:
                return
            if hint:
                initial = hints[hint - 1]
        name = prompt_for_text(
            self._dialog,
            "Rename Speaker",
            f"Rename {person.display_name} everywhere in this transcript. "
            f"Clear the name to restore {person.label}.",
            initial,
            modal=self._show_modal_dialog,
        )
        if name is None or name == person.name:
            return
        merge = next(
            (
                x.id
                for x in s.doc.speakers.values()
                if x.id != speaker
                and x.display_name.casefold() == (name or person.label).casefold()
            ),
            "",
        )
        if merge:
            other = s.doc.display_name(merge)
            answer = show_message_box(
                f"Merge {person.display_name} into {other} everywhere? "
                "This combines their turns and cannot be undone here.",
                "Merge Speakers",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self._dialog,
            )
            if answer != wx.YES:
                return
        anchor = s.anchor(offset)
        paragraph = (
            s.doc.turns[anchor.position[0]].paragraphs[anchor.position[1]]
            if anchor.position
            else None
        )
        try:
            s.rename(speaker, name, merge=merge)
        except (edit.SpeakerEditError, OSError) as error:
            self._announce(f"Speaker unchanged. {error}")
            return
        if paragraph and merge:
            pos = next(
                (
                    (i, j)
                    for i, t in enumerate(s.doc.turns)
                    for j, p in enumerate(t.paragraphs)
                    if p is paragraph
                ),
                None,
            )
            if pos:
                anchor = anchor._replace(position=pos)
        self._redraw(anchor)
        self._announce(
            f"Speakers merged as {s.doc.display_name(merge)}."
            if merge
            else f"Speaker renamed to {s.doc.display_name(speaker)}."
        )
