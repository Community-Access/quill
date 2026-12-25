# Checks to try with your screen reader, December 2026

Run these checks with NVDA and JAWS on Windows. Use a test profile and a
synthetic local recording. Record the app, build, reader version, display
scale and result. Keep the boxes clear until you have tried each step.
Do not include recording text, credentials or real announcements in logs.

## Cast Arrange, phase 5 (#4687)

Written test procedure, not a completed manual test.

- [ ] Save two layouts with different place order, pins, columns and startup place.
  Switch between them, verify one outcome, focus, and persistence. Export, import
  under a new name, then activate; verify importing a layout does not execute any
  of its commands or change subscriptions and files. Cancel every dialog.
- [ ] Open What Have I Changed, select a view to reset, decline and confirm in turn.
  Reset all active customizations; saved named layouts, archive state, subscriptions
  and playback positions remain. Check F1 and labels.
- [ ] Archive a disposable followed podcast. Verify ordinary places omit it, search
  can locate it, and Restore Archived Podcast returns it with progress and downloads
  untouched. Hide a New Episodes podcast and an Inbox folder independently; Show
  Hidden reports how many and Restore Hidden Row restores the specific row.
- [ ] View > My Commands > Edit My Commands: add, remove, move, cancel and save.
  Verify only the curated order appears, original keys unchanged. Pin a command to
  one row context, confirm it is at the top only there, then clear pins. Verify
  disabled or removed commands cannot run. Check F1, focus and unambiguous outcomes.

## Cast Arrange, phase 4 (#4686)

Written test procedure, not a completed manual test. Automated core tests cover
storage, order and the row-name callback; native Windows behavior remains unverified.

- [ ] With a disposable library containing two folders, several shows and episodes
  on at least two dates, open Downloads and choose View > Arrange > Place View
  Details. Verify every control has a name and F1 purpose. Escape leaves settings,
  row selection and focus unchanged.
- [ ] In Downloads choose group by folder, show, day and flat, checking sort within
  each grouping. Toggle finished episodes and verify no file or episode is deleted.
  Switch to New Episodes and confirm its distinct settings. Restart to verify storage.
- [ ] Set count and position switches independently. Check Places, Ctrl+G Go To,
  Go to Place by Number, and an Arrange move. Ensure navigation digits and chords
  still work; announcements and braille are not duplicated and focus stays on the row.
- [ ] In Place Columns, hide/reorder fields and review the sample. Cancel and compare
  with the prior actual list. In Place Row Speech, set a different field order and
  confirm. Verify visual columns do not change, the native reader reads the chosen
  row once, and selection, focus, arrows, type ahead and multi-select still work.
  Test Speak in Column Order restores native reading. If MSAA row names are not
  supported, verify the app describes the limitation and Place Columns still works.
- [ ] Switch short and long date and duration wording, including an episode with
  an invalid date or unspecified length. Verify empty facts are not invented and
  only the current place changes. Check F1, Cancel, and persistent settings.

## Cast Arrange, phase 3 (#4685)

- [ ] In Cast, use Alt+Shift+G on a podcast and on an episode. Open Favorites
  and reorder the two. Verify each move speaks and brailles once. Check F1
  and Shift+F10. On the episode press Alt+Shift+M, cancel at each prompt,
  then create For the car. Check focus after Cancel and Enter.
- [ ] Open the collection from Favorites. Confirm Enter on an episode
  uses the right podcast. Backspace returns. Press Alt+Shift+L on the
  collection. Pin its shortcut, move it first and check Alt+1 and Tab.
  Hide it, check Alt+1 again and restore it. Test Ctrl+1 still works.
- [ ] Add shortcuts to a folder, podcast, playlist, filter and current
  Find query. Rename one, restart and check its position. Remove a member
  from For the car. The episode and its playback position should survive.

## Cast Arrange, phase 2 (#4684)

