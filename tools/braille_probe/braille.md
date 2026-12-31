# Braille across the QUILL apps: the plan, tracked against the probe

Status: evidence gathering. No QUILL code has been changed. Written 2026-12-05.

## The problem

In Quill Weather, arrowing through the report with JAWS does not show the
current line on the braille display. The same may be true wherever the family
uses the same control or the same way of announcing. Nothing here has been
confirmed on a display yet; every cause below is a hypothesis with a probe
step that confirms or kills it.

## How this plan works

1. The QUILL Braille and Speech Probe (`tools/braille_probe/`) shows 105
   controls and situations one at a time and asks what speech and braille did.
2. Testers send back a report. Each step has an ID (T01, M04, Q14 and so on).
3. This file says, for each ID, what its result decides and which fix follows.
4. Reports are logged at the bottom. A fix is chosen only when the steps that
   decide it agree across the readers we support.

Nothing is fixed on a guess. A fix that helps JAWS and hurts NVDA is not a fix.

## What is already known from the code

- **Quill Weather's reading boxes are RichEdit.** `quill/ui/weather/reading_box.py`
  always adds `TE_RICH2` (since #3951, 2026-12-01). The family helper
  `quill/ui/read_only_text.py` defaults to the plain EDIT control, with a
  comment that JAWS reads RichEdit badly. Thirty-nine files combine
  `TE_READONLY` with `TE_RICH2`.
- **QUILL's editor already carries two braille fixes for RichEdit**, and
  nothing else does: `SES_EMULATESYSEDIT` with the final-line fix
  (`richedit_rtf_surface.set_emulate_system_edit`) and a borderless build
  (`braille_editor_hide_border`). Weather's boxes get neither.
- **QUILL Lite's editor gets neither fix.** It is built by
  `create_richedit_document`, which never sets the flag. This is a candidate
  breach of the rule that Lite may never be ahead of, or behind, QUILL on a
  shared capability.
- **A plain edit box cannot be created with more than 64 KB of text.** Windows
  refuses, and wx silently builds RichEdit in its place. Any reading box built
  with a long initial value is RichEdit whatever the code asked for. Found by
  the probe's self-test (M14).
- **Messages are mirrored to braille.** With JAWS this was `BrailleString` (it is `BrailleMessage` since 2026-12-31),
  which may hold the display until a key is pressed.
- **Some controls take the arrow keys and speak for themselves**: table cells
  in both editors, Extend Selection Mode, the Table Studio grid, re-keyed
  sliders, and search boxes that drive a list.

## The questions, and the steps that answer them

"Good" means the tester answered that braille followed the cursor (or showed
the control correctly). "Bad" means anything else except "did not test".

### Question 1. Is RichEdit the reason braille does not follow in reading boxes?

| Step | Control | Decides |
|---|---|---|
| M02 | plain read-only box (family default) | the baseline; must be good |
| M04 | RichEdit read-only box (Weather today) | bad here and good on M02 confirms the cause |
| Q10 | `reading_field()` default | the real family helper behaves like M02 |
| Q11 | `reading_field(rich=True)` | the ten `rich=True` callers share the fault |
| Q14 | Weather's box exactly as shipped | the bug itself, reproduced outside the app |
| Q16 | Weather's box plus the editor's fix | whether the fix that keeps RichEdit is enough |
| M06, Q12, Q15 | RichEdit with links | whether clickable links can be kept |
| M03, M07, Q13 | no wrapping | whether wrapping matters |
| M09, M10, M12, M13 | rarer style flags | whether any one flag breaks braille by itself |
| M14, M15 | 3,000 lines | whether length matters, plain against RichEdit |

**Outcomes.**

- M02 good, M04 and Q14 bad, Q16 good: **Fix A.** Apply the system-edit flag
  and final-line fix inside `reading_box.style`'s caller and in
  `reading_field(rich=True)`. Small, keeps links.
- M02 good, M04, Q14 and Q16 all bad: **Fix B.** Move Weather's boxes and the
  `rich=True` callers to the plain control. Links are lost unless Q12 is good;
  decide per box whether links are worth it.
- M02 also bad: the control is not the cause. Go to question 3.
- Either way, **Fix C** if M14 differs from M02: set long text after creation
  in `reading_field`, so a box asked to be plain is plain.

### Question 2. Do the editor's braille fixes work, and does Lite need them?

| Step | Editor build | Decides |
|---|---|---|
| Q01 | QUILL as shipped: no border, flag on | the shipped state; should be good |
| Q02 | border, flag off | what the fixes are worth together |
| Q03 | no border, flag off | what the flag alone is worth |
| Q04 | border, flag on | what the border alone is worth |
| Q05 | QUILL Lite, plain mode | whether Lite has the fault today |
| Q06 | QUILL Lite, rich mode | the same, in rich mode |
| M05, M08, M11, M18 | stock RichEdit edit boxes | the stock control for comparison |
| M01 | stock plain edit box | the baseline |

Each editor step also asks three specific things: does text start in the
first cell, is a selection marked with dots 7 and 8, and does the empty last
line read as blank.

**Outcomes.**

- Q01 good and Q05 bad: **Fix D.** Move the flag and the final-line fix into
  the shared factory so `create_richedit_document` gets them, and give Lite
  the border setting. One shared implementation, not a second copy.
- Q01 bad: the editor fixes do not do what they were built for with that
  reader. Compare Q02 to Q04 to see which half fails, and reopen #616/#813.
- Q03 equal to Q01: the flag does nothing and can be retired with its
  message-loop subclass.

### Question 3. Do QUILL's messages take the braille display away?

Every one of these sends the same sentence five seconds after the tester
starts reading, and asks a third question: did the display come back by
itself, after a key, only after a routing key, or never.

| Step | How the message is sent | Decides |
|---|---|---|
| F01, Q40 | QUILL engine over a plain box | the family's normal path |
| F02 | QUILL engine over RichEdit | whether the control changes the answer |
| Q41 | announcement service over Weather's box | the Weather case end to end |
| Q42 | announcement service over QUILL's editor | the editor case |
| Q43 | Lite's `ScreenReaderVoice` over Lite's editor | Lite's separate path |
| F03 | four messages in a row | whether bursts stack on the display |
| F04, F05, F06 | Prism: both, braille only, speech only | which half takes the display |
| F07 | accessible_output2 | the fallback bridge |
| F08 | JAWS `BrailleString` | what the mirror did until 2026-12-31 |
| F09 | JAWS `BrailleMessage` | a true flash message, which should time out |
| F10 | JAWS `SayString` | speech with no braille at all |
| F11, Q44 | Windows notification and toast | the system's own channel |
| F12 | a message while in a list | whether lists differ from text |
| D03, D04 | a status label and the status bar change | silent changes; should not move the display |

**Outcomes.**

- F06 and F10 good, F05 and F08 bad: the braille mirror is the cause.
  - F09 good: **Fix E.** Send braille as a flash message
    (`BrailleMessage`) and stop using `BrailleString` for transient text.
  - F09 also bad: **Fix F.** Do not mirror transient messages to braille
    while a text control has focus; the status bar carries them. This needs a
    `speech_only` classification under GATE-BRAILLE, with the reason recorded.
- F03 worse than F01: tighten `CoalescingBrailleWriter` so a burst is one
  write.
- Q43 differs from Q41: Lite's voice and the service have diverged; fold
  Lite onto the shared behaviour.
- Everything good: messages are not the cause.

### Question 4. Does braille survive the text changing under the cursor?

| Step | What changes | Decides |
|---|---|---|
| D01 | plain box refilled while reading | Weather's refresh on the plain control |
| D02 | RichEdit box refilled while reading | Weather's refresh as shipped |
| L14 | a list replaced wholesale | the old way of refreshing a list |
| Q33 | a list refilled row by row (`refill_listbox`) | whether the family helper is better |

**Outcomes.** D02 bad and D01 good strengthens Fix A or B. D01 also bad:
**Fix G**, change `_home_set_text` to skip the write when the text is equal
and to restore the caret with a selection message, not `SetValue`. Q33 better
than L14: move the remaining wholesale list refills to `refill_listbox`.

### Question 5. Do controls that speak for themselves leave braille behind?

| Step | Control | Decides |
|---|---|---|
| Q31 | Table Studio grid | cell speech once, and the display on the cell |
| Q24 | slider with QUILL's keys | value spoken and brailled after QUILL sets it |
| Q23 | slider that reads a time | the custom accessible value reaches braille |
| Q32 | list with QUILL type-ahead | the No match message |
| Q34 | Report Fields add and reorder | the announced move |
| C04 | stock slider | baseline for Q23 and Q24 |
| L06 | stock virtual list | baseline for Q30 and Q31 |

**Outcomes.** A step that speaks twice needs its own announcement removed
(GATE-13). A step where the display does not change needs a value-change or
focus event raised after the move; `fire_focus_child` and the slider's
`NotifyWinEvent` are the two existing patterns to copy.

Not covered by the probe, because the handlers are methods of the app
windows: table-cell arrows and Extend Selection Mode in QUILL and QUILL Lite,
the word-prediction list, Reveal Codes. These are checked in the apps
themselves, using the same three questions, once questions 1 to 3 are settled.

### Question 6. Are QUILL's naming helpers reaching braille?

| Step | Helper | Decides |
|---|---|---|
| Q20 | `set_spoken_name` | a field with no visible label is named on the display |
| Q21 | `describe_group` | group name on check boxes |
| Q22 | `GroupedRadioBox` | group name and position on radio buttons |
| Q25 | status-row cells | cells read as text, not buttons |
| Q26 | three-state check boxes | the half-checked state |
| C01, C02 | stock check box and radio buttons | baselines |

**Outcomes.** Any bad step is a fix in that one helper, which repairs every
caller at once.

### Question 7. Is every stock control sound?

These are baselines. A bad result here is a reader or wx fault, not a QUILL
one, and tells us to avoid or work around that control family-wide.

- Single-line text: T01 to T09.
- Selection and continuous reading: M16, M17, M19, M20.
- Lists and trees: L01 to L05, L07 to L13, Q30, Q35.
- Other controls: C03, C05 to C10.
- Windows: W01 to W05.

## The fixes, in the order they would land

| Fix | What | Needs | Status |
|---|---|---|---|
| A | system-edit flag on reading boxes | question 1 | waiting for reports |
| B | reading boxes to the plain control | question 1 | waiting for reports |
| C | long text set after creation | M14 against M02 | waiting for reports |
| D | Lite's editor gets the editor fixes | question 2 | waiting for reports |
| E | braille as a flash message | question 3 | waiting for reports |
| F | no braille mirror over text controls | question 3 | waiting for reports |
| G | Weather refresh keeps the caret | question 4 | waiting for reports |
| H | self-speaking controls raise events | question 5 | waiting for reports |
| I | naming helpers | question 6 | waiting for reports |

Every fix lands with a test, and with the probe step that proved it re-run on
the fixed build. `tests/unit/ui/test_weather_reading_fields.py:119` asserts
`TE_RICH2` today and changes with Fix B.

## Done means

- The quick set is good with JAWS and with NVDA on at least two displays.
- Quill Weather's report follows the cursor line by line in braille.
- A message never leaves the display stuck.
- QUILL and QUILL Lite build their editor the same way.
- The rows added to `docs/qa/screen-reader-checks-2026-10.md` are closed.

## Reports wanted

At least one of each. The quick set (30 steps) is enough for the first pass.

| Reader | Display | Tester | Set | Received |
|---|---|---|---|---|
| JAWS, current | any | | quick | |
| JAWS, current | a second make | | quick | |
| NVDA, current | any | | quick | |
| NVDA, current | a second make | | quick | |
| Narrator | any | | quick | |
| JAWS, previous year | any | | quick | |
| JAWS | any | | full | |
| NVDA | any | | full | |

## Report log

Add one row per report. Keep the report files outside the repository.

| Date | Reader and version | Display | Set | Bad steps | Notes |
|---|---|---|---|---|---|
| | | | | | |

## Results by step

Fill in as reports arrive: G good, B bad, a dash for not tested.

| Question | Steps | JAWS | NVDA | Narrator | Decision |
|---|---|---|---|---|---|
| 1 reading boxes | M02 M04 Q10 Q11 Q14 Q16 | | | | |
| 2 editors | Q01 Q02 Q03 Q04 Q05 Q06 | | | | |
| 3 messages | F01 F02 F05 F06 F08 F09 Q41 Q43 | | | | |
| 4 changing text | D01 D02 L14 Q33 | | | | |
| 5 self-speaking | Q23 Q24 Q31 Q32 Q34 | | | | |
| 6 names | Q20 Q21 Q22 Q25 Q26 | | | | |
| 7 baselines | all others | | | | |

## The probe

- Source: `tools/braille_probe/`. Build with `build.ps1`; output in `dist/`.
- `python braille_probe.py --selftest out.txt` proves every step builds.
- **Version 1.5 answers the plan in the repository root's `braille.md`**, which
  now leads: this file's seven questions are the earlier rounds. 1.5 adds the
  steps lettered B, K, X, H, R, P and Z (`scenarios_v15.py`,
  `scenarios_v15b.py`), the decision and concerns sets, fixed-choice questions
  (`checks.py`), a Decisions block computed from the answers (`decisions.py`),
  a session log (`probelog.py`) and the four candidate editor surfaces
  (`surfaces/`). The root file's "Concern to step map" says which step
  decides what.
- Adding a step: append a `Scenario`, never renumber. If it decides a
  concern, add a row in `decisions.py` and regenerate the map with
  `python decisions.py --markdown`.

## Housekeeping

This file and `tools/braille_probe/` are untracked. The root layout gate does
not sanction a root `braille.md`; before committing, move it to
`docs/design/` or turn it into a GitHub issue.
