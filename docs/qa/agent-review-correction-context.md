# Agent voice review corrections: original conversation ownership

Manual native voice review already supports optional local corrections through
My voice commands and the session-only Recognize local voice commands checkbox.
Start and stop an explicit capture to dictate a review; use a second explicit
capture for a correction. Do not enable continuous or send-on-release mode for
this test.

* Change heading to header changes only one exact literal occurrence in the
  previous review. Repeated or missing matches leave it unchanged. Quoted
  phrases are supported; ambiguous unquoted delimiters remain dictation.
* Scratch that discards only the previous review, not the editor or composer.
* Read it back announces the previous review through the ordinary accessibility
  announcement path, retaining it. It does not restart listening.
* With local command mode off these utterances are literal dictated text. Voice
  review remains separate from the editable composer. No correction submits a
  message or authorizes a request.
* If the owner/settings, model, current turn, runner, composer, draft,
  selection or pending request changes before the second capture or while it
  drains, the original review plus recognized passage are copy-only; no
  correction, discard, readback or command runs. Cancel retains the original
  review for copying. Starting a new capture still requires explicit action.
* The Append and Insert at original selection actions must reject a review
  whose captured conversation context is no longer current, in addition to
  validating the existing native composer token.

Repeat with Full and Lite native Agent windows, with ordinary virtual cursor
reading and selection, and with a fake local result (no device/service needed).
Confirm announcement and focus behavior with the supported screen readers.
No new approval, send, microphone or provider authority is introduced.