- [ ] In a test library, pin two places with Alt+Shift+End. Verify one
  outcome in speech and braille, then read each row. It says pinned
  once. Move the second up. Ctrl+Z restores it. Rename and hide a place
  in turn. Check the next row gets focus after hiding and Undo Arrange
  returns focus to the restored row.
- [ ] Repeat with a folder, two podcasts in it, an expanded episode,
  a playlist, one Personal Audio item and one Continue Listening item.
  Change the sort, restart and check pins. Verify a podcast in two
  folders is pinned only where you put it. Try a drop across groups.
  Check the refusal changes nothing and Escape cancels the pickup.
- [ ] Use Shift+F10, View > Arrange and F1. Verify focus after Unpin,
  Cancel and Undo, and ordinary Ctrl+Z in an edit field. Under Storage
  verify the old protection setting reads Keep downloads.

## Cast Arrange, phase 1 (#4683)

Use three local podcasts and two folders in a disposable library. Repeat with
each reader. Record the exact build, reader and braille display separately.

- [ ] In Places, press Shift+F10. Open Arrange, then Move to Position.
  Hear the title and focused choice once. Check F1, Tab to the selected
  current number and read its range. Escape keeps the row and order.
- [ ] Pick Top, Bottom and a number in turn. Check one spoken and brailled
  outcome per move, retained focus and the neighbour on the next arrow.
  Repeat the current number. Check Alt+Up, Alt+Down and both Alt+Shift aliases.
- [ ] Start in descending Podcasts order. Try Alt+Home, Alt+End and
  Alt+Shift+Home on a folder and a podcast. Verify the remaining siblings
  keep their order. Reopen Cast and check the saved order.
- [ ] Pick up with Ctrl+X. Cancel with Escape, then try Ctrl+V after and
  Ctrl+Shift+V before a row in another folder. Verify no deletion and one
  destination report. Try a folder inside itself and check it stays put.
- [ ] Verify View > Arrange, ordinary typing and clipboard editing in Find.
  With no pickup, Ctrl+Shift+V still opens Move to Folder on a podcast.

## Progress and the status bar

Repeat in QUILL, QUILL Lite, QUILL Transcribe, QUILL Cast and Quill Radio.
Lite has a separate queue. Use a shared data folder for the other apps.

- [ ] With the queue idle, press Ctrl+Shift+PageDown. Hear one short answer
  and check it on braille. The cursor stays where it was.
- [ ] Press Ctrl+Shift+PageUp. Hear the title and reach Jobs. An empty queue
  has one explanatory row. Press F1 on the list, Details and each button.
- [ ] Start a local job. Check the open-on-start setting, then restart and
  check the saved choice. Switch to another program. A new job must leave
  keyboard focus there. With two apps open, compare their Progress rows.
- [ ] Press F6. Reach Progress with the arrows. Enter opens the same frame.
  In Transcribe use F6, Enter, Escape and F6 again. Keep the caret in
  Background work or Details through a refresh and verify the text stays put.
- [ ] Select a job. Check state, percent, time taken and left, engine, model,
  language, the labelled gauge and Details. Confirm that moving between jobs
  or reading text is possible without an announcement each time the gauge changes.
- [ ] Press Alt+P, wait for Paused, then Alt+E. Stop during a second pause.
  Check focus returns to the row. Retry the stopped job and move a waiting
  job up and down. Confirm the order with the second app.
- [ ] Leave focus on a control that will turn off. Confirm focus moves to a
  real control before the old one disappears. Check Tab and Shift+Tab at
  100 and 200 percent. Each visible, enabled action has a unique access key
  where assigned. The gauge is described in text.
- [ ] With a known synthetic result, check Open Result and Open Folder.
  Forget removes the row and leaves the file intact. Close leaves work
  running. Escape returns to the exact control you came from.
- [ ] In Speech Models, check Download and Cancel with a test double.
  Check success, a failed transfer and Retry, including the metered-network
  refusal. A dialog that needs your answer keeps focus.

## Phonon English in Speech Settings

Review the offer with a clean profile on a supported Windows PC. Use the
keyboard, a screen reader and braille. Use a mock transport for transfer
checks. Record the app, scaling, device and result. Do not save speech text.

