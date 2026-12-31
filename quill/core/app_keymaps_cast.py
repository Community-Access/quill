"""QUILL Cast's keys for its 2.0 file and progress commands, with their reasons.

Split from :mod:`quill.core.app_keymaps` (GATE-11: extract, never rebaseline)
and spread into ``APP_KEYMAPS["cast"]`` there. wx-free.
"""

from __future__ import annotations

from quill.core.auphonic_handoff import CAST_COMMAND, CHORD

__all__ = ["CAST_FILE_KEYMAPS"]

CAST_FILE_KEYMAPS: dict[str, str] = {
    # Edit > Copy Files and Copy All Files put downloaded episode FILES, and
    # only files, on the clipboard (apps/podcasts_file_commands.py). They are
    # not Copy, so not Ctrl+C: that stays Windows' text copy in every box
    # (owner decision, 2026-12-14). The C chords a file copy would want are
    # taken -- Ctrl+Alt+C Customize Features, Ctrl+Alt+Shift+C Choose
    # Columns, Alt+Shift+C Clips, Ctrl+Shift+C Feed Check -- so the letters
    # are the words': F for Files, A for All, D for Drive.
    "podcasts.copy_files": "Alt+Shift+F",
    "podcasts.copy_all_files": "Alt+Shift+A",
    "podcasts.copy_files_to_folder": "Alt+Shift+D",
    # Start from the Beginning forgets a saved place (ui/podcasts/start_over.py):
    # B for Beginning. Ctrl+Shift+0 (Reset Speed) and Home (the list's first
    # row) were the obvious ones, and both are taken.
    "podcasts.start_over": "Alt+Shift+B",
    # Progress... and Say Progress (transcription plan 6), on Help beside
    # Activity: the family's keys in every app (rule 2), free here.
    "tools.windows_dictation_transcriptions": "Ctrl+Shift+PageUp",
    "app.say_progress": "Ctrl+Shift+PageDown",
    # The Transcript menu (R-MENUS, 2026-12-15). Its three rows were on the
    # episode context menu only, with no key; a menu-bar row must show one.
    # R for Read, S for Save, O for Open. T for Transcript and H in Chapter
    # keep the family App Sounds key (Alt+Shift+M) and Clips (Alt+Shift+C) free.
    # Shift distinguishes the recording task from Find and Follow on Ctrl+F3.
    "podcasts.make_transcript": "Alt+Shift+T",
    "podcasts.make_chapter_transcript": "Alt+Shift+H",
    "podcasts.recording_outline": "Ctrl+Shift+F3",
    "podcasts.read_transcript": "Alt+Shift+R",
    "podcasts.save_transcript": "Alt+Shift+S",
    "podcasts.open_transcript": "Alt+Shift+O",
    # K in Speakers and N in Rename. Ctrl+Shift+1 through 5 are consecutive
    # choices, in menu order, clear of the dynamic recent-episode shortcuts.
    "podcasts.transcript_speakers": "Alt+Shift+K",
    "podcasts.rename_speakers": "Alt+Shift+N",
    "podcasts.time_none": "Ctrl+Shift+1",
    "podcasts.time_headings": "Ctrl+Shift+2",
    "podcasts.time_turn": "Ctrl+Shift+3",
    "podcasts.time_paragraph": "Ctrl+Shift+4",
    "podcasts.time_interval": "Ctrl+Shift+5",
    # Episode > Process with Auphonic in Quill Converter... (#2189): Q for
    # Queue, the chord QUILL Studio and Quill Radio give the same command (rule 2).
    CAST_COMMAND: CHORD,
    # Post What's Playing to Mastodon: one key in Cast, Quill Radio and
    # QUILL Player, the first free in all three (ui/share_listening.py).
    "podcasts.post_playing": "Alt+Shift+X",
    # Podcasts > Add an Audiobook Collection... (2026-12-26), beside Follow
    # ACB Media Podcasts. Done a few times ever, so an F-key (rule 9), and
    # Quill Radio's chord for the same command (rule 2). Free in Cast and
    # system-wide nowhere.
    "podcasts.add_audiobook_collection": "Ctrl+Alt+F9",
    # Help > Key Card (#2217): the key it has in every app of the family.
    "app.key_card": "Alt+Shift+/",
}
