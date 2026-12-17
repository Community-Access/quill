# Stream V3 card reader acceptance

Use a backed-up test card, synthetic audio and an isolated Cast library.
Do not format media. Record model, firmware, file system and test build.
All physical checks below are pending.

## Cast

1. With NVDA, then JAWS and a braille display, insert the card. Expect one
   arrival with drive, label and free space. Check silence for a blank card,
   correct selection with two cards, removal and drive-letter reuse.
2. Select one episode, several rows, a show, a playlist and queue rows.
   Try Edit, the Command Palette and Alt+Shift+V. Check F1 on every control,
   Tab order, Enter to prepare and review, and Escape during each stage.
   Include a missing download, a failed download and a nearly full card.
3. Verify the summary, MP3 conversions, progress cadence and Windows eject
   confirmation. Try an open handle and eject disabled. Never assume an
   eject request succeeded. Reinsert and verify files under
   `$VRPodcasts\podcasts\Show`. Check that `QUILL Transfer` and `QUILL`
   are absent from shelves. Check rescan before and after a restart.
4. Test date ordering, Unicode fallback, long paths, FAT32 limits and
   previously prepared exFAT media. Play Cast mono 24 kHz VBR, AAC, FLAC,
   Vorbis, PCM and MP3 copies of ALAC, WMA and Opus. Confirm other files
   including firmware, notes and bookmarks keep their names and bytes.
5. On a clean card bookmark episode 003 partway through. Add 006, reinsert
   and check resume and bookmark. In a separate restored test set manually
   rename Part 03 and repeat. Keep the warning pending controlled results.

6. **Playlist playback (unrun).** Record the Stream V3 firmware version and
   card format. In Cast, send a playlist containing two short, distinct
   synthetic episodes to the test card. After safe removal, open Saved
   Podcasts on the Stream. Play the first episode to the end and verify
   playback stops without starting the second. Select the second episode
   manually and verify it plays. Record the observed result.

## Separate gates

- Documents need paired editor and Lite tests with actual generated HTML,
  heading levels 1–3 and image descriptions, Scan output, UTF-8, UTF-16,
  Windows-1252 and DAISY navigation. Test card preparation separately.
- Books and music need real chapter navigation, track order and full UTF-8
  M3U playback. Test Radio and Capture outputs before selecting a shelf.
- Sync and removal require ownership verification, explicit confirmation
  and independent tests. Listening state is unavailable from the card.
- Cable transfers need WPD identity, storage, interruption and rescan tests.
  Stream 2 and Trek each require their own hardware matrix.
