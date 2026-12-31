# What's new in QUILL Cast 2.1.0 — development review

This is the source review candidate, **not a published update**. No feed, installer, signature or release has been changed.

## Choose your experience

View > Interface Profiles (Ctrl+Alt+Shift+G) offers Simple, Standard, Advanced and your own named profiles. Simple includes chapter controls by default. Choose once on upgrade or keep your current experience. Switching presentation keeps your library, playback, automation, download and privacy choices. Customize visibility, layout and safe local profile keys.

AI menu commands, including episode actions, remain responsive when switching profiles or rebuilding menus (#5375).

## Collections

In Podcasts, expand Collections. Follow a public publisher OPML link; review its publisher folders, additions and changes, Search Collections, Refresh All, Information, rename or remove the collection, or export the current publisher snapshot. The last good list remains available offline. Following a collection never follows or deletes all its podcasts. Review each individual or Follow All selection explicitly.

My Collection Podcasts retains guarded memberships separately from ordinary subscriptions. Open an episode and use **Download and Play** to explicitly acquire a verified public MP3 locally before playing, or Download to save it only. The local player supports pause, seek, volume, Stop and private listening position. Add only verified local copies to its separate manual queue. Play Next/Selected is explicit; no automatic download, next episode or direct streaming of guarded network media. Optional manual sync carries approved public collection metadata and pending memberships only; no media, positions, queue, permissions or automatic requests.

Publisher artwork is available on explicit preview where supplied. No network casting, receiver tuning or Radio feature rollout is included.

## Mark Episodes

On Windows with wxPython 4.4 or newer, use **Mark Episodes...** on an ordinary episode list (under More Actions in a compact profile). Tab into the native checkbox list, move with arrows, and press Space to check or clear any episode, even nonadjacent episodes. Filter by title or podcast; hidden checks are retained. Check All Shown, Clear All and Invert Shown operate explicitly, and the read-only summary lists every checked episode. Choose Apply to select, add to a manual playlist (including a new one), queue, download, copy downloaded files or mark played/unplayed. Cancel changes nothing. If the library list changes and a checked episode no longer resolves, Cast refuses the action. Smart Playlist show rules and Move Podcasts also offer native checkable lists on the same verified platform. Guarded Collections, ordinary playlist navigation and normal playback remain unchanged. Older wxPython and other platforms keep existing selection controls. Native Cast screen-reader acceptance and the independent wxPython update are required before enabling this in a distributed build.

## Transcribe Episode

Alt+Shift+T and episode context menus target the exact chosen episode. An ordinary eligible public episode may offer a reviewed download before transcription. Guarded Collection episodes require an already verified local copy. Nothing sends audio to a cloud provider without the existing reviewed transcription permissions and configured choice. Dismissing or cancelling does not start another job.

See Help > Release Notes for this candidate's review details. Native Windows screen-reader and real-device listening review remain required.

## A window that follows the update

When you choose Help > Check for Updates (Ctrl+Alt+U), then **Install and restart now**, QUILL Cast closes and a window titled "Updating QUILL Cast" opens in its place. It says what is happening, such as "Waiting for QUILL Cast to close", "Installing the shared runtime: 40 percent" or "Finishing", with a progress bar, and you hear each new step, at most every thirty seconds. The installer runs quietly, with no pages.

- **Cancel** stops the update before anything is changed, and Cast opens again as it was. It is offered only while stopping is safe; when it goes, you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

## It says how it went

When the update is done, Cast opens again by itself and says "Updated to 2.1.0." If the new version cannot be installed or does not start, Cast goes back to the version you had and tells you what happened. An update that brings a new QuillVille Runtime makes Windows close the window part-way; the update carries on, and Cast still opens again.

## Also in this update

- **A quiet first install.** When QuillVille installs QUILL Cast for the first time, it puts an icon on your desktop and leaves out the documentation, which is always in Help and on the QUILL website. Running the installer yourself shows every choice.
- **Prefer the installer's pages?** Turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. Cast then shows the installer's own pages when it updates.
