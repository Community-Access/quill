# Quill Radio Planning

Updated 2026-12-26. The current version is Quill Radio 4.0.0.

This is the list of Quill Radio work for after 4.0. Nothing below is in 4.0
unless it says so. Features that shipped are in the release notes and the user
guide, not here.

Every item below has to meet the same rule as the rest of the app: no paid tier,
no commercial agreement, no partner approval and no per-application developer
key. Directories that need any of those are non-goals, and the reasons are in
the PRD, section 7. Being allowed to read a directory's listings is also not the
same as being allowed to play or record its audio, so each source needs its own
check.

## After 4.0: listening and interoperability work

Parts of this work are in 4.0, all on the Station menu: Radio Receivers...
(Ctrl+Alt+Shift+F7) and Export for Victor Reader Stream...
(Ctrl+Alt+Shift+F10). Pinned Listening and Mark Live Moment were taken off the
menu in 4.1.0 until something can play the first and show the second. Where an item below says something is complete, it is in
4.0; everything else in it is not in 4.0. The issues are the working
acceptance criteria, and an item is finished only once it has been checked
with real hardware, receiver operators and screen readers. Credit for the review and ideas:
Liam Erven's YARSP and Andre Louis's StreamSift.

1. **Victor Internet Radio playlists (#4930):** review selected Favorites and
   exclusions, write a named XSPF to a chosen folder or SD card, and import
   back into a named folder. In 4.0, the export is Station > Export for Victor
   Reader Stream..., and import identifies ooTunes-only entries in Activity so
   a listener can search for replacements. Not in 4.0: integrated replacement
   search, and confirming the export on a Stream 2, Stream 3 and Trek. File import and
   successful stream playback must be recorded separately; this is the Internet
   Radio bookshelf.
2. **Receiver discovery (#4922):** search and filter attributed listings,
   retain operator notes, make access states explicit, preserve selection on
   refresh, and offer a browser handoff without occupying a receiver. FM-DX
   and AetherSDR KiwiSDR directories, manual public entries and cache-age
   reporting are in 4.0; provider reuse and refresh behavior remain
   maintained separately.
3. **FM-DX support (#4923):** work with consenting listen-only and shared-tuning
   operators. Check access before connecting or retuning, warn before a shared
   change, preview separately from applying, and wait for confirmation. Stop
   releases the slot; do not add unattended recording or automatic reconnect.
4. **KiwiSDR and OpenWebRX (#4926):** respect advertised
   access, ranges, modes and slot limits. Save named frequency presets and
   preserve them in backup; handle profile changes and rejected tuning.
5. **Audition results (#4924):** keep Radio and Cast results and filters open
   during playback; distinguish focused, selected and playing rows. Revision-safe
   pagination, focused-row restoration and Go to Playing Item are complete.
6. **Listening queue export (#4927):** coordinate Cast and Player selection,
   ordered playlists and optional copies. Review unavailable items, avoid
   expiring links, support cancellation and report exactly what was written.
   Cast queue XSPF export and copy-to-folder transfer are complete.
7. **Global pinned playback (#4929):** use opt-in slots and resolve conflicts
   across running apps and Windows; route Now Playing and Stop to the owner.
   Named pinned-slot storage and manager are complete.
8. **Audio device changes (#4928):** coordinate Radio, Cast, Player, Studio
   and Capture on explicit fallback, wait or pause choices. Never redirect a
   private monitor to speakers without the listener's choice. Shared route,
   fallback and recording-input policy are complete.
9. **Live marks and Studio clips (#4925):** preserve precise segment identity
   through splits and reconnects, respect capture restrictions, and offer a
   retryable handoff without changing the original recording. Named live-moment
   persistence and Radio/Capture/Studio controls are complete.
10. **Listening notes (#4931):** send selected Radio and Cast notes to QUILL
    or Lite with navigable headings, timestamps and replay links where valid;
    keep notes when the source is missing or live audio cannot be replayed.
    Markdown/accessible HTML export and timestamped Cast note support are complete.
11. **Weather handoff (#4932):** match Weather transmitters to verified Radio
    feeds with provenance, offer alternatives for uncertain matches, and keep
    no-feed locations and physical receivers distinct. The shared NOAA/GWES
    handoff model and explicit Radio launch path are complete.

The receiver roadmap is #4921. Delivery starts with independent discovery,
followed by production receiver support, not a pilot-only release. Across the
roadmap, verify keyboard and JAWS, NVDA and Narrator workflows, preserve ordinary station
playback, and keep receivers distinct from streams in favorites, history,
backup and export. Update F1 help and tutorials alongside shipped behavior.

## Public software-defined radio receivers

Let a listener tune public SDR receivers (OpenWebRX with its Receiverbook
directory, KiwiSDR, WebSDR and UberSDR) from the keyboard. They pick a receiver,
a frequency, a mode such as AM, FM, USB or LSB, a filter width and a tuning
step, and Quill Radio speaks each change and the signal strength. This would
also give a practical way to hear marine VHF, airband, amateur, shortwave and
time-signal frequencies, with ready-made presets for each. Why: no accessible
receiver interface exists for blind radio listeners, and nothing else on this
list is as new. Constraint: a receiver being listed publicly does not mean it
may be embedded or automated, so this starts as open-in-browser and connects
directly only to receivers whose operators opt in. The first step is the
discovery-only work in #4922.

## Community feeds

Publish a simple manifest format that anyone who runs a feed can use to list it:
volunteer fire departments, emergency-management offices, universities, transit
agencies and local governments. A listing gives the stream URL, coverage area,
agencies included, any broadcast delay, a schedule, a contact, a rights
statement and the permitted uses. Quill Radio indexes the feed, and the audio
still comes straight from the provider. Why: there is no open nationwide catalog
of scanner or public-safety feeds, so this is the only keyless way to get one.
Constraint: each feed is listed by the person who owns it and states its own
rights, so nothing is scraped. Status: not started.

## Reading-services submission directory

Reading services already ship: a bundled, hand-checked list refreshed from Radio
Browser, available in Browse and in Find Stations. What is missing is a way for
the services themselves to submit and correct their own listings: the stream,
the service area, program schedules, who is eligible, and how to listen by
telephone or smart speaker. Why: the project treats this as mission-critical,
and no unified directory of these services exists anywhere. Constraint: listings
come directly from the services and are checked before they are published, with
no API or agreement involved. Status: not started.

## Amateur-radio network lookup

Look up AllStarLink and EchoLink nodes, show whether a node is online, and hand
off to the official client with an Open in EchoLink command. Why: repeater and
linked-network information is useful to blind radio amateurs, and every current
tool for it is visual. Constraint: node status is public, but connecting and
listening need a licensed, authenticated user, so Quill Radio only looks nodes
up and hands off; it never connects. RepeaterBook data is left out, because
RepeaterBook needs an approved partnership. Status: not started.