- [ ] Open Speech and Dictation in QUILL. Repeat in Studio with Ctrl+Shift+H.
  In Speech (Offline), arrow through the engines. No transfer starts.
- [ ] Tab to Voices. The first missing Phonon voice offers Enter. Tab to
  Download, press F1 and review the size and what happens next. Check the
  name, role, visible label, focus outline and Tab order at 100% and 200%.
- [ ] Press Alt+D. Check that the question names the source, size, licence,
  privacy, location and any metered connection. No has focus. Escape
  cancels. Confirm the current voice did not change and focus returned.
- [ ] With synthetic responses, accept. In Progress, Pause, Resume and Stop
  work. Retry asks again. Read Aloud explains an active download once.
  The Studio Progress cell still reports narration. No model is used early.
- [ ] Test an interrupted download and a bad hash. Check a useful next step,
  a single result, and no silent switch to another voice. Check the same
  notice in and out of the app, including when Windows holds notifications.
- [ ] Repeat with an older local model, in Safe Mode and on a PC without
  AVX2. Each explains its own condition. None makes a network request.

## Confirm each result is reported once

Use a temporary profile, synthetic names and mocked transfers. Test with
NVDA, JAWS and Narrator. Record results for speech, braille and keyboard
at normal and 200 percent scaling. Keep real announcement text out of logs.

- [ ] Start a test job in QUILL, Lite and Transcribe. Repeat a model job in
  Studio. Check one spoken and brailled result in front, without a pop-up.
- [ ] Switch away. Check one Windows notification and no second sentence.
  Reject a notification and test Do Not Disturb. Check one quiet fallback.
- [ ] In Quiet Hours, check a success stays in history. Simulate a failure
  and verify the reason and next step are still available. Turn off each
  switch separately. Check Lite's Help menu with Alt+H, N.
- [ ] Activate the original failed notice after a retry. Confirm the first
  attempt is selected in Progress. Check Cast and Radio too. Keep a modal
  open, choose the notice, then close the modal and check the selected row.
- [ ] Leave focus on Cancel Download, then a reading field, at completion.
  Check focus before controls disable. Hold focus on a status cell while the
  bar changes. Check Tab order, the cursor and the F1 description.
- [ ] Press Shift+F9 before and after restart. Check Activity has one row per
  download and Lite has its own history. Clear the session, then use Forget
  in Progress. Check the voice files remain installed.

- [ ] With an isolated test profile and a synthetic saved transcript,
  try an empty file and a copy saved in a legacy encoding. Open each
  from Notifications and Progress. Listen for one reason and check it
  on braille. The original and any selected text must stay unchanged.
  Try a UTF-8 copy with an accented word and an emoji. Check it opens
  without a stray character before the first word. Never log its words.

## Find speakers

- [ ] Check Shift+F5 in QUILL, Lite and Transcribe with a clean profile. Tab
  reaches Find speakers. F1 explains the local step. With no models present,
  opening the window asks nothing. Press Alt+F and decline. Check that focus
  returns to the unchecked box and the count is unavailable.
- [ ] On an offline test installation with a verified pair of models, check
  Alt+F and Alt+H. Read the count and help on braille. Check Not sure and 2
  through 8. Uncheck and confirm that Tab skips the count. Check that only
  Transcribe starts checked with the models present and no saved preference.
- [ ] Use synthetic two- and three-voice recordings. Check that progress
  changes to Finding speakers once without moving focus. Review the speakers
  and times after opening the notification. Stop a synthetic run during the
  speaker pass. Check that a late result cannot create a saved transcript.
- [ ] Review clipping and focus order at 200 percent with a screen reader.
  Use a mocked transfer for Safe Mode, metered, cancelled and failed downloads.
  Check that Retry selects the new attempt and Use for Dictation stays disabled.

## Cast menus and recording keys

