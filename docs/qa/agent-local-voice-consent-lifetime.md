# Local text-only conversation: interruption and finite consent

> **Development acceptance only.** Automatic local sending and continuous text-only AI voice conversation is held from the supported
> QUILL/QUILL Lite release cut. The following scenarios are retained for
> engineering and future verification, not as instructions for an available
> stable feature. No provider calls or repository actions are implied.

An explicit Start voice conversation confirmation applies only to the
current live owner, settings object, conversation model and composer. Its
silence choice is still the chosen local pause. Replacing any of those
identities invalidates the active capture, send, reply and next-listener
boundary. A late recognition is not sent to a different model. A late playback
completion cannot rearm the listener merely because a replacement window
looks idle. End and explicitly start a new session to establish new consent.
A newer turn in the same model also invalidates a previous reply completion.

During local playback the microphone is off and the playback worker must
drain before the explicit session can listen again. Ctrl+F9 or Stop reply
pauses playback; late playback events do not restart capture. The Pause or
resume voice conversation menu or Ctrl+F9 explicitly resumes only the same
valid paused session. Closing or leaving the window still stops automatic
listening. Spoken Hold on and That's all are captured commands only while an
explicit local listener is active. Acoustic barge-in during playback is not
implemented: it would require a simultaneous microphone and separate explicit
consent. No sleeping microphone, wake word or spoken resume is enabled.

Existing local voice selection remains role, connection, default, installed
fallback. Playback uses the existing local engine rate, volume and sentence
pause values. Current configured listening cue remains optional, and no
alternate sound pack is fabricated. Test with fake capture and fake playback;
assert no mic during reply, exact late worker completion correlation, no
replacement owner send and no stale resume. Native keyboard/audio and installed
voice verification remain manual acceptance; no provider/device call is
required by these automated regressions.
