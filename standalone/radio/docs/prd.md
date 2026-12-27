# Quill Radio -- Product Requirements

Version 4.0.0 (2026-12). It follows 3.0.4, the last published version.
There was never a public 3.1 or 3.2: the work prepared under those numbers
(sections 21 and 22 below say why the number moved) is part of 4.0.0, and the
changelog's 4.0.0 section lists it by subject. Sections marked "(4.0.0, ...)"
describe what 4.0 does; anything marked **Not in 4.0** is a future item, kept
here so the reasoning is not lost.

**What 4.0 adds, in one list** (each has its own section, or a line in the
changelog): Ask (Community > Ask..., Ctrl+Shift+8) and Choose Your AI
(Ctrl+Shift+F8); Find and Record (Ctrl+F3); Describe the Video (Ctrl+F5) and
Start Watching for Changes (Ctrl+F9); Local Media (Station > Local Media...,
Ctrl+O) and QUILL Lineups (Ctrl+U); Search YouTube (Ctrl+Shift+6); the
time-shift buffer on disk, tiered Rewind and song marks; Lyrics, Identify This
Song and What the Station Played; By Place in Browse Stations; Radio Receivers
(Ctrl+Alt+Shift+F7); Notifications (Ctrl+Alt+Shift+F3) and Activity
(Shift+F9); Say or Type a Command (Alt+F11); the Project Gutenberg audiobook
list downloaded on request (section 33); Add an Audiobook Collection
(Community menu, Ctrl+Alt+F9), sets of LibriVox books added as podcasts in
one step, shared with QUILL Cast; Audiobookshelf (Station > Audiobookshelf
Servers..., Alt+Shift+K, and a Browse Stations branch), a listener's own
audiobook server with progress kept in step, shared with QUILL Player; and
the station catalog refresh
(Station > Update Station Catalog, Ctrl+Alt+Shift+G; section 11). Removed in
4.0: the QuillVille menu (section 8, "No family-launcher menu") and the
built-in SomaFM source (below).

**SomaFM is retired:** The shared Radio implementation retires the built-in
SomaFM source in response to its published third-party-client terms. Known
catalogue entries and direct playback and recording paths are filtered or
blocked. A SomaFM favorite a listener saved stays in the list but does not
play. Older SomaFM references below describe historical design or releases, not
a current supported source. The shared Windows Media dependency moves to
PyWinRT 4.0.3 and Windows SDK 10.0.28000.2705 projections, with WinRT device
objects and player event handlers released at shutdown.

**Distribution licensing:** Installed Radio editions use the QuillVille
Runtime, which includes PyMuPDF 1.28.2 under AGPL-3.0 through GLOW, although
Radio does not expose GLOW. The exact source of PyMuPDF, and of every other
GPL, LGPL or AGPL part, is published with each release
(`scripts/collect_copyleft_sources.py` writes the manifest), and portable
builds leave GLOW out. See the PyMuPDF licensing record and Licences and
Notices.

## 1. Product statement

Quill Radio is QUILL's internet radio, shipped as its own small Windows app for people who want the radio on without loading a full writing environment. It is screen-reader-first, keyboard-complete, and deliberately small -- and by 1.0 it is a complete radio product: organization, recording resilience, timers, and appliance-grade startup.

## 2. Architecture requirement: not a fork

- R-1. All feature code lives in the upstream `quill` package (`quill.apps.radio`, `RadioMixin`, `AppShellFrame`, `quill/core/radio/*`, `quill/ui/radio/*`). This repository contains only the product wrapper (entry point, icon, installer, docs). Nothing here reimplements a feature.
- R-2. The app stays in sync with QUILL by construction: the wrapper depends on `quill` from the upstream repository, and the one-file build pulls the entire package. Divergence is only permitted for content that exists because QUILL is not in the picture.
- R-3. Data is shared, not copied: favorites (folders, custom names, per-station volumes), recently-played history, recordings, schedules, the wake-up timer, and settings live in the same `%APPDATA%\Quill` store QUILL uses. The one exception is a portable copy, which keeps all of it in its own `data\` folder (P-3).
- R-4. Keystrokes are the app's own (menu accelerators), kept separate from QUILL's keymap so nothing collides with editor shortcuts.

## 3. Scope (all reused from upstream; all shipped in 1.0)

**Listening**
- Station browser over blended directories including RadioBrowser, iHeart and TuneIn, with a Source facet, genre/country dropdown filters, test-play, and favorite; bundled ACB Media directory; custom stream URLs; website stream finder with a Test/Stop Test toggle. SomaFM is retired as noted above.
- iHeart and TuneIn directory sources + Unified Find Stations (upstream `core/radio/iheart.py`, `core/radio/tunein.py`, `core/radio/directory_search.py`; #1116, #1117, #1132). iHeart is indexed from its public XML sitemap (`www.iheart.com/sitemap.xml` -> the `livestations` sub-sitemap, two HTTPS GETs) and each station's real stream (iHeart-native HLS or a StreamTheWorld redirect) is resolved lazily from its own page on demand; the sitemap index is cached once per Browse Stations session with a Refresh button, and a name search resolves up to `IHEART_RESOLVE_CAP = 5` matches. TuneIn goes through RadioTime's open OPML API (`opml.radiotime.com` -- `Search.ashx`/`Browse.ashx`/`Tune.ashx?partnerId=RadioTime`, no key/auth; a bad guide id self-validates to "nothing found"), resolving up to `TUNEIN_RESOLVE_CAP = 10` per search. `directory_search.merge_and_rank` blends all four sources into one de-duped (by stream URL, then name+country), exact-match-first list; each non-RadioBrowser row is labeled "via <source>". The Browse Stations dialog adds a Source facet dropdown (All sources / RadioBrowser / iHeart / TuneIn / SomaFM / ACB Media / Website) and turns the tag/country free-text into a genre editable combo and a country dropdown auto-filled from the directory (choosing one fires the search). Find Streams also resolves iHeart/TuneIn station pages directly (`link_finder` `_PORTAL_HOSTS`, `_tunein_candidates`; #1131, #1105, #1087). All failure-tolerant (a down source never blanks the list), egress via each client's single reviewed `_fetch`, off in Safe Mode via `refuse_in_safe_mode`. This reverses the earlier "TuneIn deliberately left out" non-goal (upstream QUILL PRD §5.84f), approved 2026-07-17; TuneIn uses RadioTime's public API, not a competitor-data scrape.
- Networks browse section, quick-play favorites, and browse position memory (this release; `quill/core/radio/networks.py`, `quill/ui/radio/browse_tree_dialog.py`, `quill/ui/radio/browse_position.py`, `quill/ui/main_frame_radio.py`, `quill/core/keymap.py`, #1384). A **Networks** branch in Browse Stations groups well-known broadcasters (public broadcasters worldwide, US news/talk, US public radio, sports, music) as one-click nodes, each a curated `radio_browser.search_stations` query so it adds **no new egress site**; syndication services with no single stream of their own (Westwood One, NBC News Radio, ABC News Radio) open an affiliate name-search, labelled as such. CBS News Radio is deliberately excluded (the syndicated service ends 2026-05-22). Ten `radio.play_favorite_1..10` commands play the first ten favorites directly (`Alt+1..0` in Quill Radio via `APP_KEYMAPS["radio"]` -- they were `Ctrl+Alt+Shift+1..0` until 2026-09-16, when QUILL's editor took that row; rebindable, on the Command Palette). Browse Stations remembers the top-level source last selected and reopens there instead of collapsed. The equalizer target is already met by the existing Sound Enhancements (3-band EQ + presets + compressor/mono/night mode, applied via mpv's native `af`).
- JavaScript-player resolution in the website stream finder (upstream `core/radio/triton.py`): Triton Digital / StreamTheWorld players (the `player.listenlive.co` network and thousands of broadcast stations) compute their stream URL in JavaScript, so it never appears in the page HTML and a plain-HTML scan finds nothing. Quill Radio detects the player, reads the station callsign from the Triton PWA's own logo asset name, and resolves it to a real playable mount through Triton's JS-free provisioning API (`playerservices.streamtheworld.com`), offering both the MP3 and AAC streams. Gated to pages that actually are Triton players and to a callsign the API validates, so it never surfaces a wrong stream; the response is parsed through the hardened `core/safe_xml` wrapper. One added egress, inventoried in QUILL's network-egress audit (§N-1), reached only from the same explicit Scan button and disabled in Safe Mode.
- One transport control (Play becomes Stop), mute, volume with per-station memory, single-player rule (starting any stream silences sibling media, radio or podcast, in every app).
- What's Playing (Ctrl+T) with a clean, configurable announcement (upstream `core/radio/now_playing.py`, #1068): parses the `key="value"` broadcast-automation metadata some stations pack into their ICY StreamTitle (and the plain "Artist - Title" convention) into title/artist fields, and renders them through a user-set token template (`{title}`/`{artist}`/`{raw}` with `[optional]` segments) stored in `RadioHistory.now_playing_template` and edited in Preferences (Ctrl+,). Default `{title}[ by {artist}]`. 2.0.1 adds review/copy: `radio.whats_playing_details` opens a read-only, selectable, character-reviewable dialog with a Copy button, and `radio.copy_whats_playing` copies the clean text straight to the clipboard (#1134).
- What's Playing server status-endpoint fallback (upstream `core/radio/station_status.py`, #1111, #1112): when the ICY side-tap and the playback engine's own `media-title` both come up empty (common on HLS), Quill Radio reads the current title from the stream server's own public now-playing status endpoint -- Icecast `/status-json.xsl`, SHOUTcast v2 `/stats?json=1`, or v1 `/7.html` -- on the same host it is already streaming from. Same-host only, off in Safe Mode.
- Paged station search (upstream `radio_browser.search_stations` offset + the Browse Stations dialog, #1064): 200 most-listened-first results per request (was 50) plus a More Stations button that pages the RadioBrowser directory beyond the first page; a finished search states when more exist and suggests narrowing.
- Self-healing stream recovery (upstream `core/radio/recovery.py`, #1065): on a playback error, a confidence-ordered ladder runs off-thread -- re-resolve a moved StreamTheWorld mount, refresh the URL from the directory, then (opt-in, `RadioHistory.recover_from_website`, default on, off in Safe Mode) scan the station's website with the shared Triton + "Listen Live" link-following scanner. A single unambiguous result auto-plays and self-heals the favorite; multiple candidates are announced for the user to pick in Find Streams. One attempt per station per session; all egress via the already-reviewed sites. `link_finder` also now follows a bounded allowlist of listen/live/play/tune-in `<a>` links one level deep, benefiting the manual Find Streams too.
- Recently Played (capped, de-duplicated), Play Last Station, optional resume-on-launch.
- What's Playing: ICY track titles on demand and optional announce-on-change (off by default).
- Stream fallback: a directory station whose stream errors is re-fetched by uuid and retried once, self-healing the saved favorite.

**Organization**
- Favorites Manager: nested path-based folders, live rich search, Move Up/Down, Mark-and-Move (Move Above/Below adopting the destination folder), station rename (custom display names used everywhere), folder rename carrying descendants, folder delete that returns stations to the top level.

**Recording**
- Record now; Record Station (a different station than the one playing, for N minutes); scheduled recordings (once/daily/weekly).
- Concurrent recording (2.0.2, upstream `quill/core/radio/*`, `ui/radio/*`): the recorder holds any number of independent recordings, not one. `RadioRecorder` became a manager of `{job_id: RecordingJob}` -- each job owns its own ffmpeg process, recent-stderr tail (no cross-contamination of the fatal/transient verdict), reconnect counter, user-stopped flag, Windows kill-on-close handle, and resume marker; `active_jobs()`/`job(id)`/`active_count` replace the old scalar `current_*` getters (kept as back-compat), `stop(job_id)` / `stop_all()` replace the single `stop()`, and the state-changed callback carries the `job_id`. `RecordingSettings.max_concurrent_recordings` caps concurrency (0 = unlimited, the default); at the cap `start()` raises `RecordingLimitError` (a `RecordingError` subclass) and the scheduler holds the entry pending via `on_busy` and retries within its window -- the old "already in progress" hard refusal and its fragile string-match in the scheduler are gone, so overlapping scheduled shows all record. A reconnect reuses the same `job_id` (and the original `started_at`/`scheduled_end`) so a recording's row and marker keep a stable identity across a drop. Record Now targets the listened station (`_radio_playing_job_id`): stop it if it is recording, else start a new job; Record Station's single-recording guard is removed. UI: the Recordings window lists one row per active recording with per-row **Stop Recording** (by job id) and **Stop All Recordings** (shown at >=2), mirrored in the Record menu and the tray/status menu (`radio.stop_all_recordings`); the status bar / tray read "(N recording)". Crash-resume is multi-marker: `recording_resume.py` writes one `<job_id>.json` per recording under a markers directory (migrating a legacy single-marker file), and launch offers a single `ResumeRecordingDialog` for one interrupted recording or a batched `ResumeRecordingsBatchDialog` for several. Everything lands in the shared `quill` package; nothing is vendored into the wrapper.
- Schedule management (upstream `ui/radio/schedule_recording_dialog.py`, #1106): Edit an entry in place, Duplicate it, and Enable/disable it without deleting (a disabled entry renders "(disabled)" and does not fire); 12-hour or 24-hour time entry (`parse_time_of_day`, "7:30 PM" or "19:30"); and a per-entry time-zone dropdown ("(local time)" plus all zoneinfo zones) so an entry fires at the correct absolute moment and the list shows zone-labeled times.
- Recordings list: live status (Recording with growing size / Recorded / Scheduled), Play, Stop Recording, Open in Folder, Remove. Refresh is an in-place diff keyed by file path (no-op when unchanged; selection/focus/scroll preserved), not a rebuild; the active row shows a live elapsed time and scheduled rows show their zone-labeled times; the tray tooltip carries "(recording)".
- Auto-reconnect: process-level retry into numbered part files; enabled/attempts/spacing configurable; user stops and duration-cap finishes never retry. ffmpeg is not allowed to re-request a live stream inside one file (no `-reconnect_streamed`, 2026-10-15): a drop ends the part, and ffmpeg's exit 0 on a dead input is read from its last stderr lines (or the growth watch's stall verdict) as the drop it is.
- Pre-roll guard (2026-10-15; upstream `core/radio/recording_preroll.py`, `recording_preroll_guard.py`; xradio2 section 6.1): many stations play an advert to every new connection, so a recording could open with it, and a reconnect could splice a second one mid-show. On a recording's first connection to a live http(s) stream (not HLS, not YouTube) one reference connection opens 20 seconds later and its first 75 seconds are decoded to a loudness outline in memory. At finalize every part's opening is compared with the reference and the other parts; what two connections share from their first moment (4 to 70 seconds, audible and varying) is cut from the front of each part by stream copy before the join, and a continuation part that was only the insert is removed. The listener hears how much was removed. When unsure it cuts nothing, so a rotating advert or no advert leaves the file as captured. No setting. Recording from the player's own connection (FreeRadio's approach) was not built: scheduled recordings and reconnects have no live connection to reuse.
- Settings: format (mp3/ogg/flac/wav, plus a raw stream-copy mode), bitrate, destination, filename pattern with tokens, max-duration safety cap.
- Raw/lossless capture (upstream `core/radio/recording.py`, listener request): a "Raw stream -- exactly as sent, no re-encoding (lossless)" format (`format="copy"`) stream-copies the server's audio packets with ffmpeg's `-c:a copy` -- no decode, no re-encode -- so the saved file is bit-for-bit the original broadcast, the most faithful capture for a listener who wants to do their own lossless editing/conversion. Bitrate and Sound Enhancements are meaningless with no re-encode and are dropped. The output container follows the stream's own codec, chosen from a one-time bounded `ffprobe` of the first audio stream (mp3->`.mp3`, aac->`.aac`, vorbis->`.ogg`, opus->`.opus`, flac->`.flac`, ...), falling back to Matroska audio (`.mka`) for anything unrecognized -- a universal lossless copy container; a missing/failed probe degrades to `.mka` rather than blocking the recording, and the resolved extension is reused across auto-reconnect continuation files.
- Recording reliability (upstream `quill/core/radio/*`, 2.0.0; R1-R4): a reported round of recording bugs closed in four phases, delivered in the 2.0.0 release. (R1) the Recordings list is an in-place diff keyed by file path -- a screen reader is no longer yanked to the top mid-read; the active recording is counted from the recorder itself (a temp-folder recording is no longer invisible), a firing schedule is no longer double-counted, completed one-time entries drop out of the scheduled count, and the active row shows a live elapsed time. (R2) the scheduler uses a next-due-timestamp window model (an entry is due from `start` through `start + duration`, so a late arrival starts with the remaining minutes and launch catch-up is free); `last_fired` is stamped by entry id only on a successful start, `once` entries auto-disable after firing, a same-minute conflict defers via `on_busy`, and the scheduler thread is lock-guarded and can no longer die silently. (R3, new feature) resume across restart: an `ActiveRecordingMarker` is written at start and cleared on a clean stop (a crash leaves it); on launch, `reconcile_temp_strays` moves finished temp orphans to the destination and leaves a still-writing file untouched, then per `RadioHistory.recording_resume_choice` (`ask`|`always`|`never`, default `ask`) Quill Radio offers to resume for the remaining minutes within a 10-minute grace via an accessible dialog (Resume/Skip/Don't-ask-again; a corrupt marker is discarded). (R4) pipeline hardening: a reconnect records only the remaining time to `_scheduled_end` (not a fresh full duration); `uniquify()` replaces the unconditional `-y` overwrite and continuation parts keep the original start timestamp; a drop is classified fatal (disk full / HTTP 404/410/451 only, narrowed in 2.0.1 so a transient 403/408/5xx/network drop reconnects) vs transient before any reconnect attempt is spent, with the stderr tail cleared on a reconnect/progress signal so a recovered-from error cannot poison a later verdict; and on Windows ffmpeg runs in a job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` so a crashed host takes the child down, with the stop wait moved off the UI thread. Everything lands in the shared `quill` package; nothing is vendored into the wrapper.

**Timers**
- Sleep timer (shared radio/podcasts fade-and-restore).
- Wake-up timer: once or daily at HH:MM; fires only within a 5-minute window (never retro-fires); "once" disables itself; requires the app running (tray counts); honest about that in the UI.

**Shell**
- System tray with full controls and the app's own icon; Send to Tray (Ctrl+W) and Exit; hardware media keys (play/pause, stop) system-wide while running, never stolen from an app that already owns them, released on exit.
- Global show/hide-to-tray hotkey (2.2.0, upstream `ui/app_shell.py`, `ui/tray_hotkey.py`, `apps/radio.py`): a system-wide chord toggles the main window between shown and hidden-to-tray from any app, even without focus, over the same Windows `RegisterHotKey` mechanism the hardware media keys use. Best-effort registration -- if another app already owns the chord it is skipped silently (no error), with the tray icon and the Alt+F4-to-tray preference as the always-present fallbacks; playback/recording continue while hidden. One unique chord per family app so they never collide -- Quill Radio Ctrl+Alt+Shift+R, QUILL Ctrl+Alt+Shift+Q, Quill Weather Ctrl+Alt+Shift+W. Windows-only. Detailed in §8.
- Command Palette scoped to the app's registry; Redeem Unlock Code (shared store); in-app update check that downloads the installer with spoken progress and offers Install now; About.
- Diagnostics (upstream `core/radio/radio_logging.py`, `RadioHistory.debug_mode`/`log_dir`; #1130, #1124, #1122): a Verbose logging (debug-mode) checkbox in Preferences applied live via `set_radio_debug` (no restart), and a settable Log folder; recording stderr is captured into the log so a failed capture leaves a trail.

Out of scope by decision: QUILL's editor, AI, speech transcription, braille, and TTS stacks (not installed); a custom update engine beyond download-and-run.

## 4. Accessibility requirements

- A-1. Every interactive element has an accessible name; upstream inventory gates audit the shared surfaces.
- A-2. Focus lands on the favorites list at launch; focus dead zones are defects.
- A-3. All dialogs route through the shared dialog contract (modal ids, focus placement, region announcements) and are registered in the dialog inventory.
- A-4. Every action announces its outcome; silent state changes are defects. Track-title announcements are opt-in so ambient chatter never surprises anyone.
- A-5. Full keyboard operation including manager reordering and the tray menu; Delete/F2/Enter conventions consistent across lists.
- A-6. The main window exposes a focusable, arrow-navigable status bar (F6 to enter, a second F6 or Escape to leave) whose cells announce live state and act on Enter, with a per-cell context menu -- a keyboard- and screen-reader-first alternative to a passive, sighted-only status line. It is user-hideable (View > Show Status Bar).
- A-7. View-menu visibility toggles (Show Station Details, Show Status Bar) persist across sessions and are honored by every surface that owns the affected control; a hidden control is never a focus stop.
- A-8. A low-vision text-size control (View > Text Size) scales the main window's fonts (favorites tree, transport buttons, now-playing line, status bar) and persists; reordering and every list action remain fully keyboard-operable at every size.
- A-9. Long-running background audio (playback, recording) keeps the machine awake so it does not stop unattended; the behavior is user-controllable and defaults on, and never inhibits display sleep (audio-only need).
- A-10. The shared-runtime download is accessible wherever it appears. Any download of the QuillVille Runtime -- from an installer or from the app's own first launch -- presents a progress bar that reports correctly to NVDA, JAWS, and Narrator and announces progress as a percentage; a silent or screen-reader-invisible download is a defect.
- A-11. **Every menu item shows a keyboard route, and no key is claimed twice.** Every enabled item -- top level, submenu, and dynamic rows such as Recently Played -- carries an accelerator in its label, because walking a menu to discover there is no shortcut is a cost paid on every visit, and a key claimed by two items means one of them silently never fires. Items backed by a registered command render through `_menu_label`, so the label shows what is *actually* bound and follows a rebinding in Keyboard Shortcuts; per-app defaults live in `keymap.APP_KEYMAPS` (app keys, not editor keys -- Ctrl+B is Browse Stations here and Bold in QUILL). Only a disabled status readout is exempt. Enforced from the built menu bar by `tests/unit/ui/test_menu_accelerators.py`, which also rejects any key wx cannot bind. Measured before the rule landed: 49 of 115 items had no accelerator, seven keys were claimed twice, and two advertised keys (`Ctrl+Shift+Plus`/`Minus`) were being discarded by wx outright.
- A-12. **A Close button closes.** Surfaces that can run modeless (Browse Stations, Find Stations, Manage Favorites, Schedule Recording) bind theirs through `dialog_contract.bind_close_button`: `wx.Dialog` handles `ID_CANCEL` for free and `wx.Frame` does not, so the window model's conversion left four Close buttons doing nothing, with only Escape working. A control that looks like the way out and is not is worse than no control.
- A-13. **Every control on a window has an Alt key, and it is a letter the menu bar has not claimed.** A button mnemonic on a frame competes with the menu bar's: when the transport button claimed Alt+S / Alt+P those keys opened the Station and Playback menus instead of stopping the radio (#1208), and the fix at the time removed the button's mnemonic entirely -- trading a broken key for no key. Two buttons kept colliding ones until 2026-08-16 (Add to Fa&vorites vs &View; &Record vs &Record), both silently dead. The rule is a *free* letter, never no letter: P&lay/S&top (Alt+L / Alt+T), Add to &Favorites, Rec&ord, &Browse Stations, plus Ctrl+. as an unconditional stop beside Ctrl+P's toggle (Ctrl+Alt+P until 3.0.0, when it collided with Connect to Spotify). Status-bar cells are exempt -- they are a read-out reached with F6 and arrows (A-6), and spending six letters on them would starve the actions that need them. Enforced by `tests/unit/ui/test_button_mnemonics.py`, which checks both halves (a key exists; the menu bar does not answer it first).
- A-14. **One transport table, and every window answers to it.** Quill Radio has always had exactly one player object; what it lacked was one *keyboard*. Speed, skip and chapters were menu items on the main frame, and a menu accelerator only fires for the window that owns the menu bar -- so in Browse Stations half the transport did not exist, and the window a listener stood in decided which half. Every verb is now one row in `core/radio/transport_commands.py` (id, label, key, the verb that performs it, and two honesty flags), and the menus, the `wx.AcceleratorTable` built by `ui/radio/transport_keys.install`, the Command Palette and the player panel's buttons are all rendered from it -- four doors, one implementation, so a menu can no longer advertise a key the keyboard lacks. Ten windows install it: Browse Stations, Find Stations, Manage Favorites, the Recordings list, Song History, the chapter list, Now Playing, the download queue, Find Streams from a Website and the player panel. Short-lived settings pickers (`search_sources_dialog`, `browse_sources_dialog`) deliberately do not.
- A-15. **A key that acts says so, and a key that cannot says why.** A silent key is indistinguishable from an unbound one, which is how a listener concludes a feature is broken. The refusal half was built first (`transport_commands.refusal`: "This is live radio, which plays at broadcast speed and has no chapters or position to move through"). The success half was missing until 2026-08-19 -- `toggle_play_pause`, `stop` and `toggle_mute` are not in `bounded_playback_ui`, so they reached the controller and announced nothing outside the main window. Mute is the load-bearing case: silence is the intended effect, so without a word there is no way to tell muting from the stream dropping. `transport_keys._describe_after` now speaks all three from the post-call state.
- A-16. **One fact, one sentence, one distance.** Volume had drifted into three readings ("Radio volume 45", "Volume 45" with no unit, "Volume 45 percent.") and two step sizes (10 through the menus, 5 through the shared keyboard), chosen by which window had focus; and a step while muted changed the level without lifting the mute, announcing audio that did not exist. `transport_keys.describe_volume` is the single sentence every surface calls, and `_step_volume` defers to the player's own stepper (which already cleared mute) rather than reimplementing it. The same rule applied to prosody: every announcement in the Radio tree ends as a sentence, because a screen reader applies sentence-final intonation on a full stop and Radio fires announcements back to back -- enforced across the AST of every Radio module by `tests/unit/ui/radio/test_announcement_punctuation.py`, with `# announce-punctuation: exempt` as the escape hatch.
- A-17. **Delete leaves the cursor on the row that took its place.** Two list managers answered this differently and both wrongly: Recordings restored selection by identity (a deleted row has none, so nothing was selected or focused) and Favorites fell through to "select the first item" (so deleting the fortieth favourite read out the first, with focus still in the tree). `core/radio/list_cursor.py` answers it once, wx-free -- `index_after_removal` for a list, `neighbour_key` for a tree, which is rebuilt wholesale and therefore needs the answer computed *before* the removal. An emptied list says so rather than going quiet.
- A-18. **A dialog never repurposes an app-global chord.** Being modal hides the conflict -- an app accelerator does not reach a modal dialog -- but `EVT_CHAR_HOOK` precedes accelerators, so the moment those chords become window-wide (which A-14 does for the transport, and which the Command Palette already claims) the dialog silently wins. Found in the verbosity token editor, which bound Ctrl+T and Ctrl+Shift+P (`window.new_document_tab` and `app.command_palette`) and now uses F5 / Shift+F5.
- A-19. **The playback state says what is true, and the app owns its own membership rule.** A stalled stream (`paused-for-cache`) was *announced* while the state stayed PLAYING, so the status-bar cell and the tray tooltip claimed playback through dead air; a reconnect re-entered CONNECTING, which is what a station somebody just *chose* does. Both are states now (`BUFFERING`, `RECONNECTING`) and the engine reports both edges of a stall rather than only its start. The rule that makes such a split safe: **a state model may not carry private copies of its own membership**. "Is a stream on the air?" was spelled `state in (PLAYING, CONNECTING)` in fifteen places, so two new members would have silently broken all fifteen -- Stop reverting to Play mid-stall, standby allowed during a reconnect, a sleep timer that came due mid-stall leaving the radio on all night, Play/Pause *restarting* a stalled station. `ACTIVE_STATES` / `RESTARTABLE_STATES` / `RUNNING_STATES` in `ui/radio/playback_state.py` replace all of them; the wording lives in `ui/radio/playback_status.py`, which every surface reads. Related: a reconnect attempt is now **spoken**, which the module's own docstring had promised since 3.0 while writing the sentence into a field nothing read.
- A-20. **Absent is not the same as announced.** The 2026-08-17 runtime work recorded that *"is it present?" is not "does it work?"*. This is its other half. With the engine preference at its default (`"auto"`), a missing `libmpv-2.dll` fell through to Windows Media in silence -- the one spoken line about it was reachable only from Preferences -- so a listener lost live pause and rewind, output-device choice, Volume Boost, relay-free Sound Enhancements, stream track titles, stall detection and every Ogg/Opus/HLS station with nothing saying so. Requirements: a degraded installation says **one** plain sentence at launch naming what is missing, what it cost and what to do; it is **spoken and deferred**, never a modal that fights a screen reader for focus a launching app has not settled (cf. #259); a **healthy** installation says nothing, because a launch that reports "all is well" every time is one nobody can listen past; the mark is a **signature** of which tools are missing rather than a "seen" flag, so a second loss is news and one telling is not forever; the probe asks the **same predicate the engine selection asks**, because a health report that probes differently from the code it describes will eventually describe a machine nobody has; and a station whose container needs libmpv gets the real reason, conservatively, so a station that was merely off the air is never blamed on a missing component. `core/radio/media_health.py` (pure) and `ui/radio/media_preflight.py` (the probe and the mouth).
- A-21. **A first minute, for somebody who has never used this.** Three screens -- welcome, find something to listen to, keep the ones you like -- the shape QUILL Cast already uses. It does **not** run for anybody who already has favorites, however they got there (imported list, restored backup, upgrade), because explaining how to find a first station to somebody with forty is a way of saying nobody checked. Skip is a first-class button and skipping counts as done. Every keystroke a screen teaches is resolved through the **live keymap**, so a rebound key is the key taught and an unbound command names its menu item rather than rendering empty braces. The words live in the wx-free `core/radio/onboarding.py` so they are testable and cannot drift between a label and an announcement; the same module carries six one-shot tips (once ever, never modal, one switch). **The flow has a caller** -- Cast's equivalent dialog has existed for months with none, which is indistinguishable from having no first-run flow at all.

## 5. Packaging requirements

- P-1. Native launcher, not a stamped interpreter. The per-app entry-point exe (`QuillRadio.exe`) is a tiny, genuinely-compiled-from-C native launcher (`quill/native/launcher/*`), not a renamed/rcedit-stamped `pythonw.exe`. This closes the ACB-reported AV false positive: the old stamped-`pythonw.exe` pattern is the textbook signature for a repackaged/backdoored Python, and the honest fix is to stop producing that shape. The launcher is a process-spawn shim (resolve a Python runtime, `exec` `<python> -m quill.apps.radio`); it does not link `python313.dll`, so it is decoupled from Python's ABI and is signtool-ready when signing lands. The legacy stamped-`pythonw.exe` remains as a best-effort build fallback for one more release (build machines without MSVC/cmake) and as a runtime-resolution fallback for in-place upgrades. Design record: `docs/design/native-launcher-2026-07-24.md`.
- P-2. Shared QuillVille Runtime, install-once-per-user. Every QuillVille app (main QUILL, Quill Radio, Quill Weather, QUILL Audio Studio) shares one Python engine -- the QuillVille Runtime -- installed once at `%LOCALAPPDATA%\QuillVille\Runtime\<major>\` and reused by all of them, so a second app starts instantly with nothing large to fetch. The native launcher's resolver (`quill/native/launcher/runtime_resolve.c`) prefers the shared runtime, then a private embedded runtime beside the launcher, then the legacy `pythonw.exe`; it never crashes and shows a product-specific error dialog if none resolve. The runtime is reference-counted at `%APPDATA%\Quill\runtime.state.json` (owned by `installer/shared-runtime.iss`): install-if-absent on setup, and removed on uninstall only when the last referencing app is gone. ffmpeg and libmpv (the mpv playback engine, with its GPL license texts and source-offer note) stage into the runtime's `tools\` and are found via `QUILL_APP_ROOT`.
- P-3. Two distribution artifacts, one question -- installed, or carried (3.0.0, 2026-09-26; the same two QUILL Lite ships):
  - *Installer* (`Quill-Radio-Setup-Shared-<version>.exe`), recommended for most people: installs the shared runtime if it is absent, then the app, with a Start Menu entry and an uninstaller; Inno Setup, its own AppId, `{autopf}\Quill Radio`, current-user only (no all-users choice or elevation/UAC prompt). The shared runtime is also installed per-user. Uses the shared `%APPDATA%\Quill` data (R-3).
  - *Portable zip* (`Quill-Radio-Portable-<version>.zip`): fully self-contained, no install, no runtime network use, runs from anywhere including a USB stick. Carries a genuine unmodified embeddable Python plus bundled ffmpeg/mpv. **A portable copy writes nothing to the host computer**: settings, favorites, history and everything else live in the `data\` folder beside `QuillRadio.exe` from the very first launch, with no setting to find first (`quill/core/storage_mode.py` recognizes `QuillRadio.exe` as portable evidence). Deleting the `data\` folder turns it into an ordinary copy that uses this computer's profile.
  - *Retired*: the thin ("Lite") installer and the Companion zip, which shipped only in pre-release builds. The Companion zip installed nothing, so it bound to whatever shared runtime was on the machine -- possibly older than the app, with no way to self-heal, because the bootstrap fires only when no runtime resolves. The thin installer traded download size for a first-launch runtime download and a network dependency. Retiring them strands nobody: both installers share an AppId, so the full installer upgrades a thin install in place, and the updater falls through to an installable asset when a release publishes none for the running edition (`core/updates.py::_app_asset_url`). Rationale of record: the header of `standalone/radio/scripts/build_release.ps1`.
- P-4. No runtime download at install or first launch. Both artifacts bundle everything they need, so neither performs a download. Where any QuillVille surface does fetch the shared runtime, A-10 governs it.
- P-5. Uninstall never deletes `%APPDATA%\Quill` -- QUILL, Quill Weather, or QUILL Cast may still use it; the shared runtime is likewise left in place while any other QuillVille app references it.
- P-6. Release artifacts: `Quill-Radio-Setup-Shared-<version>.exe` and `Quill-Radio-Portable-<version>.zip`, published on the QUILL repository's releases under the tag `quill-radio-v<version>`. **Help > Check for Updates... (Ctrl+Alt+U)** behaves exactly as QUILL Lite's: it asks only "portable, or not" (`match_edition=False`) and offers the matching artifact; the Update Available dialog shows the release's What's New notes in a read-only box that takes focus, with Update (default, Enter) and Close (Escape); a manual check that finds nothing says "You are up to date" in a dialog; and the silent once-a-day launch check speaks only when an update exists and can be turned off in Preferences (Ctrl+,).

## 6. Network requirements

- N-1. Every outbound surface is inventoried in QUILL's network-egress audit: RadioBrowser and SomaFM (search/tags/countries/click-votes/byuuid fallback); iHeart (`www.iheart.com` public sitemap index + on-demand station-page GETs to resolve a stream); TuneIn via RadioTime's OPML directory (`opml.radiotime.com` search/browse/tune, `partnerId=RadioTime`, no key); the user-typed page for Find Streams (plus, for a Triton/StreamTheWorld player page or an iHeart/TuneIn page, one follow-on call to that provider's public API to resolve the stream); the same single fetch serves a web address typed into any search box (`federated_browse`'s `WEBSITE` source), which contacts no directory at all; the playing stream itself for ICY titles and, as a same-host last-resort for What's Playing, that stream server's own Icecast/SHOUTcast status endpoint; and the QUILL repository's GitHub releases (tags `quill-radio-v*`) for the update check. Playback (mpv) and the metadata/status requests send a "Quill Radio" User-Agent. No telemetry of any kind. (Sound Enhancements' local relay, §8, is loopback-only and never reaches the network itself -- it filters the same stream this section already covers.) A recording of a live http(s) station also opens one short reference connection to that same station, 20 seconds after it starts, so the pre-roll guard can hear what the station plays to every new listener (documented in the audit beside the recording's own ffmpeg).
- N-2. Safe Mode disables the radio's network surfaces along with the feature, **per branch** rather than as one app-wide switch: `browse_sources.LOCAL_SOURCES` names the branches that need no network at all (Favorites, ACB Media, NFB Radio, the Networks catalogue), and every other branch refuses out loud with its own words rather than showing an empty folder.
- N-3. **The cost rule.** No integration may create a recurring financial obligation -- no paid API subscription, per-request or per-stream charge, commercial SDK licence, required premium or paid developer account, revenue share, paid proxy, or paid metadata service -- for Community Access, for Quill Radio, or for the listener, for anything a listener needs. Optional provider functionality that independently costs money must never be required for the core integration.
- N-4. **The access rule, which is stricter than the cost rule and is what actually governed the 3.0 sources.** A source must need **no API key, no account, no developer registration, and no business relationship**. This is why Apple Podcasts is the podcast directory and Podcast Index is not (2026-08-13): Podcast Index's key is free, and a free key is still a key to configure, to support, and to explain to somebody at the worst possible moment.
- N-5. **No provider is load-bearing.** Every source can be switched off and the app is whole without it; a source that is off is never contacted, so the toggles govern egress rather than display. If a provider changes its terms, its adapter can be disabled through configuration, Quill Radio keeps working, no automatic paid upgrade can occur, and no listener can unexpectedly incur a charge.
- N-6. **Release gate.** Before every release, each provider integration is re-checked against N-3 and N-4. A provider whose required API, SDK, playback mechanism, directory access, or basic listener functionality has acquired a mandatory recurring cost is removed or disabled rather than shipped.
- N-7. **Provenance is not optional.** Every result names the provider it came from, in the row text and not only in a details pane -- including a row whose data is joined from two sources, which is why the Wikidata branch labels its rows "from Wikidata" while Radio Browser still supplies the stream.
- N-8. **Caching, in three tiers plus the browse cache.** Short for searches and trending, medium for item metadata, persistent for favorites, history and resume positions; `core/radio/directory_cache.py` adds the browse-level tier (fresh -> live -> stale, with a reportable age). Audio itself is never cached unless a download was explicitly requested. The Internet Archive adapter's cache is not optional -- the Archive's automated-access policy asks for caching, a descriptive User-Agent, restrained concurrency, and `Retry-After` on HTTP 429, and all four are honoured.
- N-9. **All feedback goes to support by email, and nothing goes to GitHub (2026-09-26).** Get Help from Support (Ctrl+Alt+F2), Report Bad Station and Suggest a Station or Podcast (Ctrl+Alt+9) all reach `support@community-access.org`, where a person at Community Access reads and answers. The route is the listener's own mail program: `support_dialog.send_by_mail` builds a `mailto:` from a `core/support_message.SupportMessage` (product and version in the subject, the listener's words first), cuts it to `MAILTO_URL_LIMIT` with the full text on the clipboard, and, when no mail program answers, puts the whole message on the clipboard and names the address. Nothing is sent until the listener presses Send in the mail program, and the app says exactly that. Quill Radio therefore makes **no** outbound request to deliver feedback, files nothing on a public site, and carries **no GitHub credential**: the bundled issues-only "feedback token" and its `-TokenFile`/`-SkipToken` build step are gone from `scripts/build_release.ps1`, and a public build no longer fails without one. Suggest a Station or Podcast keeps its local validation (required name and address, `http(s)://` only, no spaces, not already in Community Picks) and composes its message with `core/pick_suggestion.support_message`; it previously POSTed a GitHub issue with that token and fell back to a pre-filled issue page, both removed. Get Help from Support no longer tries the feedback-hub dialog first; email is its only route. The public web form under `docs/site/picks/suggest/` and the `picks-build.yml` catalogue pipeline are separate and unchanged.

## 6a. Accessibility rules every browse branch inherits

Standing requirements, not a description of finished work: a new source in the
Browse Stations tree meets all of these or it does not ship. They were learned
one at a time from real faults, which is why each says what goes wrong rather
than only what to do.

Most of these the dialog already honours. They are written down so the nine new providers inherit them rather than each rediscovering them.

- **The count is announced on expand, and the cursor does not move.** Already the rule (#1188). A source that supplies `child_count` announces *before* the fetch as well.
- **A folder that is empty says why**, and distinguishes "this genre has no stations" from "this source could not be reached". The current `_add_children` announces a count of zero; that is not enough, and a source that is down must not read as a source that is empty.
- **A lazily-resolved leaf says what will happen before it happens.** A Mixcloud leaf says it opens in your browser. A TuneIn or Apple leaf says it resolves first. Nothing surprises the listener after Enter.
- **Loading is announced once, on the node, never on a timer**, and a slow branch does not block the tree. Already true.
- **Every bound is spoken.** Find-in-folder already reports when a depth, result, or fetch budget cut a search short. The **More...** node is the same principle applied to pagination: a truncated tree must never look complete.
- **Refresh works on every branch**, and says what it refreshed.
- **Safe Mode refuses out loud, per branch.** Local branches -- Favorites, ACB Media, NFB Radio -- keep working, which is the current behaviour and worth preserving deliberately.
- **A provider that is switched off is not in the tree at all**, and makes no request. Same rule as `search_sources.py`: the toggles govern egress, not display.
- **Browse-position memory survives the new sources.** `browse_position.py` keys on the tree path; opaque `node_id`s must be stable across sessions for this to keep working, which is a real constraint on providers that might be tempted to embed a cursor or a timestamp in an id. They must not.

---

## 7. Non-goals

macOS/Linux standalone builds (upstream QUILL covers macOS; the tray pattern does not exist there), auto-updating in place, telemetry. A full DSP effects rack (reverb, tempo/pitch, spatial audio) -- Sound Enhancements (§8) is a small, purpose-built three-band EQ and compressor, not a general effects rack.

**YouTube search and browse (decided 2026-08-12).** yt-dlp's `ytsearch:` works, needs no key, and is **against YouTube's Terms of Service**. The sanctioned route is the Data API v3, which needs a key and carries a quota. Radio's other directories (RadioBrowser, SomaFM) are open APIs built to be consumed this way; YouTube is not, and the difference is the whole argument. **No search branch** -- paste a link or a playlist. Revisit only via the Data API with the *listener's own* key, which is the shape the Spotify integration already uses.

**Commercial and relationship-gated directories (closed 2026-08-14).** Quill
Radio will not pursue, license, or integrate a station directory that requires a
commercial agreement, a paid tier, a partner approval, or a per-application
developer key. That closes the whole pile that had been kept open as a "worth an
email" list: **airable**, **vTuner**, **myTuner**, **Radioplayer**,
**Radio.net**, **Online Radio Box**, **Streema**, and the **SHOUTcast** developer
directory. **Broadcastify** was already out on its own terms (as of June 2026 the
feed-catalog API is USD 2,500 per month and they decline to license new
consumer-facing scanner applications).

Three reasons, and the third is the one that settles it:

1. **N-3 and N-4.** A recurring cost is forbidden outright, and even a *free*
   key is a key to configure, to support, and to explain to somebody at the worst
   possible moment. That is the same reasoning that put Podcast Index out.
2. **The premise expired.** vTuner's selling point was its Location / Genre /
   Language / Quality classification -- and Quill Radio 3.0 builds Country,
   State, Language, Genre, Quality, Trending and Recently-Changed browse from
   data it already fetches, for nothing. A commercial catalogue moved from "the
   thing that unlocks browse" to "a second opinion on a catalogue we can already
   browse", which is a very weak reason to accept anybody's terms.
3. **It is a standing dependency on somebody else's goodwill.** Every branch in
   the tree today can be switched off and the app is whole; none of them can be
   revoked. A licensed catalogue can be, and building the discovery experience of
   an accessibility product on something revocable is the wrong trade at any
   price.

The SHOUTcast API request sent on 2026-08-12 is abandoned rather than awaited,
and the two commitments made in it (a spoken source label, and per-source
recording suppression on request) lapse with it -- nothing was ever built on
them. **SHOUTcast streams remain fully supported**; it is only the directory that
is out, and `My Servers` browses an individual SHOUTcast or Icecast server with
no directory involved at all. **Radio Garden** stays out as a directory for the
same reason (undocumented API, no terms); its appeal is largely covered by the
Wikidata axes and Browse by Country.

Reopening any of this needs a new reason, not a new email.

**A watch link carrying `&list=` is not a playlist.** The listener asked for that video. Quietly expanding it into fifty stations would be a nasty surprise, and "it was technically in the URL" is not consent. Add-from-playlist is its own explicit command.

## 8. Since 1.0

- **QUILL Lineups, and saved places that survive a restart (4.0.0; `core/lineups/`, `ui/lineups/`, `ui/radio/lineups_host.py`, `lineups_playback.py`, `lineups_commands.py`).** Named lists of anything Radio and Cast play -- stations, saved places, podcasts and episodes, YouTube videos, playlists and channels, Local Media and recordings -- filled by rules whose Keep choice says when each item goes, and by hand, where the listener's hands outrank the rules. One shared `lineups.json` that both apps edit at once without losing each other's changes; a peer window with its own menu bar (Playback > Lineups..., Ctrl+U); Add to Lineup on every row that plays; play-through of mixed kinds; Start Here per app. Requirements in section 23. Saved browse places in Favorites no longer vanish on restart (23.12).

- **Local station website corrections and the Windows startup preference (4.0.0).** A station's Website button opens the playing station's website, or the selected favorite's when nothing is playing. If no address is available, the button asks whether to add one; the question is suppressed in Quill Radio and QUILL only when **Add Website** is confirmed with **Don't ask me again** checked. **Edit Website...** is available from station-row menus in Browse Stations and Manage Favorite Stations. A saved correction is kept in Radio's local history, keyed to station identity, and takes precedence over the directory's homepage without changing the provider record. Only HTTP(S) URL syntax is validated; no validation request is sent. Leaving an edit blank clears the correction. The Preferences checkbox and Station-menu check item both control the same per-user Windows Run entry; the Preferences checkbox is disabled for portable copies and reports a failed change if Windows refuses an installed copy's request.

- **Local Media: the listener's own files, in playlists (4.0.0; `core/radio/local_media.py`, `local_media_files.py`, `local_media_edit.py`, `browse_local_media.py`; `ui/radio/local_media_ui.py`, `local_media_playback.py`, `local_media_window.py`, `local_media_window_menu.py`, `local_media_window_commands.py`, `local_media_edit_ui.py`, `local_media_manage.py`, `local_media_browse.py`, `local_media_commands.py`).** Requirements as shipped:
  - *A store of paths, never contents.* Named, ordered playlists of local audio and video files (the book player's audio list plus AIFF, MKA, AC3 and others; MP4, MKV, WebM, MOV and other video), each item with stable integer id, path, and title/artist/album/length read once off the UI thread through Cast's `local_tags` (mutagen). `radio-local-media.json`, `schema_version` 1, loaded through `versioned_store.load_with_migration` (the pre-release `files` shape migrates with a backup; a newer file is read and never downgraded), classified `versioned` in `persistence_audit`. A missing file keeps its place and is said to be missing; Locate re-points it and the rest of its old folder; Remove Missing Items is undoable.
  - *Ways in.* Station > Local Media... (`radio.local_media`, Ctrl+O, also on every peer window's Station menu and in the Go To pool), the Browse branch `localmedia` (second, under Favorites; `localplaylist:<id>` folders and `localitem:<id>\t<item>` leaves; local, so it works in Safe Mode; introduced by browse-visibility epoch 4), action rows (Add Media Files, Add a Folder, New Playlist, Import a Playlist while empty, Open the Local Media Window) and the Command Palette (open, add files, add folder, next, previous). Add a Folder is recursive in natural order and the playlist follows the folder: new files join when it is opened.
  - *The window.* A peer `wx.Frame` with its own menu bar (Local Media, Edit, Arrange, Play, plus the app's Station and Window menus) in Quill Radio; a modal dialog with a Close button inside QUILL. Playlists `ListBox` and an items `ListCtrl` whose columns come from the shared column machinery (`radio.local_media`: Title pinned, Artist, Album, Length, File name; Folder and Added off by default). Empty library: the lists step aside, a sentence explains, focus is on Add Media Files, and the sentence is said once. One table (`local_media_window_menu.MENUS`) builds the menu bar, labels the context menus and answers the keys in the char hook, so the modal shape has the same keys; none of them shadows the transport, media, Station or window keys (tested).
  - *Playback.* The ordinary radio player on a file station (`is_recording=True`, no `station_uuid`), so resume, speed, Sound Enhancements, Show Video and the sleep timer apply unchanged. The session (on the controller) orders item ids with the shared `PlayQueue`: shuffle is one permutation until Shuffle Again, repeat-one repeats on a natural end only, stop-after outranks repeat and clears itself; `PlayQueue.follow()` keeps the permutation through edits. Up Next is a detour that never moves the playlist's own place. `track_end` hands a natural end to the playlist after the reconnect and book checks; the chapter keys step by item when the file has no chapters left; Where Am I appends "3 of 12 in Road Trip". A file played from the Browse tree finds its playlist from the listing it came from. Missing files are skipped and counted.
  - *Editing.* Pure list arithmetic in `local_media_edit` (block moves that close gaps, move to position, insert, remove, restore order by id, one-time sorts); every reorder speaks its new position once ("Moved to 3 of 12"), nothing the reader already says. Cut marks and Paste moves (before, or after with Ctrl+Alt+V); Copy pastes copies and puts paths on the clipboard. Undo is the family slot (`undo_last_ui`), by id, so an old undo never loses a newer add. Delete Playlist asks with No as the default and is undoable.
  - *Properties and the drive (2026-10-17, todo item 46).* Local Media Item Properties (`local_media_manage.properties_text`) ends with the drive the file is on, from the shared wx-free `quill/core/volume_info.describe_volume`: identity (root, label, kind from `GetDriveTypeW`, file system), capacity, used with percent, and free space available to this user, in File Explorer's 1,024-based units with exact bytes. Read-only and local; a removed drive, an unreachable share or a permission refusal is one sentence and the rest of the box still shows. The audit found no folder or drive properties window anywhere in the family, so the drive is reported from the file windows that already exist; no file manager was added.
  - *Not done, on purpose.* No hardware Next/Previous media keys (Radio does not take them from other players), no smart playlists by tag, no cross-app sharing with QUILL Cast's library, and no Local Media view in the main window's five views.

- **YouTube subscriptions import, and the account question answered (3.0.0; `core/radio/youtube_takeout.py`, `ui/radio/youtube_takeout_ui.py`).** A listener asked whether Quill Radio could sign in with a YouTube account and synchronise their history. Both were researched against Google's own documentation and both are **no**: the [Developer Policies](https://developers.google.com/youtube/terms/developer-policies) forbid a third-party client from *"separat[ing], isolat[ing], or modify[ing] the audio or video components"* (which audio-only playback is), from background players, and from downloading or offline storage -- with **no Premium exception** -- and watch history was removed from third-party reach years ago (`playlistItems.list` answers `watchHistoryNotAccessible`; Watch Later likewise). The answerable part of the question was "do not make me paste forty channel addresses", and it is answered **without an account**: Google Takeout's `subscriptions.csv` (Channel ID, Channel URL, Channel title) imports straight into the existing `ChannelStore`. **The OAuth route was considered and refused, and the reason is the requirement**: signing a listener's real Google account into an app that also runs yt-dlp extraction puts the *account* at risk rather than merely the feature; it would additionally require every listener to create a Google Cloud project (seven console steps, since QUILL ships no shared identity) and add a credential to store, refresh and protect. The file route authenticates nothing, stores no credential, makes no API call -- so none of YouTube's API terms bind us -- and works offline and in Safe Mode. Verified while deciding: our extraction passes no cookies and no credentials, so playback is anonymous today and this keeps it so. The parser is deliberately tolerant (missing, reordered or localized header; BOM; quoted commas; a lost URL column falling back to the channel id; junk rows skipped individually), because one mangled row must not cost the other ninety-nine. One-shot by design: no background sync, and re-importing skips what is already followed. 11 tests.
- **An update offers back the edition you are running (3.0.0; `core/install_edition.py`, `core/updates.py`, `ui/app_shell.py`, the `.iss` markers).** *Superseded for the final release: with two artifacts (P-3), Check for Updates asks only "portable, or not" (P-6); the edition marker remains for the family apps that still publish four.* Reported twice -- #1100 ("what was downloaded was the portable version rather than the full installer") and again 2026-08-16 ("whenever i update it shows me the portable"). #1100 was closed after fixing one axis, and the complaint outlived it because **three** faults produce the same symptom. (1) `_running_portable_build` looked for `unins000.exe` beside `sys.executable`; on the shared QuillVille Runtime that is `%LOCALAPPDATA%\QuillVille\Runtime\QuillVilleRuntime.exe`, installed `uninsneveruninstall`, so no uninstaller sits beside it and *every* installed listener answered "portable" -- the root cause both reports describe. (2) `_pick_asset` chose among four published assets by file extension, so an installed listener got whichever `.exe` GitHub listed first (the 2.6 MB thin setup even when running the 240 MB full edition) and a Companion listener got an `.exe` that cannot install a zip-based copy. (3) The uninstaller test knew only the literal `unins000`, while Inno writes `unins001`, `unins002`... when a copy is installed over an existing one. The fix gives the app a real identity: each installer stages a `quill-edition.txt` marker, detection falls back to folder shape for installs that predate it, and the uninstaller is matched by pattern; an install that cannot be told apart resolves to the thin installer, which shares the full one's AppId and upgrades either. 15 tests, including one asserting each published asset matches exactly **one** edition, so "first `.exe` wins" cannot return. Two more repairs on the same path, the first the most serious defect found that day: **`shared-runtime.iss` installed the runtime where the launcher never looks.** `runtime_resolve.c` probes `Runtime\<major>\quillville-runtime.json` -- versioned, because the design keys runtimes by major so a future Python lands alongside rather than on top -- while the fragment installed to the unversioned `Runtime\`, so a clean install could not start: "Quill Radio could not find a Python runtime". `RuntimeDir()` now derives the major from `RuntimeVersion`; the thin installers had been probing the correct versioned path all along and keep it; and `tests/unit/structure/test_shared_runtime_installer.py` pins launcher and installers to each other, so either side moving alone fails the build. Found by running an installed copy, not by reading either file -- each was reasonable alone. Second: the fragment skipped the payload copy whenever the CPython version matched, so an update installed cleanly and left the old code in place.
- **Directories say when they are down, instead of looking empty (3.0.0; `core/radio/browse_failure.py`, `core/radio/directory_cache.py`, `core/radio/internet_archive.py`, `core/media/librivox.py`, `ui/radio/browse_feedback.py`).** The empty-versus-broken distinction the browse contract promises was leaking in two places. Every source wraps transport failures in its own coded error and the classifier matched only the outermost type, so LibriVox being unreachable for a day (Cloudflare 522 after a ~19.5 s hold) reported "no data in the folder" on every shelf; it now walks the `__cause__`/`__context__` chain. And the Internet Archive answers a failed search with **HTTP 200** plus `{"error": "[BACKEND_ERROR] ..."}`, which parsed to zero docs -- Radio Programs reported itself empty, and because that empty payload was a truthy dict it was **cached**, outliving the outage; the error body now raises (`service_unreachable`), empty listings are never cached, and `directory_cache` records a swallowed refresh failure so `browse` can still tell empty from broken without the cache layer having to raise into a tree. LibriVox browse also drops from the 20 s book-download budget to 8 s, and a branch names itself while loading and speaks up if it passes three seconds, because slow and hung are the same experience in silence.
- **AudioPub as a Community Audio source, v1 = Discover only (3.0.0; `core/radio/audiopub.py`, handlers in `core/radio/browse_libraries.py`).** AudioPub (audiopub.site) is an open-source (AGPL-3.0) platform whose agreement says uploads are publicly streamable and downloadable. Its own client code implements one JSON endpoint -- `GET /quickfeed/api?page=N`, 50 items per page, deliberately randomized server-side -- so v1 is exactly that: a **Discover** shelf (a random fifty, different every time, with a "More to discover" row), each row playable with a timeline and carrying its creator and play count. Two boundaries, both deliberate: (1) the software being open source does not make the *audio* freely licensed -- uploaders keep their rights, so AudioPub is live-only, excluded from the station catalog, and the Status view says why; (2) newest/popular/search/live-streams all exist server-side but have no public API, and the plan of record is to **ask the AudioPub developer to bless a small read-only API** for them rather than screen-scrape an internal one that can change. Live Now (Icecast at live.audiopub.site:8000, mount = user id) is the most interesting v2 branch once blessed -- playback is infrastructure Quill Radio already speaks.
- **Find became branch-smart, and the tree learned to read ahead (3.0.0; `core/radio/branch_find.py`, `ui/radio/browse_prefetch.py`, scoped filters on `catalog.store.search`).** *Find in this folder* used to answer one way everywhere: crawl the subtree and match labels -- which anchored on Podcasts meant crawling chart pages and never asking Apple's search engine (how a show as findable as Double Tap came back "no matches", reported 2026-08-16). Find now routes to the fastest honest channel for the anchor: the Podcasts branch asks the real iTunes Search API and answers with show *folders* that expand into episodes; a catalog-served Radio Browser axis answers from the local FTS index, scoped to the anchored country/state/language/genre/codec -- instant and offline; LibriVox, the Internet Archive, Project Gutenberg, SomaFM, TuneIn, iHeart, NOAA, Audius, Mixcloud and ccMixter each route to their own search engine (books and Archive items as drillable folders, TuneIn rows stream-resolved); only engine-less branches keep the bounded crawl, and an unreachable directory reports itself rather than posing as "no matches". Ctrl+F focuses the box from anywhere in the window. Every answer states its origin out loud ("Searched the whole podcast directory", "From your catalog"). The Find box moved **above** the tree -- one Shift+Tab away -- and the tree got **predictive prefetch**: highlighting a collapsed folder starts its fetch immediately and a just-opened folder's first child folders fetch behind it, so expands the listener was about to make open instantly. Prefetch is driven only by where the cursor actually is: hidden sources stay uncontacted, Safe Mode fetches nothing. Related fix: a Find Stations result that is a *work* rather than a stream (an Apple show, a LibriVox book) used to hand the player an empty URL and silently do nothing; Play now resolves it off-thread and starts the show's latest episode or the book's first section, announced by name.
- **Browse as a contract, not a window (3.0.0; upstream `core/radio/browse_nodes.py`, `core/radio/browse_sources.py`, `core/radio/browse_visibility.py`, `core/radio/directory_cache.py`, `ui/radio/browse_tree_dialog.py`).** The Browse Stations window knew the shape of all thirteen sources in it: adding iHeart had cost three internal node-kind strings and edits in six places, and *Find in this folder* carried a **second** copy of the same knowledge, hand-synchronised -- so a source added to the display and forgotten there was silently unsearchable, with no error to notice. `BrowseNode` is now the whole contract (folder / leaf / action, plus `note` and an optional `child_count`), every source answers exactly one question -- *what is inside this folder* -- through one registry (`ROOT_SOURCES` plus one handler), and the dialog knows only that a row is something to open or something to play. Adding a source is one registry entry and one function, both testable with no wx at all. The window ended **199 lines smaller while the tree it serves grew from thirteen root branches to thirty**, and its GATE-11 budget was ratcheted down to hold that: a change that puts a source-specific branch back inside it fails the build. Three behaviours came with the refactor: an empty branch distinguishes "this genre has no stations" from "that directory could not be reached" (they used to be indistinguishable, which is how a listener concludes a working source is broken); a folder announces its size with its name where the source can say cheaply; and `directory_cache` adds the fourth cache tier (fresh -> live -> stale) so a level survives a session, a failed refresh keeps what was there rather than blanking a working branch, and a cached answer reports its own age instead of implying it is current. `LOCAL_SOURCES` is what Safe Mode reads, per branch, rather than a single app-wide switch.
- **Nine new browse branches, none of them needing a key (3.0.0; upstream `core/radio/radio_browser.py`, `core/podcasts/apple_podcasts.py`, `core/radio/internet_archive.py`, `core/media/librivox.py`, `core/radio/gutendex.py`, `core/radio/free_music.py`, `core/radio/wikidata.py`).** The access rule is the organising principle: no API key, no account, no developer registration, no business relationship.
  - *Four axes the directory already published.* **By Country** -> state/region (the `/json/states/{country}/` **trailing slash is required** -- without it the API answers "this country has no states" rather than an error, which is a fault no unit test would have caught), **By Language**, **Trending Now** (`topclick`, genuinely distinct from `topvote` behind Popular Stations), and **Recently Added or Changed**. No new egress host: this is data Quill Radio was already downloading to fill two dropdowns.
  - *Apple Podcasts, keyless.* Storefront -> genre tree -> subgenre -> charts -> lazy `lookup` -> `feedUrl`. Genre tree cached a week, charts six hours, feed URLs a month; one chart request serves every genre in a storefront. **A chart row is tagged with its leaf genre and never its ancestors**, so filtering the US top 100 by Arts returned zero -- `genre_id_set` expands a genre to its subtree. Apple is discovery only: a show resolves to the publisher's own RSS and everything after that (episodes, audio, transcripts) comes from the feed, so the branch is switchable off at no cost to playback. **Podcast Index is out** -- decision 2026-08-13, reversing the earlier plan: it needs a free key, which means a key to configure, to support, and to explain to somebody at the worst moment, and transcripts never came from a directory in the first place.
  - *Internet Archive.* The collection tree walked to any depth (every item declares its parents, so one query shape walks all of it), `Retry-After` honoured on HTTP 429 per the Archive's automated-access rules, a **More...** node that states how many rows it is hiding rather than silently showing the first hundred of eight thousand, and rights metadata shown only where the item publishes it.
  - *LibriVox, Project Gutenberg, Audius, Mixcloud, ccMixter.* LibriVox: Recently Added, By Genre (43), By Author A-Z (~7,000); **no By Title**, because the catalogue supports no title filter in any form -- four were tried and all answer 404 or 400 while author works from the same address, and an axis that quietly finds nothing is worse than one not offered. Gutenberg: the 1,124 records carrying human-read audio, by topic and language. Audius: trending overall and within 27 genres, gated tracks dropped rather than listed and refused at play time. **Mixcloud is Mode A only** -- metadata browse, and activating a show opens it in the listener's browser; no stream extraction, and the row says so *before* activation, per Mixcloud's widget terms. ccMixter: by tag, each row carrying its own licence.
  - *Explore (Wikidata).* By City and By Format (P131/P415) plus On the Dial by FM band, matched conservatively against Radio Browser, which still supplies every stream. Labelled "from Wikidata" because the join is Quill Radio's, not either source's. **A place and a format are asked of Radio Browser directly** and topped up with Wikidata's call-sign matches: the reverse order takes Wikidata's capped, unordered slice as the universe, and Arizona opened to nothing while forty-eight of its stations were playable (reported 2026-08-16). **By Network was removed and By Format moved off P2360** in the same pass -- P449 is recorded for two US radio stations and P2360 for none, so neither folder could ever list anything; same reasoning as the RadioDNS non-goal below, and found by opening every axis in one sweep rather than waiting for a report. **By Owner (P127) was removed 2026-08-17**, and it is the rule the axis set now follows: *an axis stays only if Radio Browser can answer it directly*. Ownership is not a field Radio Browser carries, so an owner folder had no lead query and fell back to call-sign matching alone -- it counted correctly and then opened to nothing, or to a fraction of the named company, about three times in four. Empty-before-opening (By Network) and empty-at-the-leaf (By Owner) are the same defect at two depths.
  - *My Servers and YouTube Channels, and the action-row contract they needed.* `core/radio/my_servers.py` enumerates Icecast (`/status-json.xsl`) and SHOUTcast (`/stat`, `/7.html`) mounts with now-playing text on each; `core/radio/youtube_channels.py` pages a channel's uploads and playlists with no Google account. Both are branches you add to yourself, which needed the one node kind nothing had ever handled: `BrowseNode.is_action` existed and `browse_tree_dialog` ignored it, so "Add a Server..." and "Add a Channel..." were rows that did nothing on Enter -- precisely the failure `bounded_playback_ui`'s house rule exists to prevent. Dispatch is now `ui/radio/browse_actions.py`, one registry entry per action, so the window still learns nothing source-specific and the next "Add..." row costs a function. Three rules the actions share: the address is **probed before it is stored** (`my_servers.probe`, or the same shallow listing request the branch itself would make), and one that answers with nothing is refused rather than kept as a dead row; the probe runs on the task manager, never the UI thread, because a small box on a slow link can take the full twelve-second timeout; and Safe Mode refuses out loud, per action, before anything is asked. **`my_servers` is the one deliberate plain-`http` exception in the app**: a large share of small Icecast boxes are http on a high port and always have been, refusing them would refuse the whole audience the branch exists for, the address is one the listener typed, only a GET is sent, and no credential is ever attached. Written down rather than quietly made.
  - *Song Details (upstream `ui/radio/song_facts.py`).* `core/radio/musicbrainz.py` had been written and called by nothing; it is now the **Song Details** button in the Song History window -- release, year and length for the selected song, which is the difference between a list of titles and a history somebody can act on. Deliberately a button: automatic enrichment would issue a network request per row and spend a listener's connection on curiosity they never expressed. On the task manager, self-rate-limited to MusicBrainz's one request per second (the module keeps the interval itself rather than trusting callers), and **degrading to "nothing more is known"** rather than to an HTTP message -- somebody asking what album a song is from is not served by a status code. Injected into the dialog as a callable, matching the existing Background lookup, so the window keeps one injection style.
  - *RadioDNS is a non-goal (2026-08-14), and the module was **removed** rather than left as dead code.* It resolves a broadcaster's own service document from the **broadcast** parameters -- frequency, PI code, ECC -- and Quill Radio has no source of PI codes; wiring it would have meant a form asking a listener for a value nobody has, which is the same failure as an axis that quietly finds nothing. Its egress entry went with it, and `dnspython` was dropped from the dependencies, nothing else needing it.
- **Playlist formats, and the M3U8 ambiguity (3.0.0; upstream `core/radio/playlist_formats.py`, `core/radio/playlist_export.py`).** PLS, XSPF and ASX join M3U on import, and favorites export to all four -- each asserted to round-trip through its own parser rather than merely to serialise. ASX is read twice, strictly and then forgivingly, because in the wild it is frequently not valid XML at all. XSPF and ASX go through `safe_xml`, so a billion-laughs playlist is refused rather than opened. `classify_m3u` settles the real bug: an `.m3u8` is either a station list or an HLS manifest, the two share an extension *and* a first line, and handing the second to the importer produced a list of two-second "stations" -- content wins over extension, because a server naming a live stream `.m3u` is common, and every sniff outcome is speakable.
- **Where you stopped, for anything with an end (3.0.0; upstream `core/radio/resume.py`, `ui/radio/resume_playback.py`).** Deliberately separate from `core/media/positions.py`, which Cast and the Media Player use: that store keys on a *file* by name and size, and nothing Quill Radio plays here is a file. These key on the stream URL, normalised so a session token or a changed scheme still finds the place. A position under `MIN_RESUME_MS` is not a position and saving one *clears* the entry; within `END_MARGIN_MS` of the end counts as finished and clears it too; every failure degrades to "no saved position" and never reaches the player. Which rows have a timeline at all is `RadioStation.is_recording`, declared by the source that produced the row -- a live station has no position worth remembering. Extracted to its own module rather than grown inside `player_controller.py`, which is at its GATE-11 ceiling.
- **Timed transcript cues (3.0.0; upstream `core/podcasts/transcripts.py`).** `TranscriptCue`, `parse_transcript_cues`, `cues_to_text` and a binary-search `cue_at`, over WebVTT, SRT, Podcasting 2.0 JSON and YouTube `json3` -- the last arriving free with every YouTube resolve and previously discarded. `parse_transcript` is redefined as the timed form with timings removed, so there is one reader rather than two that drift; Cast's existing tests are the regression gate and pass untouched. This is the foundation for follow-playback, jump-to-line and spoken positions; the reading surface itself is not built.
- **Three silent faults (3.0.0; upstream `core/radio/xiph.py`, `core/radio/tunein.py`).** Xiph's genre index had outgrown the page-size cap and was being truncated mid-file, losing 412 genres and a *different* number on every refresh, in perfect silence -- the reader is deliberately forgiving of mangled markup, which is right for a website tweak and exactly wrong for a size limit. Truncation now raises; the cap fits the page. The same list was also being sorted alphabetically, destroying the directory's own popularity order (it opened on `00`, `00s`, `100.1`); source order is kept, obvious non-genres are filtered, and the branch offers the top 120. TuneIn's stream choice was a *filter* (first thing that is not TuneIn's own un-followable redirect) rather than a *ranking*, so it could hand back `http://` while an `https://` sat beside it; it now ranks not-a-redirect first, then encrypted over unencrypted, while still preferring a plain address that plays over an encrypted one that does not.
- **The download queue, its filing rules, and books that play back (3.0.0; upstream `core/radio/download_queue.py`, `core/radio/download_prefs.py`, `core/radio/downloaded_books.py`, `ui/radio/download_runner.py`, `ui/radio/download_queue_dialog.py`, `ui/radio/download_menu.py`, `ui/radio/book_playback.py`, `ui/radio/track_end.py`).** Saving one file needs no queue; saving a forty-chapter book while listening to something else is the real shape. **One transfer at a time, in the order asked** -- not a pool: every source here is a free library on donations, parallel fetches are a worse citizen for no audible gain, and order is what makes a part-finished book a *playable prefix*. The pump is re-entrant-safe by construction (each completion schedules the next from the UI thread's own callback), so there is no lock because there is no concurrency to guard. **View > Downloads... (Ctrl+Shift+J)** is the monitor; finished rows persist until cleared, because "did that actually download?" is the question asked most and a self-tidying list cannot answer it. Cancel/remove/clear-finished/clear-all all preserve what is on disk; the running row cannot be removed from under its own transfer. Closing the window honours `keep_going_in_background` and **states the outcome either way** -- silence in both directions is equally surprising.
  - *Filing is a design decision, not a preference dump.* `plan_destination` puts a podcast under its show and a book in its own folder, and adds an **author** folder only once a second book by that author exists -- an author folder holding one book is a folder you open and immediately leave, and the right answer depends on what is already on disk, which is why the function is given the library it files into. `safe_segment` handles Windows reserved names and trailing dots, since a silently-renamed folder merges two books into one.
  - *A downloaded book is read back off the disk, not indexed.* `downloaded_books` sorts naturally (2 before 10 -- a book that plays its tenth chapter second is worse than one that will not play), admits only audio (the licence note beside a CC track is not a chapter), and understands both filing shapes. The folder **is** the record: no database, no startup scan, so a chapter moved by hand simply changes the book. `book_playback.handle_finished` auto-advances, announcing position-first ("4 of 40"), and says when a book ends rather than leaving silence that is indistinguishable from a fault. It plays each chapter as an **ordinary station**, so resume, Sound Enhancements, the Winamp keys and Continue Listening all apply without earning them twice. `track_end.py` is the GATE-11 extraction that made room and is better for it: an end-of-playback is three different events (dropped live stream / chapter finishing / recording genuinely ending) and the order they are asked in *is* the logic.
- **Continue Listening spans local files (3.0.0; upstream `core/media/local_paths.py`, `core/media/continue_listening.py`).** `PositionStore` keys on file *contents* so a place survives moving, renaming and a different OS -- which is why it stores no path, and why local files could never appear in a resume list. A **local-only sidecar** records where each media id was last seen. Deliberately not a field on the synced record: a path is a fact about one machine, putting one in a travelling record leaks a folder layout to every device, and two machines disagreeing about a location is two correct answers rather than a conflict to merge. A stale hint is skipped rather than offered-and-failed; the position itself is untouched and is recovered the next time the file plays. Classified `cache` in the persistence audit, which is exactly what it is.
- **Download, and the rights rule that governs it (3.0.0; upstream `core/radio/downloadable.py`, `core/radio/media_download.py`, `ui/radio/download_command.py`, `ui/radio/browse_tree_menu.py`).** Quill Radio surfaced a great deal of freely-licensed material it could play and not save. The feature is small; the **policy** is the design. `downloadable.can_download` is a pure, unit-tested predicate over an **affirmative allow-list** (LibriVox, Project Gutenberg, Internet Archive, ccMixter, podcast enclosures), so an unrecognised source is refused rather than guessed at -- N-7's provenance discipline applied to writing files instead of reading them. Four refusals carry their own sentence, because a missing menu item is indistinguishable from a bug and the reasons differ in kind: **live** (no file exists; named Record Station as the command that does apply), **Spotify** (DRM), **YouTube** (a decision the PRD already records, restated rather than silently enforced), **Audius** (downloadability is the artist's choice and is absent from the listing, so no guess is made). The check runs at the transfer boundary as well as in the menu, so no path reaches the network without it. `media_download` fetches in bounded chunks with a `.part` file and a Range header, so a long transfer resumes and a cancel lands **inside** a file rather than between files; `download_book` walks chapters **in order** (a part-finished book is a playable prefix), isolates a failure to one chapter, and reports progress in chapters rather than bytes. A Creative Commons licence is written beside the audio -- saving the work and discarding its terms strips the one thing the licence exists to carry. One new reviewed egress entry; no new hosts, since every address comes from a directory the browse tree already reached. `browse_tree_menu.py` is the GATE-11 extraction that made room for the menu item, and `network_egress_entries.py` is the extraction that made room for the audit entry.
- **Federated search across the libraries (3.0.0; upstream `core/radio/federated_search.py`, `ui/radio/library_search.py`, `ui/radio/search_paging.py`).** 3.0 grew fifteen browse branches while Find Stations searched the same eight radio directories, so a listener could *walk* to a LibriVox book by author and could not *find* it by typing the title. Now LibriVox, Internet Archive, Project Gutenberg and Apple Podcasts are queried alongside the directories. **Not a new window**: rows land in the existing results list carrying their own `RadioStation.source`, which the Source column already renders and the Source dropdown already filters, and the existing cross-directory merge de-duplicates them unchanged -- a second search surface would be a second thing to learn for no gain. **No new egress hosts**: `internet_archive.search` adds a query shape to the scrape endpoint the tree already uses, and `gutendex.audiobooks` gained a `query` parameter that maps to Gutendex's own `search`. Four rules. **No cross-provider ranking** -- each source's own order is preserved within its group, because a relevance score comparing a LibriVox chapter with an Archive recording is a research project pretending to be a feature and a wrong one is worse than an honest concatenation. **One task per source**, so a slow library never holds up the others or the stations, with results appended as they land and the listener's cursor preserved mid-read (`_show_category_for_library_results`). **One announcement, when the last source reports** -- the pending counter exists solely to make "last" knowable, because a list that announces itself five times cannot be read. And **a source that cannot be searched says so** -- `search=None` plus a written reason, named once in the summary, since "no results from Mixcloud" and "Mixcloud cannot be searched" are different facts and only one means try different words. **No source is in that state.** Audius, Mixcloud and ccMixter shipped declared unsearchable ("trending only", "categories", "tags") and all three publish a keyword search; verified against the live services 2026-08-14 and wired the same day (`free_music.audius_search` / `mixcloud_search` / `ccmixter_search`, `/v1/tracks/search`, `/search/?type=cloudcast`, and `api/query` with `search=` instead of `tags=`). The parsers needed no change at all, because a search result and a trending result are the same object from the same service -- which is the measure of how small the gap was, and of how easily a shelf becomes a believed limit. **Mixcloud stays Mode A**: search changes how a row is found and nothing about what it is, so no stream URL is extracted and the row still opens the show's page in the browser, labelled before Enter. The unsearchable machinery is kept for the next source that genuinely lacks a search; having nowhere honest to record that is what let three wrong claims stand for a release.
- **Video, and the accessibility specification it is built against (3.0.0; upstream `core/radio/video_formats.py`, `core/radio/caption_style.py`, `ui/radio/video_window.py`, `ui/radio/video_commands.py`, `ui/radio/video_output.py`, `ui/radio/mpv_video_mixin.py`, `ui/radio/caption_settings_dialog.py`, `apps/radio_video_menu.py`).** Quill Radio could play a YouTube link and could not show it -- video was off in three separate places, none of them a bug, all of them the right first version. The consequence had become wrong: a lecture with slides or a livestream with an on-screen crawl was a partial product, **low-vision listeners were excluded from a feature nominally for them**, and a blind listener could not share what they were hearing with a sighted person in the room.
  - *The design, in one sentence.* **Video is a view onto playback, never a mode of playback.** `attach_video` sets mpv's `wid` to the panel's handle and flips `vid` from `no` to `auto`; `None` reverses both. mpv accepts both at runtime, so **showing and hiding the picture never restarts the stream and never costs the listener their place** -- which is the property that makes video safe to offer at all. Never opening the window leaves 3.0's behaviour byte for byte.
  - *Two URLs, not a merge.* YouTube serves adaptive video and audio separately. Having yt-dlp merge them means downloading the whole video before a frame plays -- not streaming, and impossible for a live broadcast. `pick_video_stream` therefore chooses a **video-only** format (tallest to `MAX_HEIGHT = 1080`, then bitrate, then frame rate; combined formats are skipped, since the single-URL path already handles them and pairing one with a separate audio file would play the programme twice) and the audio is handed to mpv's `audio-files`. This is what mpv's own `ytdl_hook` does internally. A live HLS manifest carries both, so the existing path is unchanged and `pick_video_stream` answers with nothing.
  - *The surface, which is where video players fail.* An mpv-rendered child window is, to assistive technology, an unnamed handle containing nothing. The panel carries an accessible **name** (the video's title, updated silently on change -- it is for somebody navigating there, not an announcement for somebody listening), a **description** stating what it is and where the controls are, is in the tab order **exactly once** with no trap, and **never takes focus by itself** except deliberately once, on open. A top-level `wx.Frame` rather than a docked panel: the main window's tab order is screen-reader-tested and must not be perturbed, a frame can be moved to a second monitor, and one window with one Close is unambiguous. **No on-screen buttons** -- every command is a menu item, a palette entry and a rebindable key, because duplicating them into an unlabelled strip is how video players become inaccessible. The status line is **not a live region**; a self-announcing position display is the commonest way a media player becomes unusable. **The close handler opens no modal**, which is a repository-specific hazard already hit once on wxMSW.
  - *Section 508 503.4 shapes the menu.* Captions and Audio-and-Described-Audio are Playback items beside Volume because the rule requires user controls for captions and for audio description at the same menu level as volume. Read as a design instruction rather than a checkbox, it produces a better menu for free.
  - *Captions (503.4.1, WCAG 1.4.3 and 1.4.4).* External caption file via `sub-add`; `CaptionStyle` -> `mpv_properties` is the only place that knows mpv's caption properties. **Opaque background by default** -- caption text sits over arbitrary moving pictures, so no colour can be guaranteed to contrast with what is behind it, and a solid box is the only honest answer. Sizes are percentages of the player's own default (so they scale with the window) up to **300%**, because 1.4.4 asks for 200% and a floor is not a target. Three text colours and three backgrounds rather than a colour picker: a free choice invites a combination that fails silently. Every stored value is clamped, because a settings file is somebody else's input. An **automatic** caption track is announced as automatic, once.
  - *Photosensitivity (WCAG 2.3.1), answered honestly.* A stream cannot be analysed for flashing before it plays, so the claim is not made. Instead: video never starts on its own, the picture can be **dimmed** through mpv's `brightness`, and **hiding it is one keystroke from anywhere in the app** -- escape from an unpleasant image must not require finding the right window first.
  - *Keyboard only (WCAG 2.1.1, 2.1.2).* Every capability has a command, resize and full screen included; no new command takes a bare letter or number, which would collide with station-list type-ahead; full screen has two documented exits and **speaks both on entry**, because a way out that is true but unstated is not usable.
  - *Deliberately not built.* **No YouTube web player or IFrame API** -- it would bring a WebView, its accessibility, its adverts and its tracking into an app whose house position (recorded in `link_finder.py`) is to prefer the user's real browser for anything accessibility-sensitive. **No video downloading**: the resolve stays `download=False` and recording still captures audio. **Video is not the default** and never becomes it.
  - *Consent.* `YOUTUBE_CONSENT` promised only "the audio stream behind the page", which stopped being the whole truth; it now says audio *or* video and states the rights reminder more firmly. The consent **flag does not reset** -- somebody who consented to YouTube has consented to YouTube, and asking twice for a superset is friction rather than ethics -- so the change is stated plainly in the release notes for everyone who already agreed.
- **Described audio (3.0.0; upstream `core/radio/audio_tracks.py`, `ui/radio/audio_track_dialog.py`, `ui/radio/track_selection.py`, `apps/radio_video_menu.py`).** **The product's reason for existing, and the strongest single differentiator in the app.** A described audio track is a second narration saying what a sighted viewer can see. Broadcasters publish them; YouTube carries them on a growing number of videos; and the desktop-player state of the art is an audio-track menu reading "Track 1 / Track 2 / Track 3", which for a blind listener is not a control but a puzzle solved by playing each in turn. **Audio > Audio and Described Audio... (Ctrl+Shift+A)** and **Play Described Audio (Ctrl+Alt+D)**. `tracks_from_info` reads the renditions yt-dlp already reports on every resolve (audio-only, deduplicated, URL kept); `is_described` is a **pure, unit-tested** predicate, generous about form and strict about meaning -- "English (Audio Description)", "descriptive", "eng-desc", "English AD", and the BCP 47 `x-description` / `x-desc` / `x-ad` subtags -- so the heuristic can improve as publishers change their labelling without touching a line of UI. `describe_track` **names** each rendition ("English (described)") and drops yt-dlp's own quality notes (`medium`, `DRC`), which describe the encoding and not the content. Four product decisions: the described track is listed **first with the cursor on it** and its availability stated *above* the list, because that is the one fact the listener opened the window to learn; it is **ordered, never filtered**, so somebody who did not ask for description is never surprised by it; **selection keeps the position** (`track_selection.play_audio_track` reads `position_ms` before the reload and restores it through `_pending_resume_ms`, because a rendition is a separate URL rather than a channel of one stream, and losing an hour of a film to enable description would defeat the feature exactly where it matters); and **absence is reported with what the video does have** (`summarise`), never as a disabled command -- "no described audio" alone leaves the listener unable to tell a video's omission from an app's limitation. **And the feature announces itself** (`track_selection.announce_described_if_new`, called from `_on_radio_state_changed`): a video carrying a described track says so **once**, keyed on the station so a repeat is impossible within a session, naming the key. This is the part that decides whether the feature reaches anybody -- a command you must already know about only serves the people who least need it, and essentially nobody expects a desktop radio player to offer described audio. `_selected_audio_track` is cleared on every `play_station`, so a choice made for one video never silently carries to the next.
- **Transcripts, end to end (3.0.0; upstream `quill/ui/transcript_reader.py`, `ui/radio/transcript_command.py`, `apps/radio_video_menu.py`, `core/podcasts/transcripts.py`).** **Playback > Transcript... (Ctrl+Shift+T)** on a finished video. The caption track was already being captured by every YouTube resolve and discarded; `PlayerController.caption_track()` exposes it and `fetch_transcript_cues` parses YouTube's `json3` through the same cue reader Cast uses. The window is **shared with Quill Cast**, not Radio's own -- two transcript readers would drift apart the day after the second was written -- and it is a read-only `wx.TextCtrl` rather than a custom list, so arrow keys, word and line movement, selection, the review cursor and Find all behave exactly as they do everywhere else. `line_starts` and `cue_index_for_offset` map character offsets to cues and back, which is what lets Enter seek correctly however the caret got there. **Follow the audio is off by default** (while somebody is reading, playback must not move their caret) and silent while on (a position per line would be unusable); every position is spoken as words through `spoken_duration`; Save As keeps the timings via `cues_to_vtt` / `cues_to_srt`, both asserted to round-trip through the parser rather than merely to serialise; and an **automatic** caption track is announced as automatic in the heading, because a machine transcript presented as a human one is exactly the confident wrong answer rule A-10 exists to prevent. Four refusals, each with words: a live stream has no transcript, a video with no published captions says so, Safe Mode refuses before any request, and an unparseable file is reported. The fetch is on the task manager, never the UI thread. `apps/radio_video_menu.py` is the GATE-11 extraction that made room for the menu item, and it returns its id refs so `radio.py` can still pin them.
- **A dropped live stream reconnects, in two layers (3.0.0; upstream `ui/radio/mpv_radio_engine.py`, `ui/radio/live_reconnect.py`, `ui/radio/player_controller.py`, `core/radio/iheart.py`).** Reported against KFI Los Angeles: "plays for about 20 seconds and then stopping", plus a second station replaying its last five seconds. Root cause, confirmed by live capture: iHeart's `secure_hls_stream` answers 302 to a **per-listener** host carrying `rj-ttl=5` and a session cookie, and the media playlist behind it holds three segments at `EXT-X-TARGETDURATION:10` -- a thirty-second window refilled every ten seconds. A single failed playlist refresh or segment fetch therefore drains the buffer and ends the stream twenty to thirty seconds later, which is the reported symptom exactly; the replayed five seconds is the same fault caught a step earlier, where a silently re-established connection re-serves what it already sent. The code gap was total: `MpvRadioEngine` set **no ffmpeg reconnect options**, so one transient read error was terminal, and `_on_finished` treated EOF on a live station as the end of the stream. The one retry path that existed, `_attempt_engine_fallback`, is gated on `CONNECTING` and never fires mid-stream. Three parts. (1) `stream-lavf-o` now carries `reconnect=1,reconnect_streamed=1,reconnect_on_network_error=1,reconnect_delay_max=30` -- `reconnect_streamed` is the load-bearing one, since without it ffmpeg refuses to reconnect a non-seekable stream, which describes every live station -- and `_NETWORK_TIMEOUT_SECONDS` rose 15 -> 30, which was tight against a playlist that only advances every ten seconds. (2) `ui/radio/live_reconnect.py` (extracted, not grown inside the controller, which was at its GATE-11 ceiling) retries a dropped **live** station `MAX_ATTEMPTS = 3` times at 2 s / 5 s / 15 s, announcing each attempt with its number and the outcome either way; a **bounded** source is excluded via `is_seekable`, because a recording reaching its end has ended and reconnecting would replay it; a retry whose `_play_token` has moved on is dropped, so Stop or another station cancels it; and "Reconnected" is said only from `_on_loaded`, never from the scheduling side, so no success is claimed that was not observed. The one wx call it needs is `PlayerController._schedule_later`, injected, which keeps the module wx-free and lets tests drive the retry synchronously. (3) `_STREAM_KEYS` now prefers `secure_shoutcast_stream` over `secure_hls_stream`: one long HTTP body, no segment window, no per-refresh token, no per-listener session to lose. Parts 1 and 2 harden every station; part 3 removes the failure mode for iHeart specifically. **Also verified and recorded:** a separate report of "KNBR does not play in Quill" was **not a bug** -- the URL supplied was the station's homepage, whose player is built in JavaScript, and `link_finder.py` deliberately never runs JavaScript, so finding nothing there is correct behaviour. The playable feed resolves through Triton's provisioning API (`station=KNBRAM`).
- **TuneIn stream choice prefers progressive over HLS, host-scoped (3.0.0; upstream `core/radio/tunein.py`).** The same failure mode as `iheart._STREAM_KEYS`, reached through a different directory. Reported against **96.5 The Fan, Kansas City** -- the Chiefs flagship, TuneIn guide id `s28141`, absent from Radio Browser entirely and not addressable through the Triton provisioning endpoint under any call-letter mount tried, which is why the first pass could not identify it. `Tune.ashx` returns two addresses for it: an HLS manifest on `live.amperwave.net` and a progressive MP3 on `ais-sa40.cdnstream1.com`, and rank-first took the manifest. **The restriction is the design.** Those two hosts are different companies, and the MP3's own query string carries `aw_0_1st.stationId=s324671`, `class=music` and a music `genre_id` where the station is sports -- so it is very possibly not the same programme at all, and a blind progressive preference could hand a listener a different broadcaster. That is a materially worse failure than a dropout, which the engine's reconnect options and `ui/radio/live_reconnect` already cover. So `best_stream` demotes HLS **only when a progressive URL on the same host is available**, which is exactly the shape of the iHeart case (`.../zc177` beside `.../zc177/hls.m3u8`) and a strong signal of one stream in two deliveries. `_is_hls` matches the path only, because TuneIn's URLs carry heavy tracking query strings and matching those would demote ordinary MP3s. Probed 2026-08-14: both forms captured clean here (60.0 s, 59/59 unique one-second windows on the HLS form; 25.0 s clean on the MP3), confirming the fault is timing- and route-dependent rather than reproducible on demand.
- **A capture that recorded nothing is a failure, not a recording (3.0.0; upstream `core/radio/recording_outcome.py`, `core/radio/recording.py`, `ui/main_frame_radio.py`).** Reported alongside the dropout above (John, 2026-08-14, against 96.5 The Fan Kansas City): Record gave no confirmation of a start or a stop and left an empty recordings folder. Two defects met. ffmpeg writes the output container the instant it opens the file, **so file existence was never evidence that any audio arrived** -- and `_monitor` fired `on_state_changed(False, landed, ...)` for a job that produced zero bytes, which the frame announces as "Recording saved: <name>". `recording_outcome.py` now owns the whole "how did this capture end" verdict: `captured_nothing` (missing, or under `MIN_USEFUL_CAPTURE_BYTES` = 8 KiB -- deliberately generous, since deleting audio somebody wanted is far worse than keeping a very short file), `empty_capture_reason` (read from ffmpeg's own last stderr lines, most recent match first, falling back to an honest admission rather than a guess), `discard_empty_capture`, and the `FATAL_STDERR_RE` / `RECOVERY_STDERR_RE` classifiers that moved with them because they answer the same question. `RadioRecorder` gained `on_capture_failed(station, reason)` -- **separate from `on_state_changed` on purpose**, because the two say opposite things: one reports a file that exists, the other reports that there is none -- and the frame speaks it on `RADIO_STREAM_ERROR`, never the saved cue. A listener-stopped capture is exempt: stopping two seconds in is a choice, not a fault. GATE-11 was held by extraction throughout: `recording_outcome.py` is new, `probe_capture_extension` moved to `recording_commands.py` (beside the probe command it runs and the parser it feeds), and `ui/radio/recording_markers.py` took the resume-marker helpers out of `main_frame_radio.py`.
- **Every recording says how it ended, and every recording is findable (4.0.0; upstream `core/radio/recording_report.py`, `core/radio/recording.py`, `core/radio/recordings_index.py`, `ui/outcome_report.py`, `ui/main_frame_radio.py`).** Reported by Rick Lewis on QUILLVille (2026-10-18): a weekly 190-minute scheduled recording, stopped with Stop All near its end, left nothing he could find. Stopping early was never the fault -- every format is streamable and a user-stopped file is always kept -- but the app had said too little. Requirements now met: (1) one end-of-recording message per recording, never per part, giving station, start time, length and folder; (2) an early end (the station went away and did not come back) leads with how much was kept ("Saved 44 of 190 minutes") and ends with the reason, on the error cue, kept in Activity as *partial* with Open Folder; (3) Radio Recordings lists Raw stream files (`.aac`, `.opus`, `.mka`...) and any file left in the temporary recording folder; (4) Stop All reaches a recording waiting out a reconnect delay; (5) a reconnect that captures nothing keeps the earlier parts instead of reporting "saved nothing"; (6) a scheduled start that fails is kept in Activity. Wording was reviewed for speech and braille: the key fact first, the cause last as its own sentence, and the date-stamped file name left to Activity. Non-goals for this release, tracked as follow-ups: a pre-flight check before a scheduled recording (stream, disk space, sleep), and Record refusing to start a duplicate of a station that is waiting to reconnect.
- **A probe per service (3.0.0; `S:\radio-probes\`).** Quill Radio depends on eighteen services it does not control, and the historical way to learn one had moved was that something stopped working for somebody. Thirty-seven probes, each asserting something specific ("that station id came back with a playable address", not "the server answered"). Writing them found three real faults before release -- the Apple genre filter, the Radio Browser states endpoint, and a bulk endpoint whose answer changed with the fields requested -- two of which would have looked like "that feature just doesn't find anything".
- **YouTube metadata and playlists (2.2.0; upstream `core/radio/youtube.py`, `tools/network_egress_audit.py`).**
  - *The metadata was already being paid for.* `_default_resolver` called `extract_info` and kept four fields -- `stream_url`, `page_url`, `title`, `is_live` -- out of a response that also carried duration, the uploader's own chapter markers, subtitle and automatic-caption tracks, uploader, and description. All of it is now captured on the same request, so the cost is zero: no extra fetch, no extra latency. The parsing is split into pure functions (`stream_from_info`, `parse_chapters`, `pick_caption_track`, `playlist_entries_from_info`) so every field is testable against a fixture dict without touching YouTube; 22 tests do exactly that, and the pipeline was additionally verified end-to-end against a real 12-chapter video. Caption selection prefers a human-written track over an automatic one, accepts only *timed* formats (a plain-text dump carries no positions, making it useless for both seeking and the podcast chapter segmenter), and refuses a non-HTTPS URL. `duration_ms` is 0 for a live broadcast, which is not a failure but the honest answer: a broadcast has no timeline.
  - *Playlists, listed flat.* `resolve_youtube_playlist` uses `extract_flat="in_playlist"`, so a fifty-video playlist costs one request rather than fifty, and no entry's audio is resolved until that entry is played -- which then goes through the normal resolver with its re-resolve-on-every-play rule, because YouTube's stream addresses expire. A new reviewed egress site. A watch link carrying `&list=` is deliberately **not** treated as a playlist: the listener asked for that video, and silently expanding it into fifty stations would be a surprise, so only a genuine `/playlist` address expands.
  - *Deliberately not built: search and browse.* yt-dlp's `ytsearch:` works without a key and is against YouTube's Terms of Service; the sanctioned route is the Data API v3, which needs a key and carries a quota. Radio's other directories (RadioBrowser, SomaFM, Xiph) are open APIs built to be consumed this way -- YouTube is not, and the same rights posture that keeps the Live365 rewrite a pure string transform applies here. Decision 2026-08-12: no search branch; paste a link or a playlist. If it is revisited, it should be through the Data API with the listener's own client credentials, the shape Spotify already uses.
  - *A finished video is not a station -- delivered.* Seek, absolute position and speed (0.25-4x then; since 2026-12-15 the family's one scale, 0.25x up to the Fastest speed, `core/media/speed_scale.py`) live in `ui/audio/mpv_engine.py`; `MpvRadioEngine` stubbed all three because live radio has no timeline. The obstacle was ordering, not capability: `_select_engine()` runs before `_resolve_playback_url()`, while live-versus-finished is only known after the resolve. The answer was **not** the engine swap first sketched here -- rebuilding the play path to choose an engine later would have meant restructuring the most sensitive code in the radio stack for a capability the engine could simply be *told about*. `MpvRadioEngine.set_bounded()` instead receives the fact immediately after the load (`_declare_source_shape`), inside the existing one-play-token discipline, and gates `seek`/`length_ms`/`set_rate` on it; everything that is not a resolved, finished video is untouched. On top of that: the uploader's chapters, `Play Faster/Slower/Normal`, `Where Am I?`, and `Go to Position...` (Ctrl+Alt+J), which reuses the Media Player's accessible H/M/S dialog rather than a second prompt. **The last gap closed was the transport keys themselves:** Rewind/Forward 30 Seconds still ran the live-DVR cache seek for a finished video and announced a distance behind a live edge that does not exist -- a fabricated measurement. `_radio_seek_bounded` now picks the operation the source deserves, which is also what finally reaches `bounded_playback_ui.skip_back`/`skip_forward` (written for exactly this, previously with no caller). No scrub *slider* was added: this is a keyboard-and-speech surface, and Go to Position plus the skip keys are the accessible form of the same capability.
- **Song History and one volume for every station (2.2.0; upstream `core/radio/song_history.py`, `ui/radio/song_history_dialog.py`, `ui/radio/song_history_commands.py`, `ui/radio/volume_commands.py`, `core/radio/favorites.py`, `core/commands.py`).**
  - *Song history (Playback > Song History, Ctrl+Shift+H).* `core/radio/song_history.py` is a wx-free, strict-typed per-station log recorded at `_radio_apply_track_title` -- the single choke point every route to a title (ICY, the engine, the station's status endpoint) already funnels through, and where the "this is a new song" signal already exists, so the thirty-second poll gains a memory without gaining a timer. Four rules keep the log readable and are directly unit-tested: a repeat of the song already at the front folds into that entry with a `play_count` rather than appearing six times per track; each station is capped independently (`MAX_PER_STATION`) so one station left playing all day cannot evict another's afternoon; stations are capped separately, least-recently-active dropped first; and titles that are the station's own name, "Live", or an advert marker are rejected as noise. Recording is wrapped so it can never raise -- it runs immediately before the What's Playing announcement, and anything thrown would silence it -- and both the enabled flag and Safe Mode are read through `getattr`, so a host predating the preference degrades to logging rather than crashing the announcement path. The dialog offers Copy, Send to Clip Library (via the existing `ClipLibrary`/`Fragment` API), and **Background**: one provider-neutral `ProviderChatBackend` call off the UI thread whose answer is always prefixed with `BACKGROUND_DISCLAIMER`, because model-written text sits inches from the station's own metadata in the same window. Refused in Safe Mode, and the prompt explicitly instructs the model to admit when it does not know the song. Persistence is classified `cache` in the persistence audit: an observed log with no default whose meaning could silently change. Off switch: `RadioHistory.song_history_enabled`.
  - *One volume for every station (Audio > Use One Volume for All Stations, Ctrl+Alt+V).* `RadioHistory.use_global_volume` (default off, so behaviour is unchanged until switched on) makes `volume_percent` the single level `_radio_resolve_volume` returns for every station, deliberately outranking a favorite's own remembered level -- which is the entire point, since that level winning outright is what left twenty favorites with twenty places to turn the volume down. `_radio_track_history_and_volume` stops writing a per-station copy while it is on, or it would quietly rebuild the very levels the setting bypasses. Per-station levels are **kept, never erased**, so switching back off restores them exactly; `forget_station_volumes` is the deliberate, confirm-first way to be rid of them and uses the new `RadioFavoritesStore.clear_volume` rather than `set_volume(-1)` -- the latter clamps to 0-100 and would set every station to *silent* instead of clearing it. Both behaviours are pinned by tests.
  - *Toggle state in the Command Palette (#1383).* The palette lists `Command.title` verbatim and has no checkmark, so "Announce Track Titles On/Off" read identically whichever way the switch was set. New `CommandRegistry.set_title` retitles a command in place (keeping handler, keybinding and feature id), and the track-title and global-volume toggles now carry "(currently On)"/"(currently Off)" and retitle themselves as they flip. The global-volume menu checkmark is synced the same way, since the palette and a rebound chord reach the handler without wx updating the item.
- **Since 2.2.0 (upstream `core/radio/youtube.py`, `core/radio/live365.py`, `core/radio/playlist_export.py`, `core/radio/bad_station_report.py`, `core/radio/directory_registry.py`, `core/radio/local_clock.py`, `ui/radio/youtube_playback.py`, `ui/radio/youtube_ui.py`, `ui/radio/playlist_export_ui.py`, `ui/radio/output_device_ui.py`, `core/radio/history.py`, `ui/radio/now_playing_commands.py`, `platform/windows/braille_output.py`, `core/announce/*`).** Two new station *kinds*, a volume that persists, and the announcement surface finally reaching braille.
  - *YouTube as a station kind (#1268).* A YouTube page URL (watch, `youtu.be`, `music.youtube.com`, `/live/`, `/shorts/`, `/embed/`) is accepted by Add Custom Station and stored **as the page URL**, never as a resolved media URL, because YouTube signs its media URLs with a few-hour expiry. `resolve_youtube_stream` re-resolves on **every** play and every recording start, which is what makes a scheduled recording survive to a later day; a resolved URL is never persisted. yt-dlp is the resolver and is **never bundled** -- it installs on demand after a one-time consent + rights notice recorded in `RadioHistory.youtube_consented`, deliberately gated at *add* time rather than play time so an unattended scheduled recording is never the first network reach. Resolution runs off the UI thread ("Connecting" first, no freeze) and a late result is discarded if the listener has since stopped or switched. Refused in Safe Mode; the single egress hand-off is in `_default_resolver` and is inventoried in the network-egress audit. The resolver is injectable, so tests never touch the network.
  - *Live365 link normalization.* `live365.normalize_live365_url` rewrites a station page (`live365.com/station/<slug>-<id>`), a player page (`player.live365.com/<id>`), a plain-http stream with a player-hint fragment, or a bare `a#####` id to the canonical `https://streaming.live365.com/<id>`. A **pure string transform**: the id is already present in every such link, so there is no network call, no scraping, no use of Live365's auth-gated directory API, and therefore nothing new to gate in Safe Mode or add to the egress audit. A bare slug with no id is left untouched (resolving it would require the auth-gated API, which is a deliberate non-goal), and a non-Live365 URL passes through byte-for-byte.
  - *SecureNet Cirrus player resolution (upstream `core/radio/securenet.py`).* SecureNet hosts the player for a large number of US broadcasters at `…securenetsystems.net/v5/<CALLSIGN>`. Unlike Triton, the real stream **is** a literal string in the page — and the scan still discarded it: the mount is a bare Icecast path (`https://ice66.securenetsystems.net/ROM`) with no extension and no `/stream`-style hint, indistinguishable by *shape* from an ordinary page link. Reported 2026-08-07 (Radio Once More returned two useless candidates; Radio Once More 2 returned none). `securenet.page_is_securenet_player` matches by host, or by an `ice<N>` mount in the body so a broadcaster embedding the player on their own domain still resolves; `stream_urls_from_page` strips per-visit `playSessionID` query strings, collapses duplicates, and skips the shared `/media` interstitial mount; `callsign_from_page` prefers the mount's casing over the pasted link's. The ice-server number is not derivable from the callsign (ROM is on `ice66`, WARL on `ice25`), so it is read, never computed, and a page carrying no mount reports nothing rather than guessing an address that will not play. `link_finder` offers these ahead of shape-matched candidates. `recovery._is_resolved_player_mount` additionally counts a lone `ice<N>` mount as an unambiguous heal — matching the existing StreamTheWorld rule — so a station saved from a player page self-repairs instead of stalling on "3 possible streams"; the match is deliberately on the `ice<N>` host and not the domain, since the player front-ends (`radio.`, `streamdb<N>web.`) share it and a player page links to itself. Parse-only: no network call of its own, so no new egress entry, and it works in Safe Mode.
  - *Volume persistence and focus-independent volume keys (#1263).* `RadioHistory.volume_percent` (-1 = unset) persists the last level the listener set; a favorite's own remembered level still takes precedence. The save is disk-only, so it no longer reloads the favorites tree or re-announces the station. Ctrl+Up/Ctrl+Down move from a menu accelerator (which Win32 does not deliver reliably outside the tree) into the frame char hook, so they fire from any focus except inside a text control, where Ctrl+arrow keeps its editing meaning.
  - *What's Playing commands always terminate with a result (#1282).* `radio.copy_whats_playing` and `radio.whats_playing_details` treated a missing title as "nothing is playing" (the normal state for the first seconds of a stream, for a refused ICY tap, and for every station with track announcements off), swallowed the async fallback's failure path, and mis-read `AppShellFrame._copy_to_clipboard`'s `None` return as failure where `MainFrame` returns a bool. All three are fixed: with a station on, both commands fetch first, then act; a title-less stream still opens a window naming the station; a failed fetch is reported; the copy confirmation names what it copied.
  - *Braille as a first-class announcement channel (#1283).* Announcements are routed to the braille display at the same choke point as speech (`platform/windows/braille_output.py` over Prism `Backend.braille()` and accessible_output2's JAWS `BrailleString` / NVDA `nvdaController_brailleMessage`). Three invariants: braille never costs speech (any failure degrades to spoke-not-brailled, never silence); nothing is truncated (both readers pan, and clipping would drop the end of a track title); an identical message inside 2 s does not re-flash. A burst coalescer in `ui/announce_wiring.py` writes the first message of a quiet period instantly and settles anything within the following 150 ms to the newest, with errors exempt. Preferences > Accessibility > **Show announcements in braille**. Quill Radio also adopts the shared announcement service, gaining `app.repeat_last_announcement` and `app.announcement_self_test` (registered on `AppShellFrame`, so no companion app can ship without them) plus its own sound cues.
  - *Export Favorites to Playlist (#1249).* `playlist_export.export_m3u` -- the wx-free writer counterpart to `playlist_import.parse_m3u` -- serializes favorites to extended M3U using each favorite's `display_label`, skipping entries with no stream URL, and round-trips through `parse_m3u`. M3U is flat, so folder structure is not represented (matching import's discard). Station-menu wiring in `ui/radio/playlist_export_ui.py`.
  - *Output Device quick picker (#1253).* Audio > **Output Device... (Ctrl+Shift+D)** over the existing `mpv_radio_engine` device enumeration and the same `history.output_device` persistence Preferences uses, so the two paths cannot drift. Kept in `ui/radio/output_device_ui.py` so `apps/radio.py` stays within its size budget.
  - *Report Bad Station (#1218).* `bad_station_report.build_bad_station_report` turns a `RadioStation` into a `(summary, body)` pair for the existing Report a Bug flow (since 2026-09-26 an email to support; see N-9), offered from the station context menu in both `BrowseTreeDialog` and `StationBrowserDialog` and dispatched by `AppShellFrame.report_bad_station`. Motivated by directories hiding stations their own checker believes are dead (`hidebroken=true`), which leaves the listener the only party able to flag a station that plays for the directory and fails for them. The body carries station metadata only -- never identity or paths -- so it is safe to place on the clipboard or in a browser issue form. Pure and wx-free, so the wording is unit-tested.
  - *OS-live local clock for recording filenames (#1223).* `local_clock.local_now` reads Windows `GetLocalTime` instead of `datetime.now()`, whose local timezone the C runtime resolves once per process with no `tzset` on Windows to refresh it. A timezone change or DST rollover during a long-running session now shows up in new filenames without a restart; non-Windows and any failure fall back to `datetime.now()`.
  - *Quillin-contributed station directories.* `core/radio/directory_registry.py` is a process-wide registry of `radio.directory` providers populated by `QuillinAppHost` from enabled Quillin contributions and consulted by `directory_search.directory_provider_stations` during the Find Stations fan-out. A provider is a `(query) -> list[dict]` callable returning `{"name", "url", "source"}` rows from its own storage or a bundled list and makes **no network call of its own**, so the registry introduces no new egress site. Quillins are off in Safe Mode; third-party Quillins remain disabled.
  - *Scheduled-recordings list ordering (#1220).* The schedule list sorts by next occurrence rather than entry order, shows each entry's stream host in brackets to disambiguate near-identical rows, and moves focus to the added/saved entry while clearing the form, so the Add button no longer reads as "press me again to add another".
- **Distribution overhaul: the QuillVille Runtime, the native launcher, and light editions (2.2.0; `quill/native/launcher/*`, `quill/core/runtime_marker.py`, `quill/core/storage_mode.py`, `installer/shared-runtime.iss`, `installer/quill-radio.iss` (promoted 2026-07-24 from the validation-only `quill-radio-shared.iss`, since deleted), `scripts/build_native_launcher.py`, `standalone/radio/scripts/build_release.ps1`). The headline of how Quill Radio is delivered.**
  - *Shared runtime, install-once-per-user.* All four shipping QuillVille apps share one Python engine at `%LOCALAPPDATA%\QuillVille\Runtime\3.13\`, installed once and reference-counted at `%APPDATA%\Quill\runtime.state.json`; a second app starts instantly and the runtime is removed only when the last referencing app is uninstalled. See P-2.
  - *Native C launcher replaces the stamped `pythonw.exe`.* `QuillRadio.exe` is a tiny native process-spawn shim resolving the shared runtime (then a private embedded runtime, then legacy `pythonw.exe`) and `exec`-ing `-m quill.apps.radio`. Fixes the ACB-reported AV false positive by no longer producing the repackaged-Python shape; signtool-ready for when signing lands. See P-1.
  - *Two light editions (retired in 3.0.0; the release ships two downloads only).* A ~3 MB **Companion** zip (app + docs on the shared runtime, first-launch runtime fetch) and a thin **"Lite" installer** joined the full portable zip and the full shared-runtime installer. Both were retired before the 3.0.0 release; see P-3.
  - *Accessible runtime download (A-10).* The runtime fetch shows an NVDA/JAWS/Narrator-readable progress bar announcing percent, whether an installer or the app's own first launch triggers it. See P-4.
- **2.2.0 (upstream `quill/core/radio/backup.py`, `ui/radio/backup_ui.py`, `apps/radio.py`, `ui/main_frame_radio.py`, `core/radio/radio_browser.py`, `core/radio/wxindex.py`, `core/radio/favorites.py`, `ui/window_manager.py`, `ui/window_menu.py`, `ui/dialog_contract.py`, `ui/app_shell.py`, `ui/tray_hotkey.py`). Everything since 2.1.2; 2.2.0 was never shipped as a separate build.**
  - *Modeless multi-window model (menu-bar-loss root fix).* The heavy surfaces -- Browse Stations (`BrowseTreeDialog`), Search Stations (`StationBrowserDialog`), Manage Favorites (`FavoritesManagerDialog`), Schedule Recording (`ScheduleRecordingDialog`), and the Weather Center (`WeatherCenterDialog`) -- convert from `wx.Dialog` to modeless `wx.Frame`s, each carrying the shared menu bar, fixing the reported "menu bar disappears" defect (a `wx.Dialog` cannot host a menu bar) and removing the modal lock-out of the main window. A pure `WindowRegistry` (`ui/window_manager.py`) holds open order + numbering + cyclic next/previous (unit-tested, wx-free); the wx `WindowManager` (`ui/window_menu.py`) installs a dynamic **&Window** menu (numbered 1-9 in open order), the Ctrl+Tab / Ctrl+Shift+Tab / Ctrl+1..9 accelerators, and register-on-show / unregister-and-activate-previous on close, with "Entered ..."/"Exited ..." cues and primary-control focus via `dialog_contract.show_modeless_surface`. Each surface takes an optional `windows=` param: present (standalone Quill Radio) -> modeless frame; absent (embedded QUILL) -> the classic modal dialog, so one class serves both hosts. Design record: `docs/design/2026-07-20-radio-window-model.md`.
  - *Backup / restore (import & export).* `core/radio/backup.py` bundles the state files (favorites, history/settings, wake timer, recording schedule) and, on request, the recorded audio into a single SHA-manifested `.qrbackup` zip; `restore_backup` validates it, accepts only the known state filenames, is zip-slip-guarded, and reloads the running app. Station-menu UI in `ui/radio/backup_ui.py` (worker-threaded, native file dialogs). Directly serves R-3 device migration.
  - *Now Playing window on Ctrl+T (#1134 wiring).* Ctrl+T ("What's Playing?") now opens the reviewable `NowPlayingDialog` (arrow/copy the title+artist) instead of only speaking it; the window existed but had no menu item or key. Fetch-and-speak fallback when no title is cached.
  - *Per-favorite Station Details.* Favorites context menu -> Station Details... shows `RadioStation.details_text` in the same reviewable window the search results use.
  - *Radio Browser clarity + genre browse (#1194).* The Search source facet reads "Radio Browser" (two words) and the derived label is spelled the human way everywhere; a first-class "Radio Browser (by Genre)" node joins the Browse tree via `radio_browser.fetch_genres/genre_display/fetch_genre_stations` over the existing tag/search API.
  - *View menu.* A new top-level **View** menu (`apps/radio.py`) with two persisted visibility toggles. *Show Station Details* (`RadioHistory.show_station_details`, default on) shows/hides the read-only details pane in Browse and Search Stations, threaded to `BrowseTreeDialog`/`StationBrowserDialog` via a `show_details` param that `root.Hide`s the control (and its label) so a hidden pane is never a focus stop. *Show Status Bar* (`RadioHistory.show_status_bar`, default on) shows/hides the main-window status bar.
  - *Focusable status bar (A-6).* A self-contained `ui/radio/status_bar.py` (`RadioStatusBar`) builds an arrow-navigable status strip along the bottom of the main window -- cells for Now Playing, Volume (Volume Boost indicator), Recording, Sleep timer, Favorites count, and time. F6 enters it (a second F6 / Escape returns focus to the favorites tree), Left/Right/Home/End navigate, Enter/Space activates (reusing the existing `radio_*` actions and `_build_radio_status_bar_menu`), and each cell has a context menu. The bar refreshes on every `_refresh_statusbar`; `apps/radio.py` only wires it (build, View toggle, F6 char-hook branch), so the same bar can serve embedded QUILL radio later.
  - *More View items.* A Sort Favorites submenu (radio items over `RadioHistory.favorites_sort`), Expand All / Collapse All Folders on the favorites tree, and a Text Size submenu (Normal/Large/Larger) driving `RadioHistory.ui_font_scale` (clamped [1.0, 2.0]) applied to the tree, buttons, now-playing line, and status bar via `_apply_text_size` / `RadioStatusBar.set_font` (A-8).
  - *Favorites Manager Move buttons work from a sorted view.* Move Up/Down/Above/Below in `FavoritesManagerDialog` were disabled unless the folder was already manual; they now switch to manual on the first move (`_switch_to_manual_if_needed`, which flips the sort only) and move within the preserved stored order, mirroring the main list's Alt+Shift+Up/Down. The stored list is NOT baked to the sorted view -- doing so silently destroyed a hand-arranged order (#1186); the reload reveals the preserved order. The host persists the switch via `_radio_switch_favorites_to_manual` (new `on_switch_to_manual` callback).
  - *Keep-awake while playing/recording (A-9).* `platform/keep_awake.set_keep_awake` (Windows `SetThreadExecutionState`, `ES_CONTINUOUS | ES_SYSTEM_REQUIRED`; no-op elsewhere) holds off system standby while a station plays or a recording runs, released when neither is active. `_update_sleep_inhibitor` reads live playback + recorder state and `RadioHistory.prevent_sleep` (default on; Preferences checkbox) on every state change. Display sleep is deliberately not inhibited.
  - *Global show/hide-to-tray hotkey.* A system-wide hotkey toggles the main window between shown and hidden-to-tray from any application, even when Quill Radio does not have focus, over the same Windows `RegisterHotKey` path the hardware media keys already use. `app_shell._register_tray_hotkey` claims the chord on show and `app_shell.toggle_window_to_tray` hides the window (announcing "hidden to the tray", playback/recording left running) or restores-and-focuses it (announcing "shown"); the wx-free chord parser is shared in `ui/tray_hotkey.py`, and `apps/radio.py` supplies Quill Radio's chord. Registration is best-effort: a chord another app already owns is left to that app and skipped silently (no error, no crash), so the tray icon and the "Alt+F4 minimizes to the system tray" preference remain the reliable show/hide fallbacks. Each family app registers a distinct chord so they never collide -- Quill Radio **Ctrl+Alt+Shift+R**, QUILL Ctrl+Alt+Shift+Q, Quill Weather Ctrl+Alt+Shift+W. Windows-only (no-op elsewhere).
  - *No family-launcher menu (2026-12-01).* Quill Radio carried a top-level **QuillVille** menu (Alt+Q) and tray rows that opened the other family apps; Jeff removed both across the family on 2026-12-01, with the Ctrl+Alt+Shift+F7 to F11 launcher keys and the `quillville.open_<app>` commands. Each app is opened on its own, from the Start menu or its shortcut. What stays is the hand-off that does a job: Edit > Dictate Here runs QUILL Transcribe (`core/app_launcher.py` still launches a sibling's own exe in a frozen build or `python -m quill.apps.<app>` from source; every app is single-instance, so launching one already running brings it forward). Quill Radio no longer has a Weather menu; Quill Weather is opened on its own.
  - *Customize Features (`core/app_features.py`, `ui/app_features_dialog.py`).* **View > Customize Features...** lists the app's switchable areas -- Quill Radio's **Recording** menu (the Weather area left with the weather suite on 2026-08-17) -- each with a description; unchecking one omits the whole menu and every command beneath it on the next launch (`_app_area_enabled` guards the menu-bar build). Shared model and dialog reused by Quill Weather, defaulting every area on so a newly-added area is enabled until turned off. The tray menu also gains Play/Pause and Stop (its sibling-app launchers were removed on 2026-12-01).
  - *Start Quill Radio with Windows (`platform/windows/radio_startup.py`).* A Station-menu check item adding/removing a per-user autostart entry -- the same no-elevation mechanism QUILL uses. Pairs with Resume Last Station on Launch for a sign-in appliance. The same setting is also exposed as a checkbox in Preferences; the two controls stay synchronized.
  - *Weather Guardian and the weather suite in Quill Radio (`core/weather/monitor.py`, `core/weather/astronomy.py`, `platform/alert_sound.py`, `ui/main_frame_weather.py`).* Background NWS alert monitoring (Ctrl+Shift+M) speaking each newly-issued alert, with forced interrupting speech at Urgent and above, tray toasts, tray-resident operation, auto-resume on launch, a severe-weather poll mode down to the NWS 30-second courtesy floor, and Pause/Resume distinct from Stop; a configurable alert sounder (off / custom `.wav` / 1-10 repeats, with a Play preview) and a **Test Alert** that exercises the whole path without touching the network or the monitor's real state; plus an hourly forecast pane, a locally-computed moon almanac (phase, illumination, moonrise/moonset -- no extra network call), and the location's own local time leading Weather Now and Quick Weather. The full design of record now lives in the Quill Weather PRD (§9).
  - *Destructive confirmations default to No.* Remove Favorite, Delete Folder, Remove Recording, Remove All Favorites, and Reset Sound Enhancements move to `wx.YES_NO | wx.NO_DEFAULT`, so Enter is always the safe answer. `quill/tools/dialog_button_contract.py` fails the build on a new destructive Yes-default.
  - *Fixes.* A global key hook could fire before (or after) the surfaces it inspected existed, raising `AttributeError` most visibly while starting Quill Radio, which has no editor; all three surface checks are `getattr`-guarded with a regression test (#1203). Alt+Shift+Up/Down reorder from a sorted view switches to manual and preserves the stored order (it does NOT bake the visible order over it -- baking silently destroyed a hand-arranged list, #1186; the reload reveals the preserved order and the move happens within it); explicit Exit (menu/tray) quits for real instead of bouncing to the tray under minimize-on-close (#1193); keyboard focus lands inside the window after show so Alt reaches the menu bar on launch (#1193); NOAA state folders count from the same directory tier the leaves come from, so "(N items)" always matches what expanding shows (`wxindex.states_with_playable_feeds`). A later feedback round also fixed: the transport button dropped its colliding Alt+S/Alt+P mnemonic so Ctrl+P is the reliable Stop/Play key (#1208); New Folder Ctrl+Shift+E handled in the app char hook so it fires from the favorites tree (#1211); Add to Favorites for TuneIn resolves the stream on demand (#1210); adding a custom station refreshes the favorites tree immediately (#1205); a **Remove All** favorites action with confirmation + rolling-backup recovery (`RadioFavoritesStore.clear`, `remove_all_favorites`, #1201); the Browse directory cache is bypassed when the bundled snapshot is newer so an in-place update surfaces new listings (`wxindex._directory_stations`, #1207); and the mpv engine is hard-terminated on exit so audio never outlives the app (`MpvRadioEngine.terminate`, #1195). Two more feature requests: Schedule Recording takes duration as hours (0-24) + minutes (0-59) instead of a single minutes box, computed to the unchanged `duration_minutes` total with a `< 1` guard in `build_schedule_entry` (#1213); and a `wx.Slider` **Volume** control sits in the main-window Tab order (arrow-adjustable), wired to `RadioPlayerController.set_volume` and kept in step with Ctrl+Up/Down and per-station memory via `_sync_volume_slider` in `_refresh_statusbar` (#1214).
- **2.1.1 (upstream `quill/core/radio/wxindex*.py`, `core/radio/reading_services.py`, `core/radio/directory_search.py`, `ui/radio/browse_tree_dialog.py`, `ui/main_frame_weather.py`, `apps/radio.py`).**
  - *NOAA Weather Radio via WeatherIndex.* The Browse "Weather / NOAA" source drops the fuzzy RadioBrowser name search (`radio_browser.noaa_weather_stations`, removed) for the authoritative **WeatherIndex** directory (api.wxindex.org): a lazy State -> Station tree (call sign, frequency, place), SAME-code / callsign / "County, ST" routing in unified search (`directory_search.wxindex_search_stations`), and (until Radio's Weather menu was retired) Weather menu > **Listen to your Local NOAA Weather Radio**, resolved from the saved Weather location's county and coordinates (`wxindex.local_stations`: county/SAME match first, nearest covering transmitter fallback). A three-tier resolver -- live API (Safe-Mode-blocked, in the network-egress audit) -> app-data cache (`<app_data>/radio/wxindex-cache/`) -> bundled snapshot `quill/data/noaa_directory.json` (1,035 transmitters across every state and territory; regenerated by `scripts/snapshot_wxindex.py`) -- keeps every capability working offline and outliving the API. Weather menu > **Update NOAA Weather Radio Directory** (retired from Radio with that menu) force-pulls the directory into the cache tier on demand; the bundled snapshot is the permanent floor and is never overwritten. Stations adapt to `RadioStation` (`wxindex.to_radio_station`), so Favorites, recording, and scheduling work unchanged. Partially delivers the §18 NWR stream capability (directory + streams; alert interruption and generated audio remain future work). Detailed in §18.5.
  - *Radio Reading Services.* A new "Radio Reading Services" Browse category and unified-search blend (`directory_search.reading_services_search_stations`) for the audio information services that read print aloud for blind and print-disabled listeners. 20 vetted services ship as a bundled snapshot (`quill/data/reading_services.json`); Station > **Update Radio Reading Services** refreshes live from RadioBrowser through a cache -> live -> snapshot resolver mirroring wxindex (Safe-Mode-guarded). Detailed in §18.6-18.7.
  - *iHeart in Browse.* iHeart, previously search-only (upstream §8, 2.0.0), gains a Browse Stations branch: genre folders, each an A-Z sub-directory, all lazy (`ui/radio/browse_tree_dialog.py`). The XML sitemap the search path uses carries no genre, so browse reads iHeart's free, keyless JSON content API (`us.api.iheart.com`: `/content/genre`, `/content/liveStations?genreId=`), where each row embeds its own stream -- one GET per genre, no per-station page fetch. New core: `iheart.parse_genres`/`parse_genre_stations`/`fetch_genres`/`fetch_genre_stations`, routed through the existing reviewed `iheart._fetch` egress site (rationale expanded to cover the content API). Safe-Mode-guarded.
  - *Unified-search Source filter de-dup fix.* A station carried by more than one directory (e.g. a SomaFM channel RadioBrowser also lists) was de-duplicated to a single result, so the Source facet could hide it under the wrong directory. `directory_search.merge_and_rank` now records every absorbed duplicate's source on a transient, identity-neutral `RadioStation.alt_sources`, and the facet matches the full set via `directory_search.station_source_labels`; the result row still badges the winning source.
- **2.0.2 (upstream `quill/core/radio/*`, `quill/apps/radio.py`, `quill/ui/radio/*`).**
  - *Channel mode Left/Right one-ear fix.* 2.0.1's `pan=stereo|c0=c0|c1=c0` duplicated a single source channel to both outputs; corrected to send the whole stereo field to one output and silence the other (`pan=stereo|c0=0.5*c0+0.5*c1|c1=0*c0`, and the mirror for right) in `core/audio_enhance.py`.
  - *Favorites sort order.* `RadioHistory.favorites_sort` (az/za/manual, default az) + per-folder `folder_sort_orders`; non-mutating `RadioFavoritesStore.favorites_in_display_order` / `folders_in_display_order` so the manual order survives. Applied to the main tree, the Favorites Manager (Move buttons disabled for sorted folders), and the Station-menu submenu; re-sorts on add. Preferences choice for the default; a folder context-menu override.
  - *M3U/M3U8 station import.* Pure `core/radio/playlist_import.parse_m3u` + `split_new_and_duplicates`; Station > Import Stations from Playlist... with folder targeting/creation at any depth and a skip-vs-import-all duplicate prompt.
- **2.0.1 fast-follow (upstream `quill/core/radio/*`, `quill/ui/radio/*`).** From the first round of live feedback:
  - *Recording reconnect classification narrowed.* `_FATAL_STDERR_RE` (`core/radio/recording.py`) now matches only genuinely-terminal outcomes (disk full; HTTP 404/410/451); a transient 403 (rotating CDN token), 408/409, 5xx, or bare EOF reconnects within the attempt budget. The stderr tail is cleared on a reconnect/progress signal (`_RECOVERY_STDERR_RE`) so an error ffmpeg recovered from can't poison a later drop's verdict -- fixing "recording stops after ~1 minute" reports.
  - *Recording-started announcement.* Record Now / Record Station announce "Recording started: <station>" (`main_frame_radio.radio_record_toggle` / `open_record_station_dialog`).
  - *What's Playing review/copy (#1134).* New `radio.whats_playing_details` (a read-only, selectable, char-reviewable `NowPlayingDialog` with Copy) and `radio.copy_whats_playing` (`_copy_to_clipboard`); no new setting.
  - *Channel mode.* `RadioHistory.channel_mode` and `FavoriteStation.channel_mode` (stereo/mono/left/right) replace the `mono_enabled` bool (migrated on load). `audio_enhance` gains left/right pan filters (`pan=stereo|c0=c0|c1=c0` / `...|c0=c1|c1=c1`); the Sound Enhancements dialog's mono checkbox becomes a Channel-mode RadioBox. Global default AND per-station override (resolved with the EQ via `_radio_resolve_enhancement`); night mode stays global.
  - *Recording-playback volume.* A `Ctrl+Up/Down` char-hook on the (modal) Recordings dialog drives the shared controller's volume, so a played-back recording is adjustable like a live stream.
- **A play queue for the Recordings list (2.2.0; upstream `core/radio/play_queue.py`, `ui/radio/recordings_queue.py`).** `winamp_keys.py` deliberately left `R` (repeat), `S` (shuffle) and `Ctrl+V` (stop after current) unbound (they were bound the other way round until 2026-12-23, when they were swapped to Winamp's own keys), because all three describe a play queue the recordings list did not have and a key that only appears to work is worse than one that is not offered. `PlayQueue` is that queue: wx-free, strict-typed, and normative on three points. **Shuffle is a fixed permutation, regenerated only when the set of rows changes** -- "random next" would replay items before others had played at all and, decisively for this audience, would leave `Z` unable to return to what was just heard; the list also refreshes on a two-second timer, so `set_rows_if_changed` compares as a *set* to stop the order being reshuffled underneath the listener. **Repeat-one applies to a natural end, not to Next**, or Next reads as broken. **Stop-after-current outranks repeat, clears itself when it fires, and is not persisted** -- a one-shot surviving a restart would halt playback for a reason nobody could remember requesting. Shuffle and repeat persist on `RadioHistory` (`recordings_shuffle`, `recordings_repeat`, normalized on load so a mode from a later build cannot strand the queue). Auto-advance is driven from the dialog's existing refresh timer rather than the controller's single `on_state_changed`, which belongs to the app frame and which a modal dialog would have to hand back on every exit path, including the exceptional ones.
- **Recordings reliability overhaul (2.0.0, upstream `quill/core/radio/*`; R1-R4).** The headline of 2.0.0: a reported round of recording bugs closed and the one missing piece added -- a recording that survives a restart. Resume across restart with an ask-on-launch dialog and a 10-minute grace window; window-based scheduling with launch catch-up; a flicker-free, place-keeping Recordings list with honest counts and a live elapsed time; and pipeline hardening against dropped connections, dead streams, and a crashed host. Detailed as delivered scope in §3 (Recording). Everything lands in the shared `quill` package; nothing is vendored into the wrapper.
- **iHeart and TuneIn directories + Unified Find Stations (2.0.0, upstream `core/radio/iheart.py`, `core/radio/tunein.py`, `core/radio/directory_search.py`; #1116, #1117, #1132).** Two of the largest internet-radio directories added as keyless, account-free station sources blended into Browse Stations, with a Source facet, genre/country dropdown filters, "via <source>" result labels, a Refresh button for the cached iHeart index, and iHeart/TuneIn page resolution in Find Streams. Detailed as delivered scope in §3 (Listening). Reverses the earlier TuneIn non-goal (upstream QUILL PRD §5.84f), approved 2026-07-17.
- **Schedule management (2.0.0, upstream `ui/radio/schedule_recording_dialog.py`, #1106).** Edit, Duplicate, and Enable/disable for schedule entries; 12-or-24-hour time entry; per-entry time zones with zone-labeled list times. Detailed in §3 (Recording).
- **What's Playing server status-endpoint fallback (2.0.0, upstream `core/radio/station_status.py`, #1111, #1112).** A same-host last resort reading the stream server's own Icecast/SHOUTcast now-playing status page when ICY and the engine title channel are both empty. Detailed in §3 (Listening).
- **Diagnostics (2.0.0, upstream `core/radio/radio_logging.py`; #1130, #1124, #1122).** A live Verbose logging (debug-mode) checkbox and a settable Log folder in Preferences, with recording stderr captured to the log. Detailed in §3 (Shell).
- **The mpv playback engine (1.1.0, upstream `quill/ui/radio/mpv_radio_engine.py` + `player_controller.py`, #1076).** A second, preferred audio backend: libmpv, live-stream-aware (readiness from `core-idle`, not the duration a live stream never reports), bundled at `{app}\tools\mpv`. `RadioHistory.playback_engine` = auto (mpv when present) / wx ("Windows Media (classic)", the byte-for-byte pre-1.1 escape hatch) / mpv; one silent cross-engine rescue per play attempt in either direction. Combined stream-format coverage is effectively complete: MP3, AAC and HE-AAC (AAC+), Ogg Vorbis, Opus, FLAC streams, and HLS (m3u8) -- Ogg Vorbis/Opus/HLS were undecodable by WMP. The engine delivers: **Radio output device** (Preferences; `RadioHistory.output_device`; the screen reader is never moved; unplugged devices remembered, spoken fallback when unusable. Since the 3.2.0 build 3 rebuild the app's own sounds follow it by default -- `RadioHistory.app_sound_device`, "App sounds play on": same as the radio / system default / any card, routed by GUID through waveOut in `quill/platform/sound_routing.py`, falling back to the default device rather than going silent); **live DVR** (a seekable demuxer cache, ~45 minutes in memory until 2026-10-15 and on disk for a chosen length since -- section 25.1: pause/resume live radio, Rewind/Forward by tap count (section 25.2), Back to Live, each announcing how far behind live); **Volume Boost** (up to 150% for quiet stations; the 0-100 scale, per-station volumes, and mute untouched); **engine-native What's Playing fallback** (mpv `media-title` when the ICY side-tap gets nothing or the stream is HLS); and **"Buffering..." announcements** on mid-stream stalls.
- **OptiLab broadcast polish (2.0.2, upstream `core/audio_enhance.py`, `ui/sound_enhance_dialog.py`).** One-touch broadcast-processing modes in Sound Enhancements, adapted from OptiLab Core by Lanes Audio / dgl1984 (github.com/dgl1984/optilab; Apache-2.0 with the Commons Clause from upstream v1.3.0). **Correction (2026-08-13):** this entry originally justified the adaptation by calling OptiLab "a GUI-only plugin with no library API and a Windows-64-only binary". All three claims were false -- upstream's native/API.md documents `optilab-core`, a framework-independent C++17 static library shipped since v1.2.0, and only the CLAP and Winamp *wrapper* targets are platform-gated. The adaptation below is still what ships for the built-in chain, and it is a reasonable design (it needs no native component and previews live), but it was never the only option available. See the exact-processing entry that follows. The modes reproduce the *shape* of its three chains -- Podcast Leveler (HPF -> speechnorm -> acompressor -> 65 Hz tame -> alimiter), Stream Polish (dynaudnorm -> acompressor -> presence -> alimiter), Smooth Limiter (acompressor -> alimiter) -- as ffmpeg filter chains appended last in `build_filter_graph` (their lookahead limiter guards the output), so they ride the same three delivery paths (mpv-native live, relay, recordings) and work cross-platform. Controls map OptiLab's onto ffmpeg: Mode picks the chain, Input is a front-end `volume` trim (0 dB default, per product choice), Auto-Adapt (0-100%) leans the leveling/density more assertive. A bypass checkbox (`optilab_enabled`) keeps the chosen mode remembered while off. Stored on `RadioHistory` and, as of 2.0.2, also per-station on `FavoriteStation`, carried by `RadioPlayerController.set_sound_options`/`preview_enhancements` and resolved per stream by `ResolvedEnhancement`. A faithful adaptation, not a bit-for-bit port; credited in release notes, the About box, and the third-party notices.
- **Exact OptiLab processing (2026-08-13; `quill/native/optilab/`, `quill/core/audio/exact_optilab.py`, `quill/core/optilab_adapter.py`, `scripts/build_native_optilab.py`).** The three broadcast-polish modes above are a faithful *adaptation* of **OptiLab Core by Lanes Audio / dgl1984**, rebuilt as ffmpeg filter chains. The engine itself is now vendored unmodified at v1.4.0 under `quill/native/optilab/upstream/` (with its LICENSE and NOTICE) and linked into an adapter QUILL owns -- upstream is explicit that its C++ API is "not a stable C ABI" and that consumers should "wrap this C++ class in a small adapter owned by your project", so QUILL does, and that adapter contains no DSP. It is a **process**, not a Python extension, for the same reason ffmpeg is: the offline audio paths already drive an external program through `safe_subprocess` with an argv list and never a shell. **One setting, three states** (`RadioHistory.optilab_exact` / `optilab_exact_live`, per-station overridable, both off by default): off, saved files, or saved files and live. **Saved files** (`RadioRecorder` post-pass and `core/audio/convert.py`) are the recommended state -- a finished recording is processed *after* it finishes and after any dropped-and-resumed parts are joined, writing a temp file that replaces the original only on success, so no failure mode can cost somebody a recording; a raw capture is never post-processed, because re-encoding it is precisely what raw capture exists to avoid. **Live** routes the stream through `EnhanceRelay`'s three-process form (decode | engine | encode | loopback URL) on *both* engines, mpv included, and clears mpv's native filter graph so the audio is never processed twice. It is opt-in because it costs what the mpv-native path exists to provide: a slower start, an MP3 re-encode generation, more CPU, and a reconnect on every settings change (the engine is prepared with a mode and a sample rate at start-up and cannot be re-parameterised mid-stream). The rejected alternatives are recorded in `quill/native/optilab/README.md`: a custom libavfilter, an in-process extension over an ABI upstream does not offer, and an mpv CLAP host (mpv has none). Whichever state is chosen, the OptiLab *filters* leave the graph whenever the real engine will run. Honest differences, stated rather than implied: the chain has none of upstream's gated AGC, six-band density, adaptive bass and top control, stereo processing or hybrid final stage; its Podcast and Limiter ceilings are -1.5 and -2.0 dBFS where upstream delivers to -0.1; its Input default is 0 dB where upstream's `inputDriveDb` is 3.5; and the limiter feedback loop (easing the lift while final limiting runs heavy) cannot be expressed in a feed-forward graph at all -- which is the one difference that can be claimed with confidence. Entirely optional: with no adapter built `available()` is False, every surface says why in words, and every caller stays on the chain. Licence **Apache-2.0 with the Commons Clause v1.0**; upstream's NOTICE separately grants royalty-free commercial use of OptiLab Core as a tool for processing or broadcasting audio, and both LICENSE and NOTICE ship beside the executable in the installer and the portable bundle.
- **Live Sound Enhancements preview + fully per-station (2.0.2, upstream `ui/sound_enhance_dialog.py`, `ui/radio/player_controller.py`).** Every control in the Sound Enhancements dialog previews live on the playing stream via an `on_live_change` callback (debounced ~180 ms) into `RadioPlayerController.preview_enhancements` (one apply for the whole set, so a wx drag reconnects once, not per field; mpv applies natively). OK keeps; Cancel/Escape reverts to the snapshot captured on open (the Reset button's own restore is exempted). And all listener-level settings -- previously EQ/compressor/channel per-station but night mode + OptiLab global-only -- are now per-station as well as global: `FavoriteStation` gained `night_mode_enabled`/`optilab_*`, `set_enhancement` and the `ResolvedEnhancement` NamedTuple carry the full set, `play_station` applies all of it per stream, and `open_sound_enhancements` saves the whole dialog to the favorite override (when a favorite plays) or the shared `RadioHistory` default (otherwise). Reset to Default and Reset All Stations both restore the shared default including night mode and OptiLab.
- **Sound Enhancements** (Playback > Sound Enhancements...): a three-band equalizer (Bass/Mid/Treble sliders, -12 to +12 dB) and a compressor, applied live via an ffmpeg filter graph relayed to the playback engine over a loopback-only local HTTP server -- or, on the mpv engine (1.1.0), natively inside the player with no relay and with changes heard live, no reconnect. Off by default. 1.1.0 adds two listener-level (deliberately global, not per-station) options riding the same shared graph everywhere including recordings: **mono downmix** (single-sided hearing / one earbud -- hard-panned content never disappears) and **night mode** (real-time loudness normalization lifting quiet passages), plus the Small Speakers and Late Night quick presets. A "Quick preset" shortcut sets all three sliders at once. Remembered per favorite station (a whole-record override on `FavoriteStation`, mirroring QUILL Cast's per-podcast override) as well as a shared default in `RadioHistory`; `RadioPlayerController` resolves which applies via an injected callback at the top of every `play_station`. Recording Settings' "Apply Sound Enhancements to recordings" (off by default) optionally records the filtered audio too.
- **SomaFM**, a second free, keyless station directory, blended into Browse Stations search alongside RadioBrowser.
- **Exit/Minimize to Tray confirmation**: closing the window asks Exit, Minimize to Tray, or Cancel (with a one-time "Don't ask me again"), instead of always exiting immediately and silently stopping an in-progress recording. Adjustable in Preferences.
- **Quieter dialogs and a real "up to date" answer**: dialog-transition announcements are now off by default (Preferences), and a manual Check for Updates that finds nothing newer shows a dialog instead of only announcing it.
- **In-app documentation**: Help > User Guide / Release Notes / Product Requirements open the bundled docs in your browser.
- **The browse tree's rows grew up (2026-08-17; `core/radio/youtube_saved.py`, `core/radio/row_actions.py`, `ui/radio/browse_tree_menu.py`, `ui/radio/browse_actions.py`, `quill/ui/search_reset.py`).** Five related requirements, all landed together after a QA pass:
  - *The YouTube branch takes any link shape.* Saved playlists and single videos join followed channels (`youtube_saved.SavedStore`, its own small JSON store with a persistence-audit entry; node kinds `ytplaylist`/`ytvideo` exist so the rows can offer **Remove from YouTube**). One action row per shape in the branch, and **Station > Add YouTube Link... (Ctrl+Alt+N)** classifying by `classify_link` -- precedence is deliberate: an explicit `/playlist` link is a playlist, anything playable (watch, `youtu.be`, shorts, `/live`) is a video, a bare channel page is a channel, so `@name` follows the channel while `@name/live` saves the broadcast.
  - *Transcripts without playback.* A feed episode's transcript address rides in its node id (`podepisode:<url>\t<type>`), so **View Transcript...** costs one fetch; a YouTube row costs the resolve playing would have made (`ensure_and_resolve` for the caption track). Both open the shared reader with no follow and no jump-to-line -- nothing is playing, and seeking a live player to a different recording's line would be worse than not offering it.
  - *Hide in place.* `FolderState.root_source` marks top-level rows; **Hide This Source** / **Reset Sources to Default** edit the same `browse_sources_enabled` field Choose Browse Sources persists, through the dialog's `on_visible_sources_changed` callback, so the two surfaces cannot disagree.
  - *Badges that read from the shared library.* "Subscriptions (N)" and per-show "(n unheard)" come from the podcast library's own episode state -- the same counts Quill Cast shows.
  - *An emptied search field empties its results* (`search_reset.bind_empty_query_reset`, family-wide). The station browser guards on the country facet: name and tag empty with a country chosen is still a live query. Any new search surface with a separate results list binds the same helper.

- **Three things the windows decided for themselves (2026-08-23; `ui/dialog_contract.py`, `core/radio/startup_window.py`, `apps/radio_startup_window.py`, `ui/window_menu.py`).**
  - *Half a preference.* `show_modeless_surface` consults `announce_dialog_transitions` before the entry cue and leaves the exit cue to each frame's own `EVT_CLOSE`; all nine radio surfaces then said "Exited ..." unconditionally, so switching the cues off silenced half of them. `dialog_contract.announce_surface_exit` now owns it, and a test scans `quill/ui/radio/*.py` for a handler that says it directly -- the failure mode is a *tenth* window reinventing the unconditional cue.
  - *A checkbox that could only answer for one window.* "Open Browse Stations at startup" predates the window model; with six windows there is one question ("which one, if any") and a checkbox cannot ask it. `startup_window` is the pure choice (ids, labels, index round-trip, and `migrate_from_checkbox`, so a checked box still means Browse), `radio_startup_window.open_startup_window` is the app half, and everything not chosen stays closed. None remains the default. The opener table is checked against real app methods by a test, so a renamed command cannot leave a dead row in Preferences.
  - *Focus set a moment too early.* wxMSW hands a newly raised frame the focus **after** `Raise` returns, so `WindowManager.activate`'s inline `SetFocus` was overwritten and Ctrl+Tab landed on a bare frame -- which reads as silence. The same landing is repeated through `wx.CallAfter`; `_focus_into` is idempotent and gives up on a window destroyed in between.

- **The Podcast Index, with the application's own credential (2026-08-23; `core/podcasts/podcast_index.py`, `core/podcasts/podcast_index_catalog.py`, `core/radio/browse_podcast_index.py`, `tools/generate_podcast_index_key.py`).** A recorded non-goal, reversed with its own reasoning answered.
  - *What the decision was, and why it changed.* `apple_podcasts.py` has said since 2026-08-13 that Podcast Index is "deliberately not used anywhere in QUILL... do not add a Podcast Index client as an option": one keyless directory means no second path to maintain, no key to configure, and no feature that quietly requires one. The objection was never about the index -- it was about the key. Jeff supplied an **application** credential on 2026-08-23, so nobody configures anything, and the objection is answered rather than overruled. Apple remains the keyless default and the only directory anything depends on; every Podcast Index feature is additive and switchable off.
  - *How the credential ships.* `tools/generate_podcast_index_key.py` bakes the key and secret into the gitignored `quill/_podcast_index_key.py` at build time, and the build script calls it leniently -- an unset pair bakes empty, and the feature reports itself unavailable instead of breaking anything. The secret is never in the repository. `credentials()` prefers a listener's own pair from the platform credential store (DPAPI), so pasting a key is a rotation lever that needs no release. What is shipped is an *application identifier for public data*: it authorises nothing on anyone's behalf, reads no account, and sends no listener data -- a search carries the term and nothing else. An extractable shipped key is a casual-abuse and rotation barrier.
  - *A show you can look at before you commit to it.* The gap the podcast-directory review named: a show's episodes were visible only after subscribing. `episodes_for_feed` answers for any feed, and the browse branch renders them as ordinary `RadioStation` rows (`is_recording=True`, the feed as `homepage`) -- so play, favourites, downloads, transcripts and Subscribe all work with no special case anywhere downstream.
  - *What a row knows.* `IndexShow.summary` speaks the author, the episode count and the categories on the row; `show_details` composes the fact sheet (language, latest episode, explicit marking, the publisher's funding link, and the index's own "this feed can no longer be read" verdict). Facts arrive before the commitment does.
  - *Two directories, asked together.* `federated_browse` gains a Podcast Index target beside Apple, so every podcast search asks both and the status line names whichever could not answer; `branch_find` routes the four `pi*` kinds to the index's own search. `PodcastSettings.directory_source` defaults to `both` for a new profile, and a stored choice is never overridden.
  - *Cost control.* Catalogue answers cache through `directory_cache` (a day for a show, three hours for its episodes, an hour for trending, a week for the taxonomy), the branch pages at 50 shows and 100 episodes, and a hidden branch is never contacted at all.
  - *GATE-11.* The catalogue split out of the client rather than growing it, and the browse branch is its own module with four thin registrations in `browse_sources`.

- **A saved YouTube link is what it *is*, not where it lives (2026-08-23; `core/radio/youtube_saved.py`, `core/radio/row_actions.py`, `ui/radio/browse_actions.py`, `ui/radio/browse_youtube_menu.py`, `ui/radio/playback_status.py`, `ui/radio/youtube_playback.py`, `ui/radio/engine_selection.py`).** Three reports against one branch, and they share a cause: the branch stored an address and hoped the listener would recognise it.
  - *A saved video carries the video's facts.* `SavedItem` gained `uploader`, `duration_ms`, `is_live`, `description` and `item_count`, and `fetch_video_details` / `fetch_playlist_details` ask for them once, at add time. The row is **stored first and described second** -- a network round trip that fails must never lose a link somebody pasted -- so an unreadable video is still saved, still plays, and falls back to its address; the branch is refreshed twice, once so the row appears and once so it appears named. The tree renders the title as the label, `SavedItem.note` ("TED, 20 minutes 3 seconds") as the spoken note, and the description into `RadioStation.notes`, which the details panel already reads. Descriptions are collapsed and capped at 2,000 characters: a details panel is not a web page. A row written before this shipped heals on first play (`youtube_ui._backfill_saved_name`), from the answer the resolve already returned.
  - *The three ways in are on the menu as well as in the list.* `row_actions.youtube_add_actions()` puts **Add a Channel/Playlist/Video...** on the YouTube root's context menu, and `browse_tree_menu` gives the three action *rows* the same menu -- the one place an action row gets one, because the three are a set and somebody who right-clicked one looking for another should find it.
  - *The one-time YouTube consent is asked wherever Play is pressed.* It was asked only by Add Custom Station, so every other route (a saved video, a followed channel's upload, a favorite, a search result) refused at play time with a message naming a dialog the listener was not in. `RadioPlayerController.play_station` now asks through `youtube_playback.consent_granted` -- UI thread only, since an auto-advance can reach `play_station` off-thread and a modal there would be a hang -- and the browse tree asks before it stores anything.
  - *A failure is spoken.* `playback_status.transition_announcement` answered `""` for ERROR by the same rule that keeps ordinary transitions silent, so a failed play was an earcon and a status cell nobody was told to read: "it just freezes: Radio: connecting to ...". A failure is news by definition and is now spoken once, deduplicated on the message like a reconnect.
  - *And a refused stream names its own repair.* YouTube issues stream addresses per player client and stops honouring them for everyone else, so a stale yt-dlp resolves perfectly -- title, length, chapters -- and hands back an address the engine gets a 403 for. `youtube_playback.playback_failure_message` turns that into "use Station, then Repair YouTube Support", which is the menu item that fixes it. Everything non-YouTube keeps the engine's own words.
  - *And the cause, fixed where it ships from.* The bundled yt-dlp floor moves to `>=2026.8.19` in the pyproject `youtube` extra, which `[runtime]` collects, so the shared QuillVille Runtime carries it and `check_build_env.py` fails a build machine that is behind. `engine_install._YT_DLP_REQUIREMENTS` moves with it and a packaging test pins the two together: an engine-pack copy *shadows* the bundled one (`prefer_engine_pack_yt_dlp`), so an upgrade path allowed to resolve older than what shipped is a repair that breaks YouTube. The live regression gained the assertion whose absence made a stale helper look healthy -- it **fetches** a kilobyte of the resolved address instead of asserting a string came back, because Quill Radio hands that address to mpv, or to ffmpeg for a recording or a Sound Enhancements relay, and "there is a URL" was never the invariant that mattered.
  - *GATE-11 was paid, not deferred*: the YouTube row verbs extracted to `ui/radio/browse_youtube_menu.py`, the load-failure decision to `engine_selection.on_load_error`, and the consent ask to `youtube_playback.consent_granted`; `main_frame_radio.py` came *down* by hoisting two lazy imports. `core/radio/row_actions.py` takes its first reviewed budget entry -- menu vocabulary is what that module is, and a second core module answering "what does this row offer?" is the drift it was written to end.

- **The video branch, told what it was doing wrong (2026-08-23; `ui/radio/captions_window.py`, `core/radio/live_captions.py`, `ui/radio/media_keys.py`, `ui/radio/video_commands.py`, `ui/radio/browse_delete.py`, `ui/radio/browse_keys.py`, `ui/radio/track_selection.py`, `ui/radio/mpv_radio_engine.py`, `core/radio/audio_tracks.py`).** A second report pass, and most of it was one shape of defect: an assumption that the host is the app frame, or that an mpv option belongs to the file that happens to be loaded.
  - *Captions were pixels.* mpv drew them into the picture, which is unreadable by a screen reader, unreachable by a braille display, uncopyable and unsearchable -- and invisible to the majority who never open the Video Window. Captions now also open a **Captions window**: a running transcript that follows the player, the current line marked with a character (never a colour), a Follow Playback checkbox so reading back does not fight the player, and no announcement ever (the read-on-demand rule the video status line already follows). It needs neither mpv nor the picture, so it works for exactly the listeners the old implementation refused. The model is pure (`live_captions`); the window is thin.
  - *A menu accelerator only fires for the frame that owns the menu bar.* So the Video Window answered no keys at all -- including the transcript key its own accessible description advertised -- and the media commands existed nowhere but the main window. `video_commands.install_window_keys` gives the picture its own table (plus the transport), and the new `media_keys` module rides the shared installer so Show Video, Captions, Transcript, Audio and Described Audio and Video Information work from every Radio window. Deliberately *not* rows in `transport_commands`: that table is shared with Quill Cast, which binds Ctrl+Shift+K to Audio Output Device, so the keys are gated on the host's player being Radio's (asked by capability).
  - *Every timeline verb was dead outside the main window.* `bounded_playback_ui._controller` read `host._radio_controller`, which only the frame has, so chapters, go-to-position, skip, speed and Where Am I raised `AttributeError` inside an accelerator handler -- swallowed by wx, so the key did nothing rather than refusing out loud. Fixed with the same cascade `transport_keys` uses, plus `_parent`/`_show_modal` for the two dialogs it raises.
  - *`audio-files` is a client-wide mpv option*, not a property of the loaded file. Showing a YouTube video's picture sets it (YouTube serves picture and sound apart) and nothing cleared it, so every later load kept the previous video's audio attached and mpv selected it -- "it is like it is caching whatever the last video was that worked". `load` now clears it, beside the referrer that was cleared for the same reason.
  - *Switching audio renditions went around the player.* `play_audio_track` called `engine.load` directly, so the Sound Enhancements relay stayed built around the rendition being left behind, the station's volume and speed were not re-applied, and a failed switch got neither the cross-engine rescue nor a spoken reason. It replays through `_play_resolved_station` and records the chosen track afterwards (that method clears it by design).
  - *Delete did nothing.* Every removable row had a verb reachable only by opening a context menu. Delete now runs that same verb after a named question -- `wx.RichMessageDialog` with an unchecked "Don't ask me again" and No as the default, persisted on `RadioHistory` -- and reloads the branch. A row with nothing to remove explains itself (same checkbox) and points at Hide This Source. The window's four keys moved to `browse_keys` (GATE-11), because "what a key means depends on where focus is" is one subject.
  - *And the reload was answering from before the change.* The tree prefetches a branch when the cursor lands on it, and `_refetch`'s own `Expand` consumed that pre-edit answer on its way through -- so deleting the last row left it on screen and adding a row left it missing until Refresh was pressed by hand. The cache is dropped **before** the expand, and the branch is collapsed first so the expanding event fires at all.
  - *The three "Add a ..." rows* now appear only while the branch is empty (as Subscriptions' three do) and live on the context menu of every row in the branch; a reload can name a row to land the cursor on (`browse_refresh.reload_source_branch(select=)`), and `reload_open_browse` lets Station > Add YouTube Link refresh a Browse window it is not in.
  - *Twenty-four dubs in arbitrary order.* `audio_tracks.order_tracks`: the app's language first, then the video's own original rendition (now detected from `audio_is_default`, `language_preference` or the note), then alphabetically by the name that is read aloud.

- **Seven things the app could not say about itself (3.0.0; `core/radio/recording_progress.py`, `search_history.py`, `now_playing_source.py`, `station_confidence.py`, `audio_health.py`, `cheat_sheet.py`, `recording_center.py`).** From a product review of Quill Radio that predated 3.0: read back against the shipped app, most of its recommendations were already built and a few had been deliberately decided against with the reasoning recorded in the code (its "repair panel" is `media_preflight`'s spoken-once notice, which is not modal for the stated reason that a launch is not the moment to take focus a screen reader has not settled). Seven were open, and each is a question the app could not answer.
  - *A safety cap is not a deadline.* The status strip's Recording cell said `Idle`/`Recording` while the sleep-timer cell beside it said "12 min left". Every capture carries `minutes`, but for a Record Now capture that is `settings.max_duration_minutes` -- a disk-safety cap, not a plan -- so `JobSnapshot.duration_requested` records which of the two it was and the cell counts **down** only for a chosen length and **up** otherwise. A reconnect inherits the flag rather than re-deriving it, because a continuation is always handed the remaining minutes as an explicit duration and would otherwise silently acquire a deadline. Elapsed floors, remaining ceilings, so neither overstates.
  - *A search is not a string.* Find Stations persisted its source selection and Source facet on the stated principle that a re-set preference is not a preference, and persisted nothing about the searches. `recent_searches` stores whole `(name, tag, country)` triples -- *jazz in France* and *jazz in Brazil* are different searches -- de-duplicated case- and space-insensitively, capped at 15, riding `radio_history.json` so one clear empties both. Recorded only on a deliberate commit, reusing the dialog's existing test for that, so arrowing the Tag or Country dropdowns does not fill the list with half-formed queries.
  - *Three routes to a title, presented as one.* ICY, the engine's `media-title`/metadata map, and the station's status page are not equally direct -- a status page can lag the audio by a song -- and `_radio_apply_track_title` is already the single choke point every route lands on, so the source is recorded there. The details window also shows the raw text when the rendered title differs from it, compared rather than flagged, since rendering is a pure function of the raw.
  - *The check the directory already publishes.* Radio Browser's `lastcheckok` arrived on every search and was discarded. Parsed as a tri-state (absent stays `None`: "nobody has checked" and "the check failed" are different rows), excluded from `RadioStation` equality so a re-check cannot duplicate a favorite, and surfaced as a badge **only** for a failed check or a resolve-at-play source. Nothing is scored from bitrate or votes: the only negative verdict is the listing directory's own, and absence is not bad news.
  - *Told versus asked.* `media_preflight` speaks once at launch and, correctly, says nothing when healthy -- which left no way to ask. **Audio Health** (View, Ctrl+Alt+Shift+M) reports engine, mpv, FFmpeg, output device, enhancements and scope, OptiLab availability, and recording-folder writability. It probes nothing (no tone, no device opened, `os.access` rather than a temp file) so it is safe mid-recording, reuses `media_preflight.current_health` rather than asking a second, subtly different question, and counts problems rather than scoring health.
  - *A shortcut list that cannot go stale.* **Keyboard Shortcuts Sheet** (Help, Ctrl+Alt+Shift+K) is built by walking the live `wx.MenuBar`, not the keymap: it therefore covers literal-accelerator items, shows rebindings, and cannot drift from the menus because it is the menus. Filterable across key, action and menu. Disabled items are skipped -- they are status readouts and the one case the accelerator gate exempts from carrying a key.
  - *The window that was not built.* `recordings_index.list_recordings` already returns active, recorded and scheduled in one list, so merging the Recordings and Schedule windows would have produced the second surface that drifts. The gap was the headline: it counted rows and never said **when**. It now leads with what is recording and how long is left, then the next occurrence (minutes inside the hour, weekday inside a week, date beyond), then the shelf -- and schedules that cannot fire say so rather than reading as cover. Reuses `recording_progress`, so the headline and the status cell cannot disagree.
  - *Extractions, not budget raises.* GATE-11 pushed back on three modules and the splits follow real seams: `ui/radio/search_recents.py` (remembered searches), `ui/radio/results_view.py` (what a row says -- where per-row confidence belongs, since badge and panel are both presentation), `ui/main_frame_radio_status.py` (the read-only status windows, which share a theme: each exists because the app otherwise speaks only when it decides to).

See `CHANGELOG.md` for the full, versioned history.

## 9. Weather -- now its own product

The weather feature set (Weather Center, Weather Guardian alert monitoring, the
alert model, voice/speech plans, and the roadmap) has its own home now that
Quill Weather is a standalone app: see **`../../weather/docs/prd.md`**.

Quill Radio has no Weather menu. Quill Weather is opened on its own (from
the Start menu), and the **Weather / NOAA**
branch of Browse Stations keeps the radio part of weather: every NOAA Weather
Radio transmitter with an internet feed. The two are separate,
independently-distributed apps that run side by side.

## 10. Spotify integration (experimental)

Quill Radio (music) and QUILL Cast (podcasts) can play directly from Spotify. The
capability is **experimental and ships in the app**. It is gated behind the
`future.spotify` feature flag in `quill/core/feature_catalog.py` -- no longer
`locked_off`, and no longer behind an unlock code, since that mechanism was
withdrawn. The flag remains so a listener who does not want Spotify can switch it
off in Manage Individual Features and have its menu items disappear. Nothing
reaches Spotify's servers until an account is deliberately connected, behind a
one-time network-access consent, and the whole feature is refused in Safe Mode.
This section is the design of record and the honest statement of what is left
before general availability. As with every radio feature (R-1), all
of it lives in the shared `quill` package -- `quill/core/spotify/*` and
`quill/ui/spotify/*` -- and nothing is vendored into this wrapper.

### 10.1 Design

- **Sign-in: OAuth 2.0 Authorization Code with PKCE, no client secret**
  (`quill/core/spotify/auth.py`). A desktop app cannot keep a secret, so QUILL
  generates a high-entropy `code_verifier`, sends only its SHA-256 challenge to
  `accounts.spotify.com/authorize`, and proves possession of the verifier when it
  redeems the code at `accounts.spotify.com/api/token`. A random `state` guards
  against a cross-site redirect. The two token exchanges (code redemption and
  refresh) funnel through the single reviewed egress site `auth._token_request`.
- **Loopback redirect receiver** (`quill/core/spotify/auth_callback.py`). PKCE's
  redirect lands in the user's browser at a loopback address, so QUILL runs a
  one-shot local HTTP server that binds `http://127.0.0.1:43217/callback` *before*
  the browser opens (so the port is held when Spotify redirects back), validates
  the echoed `state`, reads the authorization `code`, and stops. It only receives
  a connection from the local browser -- no outbound egress of its own. The fixed
  port is what the user registers as the redirect URI on their Spotify app.
- **Web API wrapper** (`quill/core/spotify/client.py`). Search, the signed-in
  profile, saved shows/episodes/tracks, and playlists -- the Radio/Cast browse
  surfaces -- all go through the single reviewed egress site `client._request`:
  HTTPS-only to `api.spotify.com` over a verified TLS context, Bearer token in the
  header (never the URL), with lazy, lock-guarded token refresh.
- **Playback: a WebView Web Playback SDK engine coexisting with mpv/wx behind the
  AudioEngine protocol** (`quill/ui/spotify/web_player.py`, `SpotifyWebEngine`).
  Spotify Premium audio is DRM-protected and only Spotify's own Web Playback SDK
  may play it, inside a browser. QUILL hosts that SDK in a hidden
  `wx.html2.WebView` (Edge/WebView2 on Windows) and drives it through the same
  method surface (`play`/`pause`/`stop`/`seek`/`set_volume`/`is_playing`/
  `position_ms`/`length_ms`/`close`) the mpv and Windows Media engines expose, so
  a controller treats a `spotify:` URI like any other source. The engine and its
  page are cleanly split so the state machine is unit-tested with synthetic
  messages -- no browser, no network, no account. There is deliberately **no**
  cross-engine fallback for a `spotify:` URI: only this engine can play one.
- **Engine routing** (`quill/ui/radio/player_controller.py`,
  `quill/ui/podcasts/player_controller.py`). A `spotify:` station or
  `spotify:episode:` is detected up front and routed to the Web Playback engine,
  created lazily on first use; the normal cross-engine rescue never applies to it.
  Playback snapshots from the SDK are reflected into the shared playback state, so
  the status-bar mini-player, the tray, and the per-command Global Hotkeys behave
  exactly as for a normal station or episode. Leaving Spotify closes the hidden
  WebView and returns to the stream engines; shutdown tears the WebView down.
- **Token vault and Client ID** (`quill/core/spotify/token_store.py`,
  `session.py`). The access/refresh tokens and the user's Client ID live only in
  the OS credential vault (the same unified store the AI keys use), never in a
  plain file or log. `SpotifySession` hands the Web Playback engine a currently
  valid access token, refreshing transparently a minute before expiry.
- **Consent, feature flag, Safe Mode, and egress gating**
  (`quill/core/spotify/consent.py`). Because connecting reaches Spotify's servers,
  sign-in is gated on a one-time network-access consent flag *in addition to* the
  `future.spotify` flag and Safe-Mode refusal. Every egress site is inventoried in
  `quill/tools/network_egress_audit.py`: `accounts.spotify.com` and
  `api.spotify.com` for sign-in and the Web API, plus the SDK's own in-WebView
  traffic to `sdk.scdn.co`, `open.spotify.com`, and Spotify's DRM CDN, which the
  AST egress scanner cannot see and which is therefore documented manually there.

### 10.2 Enablement checklist

Playing from Spotify requires all three of the following. Missing any one means
playback never starts.

| Requirement | Detail |
| --- | --- |
| Spotify Premium account | The Web Playback SDK only streams audio for Premium; the requested scopes (`streaming`, `user-read-email`, `user-read-private`) are Premium-only. A free account can browse but not play. |
| User-supplied Spotify Client ID | Registered at the Spotify Developer Dashboard, with the redirect URI set to exactly `http://127.0.0.1:43217/callback`. No client secret -- PKCE. |
| Windows with the Edge WebView2 runtime | The only sanctioned playback path is the WebView-hosted SDK; QUILL already warms WebView2 at startup. |

Whenever the feature is on and the app is out of Safe Mode, the standalone frames
(`quill/apps/radio.py`, `quill/apps/podcasts.py`) add **Connect to Spotify...**
and **Browse Spotify...** (Radio) / **Browse Spotify Podcasts...** (Cast) to the
Help menu; the accessible dialogs are `quill/ui/spotify/connect_dialog.py` and
`quill/ui/spotify/browse_dialog.py`.

### 10.3 Open items (not in 4.0)

Spotify ships in 4.0 as an experimental feature, on by default and sending
nothing until the listener connects an account. These items stay open after
4.0:

- **Live verification with a real Premium account + Client ID.** The browser
  OAuth round-trip, actual SDK audio playback, the in-WebView token-refresh
  handshake, and Spotify Connect device transfer depend on a live Premium
  account, and stay an open item before Spotify stops being experimental.
- **A product decision on the Client ID model.** Whether to ship a public/bundled
  Client ID or keep the current bring-your-own-Client-ID approach is unresolved.
- **Wiring the RSS-match action to a button.** The best-effort "find a downloadable
  public version of this Spotify episode via an RSS match" capability exists in the
  core (`quill/core/spotify/rss_match.py`, `find_public_enclosure`), but it is not
  surfaced as a menu item or button in QUILL Cast in 4.0. It reuses the existing
  reviewed podcast-directory and feed-reader egress sites (it adds no new egress),
  is Safe-Mode-guarded, and only ever returns the publisher's own public
  enclosure -- never Spotify audio.

## 11. The Station Catalog - PRD and strategic plan (merged)

Formerly `docs/station-catalog.md` (and before that the repo-root `ideas.md`); merged here 2026-08-15 so the radio
PRD is one document. Internal section numbers (2b, 5.5, 6.5...) are
preserved because code comments, changelogs and tests cite them.

Status: plan of record, and as of 2026-08-15 **largely built** - Phases 1-3
shipped together as the station-catalog feature branch (see the Delivery
log at the end). Owner: Jeff. This document graduated here from a root
working note the same day.

One sentence: Quill Radio ships the station directories inside the app as a
fast local catalog, keeps that catalog current from live data automatically and
on demand, lets the listener turn every automatic behavior off, and never -
under any circumstance - touches a station the listener added or saved.

---

### 1. Why this, and why now

Browsing today is lazy: every branch of Browse Stations fetches from its
source when expanded, softened by `directory_cache` (fresh -> live -> stale).
That design shipped 3.0.0 well, but it has three costs the listener feels:

- **First expansion waits on the network.** "By Country" on a slow connection
  is a spinner, and on no connection it is an apology.
- **The app's completeness depends on someone else's uptime.** A directory
  outage makes Quill Radio look broken, even though nothing local changed.
- **Search can only be as fast as the slowest source it asks.**

The fix is not more caching of the same shape. It is inverting the default:
**the local catalog is the source of truth for browsing; the network is the
source of truth for freshness.** The app reads locally in milliseconds and
reconciles with live data in the background - a shape this codebase already
proved twice, in miniature: the NOAA `wxindex` bundled snapshot with a refresh
tier, and the Radio Reading Services directory with its manual update command.
This plan makes that the architecture for every source that permits it.

### 2. What exists today (grounded inventory)

Read before designing anything; all of this is on main.

- `quill/core/radio/browse_sources.py` - one `browse(node_id)` contract, 28
  root branches, per-source handlers, wx-free and tested without UI.
- `quill/core/radio/directory_cache.py` - fresh -> live -> stale tiers; a
  failed refresh keeps what was there; cached answers report their age.
- `wxindex` - bundled NOAA snapshot + refreshed cache: the seed precedent.
- Reading services - bundled list + "Update Radio Reading Services..." menu
  command: the manual-refresh precedent.
- Bundled already: networks catalog, ACB Media, NFB Radio, community M3U.
- Live-only today: Radio Browser axes, iHeart, TuneIn tree, Xiph, SomaFM,
  Apple Podcasts, the libraries (Archive/LibriVox/Gutenberg), free music, and
  (2026-08-26) SHOUTcast, Live365 and Radio Paradise -- see the section on them
  below.
- User-owned stores, each its own file with atomic writes: favorites
  (`radio_favorites.json`, with timestamped backups under
  `backups/radio-favorites/`), My Servers, YouTube channels, schedule.
- `core/radio/radiodns.py` + the approved `dnspython` dependency - identity
  enrichment hook, currently underused.
- House rules that constrain the design: wx-free strict-typed core; all JSON
  via `write_json_atomic`; every egress site in the network audit; Safe Mode
  refuses network per branch; browse-visibility rule ("a source that is off is
  never contacted"); GATE-11 module budgets; GATE-EC coded errors.

### 2b. Phase 0 findings - measured, 2026-08-15

Phase 0 ran early: the real exports were pulled once and the store was
prototyped against them (`local/catalog-proto/`). Numbers below are from this
machine; every design amendment they forced is applied in the sections that
follow.

#### The data

- Radio Browser full working-station dump: **62,377 stations, 77.7 MB raw
  JSON**, fetched in 25 s across 7 paginated requests (`hidebroken=true`,
  10k per page, 0.5 s politeness gaps). `/json/stations` without pagination
  silently caps at 1,000 rows - paging is mandatory, not optional.
- `stationuuid` coverage: **100 percent**. Key rule 1 covers the entire
  source.
- **7,135 normalized stream URLs are shared by more than one station**
  (18,007 rows) *within Radio Browser alone* - relays, network feeds, and
  multi-listed streams. A same-URL merge rule would wrongly collapse
  thousands of real stations. Merge policy amended below.
- **The Xiph directory is serving empty data right now**: `yp.xml` returns a
  bare empty directory element and the beta `/genres` page is a 3 KB shell
  with no genre links. Not a parser bug - the source itself is empty today.
  Two consequences: Xiph cannot seed until it recovers, and the refresh
  engine gains a rule it was always going to need - **a full fetch that
  returns zero rows for a source that previously had thousands is an outage,
  never truth**; the catalog keeps what it has and marks the source stale.
- SomaFM channels.json: 51 KB. Trivial.
- **iHeart terms read (Terms of Use, last updated 2025-03-12): bulk caching
  is off the table.** Section 23 prohibits, verbatim, "reproduce, download,
  license, publish, **enter into a database**, display, modify, create
  derivative works from, transmit, post, **distribute**" - and a seeded
  catalog shipped in the installer is precisely "enter into a database" plus
  "distribute". Section 5 separately bars obtaining material "through any
  means not intentionally made available", and Section 14 grants only a
  "limited, revocable, license... for your private, non-commercial use".
  Decision: **iHeart is Class B permanently, by policy, not by gap** -
  live-drill browsing with the existing short-lived `directory_cache`, same
  posture 3.0.0 already ships. It is never seeded, never persisted into the
  catalog database, and - a rule this reading forced - **only Class A
  sources ever enter the catalog**, so an iHeart row fetched live is never
  upserted into it either. (The catalog is filled only by the seed and by
  the refresh engine below, which fetches Class A sources alone.) A
  transient session cache for the listener's own browsing is a materially
  different act from redistributing listings in a shipped database, and the
  design now keeps that line bright.

#### Apple Podcasts (iTunes) - why it is not measured for seeding

Asked and answered rather than silently skipped. The Podcasts (Apple) branch
rides the iTunes/Apple Marketing endpoints (`apple_podcasts.py`: genre tree,
per-storefront charts, show lookup), and it is deliberately **not** a seeding
candidate, for three reasons that stack:

- **It is a content catalog, not a station directory.** The unit is a show
  that resolves to its own RSS feed; the full corpus is millions of feeds
  and unbundleable by nature. What the app actually browses - charts and
  genre lists per storefront - is a ranking, and a shipped ranking is stale
  by definition (the same reasoning that keeps Radio Browser's
  popular/trending live-first).
- **Terms.** Apple's marketing/search API posture permits client lookup and
  search with short-lived caching, not entering listings into a
  redistributed database - the same line the iHeart reading drew, applied
  consistently: Class B, session cache only, never written through.
- **It is already fast enough live**, measured today: the full genre tree in
  0.8 s, a 100-show storefront chart in 1.7 s, both behind
  `directory_cache`. There is no user-felt problem for the catalog to solve
  here.

So Apple stays exactly where Section 4 puts it: Class B, live-drill, with the
existing honest empty-state when unreachable.

#### The complete source sweep - every source, measured 2026-08-15

Every source in the app was exercised live, not just the seeding candidates.
Counts are what one fetch returns through our own modules unless noted.

| Source | Measured | Bulk feasible? | Class | Note |
| --- | --- | --- | --- | --- |
| Radio Browser | 62,377 stations, 77.7 MB raw | Yes (paginated) | A | The seed's backbone |
| SomaFM | 46 channels, 51 KB | Yes | A | Trivial |
| Xiph | 0 today; ~500 genres on Aug 13-14 | Yes when up | A | Flapping - ruling below |
| NOAA wxindex | 40 states with feeds | Already bundled | A | Existing snapshot joins the store |
| Community M3U | 95 genres (~1,900 stations in first 5) | Already bundled | A | |
| Networks / ACB / NFB / Reading | 6 groups / 10 / 1 / 21 | Already bundled | A | Curated, highest trust |
| iHeart | 18 genres, 317 markets | Barred by terms | B | Section 2b terms reading |
| TuneIn | 7 root categories | Barred by policy | B | Remote drill tree |
| Apple Podcasts | 19 genres in 0.8 s; 100-show chart in 1.7 s | Barred by terms; rankings anyway | B | |
| Internet Archive | oldtimeradio 8,853; librivoxaudio 21,747; 78rpm 310,899; netlabels 80,423; audio_music 522,283 items | No - millions of items | B | Numbers close the question |
| LibriVox | ~22-24k books total; limit=1000 paging works (1,000 books = 1.31 MB, 1.9 s; API 404s past the end) | **Yes** (~30 MB raw, est. 3-4 MB compressed) | B today, **A2 candidate** | Public-domain data; see below |
| Project Gutenberg audio | **1,124 records total** (gutendex count, audio/mpeg) | **Yes** (one fetch) | B today, **A2 candidate** | Tiny |
| Wikidata axes | 400 stations per axis in 2.1 s | Yes (CC0) | B | Small derived joins; cache suffices |
| Audius / Mixcloud / ccMixter | 59 trending / 38 categories / 16 tags | Rankings and charts | B | Stale by definition if seeded |

**Class A2 - the library seed - is ADOPTED (2026-08-15), not parked.** The
directive is to cache everything legally allowed, and LibriVox (~22-24k
public-domain books, cleanly pageable) and Gutenberg audio (1,124 records)
qualify without a caveat: finite, freely redistributable, together an
estimated 3-4 MB compressed, inside the seed budget's reserve. They ship in
the seed as their own tables (books and sections are not stations; forcing
them into the stations schema would bend both), land in **Phase 3** right
after the station machinery proves itself, and make the two audiobook
branches browsable offline and instant. Wikidata's axis joins (CC0, 400 rows
per axis) also become a seeded enrichment table rather than a live cache.
Internet Archive stays live-drill permanently - the measured
half-million-item collections end that discussion - and Apple, iHeart, and
TuneIn stay out on terms, which is the directive's other half.

#### The Xiph outage, diagnosed (2026-08-15)

Troubleshot rather than shrugged at. Findings, in order:

- Every fetch path is empty **server-side**: `/genres`, `/codecs`,
  `/search?search_term=jazz` all return the same 3 KB page shell with zero
  content links, and `yp.xml` returns a bare 23-byte empty directory
  element.
- **Not user-agent filtering**: byte-identical responses to a real browser
  UA and to QUILL's own UA, on every path.
- **Not our parser**: the same `xiph.py` code measured ~500 genres from this
  site on 2026-08-13/14 during the 3.0 truncation fix; fixtures from those
  runs still parse.
- **Intermittent by history**: Wayback snapshots of `/genres` from 2026-07-09
  and 2026-07-21 are *also* content-free shells, while our mid-August runs
  saw full data - so the beta backend has been flapping for weeks, serving
  either everything or nothing.
- Every other source in the app answered a live health sweep today
  (Radio Browser, SomaFM, M3U, iHeart, TuneIn, networks, reading services,
  NOAA, Gutenberg, LibriVox, Archive, Apple). Xiph is the only outage.

Consequences, all already in this plan: the empty-answer-is-an-outage rule
(5.6) exists precisely for this; the `directory_cache` stale tier would have
bridged it in the app had the local caches not been cleared today; and under
the catalog design this whole class of outage becomes invisible - the
listener browses the last-known-good Xiph data while the source is marked
stale with its age. Worth doing besides: report the flapping backend
upstream to Xiph, since the site presents no status page.

**Ruling on "pull it out of the package" (2026-08-15): Xiph is not
unrecoverable - it served ~500 genres to this codebase two days ago - so it
stays in the code, and the tripwire has been EXECUTED rather than deferred:**
`default_on=False` shipped the same day (PR #1401). New profiles do not see
the branch; anyone who enables it in Choose Browse Sources keeps it; the
honest empty-state still explains the outage for those who look; reversal is
one line when the backend holds steady. Removal outright happens only if the
source stays dead for sixty days (from 2026-08-15), at which point it exits
`ROOT_SOURCES`, the seed builder, and the docs together.
#### The store (built from the real dump)

- SQLite with the PRD schema plus FTS5: **26.4 MB** after VACUUM for the full
  62k stations. Import plus FTS build: 5.8 s (off-thread, once per full
  refresh).
- Compressed seed: **6.4 MB** at lzma preset 6 (21 s to compress at build
  time), 5.7 MB at preset 9. Decompress on first run: **1.2 s**. The 20 MB
  budget was generous by three times - **amended to 10 MB hard**.
- Query medians (n=30):
  - point lookup by key: 0.01 ms
  - FTS "jazz": 1.2 ms; FTS prefix "bb": 0.5 ms
  - states of a country: 2.9 ms
  - stations by country ordered by votes: 41 ms bare, **0.53 ms** with a
    `(country, votes DESC)` covering index. The index ships in the schema.
  - countries GROUP BY: 7-13 ms (acceptable; can become a cached table if
    the root branch ever needs better)
- The JSON alternative, measured and rejected with numbers: loading the raw
  dump takes **9.0 s and peaks at 217 MB of memory**; even once in memory, a
  by-country filter costs 23 ms - slower than the indexed SQLite query
  reading from disk.
- Refresh memory amendment: parse and insert **per page** (10k rows), never
  the whole dump at once; paging caps refresh peak in the tens of megabytes
  where whole-dump loading measured 217 MB.

#### The read path, end to end

Catalog rows were materialized through the real `BrowseNode`/`RadioStation`
types the tree consumes:

- all 240 country folders, **each carrying its station count**, in 7.3 ms -
  a per-folder count the live path cannot afford at all, and exactly what the
  "folder announces its size" rule wants;
- 2,000 fully constructed playable US station leaves in 41.7 ms, where the
  cost is dataclass construction, not SQLite. Branches page far below 2,000
  rows, so the 50 ms budget holds with a wide margin.

#### Windows swap semantics (the trap the prototype caught)

`os.replace` over a database an open SQLite connection holds **fails with
PermissionError on Windows** - so the first draft's "stage then swap the .db"
design cannot work while any reader exists. Verified fix, also prototyped:
**generation files plus a pointer**. Refresh writes `catalog.<n>.db`, then
atomically replaces a tiny `CURRENT` pointer file that readers consult on
open; old generations are deleted once unreferenced (next launch at the
latest). The pointer replace succeeded with the old generation still open.
Section 5.1 is amended accordingly.


### SHOUTcast, Live365 and Radio Paradise (added 2026-08-26)

Three sources shipped out of the StreamTuner review (`radio2.md`), which read
StreamTuner-ng and StreamTuner2 and then verified every endpoint against the
live services before a line was written. What follows is the part a future
maintainer needs: what each one is, why it is reachable without a key, and where
each will break.

**SHOUTcast** (`core/radio/shoutcast.py`, browse ids `shoutcast`,
`shoutcast:<genre>`, `shoutcasttop`). The Winamp yellow-pages API was retired
after the 2014 Radionomy acquisition and no key has been obtainable by an
open-source desktop app since; what answers instead is the directory website's
own form-POST endpoints -- `Home/BrowseByGenre`, `Home/Top`,
`Search/UpdateSearch`, plus a GET of the genre index -- which both open-source
StreamTuner generations have used across a decade and two changes of ownership.
Measured facts that shape the code, none of which either client gets right: a
genre reply is **capped at 500 rows**; `Listeners` is sparse on a genre page
(39 of 500 in a live Jazz reply) and universal on Top; `StreamUrl` is always
`null` and `IceUrl` nearly always empty, so the public tune-in `.pls` is the only
route to audio; names collide while ids do not; and the reply is UTF-8 that a
locale-default decode refuses outright. **An honest User-Agent works** -- tested
against a spoofed browser one, byte-identical result -- so this source does not
breach the descriptive-UA rule every other directory here follows. There is
deliberately **no "all stations" branch**: the directory has no such endpoint,
and synthesising one means 313 requests behind one tree node.

**Live365** (`core/radio/live365.py`, ids `live365`, `live365:<letter>`). The
auth-gated station API is still not used, and that ruling stands. What changed
is that Live365 publishes a **public sitemap** its own `robots.txt` advertises,
listing every station page as `/station/<Name-Slug>-a<id>` -- and the `a#####`
id in that path is exactly what this module's existing pure transform turns into
a stream URL. One 923 KB GET, 5,493 stations, cached a day as `(slug, id)` pairs
rather than as XML or as built rows. This is the same posture as the iHeart
source, which reads iHeart's sitemap for the same reason. No metadata comes with
it -- genre and bitrate live in each stream's ICY headers, one request per
station, so they must stay lazy and must never be fetched for a whole letter.

**Radio Paradise** (`core/radio/radio_paradise.py`, id `radioparadise`).
`api.radioparadise.com/api/list_chan?list_type=json` is keyless and 8 KB. The
stream addresses are **not** in it (its `stream.stream_url` is always empty), so
the naming pattern was verified channel by channel against the live server: the
Main Mix uses codec names (`aac-320`, `mp3-192`, `flacm`), everything else uses
`<slug>-<quality>` with `-flacm` for lossless, and Serenity breaks the pattern
twice (bare slug for 64k, `-flac` for lossless). Radio 2050 is a real channel the
API omits and is added explicitly. Each channel becomes one row per quality,
which is the point: the bitrate is the listener's choice, and a name-search
integration can never offer it. This replaces the `networks.py` entry, which was
a Radio Browser name query.

**Class, for the seeding plan above: all three are B.** SHOUTcast lists live
audience figures that are stale the moment they are stored; Radio Paradise is
seven channels, cheaper to fetch than to seed. Live365 is the only arguable A
candidate -- 5,493 rows of stable id-to-name mapping -- and it is already cached
for a day locally, so a catalogue seed would buy the first launch and little
else.

**Where each will break, in order of likelihood.** SHOUTcast's undocumented
endpoints change shape (tolerant parsers, typed errors, and a source-health
count that now says so out loud); Live365 reorganises its sitemap paths (one
regex, and the branch empties rather than misbehaving); Radio Paradise renames a
stream (one row per channel stops playing, the rest are unaffected). None of the
three can take the window with it: `browse()` catches, `browse_failure`
distinguishes empty from broken, and `source_health` counts.

### Per-source health (added 2026-08-26)

`core/radio/source_health.py` records, per browse source and per session, the
last outcome and the consecutive-failure count. It exists because
`browse_failure` deliberately answers a question about *one call* -- was this
folder empty or broken -- and nothing answered the question about a *source over
time*, so three twelve-second timeouts read as three unrelated hiccups.

Two decisions worth keeping. It is **in-process only**: nothing is written to
settings, a restart starts clean, and the module cannot corrupt or migrate
anything. And it **never disables a source** -- StreamTuner-ng trips a plugin off
after three strikes; here the count changes what is *said* (the extra clause on
an empty branch, via `browse_sources.repeat_failure_note`) and never what is
done, because a source that vanishes from the tree is a worse failure than the
outage it was hiding, and directories recover.

### "Can we not load it all into a database?" -- the answer, 2026-08-26

Asked while the search work was going on, and it deserves a straight answer
because **the answer is that we already do**, for the half where it is legal and
possible.

`quill/core/radio/catalog/` is a real local database -- SQLite, generation-
numbered behind a pointer file, seeded from a snapshot and refreshed on a
schedule the listener controls (`catalog_enabled`, `catalog_refresh_on_startup`,
`catalog_refresh_hours`). `federated_browse._stations` asks it **first** and only
falls through to the live directory when there is no catalog: that is why the
station half of a cross-source search is already instant and works offline.

What is not in it, and why, is the whole of the answer:

* **Barred by terms.** The inventory above classes iHeart, TuneIn and Apple
  Podcasts as Class B: their terms do not permit bulk copying of the directory.
  They are searched live because that is the only way we are allowed to search
  them, and they are the two sources whose per-result resolution made search
  slow -- which is why that was fixed by making it concurrent rather than by
  storing it.
* **Too big to be worth it.** Internet Archive is millions of items; the numbers
  in the inventory table close that question rather than opening it.
* **Stale by definition.** SHOUTcast's whole value is a live audience count and
  what is playing right now. A stored copy of "who is listening at this moment"
  is a contradiction, not a cache.
* **Already in memory.** Live365's 5,493 stations are cached for a day and
  searched in process; Radio Paradise's seven channels for six hours. Those two
  searches never touch the network on a warm cache -- they *are* the in-memory
  database this question is asking for.

So the useful version of the idea is narrower than "load everything": **warm the
caches in the background before the first search needs them**, which today
happens lazily on first use. That is a real improvement, it is bounded (two
requests), and it belongs behind the same consent and Safe Mode rules as every
other startup fetch -- so it is written down here rather than slipped in.

### Search speed, and the shape that was actually slow (2026-08-26)

The first pass at "search is slow" fixed the pool (six workers over sixteen
targets = three waves) and added a deadline. It was still slow, and the reason
was not the fan-out at all: **TuneIn and iHeart each resolve their results one
network round trip at a time**, ten and five deep respectively, inside the
target's own thread. A fan-out cannot help with work that is serialised inside
one branch of it.

Both now resolve through a shared ``directory_search._in_parallel`` helper --
one helper rather than two copies, because the two call sites had the identical
fault and a fix written twice diverges. The SHOUTcast search route in the tree
passes ``resolve=False``: its rows are lazy and resolve on play, so a tree
search there is one request rather than twelve. With the serial shapes gone the
deadline came down from 12 s to 8 s.

**The lesson worth keeping**: measure where the seconds are before parallelising
the thing that looks parallel. The fan-out was already concurrent and was never
the problem.

### The Station menu on every surface (2026-08-26)

The access-key gate below fixed menus that could not open; this fixes the menu
that was not *there*. Each peer window's bar carried its own menu plus &Window
and nothing else, so Alt+S -- the Station menu, in the main window -- opened
nothing in Browse Stations, which is exactly where somebody lives while using
this app. Asked twice in one day, which is the signal that it is a model
problem rather than a missing item.

`quill/ui/radio/surface_app_menu.py` is the whole mechanism: a table of
`(label, keymap id, fallback key, host method)` and a loop. `install()` appends
a &Station menu bound to the app shell's own methods -- there is no second
implementation of any command -- and `host_of()` resolves the shell whatever a
given surface called it (`_host`, `_transport_host`, `_download_host`,
`_app_host`; four names, one object, and the resolver keeps a fifth from being
invented). Each surface passes a `skip` naming the commands it must not offer:
itself, and anything whose key it claims (Browse's Ctrl+F is its Find box).
Three dialogs had no reference to the shell at all and gained an `app_host`
kwarg. A host without the radio commands -- Cast shares two of these surfaces
-- gets no menu rather than a broken one, and
`tests/unit/ui/test_surface_app_menu.py` pins the list of surfaces so the next
peer window cannot ship without it.

### Search, fourth pass: remembered answers and a warm start (2026-08-26)

Passes one to three fixed the fan-out, the per-result resolution, and the
first-render latency. What remained: the **first** search of a run paid to fill
the local caches it was supposed to be answered from, and a **repeated** search
paid the whole fan-out to learn mostly what it already knew.

* `quill/ui/radio/browse_warmup.py` -- opening Browse Stations submits one
  background task, once per run, that pre-fetches Live365's sitemap, Radio
  Paradise's channel list and SHOUTcast's genre index through their ordinary
  cached fetchers. Rules, each load-bearing: only sources enabled in browse
  visibility ("off means never contacted" covers background fetches or it
  covers nothing); never in Safe Mode; only sources whose *whole* answer is
  locally cacheable -- warming SHOUTcast's station lists would fetch live
  audience figures that are stale on arrival. The three egress-audit entries
  name the warm-up as a trigger, because "reached only by an explicit browse"
  stopped being the whole truth the moment this landed.
* `browse_search_all._RECENT_RESULTS` -- the last eight completed
  everything-searches, ten minutes each, session-only (results carry live
  counts and reachability; yesterday's answer is not worth persisting). A
  repeat renders the remembered answer instantly as a partial and skips the
  fast pass -- which would otherwise *downgrade* the display, since it covers
  fewer sources than the remembered full answer -- while the full refresh runs
  and replaces it. Narrowed searches ("Search for a Podcast...") are never
  remembered: their answers must not stand in for the everything-search's.

### Source-declared options (2026-08-26)

`radio2.md` part VII, implemented. `quill/core/radio/source_options.py` holds
the declarations -- `ChoiceOption` and `SecretOption`, deliberately nothing
else -- and two consumers: Radio Paradise's preferred quality (reorders which
row Enter lands on; hides nothing) and SHOUTcast's live-only filter (default
*everything*, because "the directory lists it" is the honest default and a
filter that hides 460 rows by surprise is worse than a sorted list). Values
live in one dict on `RadioHistory`, cleaned on load and save; the in-force
copy sits in the module (`set_current`/`chosen`) because the wx-free source
clients are called through a browse contract that has no route to the history
record. Rendering is `quill/ui/radio/source_options_menu.py` -- the platform's
own dialogs, extracted on arrival rather than grown into the menu module. The
`SecretOption` shape exists ahead of the first keyed source so the
credential-never-in-a-row rule (part VI) has somewhere to hang.

### Menu-bar access keys are now a gate (2026-08-26)

Asked for as "all top level menu items on the menu bar need rich ways to invoke
them". The item-level rule (every enabled menu item shows a key, no two share
one) has been enforced since 3.0; the **titles** were unchecked, and the check
found two live faults in one pass: Quill Radio's ``&Quillins`` collided with
``&QuillVille`` (both Alt+Q) and Audio Studio's ``&Voices`` with ``&View`` (both
Alt+V). In each pair one menu simply never opened.

`tests/unit/ui/test_menu_bar_access_keys.py` reads the literals out of every
``menu_bar.Append``/``Insert`` in the tree and asserts both properties. It also
pins the sheet's mnemonic reader, which takes the letter from the label's own
``&`` rather than the first character -- ``Vi&deo`` is Alt+D, and a sheet that
guessed would be confidently wrong.

The discovery half is the Keyboard Shortcuts Sheet: it now leads with a
**Menus** group built from the bar in front of the listener, so "what opens the
menus here?" is answerable in the window where it is asked. That matters more in
this app than in most, because every window is a peer carrying its own single
menu.

### SHOUTcast rows are resolved on play (2026-08-26)

Reported within the hour: "many of the stations from the SHOUTcast directory are
not playing", with a worked example carrying 293 live listeners. The cause is in
the shape of the source rather than in any station: `tunein-station.pls?id=N` is
a **playlist**, and a player is handed a stream. Every other source here already
knew that -- `soma_fm` resolves its own `.pls` for the same reason.

The fix follows TuneIn's pattern exactly: browse rows are `lazy_leaf`s carrying
`shoutcaststation:<id>`, and `browse_sources.resolve()` turns one into a real
address when it is activated. One request on the station somebody chose beats
five hundred for a page they are reading. Search is the exception and has to be:
Find Stations hands a row straight to a player and cannot resolve it later, so
`shoutcast.resolve_many` resolves the top 25 concurrently and **drops what will
not resolve** rather than offering a row that fails on Enter.

Two side effects worth recording. `playlist_formats.parse_pls` finally has a
runtime caller -- that module was a tested toolkit nothing imported. And
`browse_sources.py` passed the ~1000-line decomposition point its own budget
entry had named, so the handlers were **extracted** to
`core/radio/browse_directories.py` rather than the budget being raised a fourth
time; the budget was ratcheted down to 950 in the same change.

### Television (2026-08-27)

The iptv.org community catalog, joined from its six published JSON files
(`core/radio/iptv.py`, browse ids `tv`, `tvcountry`, `tvcategory`, `tvarea`).
Measured before designed: 40,815 channels, 16,941 streams, of which ~9,300
survive the four recorded cuts (NSFW flag -- family audience; closed; no
stream; streams demanding a disguised Referer/User-Agent, which the honest
player would fail). Streams carry qualities; the best per channel wins and the
row says which. `feeds.json` broadcast areas (`c/US`, `s/US-MO`, `ct/USNYC`)
plus `subdivisions.json`/`cities.json` give the local axis: a city channel
rolls up to its state, so **Nationwide / state / city** is real structure, not
name-parsing. A five-digit ZIP maps to its state through a bundled postal
prefix table -- approximate at edges, labelled as narrowing, never as
reception prediction. **AntennaWeb is a browser link-out by ruling**: no
published API, and scraping an undocumented commercial SPA is what the egress
policy refuses (the Live365-API precedent). **XMLTV is a local file by
ruling** (`core/radio/xmltv.py`, safe_xml, 64 MB cap, mtime-cached parse):
there is no one guide feed to fetch, and a file the listener placed is consent
in its plainest form -- zero egress. Cache: **seven days** (the heaviest
catalog in the app, ~28 MB) with an explicit "Update the channel list now"
action; the warm-up may pre-fetch it once per run. One reviewed egress entry
covers all six files.

### Quillin browse sources -- radio2.md part VIII, shipped (2026-08-27)

The last part of the StreamTuner review, and the platform already had its hard
half: Quillin `fetch` is SSRF-hardened and bounded by each manifest's
`net_allowed_hosts` -- the "declared and bounded egress" the review asked for
and StreamTuner has no answer to. What shipped is the contribution shape:
`directory_providers` entries may declare a **browse trio** --
`categories_handler`, `stations_handler`, `resolve_handler` -- validated with
the cross-field rule (categories/resolve require stations) said at manifest
time, where an author reads it. The app host registers the trio through the
same `_invoke_result_handler` mechanism every host-mediated provider uses;
`directory_registry` grew the browse half; the tree gained a **Quillin
Sources** root that `visible_roots` drops when nothing is registered (an
always-present empty branch is a shelf with a label and no shop). Every
contributed row passes one validator (`station_from_row`); a row may carry a
`key` instead of a URL and resolve at play time -- the tokenized-locator rule
from part VI, now load-bearing -- and a keyed row with no resolver is dropped
rather than offered and failed. The bundled Radio Community Directory sample
demonstrates all of it, including the resolve step.

### The keyboard sweep (2026-08-27)

Three classes, each with a gate so it stays fixed:

1. **Mnemonic shadows** -- the Alt+S root cause. A control label's mnemonic
   outranks the menu bar's on Windows, so `"&Stations ..."` beside the browse
   tree disarmed the &Station menu in its own window; seventeen labels across
   seven bar-carrying windows were doing this (Recordings' list label ate its
   own &Recordings menu). All moved to free letters (the tree is Alt+T);
   `test_mnemonic_shadows.py` maps each surface to its bar letters and fails
   on any theft. Modal dialogs are exempt on purpose: with no menu bar,
   control mnemonics are the correct pattern.
2. **Keyless menu items, family-wide** -- the radio-only gate turned out to be
   the only gate. A source-level sweep of every app bar found 116 items with
   no accelerator (Cast 46, Studio 30, Player 18, Inkwell 10, Weather 10,
   Converter 6). All keyed, unique per app, collision-checked against each
   app's literals and Cast's keymap; `test_app_menu_accelerators.py` decides
   bar membership by AST (a menu is a bar menu if it reaches `menu_bar.Append`
   or hangs under one), exempts popups/tray menus mechanically, and exempts
   disabled status readouts the same way the radio gate does.
3. **Bar-title mnemonics** -- the earlier gate (`test_menu_bar_access_keys`)
   continues to hold every bar title to a unique Alt letter.

### iHeart search, by iHeart (2026-08-27)

Search now asks `api/v3/search/all` (relevance-ranked ids, keywords only) and
batch-fetches those stations with streams embedded -- two GETs, replacing two
sitemap GETs + local substring filter + one page fetch per match. Better
answers ("kiss" → Kiss 108, KIIS FM), faster, and the more compliant shape:
the terms reading that bars bulk-copying the directory is exactly why a search
should ask the service. The sitemap path remains for what it was built for.

### A search is not a string (2026-09-14)

Two ACB members named five stations. Three could not be found by any spelling,
and each failure was a different way the same assumption breaks: that what a
listener types is a station *name*, in the spelling the directory chose.

It is four facts -- brand, frequency, callsign, place -- and the directories
index two of them. So `quill/core/radio/station_query.py` takes a query apart
(pure, wx-free) and the fan-out asks several narrower questions instead of one
wide one:

- **`variants()`** -- the spellings to send, best first, and the first is always
  what the user typed. Aggression is strictly additive: every row the single
  search returned is still there, still first. Repairs on the way through:
  `14.90 AM` → 1490 and `1009` → 100.9 (a decimal point in an AM number is
  somebody reading the dial; four digits in the FM band is the point left out),
  `105-9` and `105,7` (a billboard hyphen, a European comma), `Sunny105.7` and
  `1490AM` (a letter/digit run-together), a leading "play"/"listen to", and a
  trailing band word -- which was losing `rock 105 fm` the station that
  `rock 105` finds.
- **`narrowed_searches()`** -- the same query sent again with Radio Browser's
  `state`/`country` filter. This is the one that earns its round trip. Radio
  Browser files Sunny 105.7 as "WCSN 105.7 FM Orange Beach": the name shares not
  one word with what anybody calls the station, and no name search can ever
  reach it. `105.7` inside Alabama returns it and nothing else.
- **`rank()`** -- applied to the *merged* list in `merge_and_rank`, replacing
  the exact-name float. Each directory ranked its own rows against the query it
  was sent, and we now send four; only this side of the wire knows what was
  asked. Ordering: exact name, then callsign, then frequency, then brand words,
  with place as a tie-break -- and below that, a stream the directory's own
  checker could play ahead of one it could not, then vote count.

Two details that are load-bearing. **Matching is on tokens, never substrings**:
"wdan" is inside "NewDanceRadio". And **provenance is evidence**: a row returned
by a place-narrowed search carries `RadioStation.place_confirmed`, which ranks
above any word its name happens to share, because for WCSN it is the only thing
that says so. The cost is three name searches plus two narrowed ones per
directory that can filter, and two spellings for the two directories that must
resolve each result.

Found in the same pass: TuneIn answers a search with episodes and programmes as
well as stations, and `type=audio` marked all three as stations -- so **WDAN**
returned two episodes of a talk show mentioning a man called Dan above the
Danville station. Only a real station id (`s` and digits) counts now.

### The five reports from running it, same day (2026-08-26)

Jeff ran the new sources out of the source tree the hour they landed. Every one
of these is a fault the tests could not have found, and four of the five are
older than the change that revealed them.

**A new source never reaches an existing profile.** ``normalize`` drops any id a
stored selection does not name, so a source added later is invisible to
everybody who has ever opened the chooser. Browse sources learned this on
2026-08-23 (the Podcast Index branch) and grew ``INTRODUCED_BY_EPOCH`` +
``SOURCES_EPOCH``; the fix here is one entry in that table (epoch 2) **and** the
same machinery added to ``search_sources``, which had the identical hole and had
simply never had a source added since. Rule for every future source: an entry in
the epoch table in the same change, or it ships to nobody.

**Two surfaces, one setting, no signal.** Choose Browse Sources wrote the
setting; the open tree kept the roots it was constructed with. Fixed with
``BrowseTreeDialog.apply_visible_sources`` -- a public method the shell calls
after saving, which also lets it hold a stale reference safely. The general
lesson, which applies to every remembered choice with a live surface: writing
the setting is half the change.

**Sorting names.** ``ACB Media 1, 10, 2`` is what text sorting does. The refused
fix was zero-padding the names; the taken fix is
``quill/core/radio/natural_order.py``, one key used by every list of names a
human reads. The display name belongs to the broadcaster, the ordering belongs
to us.

**One SHOUTcast root, not two.** The live Top 500 shipped as its own root branch
beside the genre browse. Asked to merge them, and the merge is right: it is the
most useful thing that directory publishes, so it belongs pinned at the top of
the branch a listener already opened, not as a second entry in a tree that is
long enough already. It cost a dedicated handler (the shared ``_GENRE_MODULES``
path renders genres and nothing else) and gave back three registry entries.

**Search All Sources was slow and silent.** Sixteen targets through six workers
is three waves; the fix is one wave (``max_workers`` defaults to the number of
targets) plus a twelve-second deadline after which stragglers are *named* in
``failed`` rather than dropped. The progress notice is deliberately repeating
and deliberately shortens after its first sentence -- a long sentence repeated
every few seconds is noise a screen-reader user has to talk over.

**A web address is not a station name, and two of three search boxes did not
know it** (#1491). Find Stations already folded in the website scanner: an
entry that parsed as an address was scanned for streams instead of searched
for. The browse tree's **Search All Sources** and **Find in this folder** did
not, and they are the boxes people reach first. Search All Sources passed
``oj991.com`` to sixteen directories as a *name*; Radio Browser matched the
token "com" and answered with thirty-three rows of ``Cruisin92.com`` and
``STAR1079.com``. Find in this folder answered nothing, necessarily -- an
address is never a row label, so scoping one to a folder cannot match.

The cause was placement, not logic: ``looks_like_url`` lived inside
``ui/radio/station_browser_dialog.py``, which the browse tree cannot import. It
moves with ``normalize_page_url`` into a wx-free ``core/radio/page_url.py``,
and ``federated_browse.search_everything`` asks the question first: an address
routes to a ``WEBSITE`` pseudo-source that scans the page and answers with
ordinary playable leaves -- same node ids, same context menu, same Add to
Favorites as a browsed row -- while the directories are not asked at all. A
candidate with no anchor text takes the page title, because a row labelled by a
bare mount URL cannot be picked out of a list by ear. Safe Mode and an
unreachable site report through ``failed`` like any other source. Only the
*unscoped* search does this; "Search for a Podcast..." passes its own targets
and means podcasts whatever was typed.

This is a bigger gap than one station. No directory carries everything -- WWOJ
("OJ 99.1", Avon Park FL) is in neither TuneIn nor Radio Browser, verified
against TuneIn's own API as well as the OPML one -- so for a whole class of
small and independent stations, the web address *is* the only route, and it was
reachable from exactly one of three places a listener can type.

### 3. Goals and non-goals

#### Goals

1. Browse Stations answers from local data instantly - target under 50 ms per
   branch - for every source class that permits bulk data.
2. The full supported directories ship inside the app as a compressed,
   versioned seed, refreshed at release-build time, so first launch is
   complete with no network at all.
3. The catalog updates from live data three ways: on startup (toggleable),
   on a timer (interval configurable, off-able), and on demand (menu command
   with a spoken summary).
4. Every automatic behavior has an off switch, and off means off: no fetch,
   no probe, no "just checking".
5. Custom and saved stations are structurally incapable of being damaged by
   any catalog operation. Not "carefully avoided" - stored elsewhere.
6. The listener can always answer: how old is my catalog, what changed last
   time, and which sources are healthy.
7. **Cache everything that is legally allowed, and nothing that is not.**
   The standing directive (Jeff, 2026-08-15): every source whose license or
   terms permit local storage joins the catalog; every source whose terms bar
   it stays live-drill with a session cache only - and the boundary between
   the two is visible in the product, not buried in this document.
8. **The listener can always tell what is local and what is live** - per
   branch, in the UX, without noise (Section 6.5).

#### Non-goals (this program)

- No telemetry, no usage upload, no server of ours. All reconciliation is
  client-side against the sources' own endpoints.
- No recommendations engine. "Similar stations" and taste modeling are a
  later, separate conversation.
- No SHOUTcast dependency. The stance from 3.0 stands: opportunistic,
  optional, never load-bearing.
- No scraping of sources whose terms do not permit bulk retrieval. TuneIn's
  tree remains live-drill; Apple charts remain live; that is a compliance
  posture, not a technical gap.
- The libraries (Archive, LibriVox, Gutenberg, Apple Podcasts) are content
  catalogs, not station directories; they keep today's lazy + cached model.

### 4. Source classes - the load-bearing distinction

Every source gets exactly one class, declared in code, and the class decides
everything downstream: whether it is bundled, how it refreshes, what the
refresh may touch.

#### Class A - bundled and refreshed (the catalog proper)

Bulk retrieval is permitted and practical. Shipped in the seed, refreshed
live, served locally.

- Radio Browser (full export; countries/states/languages/tags/codecs axes,
  popular/trending rankings snapshotted for offline fallback)
- Xiph / Icecast directory (yp listing)
- SomaFM (channels.json)
- (iHeart was a candidate here; the terms read moved it to Class B
  permanently - see Section 2b.)
- NOAA wxindex, community M3U, networks, ACB, NFB, reading services (already
  bundled; they join the catalog store so one machine serves all of them)

#### Class B - live-drill (cached, never bundled)

Remote trees or terms-limited APIs. Today's behavior, unchanged:
`directory_cache` in front, lazy expansion. TuneIn, **iHeart (by policy -
its terms bar entering listings into a database or distributing them; see
Section 2b)**, Apple Podcasts, the libraries, free music
(Audius/Mixcloud/ccMixter), Wikidata, YouTube listings.

#### Class C - user-owned (protected, never refreshed)

Favorites, custom stations, My Servers, YouTube channels the listener added,
imported playlists. These live in their existing stores, are never written by
any catalog code path, and are overlaid at read time (Section 8).

### 5. Architecture

#### 5.1 The store: SQLite, not JSON

The catalog is a single SQLite database per profile:

    %APPDATA%\Quill\radio-catalog\catalog.db

Why SQLite over the house JSON pattern: measured, not asserted (Section 2b).
The full directory in SQLite answers an indexed browse query in **0.5 ms**;
the same data as JSON costs a 9-second, 217 MB load before the first answer.
The persistence rules hold in spirit via **generation files plus a pointer**:
refresh builds `catalog.<n>.db` completely, then atomically replaces a tiny
`CURRENT` pointer file naming it. Readers resolve the pointer on open. This
shape is forced by a measured Windows fact: `os.replace` over a database an
open connection holds raises PermissionError, so the classic stage-and-swap
of the .db itself cannot coexist with readers. Old generations are removed
once unreferenced (next launch at the latest). A crashed refresh leaves a
garbage numbered file and an untouched pointer - always consistent.

Crucially: **the catalog is derived data.** It can be deleted, rebuilt from
the seed, or discarded on schema change with zero loss, because nothing the
listener owns is in it. That single property removes the entire class of
migration risk that makes databases scary.

#### 5.2 Schema (DDL sketch)

    CREATE TABLE catalog_meta(
      key   TEXT PRIMARY KEY,       -- schema_version, seed_version,
      value TEXT NOT NULL           -- seed_built_at, imported_at, app_version
    );

    CREATE TABLE sources(
      id             TEXT PRIMARY KEY,   -- 'radio_browser', 'xiph', ...
      class          TEXT NOT NULL,      -- 'bundled' | 'live' | 'user'
      last_refresh   TEXT,               -- ISO UTC
      last_status    TEXT,               -- 'ok'|'stale'|'rate_limited'|'error'
      last_error     TEXT NOT NULL DEFAULT '',
      station_count  INTEGER NOT NULL DEFAULT 0,
      content_hash   TEXT NOT NULL DEFAULT ''   -- change detection
    );

    CREATE TABLE stations(
      key              TEXT PRIMARY KEY, -- canonical key, Section 5.4
      name             TEXT NOT NULL,
      stream_url       TEXT NOT NULL,
      homepage         TEXT NOT NULL DEFAULT '',
      country          TEXT NOT NULL DEFAULT '',
      state            TEXT NOT NULL DEFAULT '',
      language         TEXT NOT NULL DEFAULT '',
      tags             TEXT NOT NULL DEFAULT '',  -- normalized, comma-joined
      codec            TEXT NOT NULL DEFAULT '',
      bitrate          INTEGER NOT NULL DEFAULT 0,
      votes            INTEGER NOT NULL DEFAULT 0, -- ranking snapshot
      source_id        TEXT NOT NULL REFERENCES sources(id),
      source_record_id TEXT NOT NULL DEFAULT '',
      first_seen       TEXT NOT NULL,
      last_seen        TEXT NOT NULL,
      vanished_at      TEXT,             -- tombstone; Section 5.6
      extra            TEXT NOT NULL DEFAULT '{}'  -- source-specific JSON
    );
    CREATE INDEX idx_st_geo  ON stations(country, state);
    CREATE INDEX idx_st_lang ON stations(language);
    CREATE INDEX idx_st_src  ON stations(source_id);

    CREATE VIRTUAL TABLE stations_fts USING fts5(
      name, tags, country, language, content='stations', content_rowid='rowid'
    );

    CREATE TABLE merges(          -- provenance when two sources are one station
      canonical_key TEXT NOT NULL,
      member_key    TEXT NOT NULL,
      reason        TEXT NOT NULL,     -- 'same_url'|'radiodns'|'uuid'
      PRIMARY KEY(canonical_key, member_key)
    );

#### 5.3 New modules (house conventions; every one wx-free unless named ui/)

- `quill/core/radio/catalog/store.py` - open/query/atomic-swap/rebuild; the
  only module that touches SQLite.
- `quill/core/radio/catalog/keys.py` - canonical keying + URL normalization.
  Pure. **Must use the same key rule favorites already use**
  (`station_uuid or stream_url`) so overlay joins are exact.
- `quill/core/radio/catalog/merge.py` - cross-source dedupe + provenance.
  Pure functions over record lists; deterministic; heavily tested.
- `quill/core/radio/catalog/refresh.py` - orchestration: which sources are
  due, staggering, delta-vs-full, staging writes, swap. Fetchers injected so
  tests never touch the network.
- `quill/core/radio/catalog/summary.py` - the diff model and its spoken
  sentences. Pure.
- `quill/core/radio/catalog/seed.py` - locate the bundled seed, verify its
  hash, import to the profile on first run / app update.
- `quill/ui/radio/catalog_ui.py` - glue: minute-tick wiring, menu command,
  announcements, settings plumbing (host-taking functions, like
  `schedule_wake_ui`).
- `quill/ui/radio/catalog_summary_dialog.py` - the review dialog (house
  ListBox pattern; rows speak whole sentences).
- `scripts/build_radio_catalog.py` - the release-time seed builder.

Errors: `CatalogError(CodedError)` with `QUILL-RADIO-CATALOG-*` codes
(`-CORRUPT`, `-SEED-MISSING`, `-REFRESH-FAILED`, `-SWAP-FAILED`).

#### 5.4 Canonical keys and merge rules

Key precedence, first match wins:

1. Radio Browser `station_uuid` (stable, source-issued).
2. Normalized stream URL: lowercase scheme+host, strip default ports, strip
   known junk query params, keep path. One pure function in `keys.py`,
   shared with nothing rewritten - favorites' existing key logic is the
   reference behavior.
3. RadioDNS service identity, when `radiodns.py` resolves one - as a merge
   *link* between records, never as a primary key.

Merge policy (deliberately modest for Phase 1):

- Same key across sources -> one canonical row; the higher-trust source wins
  field-by-field only where the other is empty; all member identities kept in
  `merges` with a reason.
- **A shared stream URL alone never merges.** Measured: 7,135 URLs are shared
  by multiple distinct stations within Radio Browser alone (relays and
  network feeds). URL-based merging additionally requires a case-insensitive
  name match; anything less collapses real stations.
- Trust order: user (never merged, always overlay) > bundled curated (ACB,
  NFB, networks, reading services) > Radio Browser > Xiph > iHeart.
- Ambiguity (same name+country, different URLs) is NOT merged. Two rows and
  honesty beat one row and a guess. Fuzzy matching is Phase 4 material, if
  ever.

#### 5.5 The seed: building and shipping the whole directory

`scripts/build_radio_catalog.py`:

1. Runs the same Class-A fetchers the app uses (they are wx-free precisely so
   this is possible), against live endpoints, with polite pacing.
2. Normalizes, merges, writes a fresh `seed.db`.
3. Compresses with `lzma` (stdlib; no new dependency) to `seed.db.xz`,
   records SHA-256 + build date in a sidecar manifest.
4. Emits a size report and **fails the build if the seed exceeds budget**
   (Section 12) - a silently ballooning installer is a regression.

Wired into `standalone/radio/scripts/build_release.ps1` exactly like docs
rendering: a step before PyInstaller, with `-SkipCatalog` for dev builds, and
the seed staged into `quill/data/radio-catalog/`. Both editions carry it
(portable payload and shared runtime); the installer therefore works fully
offline on first run.

First-run import: `seed.py` extracts to staging, verifies the hash, swaps in.
App update with a newer seed: if the profile catalog's `seed_version` lineage
is older than the shipped seed, import the new seed and let the next live
refresh replay any newer deltas. Simple, and correct because the catalog is
derived data.

#### 5.6 The refresh engine

Layers, mirroring what shipped for scheduling elsewhere in the app:

- **Layer 0 - release build.** Every release ships a seed built that day.
- **Layer 1 - startup refresh** (setting: on by default, one checkbox to turn
  off). Runs on the task manager after the window is up, never blocking
  launch; skipped in Safe Mode; skipped when the catalog is younger than a
  floor (6 hours) so a restart loop never hammers anyone's API.
- **Layer 2 - periodic refresh** (setting: interval in hours, default 24;
  0 = off). Driven from the existing radio minute-tick - no new timer.
  Staggered per source (one source per tick window) so refresh is a trickle,
  not a burst.
- **Layer 3 - manual.** Station menu: "Update Station Catalog" (Ctrl+Alt+Shift+G) - refresh
  all due sources now, announce the summary, offer the review dialog. Also
  per-source refresh from the (Phase 3) catalog status view.
- **No opportunistic write-through (retired 2026-12-19, #3402).** An
  earlier draft had a fourth layer: a live Class-A fetch made anyway (a
  stream re-resolve, federated search) would upsert its slice into the
  catalog. It was built as a helper but never wired to any caller, and it
  has been removed rather than wired. Catalog freshness comes from the
  scheduled refresh (the startup and periodic refreshes, Layers 1 and 2;
  every 24 hours by default) and the manual "Update Station Catalog" (Ctrl+Alt+Shift+G)
  command (Layer 3); a live fetch never writes to the catalog. Class B
  results never enter it either - for TuneIn and iHeart that is a terms
  obligation (their listings may not be entered into a persistent
  database), and for the rest it keeps the rule simple enough to audit: the
  catalog contains Class A rows, only.

Mechanics:

- Delta where the source supports it (Radio Browser publishes change feeds);
  full fetch + `content_hash` comparison where it does not; a full fetch
  whose hash is unchanged writes nothing and counts as "no changes".
- All fetches through the existing `http_client` identity, respecting
  Retry-After, with per-source failure isolation: one source down = one
  source stale, never a failed refresh.
- **An empty answer from a previously populated source is an outage, not
  truth** (learned from Xiph serving a bare directory today): the fetch is
  recorded as failed, the catalog keeps what it has, and the source is
  marked stale with its age.
- Bulk fetches are parsed and upserted **per page** (10k rows), never as one
  whole-dump load - measured whole-dump peak was 217 MB; paging caps it in
  the tens.
- Removal is a tombstone (`vanished_at`), not a delete; rows vanish from
  browse immediately but are kept 14 days so a source hiccup that drops half
  its records for an afternoon does not thrash the catalog. After the grace
  window they are purged.
- **The browse-visibility rule extends to refresh:** a source the listener
  has hidden is not refreshed. Off means never contacted - same sentence,
  same guarantee.

#### 5.7 The read path: how browsing gets fast

No UI changes at all in Phase 1 - the speed appears under the existing
contract. Inside `browse_sources`, each Class-A handler gains a catalog-first
branch:

    countries      -> SELECT country, COUNT(*) ... GROUP BY country
    states         -> SELECT state ... WHERE country=?
    stations-by-X  -> indexed SELECT, ordered, instant
    genres/tags    -> SELECT from the normalized tag column
    popular        -> votes-ordered snapshot when offline; live when online
                      (rankings are the one thing that should stay live-first)

Fallback ladder per branch: catalog (if enabled and present) -> live fetch
(read-only: it never writes to the catalog, which the scheduled and manual
refreshes keep current) -> `directory_cache` stale tier -> the existing
honest empty-state messages. `last_error_was_network` semantics unchanged.

Find Stations gains an FTS lane: local matches appear instantly as the first
group, live-source groups append as they arrive - same UI, same source
column, no second surface. Search-as-you-type against FTS must stay under
30 ms.

#### 5.8 RadioDNS and identity enrichment, baked in

`core/radio/radiodns.py` and its approved `dnspython` dependency shipped in
3.0.0 and are underused. Under the catalog they stop being a live lookup and
become **build-time enrichment**:

- The seed builder joins Wikidata's axis data (which carries broadcast
  frequency and country - the inputs RadioDNS resolution needs) against the
  station rows, performs the SRV/CNAME resolution **once, at build time, on
  the build machine**, and writes the resolved service identities into an
  `identities` table. The app then merges by identity with a plain local
  join - zero DNS traffic from any listener's machine.
- Refresh re-resolves only rows whose inputs changed, on the same staggered
  cadence as everything else, and only when the catalog and refresh are
  enabled.
- Coverage honesty: this enriches the minority of stations that publish
  broadcast parameters. It is a merge-quality upgrade, not a feature the UI
  advertises; where it fires, two provider rows quietly become one, which is
  the whole point.
- RadioDNS **SPI service documents** (`SI.xml` - stations, logos, and stream
  links that broadcasters publish themselves, an open standard built for
  exactly this kind of consumption) are the natural next enrichment and are
  listed in Appendix A for adoption.

### 6. User-facing behavior

#### 6.1 Settings (all in RadioHistory + the Preferences dialog)

- `catalog_enabled` (default on) - master switch. Off restores today's
  behavior exactly: live browsing, `directory_cache`, nothing read from or
  written to the catalog, no refresh of any layer.
- `catalog_refresh_on_startup` (default on) - Layer 1 toggle.
- `catalog_refresh_hours` (default 24; 0 = off) - Layer 2 interval.
- Per-source participation is NOT a new setting: it is the existing Choose
  Browse Sources selection. One list, one rule, already shipped.

Checkbox copy follows the house voice, for example: "Keep the station catalog
updated automatically" / "Check for station updates when Quill Radio starts".

#### 6.2 The summary, spoken and reviewable

After any refresh (manual always; automatic only when something changed):

    "Station catalog updated. 174 new, 62 repaired streams, 431 details
    updated, 12 removed. Two sources could not be reached."

Whole words, counts first, sources-by-name only in the review dialog. The
dialog is the house ListBox pattern: one row per category, Enter expands to
the per-source detail, read-only, Escape closes. "No changes" is announced
for manual refresh and stays silent for automatic ones - an automatic process
that talks when nothing happened is noise.

#### 6.3 Status, on demand

View menu: "Station Catalog Status..." (Phase 3) - catalog age, station
count, per-source last-refresh and health, seed version, and three buttons:
Update Now, Update This Source, Rebuild From Shipped Snapshot.

#### 6.4 Offline and Safe Mode

- Offline: everything Class A browses and searches normally from the catalog;
  Class B branches show their existing could-not-reach messages. The app is
  never empty.
- Safe Mode: no refresh of any layer, ever. Reading the local catalog is
  permitted - it is local data, exactly like favorites.

#### 6.5 Telling the listener what is local and what is live

The directive: the cached/live boundary must be visible in the experience,
not just in this document. The rule for doing it without noise: **say it
where the listener is already reading detail, never on every row.**

- **The details panel** (already on every browse surface) gains one closing
  line per branch: *"Answers from your catalog, updated 2 hours ago."* or
  *"Asks the internet each time; nothing is stored."* Words, never a
  timestamp; the age is spoken the way Continue Listening speaks positions.
- **Choose Browse Sources** rows gain the same fact in their description -
  "On. LibriVox Audiobooks. Public-domain audiobooks, by chapter. Stored on
  this computer." versus "... Live from TuneIn." - so the place you decide
  about a source is the place you learn how it behaves.
- **Station Catalog Status** (6.3) is the complete answer: every source, its
  class in plain words ("stored and kept current" / "live only" / "yours"),
  its age, its health, and *why* a live-only source is live-only - one
  sentence each, "iHeart's terms do not allow storing its listings", because
  the honest reason reads better than an unexplained gap.
- **The magical touch, kept quiet:** the first time a branch answers from
  the catalog with the network down, one announcement - *"You are offline.
  Browsing from your catalog, updated this morning."* - once per session,
  never per branch. The app quietly being fine when the internet is not is
  the whole feature; one sentence is how it takes credit without bragging.
- Never a per-row badge, never a per-row suffix: 62,000 rows that each end
  in "cached" is 62,000 interruptions for a fact that belongs to the branch.

### 7. What "fast" means (budgets, enforced)

- Open catalog + first branch query: < 50 ms on the dev machine, enforced by
  a perf-marked test (RUN_PERF lane, like the existing budgets).
- FTS search keystroke: < 30 ms.
- Startup cost when refresh is off: zero added network, < 10 ms added CPU
  (open is lazy - the store opens on first browse, not on launch).
- Refresh memory: streaming parse, never a whole-directory list in RAM;
  peak budget 150 MB during a full Radio Browser import.
- UI thread: zero catalog I/O ever; store reads run on the task manager and
  return via the existing call-ui-safely path... with one exception: point
  reads under 5 ms (a single keyed SELECT) may run inline, measured, because
  a CallAfter round-trip would cost more than the read.

### 8. Protection of user stations (invariants, not intentions)

1. **Separate files.** User data stays in its existing stores. The catalog
   database contains zero user-owned rows. There is no code path from
   `catalog/refresh.py` to any user store - enforced by an import-boundary
   test (refresh modules may not import favorites/my_servers/youtube_channels
   stores).
2. **Overlay at read time.** When a browse row's canonical key matches a
   favorite, the favorite's name and edits win in display, and the row is
   marked saved. The catalog row is untouched.
3. **Vanish never cascades.** A station disappearing from a source never
   changes a favorite that points at it - favorites already serialize their
   own full station record, and that stays the rule.
4. **Rebuild is safe by construction.** "Rebuild From Shipped Snapshot"
   deletes only `radio-catalog/`. A test asserts the favorites, My Servers,
   YouTube channels, and schedule files are byte-identical across a rebuild.
5. **Imports are user data.** A playlist import lands in favorites (Class C),
   never in the catalog, so no refresh can ever "correct" it.
6. The existing timestamped favorites backups continue independently.

### 9. Accessibility requirements (gates, not aspirations)

- Every new dialog through `_show_modal_dialog` + `apply_modal_ids`; ListBox
  activation via `apply_listbox_activation` (GATE-13); rows speak state
  first; dialog and accessible-name inventories regenerated.
- Counts and ages in words ("about two hours old"), never bare timecodes.
- Automatic refresh announces only outcomes that changed something; manual
  refresh always answers.
- The empty/broken distinction survives: catalog-served branches still say
  "nothing in X" vs "X could not be reached" correctly, because the fallback
  ladder preserves the failure flags.

### 10. Compliance and egress

- Every new endpoint (bulk exports, delta feeds) gets a reviewed entry in the
  network egress audit before it is called.
- The seed builder runs at release time from the build machine - it is not
  app egress, but it is documented in the audit's build-tools section anyway.
- iHeart terms were read 2026-08-15 (Section 2b): Class B permanently;
  never seeded, never written through, live-drill with session caching only.
- TuneIn: policy unchanged - live-drill only, never bulk, never seeded.
- Attribution: sources that request credit (Radio Browser) get it in the
  About/docs, and provenance is visible per-station in the details panel.

### 11. Failure handling (the degradation matrix)

| Failure | Behavior |
| --- | --- |
| Catalog file corrupt | Coded error logged once; auto-rebuild from seed; browse falls to live for that session; one calm announcement |
| Seed missing/hash mismatch (tampered or truncated install) | Catalog disabled with a status message; live browsing unaffected; never import an unverified seed |
| One source down during refresh | Source marked stale with its age; every other source refreshes; summary names it |
| Rate limited | Honor Retry-After; back off that source for the day; count it in the summary as "waiting", not "failed" |
| Disk full mid-refresh | Staging write fails; swap never happens; existing catalog intact; announced once |
| Refresh interrupted (sleep, shutdown) | Staging discarded on next start; catalog is whatever was last swapped in - always consistent |

### 12. Packaging and size budget

- Seed budget: **10 MB compressed, hard-failed in the build** if exceeded.
  Measured (Section 2b): the full 62,377-station Radio Browser catalog with
  FTS compresses to **6.4 MB**; SomaFM is noise; Xiph is currently empty;
  iHeart is out by policy. The realistic seed is roughly 7 MB - the budget
  has a comfortable third in reserve.
- If the measured seed lands over budget: split the seed and move the bulk to
  the existing assets-on-demand release mechanism (the pattern speech engines
  already use), keeping a minimal in-package seed (curated sources + top-N
  per country) so first-launch is still complete-feeling offline.
- The catalog directory is excluded from any sync mechanism (it is derived,
  per-machine data, same reasoning as `local_paths`).

### 13. Testing strategy

- Pure units: keys (URL normalization table-driven), merge (every rule and
  every refusal-to-merge), summary sentences, due/stagger arithmetic with an
  injected clock.
- Store: tmp-dir SQLite round-trips; swap atomicity (kill between stage and
  swap -> old catalog intact); tombstone grace; FTS query shapes.
- Refresh: fake fetchers (success/empty/hash-unchanged/rate-limited/raise);
  assert per-source isolation and that a hidden source is never fetched.
- Read-path parity: for each converted branch, catalog-served rows ==
  live-served rows for the same fixture data (shape and ordering), so the UI
  cannot tell which path answered.
- Invariant tests from Section 8 (import boundary, rebuild byte-identity).
- Perf lane: the 50 ms / 30 ms budgets as RUN_PERF tests.
- The conftest real-profile write guard already protects the developer's own
  catalog during all of this.

### 14. Phased delivery (PR-sized, in order)

#### Phase 0 - measure before promising - DONE 2026-08-15

Findings are Section 2b; the prototype lives in `local/catalog-proto/`
(fetchers, the built 26 MB catalog, the 6.4 MB seed, the benchmark scripts).
Outcomes folded into this document: 10 MB seed budget, pointer-based swap,
URL-merge tightening, empty-source outage rule, per-page refresh parsing,
the `(country, votes DESC)` covering index, and mandatory pagination for the
Radio Browser dump. The iHeart terms read closed Phase 0 entirely: iHeart is
Class B by policy (Section 2b). Nothing remains open in this phase.

#### Phase 1 - the catalog exists and browsing is instant (2-3 PRs)

1. `catalog/` core: store, keys, merge, seed import, coded errors + tests.
2. Seed builder script + release-script wiring + size gate + egress entries.
3. Catalog-first read path for Radio Browser axes, Xiph, SomaFM (+ iHeart if
   cleared), behind `catalog_enabled`; parity + perf tests; the master
   checkbox in Preferences.

Exit criteria: fresh install, network cable pulled, every Class-A branch
browses instantly; suite green; installer size within budget.

#### Phase 2 - it stays fresh, and says so (2 PRs)

4. Refresh engine: startup toggle, interval, staggering, tombstones;
   the two new Preferences checkboxes; minute-tick wiring. (Write-through
   was planned here and retired in 2026-12, #3402: freshness comes from the
   24-hour scheduled refresh and "Update Station Catalog" (Ctrl+Alt+Shift+G).)
5. "Update Station Catalog" (Ctrl+Alt+Shift+G) command, summary model, spoken summary,
   review dialog; inventories regenerated.

Exit criteria: John's machine can sit for a week and the catalog is current;
turning both toggles off produces zero background requests (verified by the
egress-silent test lane).

#### Phase 3 - visibility, search, and the adopted extensions (2-3 PRs)

6. FTS lane in Find Stations (instant local group first).
7. Catalog Status view: age, health, per-source refresh, rebuild button;
   "what's new since last update" as a browse branch that reads the diff;
   the cached-vs-live UX of Section 6.5 (details-panel line, Choose Browse
   Sources descriptions, the once-per-session offline sentence).
8. **The library seed (Class A2, adopted, then replaced in 4.0):** Gutenberg
   audio seeded and served locally. Since 4.0.0 the Gutenberg list is no longer
   seeded: it is downloaded on request (section 33). LibriVox measured out of the v1 seed (see the delivery
   log: 194,501 section rows = 60 MB against the whole 10 MB budget); its
   branches stay live, and seeding it behind a compact section format is
   the named follow-up.
9. **RadioDNS enrichment at build time** (5.8): the identities table and the
   Wikidata frequency join in the seed builder.

#### Phase 4 - explicitly deferred until the above is proven (not in 4.0)

- FMSTREAM as a new Class-A source (terms check first).
- RadioDNS-driven merge links in the merge engine.
- Trust badges in station details; "most improved"; nearby/local mix.
- Fuzzy dedupe. Only with a corpus of real duplicates to test against.

### 15. Risks

| Risk | Mitigation |
| --- | --- |
| Seed bloats the installers | Hard size gate in the build; assets-on-demand split ready as the relief valve |
| A source changes its export format | Per-source isolation + hash short-circuit; worst case one stale source, never a broken app |
| SQLite on network/portable drives misbehaves with WAL | Portable edition detection already exists; fall back to journal mode DELETE on portable media; swap semantics unchanged |
| Merge collapses two real stations into one | Refusal-to-merge on ambiguity; provenance table makes any merge inspectable and reversible on rebuild |
| Scope creep toward the delight features before the engine is solid | Phase gates above; Phase 4 items are named and parked, not smuggled |

### 16. Open questions for Jeff (asked 2026-08-15)

1. (Closed 2026-08-15: iHeart terms read; Class B permanently. See 2b.)
2. Default periodic interval: 24 hours is proposed; 12 felt eager for a
   directory that changes slowly. Preference?
3. Should popular/trending fall back to the snapshot when offline (proposed:
   yes, labeled "as of <age>"), or hide rather than show stale rankings?
4. Seed in both editions, or portable-only with the installer relying on
   first-run refresh? (Proposed: both; offline-first is the story.)

### Appendix A - freely available sources for Jeff to consider

Filtered hard by the standing rule: **if hoops are required - keys,
registrations, partner agreements, terms that bar storage - forget it.**
Everything below was checked on 2026-08-15; the two marked *verified live*
were fetched and measured today.

#### Include - no hoops, storage permitted

- **laut.fm** (*verified live*): open keyless JSON API, `api.laut.fm` -
  measured today at **15,956 stations, 36.8 MB, one request, no key**.
  German community/web-radio platform; API is explicitly public. A genuine
  Class A candidate on Radio Browser's scale, with unusually clean metadata.
  Effort: one adapter, one seed table. The strongest add on this list.
- **RadioDNS SPI documents (SI.xml)**: broadcasters self-publish station
  lists, logos, and stream links in an open standard *designed* to be
  consumed and cached. No key, no agreement - the standard exists so clients
  do exactly this. Effort: an SPI parser plus the 5.8 enrichment hook.
  Coverage is broadcaster-by-broadcaster (strong in Europe), so it enriches
  rather than fills the tree.
- **Openverse audio** (WordPress Foundation): CC-licensed audio catalog with
  an open anonymous API (rate-limited, keyless at the tier the app would
  use). A library-shelf source rather than radio; every record carries its
  license, which fits the ccMixter licence-travels-with-the-file pattern.
  Effort: moderate; consider only if a "CC music shelf" is wanted.

#### Consider with one caution each

- **FMSTREAM (fmstream.org)**: **ignored for now (Jeff, 2026-08-15).**
  Large directory, no API, terms silent rather than permissive - and silent
  is not yes. Revisit only with a clear answer from the maintainer.
- **Podcast Index** (*verified live*): the full database is a genuinely
  free, keyless public download - measured today at **1.8 GB** - but the
  size makes it an on-demand asset at best (the assets-v1 pattern), never a
  seed, and Cast is its natural home rather than Radio. Parked unless the
  Radio/Cast boundary changes.
- **Environment Canada Weatheradio**: the NOAA-shape counterpart for Canada;
  public data, but the internet re-streams are third-party and would need
  the same feed-by-feed vetting `wxindex` did for NOAA. Effort: a wxindex
  sibling; worth it if Canadian listeners ask.
- **Lit2Go** (University of South Florida): free public-domain audiobooks
  with attribution terms; no API, so ingestion is page-walking - modest
  hoops, honest ones. Only worth it if the A2 shelf proves popular.

#### Excluded by the no-hoops rule - listed so the reasoning is visible

- **Jamendo** (free but mandatory API key), **Free Music Archive** (API
  discontinued; terms of the successor unclear), **radio.garden**
  (unofficial API, terms not open), **Dirble** (dead), **vTuner/Streema/
  radio-locator** (commercial/proprietary), **SHOUTcast** (partner-gated;
  the 3.0 stance stands), **BBC and public-broadcaster direct streams**
  (geo/terms per broadcaster; RadioDNS SPI is the legitimate path to the
  same stations).

### Delivery log

- 2026-08-15: Phases 1-3 built in one pass on `feat/station-catalog`:
  `quill/core/radio/catalog/` (store with pointer-swapped generations, keys,
  refresh with the empty-guard and tombstones, seed import, spoken
  summaries, the read path), the `browse()` chokepoint integration, the
  Find Stations instant lane, three Preferences (master switch, startup
  check, interval defaulting 24 hours), Station > Update Station Catalog,
  View > Station Catalog Status (the complete cached-versus-live answer),
  the once-per-session offline sentence, the seed builder with its hard
  10 MB gate wired into the release script, the Gutenberg audio shelf (no
  longer seeded since 4.0.0; section 33), and 17 core tests pinning every measured rule.
- **LibriVox is not in the v1 seed - the budget gate said so.** The full
  shelf built: 8,978+ books carrying 194,501 section rows, a 70.3 MB
  database compressing to 11.8 MB - over the 10 MB gate on chapter listings
  alone (their API also caps `extended=1` pages at 800; `fetch_book_page`
  uses 500 and stays for the follow-up). Decision: LibriVox branches keep
  answering live exactly as 3.0 served them; seeding them behind a compact
  section format is the named follow-up. The Status view says so honestly.
- **Found while wiring Layer 1:** the startup refresh never fired in a
  public-shaped run because the editor's `core.radio` release gate (#1347)
  also killed `_init_radio`'s active block inside Quill Radio itself -
  scheduler, wake task, missed reports, palette included. Fixed via
  `FeatureManager.grant_product_features` (the app claims its own feature at
  startup; in-memory, safety locks still apply), same treatment for Quill
  Cast. The catalog's startup import is verified end-to-end in a real app
  loop: seed imported, `CURRENT` + generation present, age 0.
- FMSTREAM: ignored for now (Jeff, 2026-08-15).

### 17. Decision log

- 2026-08-15 (directive): cache-everything-legal adopted as Goal 7; Class A2
  (LibriVox + Gutenberg audio) promoted from parked to Phase 3; Wikidata
  becomes a seeded CC0 enrichment table; cached-vs-live made a first-class
  UX requirement (6.5); RadioDNS moved from live lookup to build-time
  enrichment (5.8); Xiph default_on=False executed same day (PR #1401);
  Appendix A added with verified candidates (laut.fm 15,956 stations
  keyless; Podcast Index dump 1.8 GB, parked on size) and the no-hoops
  exclusion list.
- 2026-08-15 (sweep): every source measured (table in 2b). LibriVox and
  Gutenberg audio identified as Class A2 library-seed candidates for Phase 4
  (~22-24k + 1,124 records, est. 3-4 MB compressed); Internet Archive
  confirmed live-drill by the numbers (collections to 522k items). Xiph ruled
  intermittent, not dead: kept with a release-cut tripwire (auto-hide via
  `default_on=False` while empty; removal only after sixty dead days).
- 2026-08-15 (latest): iHeart Terms of Use read (updated 2025-03-12).
  Section 23's "enter into a database... distribute" bars seeding or
  persisting iHeart listings; iHeart set to Class B permanently, and Layer 4
  write-through narrowed to Class A sources only so the catalog database
  provably contains nothing terms-encumbered. (Layer 4 was later retired
  outright, 2026-12-19, #3402: it never had a caller.)
- 2026-08-15 (later, from the prototype): swap design changed to generation
  files plus a pointer after `os.replace` over an open database failed on
  Windows; seed budget halved to 10 MB on a measured 6.4 MB; URL-only merging
  rejected on measured evidence (7,135 shared URLs); empty-source outage rule
  added after finding the live Xiph directory empty; the JSON store
  alternative rejected with measurements (9 s and 217 MB versus 0.5 ms).
- 2026-08-15: SQLite chosen over sharded JSON for the catalog store; derived-
  data principle adopted (rebuildable, never authoritative for user data);
  TuneIn confirmed excluded from bulk; user-data protection expressed as
  import-boundary + byte-identity tests rather than code review vigilance;
  the earlier rubber-duck note this file held is superseded by this plan
  (its delight items live in Phase 4, its "what not to do" list is absorbed
  into Non-goals and Invariants).

## 12. Parity with the sibling app (3.0.0)

Four gaps, all of the same shape: something QUILL Cast could do for a podcast
that Quill Radio could not do for a station, in an app the same person uses for
the same job an hour apart. None of them is a new idea. What each one needed was
a decision about *where the shared code is born*.

### 12.1 The rule about shared code

New shared modules under `quill/core/` are written as **new code Radio
consumes**, and Cast migrates onto them on its own release schedule. That buys
one release of duplication in exchange for a Radio branch whose blast radius
stops at Radio -- the alternative, extracting from Cast first, puts a Cast
regression inside Radio's release window with no Cast release to catch it.

Two such modules exist now, and Cast has since migrated onto both:

- `core/quick_actions.py` -- the record, the ordering, the repair that keeps an
  order saved by another build usable, and the store, with the filename passed
  in. `DIRECT_KEY_COUNT = 9` lives here, so Ctrl+3 is the third action of
  whichever list has focus **in both apps**.
- `core/media_stats.py` -- the session record, the retention window, the period
  summaries, the per-key totals and the CSV, with the store filename and the
  retention default passed in.

`quill/ui/media/quick_actions_dialog.py` is the shared reorder window; each app
supplies its own catalogue and labels.

Cast's `core/podcasts/stats.py` keeps **its own on-disk shape** deliberately. It
has been accumulating real listening history since 1.1.0 under its own field
names; rewriting that to the shared record's spelling would gain tidiness and
risk somebody's history, for a file nobody can recompute. What was genuinely
duplicated -- the period table and the way a duration is spoken -- now comes
from the shared module, so "this week" cannot come to mean two different weeks
in two apps a listener compares.

### 12.2 Quick Actions (R1)

Two lists -- station actions and browse folder actions -- each ordering the
Browse Stations right-click menu, with **Move to Top** to put one first.
*Revised for 3.0.0:* the order governs the menu only. Enter keeps its fixed
meaning and there are no Ctrl+1..9 direct keys in Radio; the recording list
was removed because nothing read it.

The catalogue's ids **are** `row_actions`' own ids, verbatim, and a test fails
the build if Radio's catalogue ever offers one no row menu builds. An action a
listener can put first and then never reach is a preference that silently does
nothing.

The preference **orders what a row already offers and never adds to it**. A
station already in Favorites offers Remove and not Add; a live stream offers no
Download. Ranking Download first means Download is first on the rows that have
it.

### 12.3 Listening statistics (R2)

Keyed the way `favorites.py` keys a station, so the totals and the favorites
list are talking about the same thing and a renamed favorite does not fork into
two rows. The network travels alongside as the group, because "four hours of ACB
Media" is a fact about a network no per-station row can add up.

Radio gets **its own dialog** rather than Cast's with rows suppressed:
suppression means editing a Cast dialog to serve Radio, which is the dependency
12.1 exists to avoid, and the suppressed version is more code than the honest
one because every hidden row is a condition.

Two rules about what counts:

- **Time counts only while audio is coming out.** Not connecting, not buffering
  through dead air, not paused, not stopped overnight. A statistics window that
  counts any of those is worse than none, because it is confidently wrong about
  the only number it exists to report.
- **Under ten seconds is not a session.** Skipping past a station in a list is
  not listening, and a log full of three-second samples makes every per-station
  total a lie.

Speed and silence-trimming are **omitted**, not zeroed: neither means anything
for a live broadcast.

### 12.4 The Cast handoff (R3)

Episode rows gain Play Next, Add to Queue and Send to Inbox, carried in
`radio-actions.json` -- **a second file, not a field on the existing one**.

This is a forward-compatibility decision with a verified failure behind it.
`radio_listens._read` keeps any record carrying a non-empty `audio` key, and
`merge_radio_listens` consumes every record it can match, writing only unmatched
ones back. A record written by a new Radio as an `action` field on the listens
record and read by an **already-installed** Cast is matched, does nothing, and
is then deleted -- losing the queue intent silently. That is the common case,
not an edge one, because Radio ships first and every Cast in the field is the
old one. A file an old Cast never opens leaves the backlog intact.

### 12.5 Favorites folders, and chapters (R4, A3)

A favorites folder gains Play All, Shuffle and Export. Playing one leaves a
queue behind that Next and Previous walk, because a live station never ends and
there is nothing for a sequential playlist to advance on. Shuffle is a fixed
permutation, so Previous retraces it. The ends of a folder are announced rather
than wrapped.

Chapters: Radio **reads** and never computes. The file's own frames first, then
the result QUILL Cast left in the shared inference cache -- so work done once in
Cast is available in Radio without doing it twice. Radio is the lite app and is
not gaining a speech engine to answer a question its sibling has already
answered. Where a local file exists, the list offers **Preview This Mark**: ten
seconds either side of the boundary, through its own player, without moving the
listener's place. Both sides, because the question is whether the programme
turns there, and that needs the end of what came before.


## 13. The columns are the sentence (3.0.0)

A report list is read out one column at a time. That makes the column set of a
list not a display preference but a **speech** setting: whoever chose the columns
chose what a listener hears on every row of a list they arrow through hundreds of
times a day. Quill Radio made that choice once, in code, for everybody --
somebody who never leaves one country heard a country on all sixty thousand rows,
and somebody who browses by network heard the source last.

**View > Choose Columns...** (Ctrl+Alt+Shift+C) hands the choice over, for Find
Stations results and for the Recordings list.

### 13.1 Four properties, each ruling out a failure

- **Hidden is absent, not last.** A screen reader speaks every column a report
  list is given. Pushing an unwanted column to the end therefore does not stop it
  being read -- it only makes it the last thing said. Order and visibility are
  two separate answers rather than one list with the unwanted part at the bottom,
  and hiding a column means the column is not built at all.
- **A hidden column keeps its place.** Visibility does not disturb the order, so
  a column hidden for a week and shown again returns to where it was rather than
  to the end. The alternative asks somebody to re-do a reordering they already
  did.
- **One column per surface is pinned.** The station's name, the recording's name.
  A row with nothing to identify it is a row nobody can act on, and a preference
  that can produce one is a preference that can break the app. The refusal is
  spoken with its reason rather than shipped as a disabled button, because "no"
  without "why" is the less useful half of the answer.
- **Repair on read, always.** A layout saved by a later build can name columns
  this one has never heard of; one saved by an earlier build is missing
  everything added since. Unknown ids are dropped and missing ones appended in
  their shipped position, so an upgrade, a downgrade, or a settings file carried
  from another machine can never leave somebody in front of a list that reads
  nothing.

### 13.2 The window

Two lists -- **Shown, in the order they are read** and **Hidden** -- with Move
Up / Move Down and Hide / Show, never checkboxes inside a list. That is the same
rule Quick Actions follows and for the same reason: a checkbox in a list is a
state a screen reader has to be asked for, while a list position is a place you
land on, and the announcement after a move says where you are now.

Under the lists, one line reads out **exactly what a row will say**,
comma-separated, because that is how a screen reader runs a report row's cells
together. It is the announcement rather than a picture of it, so somebody
deciding whether to hide Country can hear the answer before pressing OK.

### 13.3 What is offered but not shown

A default list that says everything says nothing, so the catalogue holds more
than the default shows. Find Stations adds **Language**, **Genres**,
**Popularity** and **Bitrate**; Recordings adds **Length** -- blank wherever the
`minutes` a capture carries is a disk-safety cap rather than a length somebody
chose, because announcing a cap as a plan states an intention nobody expressed.
`tests/unit/core/radio/test_radio_list_columns.py` fails the build if the
catalogue offers a column no fill site produces: a column somebody can switch on
and then hear nothing from is worse than one that was never offered.

### 13.4 Shared, deliberately

The machinery (`core/media/list_columns.py`, `ui/media/list_columns_dialog.py`,
`ui/media/list_columns_view.py`) is shared with QUILL Cast, which gets the same
window on its own catalogue. Quick Actions, listening statistics and folder
actions each had to be *ported* between the two apps after being built twice;
this one was built shared on the first day. Each app keeps its own store file,
because the two catalogues have no ids in common and a shared file would mean
each app's repair pass silently discarding the other's layout.

**Not built, deliberately:** per-column widths as a saved preference (the list
control already lets somebody drag a column and Windows remembers nothing about
it, which is the existing behaviour and not a regression), and a universal
version of this across every list in QUILL -- named as the next step rather than
done here, because the two apps a listener uses for the same job an hour apart
are where the inconsistency actually hurt.

## 14. F1 answers everywhere: the context-help system (2026-08-23)

**Requirement.** Press F1 on any control, in any Quill Radio window, and a
help window opens carrying two things, read by a screen reader in one pass:
the purpose of the window you are standing in, then the purpose of the control
under focus and how to drive its kind. The display is a read-only, multi-line
text field -- reviewable by character, copyable -- with Escape returning focus
exactly where it was. This models the QUILL editor's F1 experience; the two
apps share the same help window class so they read identically.

**Where the words live.** Three layers compose, and each has one home:

1. **Surface purposes** -- one authored paragraph per window title, in
   `quill/core/radio/surface_help.py` (`PURPOSES`, with `PREFIX_PURPOSES` for
   live titles like "Now Playing: WQXR"). Keyed by window title because the
   title is the identity a window already announces, the raise-if-open guards
   already key on it, and it is what a listener quotes in a bug report.
2. **Control help** -- `SetHelpText` beside the control it describes, in the
   surface's own module. Where none is authored, the control's accessible
   name stands in -- in this app the names are already teaching sentences
   ("Reload the highlighted source from the internet").
3. **Role usage** -- one sentence per control kind ("A tree: Up and Down move
   between rows, Right expands...") from `surface_help.role_usage`, so even a
   bare control teaches its keyboard.

**Wiring is inherited, not per-dialog.** `quill/ui/dialog_contract.py` binds
F1 on every window that passes through its two show paths -- which, by the
existing dialog gate, is every window -- whenever an app has registered a
handler via `set_context_help_handler`. Quill Radio registers at startup
(`quill/ui/radio/context_help.activate()`), which also installs
`wx.SimpleHelpProvider`: without a provider, `SetHelpText` silently stores
nothing (measured), so every help text in the codebase was dead until this.
The main window binds F1 directly and carries **Help > What Is This? (F1)**;
the User Guide moved to **Ctrl+F1** (QUILL's convention) and the PRD to
**Ctrl+Alt+F1**.

**The gate (GATE-RADIO-HELP).** `quill/tools/radio_help_audit.py`, enforced by
`tests/unit/tools/test_radio_help_audit.py`:

- every `wx.Frame`/`wx.Dialog` title constructed in the radio UI must resolve
  to a purpose (`surface_help.is_known_title`); titles are resolved from
  literals, f-string prefixes, module constants, `title=` parameter defaults
  and `self._title` assignments, with a reasoned exemption list for the rest;
- every helpable-control construction site carries one status in the
  committed inventory (`tests/unit/ui/fixtures/radio_help_inventory.json`):
  `helped` (authors `SetHelpText` inline -- auto-verified), `named-help` (its
  accessible name is the teaching sentence), `help-elsewhere`, or `opt-out`.
  A brand-new site is `missing` until a human authors help or classifies it,
  and `missing` fails the build -- **new features must ship their help**;
- the wiring itself is pinned as source, so a refactor cannot silently ship
  an app in which no window answers F1.

Regenerate the inventory with `python -m quill.tools.radio_help_audit --write`
and review the diff; the tool run also prints title violations and missing
sites directly.

## 15. What both listening apps owe a listener (2026-08-24)

Eleven requirements that arrived together because most of them are **one
answer shared between Quill Radio and QUILL Cast** rather than two answers
that happen to agree today. Where a section below says "shared", the store,
the module and the wording are literally one thing, and a change to either
app changes both.

### 15.1 Nothing is a dead end

**Requirement.** A command that cannot run says *why*, at the moment somebody
asks for it.

This family dims a great deal on purpose: Mark All as Played with nothing
unheard is a **state of a verb the row owns**, which is exactly why it dims
rather than vanishing -- a verb that comes and goes teaches nobody anything.
But a screen reader says "dimmed" and stops, and the item itself said nothing
about what would un-dim it. That is a dead end you cannot see around.

Every dimmed action now carries a `reason`: one lower-case clause naming the
condition, with a count wherever a count makes it concrete.

- **Where it lives.** `quill/core/dimmed_reason.py` -- shared vocabulary, so
  the two apps say the same thing. `RowAction` (Radio) and `ResolvedAction`
  (Cast) carry the reason beside the label, in the same wx-free table.
- **Where it is spent.** The context menu's help string; the Quick Action
  direct keys (Ctrl+1..Ctrl+9, QUILL Cast only since Radio's were retired in 3.0.0), which used to answer "that Quick Action is not
  available"; and the command palette, through the registry's availability
  probe (`quill/ui/app_availability.py`) that every shell app now installs.
- **Wording.** Lower case, no trailing stop (`explain()` supplies both), state
  the condition rather than the fix, and prefer a count to an adjective:
  "nothing to download, all 40 are already here" answers a question "nothing
  to download" leaves open.
- **Enforced.** `tests/unit/ui/test_dimmed_action_reasons.py`: an action built
  with a conditional `enabled=` and no `reason` fails the build.

### 15.2 One step of undo, in preference to a prompt on every verb

**Requirement.** The last destructive action can be taken back, once, and the
offer is spoken.

A confirmation prompt is the cheap answer and a poor one: it costs a keystroke
and a sentence *every single time*, including the nine hundred times the
listener meant it, and it still cannot help the one time the wrong row was
focused. One step of undo is cheaper than a prompt on every verb and kinder
than either.

- **Scope.** Unsubscribe, Remove All Episodes, Remove All Downloads, Mark All
  as Played, Delete Recording -- in both apps.
- **One slot, not a stack** (`quill/core/undo_last.py`). Remembering displaces;
  taking empties. A listener who has to remember how many times to press
  Ctrl+Z has been given a puzzle, not an undo.
- **Deleted files are moved aside, not unlinked.** `hold_files` puts them in a
  holding folder that only ever contains the one undoable step; the slot's
  disposer empties it when the step is displaced. Ctrl+Z restores the bytes,
  not the intention to fetch them again. No new dependency and no recycle-bin
  round trip.
- **Retention deletions are caught too.** `capturing_deletes()` installs a hook
  on `core/podcasts/retention.py` for the duration of one verb, so
  delete-after-play, keep-last-N and the storage cap are held with the rest.
- **It says what it cannot bring back.** A private feed's stored password is
  deleted by design when you unsubscribe; the offer says so in the same breath.
- **QUILL itself never activates.** Its Ctrl+Z is the editor's, and
  `hold_or_delete` deletes outright without a slot -- so no bytes are ever held
  aside for a slot nobody can reach.
- **The offer is spoken.** Every undoable verb ends its announcement with
  "Ctrl+Z undoes this": an undo you do not know about is not an undo.

### 15.3 A verb that touches many rows says how many

**Requirement.** Every action on more than one row ends by announcing exact
eligible / done / skipped counts, with the skipped *reason* beside the number.

"Removed downloads" tells a listener who cannot see the list neither how many
files went nor whether the ones it could not touch were mentioned.

- `quill/core/counted.py` is the shared vocabulary; nothing eligible is a
  sentence of its own that says *why*, and failures are never folded into
  skipped (a file that could not be deleted and a file deliberately kept are
  different news).
- **GATE-BULK-COUNT** (`quill/tools/bulk_count_audit.py`) covers every
  bulk-named function in both apps, each classified `counted` /
  `counts-elsewhere` / `no-announce`; a new one that announces no count fails
  the build. Silent truncation is a failure too: a verb that caps its work
  says what it deferred.

### 15.4 A failure that was spoken once still exists

**Requirement.** Feeds, downloads, recordings and streams that fail are
written down, with reason, time and a way to try again.

Announcements are transient by design, which is right until the sentence you
needed went past while you were in another window. That was the one place this
family was **not** screen-reader-first: a sighted listener still had a list to
scroll back through and a listener who missed the speech had nothing at all.

- `quill/core/problem_log.py`: bounded (200), newest-first, local, and shared
  by both apps. Consecutive identical failures collapse onto one row's
  timestamp, so a feed checked every fifteen minutes cannot fill the window by
  itself -- but a *different* reason is a different fact and gets its own row.
- **Retry is registered by kind, not stored as a closure**, because the log
  outlives the session that wrote it: a row from last Tuesday must be
  retryable by today's handler. A kind nothing claims simply has no Retry, and
  the button says so rather than pretending.
- **Never carries a credential.** Copy All is meant for a bug report.

### 15.5 Quiet hours, and the line they must not cross

**Requirement.** One window, shared by both apps, in which the apps stop
speaking *on their own*.

**Unprompted is the whole distinction, and it is a hard rule.** Quiet hours
must never silence the answer to a keypress: a listener who presses Play at
three in the morning is entitled to hear what is playing, because they asked.
What is held back is speech nobody asked for -- check ticks, new-episode
notices, download notices, reminders. This is why the implementation is a
small vocabulary of *kinds* each call site opts into
(`quill/core/quiet_hours.py`) rather than a gate around `_announce`: a gate
would silence replies as well, and no amount of care at the call sites would
make that safe.

- `Kind.URGENT` is never held back. A recording that failed at 3 a.m. is
  exactly the thing somebody set an alarm-clock radio for, and an app that
  swallowed it to be polite would have chosen the wrong side.
- Windows wrap past midnight (22:00-07:00 is the ordinary case), and a
  zero-length window means *nothing* rather than everything.
- One explicit override: reminders may be let through, since an alarm clock is
  a reason to set one.
- The readout says what the setting does **not** do -- feeds are still checked,
  downloads still run -- because "quiet hours" invites exactly those two
  misreadings.
- This is most of the machinery the Reminders feature needs for Do Not Disturb.

### 15.6 The setup is portable, and says what it is not carrying

**Requirement.** One file carries everything this machine has been taught, out
and back in.

OPML moves subscriptions and nothing else -- which is to say it moves the part
that was easy to standardise and leaves the part somebody actually built.

- A `.quillsetup` is an ordinary ZIP with a readable manifest, over a
  **declared inventory** (`quill/core/setup_transfer.py`) of 17 stores. Not a
  sweep of the data folder: a sweep would eventually carry a cache, a lock
  file, or a credential nobody meant to move.
- **No secrets, ever**, and the report says so rather than leaving somebody to
  discover it. A test enforces that no secret store is in the inventory, and
  import refuses to write any file the inventory does not name -- a setup file
  is not a way to drop an arbitrary file into somebody's data folder.
- **Import replaces, and says so first.** Merging two libraries is a different
  feature with different questions; pretending otherwise would be the
  expensive kind of kindness.

### 15.7 A place is a place, whichever app you were in

**Requirement.** An episode started in one app picks up in the other, on this
machine, at the position the listener last decided on.

Listening Places already defined *what a place is* between devices. What was
missing was one shared local store and the write on pause -- Radio never wrote
a position when you paused at all, so its handoff to Cast reported wherever
you had last pressed Stop.

- **Last write wins, not furthest wins** -- the rule `position_sync` already
  states for cross-device sync, for the same reason. Somebody who skipped to
  the outro to check something and went back to the middle has *decided* the
  middle is where they are; an app that dragged them forward again would be
  overruling them with arithmetic.
- **A finish is sticky.** "Finished" and "at 0:00" are the same stored state,
  so reading a newer zero as "start again" would undo a completion every time.
- **The jump is explained.** A cross-app resume says which app the place came
  from; a jump nobody explained is indistinguishable from a bug. Resuming
  where you left off in the app you left off in stays silent, because that is
  the ordinary behaviour and does not need narrating.

### 15.8 Adding something you already have

**Requirement.** Say so, name it, and move to the row that already exists.

The reason anybody adds a thing twice is that they could not find the first
one, so a refusal that leaves the cursor where it was answers the wrong
question. The root cause on the Radio side was a store that answered `None`
whether or not it had added anything, so every caller announced success over
nothing happening.

### 15.9 Find an episode inside one show

**Requirement.** Search the episodes of the show you are on, over **titles and
descriptions**, composing with the state filter and the sort, announcing the
match count on submit.

Between "filter by state" and a cross-library search there was nothing, so
*which episode of this show was the one about the harbour* had no answer but
arrowing two hundred rows. Descriptions are in scope because a show that
numbers its episodes and puts the subject in the notes -- most interview
podcasts -- is precisely where a title-only search finds nothing.

- **It narrows, it does not replace.** The query is applied inside the filter
  step, after the state filter and before the sort, so all three compose.
- **Typing is silent; Enter counts.** A per-keystroke announcement talks over
  the typing. No matches says what was searched and that a filter above may be
  the reason, rather than announcing a bare zero.

### 15.10 Timeline verbs mean the same thing in both players

**Requirement.** One parser and one dialog for "go to this position", and one
key for Skip Silence.

- `1:02:03`, `62:03` and `3723` are the same moment in both apps. They were
  not: two parsers disagreed, and Cast's jump existed only on a Winamp letter
  key -- which means it existed for whoever had those keys on and knew about
  them, and for nobody else.
- Skip Silence is a transport verb in both, on the same key, because the
  shared transport table's contract is that a verb means the same thing in
  each player. Cast had it as a per-show setting with no way to reach it while
  listening, which is the only moment anybody forms an opinion about it.

### 15.11 Every surface says what it is for

**Requirement.** F1 in QUILL Cast opens with an authored paragraph about the
window, exactly as Quill Radio's has since 3.0 -- and a new window cannot ship
without one.

The family-wide F1 engine had worked everywhere since 2026-08-23 and only
Radio had authored purposes, so every Cast window answered with the generic
sentence: true, and useless.

**GATE-CAST-HELP** (`quill/tools/cast_help_audit.py`) mirrors GATE-RADIO-HELP
over the podcast UI. The scanner and snapshot rules both gates share now live
in `quill/tools/help_audit.py`, so the two cannot drift.


## 16. A published schedule must be shown, and shown at the right time (2026-08-24)

Two requirements that the ACB Media Schedule window turned out not to meet.
Both were found by reading the live feed, and neither would have been found by
a test written from the same assumptions as the code.

### 16.1 A time is read in the zone it was written in

**Requirement.** A calendar time that states its zone is read in that zone.
Only a genuinely floating time -- no `Z`, no `TZID` -- falls back to UTC.

The window read every time as UTC and then rendered it in the reader's own
zone (`calendar_actions.clock`), so the entire schedule sat five hours early
everywhere but UTC. The failure has no edge to catch on: every programme moves
by the same amount, so the schedule still reads as a schedule.

The fallback stays, and its reasoning is unchanged -- guessing the reader's
zone for a floating time is wrong by a different amount on every machine,
where being consistently wrong is at least correctable. What changed is that
a stated zone is no longer treated as an absent one. A zone this machine
cannot resolve degrades to the old reading rather than dropping the event.

### 16.2 A published programme is never silently absent

**Requirement.** Expanding a repeat rule may drop *repeats* it cannot
interpret. It may never drop the programme.

`DTSTART` is the first instance of a recurrence set (RFC 5545 3.8.5.3), and it
is kept even when the rule's own bounds exclude everything -- which is exactly
what ACB's first real recurring entry does, its `UNTIL` falling before the
event it is attached to. The expander already had this instinct in one place:
an unreadable or unsupported `FREQ` returns the event unchanged rather than
nothing. This extends it to a rule that is perfectly readable and produces an
empty set.

Two limits keep it honest: an anchor outside the requested window is not
dragged into it, and an `EXDATE` naming the anchor still cancels it, because
that is somebody saying so on purpose rather than a bound that happens to
exclude everything.

### 16.3 The fixture is verbatim

**Requirement.** A fixture standing in for a live feed is captured
byte-for-byte, including whitespace and parameters that look decorative.

Both faults above live in exactly the parts a tidied-up fixture loses: a
`TZID` parameter that looks like metadata, and the double spacing ACB's
exporter emits. `tests/unit/core/radio/fixtures/acb-2026-08-recurring.ics` is
three events copied out of the live feed untouched.

## 17. A schedule that is empty must say why (2026-08-24)

Reported the same day section 16 landed: "nothing is showing up when arrowing
to today. There appears to be no data."

There was data. The window was a week -- Sunday to Saturday, a heading for each
day, paged with Previous/Next -- and the week containing 24 August was empty,
because **ACB publishes a fortnight of listings at a time and then stops.** The
live feed on 23 and again on 24 August ran out on 15 August, and ACB's own
calendar page showed the same. Nothing was broken and nothing said so.

### 17.1 The shape follows the data, not the noun

**Requirement.** A view of a schedule is a list of what is published, not a
grid of every date that could hold something.

A calendar shape makes a claim: that these cells are the schedule, and an empty
one means nothing is on. For a source that posts in bursts, most cells are
empty most of the time, and the claim is false in the one direction that
matters -- it reads as an app with no data rather than as a source with none.

The window is now one list, ordered by date, every row carrying its own date,
time, programme and channel; it opens on the next programme still to come. The
week's filters survive and gain one: a **Date** picker offering only the dates
that actually have programmes, each with its count, which is the "jump to a
day" the week paging was really for.

### 17.2 The summary always states the published range

**Requirement.** The window says how far the published listings run, on every
load, and says plainly when that is already behind us.

"49 programmes published. The published schedule runs 1 August to 15 August.
Nothing is published for today or later -- ACB last posted a schedule through
15 August." A reader who cannot see the list gets the same fact the list would
have given a reader who can scroll it, and the difference between "no data yet"
and "broken" stops being something they have to work out.

### 17.3 An unpublished month falls back to the published one

**Requirement.** When the requested month has no listings, show the previous
month's rather than nothing -- and never present it as current.

My Calendar serves a month window, so on the 1st of a month ACB has not posted
yet, the only schedule that exists is last month's. The summary line from 17.2
is what makes this safe: an older schedule arrives already labelled with its
own range.

### 17.4 Programme titles are read as text, not as markup

**Requirement.** Text from a feed reaches the screen reader as characters.

ACB's feed is generated from WordPress content and arrives **double-encoded**:
a curly apostrophe reaches us as `&amp;#8217;`, which a screen reader reads out
as "ampersand hash eight two one seven semicolon" in the middle of a programme
title. The parser now decodes entities after RFC 5545 unescaping, bounded at
three passes and stopped as soon as it settles, so a title that legitimately
contains a literal escaped ampersand is not eaten.

### 17.5 The schedule belongs on the Community menu

**Requirement.** A surface lives on the menu named for what it is.

The three schedule items were on Station, on the argument that a schedule is
about what is *on*. Station is the menu of everything Quill Radio can tune and
it had passed twenty items. The Community menu is "places this community
already goes, brought inside the app", which is precisely what an ACB Media
schedule is.

### 17.6 Play is a toggle, and its label says which

**Requirement.** A Play verb aimed at the channel already playing stops it.

It called `play_station` regardless, which tears the stream down and rebuilds
it: a few seconds of silence, the same audio back, and no way to stop from this
window at all. The verb now reads **Stop** when the highlighted programme's
channel is the one playing, on the button and on the context menu alike -- both
are built from one `actions_for` call given the player's current channel, so
the label and the action cannot disagree. Channels are matched by number
(`acb_calendar.same_stream`), because the calendar's category says "ACB Media
5" while the playable station's own name need not be spelled identically, and
a programme naming no channel matches nothing.

### 17.7 A marker on every row marks nothing

**Requirement.** A row annotation distinguishes that row from the others.

Rows carried a "finished" suffix for anything already past. Because ACB
publishes a fortnight and stops, that was routinely *every row in the window* --
a word repeated forty-nine times that separated no row from any other, and one
more thing to listen past on each. It is gone; the date at the front of the row
already says it. "on now" stays, because only one row can ever say it.

### 17.8 A row says both ends of the programme

**Requirement.** A listing that carries a start and an end shows both.

A start time alone answers "when do I tune in" and leaves "how long is this"
to be found by opening the row. For a schedule somebody is planning an evening
around, the length is half of what they came for. ACB's listings carry `DTEND`
on nearly everything; where they do not, the row shows one time rather than
inventing a second.

### 17.9 The summary is focusable

**Requirement.** A sentence that explains what a window is showing can be
returned to.

The summary was a `StaticText`, which cannot be tabbed to, arrowed through, or
re-read a word at a time -- so somebody who missed it as it was spoken had no
way back to it, and it is the one place the empty-list reason lives. It is now
a read-only multi-line `wx.TextCtrl`: read-only rather than disabled, because
a disabled control refuses focus as well as edits.

## 18. The Command Palette shows the keys (2026-08-24)

**Requirement.** Every command the palette lists shows and speaks its
keystroke, if it has one.

A `Command` carries a binding only when whoever registered it passed one, and
the companion apps register most of theirs with a title and a handler alone --
their keys live in `APP_KEYMAPS`, which is what the menu labels are built from.
So Quill Radio's menus showed the keys correctly while its palette showed none
at all, which is the wrong way round: the palette is where somebody goes to
*find* a command, and it is the one place teaching the keystroke costs nothing.

`CommandPaletteDialog` now takes an optional binding resolver and asks the
keymap first, falling back to whatever the registration carried. Reading the
keymap rather than the registry also means a rebind reaches the palette, which
it did not before. QUILL passes the same resolver, so the fix is family-wide.


## 19. The main window shows what you chose (2026-08-24)

Reported in two steps. First: "the favorites and browse window are showing,
shouldn't favorites be hidden unless called upon?" Then, exactly: "shouldn't we
be able to show any of the windows in the main frame of the app with a menu bar
based on the selection in settings?"

Yes. The setting existed and was answering the wrong question.

### 19.1 The choice is what the main window shows, not what else opens

**Requirement.** Choosing a surface puts you *in* it, with the menu bar.

`startup_window` opened one chosen window **over** the main one, so the
listener got two windows before pressing anything -- and the menu bar was on
the one they had not asked for, because the main window is the only surface
that carries it. A peer window's menu bar is `&Close` plus `&Window`.

The main window's middle -- between the now-playing line and the volume row --
is now a `wx.Simplebook` whose pages are Favorites (the built-in tree), Browse,
Search, Recordings and the Player. Everything else about the frame is
unchanged, which is what makes this a smaller change than it sounds: the menu
bar, the now-playing readout, Mute and Volume, the status bar, the tray and the
transport keys are all frame-level and all shared.

`main_view` migrates from `startup_window`, so somebody who chose Browse at
launch opens **in** Browse. An upgrade must not take away a surface somebody
chose, and must not add one they did not.

### 19.2 A hosted surface is the same surface

**Requirement.** Browse behaves identically whether it is a window or the main
view.

Each surface class gained one keyword (`embed_in`) and one method
(`focus_default_control`). What an embedded surface does *not* get is a frame,
a menu bar of its own, a Close button or an entry in the window list -- the
main window already has all four.

The host builds them by calling the app's **own openers** with `embed_in` set,
not by copying their argument lists. Those lists are fifteen keywords long and
carry real decisions -- which download queue, which catalog, which visible
sources -- so a copy would drift, and drift invisibly: Browse-as-a-window and
Browse-as-the-main-view would quietly differ.

### 19.3 A menu item whose surface is the main view goes there

**Requirement.** Ctrl+B while Browse *is* the main window focuses it.

Otherwise the original complaint returns in a new place: a second copy stacked
on top of the one already in front of you. Each opener asks `_main_view_is`
first; hosts without a main view (embedded QUILL) answer False and behave
exactly as before.

### 19.4 The main window is never empty

**Requirement.** A surface that will not build leaves the window on whatever it
was showing, and says so.

An empty main window is the one state a listener cannot get out of by keyboard.
An unreadable stored value reads as Favorites, and a failed build announces the
fallback and stores it -- a checkmark on a view that failed is a menu lying
about where you are.

### 19.5 Built once, kept

**Requirement.** Switching back shows the page you left.

Rebuilding is simpler and throws away the tree somebody spent time expanding,
which is the same reason the browse tree remembers its position at all.

## 20. A launcher that says why it did not start, and a slider whose Up is up (3.0.4, 2026-09-28)

**The report.** A listener's portable copy did not open, did not say why,
and left nothing behind, "no matter what she does". The cause was structural,
not a bug in any one file: `QuillRadio.exe` is a native launcher that spawns
`pythonw.exe -m quill.apps.radio`, waits, and until 3.0.4 discarded the exit
code. `pythonw.exe` has no console, so a traceback at import time went
nowhere; a DLL Windows refused to load ended the process before Python ran,
with no text at all. Silence was the design.

**Requirements.**

- R-1. The launcher points the interpreter's stdout and stderr at a launch log,
  truncated on every launch so it always holds the last run: `data\logs\launch.log`
  beside a portable copy, `%APPDATA%\Quill\logs\QuillRadio-launch.log` next to
  `quill.log` for an installed one, `%TEMP%` as the last resort. Opened
  share-read only, so the single-instance hand-off (a second launcher that
  exits 0 at once) cannot truncate a running instance's log.
- R-2. A non-zero exit shows exactly one `MessageBox`, the surface every screen
  reader reads unaided: "Quill Radio did not start." (or "stopped
  unexpectedly." after a minute of running), the reason in words, the log's
  path, and support@community-access.org. Exit 0 stays silent: an ordinary
  close and the hand-off both exit 0.
- R-3. Windows' silent endings are translated, never shown as numbers:
  `STATUS_DLL_NOT_FOUND` names the two things to check (extract the whole zip
  again; antivirus quarantine), `STATUS_INVALID_IMAGE_FORMAT` says damaged or
  32-bit, `STATUS_ACCESS_DENIED` names antivirus, application control and
  folder permissions, `STATUS_DLL_INIT_FAILED` says sign out and back in, and
  the memory faults say "crashed inside a component". A Python traceback's
  last line is quoted, with a hint for the three shapes support sees ("No
  module named", "DLL load failed", "Permission denied").
- R-4. Running from an archive tool's scratch folder (Explorer's
  `Temp<n>_<name>.zip`, 7-Zip's `7zO<hex>`, WinRAR's `Rar$...`) -- the exe
  pressed *inside* the zip, so only that one file exists on disk -- is
  recognised before the runtime lookup and explained as "extract the whole
  zip first, Extract All", not as "this portable copy is incomplete".
- R-5. The logic is shared (`quill/native/launcher/launch_report.c`) and
  mirrored in Python with every constant and phrase pinned to the C source
  (`tests/unit/native/test_launch_failure.py`), so every QuillVille app gains
  it at its next launcher build and the words cannot drift.

**Verified** on the real dialog text by Win32 window enumeration against three
staged failures (no `quill` package, the exe alone in a `Temp1_*.zip` folder,
`python313.dll` removed). Rejected on the way: silently stripping Mark of the
Web from the extracted files -- Windows does not refuse a native DLL for that,
so it would have been a fix for a cause never observed.

**The slider, same release.** A second listener wrote "your volume is
backwards, when you turn it up it's down arrow". True, and nobody chose it: a
Win32 horizontal trackbar treats Up as "towards the start", the left end. To
someone who cannot see the bar there is no left end, only louder and quieter;
the app's own Ctrl+Up and the Windows mixer already said Up is louder, and the
WinUI slider in Settings does too. Requirement: on every horizontal slider in
the family, Up and Page Up mean more and Down and Page Down less; Left, Right,
Home, End, the mouse and every chord are untouched (`quill/ui/slider_keys.py`).
(Since 4.0.0, Home and End go with Up and Down, and the family can
choose the Windows keys instead: see section 30.2.)
Family-wide on purpose -- a slider one app fixes and another leaves native is
a worse bug than the one reported -- and enforced: a new horizontal
`wx.Slider` whose module does not bind the helper fails the build.

**OPML out, same release.** Radio imported OPML (Podcasts branch, and the
empty Subscriptions folder) and never exported it; the way out was Quill
Cast's alone, and a Radio-only listener, or a portable copy with its own data
folder, had none. Requirement: **Export Podcasts to OPML...** beside Import on
the Subscriptions root and the Podcasts branch, and in the palette
(`exportpodcastsopml`); the whole shared library through the one core
exporter Cast uses (`core/podcasts/opml.export_opml`), so the two apps write
the same document; the count always spoken; an empty library said, never
written; a write failure reported. The library verbs moved out of
`row_actions.py`, at its GATE-11 ceiling, into `row_actions_podcasts.py`
(`ui/radio/browse_podcast_actions.export_opml`;
`tests/unit/ui/test_radio_export_opml.py`).

## 21. The output device is a promise the radio keeps, or says out loud that it cannot (4.0.0, first prepared as 3.1.1 on 2026-09-30)

**The report.** "Changing the sound card in Audio's menu is not switching to a
different card." Investigated in order: libmpv was probed on a machine with
two WASAPI devices, requesting mpv's own log, and it selected the named device
at runtime *and* on reload ("Selecting device ... (Speakers (Realtek High
Definition Audio))"); the real controller was then driven through
`set_output_device` with a real engine and the property and the reload both
reached mpv. So the path was sound, and the only way the sound stays on the old
card is the one `testkspn.md` had already named as the top suspect for a
reconnect loop: the engine cannot *open* the chosen device, the load fails, and
`attempt_fallback` rescues the station on Windows Media, which cannot route --
silently, and with nothing in `quill.log` to say so.

**Requirements** (`ui/radio/output_device_guard.py`, delegated to from the
controller, which is at its GATE-11 ceiling):

- R-1. A playing mpv station switches device live on the property change; no
  reconnect, no gap. Windows Media, which cannot take a device from us,
  reconnects through engine selection as before.
- R-2. A load that fails with a device chosen is retried once, on mpv, with
  the system default, and the listener is told which device would not open.
  Only a second failure is a stream problem and reaches the cross-engine
  rescue. The preference is never changed by a failure: the choice stands.
- R-3. The setting is given back. A device that will not open goes back to
  the device in use before the choice (the system default when there was
  none), the host persists that, and the listener hears both halves: "... could
  not be opened, so the output device is back to ...". A saved device that will
  not open at start-up is reverted the same way. Jeff's rule (2026-09-29): "if
  it can't work the sound card option should revert back to its original
  setting" -- a setting that names a device not in use is the confusion this
  section exists to end. (An earlier draft kept the choice and watched for the
  device's return; it was replaced by this before shipping.)
- R-4. Falling back to Windows Media with a device chosen is said, not hidden.
- R-4a. **Windows Media routes through Windows, and the engine choice is the
  listener's.** Nothing in `wx.media` takes a device name, and there is no
  documented way to point a running Windows Media stream at an endpoint from
  outside it. So under the Windows Media (classic) preference, and in a copy
  with no libmpv at all, choosing a device says in one sentence that the
  engine is Windows Media and opens Windows' own per-app output device page
  at once (Sound settings, Volume mixer; `ms-settings:apps-volume`), which is
  persistent and accessible -- the answer `ui/media/output_device.py` already
  gives for QUILL Cast, minus its Yes/No ("drop the yes/no directly, no need
  to ask"). A device found in the setting under that engine is given back
  with the same sentence (`revert_for_windows_media`). An earlier draft of
  this release switched the engine to Automatic instead; it was withdrawn
  before shipping. "Why is it forcing automatic mode and mpv when switching if
  windows media is selected, that should not be necessary at all. What if mpv
  is not enabled?" (Jeff, 2026-09-29.)
- R-5. Every decision is logged at INFO or WARNING; the mpv client returns the
  status of a property set instead of discarding it, and a refused
  `audio-device` is logged.
- R-6. Preferences' Playback engine rows are built from what is installed
  (`core/radio/playback_engine_choices.py`): no mpv row without libmpv, and
  Automatic says which engine it resolves to today. "If mpv is not available
  then Windows Media should be selected or automatic, that is confusing in
  preferences" (Jeff, 2026-09-29).
- R-7. The portable favorites import replaces a favorites file that holds no
  favorites (`core/radio/portable_migration._replaceable`). Found on the C:\qr
  portable the same day: a 3.0.0 bundle opened once had an empty favorites
  file, "never overwrite what the bundle has" skipped it, and Yes copied
  nothing while being remembered as done.
- R-8. A second Ctrl+T refreshes the open Now Playing window and speaks its
  text (`now_playing_dialog.open_window` / `NowPlayingDialog.refresh`). John's
  report: the first press said station, title and artist, later presses only
  the station, while Copy still copied all three. A screen reader reads a new
  window once; a replacement with the same title and the same focused field
  got the title bar and nothing else. Speaking the refreshed text is GATE-13's
  cure, not a violation: a changed value in a field is what the reader does
  not say.
- R-9. Enter in an app Preferences dialog presses OK unless focus is on a
  button (its own answer) or in a multi-line box (a new line)
  (`app_preferences_dialog._on_char_hook`, bound with `EVT_CHAR_HOOK`).
  `wx.Choice` on wxMSW keeps Enter instead of handing it to the default
  button. Family-wide, since the dialog is shared.
- R-10. Delete on a top-level source hides it through the same function as the
  context menu's Hide This Source (`browse_delete._hide_source` calls
  `browse_tree_menu._hide_source`), so the key and the verb cannot disagree; a
  source that is already hidden falls through to the not-deletable
  explanation. "That used to work in earlier versions."

**Tests.** `tests/unit/ui/test_radio_output_device_guard.py`: the live switch,
the rescue, the revert to the previous device and to the default, the start-up
revert, the two-failure path to Windows Media and its wording, the Windows
Media revert and its sentence, the log line, and the label lookup;
`tests/unit/core/radio/test_playback_engine_choices.py`; the new case in
`test_portable_migration.py`; the refresh case in
`test_radio_whats_playing_commands.py`; the Enter cases in
`test_preferences_dialog_actions.py`; and the source-branch cases in
`test_radio_browse_delete.py`.
## 22. The version an app reports is the version its installer put there, and the update helper outlives the launcher (4.0.0, first prepared as 3.1.1 on 2026-09-30)

**The report.** "When I press check for update, it shows there's an update
available even after I have installed the new update" (Jeff, relaying a
listener, 2026-09-30) -- the same shape as the QUILL Lite failure the day
before, and two independent faults sitting on top of each other.

**Fault one: the version came from the runtime, not the installer.** Every
QuillVille installer ships the shared QuillVille Runtime, and the runtime
carries one frozen copy of the whole `quill` package -- every app's code and
every app's version constant. So `quill.apps.radio._VERSION` reports which
runtime is newest on the machine, not which Quill Radio installer ran. Quill
Radio's constant read 3.0.3, then 3.0.4, 3.0.5 and 3.1.0 in source across five
days while other apps were released, so runtimes in the wild claim all four.
Check for Updates compared that number against the newest published release,
and it is wrong in both directions: a runtime behind the installed app offers
an update the listener already has, over and over; a runtime ahead of it says
"you are up to date" and never offers the real release.

**Fault two: the one-click helper was inside the launcher's job.** Every
QuillVille launcher runs the app in a Job Object with
`KILL_ON_JOB_CLOSE`, and the update helper the app writes and starts was in
that job. The helper waits for the app *and* the launcher to exit before
running the installer; the launcher closes the job as it exits; Windows kills
the helper mid-wait. Install and restart therefore closed Quill Radio and did
nothing else, with no error and no log -- the log folder did not exist either.

**Requirements** (all shared code; Quill Radio is the second app to ship
them, after QUILL Lite 1.1.1 and 1.1.2):

- R-1. The installed version is the installer's. `quill-radio.iss` writes
  `quill-app-version.ini` (`[app]`, `version={#AppVersion}`) into the app
  folder, and `core/app_version.installed_version` reads it back. Check for
  Updates and Help > About use it (`apps/radio.py`).
- R-1a. **It is read from the folder the installer wrote it to.** `{app}` is
  `C:\Program Files\Quill Radio`, beside `QuillRadio.exe`, and
  `install_edition.app_root()` answers `QUILL_APP_ROOT`, which on a
  shared-runtime install is the *runtime's* folder. The first cut of this
  module looked only there, found nothing on any installed copy, and fell back
  to the runtime's constant -- the very bug, shipped inside its own fix, and
  invisible to every test because each one passed an explicit folder. So
  `app_version.marker_roots()` searches `core/app_folders.app_folders()` --
  `QUILL_LAUNCHER_DIR` first, then the running interpreter's folder -- before
  `app_root()`, and `test_app_version.py` exercises the real lookup with the
  two folders apart, as an installed copy has them.
- R-2. A portable copy and a source checkout have no marker and keep their own
  constant: they carry their own code, so the code is the truth there.
- R-3. About names the runtime's code version beside the installed one only
  when the two differ (`core/app_version.describe_version`) -- the one thing
  support needs to see, and silent noise the rest of the time.
- R-4. The update helper starts outside the launcher's job:
  `CREATE_BREAKAWAY_FROM_JOB` first, and through WMI `Win32_Process.Create`
  (hidden) when an already-installed launcher's job forbids breakaway. A WMI
  refusal raises `SelfUpdateError`, so the app stays open and Open folder still
  reaches the downloaded installer (`core/self_update.py`).
- R-5. `launcher.c` sets `JOB_OBJECT_LIMIT_BREAKAWAY_OK` alongside
  `KILL_ON_JOB_CLOSE`: the helper that asks may leave, an ordinary grandchild is
  still reaped with the launcher.
- R-6. `begin_self_update` creates the updates folder before the helper logs
  into it.
- R-7. This release was prepared as 3.1.1, not 3.1.0, because a QUILL Lite 1.1
  runtime already on listeners' machines carries a Quill Radio that claims
  3.1.0; a 3.1.0 release would have been invisible to exactly those copies. It
  was never published as 3.1.1, nor as the 3.2.0 it became on 2026-10-03; it
  ships as 4.0.0, which is above any number a runtime can claim. There was
  never a public 3.1 or 3.2.
  GATE-SIBVER
  (`scripts/check_sibling_versions.py`, wired through
  `Assert-QuillSiblingVersions` in both release scripts) now fails a build whose
  source version is ahead of its newest published tag without that app being the
  one being released.
- R-8. A copy of 3.0.4 or earlier runs the old helper, which is the code this
  release replaces, so this one update is by hand. The changelog, the release
  notes and the release text all say so in a sentence a listener can act on.

**Tests.** `tests/unit/core/test_app_version.py` (marker read, fallback,
`describe_version` both ways); `tests/unit/core/test_self_update.py` (the
breakaway flag, the WMI fall-back, the refusal path, the folder created);
`tests/integration/test_self_update_outlives_job.py` (both job shapes against
real OS objects, no fakes); `tests/unit/scripts/test_check_sibling_versions.py`;
and `tests/unit/scripts/test_app_versions_agree.py`, which is what keeps the
five places Quill Radio writes its version from disagreeing again.

## 23. QUILL Lineups: lists that fill themselves, in an order the listener chose (4.0.0, 2026-10-13)

**The promise.** Announced publicly on 2026-10-13 for the next release of both
Quill Radio and QUILL Cast: "QUILL Lineups. Fully rule and hands on driven. It
is a sophisticated way of bringing anything in, including local media, into a
list. You will be able to order the list, add and remove items yourself or
automagically based on rules that you personally define." Every requirement
below keeps a part of that sentence. The design, with the reasoning and the
options rejected, is `docs/design/2026-10-13-lineups.md`; this section is the
contract as built.

**Why.** The same morning took five windows: Favorites for the stations, Cast's
Inbox or a smart playlist for episodes, My YouTube for the channels, Local
Media for the downloaded talk, and memory for the order. Cast's smart
playlists see only episodes, and an episode leaves the moment it stops
matching; Radio's Favorites hold stations and places but never refill. A
Lineup is the one list that sees both apps, keeps itself fresh, and lets each
rule decide how long its items stay.

### 23.1 What a Lineup is

- L-1. **A named, ordered list of references, never copies.** An item is an
  `ItemRef` (`quill/core/lineups/refs.py`): a kind plus the key that already
  identifies that thing in its owner. Nine kinds: radio station, saved browse
  place, podcast (a follow), podcast episode, YouTube video, YouTube playlist,
  YouTube channel, Local Media item, recording. Row text is resolved at
  display time, so a renamed show reads correctly.
- L-2. **Many Lineups.** Each has its own rules, order, settings, Removed
  Items and Recently Left. The same item can be in several, and each Lineup
  lets it go by its own rules. Names are unique ignoring case
  (`ops.unique_name` adds " (2)").
- L-3. **Resolution has four answers, and the difference is load-bearing.**
  *present* (the owner knows it), *missing* (the owner says it no longer
  exists), *unavailable* (the owner could not be read), and *unlisted* (a kind
  whose source is only part of the world -- stations, places, YouTube -- did
  not list it). Only the complete kinds (episodes, shows, Local Media,
  recordings; `sources.COMPLETE_KINDS`) can be *missing*. A row of a partly
  listed kind added by hand stores the owner's own record (`Row.payload`) so
  it still plays when no source lists it.

### 23.2 Rules: what comes in

- L-4. **A rule is one sentence.** One kind; where to look (a scope field and
  any number of its values, values ORed, fields ANDed); tests (field, test,
  value) with Match all or any; order (as the source orders them, newest,
  oldest, shortest, longest, by name, most listened); how many (count limit,
  per-group limit per podcast, channel, album or Favorites folder, and "up to
  N minutes in all"); and Keep (L-7). Rules OR with each other and with what
  the listener added. `describe.rule_sentence` reads every rule back as one
  sentence, including how long its items stay and what it finds now.
- L-5. **Cast's condition engine, generalised, not a fourth one.**
  `quill/core/lineups/conditions.py` reuses `podcasts.filter_conditions`'s
  operators and phrases over a per-kind field registry (`fields.py`): text
  (contains, does not contain, starts with, ends with, is, is not, wildcard,
  regular expression and its negation), number (at least, at most, is, is
  not), yes/no, and list fields where a text test asks about any one value.
  **A missing number never matches** a number test, so "at most 10 minutes"
  never fills with episodes of unknown length. An unknown field or kind from
  a newer build makes the rule match nothing and say "It finds nothing until
  it is fixed", never widen.
- L-6. **Rules never use the network and never change anything.** They read
  what is on disk: Radio's Favorites, station tags and recent stations, saved
  YouTube videos and playlists, followed channels, Local Media, the recordings
  index, and Cast's library. The network egress audit is unchanged. A rule
  never marks an episode played, follows a show or downloads a file; Cast's
  library is only read. A scope value that does not exist is said in the
  sentence ('folder "News", which does not exist') rather than widening.

### 23.3 Keep: when things go

- L-7. **Every rule says when its items go.** Five choices, in the listener's
  words (`rules.KEEP_LABELS`): While it matches (`follow`); Until finished
  (`until_done`; heard to the end or past a percentage, default 95, and played
  in Cast always counts); For a number of days (`for_days`, 1 to 365, measured
  by the wall clock from the claim); Until finished, or a number of days
  (`until_done_or_days`); Always. A cap, Max kept, keeps the newest N claims
  of a rule. Tests decide what comes in; Keep decides when it goes; the two
  are separate because a news station should never leave and an episode
  should stay until heard even after it stops being "this week's".
- L-8. **Defaults follow the kind.** Episodes, YouTube videos, Local Media and
  recordings default to Until finished, or 7 days; every other kind to While
  it matches. Kinds that cannot be finished (stations, places, shows,
  channels, playlists) are offered only While it matches, For a number of
  days and Always (`Keep.effective` reads a stored "until finished" on them as
  its nearest meaning, so a station is never kept forever by accident).
- L-9. **An item stays while any claim holds it.** Each row records which rules
  claim it and since when (`Row.claims`). A rule that lets an item go while
  still matching it (days ran out, finished, a cap) remembers that in
  `Lineup.released`, so the next refresh does not bring it straight back; the
  memory clears once the rule stops matching, after which a new match is a new
  arrival. A new claim passes the same exit test as an old one, so an episode
  already heard never arrives only to leave on the next refresh.

### 23.4 The listener's hands outrank the rules

- L-10. **Added by hand** stays until removed. **Keep This Item** (Ctrl+K, a
  check item) holds any row whatever the rules say, and toggling it off gives
  the row back to its rules. **Remove from Lineup** (Delete) moves the row to
  Removed Items, and **no rule ever brings it back**. Moving changes order,
  never how long a row stays. Adding a removed item by hand takes it off
  Removed Items.
- L-11. **Everything is undoable** through the family's ten-step Undo
  (`undo_last_ui`, §15.2): moves, removes, Keep, rename, delete Lineup, rule
  changes and adds, each restored by key, so an old undo never loses a newer
  edit.
- L-12. **Why Is This Here** (Alt+Enter on an item) answers from the row record:
  the rule that found it (by number, with its sentence) or "you kept it" /
  "you added it", and how long it will stay ("1 day left"). Alt+Enter on a
  Lineup edits its rules: properties of the thing in focus, the Windows
  convention.
- L-13. **Removed Items and Recently Left.** Recently Left records every
  departure the rules made, with its reason and time, the last 100 per Lineup
  (`model.RECENTLY_LEFT_LIMIT`). Both lists offer Bring Back (as kept, at the
  end) and Clear the List, which asks first because it cannot be undone (and
  clearing Removed Items lets rules bring those items back).
- L-14. **A rule change never takes anything silently.** Deleting a rule that
  brought items in asks Keep Them / Let Them Go; a change that would let items
  go says how many before OK ("This change lets 4 items go. They will be in
  Recently Left."); Cancel leaves everything as it was.

### 23.5 Guarantees of a refresh

`quill/core/lineups/merge.py` is pure and deterministic, and each of these is
a test in `tests/unit/core/lineups/test_lineup_merge.py`:

- G-1. Nothing leaves because something could not be read. A row whose owner
  is unavailable, or whose rule cannot be evaluated (off, unusable, its kind
  unreadable), is left exactly as it was.
- G-2. Nothing leaves without trace (Recently Left, with the reason).
- G-3. A removed item never returns. G-4. A kept or hand-added item never
  leaves except by hand.
- G-5. A refresh never reorders the rows that stay. New items go, per Lineup,
  with the other items from the same rule (default), at the top, or at the
  bottom.
- G-6. A refresh is idempotent. G-7. Time is measured, not counted.
- G-8. A big loss (more than half the Lineup, and more than 10 items, in one
  refresh) is still applied but reported plainly: "18 items left Morning: 7
  days passed. Recently Left can bring them back."

### 23.6 When rules run

- L-15. **While the Lineups window is open, and each time it opens.** On open;
  when a store the rules read changes in either app (size and modification
  time of the watched files, checked every two seconds); every ten minutes for
  the time-based Keep choices (`refreshing.TIMED_REFRESH_SECONDS`); and on
  Refresh Now (F5). The catalogue is gathered off the UI thread. **Not in the
  background with the window closed**: an honest limit, stated in the user
  guide, rather than a monitor that would read Cast's library on a timer for
  a window nobody has open.
- L-16. **What a refresh says** (GATE-13). With the window active, one queued
  outcome sentence through the listener's feedback setting: "2 added, 1
  left."; if the selected row left, "Your item left: finished." first, then the
  cursor moves to the row that took its place. A timed refresh with nothing to
  say is silent; F5 always answers ("No changes."). Lineups not selected show
  "N new" on their row until chosen.

### 23.7 The window

- L-17. **A peer window with its own menu bar**, like Local Media (§8, Local
  Media), in the Window menu and the Ctrl+Tab order, one per app
  (`quill/ui/lineups/window.py`, shared by Radio and Cast). Menus Lineup,
  Edit, Arrange and Play from one table (`quill/ui/lineups/menus.py`) that
  also labels the context menus and answers the keys, then the app's Station
  and Window menus. A window of its own gets a fresh set of keys, which is
  why Refresh Now can have F5 here when the main window's F5 is taken.
- L-18. **Layout.** Lineups list ("Morning, 14 items, 1 hour 50 minutes, 2 new,
  start lineup"); a Show filter (All kinds; Episodes and podcasts; Stations
  and places; YouTube; Local media and recordings); the Items list, whose rows
  are the sentence in a fixed order (§13): **name, kind, length, source,
  state**, state last and only when there is one (kept, missing, unavailable,
  played, live). A real status bar: count, total time, "Updated HH:MM".
  Lineup Summary (Ctrl+T) speaks it and each rule. Empty: New Lineup and Start
  from an Example buttons, focus on New Lineup, the sentence said once.
- L-19. **Nothing moves the cursor but the listener.** Rows are reconciled by
  reference: only rows whose words changed are rewritten, and the selection
  is restored by identity across refreshes, the other app's edits and undo.
- L-20. **Keys as built** (every one checked against Radio's and Cast's
  window-level keys by `tests/unit/ui/lineups`; where Local Media has the same
  verb, the key is the same). Lineup: New Lineup Ctrl+N, New from an Example
  Ctrl+Alt+N, Duplicate Lineup Ctrl+D, Rename Lineup F2, Delete Lineup
  Shift+Delete, Edit Rules Ctrl+Alt+R, Start Here Ctrl+Alt+H, Removed Items
  Ctrl+Alt+Z, Recently Left Ctrl+Alt+L, Import Rules Ctrl+I, Export Rules
  Ctrl+Shift+X, Close Ctrl+W. Edit: Undo Ctrl+Z, Cut Ctrl+X, Paste Before
  Ctrl+V, Paste After Ctrl+Alt+V, Keep This Item Ctrl+K, Remove from Lineup
  Delete, Remove Missing Items Ctrl+Shift+Delete, Select All Ctrl+A, Why Is
  This Here Alt+Enter, Refresh Now F5. Arrange: Alt+Shift+Up, Down, Home, End,
  Move to Position Ctrl+J. Play: Play Ctrl+Enter (and Enter), Pause or Resume
  Ctrl+Space (except in the Items list, where Ctrl+Space is the list's own
  select-one-row key), Next Item Ctrl+Right, Previous Item Ctrl+Left, Play This Lineup
  Ctrl+Alt+P, Play Next Ctrl+Shift+Enter, Add to Up Next Ctrl+Alt+Enter, Stop
  After This Item Ctrl+Alt+S, Skip Live Items Ctrl+Alt+K, Lineup Summary
  Ctrl+T. In the Lineups list, Enter plays the Lineup, Delete deletes it after
  asking and Alt+Enter edits its rules. Escape closes.
- L-21. **The rule editor.** Rules ("Rules for <name>": each rule's sentence
  with "Finds N now"; Add, Edit, Remove, Move Up, Move Down; the Lineup's New
  items go, Play-through budget and Skip live items). Edit Rule in labelled
  groups in the order its sentence reads; Try It fills a read-only Matches
  list, moves focus there, and carries the count in the list's label
  ("Matches, 7 items"), set before focus moves so the reader says it on
  arrival; a count said just before a focus move is cut off, and one in a
  label that changes silently is never heard. Changing what a rule looks for
  applies when focus leaves that control (or on OK), and asks before clearing
  its tests; switching Narrow by keeps the values already chosen. Removing
  several items says how many. OK and Cancel carry no access keys (GATE-14); every
  control has inline help (GATE-RADIO-HELP and Cast's audit; the F1 text for
  every Lineups surface is written once, `quill/core/lineups/help_text.py`).

### 23.8 Ways in

- L-22. **Opening it.** Playback > Lineups... (`radio.lineups`, Ctrl+U, the
  same chord as `podcasts.lineups` in Cast, family rule 2); every peer
  window's Station menu (`surface_app_menu.COMMANDS`); the Go To pool; the
  Command Palette: "Internet Radio: Lineups..." and "Lineups: Go to a
  Lineup...". Ctrl+Alt+U, the first choice, is Help > Check for Updates in
  both apps and was caught by the menu-accelerator gate (A-11).
- L-23. **Add to Lineup everywhere a row plays.** Browse Stations row menus
  ("Add to Line&up..." on stations, episodes, YouTube rows and places;
  `row_actions.LINEUP_ADD`), the main window's favorites tree ("&Add to
  Lineup..."), Search Stations results ("Add to Li&neup..."), and Local Media
  (Edit > Add to Lineup..., Ctrl+Shift+U, and the item menu). The chooser
  lists the Lineups and "New Lineup...". The add is undoable.
- L-24. **Starters** (`examples.py`), each a copy the listener then owns, each
  showing a different Keep choice: Morning, New This Week, Latest From Each,
  Commute, Saved YouTube, Live News, Finish These.
- L-25. **Export and import rules** as a small JSON file of rules and settings
  (`quill_lineup_rules: 1`), never items: importing makes a new Lineup whose
  rules find the same things on this machine.

### 23.9 Playing

- L-26. **Play-through of mixed kinds** in Radio's own player
  (`ui/radio/lineups_playback.py`): a session on the controller advances at
  each natural end (`track_end`, after the reconnect and book checks), and
  starting a Lineup ends any Local Media session, because two lists cannot
  both decide what comes next. Podcasts play their newest unplayed episode.
- L-27. **Live things never end**, so a live item plays until the listener
  moves on; the first of each run says "Live. Press Ctrl+Shift+Period for the
  next item." The app-wide Next Chapter and Previous Chapter keys
  (`transport_commands`, Ctrl+Shift+. and Ctrl+Shift+,) step a Lineup playing
  through from any window, even on a live stream; on an episode or file with
  chapters, chapters come first. Next at the last item says "This is the last
  item." and keeps playing; Previous at the first, "This is the first item."
  Skip Live Items (per Lineup, off by default) leaves them out of a
  play-through.
- L-28. **Say what the listener cannot see:** "Skipped The Archers, missing."
  and, at a natural end, "End of Morning." A YouTube item says "Starting X."
  rather than "Playing X.", because it can still be refused; Stop After This
  Item says "Stopped after X." when it stops.
- L-29. **Budget.** The Lineup's play-through budget leaves rule rows out from
  the end; kept, hand-added and moved rows are never left out, and the item
  the listener chose to start from always plays.
- L-30. **A place is somewhere to browse.** A saved place or a YouTube channel
  is not played: Enter opens Browse Stations, and a play-through skips it.
  Browse Stations opens at its top level; in 4.0 it does not open on that
  exact place (it is under Favorites if saved there). Recorded as a gap, not a
  design; opening on the place is a future item.
- L-31. **Cast hands over what it cannot play.** Cast plays episodes through
  its Play Queue; a station, YouTube item, Local Media file or recording is
  handed to Radio as a request naming only the Lineup and the rows
  (`core/lineups/handoff.py`, action `lineup_play`, through the family
  open-request queue), opening Radio if needed. Radio reads the rows from its
  own copy of the file and plays them; no URL travels in the request.

### 23.10 One file, two apps

- L-32. **`lineups.json` in the shared data folder**, versioned
  (`store.SCHEMA_VERSION` 1, through `versioned_store`), written with
  `write_json_atomic`, in Radio's backup set (`RADIO_DATA`, "Lineups (shared
  with Quill Cast)") and Cast's.
- L-33. **No lost edits.** Every change is an operation named by keys
  (`ops.py`), applied under a short exclusive lock file to the file as just
  re-read (stale after 10 seconds, so a crash cannot wedge either app), then
  written atomically. An operation that no longer makes sense is a no-op that
  says so. The other app notices the file's stamp and reloads by key, so its
  cursor does not move.
- L-34. **Start Here is per app.** Each app keeps its own pin
  (`RadioHistory.start_lineup_id` here), because each app starts on its own.
  Cast's Play Queue had "Save Lineup..." and "Apply Lineup..." over manual
  playlists; those are now QUILL Lineups (`core/lineups/cast_queue.py`), with
  the same sentences, and old queue snapshots are copied in once.

### 23.11 Start Here

- L-35. **An explicit opt-in to a second window at launch.** Start Here
  (Ctrl+Alt+H, a check item) pins one Lineup per app. At launch
  (`radio_launch_tasks`, deferred with `wx.CallAfter`) the Lineups window
  opens on it in front of the main window. The main window is untouched and
  still shows its main view (§19.1).
  **This reintroduces a second window at launch, which §19 moved away from**
  ("opening a *second* window at launch was the problem, not the solution").
  It is acceptable here only because it is never a default and never a
  migration: nobody gets it without choosing Start Here, and the choice is
  undone the same way.
- L-36. **What can go wrong.** First run wins (the pin applies from the next
  launch). Opening Radio with files wins (they are what this launch is for).
  A pinned Lineup that was deleted is said once ("Your start lineup no longer
  exists. Quill Radio opened as usual.") and the pin is cleared. There is no
  play-on-start and no Preferences row in this release; the menu item is the
  one route.

### 23.12 Fixed alongside: saved places survive a restart

A saved browse place is stored as a `RadioStation` with an empty
`stream_url`; `RadioStation.from_dict` refused an empty stream URL and
`to_dict` never wrote `source`, so every place saved to Favorites vanished on
the next start. `from_dict` now accepts an empty stream URL when the
`station_uuid` is a `browse:` node id, and `to_dict` writes `source` when it
is set (so a directory station's record is byte-for-byte what it was).
Regression: `tests/unit/core/radio/test_saved_places_survive_restart.py`.

### 23.13 Limits, stated rather than hidden

- YouTube rules see saved videos and playlists and followed channels. Uploads
  in a followed channel's feed are fetched over the network as the listener
  browses and are not kept on disk, so rules do not see every new upload, and
  there is deliberately no "every new upload" starter.
- Station rules see Favorites, tagged stations and recently played stations,
  not a whole directory.
- Rules run while the window is open (L-15).
- A place opens Browse Stations at its top level (L-30).

**Tests.** `tests/unit/core/lineups/` (`test_lineup_merge.py`,
`test_lineup_rules.py`, `test_lineup_sources.py`,
`test_lineup_store_and_ops.py`), `tests/unit/ui/lineups/`
(`test_lineups_window.py`, `test_lineups_apps.py`) and
`tests/unit/core/radio/test_saved_places_survive_restart.py`. The Radio
tutorial **Build a lineup that fills itself** (`core/radio/tutorials/lineups.py`)
and Chapter 17 of the user guide teach it.

## 24. Lyrics, and a web page in Add Custom Station (4.0.0, 2026-10-15)

### 24.1 Lyrics: the words of the song on the air, on request

**Why.** Song History has shaped its clipboard text for "someone pasting into
a lyrics or store search" since it shipped: the app imagined the listener
leaving to look the words up. This removes the trip. The plan, with its
reasoning, is the 2026-09-22 LRCLIB plan (xradio1).

**The contract.**

- **Playback > Lyrics...** (`radio.lyrics`, **Ctrl+Alt+B**) and a **Lyrics**
  button in Song History (Alt+Y). The plan asked for Ctrl+Alt+L; in Quill
  Radio that is Resume Last Station on Launch, and B was the one Ctrl+Alt
  letter left. Quill Media Player, where Ctrl+Alt+L is free, uses it.
- The lookup key is the station's own now-playing title, parsed into artist
  and title by `core/radio/now_playing.py`. A title with no artist is not
  looked up: a search by song name alone answers with somebody else's song too
  often.
- The words come from LRCLIB through the shared, wx-free client
  `quill/core/lyrics/lrclib.py` (`search()`), which Quill Media Player also
  uses. One reviewed egress site; HTTPS through the verified TLS context; a
  descriptive User-Agent; requests at least 250 ms apart; one honoured
  `Retry-After` on 429; a 404 is "no lyrics", never an error.
- **Consent is the command.** Nothing is fetched until the listener asks: no
  lookup as titles change, none in the background, none in Safe Mode.
- **Memory only.** Looked-up lyrics are cached for the session and never
  written to disk (`lrclib.CACHE_ON_DISK = False`), so nothing about what
  somebody listened to is stored. This is a default awaiting Jeff's decision
  (plan section 9); the constant is the one place to change it.
- **The window** (`quill/ui/media/lyrics_window.py`, shared with the Player)
  is titled "Lyrics: <song> by <artist>" and holds the words in one read-only
  text control with focus; Escape, Ctrl+W and Ctrl+F4 close it. Radio shows
  plain words and never follows along: a stream gives no position within the
  song, and a confidently wrong "now" line is worse than none.
- **What is spoken** (GATE-13): "Looking up lyrics for <song>..." at the
  press; then either nothing (the window opens and the reader reads it), "No
  lyrics found for <title>." (also for a network failure; never the error
  text), "<title> is an instrumental; it has no lyrics.", or the reason there
  was nothing to look up.

**Tests.** `tests/unit/core/test_lrclib.py`, `tests/unit/apps/test_radio_lyrics.py`,
`tests/unit/apps/test_player_lyrics.py`, `tests/unit/ui/test_radio_lyrics_wiring.py`.

### 24.2 Add Custom Station accepts a station's web page (#36)

**Why.** John Gassman added `https://www.altitudesportsradio.com/` (Altitude
Sports Radio, Denver, home of the Nuggets) and heard "source not supported":
the engine had been handed a web page. What the site really plays, found
2026-10-15 from its own pages: two Triton Digital web players,
`player.listenlive.co/20551` (92.5 FM, mount `KKSEFM`) and `/48751` (950 AM,
`KKSEAM`), each an ordinary StreamTheWorld MP3 and HE-AAC stream with no
token, no DRM and no sign-in. Three faults stood between the listener and it:

1. `triton.callsign_from_page` read the callsign only from the station-logo
   asset name, and the 92.5 FM player has no logo. It now also reads the
   mount from the player's inline configuration (`"mount":"KKSEFM"`).
2. The player links Triton's own help article, whose address contains
   `/stream`; the scan offered it first. Help-centre hosts are now dropped,
   and a `player.listenlive.co/<id>` page is a player page: followed, never
   offered, and not re-fetched when it links to itself.
3. A Triton station's MP3 and AAC mounts counted as two choices, so neither
   recovery nor anything else could call a Triton player unambiguous.
   `core/radio/stream_pick.py` groups candidates by station first and prefers
   MP3.

**The contract.** When the Stream URL is plainly a web page
(`core/radio/address_kind.is_web_page_address`: a player page, a site's home
page on the standard port, or a `.html`-style page; never an address with an
explicit port, which is how Shoutcast streams from a root), Test and OK first
run the Find Streams scan on the host's task manager. One station: its stream
goes into the field (a StreamTheWorld MP3 mount as its lasting
`livestream-redirect` address), the homepage and name are filled when empty,
and the button carries on. Several stations: they are named and nothing is
saved. None, or unreachable: one sentence says so, and pressing again uses the
address as typed. Every outcome is spoken, because the status line is not
focused. Not in Safe Mode (no resolver is offered).

**Tests.** Recorded pages and provisioning answers in
`tests/unit/core/radio/fixtures/altitude/` drive
`tests/unit/core/radio/test_altitude_stream.py`; the dialog is
`tests/unit/ui/test_radio_add_station_page.py`. Nothing touches the network.

## 25. FreeRadio ideas: a time-shift buffer on disk, tiered seek, and Identify This Song (4.0.0, 2026-10-15)

Three of the deltas from the FreeRadio study (`xradio2.md`, sections 4.1, 4.3
and 4.4). Its section 6.1 -- recordings must not open a fresh connection and
capture a station's pre-roll advert -- landed the same night as a recording
fix, and Identify This Song follows the same rule.

### 25.1 The time-shift buffer lives on disk

- **R-TS-1.** The live DVR buffer (mpv's demuxer back-cache) is kept on disk
  (`cache-on-disk`) for a listener-chosen length: `RadioHistory.timeshift_minutes`,
  one of 0, 30, 60 (default), 120, 180 or 300. 0 is the pre-2026-10-15
  in-memory buffer (50 MiB, about 45 minutes), writing nothing to disk.
  Preferences > **Time-shift buffer**; applied to the running engine at once,
  in effect from the next load.
- **R-TS-2. Bounded.** The length becomes a byte cap sized for 320 kbps (so
  the chosen length is a floor for ordinary streams), and the cap never
  exceeds half of the drive's free space after a 1 GiB reserve. A drive too
  full for even the old 50 MiB goes back to memory. mpv enforces the cap.
- **R-TS-3. Machine-local.** The buffer lives under
  `paths.machine_local_dir()/radio-timeshift`, never a synced custom data
  folder.
- **R-TS-4. Nothing outlives the session.** Each engine writes into its own
  `session-<pid>-<token>` folder; mpv deletes its file on close
  (`cache-unlink-files=whendone`), `terminate()` removes the folder, and the
  first configure of the next session sweeps every other folder. A file still
  held open by another running copy cannot be deleted on Windows, so that
  folder survives the sweep. If the folder cannot be made, that load buffers
  in memory instead of failing.
- Pause, rewind, forward and Back to Live are unchanged in behaviour.
  Code: `quill/core/radio/timeshift.py` (pure, strict-typed),
  `MpvRadioEngine.configure_timeshift`; tests
  `tests/unit/core/radio/test_timeshift.py`,
  `tests/unit/ui/test_radio_mpv_load_contract.py`.

### 25.2 Tiered seek by tap count

- **R-SEEK-1.** Rewind and Forward (Ctrl+Shift+Left/Right, the same keys as
  before, in the main window and through the transport table in every other
  window) move by the size of the burst: one tap 12 seconds, two taps a
  minute, three or more five minutes; a held key 5 seconds per auto-repeat
  (presses closer than 90 ms are auto-repeat).
- **R-SEEK-2. One seek per burst, sized for the final count.** Taps do not
  accumulate. The burst ends after 0.45 s of quiet; a press in the other
  direction settles the burst in progress first.
- **R-SEEK-3. Say where you landed.** The one announcement is the resulting
  position -- "N behind live" on a live stream, "position of length" on a
  bounded source -- never the distance moved, which the listener already
  knows (GATE-13).
- **R-SEEK-4. Refusals are immediate.** Nothing playing, or a live stream with
  no buffer (the Windows Media engine), is said at the first press.
- Menu items renamed **Rewind** and **Forward** (were "... 30 Seconds").
  Code: `quill/core/radio/tiered_seek.py`, `quill/ui/radio/tiered_seek_ui.py`;
  tests `tests/unit/core/radio/test_tiered_seek.py`,
  `tests/unit/ui/test_radio_tiered_seek_ui.py`.

### 25.3 Identify This Song (AcoustID + Chromaprint)

- **R-ID-1.** Playback > **Identify This Song** (Ctrl+K; palette
  `radio.identify_song`) fingerprints the last 60 seconds of what is playing
  and asks AcoustID which recording it is. The sample is dumped from the
  playing buffer (`dump-cache`), never a new connection, so a pre-roll advert
  is never what gets recognised (`xradio2.md` 6.1).
- **R-ID-2. A key, empty by default.** AcoustID requires an application key.
  It is stored in the Windows credential store (`quill:radio:acoustid:key`),
  entered in Preferences > **AcoustID key for song recognition**. With no key
  the command says so, names acoustid.org/new-application and where the key
  goes, and touches nothing else.
- **R-ID-3. fpcalc is not bundled.** Chromaprint's `fpcalc` is looked for in
  `{QUILL_APP_ROOT}\tools\chromaprint`, the runtime's `tools\chromaprint`,
  `<data>\tools\chromaprint`, then the PATH, and only a file named
  `fpcalc[.exe]` is ever run, through `run_subprocess_safely` with a fixed
  argument list. Missing, the command says where to get it and where to put it.
- **R-ID-4. Only on request.** One reviewed egress site
  (`core/radio/acoustid.py::_post`): the key, the fingerprint and its length,
  never audio. Refused in Safe Mode. The keypress is the consent.
- **R-ID-5. A guess is called a guess.** "Best guess: X by Y, N percent sure",
  plus up to two other strong candidates; below 50 percent it is an honest
  "no match" with the reason recognition can miss on radio. Errors (a rejected
  key, no connection) are their own sentences, never a support code.
- Needs the mpv engine; on Windows Media the command says so.
  Code: `quill/core/radio/acoustid.py`, `chromaprint.py`, `song_recognition.py`,
  `quill/ui/radio/song_identify_commands.py`; tests
  `tests/unit/core/radio/test_song_recognition.py`,
  `tests/unit/ui/test_radio_song_identify.py`.
- **Open (not in 4.0):** the project needs a registered AcoustID application key if one is
  ever to be bundled the way the Podcast Index key is; until then each
  listener registers their own.

## 26. Radio extras from the FreeRadio study (4.0.0, 2026-10-16)

Jeff's todo P3 "Radio extras". Where xradio2 (the 2026-09-24 FreeRadio study)
specifies an item, it is followed; where it does not, the sensible minimum is
built and said to be one.

### 26.1 Mark many, delete once (xradio2 4.10)

- In both favourites trees (main window and Manage Favorites), `.` (or the
  keypad decimal point) marks or unmarks the selected station and says "Marked.
  3 marked." The row text ends "(marked)", so arrowing past it says so with
  nothing announced.
- **Delete** with any marks removes every marked station after **one**
  confirmation that says how many ("Delete 5 stations?", No by default), then
  says "Deleted 5 stations." (GATE-BULK-COUNT). With no marks, Delete is the
  single-row remove it always was. **Ctrl+Shift+Delete** clears the marks.
  Context menu: **Mark for Deleting** (.), **Remove N Marked...** (Delete,
  replacing the single-row Remove... while marks exist, so Delete has one
  claimant) and **Clear Marks** (Ctrl+Shift+Delete).
- Folders cannot be marked (deleting a folder keeps its stations). Marks are per
  window and never saved. The cursor lands on the next surviving station.
- The spec says `.`; the todo suggested Space. Space stays the tree's own key
  (and pauses the playing row), so `.` it is.
- Extended on 2026-10-17 to Radio Recordings, Browse Stations and the
  Schedule Recording list: see section 29.2.

### 26.2 Resume earcon (xradio2 4.5)

- Paused to playing posts `radio_resumed` (a short tape-spool sweep) instead of
  `radio_playing`, through `post_cue`, so App Sounds (Alt+Shift+M) and the
  per-event disable list apply. Pausing still has no earcon.

### 26.3 A second device: background station and mirror (xradio2 4.6, 4.7)

- **Audio > Background Station on Another Device...** (`radio.background_station`,
  Alt+Shift+B): a favourite, a device other than the main one, and a level (20
  to 100 percent of the main volume). Rules, copied from FreeRadio: its volume
  is its level times the main volume (muted with it); it pauses when the main
  player pauses and resumes with it; Stop, errors and station changes on the
  main player leave it playing.
- **Audio > Mirror to Another Device...** (`radio.mirror_output`, Alt+Shift+D):
  the main player's station on a second device, following station changes,
  pause, stop and volume.
- One second player at a time; choosing either while one runs offers to turn it
  off. Off by default and never remembered across a restart. Needs the mpv
  engine; without it the command says so. Drift between the two players is
  stated in the guide rather than engineered away.

### 26.4 A system-wide key per favourite (xradio2 4.9)

- **System-Wide Key...** on a station's context menu in either tree (standalone
  Quill Radio only). Empty by default. The key must have Ctrl or Alt, must not be
  a key any family app uses (menus and system-wide keys, through
  `family_chords.show_hide_key_problem`), another favourite's key or Radio's
  show/hide key, and must not be held by another program
  (`hotkey_conflict.claimed_by_another_application`). A refused key is said with
  its reason and nothing changes.
- Pressing it plays the station and says "Playing X."; the window is not raised.
- Stored in `radio_favorite_hotkeys.json`, apart from the favourites file, so a
  backup or import never carries a key into a keyboard where it collides.

### 26.5 What's New in one key (no spec; the minimum)

- **Community > What's New** (`radio.whats_new`, Alt+Shift+N) says one
  sentence built from Quill Radio's unread notification-centre entries: new
  episodes (with show names), new videos (with channel names), reminders that
  went off, and other notices, each with its number; "Nothing new since you
  last looked." otherwise. What it said is marked read; the entries stay.

### 26.6 Reminders read the station's note (no spec; the minimum)

- A station reminder's announcement (and so its toast and notification-centre
  entry) ends with "Your note: ..." when the listener keeps a Note to Self on
  that station's stream. Not repeated when it matches the reminder's own note.

### 26.7 Not in 4.0

- Pitch shift / station crossfade (xradio2 4.11 and 4.12, which xradio2 defers
  and places in Player or Studio first). Song-boundary recording (xradio2 4.8),
  listed here at first, was built afterwards: see section 29.1.

### 26.8 Public receiver discovery and native FM-DX tuning

- **Radio Receivers** (Ctrl+Alt+Shift+F7) discovers attributed FM-DX and
  AetherSDR KiwiSDR listings. Search and type/access filters do not rebuild
  the dialog or occupy a receiver. Failed providers and cached-data age are
  explicit. Manual public HTTPS entries are supported.
- A selected FM-DX receiver exposes separate Preview and Apply actions.
  Unknown tuning permission is never changed. Apply rechecks the operator's
  guest controls, sends one frequency command, waits for confirmation, and
  reports RDS and signal data when available. Stop/release behavior and
  operator time/session limits are not bypassed.
- Named presets retain frequency, mode and filter for a stable receiver
  identity through backup and restore. Range and mode controls come from
  the receiver where available; unsupported presets are not silently retuned.
- KiwiSDR and OpenWebRX use the receiver-advertised range and native policy
  fields where their directory/session reports them. Browser handoff remains
  available when native playback or tuning is unavailable.

### 26.9 Cross-app listening portability

- Audition search results keep filters and the focused/playing/multiselected
  rows distinct, reject late older-search responses and provide Go to Playing
  Item and retryable pagination.
- Listening queues expose explicit scope, review downloading/copying choices,
  preserve order and public episode identities, reject expiring links, and
  support cancellable transfer to folders, removable media or XSPF.
- Pinned listening slots are opt-in, named, stable and routed through one
  global-hotkey owner across running QUILL apps.
- Audio-device transitions distinguish output, monitor and recording input,
  preserve private monitoring, and honor fallback/wait/pause choices.
- Live moments retain precise source, start/end, gaps and segment identity,
  and hand off retryably to Studio or a local file.
- Listening notes retain source identity and replay position, export with real
  headings and descriptive links, and remain local until explicit export/share.

## 26a. Dictate Here through QUILL Transcribe (4.0.0, 2026-10-16)

Edit > Dictate Here, `app.dictate_here` on Ctrl+F11 in `APP_KEYMAPS["radio"]`
(the editors' Start Dictation key, family rule 2; plain F11 stays Full Screen
in the video window). Quill Radio loads no speech engine: the command sends
QUILL Transcribe a `start` request, or launches it with `--tray
--dictate-here`, and says only what QUILL Transcribe will not (Inkwell busy,
not installed, starting). One `wx.EventFilter` answers the key in text fields
of Radio's other windows, such as Search Stations, where the main window's
accelerators never reach. Shown only where `is_app_released("transcribe")`. QUILL Transcribe releases on 2026-11-01 and is in `RELEASED_APPS` from 2026-10-16 (Jeff's decision on todo P2 item 19), so every public build carries the item. (Until 2026-12-01 the QuillVille menu and the tray menu also listed **Open QUILL Transcribe**; both were removed then.)
Shared with QUILL Cast (`quill/ui/dictate_here_ui.py`); dict.md D-16, and the
dictation design record section 30.

## 27. Station details and the signed station pack (4.0.0, 2026-10-16)

Jeff's todo P2 #33, the "Radio station data program" planned on 2026-10-11 from
a study of Jamal Mazrui's RadioTrail (DbDo, MIT licence): enrich stations once,
on the project's side, and ship the result as a signed pack, rather than
probing tens of thousands of streams from every listener's computer. The
approach is ported; no data of his is used. Design record:
`docs/design/2026-10-16-station-pack-format.md`.

### 27.1 The data terms are not settled, so the machinery comes first

- Which outside sources may feed the pack, and under which licence, is Jeff's
  decision and has not been made. The build therefore reads only **approved
  sources**, and the only approved ones read data the project already ships:
  the Community Picks catalogue (the project's own) and a station catalog
  generation as Radio already bundles it (no new facts; call sign and
  frequency are read out of each station's own name).
- Radio Browser redistribution, Wikipedia (CC BY-SA 4.0), ICY self-description
  and home-page meta text are listed as `PENDING_SOURCES` and never read. Adding
  one is a named, documented step in `quill/core/radio/enrichment/sources.py`.
- Nothing in this change fetches anything, on the build side or the client.

### 27.2 The pack

- Three files: `station-pack.json.xz` (canonical, sorted JSON, xz-compressed,
  byte-identical for identical input), its Ed25519 sidecar
  `station-pack.json.xz.minisig` (written by `quill.tools.signing.sign_artifact`,
  the project's one signature writer), and `station-pack-manifest.json` (build
  time, SHA-256, size, station count, sources, signed or not).
- Each station record carries its facts, the day they were last confirmed, the
  credit line its licence requires (if any) and, per field, the source it came
  from.
- `scripts/build_station_pack.py` builds it. The signing key is the publisher
  key's seed in `STATION_PACK_SIGNING_KEY`, from the environment only. Without
  it the pack is written **unsigned** (and any old signature beside it is
  removed); `--require-signature` makes that a failure instead. A key that is
  not the one in `quill-pub.key` is refused before anything is signed.
- `.github/workflows/station-pack.yml` runs it weekly (Mondays 06:17 UTC) and
  on demand, verifies the result exactly as the app would, and keeps a trusted
  pack as a workflow artifact for 90 days. It publishes nothing.

### 27.3 The client

- The pack is installed into its own SQLite store
  (`<machine-local data>/radio-enrichment/stations.db`), not into the station
  catalog: the catalog rebuilds on any schema change, and the two arrive on
  different schedules. Migrations run forward through `PRAGMA user_version`; a
  store from a newer build is recreated (it is derived data).
- **Trust:** the signature is checked against the publisher key bundled with
  the build before a byte is decompressed or parsed; the manifest hash, size
  ceiling and format version are checked next. Anything refused leaves the
  installed facts untouched, because an import replaces everything inside one
  transaction. A pack no newer than the installed one is skipped.
- Where a pack comes from: a build may ship one in
  `quill/data/radio-enrichment/`, installed the first time Station Details
  opens (on the task manager). **No download exists yet**; fetching the weekly
  pack needs a consent setting, an egress-audit entry and a decision on where
  packs are served.

### 27.4 Search and the details pane

- **View > Station Details...** (`radio.station_details`, Alt+Shift+I): a
  search field, a results list and a read-only details box, each labelled and
  each with F1 help; Close carries no access key.
- Search is FTS5 with bm25 weights: name and identity (call sign, frequency)
  highest, then slogan, then format and tags, then place, then description,
  owner and summary. "98.5", "98.5 FM", "1090 AM", "KIRO" and "KIRO-FM"
  normalize to the same index terms. The search accepts a home state as a
  tie-break (no setting offers one yet). Only when
  the index finds nothing, and the listener presses Enter, is a close-spelling
  match on names offered (it reads every name, too slow per keystroke).
- Every result says why it matched ("matched slogan: ..."), which GATE-13
  allows because the reader cannot know it. Typing is silent; Enter moves to
  the results, or says "No stations match ..." when there are none.
- Details are one labelled line per known fact, then "Where these facts came
  from" and any credit line. When the playing station is in the pack, the
  window opens on it.

### 27.5 Not in 4.0, and what waits on Jeff

- The data terms (27.1), the production signing secret, the schedule, where
  packs are served and whether release builds bundle one.
- Download and update of the weekly pack, a "Check for Station Updates"
  command and its setting; delta packs; the browse tree's details pane showing
  pack facts; the "matched:" reason in Search Stations' own results.

## 28. Escape walks back out of a category (4.0.0, 2026-10-16)

Todo item 43. In Browse Stations, Enter on a category (a country, a
language, a genre, an Apple storefront) opens it, as it always has. Escape
with the tree focused now goes back to that category's own row and folds it,
one level per press; only on a top-level source does Escape close the window
(`quill/ui/radio/browse_keys.back_to_category`). The Find box keeps its text,
and the player keeps playing: no transport key is taken. Apple's storefront
rows say "Apple chart for this country, any language", and Podcast Index's By
Category says it is worldwide and any language, so a country chart is not
mistaken for a language filter.

## 29. One file per song, and marks in every list (4.0.0, 2026-10-17)

Todo D.3. Pitch shift and crossfade (xradio2 4.11 and 4.12) stay deferred, as
the spec recommends; nothing was built for them and they remain on the list.

### 29.1 Split a recording at each song change (xradio2 4.8)

- **Opt-in.** `RecordingSettings.split_at_song_changes` (default off),
  **Split the recording at each so&ng change** in Recording Settings (Alt+N).
  It applies to every kind of recording: Record Now, Record Station and
  scheduled.
- **Signal.** While a recording with the setting runs,
  `quill/core/radio/recording_song_watch.SongSplitter` reads the *recorded*
  stream's ICY `StreamTitle` every 10 seconds (`icy.read_stream_title`, the
  same one short side connection What's Playing uses; the recorded stream, not
  the playing one, because a scheduled recording often runs while something
  else plays). A change is placed at the midpoint between the last poll that
  heard the old title and the first that heard the new one. Titles that are the
  station talking about itself are ignored by Song History's own rule
  (`song_history.is_noise_title`).
- **Cut after, never during.** Restarting ffmpeg at each change would drop
  audio and replay the connection advert into every song. The recording is
  made as one file; once it is finished (after the pre-roll trim, the join of
  any reconnect parts and the exact OptiLab pass), `recording_split` cuts it in
  one ffmpeg pass with the segment muxer and `-c copy -map 0:a
  -reset_timestamps 1`, so every packet lands in exactly one song file. Cut
  points move back by whatever the pre-roll guard trimmed from the front
  (`OpeningGuard.take_lead_trim`).
- **Safety contract (as `recording_join`).** Songs are written to a private
  `.quill-splitting-*` folder beside the recording, verified (the planned
  number of files, none empty, together at least 90% of the source), moved into
  place, and only then is the whole recording deleted. Any failure removes what
  the split wrote, leaves the recording exactly as it was, and says why.
- **Names.** `<recording name> - NN <Artist - Title>.<ext>`: sanitised (no
  characters Windows forbids, no trailing dot or space, no device names, at
  most 80 characters of song), numbered so they sort in play order, made unique
  against the folder and each other with " (2)".
- **Short pieces.** A change less than 20 seconds after the previous cut is
  folded in (the later title names the piece); a change within 20 seconds of
  the end is dropped.
- **Kept whole, and said so,** when no change was heard, the container cannot
  be split (`.mp3 .ogg .opus .flac .wav .aac .m4a .ac3 .mka` can), FFmpeg is
  missing, the parts could not be joined, or the stream dropped and reconnected
  (the reconnect gap is missing from the file but not the clock, so every later
  cut would be wrong).
- **Spoken outcome** through the recorder's `on_parts_joined` sentence
  callback: "Split X into 12 songs, starting with Y." or "Kept X as one
  recording: <reason>."
- Limit: a cut can be a few seconds off (poll interval plus the station's own
  title lag). No audio is ever lost; it is in the neighbouring file.

### 29.2 Marks in Recordings, Browse and the schedule list (xradio2 4.10)

The favourites' keys, words and question, now shared in
`quill/ui/radio/marks_shared.py` (favorites_marks re-exports them):

- `.` marks or unmarks the selected row and says "Marked. 3 marked."; the row
  text gains "(marked)". **Delete** with marks acts on every marked row after
  one question that says how many (No by default); **Ctrl+Shift+Delete** clears
  them and says how many. With nothing marked every list behaves as before.
- **Radio Recordings** (`recordings_marks.py`): finished recordings only (a
  recording in progress or a scheduled row says why it cannot be marked).
  "Delete 3 recordings?"; the files are held for one Ctrl+Z that restores them
  all; the cursor lands on the nearest survivor. The Remove... button follows
  the same rule as Delete.
- **Schedule Recording** (`schedule_marks.py`, which also took over the list's
  key handler and Shift+F10 menu under GATE-11): "Delete 4 schedules?". A
  single Delete still removes the selected schedule without asking, as before.
  The Shift+F10 menu gains Mark for Deleting, Remove N Marked... and Clear
  Marks, and drops its one-row Delete row while marks exist (one claimant per
  key).
- **Browse Stations** (`browse_marks.py`): only rows Delete can remove (saved
  YouTube video or playlist, followed channel, a server you added, a
  favourite station anywhere in the tree). "Delete 4 items?" through Browse's
  own question, so its Don't ask me again is honoured; each removal runs the
  single-row code (`browse_delete.remove_stored_now` / `unfavorite_now`), and
  every branch that lost a row reloads. Marks are keyed by node id and the row
  label is drawn through `browse_marks.row_text`, so a reloaded branch keeps
  "(marked)".
- **Actions that ignore marks explain themselves.** Play and Open in Folder
  (Recordings), Edit, Duplicate and Enable/Disable (schedule) and Enter
  (Browse) act on the selected row; while rows are marked the first such
  action adds "That used the selected row only; 3 rows are still marked for
  Delete." Once per set of marks (`RowMarks.ignored_note`), so it is not said
  on every keystroke.
- Marks are per window and never saved.

## 30. Whole networks, Slider Keys, and Help > What's New (4.0.0, 2026-10-25 and 26)

### 30.1 181.FM, laut.fm, Big R Radio and 1.FM

A listener in Hawaii asked for 181.FM by name.

- **181.FM** is a Browse Stations root branch (`one81`), between SomaFM and
  TuneIn: every channel the network lists, about eighty, by the network's own
  genres with **All stations** first, explicit channels named as such and the
  Christmas genre marked seasonal. It reads the station list 181.FM's own site
  plays from (`quill/core/radio/one_eighty_one.py`), keeps the last good copy
  for a day, and falls back to a snapshot shipped with the app
  (`one_eighty_one_snapshot.py`), so it never browses empty.
- **laut.fm** is the next branch (`lautfm`): listener-run stations by the
  platform's most-listened genres, through laut.fm's documented public API
  (`quill/core/radio/laut_fm.py`). Both branches share the genre protocol
  handler (`browse_genres.py`).
- **Search.** Both are Search Stations sources (`181fm`, `lautfm`; fourteen
  sources, all on by default), Search All Sources targets, and Find in this
  folder uses each one's own search (`branch_find.py`). A network that cannot
  answer leaves the other sources' results intact.
- **Networks > Music** gains 181.FM, Big R Radio and 1.FM as Radio Browser
  nodes with a `name_prefix`, so each keeps only stations named for it, each
  stream once ("1.FM" must not bring in "011.FM" or "Radio 1.FM"). Big R and
  1.FM publish no station list a player may use (1.FM's needs a private key),
  so the directory's own entries are the honest route. DI.FM is not added: it
  is a paid service.
- **Existing profiles** see the new branches and search sources once
  (`SOURCES_EPOCH` 5, `SEARCH_SOURCES_EPOCH` 3), even if they chose their
  sources before these existed. Every new stream carries now-playing.

### 30.2 Slider Keys, one choice for the family

A listener said his full volume read as the bottom of the scale: Home on the
trackbar is its start. Requirement: in the default layout, **Up is more**,
Home and End go with Up and Down -- Up, Page Up and Home raise a slider (Home
is the top, 100 percent on a volume) and Down, Page Down and End lower it (End
is 0). Some listeners know the trackbar's own keys and expect them, so the
family offers **As Windows sliders** too: Down, Page Down and End raise it, Up,
Page Up and Home lower it. Right is more and Left is less in both.

- One choice for every app, not a field in each app's settings:
  `slider_keys.json` in the shared data folder (`quill/core/slider_key_layout.py`),
  read with a modification-time check at each key press, so a change in one
  app applies in the others at once.
- A **Slider Keys...** button in Preferences of Quill Radio, QUILL Cast, the
  Media Player and QUILL Studio, with no access key (GATE-14): a two-row
  single-choice list, on the current choice; the outcome is spoken, or "Slider
  keys unchanged."
- Ctrl+Up and Ctrl+Down, the volume keys that work from anywhere, are not
  changed; Shift, Ctrl and Alt chords are left to the frame.
- Because the keys move the slider through `SetValue`, which Windows does not
  report as a value change, each move raises `EVENT_OBJECT_VALUECHANGE`
  itself, so the screen reader speaks the new value rather than the old one.

### 30.3 Help > What's New

**What's &New** (Ctrl+Shift+F1), on the Help menu after Release Notes, opens
the changelog as HTML in the browser (`quill/ui/whats_new.py`), on the key
every standalone QuillVille app gives it. N rather than W, which What Is This?
owns. It is distinct from **Community > What's New** (Alt+Shift+N), which says
what arrived since the listener last looked. A changelog that cannot be found
is said, not silent.


## 31. Ideas from BlindRadio (4.0.0, 2026-11-07)

BlindRadio, by serrebidev (MIT, https://github.com/serrebidev/blindradio), is a
screen-reader-first radio player written in Rust. Its ideas, and in one case its
data, were reviewed on 2026-11-07 (`docs/design/blindradio-review-2026-11-07.md`)
and the best of them built here. No BlindRadio code is included; its network table
is, under its MIT notice. Each module built from one of its ideas credits it in its
docstring. The program's status and remaining tasks are in
`docs/design/blindradio-ideas/blindradio-ideas-status.md`; each piece's notes are in
the same folder.

### 31.1 Curated networks with direct stream addresses

`quill/core/radio/curated_networks.py`, `quill/data/radio_networks.json`,
`scripts/refresh_radio_networks.py`. The Networks branch carries 20 networks (516
channels) whose channels are pinned to each operator's own published stream, from
BlindRadio's curated table, each with a recorded origin. A curated network that
`replaces` a Radio Browser query takes its id and place (BBC, ABC, MPR, Big R
Radio), so no network is shown twice and saved browse positions still resolve.
Listing them makes no request; playing one reaches only the operator's stream.
Every address is HTTPS unless the row states why not (one: WFUV, an incomplete
certificate chain). A hand-run tool re-probes every address (GET, 200, audio type,
4096 bytes, close) and refreshes NTS and Radio Record from their own keyless APIs;
it never runs in the app, tests or CI. Excluded: seasonal-only channels, Bauer
brands (withdrawn from third-party apps), keyed streams, SomaFM (retired here
2026-10-31). Two new groups: Commercial radio, Christian radio.

### 31.2 IPRD, and directories refused on their terms

`quill/core/radio/iprd.py`, `browse_iprd.py`. The International Public Radio
Directory, an MIT-licensed open catalogue on GitHub Pages, as a root branch: By
Country and By Genre (top 100), paged 100 at a time with a counted More... row, and
a Find Stations source. One reviewed egress site, fetched only on a user's open or
search, cached a day. Refused after reading their terms on 2026-11-07:
Internet-Radio.com (streaming only through its own player or players it
facilitates; copying the site forbidden; HTML only), radio.net's tag browse (its API
host's robots.txt disallows everything; private use only), Online Radio Box (terms
forbid reuse; robots disallow its JSON), Airable (NDA catalogue), vTuner
(personal-use terms). TuneIn lists a station once when it appears both in its local
list and in a category.

### 31.3 What the Station Played (radio.station_playlist, Alt+Shift+H)

`quill/core/radio/station_playlist.py`, `station_playlist_parsers.py`,
`quill/ui/radio/station_playlist_dialog.py`. A station's own published playlist,
beside Song History and never merged with it. The source is chosen from the stream
URL only, by exact host and path pattern, never by station name: AzuraCast
(`/listen/<shortcode>/`, kept only when the answer names the same shortcode), KEXP,
BBC (service id from the stream path, ten rows, relative times kept as phrases),
Radio Paradise (channel from the stream name), Live365, laut.fm and Triton (mount
tried as given, without `_SC`, then without `AAC`). One user-initiated GET on the
task manager, HTTPS only, 12 s timeout, 2 MB cap, refused in Safe Mode. The window
states its provenance and offers Copy, Send to Clip Library, Song Details and
Lyrics through Song History's own code. A station with no published list is told
so in one sentence with no request made.

### 31.4 Song marks, adaptive cushion, per-station time-shift length

`quill/core/radio/song_marks.py`, `cushion.py`, `quill/ui/radio/song_marks_ui.py`,
`mpv_live_extras.py`, `quill/apps/radio_timeshift_menu.py`.

- **Song marks (R-TS-MARKS).** Every non-noise title change while the time-shift
  buffer runs marks the buffer. Sources: mpv's timed metadata (marked at
  `time-pos`) and the out-of-band title reader (marked at the live edge); two
  sightings of one title within 60 s keep the earlier position. Previous Song
  (Alt+Shift+Left) restarts a song more than 3 s in, else goes to the one before;
  Next Song (Alt+Shift+Right) past the last returns to live; Which Song Is This?
  (Alt+Shift+W). Save This, Previous, Next and All (Ctrl+Alt+F8, F6, F7, F5) write
  each song with mpv `dump-cache` (no re-encode) to the recordings folder, named by
  the recorder's pattern plus the song name, never overwriting. After a jump the app
  speaks the title and the distance from live and nothing else (GATE-13). Marks are
  cleared on every load.
- **Adaptive cushion (R-TS-CUSHION).** On each `paused-for-cache` stall,
  `cache-pause-wait` steps 3, 9, 15 s; one clean minute restores 1 s; every load
  resets it. Not announced.
- **Per-station length (R-TS-STATION, Alt+Shift+T).** A favorite may override the
  global time-shift length (`timeshift_minutes`, -1 follows Preferences); applied
  before each load, including the engine-fallback path.

### 31.5 Scrobbling and AudD recognition

`quill/core/radio/scrobble_tracker.py`, `scrobble_queue.py`, `scrobbling.py`,
`listenbrainz.py`, `lastfm.py`, `audd.py`, `radio_credentials.py`,
`quill/ui/radio/scrobble_commands.py`, `scrobble_signin.py`,
`quill/apps/radio_preferences_scrobble.py`.

- **Scrobbling.** ListenBrainz (user token), last.fm and Libre.fm (desktop sign-in
  through the browser), each off by default. A song counts after a minute heard,
  because radio gives no length for last.fm's half-or-four-minutes rule. The
  playhead, not the broadcast, is the clock: time-shifted listening counts when
  heard, and a pause adds nothing. Fed from the `record_song` choke point; a
  5-second timer runs only while a song is followed. Failed scrobbles wait in a
  capped on-disk queue (500 per service, 14 days, backoff to an hour); a lost
  sign-in is said once. Tokens and session keys live in the credential store. The
  last.fm app key ships as a gitignored build-time module
  (`tools/generate_lastfm_api_key.py`, from `QUILL_LASTFM_API_KEY` and
  `QUILL_LASTFM_SHARED_SECRET` or their `_FILE` forms); the listener's own pair
  wins. Egress: `scrobble_http.py::post`.
- **AudD.** A second service for Identify This Song, chosen in Preferences;
  AcoustID stays the default. Sends a 20-second clip from the playing buffer with
  the listener's own token, only on the command; the answer maps into AcoustID's
  `Match`. Egress: `audd.py::_post`.

### 31.6 Dial tuning (radio.dial_tuning, Alt+Shift+U)

`quill/core/radio/dial_tuning.py`, `dial_hiss.py`, `quill/ui/radio/dial_tuning_ui.py`,
`dial_warm_pool.py`, `dial_hiss_player.py`, `dial_tuning_commands.py`,
`quill/apps/radio_preferences_dial.py`. Design agreed with Jeff on 2026-11-07:
`docs/design/blindradio-ideas/dial-tuning.md`; as built:
`docs/design/blindradio-ideas/dial-tuning-built.md`.

- **R-DIAL-OFF.** Ships off; seven `RadioHistory` settings (`dial_*`), all in
  Preferences under "Tune as I move through stations". Alt+Shift+U toggles and says
  the new state.
- **R-DIAL-ROWS.** Only live station lists tune: Favorites, Browse folders of
  stations, Networks, Search results. Never folders, recordings or episodes, YouTube,
  Spotify, rows needing a network resolve (TuneIn, Apple), or the on-demand Browse
  roots. Only while the list has focus.
- **R-DIAL-SETTLE.** Plays after the wait (default 350 ms); rows under 150 ms apart are
  a held key and defer the tune.
- **R-DIAL-QUIET.** Nothing spoken on a move (GATE-13). While passing through: no state
  earcons, no failure sentence, no RadioBrowser click.
- **R-DIAL-COMMIT.** Enter on the tuned station reconnects (fresh time-shift buffer) and
  from then on it is an ordinary play. Passed-through stations are kept out of Recently
  Played, Song History, Listening Statistics, scrobbling and per-favorite volume.
- **R-DIAL-WARM.** At most three mpv players. Up to two neighbours, warmed once the
  current station plays, muted, no filter graph, in-memory buffer, never recorded; let
  go when no longer neighbours, on failure, on leaving the list, on playback elsewhere,
  or when turned off; not on a metered connection when `dial_metered_stop`. Promotion
  swaps engines and carries device, volume, Sound Enhancements, time-shift length and a
  song-marks reset; only on mpv without the exact-OptiLab relay.
- **R-DIAL-REC.** While recording, moving tunes nothing; said once per recording.
- **R-DIAL-DEAD.** Hiss stops on failure or after 5 s silent; "<station> is not
  answering." 3 s later, once.
- **R-DIAL-HISS.** A generated loop (`dial_hiss.py`, checked byte for byte against the
  shipped `quill/assets/audio/dial_hiss_*.wav`), two fixed levels, on the default
  device; Mute silences it.
- **R-DIAL-GOTO.** Go to Playing Station (Alt+Shift+P) selects the playing station's row
  in Browse (when it is the main view) or Favorites, else says it is in no list.
- Warm neighbours open only the station streams the player itself would open; no new
  destination and no new egress call site.

## 32. Say or Type a Command (4.0.0, 2026-11-08 and 09)

**Alt+F11** (Help > Say or Type a Command...), not F11, because Video > Full Screen holds F11 on the same menu bar (`quill/apps/radio_command_key.py`; moving Full Screen is a future item, not in 4.0, in `command-key.md` 21). **What Can I Say Here?** is Ctrl+Alt+Shift+F1. Recording confirms first.

The working plan, its decisions and its progress log are `docs/design/command-key.md` (cited as `command-key.md <section>`). The shared code is `quill/core/command_catalogue/` (rows, matcher, policy, Jev request and client, assist tiers) and `quill/ui/command_key_*.py` (the box, the hosts, tier 4); every app runs the same session.

**Tiers.** Tier 1 (exact names and aliases) and tier 2 (the fuzzy matcher and policy) run on the computer, free and offline, and settle most requests. Tier 3 is Jev, TypeSafe's decision model (`jev-1.14.0`), asked to pick one offered command or none. Tier 4 (the person's own AI) is in QUILL and QUILL Lite only: Quill Radio has no `AiService`, so its question does not offer "Use My Own AI Instead" (#1819).

**Consent (`command-key.md` 7.8).** Nothing leaves the computer until the person answers one question, asked once and only when a route exists: Use Jev (Jev, then tier 4), Use My Own AI Instead (tier 4 only) or Match on This Computer Only (neither; Escape). The answer is `command_understanding` in `command-key.json`; What Can I Say Here? has Change How Requests Are Understood... to change it (#1819). "Use My Own AI Instead" is offered only where tier 4 can run.

**Routes for Jev.** An own TypeSafe key in Windows Credential Manager (`QUILL TypeSafe dev key`) is used first. Otherwise, when this computer is signed in to QUILL's free AI, `POST /v1/decide` on Community Access's gateway, which holds the key, rebuilds the questions from its own catalogue snapshot, and caps use (20 a minute a device, 60 a minute an IP, 20,000 a day, $25 a month). Only the typed words (at most 300 characters), the app, the catalogue version and the offered ids are sent; never document text, file names, stations, places or accounts. The gateway stores counts, never text.

**Safety.** Only commands this window can run now are offered. A disabled command is refused with its reason, never swapped. CAUTION commands confirm; exit, sign-in, send, delete and settings are never run from a sentence. Jev's pick runs only above the 6.4 thresholds (confidence, fit, margin); tier 4's only when it agrees with tier 2 and the command is SAFE. Otherwise "Did you mean". Failures say one line, once, and fall to the next tier. Nothing is sent in Safe Mode.

**Measured.** Live through the gateway on 2026-11-09: 2,883 requests, no errors, median 176 ms; 211 of 232 hand-written requests right against tier 2's 154; 2,183 of 2,184 corpus rows (`docs/release/jev-live-test-2026-11-09.md`).

**Known misses** (live report): "turn the radio off in half an hour" runs Stop and "save this station to my list" runs Browse, because tier 2 is sure and Jev is never asked. Making tier 2 less sure there is a future item, not in 4.0.

## 33. The Project Gutenberg audiobook list, downloaded on request (4.0.0, 2026-12-26)

Until 4.0 the Project Gutenberg shelf was built into the station seed, so it
was only as new as the release, and a Gutendex outage at build time could
stage an empty shelf the builder could not tell from a real one. From 4.0.0
the shelf is not seeded at all; the station seed is otherwise unchanged.

- **Source.** `quill/core/radio/gutenberg_shelf.py` reads Project Gutenberg's
  own `pg_catalog.csv.gz` (about 5.6 MB, about 1,100 Sound records) and stores
  it atomically in the machine-local cache. A new list replaces the last good
  one only if it has at least half as many books; a failed, short or cancelled
  download keeps the old list and says why once. A book's recordings come from
  its RDF record when it is opened, cached for 30 days, so a book is a folder of
  all its recordings in order.
- **Asking.** The first launch asks once, Download or Not now, through
  `_show_modal_dialog`; Not now is remembered. **Station > Refresh Audiobook
  List** (`radio.refresh_audiobooks`, Ctrl+Alt+F11) downloads the list at any
  time, on the task manager, and says how many books arrived. Until a list is
  downloaded, the Project Gutenberg branch of Browse Stations has one row,
  Download the Audiobook List, which names the command.
- **Safety.** Safe Mode fetches nothing. The download has its own entry in the
  network egress audit, its F1 help, and a dialog-inventory and reachability
  entry.