Use an isolated Cast library with a synthetic downloaded episode, two
chapters and a local timed transcript. Keep playback stopped. Try both
Simple and Advanced mode with the default keys. Repeat at 200 percent.

- [ ] Press Alt+N for Show notes. Press Alt+T to reach Transcript and
  arrow through its commands. Check the menu names, letters and keys on
  braille. Press Escape. Open Playback with Alt+B and check Stop is
  Ctrl+period. Check Tools with Alt+O and Add Podcast with Ctrl+N.
  Cancel without adding anything.
- [ ] Press Alt+Shift+M. Check App Sounds changes once. The recording
  window should stay closed. Repeat to restore the original choice.
  Check that Episode still lists Ctrl+Alt+Shift+M for Make Clip.
- [ ] Select the downloaded episode. Press Alt+Shift+T. Check the recording
  name, its read-only state and F1. Press Escape. Repeat with Alt+T,
  then M, with Shift+F10 and with the Command Palette (Ctrl+Shift+P).
  All four routes should select the same episode and leave sounds alone.
- [ ] Press Alt+Shift+H. Cancel at the chapter list. Repeat with Alt+T,
  then C. Check the second chapter's name, start and length in the list.
  Choose it and confirm the name on the recording field. Cancel without
  starting a job. Try a row with no download and listen for what to do
  next. Check focus returns to the list.
- [ ] Open the local transcript with Alt+Shift+R. In the reader Alt+N
  opens Navigate. Close it with Escape. Return to the main window and
  check Alt+N still goes to Show notes. Press Ctrl+Shift+PageUp from
  the main window, close Progress, then press Ctrl+Shift+PageDown. Check
  for one progress report and no focus change.

## Cloud setup and local previews

Use an isolated test profile with mocked services and empty test credentials.
Keep the microphone off. Use no personal files, real keys or live requests.

- [ ] In QUILL and Lite open Progress with Ctrl+Shift+PageUp. With an
  empty list, Tab from Jobs through Details and Minimize to Status Bar
  to Settings. Press Space. Check that App settings is selected. Press
  F1 and Escape. Check the item, OK and Cancel in Tab order. Escape should
  return to Settings. Press Alt+T, choose Set Up Cloud Transcription and
  press Enter. Check Service, F1 and Escape. Close setup with Escape.
  Focus should return to Settings, then to the editor on the next Escape.
  Repeat the account choice in Safe Mode. Check for one spoken and brailled
  explanation and no account window.
- [ ] In QUILL, Lite and Transcribe, press Shift+F5, then Alt+V. In Cast,
  select a downloaded test episode and press Alt+Shift+T, then Alt+V.
  Check that Service has focus. With the arrow keys, compare Google Gemini,
  OpenAI and Microsoft Azure. Only Azure shows Region or endpoint.
- [ ] Tab through Service, About this service, Privacy, Key, Paste Key, the
  optional region, Get a Key, Test, Save, Remove and Close. Check F1, names,
  tab order and braille at 100 and 200 percent. Remove is skipped without a
  saved test entry. Key must never speak or show the value on the display.
- [ ] On the mock host, press Alt+T from Key and decline. Check that nothing
  runs. Approve a simulated reply. Focus should move to About before Key
  becomes unavailable. Repeat while reading Privacy. Check that your place
  stays put and the result is told once. Press Alt+A to review it.
- [ ] With a disposable saved mock entry, press Alt+M. Decline once, then
  confirm. Focus should be on Service before Remove becomes unavailable.
  Escape should return to Speech model. Press Escape again and check focus
  in the app. Check that Safe Mode refuses setup.
- [ ] Select each simulated cloud model and press Alt+I. Check that you hear
  how to choose a local model, and no audio leaves this computer. Press
  Alt+M, choose a local model, try the first minute of a synthetic sample
  and stop it. Check that no document, notification or job was created.

## Read a long transcript

Use a synthetic WebVTT file with two named voices, several turns for each
and an emoji before a word you can search for. Keep the original to compare
afterwards. Repeat the reading keys on a recording result with sections.

