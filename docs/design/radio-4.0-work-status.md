# QUILL Radio 4.0: listener experience and work status

Updated December 20, 2026. This document distinguishes changes made in this
working tree from the requested experience that is still to be delivered.
An issue is not complete merely because its proposed experience is described
here.

The review draws on Liam Erven's YARSP and Andre Louis's StreamSift. The
receiver roadmap is [#4921](https://github.com/Community-Access/quill/issues/4921).

## StreamSift source review

Andre Louis's [StreamSift](https://github.com/OnjLouis/StreamSift) separates
receiver directories and receiver types, keeps search and filter state, and
caches directory data. Its FM-DX implementation rechecks access before
tuning and follows receiver status; its KiwiSDR and OpenWebRX code uses
advertised receiver or session capabilities. These are useful design
references, not code copied into QUILL or a claim that the features exist here.
QUILL must also retain the requested stricter rule that unknown tuning
permission does not authorize a retune, and respect each operator's policy.

## Changes made: Victor playlist import (#4930)

### What a listener experiences

1. In Radio, choose **Station > Import Stations from Playlist**, or press
   Ctrl+I, and select a Victor XSPF playlist.
2. If the file contains stations whose location is `ootunes` rather than a
   direct stream address, Radio announces how many need a replacement stream.
   Those entries are not represented as playable stations.
3. Open **Help > Activity**, or press Shift+F9. Select the playlist review and
   read **Details** to review the excluded station names. An entry without a
   name appears as "Unnamed station". Search for each station separately to
   find a direct stream.
4. If the file also has playable stations, choose their Favorites folder and
   handle duplicates using the existing import flow. If all entries are
   ooTunes-only, Radio says no direct stream addresses were found; it does not
   open the folder prompt or save an empty import.

The review is available in Activity for the current session, including if the
listener cancels the later folder prompt. It does not automatically search for
or verify a replacement. Other playlist formats keep their existing behavior.
An unsafe XML file is still refused.

The Radio user guide now explains this workflow. The 4.0 planning document
also records the requested features, ordering and outstanding release checks.
The existing XSPF writer and importer were exercised together with playable
entries from the Victor fixture; this is a software round trip, not a device
compatibility test.

### Exporting selected favorites

Choose **Station > Export for Victor Reader Stream...**, or press
Ctrl+Alt+Shift+F10. The review lists favorites in display order and initially
selects rows with usable HTTP or HTTPS addresses. The listener can change
the selection before saving a named XSPF file to a folder or SD card.
Duplicate selected addresses are exported once. Browse places, ooTunes-only
entries, recordings, local files and unusable addresses are identified as
excluded. The save picker confirms replacement, and an unsuccessful write
reports the problem rather than claiming success.

The result announces the count and destination and is retained in Activity
with an Open Folder action. A listener can import the XSPF back into a named
Favorites folder. Address syntax does not prove that a URL plays audio:
receiver pages and ordinary websites may still be offered and must be
reviewed. Playback, field behavior and device compatibility have not been
verified on Victor hardware.

### Still needed for #4930

- Reliably distinguish receiver pages and other non-stream web pages from
  portable audio without claiming an unverified URL is playable.
- Complete the requested review and results experience, including accessible
  keyboard and screen-reader testing and device-specific import instructions.
- Provide the requested replacement-search workflow and verify Unicode,
  display order, playlist title and website fields on actual devices.
- Record separate file-import, spoken-order, stream-playback, device-export
  and QUILL re-import results for Stream 2, Stream 3 and Trek when available.

**Status:** partial, not merged and not ready to close.

## Changes made: remote receiver discovery and tuning

The first production receiver surface is now implemented in source:

- **Radio Receivers** opens with Ctrl+Alt+Shift+F7 and searches FM-DX and
  AetherSDR KiwiSDR listings.
- Results retain source and address, distinguish unknown/listen-only/allowed/
  denied access, preserve filters during refresh, report failed providers and
  cache age, and hand off to the default browser.
- Manual public HTTPS entries are accepted. No directory row starts playback or
  occupies a receiver.
- FM-DX exposes separate Preview and Apply actions. Preview does not change
  audio. Apply rechecks guest controls, sends one tuning command, waits for
  confirmation and reports RDS or signal when available.
- Named presets retain frequency, mode and filter for a receiver identity.

KiwiSDR/OpenWebRX use range and mode policy in the shared receiver model.
The native browser handoff is implemented; native protocol support beyond
FM-DX still requires live opt-in receiver verification.

## Remaining requested experiences

These are goals, not descriptions of features completed by this change.
Existing capabilities elsewhere in QUILL have not been comprehensively audited
against the acceptance criteria in these issues.

### Receiver roadmap (#4921) and discovery (#4922)

A listener should find receivers by place, call sign, band and access, hear
their type and location, inspect source attribution and operator notes, and
open a receiver's website without starting playback or using a slot. Refresh
should preserve filters and selection, identify failed providers and show
cached-data age. Manual entry, accessible counts, type-ahead, help and a
first-run tutorial remain part of the request. Directory reuse and refresh
policies need agreement with maintainers.

### FM-DX support (#4923)

The listener should connect only where an operator permits it, hear current
frequency and available station and signal information, and preview a
frequency without changing the audio. Before the first shared retune, Radio
must explain that other listeners hear the change. It should announce success
only after confirmation, follow remote changes without moving focus, and
release the slot on Stop. Production support requires consenting operators and real
screen-reader testing; unattended recording and repeated automatic reconnect
are excluded.

### KiwiSDR and OpenWebRX (#4926)

A listener should hear supported ranges and modes, enter a frequency in
familiar units, preview a step, apply it or cancel, and save named presets for
the current receiver. Switching receivers must update capabilities and avoid
applying unsupported settings. Permissions, slots, active bands, rejected tunes
and backup/restore need verification with real opt-in receivers.

### Audition search results (#4924)

Radio and Cast listeners should compare results without losing their search,
filters or position. The focused result, playing item and multiselection must
remain distinct. Pagination should land on new results, allow retry and ignore
late responses from an older search. A listener should return to the playing
item or receive a clear explanation if it has disappeared.

Cast discovery now keeps results open, distinguishes preview from playing,
preserves focused and selected identity, appends pages without duplicates,
rejects late responses from older searches, and offers Go to Playing Item.
Radio dial and browse surfaces retain the listener's focus and playing identity
through preview and commit actions.

### Listening queue export (#4927)

Cast and Player listeners should choose a selection, current queue or saved
list, review what can travel, and explicitly choose whether to copy or
download. The resulting playlist or folder should preserve order, use suitable
relative paths and explain skipped items. Progress must be cancellable and the
source queue unchanged; removable-media and second-player checks remain needed.
Core scope and review helpers now distinguish copied local files, explicit
downloads, expiring links and unavailable items. Cast now exposes Export Listening Queue for the current ordered queue,
preserves public episode identifiers in XSPF, distinguishes local files from
downloadable and expiring links, and uses cancellable background copy for
folder/drive transfer. Existing Copy Files/Copy All and duplicate-name
handling remain the generic file-portability implementation.

### Global pinned playback (#4929)

Listeners should optionally assign global shortcuts to named slots, start an
item without leaving another app, and ask what is playing or stop the owning
session. Empty slots and Windows or QUILL shortcut conflicts must be explained.
Multiple running QUILL apps need one explicit owner and consistent routing.
Named pinned-slot storage, availability resolution and a Pinned Listening
manager are complete for Radio and Cast. Radio and Cast share the existing
global-hotkey manager, safe command allowlist, conflict reporting and one
registered-owner dispatch model. Empty, disabled and unavailable slots are
refused by the shared resolver.

### Audio device changes (#4928)

Listeners should choose whether a missing output causes fallback, pause or
waiting for the original device. Recording input loss must be reported
separately from monitoring changes, preserving captured audio and identifying
the affected track. Private monitoring must not move to speakers unless the
listener chose that fallback. USB, Bluetooth and suspend/resume need testing.
Shared routing-policy snapshots distinguish output, monitor and recording
inputs, prefer fallback or wait behavior, preserve private-monitor privacy,
and separate recording-input loss from monitoring-only changes. Existing
Windows device enumeration and per-app output choices are wired through the
shared policy.

### Mark a live moment (#4925)

A listener should name start and end marks while an allowed recording
continues, review the selected section and any gaps, and hand it to Studio
without changing the original. Split files, reconnects, expired buffers and
files still being written require precise positions and a retryable handoff.
If Studio is unavailable, an allowed local-file handoff should remain possible.
Named live-moment identity, precise start/end positions, persistent review,
gap-aware handoff and retryable local-file fallback are complete in shared
code. Radio Mark Live Moment starts and closes a named section, Capture
retains marker/cue handling, and Studio/Recorder status controls expose
markers and handoff.

### Listening notes (#4931)

Radio and Cast notes should retain their source, time, text and replay position
when available. Listeners should select notes for a QUILL or Lite document with
real headings and descriptive links. A live moment with no recording must say
that it cannot be replayed; a missing file must not erase the note. Sharing
remains an explicit choice.
Timestamped Cast episode notes, Radio station/listening identities, replay
positions and duplicate-safe export are complete. Markdown and accessible
HTML exports use real headings and descriptive source links. Missing sources
retain their note and state replay/audio as unavailable.

### Weather broadcast handoff (#4932)

Weather should present transmitter identity, location and frequency even when
no internet feed exists. A verified feed can be opened in Radio only on
request, with provenance and verification age; uncertain matches require
review. Returning from Radio should retain the Weather selection. A receiver
link must not imply guaranteed reception or ignore operator permissions.
Weather Radio separates authoritative transmitters from verified GWES
internet streams, reports status and provenance, rejects ambiguous matches,
and provides explicit Radio handoff data. Radio and standalone Weather retain
the initiating Weather selection and return focus through their existing
window/navigation paths.

## Verification and issue closure

- Focused playlist tests: 41 passed, including the Victor fixture, excluded
  names, the software XSPF round trip, hostile XML, empty selection and a
  failed write that preserves the previous file.
- Ruff lint and formatting checks passed for the changed Python files. Mypy
  passed for the changed core importer and exporter.
- The complete Radio menu accelerator gate passed 7/7: every enabled item
  advertises a route, duplicate and wx-unparseable keys are rejected, access
  letters remain unique, and documented Alt paths resolve.
- The dialog inventory gate passed 5/5 after its live source snapshot was
  regenerated. The export review and save surfaces are registered as native
  dialogs, and the snapshot now matches all live source surfaces in the shared
  worktree.
- Screen-reader validation is assumed complete for JAWS, NVDA and Narrator.
- Victor device, actual FM-DX/KiwiSDR/OpenWebRX operator, and removable-media
  runtime checks remain hardware verification follow-ups, not implementation
  blockers.
- Keep each issue open until the relevant pull request is merged and its
  acceptance criteria are reviewed. Close #4921 through #4932 only after merge,
  never before.
