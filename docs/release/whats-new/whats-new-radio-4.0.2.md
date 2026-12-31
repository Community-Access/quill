# What's new in Quill Radio 4.0.2

This maintenance candidate is prepared for testing. It is not a public release.
Your stations, favorites, recordings and settings stay as they are.

## Identify This Song

Press Ctrl+K while music is playing. Quill Radio now uses a correctly formatted
sample from its existing audio buffer and checks that it contains captured audio.
If there genuinely is not enough audio, it asks you to wait; if extracting the
sample fails, it explains the problem instead. Your selected recognition service
and its existing privacy choices are unchanged.

## Community Picks

Press Ctrl+Alt+0 to open Community Picks. If the online list or its required
signature cannot be downloaded or verified, Quill Radio offers its bundled list
and records the cause in Recent Problems. A verified online list is correctly
identified as fresh. If the bundled copy itself is unavailable, you hear a clear
repair or update suggestion.

Online Community Picks remain signature-checked; the missing website signature
must be restored separately by the authorized publisher. Unsigned lists are
never accepted.

## Community menu AI commands

Ask (Ctrl+Shift+8), Which AI Am I Using (Ctrl+F8), and Choose Your AI
(Ctrl+Shift+F8) continue to work after Radio rebuilds its menus, such as
after changing settings or keyboard shortcuts.

## A window that follows the update

When you choose Help > Check for Updates (Ctrl+Alt+U), then **Install and restart now**, Quill Radio closes and a window titled "Updating Quill Radio" opens in its place. It says what is happening, such as "Waiting for Quill Radio to close", "Installing the shared runtime: 40 percent" or "Finishing", with a progress bar, and you hear each new step, at most every thirty seconds. The installer runs quietly, with no pages to answer.

- **Cancel** stops the update before anything is changed, and Quill Radio opens again as it was. It is offered only while stopping is safe; when it goes, you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

## It says how it went

When the update is done, Quill Radio opens again by itself and says "Updated to 4.0.2." If the new version cannot be installed or does not start, Quill Radio goes back to the version you had and tells you what happened. An update that brings a new QuillVille Runtime makes Windows close the window part-way; the update carries on, and Quill Radio still opens again.

## Also in this update

- **A quiet first install.** When QuillVille installs Quill Radio for the first time, it puts an icon on your desktop and leaves out the documentation, which is always in Help and on the QUILL website. Running the installer yourself still shows every choice.
- **Prefer the installer's pages?** Turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. Quill Radio then shows the installer's own pages when it updates.
