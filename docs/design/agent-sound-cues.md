# The sounds of an AI task

This page is the design of record for the sounds an AI task makes in QUILL, QUILL Lite and every app with AI tasks (issue #2587). The cue table below is generated from the code (`quill/core/ai/agent_cues.py` and `quill/core/sound_design.py`), and a test fails when this page and the code disagree.

## The convention

One convention for the whole family:

- A **rising** cue means something started or arrived.
- A **falling** cue means something failed, stopped or was taken back.
- A **repeated** note means the app wants you.

## How two cues are compared

Each cue's notes are written down as data: the kind of sound, its pitch and its length, in order. Every pair of cues in a roster is compared, and a pair fails when all of these are true:

- Their shape is nearly the same: the same steps up and down, the same kinds of sound, and lengths within a third of each other.
- Both are short (350 ms or less).
- Both are soft (level 0.6 or less).
- They start within 7 semitones of each other.

Rhythm and timbre count as well as pitch. Two ticks and a bell is not two bells.

The comparison finds the two pairs that were once found by ear in the Ink pack: the first Question cue against Conversation Wake, and the first Task Complete cue against Conversation Review. Both were changed, and both now pass.

One pair in the recipes still fails and is kept on purpose:

- **conversation_review and conversation_wake.** Both are two bells rising, the same length, starting two semitones apart. They are told apart by the size of the rise (a third against a fifth) and by when they play: wake at the start of a conversation, review at its end. Neither is an AI task's cue.

That list may only shrink.

## The flood rules

A busy turn can produce dozens of events in a few seconds. The task window applies four rules to its cues, in this order:

1. One per batch. Cues that arrive as one moment play as one cue, the most important.
2. No event twice within one second.
3. At most one cue every 0.2 seconds. A cue that arrives too soon waits.
4. At most two cues wait. When a third arrives, the least important one waiting is dropped, the newest of those first.

Waiting cues leave in order of importance: a cue that needs you, then a failure, then the end of the turn, then the rest.

The rules decide only whether a cue plays. They change no volume and override no setting: a sound you switched off stays off. A cue never replaces words. Failures and counts are still spoken and shown in braille. Nothing loops while a task is thinking.

The rules apply to AI task cues. Other sounds in the family keep their own timing.

## The cue table

Each AI task event plays the clip of a sound-scheme event that already exists, so every sound pack that has that event keeps one note identity, and switching that event off in Sound Scheme switches the task cue off too. No clip was generated or replaced for this work.

### Task started

- Meaning: A turn has begun.
- Tier: routine. In one turn: Once.
- The convention asks for: rising.
- Plays: the ai_thinking_started clip (AI family), which is rising.
- Notes: tone 440 Hz, 40 ms; tone 550 Hz, 40 ms; tone 660 Hz, 40 ms; tone 880 Hz, 50 ms.
- Level: 0.65. Length: 170 ms.
- Its shape avoids: Four notes up, so it is never a single message tone.
- Why: The AI family's own start: four notes up.

### Needs you

- Meaning: The task is waiting for an approval or an answer.
- Tier: needs you. In one turn: Once for each request.
- The convention asks for: repeated.
- Plays: the question clip (Message family), which is rising.
- Notes: bell 587 Hz, 95 ms; glide 659 to 988 Hz, 130 ms.
- Level: 0.44. Length: 225 ms.
- Its shape avoids: A bell then a rising glide. It was two bells, 587 then 880, which is note for note what conversation_wake plays.
- Why: The message tone that already means an answer is needed. It rises rather than repeats: a repeated-note clip is a new sound, which is the pack owner's to add. It outranks every other cue instead.

### Command passed

- Meaning: A command the task ran succeeded.
- Tier: routine. In one turn: Once for each command; often many.
- The convention asks for: rising.
- Plays: nothing yet.
- Why: No clip yet. It is the most frequent event of a turn, and every free clip already means something else; Steps says it in words.

### Command failed

- Meaning: A command the task ran failed; the task goes on.
- Tier: worth knowing. In one turn: Once for each failed command.
- The convention asks for: falling.
- Plays: the warning clip (Message family), which is falling.
- Notes: glide 440 to 300 Hz, 90 ms.
- Level: 0.6. Length: 90 ms.
- Its shape avoids: One falling glide, softer than the error buzz.
- Why: One soft falling glide: a step failed, the task did not.

### Plan ready

- Meaning: The task has written its plan.
- Tier: worth knowing. In one turn: Once, sometimes again when the plan changes.
- The convention asks for: rising.
- Plays: the information clip (Message family), which is level.
- Notes: bell 659 Hz, 170 ms.
- Level: 0.42. Length: 170 ms.
- Its shape avoids: One bell that does not move: it asks nothing.
- Why: The message tone for a fact. One bell that does not move, so it does not rise: nothing is asked and nothing has finished.

### Changes ready

- Meaning: Proposed changes are waiting for your review.
- Tier: needs you. In one turn: Once for each review.
- The convention asks for: repeated.
- Plays: the question clip (Message family), which is rising.
- Notes: bell 587 Hz, 95 ms; glide 659 to 988 Hz, 130 ms.
- Level: 0.44. Length: 225 ms.
- Its shape avoids: A bell then a rising glide. It was two bells, 587 then 880, which is note for note what conversation_wake plays.
- Why: A review is a request for you, so it is the needs-you cue.

### Task done

- Meaning: The turn ended and did what it could.
- Tier: worth knowing. In one turn: Once.
- The convention asks for: rising.
- Plays: the task_complete clip (Message family), which is rising.
- Notes: tick 784 Hz, 26 ms; gap 26 ms; tick 784 Hz, 26 ms; gap 20 ms; bell 1319 Hz, 190 ms.
- Level: 0.5. Length: 288 ms.
- Its shape avoids: Two ticks then a bell. It was two bells, 659 then 880, too close to conversation_review.
- Why: Two ticks and a bell above them: a job finishing, not an answer arriving.

### Stopped

- Meaning: You stopped the task.
- Tier: routine. In one turn: Once.
- The convention asks for: falling.
- Plays: nothing yet.
- Why: No clip yet. Stop is your own press and its result is spoken; no falling clip in today's packs means taken back without also meaning failed.

### Error

- Meaning: The turn could not finish.
- Tier: worth knowing. In one turn: Once.
- The convention asks for: falling.
- Plays: the ai_error clip (AI family), which is falling.
- Notes: buzz 784 Hz, 55 ms; gap 8 ms; buzz 523 Hz, 55 ms; gap 8 ms; buzz 392 Hz, 80 ms.
- Level: 0.6. Length: 206 ms.
- Its shape avoids: Three notes down over a buzz: not the bright answer, not the plain error buzz.
- Why: The AI family's failure: three notes down over a buzz.

### Limit reached

- Meaning: A usage or rate limit paused the task; it waits for Resume or Stop.
- Tier: worth knowing. In one turn: Once.
- The convention asks for: falling.
- Plays: the conversation_error clip (Conversation family), which is falling.
- Notes: bell 392 Hz, 150 ms; gap 24 ms; bell 294 Hz, 150 ms.
- Level: 0.5. Length: 324 ms.
- Why: Two soft bells falling: the task stopped where it stood. Not the AI error's buzz, because nothing failed, and not the question, because nothing is needed until the limit resets. It borrows the clip Talking to QUILL plays when it has to stop.

## Open decisions for the owner

- **Needs you** and **Changes ready** rise; the convention asks for a repeated note. A repeated-note clip is a new sound for each pack.
- **Plan ready** plays a bell that does not move; the convention asks for a rising cue.
- **Command passed** and **Stopped** play nothing until a pack has clips for them.
- **Limit reached** (#2617) borrows conversation_error, the clip Talking to QUILL plays when it has to stop. Switching that event off switches the limit cue off too. QUILL Lite's Sound Events window lists neither it nor the other clips the AI task cues borrow (question, ai_error and the rest), so in QUILL Lite none of them can be switched off one by one; that roster question is the owner's.
- Third-party and custom packs are not judged by the comparison, and nothing here changes them.
