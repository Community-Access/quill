# QUILL Capture: Audio Sources and presets

Design proposal. This panel is not in the current source preview. This document describes the intended experience and what must work before we advertise it.

## What it should feel like

Open **Audio Sources**, choose **Selected apps**, and check **Include when it plays** for foobar2000. Set its recording level to 30 percent and keep the microphone on. Save the setup as “Tutorial with music.” Start when you're ready, even if foobar is quiet. When you press Play in foobar, the music joins the recording. If Winamp or a browser plays an alert, it stays out unless you explicitly included it.

The simple choices are **No app audio** (default), **Selected apps**, and **All system audio**. The microphone is separate. All system audio means sound from the selected Windows output, potentially including screen-reader speech and notifications. Explain that before recording; do not switch to this mode to recover from a failed app selection. Do not bring Studio’s effects, buses or routing into Capture.

## Find and choose sources

Use a native, labelled list with **All apps**, **Playing now**, and **Included** filters. Do not move rows when playback changes. Keep focus on the same app when the list refreshes. If the focused app goes quiet in Playing now, keep its row until focus moves, say “quiet” on request, then remove it from that filter. Keep checked, quiet and unavailable apps in Included.

Each row exposes name, playback state, inclusion, mute and recording level in speech and braille; color or moving meters never carry information alone. For example:

- “foobar2000, quiet, included when it plays, recording level 30 percent.”
- “Winamp, playing, not included.”
- “Windows Media Player, included, not running.”
- “Browser, sound detected, isolation unavailable, not recorded.”

**Space** toggles Include when it plays on the focused row. A visible **Include when it plays** checkbox provides the same action. **Shift+F10** and the Menu key open the row menu: Include or Exclude, Mute or Unmute in Recording, Set Recording Level, and Explain Status. Put the same actions in visible controls. Escape returns to the originating row without changing anything. Use a labelled slider or numeric entry for recording level with usable arrow steps and exact value readback. Gain affects only the recording, not speaker volume or the Windows volume mixer.

## Adjust one source, then replay the whole mix

Use the native list rather than a combo box for selecting multiple sources. Keep a persistent detail panel for the focused row. Its controls, in keyboard order, are **Include when it plays**, **Recording level**, **Stereo position**, **Test this source**, **Back to sources**, **Play from beginning**, and **Stop rehearsal**. Disabled controls have a readable reason. **Back to sources** returns to the same row, and **Play from beginning** does not steal focus. Expose both from the command palette and show their configured shortcuts.

Up and Down in the source list move among sources. On **Recording level**, arrows change one percentage point; Page Up and Page Down change ten; Home and End reach the range boundaries. On **Stereo position**, Left and Right move by one point toward either side, and Page Up and Page Down make coarse changes. A named **Center** button resets the current source. Give each slider a persistent text readout and a labelled exact-value edit option. Announce “foobar2000 recording level, 30 percent” or “foobar2000 stereo position, 20 percent right”; announce “center” at zero. The platform’s normal slider announcements are primary; suppress redundant app announcements. This is gain relative to the input, not a claim about how loud the source is.

For example, focus foobar2000, Tab to Stereo position and move it from 20 to 25 percent right. No other source changes. Choose **Play from beginning** to compare the full mix from the same point. Bundled sample stems restart together; arbitrary live applications cannot be rewound by Capture. For a repeatable comparison with real app audio, **Capture a rehearsal** snapshots a short set of approved dry sources in local temporary storage; replay that same excerpt through the current gain and pan, and offer **Compare with previous settings** or **Undo last adjustment**. Delete the temporary material on exit or Discard; never silently save it. Keep focus and values stable while replaying, and test the exact spoken workflow with keyboard, JAWS, NVDA and Narrator.

## Keep playback and recording separate

Discovery can tell you which apps are producing sound; that is not permission to record them. Use independent states: **playing**, **quiet**, **not running**, or **unknown** for playback; and **not included**, **waiting for sound**, **contributing**, **muted**, or **unavailable** for the recording. Base “contributing” on the actual unmuted signal entering the recording, not an app name on a list. Allow activity updates to settle briefly and do not announce every transient change. An on-demand **What's Being Recorded?** command reports the mic, contributing apps, and included apps that are quiet or unavailable.

**Mute All App Audio** is a configurable global shortcut and a visible action. Stop routing selected or system app audio into the recording, retain the configured picks and levels, and leave the microphone alone. Example: “App audio muted. Microphone still recording.” The inverse action restores only approved sources. Do not announce mute until it takes effect. Hide Picture does not mute audio; make this clear in both status and contextual F1 help.

## Hear the mix before you record

**Test this source** plays a short, distinctive sample through the selected row's recording level and stereo position, even when the app is closed or quiet. Say “test sound, not app audio” so this isn't mistaken for evidence that the real feed is connected. Keep the sample in the rehearsal monitor only, not the saved take or the selected app's feed. Offer a short stop command and one volume cap for rehearsal.

