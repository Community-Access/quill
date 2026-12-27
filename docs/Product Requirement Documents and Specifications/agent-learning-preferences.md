---
title: Agent learning preferences (technical specification)
---

# Agent learning preferences

The shared editor settings store the agent-only preferences for QUILL and
QUILL Lite. Defaults preserve the existing Classic workflow. The registered
native UI must only offer a capability its current host can actually provide.

| Field | Meaning |
|---|---|
| `agent_signal_mode` | Inherit the editor feedback or choose an agent-only signal mode. |
| `agent_signal_pack` | Current scheme or installed, explicitly supported VS Code Signals scheme. |
| `agent_voice_input_enabled` | False by default; permits only a deliberate local voice capture. |
| `agent_voice_output_enabled` | False by default; permits only installed local voice reply playback. |
| `agent_first_run_seen` | True for existing profiles, and after a new profile chooses or skips the chooser. Only a genuinely absent profile begins with False; this machine-local value persists until first use. |
| `agent_last_preset` | History of the last explicit preset choice, not a current configuration claim. |
| `agent_local_voice_choices` | Validated machine-local voice identifiers only, excluded from portable backups. |
| `agent_voice_aliases` | Validated exact phrases for safe local commands; reserved safety phrases are not editable. |
| `agent_voice_review_corrections` | Optional correction of the previous unchanged manual voice review only. |
| `agent_voice_silence_tenths` | Silence interval for an explicitly started local text conversation, in tenths of a second: 2 to 100 (0.2 to 10 seconds), default 12 (1.2 seconds). This saved preference never starts the microphone or enables voice conversation. |

Presets preview a proposed setting change and apply only checked settings to
the existing live settings object. Existing narration and prompt-send keys
are reused. No preset enables a wake word, starts a microphone, selects a
cloud provider, or grants an approval. Guided is Supervised only when the
underlying permission path genuinely enforces that constraint. A sample
practice exercise must use a separate in-memory conversation and document.

## Continuous local voice conversation

In the native text-only AI Conversation and editor Ask windows, **View >
Start voice conversation** asks for explicit consent and a silence interval
(0.2 to 10 seconds, initially 1.2). It requires local voice input and output
to be enabled first. Audio stays on this computer; ordinary recognition
after a real silence endpoint is sent through the normal text conversation
route, including any document excerpts already configured. This is not
available in document or project task windows that can execute tools.
Those windows keep explicit capture and review.

A completed local reply starts the next turn only when its actual conversation
record matches the submitted turn and the local playback worker has exited.
A forced maximum-length recognition segment is not a silence endpoint.
Ctrl+F9 can finish listening, and it pauses playback or a waiting turn.
"Hold on" pauses; "that's all" ends. Resume from the View menu after a pause.
Leaving the window, closing, changing the draft, a pending or declined request,
or loss of the local speech path prevents an automatic microphone restart.
There is no wake word, stored microphone audio, cloud voice, spoken approval,
or local slash-command action in this loop.

## Choosing an installed voice

In **View > Agent voice controls**, Tab navigates the scrollable controls, with
context help on F1. The focused control scrolls into view without displacing
the composer; the panel does not claim the task window’s Alt shortcuts.
Use **Find installed voices**, then choose
the preference scope and voice. The default applies across AI connections.
A current-connection override applies just to that engine; the agent-answer
role can override both. Choose the inherit/automatic row to remove an
override without changing the other scopes. The voice identifiers and scope
choices remain machine-local, and an unavailable choice falls back only to
an available local voice, never to a cloud provider. Both editors use the
same preferences and catalogue.

Installed local playback can use system voices, Phonon, Kokoro ONNX, Piper
with its installed model and configuration, eSpeak or DECtalk when their
local runtime is ready. Agent WAV playback owns its output stream; stopping
it does not purge an independent reader. Audio must drain before a continuous
conversation can listen again. The learning sample uses the same installed
voice policy and plays only after an explicit Play action.

**Save this recap as local WAV** reviews the text and asks for a new destination
filename. It uses the selected local voice and its local synthesis settings;
the WAV is staged, validated and published without overwriting a file. The recap includes the original request and the recorded latest-turn
undecided file changes or still-waiting requests; it does not infer what
else remains. There is no cloud voice or automatic model download. If a local voice is no longer
available, the user can review the text or choose another installed voice.


## My Voice Commands and review corrections

Open **View > Agent voice controls > My Voice Commands** to add or remove
exact aliases for implemented local reading commands. Changes take effect
only when **Save local commands** succeeds. Built-in safety-sensitive phrases,
including assent, send, approvals, and execution commands, cannot be
reassigned. These aliases work only in explicit voice-command mode (or an
explicitly started text-only voice conversation); ordinary dictation does not
interpret aliases.

Enable **spoken corrections to the previous review** in that dialog, then
enable local command recognition. In manual capture, say the initial
instruction and stop to review it. Further ordinary capture extends the
held review without modifying the composer. Say "change heading to header"
(or quote the two phrases) to correct one unique literal occurrence; multiple
or uncertain matches do not change it. "Read it back" reads that review and
"scratch that" discards it. The existing composer changes only when the person
explicitly selects **Append reviewed text to draft**. A changed composer,
waiting permission, or uncertain/action-capable command is not silently
applied. Review or copy the recognized words instead.