- [ ] In QUILL press Alt+T, H, I, E. In Lite press Alt+T, D, E. Select
  the sample. The transcript gets focus and F1 explains its own keys.
  In the editor, the letters below must still type as usual.
- [ ] In Cast open a downloaded episode's transcript with Alt+Shift+R.
  In Transcribe open a finished job for review. In each app, Tab and
  Shift+Tab should reach each named control in order. Return to the text.
- [ ] Press S for the next voice and Shift+S to go back. Use Alt+S for
  the next turn by this speaker. Press W to check the time, speaker
  and section. Check both speech and braille. Playback must stay put.
- [ ] At the end of a long transcript, use H and Shift+H to move by
  section. Skip empty headings. Use Ctrl+F to find the word after the
  emoji. V hides labels. Shift+T hides or restores times. Each change
  should keep you on the same words. Check the cursor on braille.
- [ ] F shows one speaker. Escape brings back the other voices. Open F2
  and cancel. Focus returns to the text. Try a new name, refuse a merge,
  then reopen the copy. The original file's bytes should still match.
- [ ] Press D, then S. Hear the key description without moving. Escape
  leaves Key Describer. Open Save As with Alt+A in the transcript reader.
  Check the file format and save a copy with all voices. Check the name,
  language and headings in Word. Read back caption times in a plain text
  editor. Do not save changes to the original.
- [ ] Close the reader with Escape. Check where the cursor returns in
  each app. Repeat at 200 percent display scale with the same test data.

## Spelling and document language in Lite

- [ ] Start with a fresh profile. Press Ctrl+Comma, then Alt+L. Check
  that you hear **Spelling and document language**, its role, the active
  language and whether the dictionary is installed. Check braille too.
- [ ] Shift+Tab reaches **Check spelling as I type**. Two Tabs should
  take you through Language to **Curl quotes as I type**. Return with
  Shift+Tab, open F1, then press Escape. Check focus and the help about
  new Word files, existing documents and dictionary downloads.
- [ ] Arrow to French and cancel Preferences. The editor should regain
  focus. Reopen the dialog and confirm that nothing changed. Select French
  and press Enter. If a dictionary is offered, check that No has focus.
  Decline. The editor should regain focus and French should stay selected.
- [ ] Save a new rich document in Word format and check its proofing
  language. Open an existing Word file marked with another language.
  Save a copy and confirm it retained its own language. Restart Lite
  and check the preference. Repeat with Safe Mode and no new dictionary.

## Agent tasks: failures, limits and Ask First

- [ ] In Do a Document Task, sign out of Copilot and send a task. Hear one
  sentence naming the sign-in and what to do, with no error code. Shift+Tab
  to the conversation; the next line holds the details and was not spoken.
- [ ] With a spent plan, send a task. Hear "Paused." and when it resets.
  The status line starts "Paused:". Nothing more is sent. Resume carries on;
  on another try, Stop ends the pause and Resume says nothing is paused.
- [ ] Choose Allow for this task. The conversation records it and the status
  line says some steps are allowed. Press Ask First: hear "Asking first again"
  once, and the next such step asks. Check braille for each sentence.


## Agent tasks: queue and steer (#2549, not run)

- [ ] In QUILL and in QUILL Lite, start a document task that takes a while.
  Type a second message and press Enter. Hear "Queued." once, and nothing of
  what you typed. Press Alt+Q: focus lands on Queued messages and the reader
  says the row, "Next, 1 of 1", then the message.
- [ ] On the row press F2, change the words in Edit Queued Message and press
  Enter. Hear "Queued message changed." and read the new row. Press Delete:
  hear "Deleted. No messages are queued now." and focus is in Instruction.
- [ ] Queue a message and wait for the turn to end. Hear "Sent your queued
  message." once; the conversation shows it above your message.
- [ ] While a turn runs, type a note and press Ctrl+Shift+Enter. Hear
  "Steering. Your note is read after this step." and then, when the step
  ends, "Steering taken in." Check each with Codex, GitHub Copilot and
  Ollama, and check braille shows the same words.
