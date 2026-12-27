# Local hands-free text conversation pause (#5205, Q17; Phase 5)

The editor's remembered conversation pause is an integer in tenths of a
second, from 2 to 100 (0.2 to 10.0 seconds), default 12 (1.2 seconds).
Malformed settings values use the default, never an unbounded threshold.
Both Full QUILL and QUILL Lite use the existing shared editor settings and
their normal save/load paths. This preference neither enables voice input or
output nor grants session consent.

In an eligible native text-only conversation, explicitly choose **Start
voice conversation**, review and accept the session disclosure, then choose
the pause duration. The number starts at the remembered preference. Cancel
either dialog without starting listening or changing the preference. The
accepted duration is remembered using the existing owner-bound settings save;
if the owner/settings, model, or composer changed while the UI callback was
queued, refuse to start. A failed preference save does not start the session.
The chosen pause is fixed for that session. An explicit editor Settings
change is a preference for a future session, not consent to start recording.

The actual supported local recognition path is
`NativeVoiceConversation` → `LocalVoiceConversation` →
`AgentLocalCapture.start` → `LocalDictationRecognizer(pause_seconds=...)`.
The local Silero detector receives that duration as
`min_silence_duration`. The existing worker's endpoint flag requires a
quiet detector, not a forced maximum-length chunk or explicit flush. An
empty phrase or a stale/finalized/cancelled capture does not end another
turn. The validated silence/callback pair is accepted only in explicit voice
mode, not manual review, hold-to-talk release sending, or waiting-request
review. The ordinary recognition path retains its existing pause settings.

The capture bridge requests only installed local Nemotron or Whisper; the
existing recognizer's missing/failed-model fallback is the local built-in
Moonshine engine. No cloud microphone/audio provider is part of this route.
Ordinary recognized **text** may go to the connected AI under the explicit
text-only session consent; no voice commands grant, approve, or invoke tools.

Ctrl+F9 or Stop and review can finish listening irrespective of the selected
pause. Hold on pauses and stops capture/playback; the microphone is not
listening while paused. Go on spoken into a different/live capture cannot
reopen that paused listener. Use the explicit Ctrl+F9 or Pause or resume
voice conversation menu command to resume when the same owner, idle empty
composer, installed speech and pending-state checks permit it. A reply
correlates to the actual submitted model turn and only re-arms after local
playback has finished and drained. Leaving the window, pending questions,
changed draft/model or disabling voice stop/pause according to the existing
rules. There is no wake word or always-listening mode.

Tests use synthetic native dialog endpoints, real settings/turn/capture
contracts and controlled endpoint flags; no microphone, model download,
live speech provider or real request is used. Native actual dialog and
device performance remain separate verification.