**Rehearse the mix** offers a live headphone monitor and a five-second playback. Mix all approved live sources with the mic if selected; optionally substitute a distinct, clearly announced cue for each quiet source on the rehearsal bus. Leave cue substitution off by default. Live changes to recording gain, mute and stereo position apply immediately to the rehearsal. Five-second playback uses the same selected routes, gains and pan as the real take and is discarded unless explicitly saved. Stop monitoring before the main take, disable self-monitoring from any feed that could loop the monitor back into the mix, and warn before monitoring over speakers.

Use original, non-lyrical rehearsal material bundled offline. For positioning, play a soft two-note chime on demand. For balance, use a seamless 20–30 second instrumental stem (e.g., bass and brushed percussion) and a short dry spoken sample with natural pauses. Label them Music sample and Speech sample. Let the user choose **Loop samples until stopped** or **Play once**; do not force overlapping speech clips by default. **Rehearse the mix** can loop while the user adjusts levels and pan. Provide visible Stop Rehearsal, a keyboard route available from any control in the rehearsal, and Escape to stop when no child control has its own Escape behavior. End on Record, exit, lost audio device, or a bounded inactivity timeout. Announce the start and stop, not each loop. Compose the music on a whole musical phrase and render tail-to-head continuity. Where needed, blend across the seam with a short crossfade. Schedule loops on the same audio clock without reopening the player between repeats. Fade playback in and out and smooth live gain and pan changes, so moving a slider does not click. Listen on headphones through at least ten transitions and check for gaps, clicks and level jumps; test seams in both stereo and mono. Verify that a loop stays out of the recording, including when All system audio is selected; if digital isolation cannot be verified, do not permit simultaneous monitoring and system recording. Warn that an open microphone can still pick up speakers.

Keep stereo position under **Advanced**. Default to Center. Use named Left, Center, Right positions and an exact value for fine adjustments, with keyboard arrow steps and a Center reset. Announce values such as “foobar2000, 20 percent right.” A tutorial preset can place foobar2000 slightly right, a browser slightly left, and the mic in the center. Do not imply that selecting browser audio isolates a YouTube tab. Keep mono input intelligible and avoid clipping when several feeds play at once. Offer a mono playback check. Real audio or samples in rehearsal must never broaden the approved recording sources.

## Save and load a preset

Save the mode, mic choice, individual app identities, inclusion, recording levels, stereo pan and per-source mute preferences. Do not save transient playback state, process IDs, or a temporary Mute All state. Save locally. Load a preset into a reviewable setup; do not start a take, unmute a running recording or widen an existing recording. A saved **All system audio** setup still needs the same privacy disclosure.

Match saved entries to a verified executable or package identity; do not trust a display label, recycled process ID, vague publisher match, or an unrelated app with the same name. An installed app can be chosen before it has an audio session. If an approved app starts later and can be identified and isolated, it can contribute. If it quits, wait quietly. If it relaunches, recheck identity before attaching. When the identity changes, Windows cannot identify it confidently, or a source cannot be isolated, leave it out and give a keyboard route to review it. For a multi-process app, explain when isolation includes the whole app rather than one tab or window.

## Implement and verify

Reuse Studio's audio discovery, app isolation and recording pipeline where behavior is proven; keep the Capture UI independent. [Windows audio-session notifications](https://learn.microsoft.com/en-us/windows/win32/api/audiopolicy/nn-audiopolicy-iaudiosessionnotification) help discover sessions. [Microsoft’s process loopback sample](https://learn.microsoft.com/en-us/samples/microsoft/windows-classic-samples/applicationloopbackaudio-sample/) documents recording one process tree, separately from system loopback, on compatible Windows builds. Do not infer per-app isolation from a session listing. Avoid duplicate feeds when two selections resolve to the same process tree. Track independent source gain, synchronized mixing and clipping internally; don't make the user manage tracks unless they open Studio.

Before enabling the feature for release:

1. Record a mic marker and two synthetic app clips with distinguishable tones. Start one selected source late and pause it again. Prove the recording includes it only when active and omits a third, unselected app even if that app is louder.
2. Save and reload the preset with all players closed. Reopen each player. Test process restart, same-name replacement, device switching, and unsupported isolation. No system-audio fallback.
3. Exercise per-app mute, level, Mute All, and its restore while a take is running. Compare output level and markers, not just the UI. Verify the mic continues during Mute All.
4. Repeat on Windows with JAWS, NVDA and Narrator separately. Test keyboard-only row selection, filters, menu cancellation, stable focus, level and status readback, and braille when available.
5. Verify actual playback with headphones, including intentional screen-reader inclusion and exclusion. Compare live and five-second rehearsal gain and stereo placement, exercise quiet-source cues, and prove no test tone or monitor feedback reaches the final take. Keep the docs specific to what was observed. Update the user guide, keyboard reference, release notes and announcement only when the feature is present and verified to the level claimed.
