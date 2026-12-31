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

On Windows with wxPython 4.4+, use Mark Episodes in an ordinary episode list. Check nonadjacent items, review the selection, and apply playlist, queue, download, file-copy or played-state actions. Guarded Collections stay separate; older controls are unchanged. See the user guide for details.

## Play Checked Chapters

Press Ctrl+Alt+Shift+F5 on a fully downloaded supported episode. Choose any
non-contiguous chapters, finish the current chapter or start the checked set
now, then pause without advancing at its final boundary.

## Transcribe Episode

Alt+Shift+T and episode context menus target the exact chosen episode. An ordinary eligible public episode may offer a reviewed download before transcription. Guarded Collection episodes require an already verified local copy. Nothing sends audio to a cloud provider without the existing reviewed transcription permissions and configured choice. Dismissing or cancelling does not start another job.

See Help > Release Notes for this candidate's review details. Native Windows screen-reader and real-device listening review remain required.

## A window that follows the update

Choose Help > Check for Updates (Ctrl+Alt+U), then **Install and restart now**. The Updating QUILL Cast window reports progress and announces each new step at most every thirty seconds. The installer runs quietly.

- **Cancel** stops the update before anything is changed, and Cast opens again as it was. It is offered only while stopping is safe; when it goes, you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

## It says how it went

Cast reopens and announces the version. If installation or startup fails, it restores the old version and explains why. A QuillVille Runtime update may close the window midway; the update continues.

## Also in this update

- **A quiet first install.** QuillVille adds a desktop icon and omits local documentation; Help and the QUILL website still have it. Running the installer yourself shows every choice.
- **Prefer the installer's pages?** Turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. Cast then shows the installer's own pages when it updates.