In explicit local command mode, say **Stop** to stop this same running task
where the task window exposes its existing Stop action. It cannot stop a
different task or a newer turn. Say **Next question** to read the exact
currently waiting request as read-only text. An already waiting request can
be read by starting local command capture, but nothing else can be dictated
or approved through that capture. A changed or answered request is never
reopened from stale recognition. The original keyboard approval and review
paths remain the only authority. My Voice Commands offers only command
actions supported by that window; a saved alias from another window can be
removed without changing its meaning there.

The existing installed dictation start/stop cues play once when the local
microphone successfully starts or closes, where enabled. No additional
sound and no independent microphone is used; normal status announcements
remain available.

This does not enable spoken approval or automatic tool execution in task
windows. Optional send-on-release is available only for ordinary text chat. In the optional text-only voice conversation,
a correction or other unhandled command pauses automatic submission for review.


## Practice an Agent Look

In **View > Practice an Agent Look**, choose any look currently supported in
that window. The menu is built from the native reader capabilities, not from
a list of planned looks. In particular, a host that cannot enforce Guided
supervision and Outcomes narration does not offer Guided practice.

Every exercise has a separate synthetic newsletter, a fixed sample request,
the real native conversation reader for the chosen look, and sample-only
review controls. Press **Run sample request** to populate the conversation.
Read the result using the chosen look, then press **Review changes**.
Select the Community news change, accept it, then select the Coming events
change and reject it. The Sample page shows the actual resulting text.
**Undo sample change** restores the original sample. Pause/Resume is local
to the exercise; Close discards every sample change. No provider, microphone,
real document, task, saved session, terminal command, or global preference is
used by the exercise. The ordinary session list, where present, contains
only the sample session. Copying text remains an explicit user action.

Tab travels through the native controls, Control+Tab changes notebook pages,
and F1 reads contextual help. The same reader-specific reading actions used
on real conversations work on the sample, including Alt+F2 full record
review when the reader provides it. The following guide distinguishes the
reader from the common sample review buttons.

| Look | What to practise |
|---|---|
| Classic | Arrow through the native read-only transcript. |
| Answer list | Arrow through Messages; Tab to original text or Enter for formatted review. |
| Terminal | Arrow through tagged event lines; Alt+F2 opens a full record. Escape returns to the instruction. In a real Terminal host, prompt history and supported slash commands are also available. |
| Workbench | Tab between Sessions, Messages, review, Changes and Problems. Enter reads a selected row. Sample Problems is empty because no real check runs. |
| Outline | Left/Right collapse/expand; Enter reviews a record. Q finds a waiting question where present. |
| Document | H/Shift+H moves between headings; Alt+F2 opens Accessible View. |
| Changes | Select a file, Enter moves to its hunks, Enter reads a hunk. Apply decisions using the explicit sample review controls. |
| Braille-first | Read compact status/rows; Enter or Alt+F2 opens the full record. |
| Guided | Read the plain result; use explicit review buttons to decide one sample change at a time. Offered only on a genuinely supervised host. |

The alternate VS Code signal pack is not enabled merely by selecting a
Workbench preset. When the existing loaded scheme has the task-complete cue
but the dedicated pack is unavailable, the chooser offers **VS Code style
(current sounds)**. The card makes the fallback explicit, applies only
checked agent preferences, and does not change the global sound scheme.
Without a verified current scheme or supported dedicated pack, that card
is unavailable. Capabilities are checked again when applying the choice.

The View menu also offers **Why did it do that? (recorded step)**. Select a
recorded plan, step, command, change or error. It opens the exact selected
record and a plain status, quoting a separately recorded Reason line only
when present. It never asks an AI to invent a reason; when no separate
reason is stored, it says so. The original record and reading position
remain intact.


## Send ordinary text on key release

This option is off in every new conversation or window. In the native text-only AI
Conversation (including the editor Ask conversation), first enable local
voice input and the existing **Hold the dictation key to talk** setting.
Choose **View > Send ordinary text on key release** and explicitly confirm.
With an empty, idle instruction field focused, hold Ctrl+F9 for at least
half a second, speak an ordinary request, then release the key. Local
recognition finishes before the recognized text goes through the existing
text-only AI send route. Configured document context accompanies an ordinary
request as usual; audio stays on the device.

A brief press, a separate Stop and review, or starting with a button does
not send. An existing draft or prior unhandled review is never overwritten
or sent; review the result instead. Recognized commands, ambiguous assent,
action-like phrases and slash commands remain in review. A changed draft,
connection, session, waiting question, focus loss, cancellation or failed
recognition prevents automatic submission. If a provider rejects a request
after it has been placed in the draft, review that draft; no automatic retry
occurs. Task windows have no send-on-release option, and voice cannot grant
permissions or execute tools. Turn the option off through the same View menu.
It does not persist or activate a microphone by itself.
