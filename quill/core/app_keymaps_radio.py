"""Quill Radio menu accelerators, extracted from app_keymaps under GATE-11."""

from __future__ import annotations

from quill.core.auphonic_handoff import CHORD, RADIO_COMMAND
from quill.core.radio.dial_tuning import DIAL_KEYS
from quill.core.radio.song_marks import SONG_MARK_KEYS
from quill.core.radio.streamsift_keys import STREAMSIFT_KEYS

RADIO_KEYMAPS: dict[str, str] = {
    # Quick-play favorites. These were Ctrl+Alt+Shift+1..0 in
    # DEFAULT_KEYMAP until 2026-09-16, when numbered tray paste took that
    # row -- the only free three-modifier digit row in the editor, and an
    # editing verb outranks a media convenience inside a text editor
    # (bad.md rule 3, P0.1). Quill Radio has no document tabs, so the plain
    # Alt+digit row the editor spends on window.go_to_document_N is free
    # here, and it is the row the old comment in keymap.py told people to
    # rebind to anyway. QUILL reaches the same favorites through one
    # chooser, radio.play_favorite.
    "radio.play_favorite_1": "Alt+1",
    "radio.play_favorite_2": "Alt+2",
    "radio.play_favorite_3": "Alt+3",
    "radio.play_favorite_4": "Alt+4",
    "radio.play_favorite_5": "Alt+5",
    "radio.play_favorite_6": "Alt+6",
    "radio.play_favorite_7": "Alt+7",
    "radio.play_favorite_8": "Alt+8",
    "radio.play_favorite_9": "Alt+9",
    "radio.play_favorite_10": "Alt+0",
    # ...and the chooser QUILL reaches them through needs a key here too:
    # its shared default is a QUILL-key chord, which a menu label cannot
    # carry (#612), so without this the Station menu would advertise no
    # route for the row.
    "radio.play_favorite": "Alt+Shift+F",
    "radio.browse": "Ctrl+B",
    # Local Media (2026-10-03): your own music, audiobooks and video, in
    # playlists. Ctrl+O because "open a file of mine" is what Ctrl+O has
    # meant in every program, and it was free on this bar -- and inside the
    # window the same key is Add Media Files, so Ctrl+O twice gets you from
    # anywhere to the file picker.
    "radio.local_media": "Ctrl+O",
    # Edit > Dictate Here (dict.md D-16): Ctrl+F11, the editors' Start Dictation key (rule 2).
    "app.dictate_here": "Ctrl+F11",
    # Video > Full Screen keeps F11 (decision 2); beside it, never a dictation key.
    "app.command_key": "Alt+F11",
    # QUILL Lineups (2026-10-13): Ctrl+U, "lineUp". Ctrl+Alt+U was the first
    # choice and is Help > Check for Updates here; Ctrl+U was one of the few
    # chords free on both this bar and Cast's, where the same command keeps
    # the same chord (family rule 2). Add to Lineup is Ctrl+Shift+U.
    "radio.lineups": "Ctrl+U",
    "radio.add_custom_station": "Ctrl+N",
    "radio.add_youtube_playlist": "Ctrl+Shift+Y",
    "radio.add_youtube_link": "Ctrl+Alt+N",
    "radio.import_youtube_subscriptions": "Ctrl+Alt+Shift+Y",
    "radio.find_streams": "Ctrl+Alt+S",
    "radio.manage_favorites": "Ctrl+Shift+M",
    "radio.receivers": "Ctrl+Alt+Shift+F7",
    "radio.pinned_playback": "Ctrl+Alt+Shift+F8",
    "radio.mark_live_moment": "Ctrl+Alt+Shift+F9",
    "radio.export_victor": "Ctrl+Alt+Shift+F10",
    # Receiver Dial (#5028, phase 1): tune the FM-DX receiver Radio is playing.
    # Left and Right are down and up the dial; Alt+Shift+Page Up/Down is the big
    # step. Not Ctrl+Alt+Page Up/Down: the show/hide key pickers offer those two
    # as their examples, and an app key must never be one a picker suggests. All
    # are free on this bar and in the editors' table of defaults (Ctrl+Alt plus an
    # arrow is the editors' table-cell movement, so the arrows carry Shift).
    # Home and End take the band edges. Tune To and Previous/Next Preset take the
    # digits 1, 2 and 3 (rule 9: a once-in-a-while command gets *a* key). Not F12,
    # R or Q: those are Cast's, Radio's and QUILL's own show/hide keys, which
    # test_no_app_key_is_a_family_show_hide_key keeps free of every app key.
    "radio.receiver_tune_up": "Ctrl+Alt+Shift+Right",
    "radio.receiver_tune_down": "Ctrl+Alt+Shift+Left",
    "radio.receiver_tune_big_up": "Alt+Shift+PageUp",
    "radio.receiver_tune_big_down": "Alt+Shift+PageDown",
    "radio.receiver_band_low": "Ctrl+Alt+Shift+Home",
    "radio.receiver_band_high": "Ctrl+Alt+Shift+End",
    "radio.receiver_tune_to": "Ctrl+Alt+Shift+1",
    "radio.receiver_preset_next": "Ctrl+Alt+Shift+3",
    "radio.receiver_preset_previous": "Ctrl+Alt+Shift+2",
    # Shortwave (#5028 phase 2): mode and band for a KiwiSDR. Ctrl+Alt+Shift+PageUp
    # and PageDown are the mode ring, beside Alt+Shift+PageUp and Down
    # (the big dial step), because both move the dial by a larger unit; the band
    # jumps are Insert (next) and Delete (previous) and AM step is Down, the keys
    # left free on this bar once every letter was taken. Band and AM step are
    # once-a-session choices (rule 9: *a* key, not a short one).
    "radio.receiver_mode_next": "Ctrl+Alt+Shift+PageUp",
    "radio.receiver_mode_previous": "Ctrl+Alt+Shift+PageDown",
    "radio.receiver_band_next": "Ctrl+Alt+Shift+Insert",
    "radio.receiver_band_previous": "Ctrl+Alt+Shift+Delete",
    "radio.receiver_am_step": "Ctrl+Alt+Shift+Down",
    # Scan and Find Elsewhere (#5028 phase 3). Every Ctrl+Alt+Shift letter and
    # F-key on this bar is spent, so these take the digit row's free middle: 4, 5
    # and 6 (1 to 3 are the dial's Tune to and presets, 7 to 0 are YouTube's).
    # The editors' paste-tray chords on those digits are editor chords and never
    # loaded on this bar (rule 7). Once-a-session commands, so *a* key, not a
    # short one (rule 9).
    "radio.receiver_scan": "Ctrl+Alt+Shift+4",
    # Scan Band (the bounded band sweep) is Scan Presets' digit without Ctrl,
    # the way Alt+Shift+PageUp/PageDown is the dial step's bigger sibling: the
    # same action over a larger range. The digit row has nothing left under
    # Ctrl+Alt+Shift, and a once-a-session sweep gets *a* key (rule 9).
    "radio.receiver_scan_band": "Alt+Shift+4",
    "radio.receiver_scan_stop": "Ctrl+Alt+Shift+5",
    "radio.receiver_find_elsewhere": "Ctrl+Alt+Shift+6",
    # Saving whatever is playing. It lived only on a button until
    # 2026-08-21, so it had no key and no menu home at all. Beside
    # Ctrl+Shift+M so the favorites pair is one thing to remember;
    # Ctrl+D is Show Station Details and Ctrl+F is Search Stations, so
    # neither of the obvious mnemonics was free.
    "radio.toggle_playing_favorite": "Ctrl+Shift+F",
    # Favorites views (View menu, beside Sort Favorites). Every Ctrl+Alt+Shift
    # letter on this bar is spent or a family show/hide key, so these take
    # Alt+Shift letters, as Station Details' Alt+Shift+I already does: S for
    # Show hidden, L for the display Label, V to save a View, C to Choose
    # (switch) one and Z to undo the arrangement back to the default view.
    # Occasional commands, so *a* key rather than a short one (rule 9).
    "radio.favorites_show_hidden": "Alt+Shift+S",
    "radio.favorites_display_name": "Alt+Shift+L",
    "radio.favorites_view_save": "Alt+Shift+V",
    "radio.favorites_view_switch": "Alt+Shift+C",
    "radio.favorites_view_reset": "Alt+Shift+Z",
    "radio.toggle_global_volume": "Ctrl+Alt+V",
    "radio.forget_station_volumes": "Ctrl+Alt+Shift+V",
    "radio.toggle_title_announcements": "Ctrl+Alt+T",
    "radio.wake_timer": "Ctrl+Alt+Z",
    "radio.record_station": "Ctrl+Alt+R",
    "radio.stop_all_recordings": "Ctrl+Alt+X",
    "radio.schedule_recording": "Ctrl+Shift+S",
    # Recordings gave up Ctrl+G to Go To on 2026-08-21. It is a *place*,
    # and places are what Ctrl+G is for -- it is still on the Record menu
    # and sits in the Go To list at whatever position you put it. Ctrl+R
    # stays Record Now, which is the more frequent action and the more
    # natural mnemonic; taking it for the list would have been a downgrade.
    "radio.go_to": "Ctrl+G",
    # ...and Recordings takes Ctrl+Shift+R from Restore from Backup, a
    # once-in-a-crisis action. "Reached only through Go To" was never
    # available: every enabled menu item must advertise a keyboard route,
    # and that gate is a rule rather than a preference. It decided this.
    "radio.recordings": "Ctrl+Shift+R",
    "radio.recording_settings": "Ctrl+Alt+Shift+I",
    # Record Now's shared binding is a QUILL-key chord, which a menu label
    # cannot carry (#612); the app gets a plain key of its own.
    "radio.record_toggle": "Ctrl+R",
    # Ctrl+P toggles play/stop; this is the unconditional stop, for when you
    # want silence and do not want to think about what state the player is
    # in. Ctrl+. since 2026-09-25 -- the transport table's Stop, which every
    # other window of the app already answered to. It was Ctrl+Alt+P, which
    # no accelerator ever carried on the main window and which Station >
    # Connect to Spotify also claimed; radio_main_keys now carries it.
    "radio.stop": "Ctrl+.",
    # The keys Radio's own menus already bind, named so the Command Palette
    # and Keyboard Shortcuts show them (2026-09-25). Without these the
    # palette listed Play/Pause and Mute on QUILL leader chords
    # (Ctrl+Shift+Grave, N) that do nothing here, and the rest with no key.
    "radio.play_pause": "Ctrl+P",
    "radio.mute_toggle": "Ctrl+M",
    "radio.volume_up": "Ctrl+Up",
    "radio.volume_down": "Ctrl+Down",
    "radio.volume_boost": "Ctrl+Shift+B",
    "radio.play_last": "Ctrl+L",
    "radio.rewind": "Ctrl+Shift+Left",
    "radio.forward": "Ctrl+Shift+Right",
    "radio.jump_to_live": "Ctrl+Shift+L",
    **SONG_MARK_KEYS,  # song marks and per-station length: song_marks.py
    **STREAMSIFT_KEYS,  # Play Random and the StreamSift ideas: streamsift_keys.py
    # Identify This Song (AcoustID, 2026-10-15). Not Ctrl+Alt+Shift+R,
    # which looks free on this bar only because it is Radio's own
    # system-wide show/hide key. Ctrl+K is one of the few plain Ctrl
    # letters left that no clipboard or undo habit owns.
    "radio.identify_song": "Ctrl+K",
    "radio.whats_playing_details": "Ctrl+T",
    "radio.song_history": "Ctrl+Shift+H",
    "radio.station_playlist": "Alt+Shift+H",  # the station's own list, same H
    **DIAL_KEYS,  # dial tuning on and off, and Go to Playing Station: dial_tuning.py
    # Lyrics (LRCLIB, on request only). Not the planned Ctrl+Alt+L, which is
    # Resume Last Station on Launch; B is the one Ctrl+Alt letter left.
    "radio.lyrics": "Ctrl+Alt+B",
    # Post What's Playing to Mastodon, QUILL Player's and QUILL Cast's key too.
    "radio.post_playing": "Alt+Shift+X",
    "radio.statistics": "Ctrl+Shift+Q",
    # Where Is the Sound? (FUX-03): the player, its device, the second player,
    # recordings and the microphone, said once. Alt+Shift+A in every media app
    # where it is free (ui/audio/sound_route); QUILL keeps it for Expand
    # Abbreviations (rule 2), so there it is the palette only.
    "radio.where_is_sound": "Alt+Shift+A",
    "radio.sound_enhancements": "Ctrl+E",
    # A QUILL leader chord Radio cannot dispatch; the Radio entry above is
    # the same window on a real key.
    "media.sound_enhancements": "",
    "media.sleep_timer": "Ctrl+Shift+Z",
    "radio.update_catalog": "Ctrl+Alt+Shift+G",
    # Beside Update Radio Reading Services (Ctrl+Alt+F10): both fetch a
    # directory on request. A rare command gets a key, not a short one (rule 9).
    "radio.refresh_audiobooks": "Ctrl+Alt+F11",
    "radio.catalog_status": "Ctrl+Alt+Shift+S",
    "radio.browse_sources": "Ctrl+Alt+Shift+O",
    # Station > Audiobookshelf Servers... (2026-12-26). The family's chords that
    # read as the name were all taken in Radio; K was free here.
    "radio.audiobookshelf_servers": "Alt+Shift+K",
    "radio.download_preferences": "Ctrl+Alt+Shift+D",
    # The transport verbs the palette lists as "Radio: ...": the keys the
    # transport table gives every window, which the main window's Playback
    # menu also carries. (Skip Back / Skip Forward are left out: on the
    # main window those keys are Rewind / Forward, above.)
    "radio.transport.speed_up": "Ctrl+Shift+Up",
    "radio.transport.speed_down": "Ctrl+Shift+Down",
    "radio.transport.speed_reset": "Ctrl+Shift+0",
    "radio.transport.set_speed": "Ctrl+Alt+Shift+Up",
    "radio.transport.skip_silence": "Ctrl+Shift+9",
    "radio.transport.next_chapter": "Ctrl+Shift+.",
    "radio.transport.previous_chapter": "Ctrl+Shift+,",
    "radio.transport.chapter_list": "Ctrl+Shift+C",
    "radio.transport.announce_position": "Ctrl+Shift+W",
    "radio.transport.go_to_player": "Ctrl+Shift+G",
    # One step of undo for the destructive verbs (11.3). Radio has no
    # editor, so Ctrl+Z is free here in exactly the way it is not in QUILL.
    "app.undo_last": "Ctrl+Z",
    # Undo History (qc.md 18.12); Ctrl+Shift+Z is the Sleep Timer here.
    "app.undo_history": "Ctrl+Alt+Shift+A",
    # Recent Problems: the list a transient announcement goes into. On
    # Help, beside the other "what is going on here" surfaces.
    "app.recent_problems": "Ctrl+Alt+Shift+P",
    # qc.md F-10: the family's two result keys, the same everywhere.
    "app.repeat_last_result": "F9",
    "app.activity": "Shift+F9",
    # Say Progress (transcription plan 6): every app's key for it (rule 2).
    "app.say_progress": "Ctrl+Shift+PageDown",
    "tools.windows_dictation_transcriptions": "Ctrl+Shift+PageUp",  # Progress...
    # Notifications: what the apps have told you, kept so a toast you
    # missed is still recoverable. A function key rather than a letter
    # because every Ctrl+Alt+Shift letter is already claimed somewhere in
    # the family -- U (unread) is Search Sources and W is Restore from
    # Backup, both of which the accelerator gate named rather than
    # letting one of the pair silently never fire. Rule 9: a window you
    # visit occasionally gets *a* key, not a short one.
    "app.notifications": "Ctrl+Alt+Shift+F3",
    # Quiet Hours: the window in which the app stops speaking on its own.
    "app.quiet_hours": "Ctrl+Alt+Shift+Z",
    # Move my setup to another machine: one file out, one file in.
    "app.export_setup": "Ctrl+Alt+Shift+X",
    "app.import_setup": "Ctrl+Alt+Shift+N",
    # Bookmark This Moment is the one verb here you press *while doing
    # something else*, so it gets the shorter chord of the pair; the list
    # you go and look for takes the longer one. And the longer one is
    # Shift plus Go to Position's key on purpose: Ctrl+Alt+J goes to a
    # place you name, Ctrl+Alt+Shift+J opens the places you saved.
    "app.bookmark_moment": "Ctrl+Alt+A",
    "app.bookmarks": "Ctrl+Alt+Shift+J",
    # Pause / Resume on the Playback menu (2026-08-25). Ctrl+P is Play/Stop
    # and stays that way -- moving it would change what the key does for
    # somebody who has pressed it since 1.0 -- so pause needed a chord of
    # its own, and this bar had almost none left: Ctrl+Shift is exhausted
    # and Ctrl+Alt has one letter free. Ctrl+Space is what a media player
    # has meant by pause for as long as there have been media players, and
    # wx parses it (unlike, say, Ctrl+Shift+Plus, which it silently drops).
    "radio.pause": "Ctrl+Space",
    # The ACB Media schedule (section 6). Three keys, not one window with
    # tabs: browsing a week, asking what is on *without leaving what you
    # are doing*, and reading what you have planned are three questions.
    "radio.acb_calendar": "Ctrl+Shift+N",
    "radio.on_now": "Ctrl+Alt+H",
    "radio.upcoming": "Ctrl+Alt+Shift+F",
    # What's New (todo P3 Radio extras 8): what arrived while you were
    # away, the companion of What Is On Now (Ctrl+Alt+H). Alt+Shift+N for
    # New, the same shape as Alt+Shift+F for Play Favorite: the Ctrl+Alt
    # and Ctrl+Alt+Shift rows have no letter left on this bar.
    "radio.whats_new": "Alt+Shift+N",
    # A second output device (xradio2 4.6, 4.7): B for Background, D for
    # Device. The Alt+Shift row is where this bar still has letters.
    "radio.background_station": "Alt+Shift+B",
    "radio.mirror_output": "Alt+Shift+D",
    # Station Details (todo P2 #33, the station pack): I for information,
    # on the Alt+Shift row for the same reason as the two above.
    "radio.station_details": "Alt+Shift+I",
    # Community > ACB Media Podcasts... (2026-08-25). NOT in the
    # Ctrl+Alt+Shift family the other Community items use, because that
    # space is now completely exhausted -- no letter and no digit is free.
    # This bar claims 146 accelerators; compared canonically (wx ignores
    # modifier order) the only gaps left anywhere are a handful under Ctrl,
    # Ctrl+Shift+{O,6,7,8} and Ctrl+Alt+{I,0,8,9}. Ctrl+Shift+O is out: it
    # is the transport table's Mute, so it would mean one thing here and
    # another in every other window -- the exact split fixed on this same
    # day for Ctrl+P. The letter carries no mnemonic and pretending
    # otherwise would be worse; Alt+C then P is how anybody reaches this.
    "radio.acb_podcasts": "Ctrl+Alt+I",
    # The last two gaps on this bar (see the note above): after these,
    # Ctrl+Alt has only digits left and a new menu item will need a
    # rethink rather than a chord hunt.
    "radio.community_picks": "Ctrl+Alt+0",
    "radio.suggest_pick": "Ctrl+Alt+9",
    # Community > Add an Audiobook Collection... (2026-12-26): LibriVox
    # books, a podcast each. Something done a few times ever, so rule 9: an
    # F-key, not a short letter. Ctrl+Alt+F9 is free on this bar, on Cast's,
    # and system-wide nowhere; Cast's row is the same command on the same
    # chord (rule 2). The editors' Add Word to Dictionary never shares a
    # window with this one (rule 7).
    "podcasts.add_audiobook_collection": "Ctrl+Alt+F9",
    # ...and a fourth: go and re-read ACB's feed, now.
    #
    # F5, and F5 is not a compromise. Every Ctrl+Alt+Shift letter on this
    # menu bar is claimed (Ctrl+Alt+Shift+C is Choose Columns, which is how
    # the accelerator gate caught the first attempt at this), and the two
    # letters left anywhere -- Ctrl+Alt+I, Ctrl+Shift+O -- mean nothing.
    # F5 has meant "fetch that again" for thirty years, it was completely
    # unused in Quill Radio, and it is one key rather than four: the whole
    # complaint was that re-reading the schedule took too much finding.
    "radio.refresh_calendar": "F5",
    # Browse > Arrange Stations... (the Browse Stations window's own menu,
    # 2026-12-26). It was Ctrl+Shift+O from 2026-12-23, which is Mute in
    # every window of this app (the transport table and radio_main_keys), so
    # in Browse the menu advertised a key that only ever muted. Cast's
    # Rearrange key, Ctrl+Shift+R, is Recordings here, and every
    # Ctrl+Alt+Shift letter is spent or a family show/hide key. Arranging a
    # folder is occasional, so rule 9: an F-key past F9. Ctrl+Shift+F12 is
    # free on this bar and in every Radio window; it is the editors' Print,
    # which has no meaning here (rule 7). Not a Ctrl+Alt digit: on many
    # layouts Ctrl+Alt is AltGr, and Browse has a Find box to type in.
    "radio.arrange_stations": "Ctrl+Shift+F12",
    # The guided tutorials, in the F1 family: F1 answers about the control
    # you are on, Ctrl+F1 opens the book, and this opens the lessons. It
    # took Ctrl+Alt+F1 from Product Requirements (now Alt+Shift+F1) on the
    # family's own rule -- the doors are ordered by how often somebody
    # reaches for them, and a new listener reaches for a tutorial far more
    # often than anybody reaches for the PRD.
    "radio.tutorials": "Ctrl+Alt+F1",
    # Help > Key Card (#2217): the editors' Key Cheat Sheet alias, the same key
    # in every app of the family.
    "app.key_card": "Alt+Shift+/",
    # Ask QUILL Radio and Use My ChatGPT Subscription (2026-09-29): the
    # assistant on the listener's own ChatGPT plan, with what is playing
    # attached to every question. Ctrl+Shift+8 is one of the three gaps
    # the 2026-08-25 note above left (Ctrl+Shift+6, 7, 8); the digit
    # carries no mnemonic, and Alt+C then R is how most people will reach
    # it. Alt+F5 is the account window, the same key the editors give the
    # same window, so a person who set it up in QUILL Lite finds it here.
    "radio.ask_quill_radio": "Ctrl+Shift+8",
    "radio.chatgpt_account": "Alt+F5",
    # The family's AI (codex.md Phase 3, 2026-11-01). Ask QUILL Radio became
    # Ask, the family's one conversation window, and keeps its id and
    # Ctrl+Shift+8 (rule 5: nothing moves). The editors' Ctrl+4, Ctrl+6 and
    # Ctrl+8 cannot follow it here: Ctrl+1 to Ctrl+9 are Quill Radio's
    # Window menu keys on every window (quill/ui/window_menu.py), and a key
    # claimed twice means one of the pair silently never fires. So Which AI
    # Am I Using is Ctrl+F8 -- the 8 of the editors' key, moved to the
    # function row -- and Choose Your AI is Ctrl+Shift+F8, the same key with
    # Shift for "and open the window" (Ctrl+F8 pressed twice opens it too).
    # Both were free on this bar and on Cast's, where the same two commands
    # take the same two keys (rule 2). The divergence from the editors is
    # this comment and its row in app_ai_keys.APP_AI_DIVERGENCES (rule 11).
    "tools.hosted_ai_which": "Ctrl+F8",
    "tools.hosted_ai_choose": "Ctrl+Shift+F8",
    # The family's Usage and own-key keys, free here. Privacy Agreement
    # takes Cast's Alt+Shift+F2: the editors' Ctrl+Alt+Shift+K is this bar's
    # Keyboard Shortcuts Sheet.
    "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
    "tools.hosted_ai_own_key": "Alt+F2",
    "tools.hosted_ai_privacy": "Alt+Shift+F2",
    # Describe the Video (codex.md 10B.5): the family's Describe key, the
    # editors' Ask About an Image chord, free on this bar.
    "radio.describe_video": "Ctrl+F5",
    # Search YouTube... (Station) and Read Comments... (Video), 2026-10-03:
    # the last two of the three Ctrl+Shift digit gaps named above. Digits,
    # so no mnemonic is pretended; Alt+S then H and Alt+D then M are the
    # one-key-at-a-time routes.
    "radio.search_youtube": "Ctrl+Shift+6",
    "radio.youtube_comments": "Ctrl+Shift+7",
    # Video > YouTube (2026-10-03): Live Chat, YouTube Video, Skip Sponsor
    # Segments and Search YouTube with Filters. The Ctrl+Shift digit row is
    # spent, so these take the Ctrl+Alt+Shift digit row, which was wholly
    # free on this bar; 7 sits beside Read Comments' Ctrl+Shift+7 on
    # purpose -- the chat and the comments are the two conversations.
    "radio.youtube_live_chat": "Ctrl+Alt+Shift+7",
    "radio.youtube_video": "Ctrl+Alt+Shift+8",
    "radio.youtube_sponsorblock": "Ctrl+Alt+Shift+9",
    "radio.youtube_search_filters": "Ctrl+Alt+Shift+0",
    # Station: Connect and Disconnect YouTube Account, and Quillins: Manage
    # Quillins (developer builds: future.youtube_oauth and future.quillins_menu
    # are unreleased). The menu gate walks the bar in a developer build too, and
    # every enabled item needs a route (rule 8). Rare commands, so rule 9: a key,
    # not a short one. Not Insert: it is NVDA's and JAWS's own modifier in every
    # combination (reserved_keys.py), so a chord ending in it never fires. These
    # three punctuation keys are the ones every other default table leaves free
    # (checked against every_default_chord).
    "radio.connect_youtube_account": "Ctrl+Alt+;",
    "radio.disconnect_youtube_account": "Ctrl+Alt+'",
    "tools.quillins_manager": "Ctrl+Alt+]",
    # Recordings > Process with Auphonic in Quill Converter... (#2189): Q for
    # Queue. One of the few Alt+Shift letters left on this bar, and the chord
    # QUILL Studio and QUILL Cast give the same command (rule 2).
    RADIO_COMMAND: CHORD,
}