- [ ] With Allow This Step? open, steer with "yes". The question must stay
  open until you answer it yourself.
- [ ] With Claude as the AI, steer once: hear that this AI cannot be steered
  and the message is queued. Steer again: hear only "Queued."
- [ ] Queue a message, then press Stop. Hear the stopped summary, then
  "1 message was not sent, and still queued." Press Alt+Q and Enter: a new
  turn starts with that message.

## Allowed for This Task (#2540, not run)

- [ ] In QUILL and in QUILL Lite, in a document task choose Allow for this
  task once, then press Alt+K. The reader says the title, then "Allowed for
  this task, list" and the row: "Steps like", what you allowed, and when.
- [ ] Press Delete. Hear "Removed. It asks again from the next step. Nothing
  is allowed for this task now." once, in speech and braille. Focus is on
  Close. Close the window: the status line no longer says "Some steps allowed
  for this task", and the next step of that kind asks.
- [ ] With two grants, Remove All says "Removed all 2." and what follows.
- [ ] In a project task, Alt+P in the window reaches Project rules that
  apply; each rule is one sentence and nothing there can be changed.
- [ ] With nothing granted, Alt+K opens on About this list, which says
  nothing is allowed; Remove and Remove All are unavailable.

## Permission Rules for This Project (#2616, not run)

- [ ] In QUILL and in QUILL Lite, with a project open, open Commands Allowed
  in This Project and press Alt+T. The reader says the title, then
  "Permission rules, edit, multi line" and the first line. Arrow down reads
  one rule to a line.
- [ ] Type a line that is not a rule, such as "run everything", and press
  Ctrl+S. Rules Not Saved is read with the line number and the reason. Press
  Enter: focus is back in Permission rules with the caret on that line, and
  the reader reads the line when you press the read-current-line key.
- [ ] Press Tab in the rules: focus moves to Save, it does not type a tab.
  Shift+Tab goes back. Enter in the rules starts a new line.
- [ ] Add "run docker * deny", save, and ask a project task to run a docker
  command. No question opens; the conversation says "Not run, your permission
  rules deny it" with the command.
- [ ] In Run This Command? choose Always allow this command here. The
  conversation says "Added to this project's permission rules" and the rule.
- [ ] With an allow list from an earlier build, open the window once: hear
  that the allowed commands are now permission rules and how many, once only.


## Updates wait for unfinished AI work, and the speech route (not run)

- [ ] In Radio, open Ask, type a message and do not send it. Check for
  updates with one available and choose Install and restart now. A box
  should say a message typed in the window has not been sent and that the
  update will be installed when you close the app. Hear it once. Radio
  stays open and the typed message is still there. Repeat in QUILL and
  QUILL Lite with a reply still arriving.
- [ ] Send or clear the message, close the app and start it again. Check
  that the update was installed.
- [ ] Open Help, Get Help from Support and press Send. In the message your
  mail program opens, find the Speech route line. With JAWS or NVDA running
  it should say the last announcement was spoken by the screen reader, and
  "Windows voice over a running screen reader: never". It must not contain
  any announced text.
- [ ] With no screen reader running, repeat. The line should say a Windows
  voice was used because no screen reader was running.
- [ ] In QUILL, open Progress with Ctrl+Shift+PageUp, Tab to Settings and
  press Space. Press Escape in Progress Settings. Focus should be on the
  Settings button in Progress, not in the document.


### Arrange family: additional native verification (not run)

- Cast: reset one named pin/hidden row/place label without resetting other customizations; remove one named layout explicitly.
- Radio: pin/hide/reveal from Favorites, Lineups, Search Stations and a loaded station-only Browse folder; verify focus follows the intended station, then reveal even when all stations hidden. Open mixed/unloaded source folder: native order stays intact.
- Player: pin/hide/reveal, label and switch exact local saved playlist view; verify Enter plays its actual row. In Book Library, apply a named result view, reopen and search; verify Cancel without Apply keeps saved settings unchanged.
