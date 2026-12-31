# QUILL Learn - Product Requirements Document

**Status:** Proposed. Written for owner review. Nothing here is built.
**Owner:** Jeff
**Date:** 2026-12-29
**Product (proposed):** QUILL Learn, a QuillVille app
**First course:** Markdown, for everyday writers
**First release (proposed):** 1.0.0, with the complete Markdown course

## How to read this document

QUILL Learn teaches everyday technology skills by doing them. Each lesson
explains one idea in a few short sentences, shows an example, and then puts
you in a small practice editor to try it yourself. You press Check. You hear
what you got right and the one thing to try next. You can listen to how your
writing will look as a web page, change it, and check again, as often as you
like.

The first course is Markdown: a simple way to add headings, lists, links,
pictures and tables to ordinary writing using a few typed symbols. It is for
people who write email, notes, documents, posts, podcast show notes and
GitHub issues. It assumes no technical background.

After Markdown, Learn grows in two directions. Everyday skills for the same
general audience: accessible documents, email, GitHub for people who are not
developers, keyboard skills and screen-reader skills. And, for people who want
to go further, tracks in HTML, accessible HTML, CSS, JSON and YAML, patterns
(regular expressions), Git and GitHub, the command line, JavaScript, Python,
and screen-reader-friendly coding. Every one of them is taught the same way,
in the same window, accessible first.

The learners are blind and low-vision people, and people who use screen
readers and braille displays, first. Everyone else is welcome, and nothing is
hidden from them.

This document is written for a general reader. It contains no program code.
Where it names an existing part of QUILL that Learn reuses, it does so briefly
and in plain words. The parts:

- Sections 1 to 5: what Learn is, why, and how accessibility shapes all of it.
- Sections 6 to 13: what a learner experiences, including previews in the app
  and in their own browser, and closing, pausing and coming back.
- Sections 14 to 18: how work is checked, how Learn stays robust whatever a
  learner does, how lessons are kept accurate, how lessons are made, and what
  Learn takes (and does not take) from other teaching projects.
- Section 19: the whole Markdown course.
- Section 20: the Markdown prototype, written so it can be built as it
  stands, with its first unit's ten lessons in full and a script of the
  experience from first launch to coming back the next day.
- Section 21: the later courses, both the everyday ones and the tracks for
  people who want to make web pages and write programs, including how a
  learner's own JavaScript and Python programs are run safely.
- Sections 22 onward: the optional AI tutor, how Learn is built, the gates it must pass, documentation, testing, the roadmap, risks
  and open questions.

Every requirement has an ID in the family's style, **QL-AREA-number**, a
Status line and an Acceptance line, so that work and tests can refer to it.
Every status is "To build". Section 30 lists the areas.

Keys proposed here were checked on 2026-12-29 against QUILL's key table, QUILL
Lite's command table, every QuillVille app's menu keys and the family's
system-wide show and hide keys.

## Table of contents

1. Executive summary and recommended decisions
2. Vision, audience, goals, non-goals and success measures
3. Principles
4. Accessibility at the core
5. Where QUILL Learn sits in the family
6. The learner experience, end to end
7. The main window: panes, focus and what is said
8. Keyboard
9. The practice editor
10. Preview: in the app and in your own browser
11. Braille and low vision
12. Close, pause and pick up where you left off
13. Progress, review, the playground and completion records
14. How work is checked
15. Robustness: whatever the learner does
16. Accuracy and expert review
17. How lessons are made
18. Learning from others: teaching ideas, accessibility gaps and licences
19. The Markdown course, in full
20. The Markdown prototype
21. Later courses: everyday skills, web pages and programming
22. AI as an optional tutor
23. How QUILL Learn is built
24. Gates
25. Documentation and support
26. Testing
27. Roadmap and what ships in 1.0.0
28. Risks
29. Open questions for Jeff, with recommended answers
30. Requirement areas
31. Appendix A: existing family pieces reused
32. Appendix B: glossary
33. Appendix C: sources consulted

---

## 1. Executive summary and recommended decisions

QUILL Learn teaches by putting the learner in an editor. It is not a book with
quizzes. Every lesson ends in writing the learner does themselves, which is
checked by fixed, predictable rules, explained in plain words, and shown as a
web page the learner can explore with their screen reader. Nothing is timed.
Nothing is scored as a percentage. Nothing is sent anywhere unless the learner
chooses the optional AI tutor.

Recommended decisions, each argued later:

1. **A separate QuillVille app, built from the family's shared parts.** Like
   every other app, Learn's working parts live in the shared QUILL package and
   its installer is only packaging. It runs on the shared runtime.
2. **The practice editor is QUILL's own editor, not a new one.** It is the
   same accessible editing surface QUILL and QUILL Lite use, with QUILL's
   Markdown commands and QUILL's keys. What a learner learns to press in
   Learn works the same in QUILL and QUILL Lite (section 9).
3. **The checker follows the published Markdown rules, not folklore.** Learn
   reads Markdown with a reader that follows the CommonMark specification
   (version 0.31.2) and the GitHub Flavored Markdown specification (0.29-gfm).
   The same reading drives the checker and both previews, so "what the
   preview shows" and "what the checker accepts" can never disagree
   (sections 14 and 16).
4. **Two previews, both always showing exactly what was checked.** One inside
   Learn, readable with the screen reader's usual web keys and with a spoken
   structure summary; one in the learner's own browser, from a local file,
   with nothing uploaded (section 10).
5. **Close, pause and come back at any moment.** Work, place, hints and focus
   are saved continuously. There is no "are you sure" when closing. On return,
   one short sentence says where you were and focus lands exactly there
   (section 12).
6. **Feedback is short when spoken and complete when asked for.** One
   sentence after Check ("3 of 4 done. Next: the second heading should be a
   level 2 heading."). The full list waits in the Feedback pane, each item
   saying where, what, why and what to do (sections 7 and 14).
7. **No grades, streaks or badges.** A lesson is "done" or "not yet". The
   family's interaction contracts forbid streaks, badges, reminders,
   decorative sound and welcome messages, and Learn keeps to them. A plain
   record of finished lessons can be saved or printed (section 13).
8. **Robust whatever happens.** The checker answers for any text, quickly,
   and never freezes or crashes. A gate tries every lesson against its model
   answer, its starting text and a set of deliberately damaged versions
   (section 15).
9. **Accurate, and reviewed by experts.** Every lesson names the parts of the
   specifications behind what it teaches. A gate runs every example in every
   lesson through the real reader and fails if the lesson's words and the
   reader disagree. Each lesson is reviewed by someone who knows the
   specifications and by a screen-reader user before it ships (section 16).
10. **Lessons are content, never programs.** A lesson says what to look for
    using a fixed set of built-in checks. Nothing in a lesson file runs. In
    the later JavaScript and Python tracks, only the learner's own program
    runs, when they press Run or Check, under strict limits (no network, no
    access to their files, a time limit, an output limit and a Stop key), and
    that part needs Jeff's approval before it is built (section 21.5).
    Downloaded and add-on courses are checked and signed, and refused with a
    plain reason if anything is wrong (section 17).
11. **AI is an optional tutor and never the judge.** Through Choose Your AI,
    with the learner's own ChatGPT sign-in as the recommended route (no key,
    nothing to buy, no QUILL server in between), a learner can ask "Explain
    my mistake", "Is my approach OK?", for another hint, for extra practice or
    for a review of a project. The tutor hints first and explains second, and
    gives an answer only when asked. Only the exercise and the learner's
    answer are sent, after consent, and the learner can see exactly what will
    be sent. When a learner does something no lesson foresaw, the tutor
    explains what Learn's checker found, and can pass a correct but unexpected
    answer to the lesson author; it never changes a result. Learn works
    completely without AI, and Safe Mode turns it off (section 22).
12. **Learn from others, reuse only what is licensed for reuse.** Openly
    licensed Markdown material (the Markdown Guide, GitHub's documentation,
    MDN, the CommonMark specification) can be adapted with credit. Material
    that is copyrighted without an open licence, or open only for
    non-commercial use, is studied for its teaching ideas and never copied
    (section 18).
13. **Build the prototype first.** The prototype is Unit 1 of the course: an
    orientation and nine short lessons from a first paragraph to a first
    table and a small project. It proves the window, the checker, both
    previews, resuming and the screen-reader experience before the rest of
    the course is written (section 20).
14. **1.0.0 is the whole Markdown course.** Thirteen units and 64 lessons, the
    playground, review, both previews and the completion record. Later
    courses come in two groups. Everyday skills, for the same general
    audience: writing accessible documents, email, GitHub for people who are
    not developers, keyboard and screen-reader skills. And tracks for people
    who want to go further: HTML, accessible HTML, CSS, JSON and YAML,
    patterns, Git and GitHub, the command line, JavaScript, Python and
    screen-reader-friendly coding. Markdown stays first, and stays written
    for people with no technical background (section 21).

---

## 2. Vision, audience, goals, non-goals and success measures

### 2.1 Vision

A blind person who wants to write a tidy email, a GitHub issue, a podcast
show-notes page or a short web page should be able to learn how, from
nothing, in a tool made for how they work. They should be able to make
mistakes in private, hear exactly what went wrong and why, fix it, and hear
the result the way a reader of their page would.

Most places that teach these skills are visual: a split screen, a live
preview, coloured underlines, progress bars, things to drag. A screen-reader
user can get through some of them, slowly and with effort. Learn starts from
the other end. The editor is one screen-reader users already trust. The
feedback is words. The preview is a page you can walk by heading, link,
list and table. The keys are the family's keys.

### 2.2 Who it is for

| Who | What they need from Learn |
|---|---|
| Blind and low-vision adults | Learn to format their writing, at their own pace, with no account and no sighted help. |
| People new to screen readers or braille | Practise reading and writing structured text in a safe place, where nothing can go wrong. |
| Assistive technology trainers | A structured course to give a client; lessons that work the same with every screen reader; a record the learner can show. |
| Teachers of students with visual impairments | Lessons a student can do alone in class or at home; clear wording; nothing to buy, no sign-up, no adverts. |
| People returning to work or changing jobs | Everyday skills employers expect: tidy documents, accessible writing, using GitHub to report a problem or follow a project. |
| Students | Practice that helps with coursework, notes and online forums. |
| QUILL users | A way to learn the Markdown QUILL already writes, with QUILL's own keys. |
| Sighted learners | Everything works for them too. |

### 2.3 Goals

1. Teach Markdown completely for everyday writers, from a first paragraph to
   a full page with headings, lists, links, pictures and tables, including
   writing it so everyone, including screen-reader users, can read it.
2. Make every exercise checkable, with feedback that says where, what, why
   and what to do.
3. Make the result explorable without sight, in the app and in the learner's
   own browser.
4. Let the learner stop at any moment and pick up exactly where they left off.
5. Keep everything on the learner's computer: no account, no tracking, no
   network needed after installing.
6. Be accurate: what Learn teaches matches the published rules.
7. Build an engine that can take new kinds of lesson without changing the
   window.
8. Pass every family gate from the first build.

### 2.4 Non-goals

- **Not a programming course first.** The first course, and the first
  release, are for general users with no technical background. Tracks in web
  pages and programming follow for people who want to go further (section
  21); they never become a requirement for the everyday courses, and their
  words never leak into them.
- **Not a place to run anything but the learner's own practice program.**
  No course, add-on or AI reply is ever run. Real projects belong in QUILL.
- **Not a classroom system.** No classes, rosters, teacher dashboards,
  servers or syncing. A learner can export their own record.
- **Not an exam.** No time limits, no supervision, and no claim that a
  completion record is a qualification.
- **Not a full editor.** The playground is for practice. Real documents
  belong in QUILL or QUILL Lite, and Learn hands work over to them.
- **No games.** No points, streaks, badges, leaderboards, reminders or
  celebration sounds.
- **No AI judging.** AI may explain; it never decides.
- **No video.** Lessons are text, which every screen reader and braille
  display can read.

### 2.5 Success measures

The family has no tracking and will not add any for this. Success is measured
by things the team can see directly.

| Measure | Target for 1.0.0 | How it is seen |
|---|---|---|
| Lessons passing the lesson gate | Every lesson | The content gate in the automatic build checks |
| Lessons whose examples agree with the specifications | Every example | The accuracy gate |
| Crashes or freezes on the damaged-input collection | None | Automatic tests |
| Screen-reader and braille test sheet (section 26.4) | Every row, with at least two screen readers | Hand-run, signed off by Jeff |
| A new learner finishes Unit 1 | Within an hour, without sighted help | Sessions with trainers and blind testers |
| Learners who close and return find their work as they left it | Every tester | Sessions and the resume tests |
| Feedback that "told me what to do" | Most items, as judged by testers | Review of the wording with trainers |
| Help desk emails about lost work | None | Help desk |
| Trainers who would give it to a client | At least three of five asked | Interviews |

---

## 3. Principles

1. **Accessibility is the core.** Screen reader, braille, keyboard only,
   magnification, high contrast and large text are each a normal way through
   every lesson. Section 4 turns this into requirements.
2. **The family's look, feel and keys.** One window with a menu bar and a
   status bar, panes reached with F6, F1 help everywhere, the family's AI
   menu, the family's dialogs. Someone who knows QUILL is at home.
3. **Learn by doing.** Every lesson ends in writing. Reading alone never
   finishes a lesson.
4. **Kind and practical.** Say what was done well, then the most useful next
   thing. Never "wrong", "failed", "simply" or "just". Every problem comes
   with what to do about it.
5. **Judge the result, not the keystrokes.** A heading is a heading whether
   it was typed with number signs, made with the heading key, or pasted. Every
   correct way is accepted.
6. **Accurate.** Lessons follow the published specifications and say so.
7. **Works offline.** Every bundled lesson, check, preview and hint works
   with no network.
8. **Private.** No account. Progress and work stay on the computer and move
   with the family backup.
9. **Free.** Like every family app. Nothing is sold.
10. **Speak only what the screen reader does not already say.** No greetings,
    no announcing titles, no chatter while you type.
11. **Never trap, never rush, never lose.** Focus moves only when you move it.
    Nothing is timed. Any step can be skipped. Any reset can be undone. Work is
    never lost.
12. **Honest about limits.** If Learn cannot check something, it says so
    instead of guessing.

---

## 4. Accessibility at the core

Accessibility is the reason QUILL Learn exists. Where any other goal conflicts
with it (a richer preview, a shorter lesson, a cleverer check), accessibility
wins. This section sets out who Learn must work for and how that is tested.
Every acceptance line here is run by hand with screen readers and a braille
display, not only by automatic tests.

### 4.1 Who it must work for, from the first build

- Screen-reader users, with at least two different screen readers on Windows,
  at default settings and at the settings trainers commonly teach.
- Braille display users, reading and writing contracted and uncontracted
  braille, with and without speech.
- Deafblind learners, for whom braille is the only channel, so nothing may be
  speech-only or sound-only.
- Keyboard-only users, including people who cannot use a mouse at all.
- Low-vision users: Windows Magnifier at 200 to 400 percent, large text,
  display scaling at 150 and 200 percent, high contrast themes, and people who
  use magnification and speech together.
- People with motor disabilities who use sticky keys, filter keys or voice
  control to drive the keyboard.
- People with cognitive or learning disabilities, for whom plain language,
  the same layout every time and no time pressure matter most.

### 4.2 What "at the core" means

1. **Text is the source of truth.** Every fact Learn knows (what was checked,
   what is missing, where, what a preview contains) exists as text in a
   control you can reach. Speech, braille, sound and colour are ways of
   delivering that text, never the only place it lives.
2. **The result is described, not just drawn.** The spoken structure summary
   of a preview is a full view in its own right, not a fallback.
3. **The accessible way is taught from the start.** Alt text, link text that
   makes sense on its own, heading order and table header rows are not a
   separate unit to skip. They are required in every lesson that uses
   pictures, links, headings or tables, from the first time each appears, and
   every lesson has a short "why this matters" note.
4. **Testing with assistive technology is a release gate.** A build is not
   ready to release until the hand-run screen-reader and braille test sheet
   (section 26.4) is complete and signed off.
5. **Blind people help make it.** Blind and low-vision learners and trainers
   test every phase, and a screen-reader user reviews every lesson.

### 4.3 Requirements

**QL-A11Y-1 Everything works from the keyboard alone.** Status: To build.
- Every command, pane, list, dialog and preview element can be reached and
  used without a mouse. Nothing needs a drag, a hover or a right-click
  without a keyboard route (the Applications key and Shift+F10 open every
  context menu).
- **Acceptance:** a tester completes every lesson of Unit 1, keyboard only,
  with two screen readers; the family's menu check finds no menu item without
  a shown key.

**QL-A11Y-2 Every control has a clear name, and F1 help.** Status: To build.
- Every control has a name the screen reader reads and a sentence of help
  written where the control is made (the family's F1 rule).
- **Acceptance:** the family's name and help audits pass for Learn; with two
  screen readers, tabbing through every window gives a meaningful name for
  each control, and F1 on each says what it is for.

**QL-A11Y-3 Everything spoken also reaches braille.** Status: To build.
- Every message goes through the family's announcement service, which writes
  to speech and braille together. The lesson, feedback and structure views
  are plain text a braille display can pan through.
- **Acceptance:** the family's braille parity audit passes with no
  unexplained Learn entry; a deafblind tester completes Unit 1 with speech
  off.

**QL-A11Y-4 Nothing depends on sound or colour alone.** Status: To build.
- Check results, requirement states and preview structure are words. Sounds
  only add to them.
- **Acceptance:** with sound off and a high contrast theme, a tester
  completes Unit 1 and understands every result; a review of every use of
  colour finds a text equivalent.

**QL-A11Y-5 Focus is never taken and never lost.** Status: To build.
- Checking, hints, previews, saving and background work never move focus.
  After any window closes, focus returns to where it was.
- **Acceptance:** automatic focus tests over every command; on the test
  sheet, "nothing moved my focus without my asking" passes with two screen
  readers.

**QL-A11Y-6 Learn says only what the screen reader cannot.** Status: To build.
- Learn never speaks window titles, focus moves, control names or the text
  of a control that has just gained focus. It speaks only outcomes the screen
  reader cannot know (section 7.3).
- **Acceptance:** the family's over-announcing check passes; testers report
  no double speech.

**QL-A11Y-7 Low vision is a normal way through.** Status: To build.
- Text follows the learner's chosen font and size. The window follows the
  system's high contrast colours and the family dark mode. Both previews
  follow them too. Nothing is cut off at 200 percent scaling or under 400
  percent magnification with the magnifier following the caret.
- **Acceptance:** the low-vision rows of the test sheet pass at 150 and 200
  percent scaling, in each high contrast theme, and with the magnifier
  following focus and caret in every pane.

**QL-A11Y-8 Plain, predictable language.** Status: To build.
- Lessons, feedback and hints are written so a secondary-school student can
  follow them. Every technical word is explained in everyday words the first
  time, and the glossary is one key away in every lesson.
- **Acceptance:** the wording gate passes every lesson; trainers reviewing
  Unit 1 find no unexplained term.

**QL-A11Y-9 No time pressure, ever.** Status: To build.
- No timers on the learner, no countdowns, and no messages that disappear.
- **Acceptance:** a review checklist item for every change; no learner-facing
  message is removed by a timer.

**QL-A11Y-10 Every lesson works with every supported screen reader.**
Status: To build.
- Lessons describe what to listen for in words that do not depend on one
  screen reader ("you should hear that it is a heading, level 2"). Where
  screen readers say a symbol differently, the lesson says so ("your screen
  reader may call # number, number sign, pound or hash").
- **Acceptance:** the test sheet runs each lesson's "what you should hear"
  lines on two screen readers; no lesson relies on wording only one uses.

**QL-A11Y-11 Pages Learn makes meet WCAG 2.2 AA.** Status: To build.
- The user guide, the website page, both previews and the completion record
  meet the Web Content Accessibility Guidelines 2.2 at level AA, as the family
  contracts require.
- **Acceptance:** an automatic accessibility check of the generated pages
  passes, and a hand check of headings, landmarks, link text and contrast.

**QL-A11Y-12 Blind testers in every phase.** Status: To build.
- Each phase in section 27 includes sessions with blind and low-vision
  learners and at least one trainer before its release, and what they find is
  recorded as issues before sign-off.
- **Acceptance:** each release's sign-off sheet lists the sessions held and
  their issues, each closed or deferred with a reason.

---

## 5. Where QUILL Learn sits in the family

### 5.1 Learn is not the Tutorials window

Every family app already has tutorials, in a shared Tutorials window. Those
teach **the app**: which key does what and what you should hear. Their own
rule is that nothing is graded and there is no way to fail.

QUILL Learn teaches **a subject**. Its lessons check the learner's writing,
and a lesson is done when the writing does what was asked. The two share
what they agree on:

- the tutorials' wording rules: one action per step, say why, say what you
  should hear, and never write a key into the text (keys are shown from the
  learner's own key settings, so a changed key is the key that is shown);
- a progress file that keeps lessons it does not recognise rather than
  dropping them;
- a printable book made from the same source as the window, so the two can
  never drift apart.

Learn also has its own short tutorial in the shared Tutorials window (Help >
Tutorials), which teaches the window itself.

### 5.2 The family rule about the small editor, applied to Learn

The family has a rule that QUILL Lite may never be ahead of QUILL: a
capability goes in the shared parts, and QUILL gets it at the same time.
Learn is not QUILL Lite, but the same reasoning applies, and this document
adopts it for Learn.

**QL-FAM-1 Learn is never ahead of the editors.** Status: To build.
- Any editing ability Learn's practice editor has (a Markdown command, a
  table key, a heading cue) comes from the shared parts, and QUILL has it on
  the same key. If a lesson needs a new editing ability, it is added to the
  shared editor first.
- Any Markdown check Learn adds that would help a writer (for example, "this
  link text says 'click here'") is offered to QUILL's Check This File in the
  same release, or listed with a reason in the parity table.
- **Acceptance:** an automatic test confirms every editing command in Learn
  is one of QUILL's, on the same key, or listed with a reason.

**QL-FAM-2 What Learn shows is what QUILL shows.** Status: To build.
- QUILL's own preview today uses QUILL's own hand-made Markdown reader, which
  does not follow the CommonMark specification in every case. Learn uses a
  reader that does (decision 3). Every place where the two differ on a lesson
  example is recorded as a QUILL preview bug, so QUILL can move to the same
  reader (open question Q-04).
- **Acceptance:** the rendering gate (section 24.2) shows every lesson
  example through both and lists every difference in a reviewed list that
  may only shrink.

### 5.3 Reaching Learn from the other apps

**QL-FAM-3 QUILL and QUILL Lite point to Learn, and never need it.**
Status: To build.
- QUILL's and QUILL Lite's Help menus gain "Learn Markdown with QUILL Learn".
  If Learn is installed, it opens. If not, the item says where to get it and
  mentions QuillVille, which is recommended and never required.
- **Acceptance:** both cases work; neither editor loses anything when Learn
  is absent.

**QL-FAM-4 Work moves to the editors.** Status: To build.
- "Open My Work in QUILL" and "Open My Work in QUILL Lite" (File menu) copy
  the current exercise into a new document there, using the family's
  existing hand-over between apps.
- **Acceptance:** the text arrives unchanged in a new, untitled document, and
  the lesson's copy is untouched.

---

## 6. The learner experience, end to end

Section 20.3 has the full script, keystroke by keystroke, for the prototype.
This section sets out the shape every lesson and session follows.

### 6.1 First launch

The app imposes no welcome screen, tour, dialog or spoken greeting. The family
contracts forbid them, and a screen reader is already busy reading the window.
The window opens on the **Courses** pane with the Markdown course selected and
its first lesson, "Start here: the window in a minute", ready. The family's
first-task line sits under the list:

> No lesson started. Start Lesson (Enter) begins "Start here: the window in a minute".

The welcome is **content the learner opens**: the orientation lesson's first
step, which the screen reader reads because focus lands on it. That keeps the
warmth of a welcome without Learn talking over the screen reader, and someone
coming back never hears it again.

**QL-EXP-1 A quiet start, one key from a lesson.** Status: To build.
- Learn speaks nothing and plays nothing on launch, and shows no dialog.
- Focus is on the course list. Enter starts the selected lesson or continues
  the one in progress (section 12).
- **Acceptance:** on a new profile, Learn announces nothing at launch;
  pressing Enter puts focus on the first line of the orientation lesson; any
  other lesson can be opened straight from the list.

### 6.2 Choosing a course and a lesson

The Courses pane is a tree: course, then unit, then lesson, with a filter box
above it to find a lesson by name or topic ("tables", "alt text"). Each row
says its state in words: "Unit 2, Headings, 3 of 4 lessons done". A lesson row
says "done", "in progress" or nothing. Above the tree, **Recently Studied**
lists the last five lessons opened, newest first.

Any lesson can be opened at any time. A lesson that builds on an earlier one
says so in its first step ("This lesson uses links, from Unit 6"), with a key
to go there. Nothing is locked.

**QL-EXP-2 Nothing is locked.** Status: To build.
- **Acceptance:** every lesson of every bundled course opens from the tree on
  a new profile.

**QL-EXP-3 State in words.** Status: To build.
- **Acceptance:** each row's name, as the screen reader reads it, includes its
  state; an automatic test reads every row of a sample course.

### 6.3 The parts of a lesson

Every lesson has the same parts in the same order, so a learner always knows
where they are.

| Part | What it is |
|---|---|
| 1. Goal | One sentence: what you will be able to do. |
| 2. The idea | A short explanation written for listening: short sentences, one idea each, examples you can hear, and how your screen reader says the symbols and how they show in braille. |
| 3. Example | Markdown you can read character by character, then what it becomes, described. You can preview the example. |
| 4. Why this matters | One or two sentences on how this makes writing easier for everyone to read, including people using screen readers. |
| 5. Your task | A short numbered list of what to do. The same list appears in the Feedback pane as "not checked yet". |
| 6. Practice | Starting text (sometimes empty) in the practice editor. You write. |
| 7. Check | You press Check. One sentence tells you how it went; the Feedback pane holds the details. |
| 8. Hints | Up to three for each item, from a gentle nudge to an example on different words. |
| 9. Listen to the result | The preview, in the app or in your browser, with a spoken structure summary. |
| 10. Model answer | One good answer and notes on other good answers, only when you ask. |
| 11. Wrap-up | What you can do now, in three short lines; the keys you used; what comes next. |
| 12. Stretch | An optional extra challenge for those who want one. |

Next Step and Previous Step move through the parts. The practice editor,
Feedback and Preview are available from "Your task" onward.

**QL-EXP-4 One lesson shape.** Status: To build.
- **Acceptance:** the lesson checker refuses a lesson whose parts are out of
  order or missing a "why this matters" note; every bundled lesson passes.

### 6.4 The loop: try, check, listen, fix, try again

1. The learner reads the task and writes in the practice editor.
2. They press **Check** (F4). The check takes a moment, well under a second.
3. One sentence is spoken and brailled: the count, then the single most useful
   next thing. "3 of 4 done. Next: add a description to the picture on line 5."
4. Focus stays in the editor. They can fix it at once, or press F6 to reach the
   Feedback pane for the full list.
5. In the Feedback pane, Enter on an item moves the caret to that place in
   their writing.
6. **Preview** shows the result. The structure summary says what a reader of
   the page would meet: "Heading level 1, Shopping. List of 3 items. Link,
   Fresh Market website."
7. They change it and check again, as often as they like. How many times they
   checked is never shown, never scored and never used to judge.
8. When everything asked is done: "All 4 done. Lesson complete." The family's
   task-complete sound plays if sounds are on. Next Step goes to the wrap-up.

**QL-EXP-5 Check is always there and always quick.** Status: To build.
- Check works on any text at any time, including an empty editor.
- **Acceptance:** for every lesson's starting text, model answer and damaged
  versions, Check answers within a fifth of a second on the reference computer.

**QL-EXP-6 Feedback leads with the next step.** Status: To build.
- The spoken sentence is the count plus the first item not yet done, in the
  task's order. When everything required is done, it says so and mentions an
  optional extra once.
- **Acceptance:** for each lesson, checking the starting text names the first
  item of the task.

### 6.5 Hints

Each task item can have up to three hints, from gentle to nearly there:

1. **Nudge:** where to look. "Look at the line where Fruit should go."
2. **Rule:** what the rule is. "A level 2 heading starts with two number signs
   and a space."
3. **Example:** the same technique on different words. "For example, two
   number signs, a space, then Vegetables makes a level 2 heading called
   Vegetables."

Next Hint (Alt+F7) gives the next hint for the first item not yet done, or for
the item selected in the Feedback pane. Hints are spoken once and added under
their item in the Feedback pane. Taking hints costs nothing. Learn uses them
only to suggest the lesson for review later (section 13.2).

**QL-EXP-7 A hint never gives away this answer.** Status: To build.
- The third hint shows the technique on different words.
- **Acceptance:** the lesson checker fails a lesson whose third hint contains
  the model answer's words for that item.

### 6.6 The model answer

A learner who is stuck should never stay stuck. A learner who wants to work it
out should never have the answer pushed at them.

- **Show Model Answer** (Alt+Shift+F4) is always available. Before the first
  Check it asks once: "You have not checked your work yet. Show the model
  answer anyway?" with Show and Cancel. After a Check it simply shows it.
- The model answer opens in the Lesson pane, read-only. The learner's own
  writing is not touched.
- **Use This Answer** copies the model answer into the editor, after asking,
  as one step that Undo reverses. The lesson is then recorded as "done, using
  the model answer". That is a plain fact, not a mark against anyone, and a
  later Check of the learner's own writing replaces it with "done".
- Every model answer explains why it is written that way and names other
  correct ways ("a heading with a line of equals signs under it also works").

A course for a class may choose "model answer after the first Check". It may
never lock the model answer.

**QL-EXP-8 The model answer is never locked and never forced.** Status: To build.
- **Acceptance:** tests cover showing before a Check (show and cancel), after a
  Check, and Use This Answer followed by Undo, which restores the learner's
  writing exactly.

### 6.7 Wrap-up and stretch

The wrap-up has three short parts: what you can do now; the keys you used,
shown from your own key settings; and what comes next. An optional question
invites a sentence of reflection ("Where would you use a level 3 heading?").
Reflections are kept with the learner's work and never checked or sent.

The stretch challenge is optional and checked like any task. Skipping it does
not affect "done".

**QL-EXP-9 Reflection and stretch are optional.** Status: To build.
- **Acceptance:** a lesson is done without either; a written reflection is
  saved and included in the learner's export.

---

## 7. The main window: panes, focus and what is said

### 7.1 Layout

One main window with a menu bar and a status bar, and five areas reached in
order with F6:

| Area | What it is | What it is for |
|---|---|---|
| Courses | The course tree, Recently Studied, a filter box, and a details field | Choosing what to learn. Hidden while a lesson is open; back with Ctrl+Alt+Page Up. |
| Lesson | A read-only text area, read like a document | The current part of the lesson. Arrow keys read it line by line; its headings can be reached with the editor's heading keys. |
| Practice | The practice editor (section 9) | The learner's writing. |
| Feedback | A list, one item per line, and a details field | Results, hints and notes from the last Check. |
| Preview | Three tabs: Structure, Page, and Typed and Result (section 10) | What the writing becomes. Hidden until asked for. |
| Output (JavaScript and Python lessons only) | A read-only text area, the Run and Stop buttons, and a one-line status | What the learner's program printed, and how the run ended (section 21.5). Takes the Preview area's place in those lessons. |

Areas keep their size at every display scaling, and the layout is remembered.
A stacked layout (one area per row, full width) suits magnifier users.

**QL-UI-1 Every area is reachable with F6 and from the View menu.**
Status: To build.
- F6 and Shift+F6 move between areas, the editors' own keys for this.
- **Acceptance:** from each area, F6 reaches every other visible area and
  returns; the status bar names the current area in text.

**QL-UI-2 The Lesson pane is text you read like a document.** Status: To build.
- It is not a web page and not a set of labels. It is a read-only text area,
  so every screen reader reads it with the same keys as the editor, and a
  braille display shows it as text. Examples are shown exactly as typed,
  between clear "Example starts" and "Example ends" lines.
- **Acceptance:** automatic tests confirm each lesson part's text in the pane;
  the test sheet confirms reading by line and moving by heading.

### 7.2 Focus

**QL-UI-3 Focus moves only when the learner moves it.** Status: To build.
- Check, hints, preview updates, saving and background loading never move
  focus.
- Opening a lesson puts focus on the goal line in the Lesson pane. Next Step
  from "Your task" puts focus in the practice editor. Those are the learner's
  own moves.
- Closing a dialog returns focus to the control that opened it.
- **Acceptance:** automatic tests confirm focus is unchanged after Check, Next
  Hint, saving and a preview update, from every area.

### 7.3 What is said, and when

The screen reader already says window titles, focus moves, control names,
selection in a list, and the text of a control that has just received focus.
Learn says only outcomes the screen reader cannot know. The family also asks
every new message to say how important it is ("needs you", "worth knowing" or
"routine") and how often it may be said.

| Moment | Spoken and brailled | Importance | How often |
|---|---|---|---|
| Learn opens, first time | Nothing | - | - |
| Learn opens, a lesson in progress | "Lists: you were fixing a nested list. Your work is as you left it." (section 12) | Worth knowing | Once per launch |
| A lesson opens | Nothing (focus lands on the goal line, which the screen reader reads) | - | - |
| Next or Previous Step with focus in the Lesson pane | Nothing (the caret moves to the new part's first line, which is read) | - | - |
| Next Step with focus elsewhere | The new part's name, once | Worth knowing | Once per move |
| Check, all done | "All 4 done. Lesson complete." | Worth knowing | Once per Check |
| Check, some done | "3 of 4 done. Next: ..." (one item only) | Worth knowing | Once per Check |
| Check, nothing written | "Nothing written yet. The first thing to do: ..." | Worth knowing | Once per Check |
| Check could not finish | One plain sentence saying why and what to do | Needs you | Once per Check |
| Next Hint | The hint | Worth knowing | Once per press |
| No more hints | "That was the last hint for this. The model answer is Alt+Shift+F4." (key shown from the learner's settings) | Worth knowing | Once per press |
| Preview updated | Nothing | Routine | Never spoken |
| Saved | Nothing | Routine | Never spoken |
| Saving failed | "Your work could not be saved: reason. It is still here. Copy it somewhere safe." | Needs you | Once per kind of failure per session |
| A course refused | "The course 'X' was not opened: reason." | Needs you | Once per course per session |
| A lesson changed by an update | "This lesson was updated since you were here. Your work is kept. What changed: ..." | Worth knowing | Once per lesson per update |

**QL-UI-4 Speaking with care.** Status: To build.
- Every message goes through the family's announcement service, so it is also
  brailled and follows the learner's choice of sound, speech, both or silent.
  Nothing is spoken on focus, no window title is spoken, and nothing is said
  twice.
- **Acceptance:** the family's over-announcing and braille parity checks pass;
  a test confirms each row of the table.

**QL-UI-5 Long feedback is never read in one breath.** Status: To build.
- The spoken sentence names one item. If an item's message is longer than 200
  characters, the spoken form is its first sentence followed by "More in
  Feedback".
- **Acceptance:** a test over every bundled message confirms the spoken form
  is at most 200 characters and names one item.

**QL-UI-6 Nothing is spoken while the learner types.** Status: To build.
- The optional Check As I Pause setting (off by default) updates the Feedback
  pane quietly. It never speaks, never plays a sound and never moves focus.
- **Acceptance:** with the setting on, ten seconds of typing produce no
  speech; the Feedback list updates.

### 7.4 Sounds

Sounds follow the learner's feedback choice (sound, speech, both or silent)
and their sound scheme. Learn adds no decorative sound. It uses the family's
existing sounds where they fit: task complete for a finished lesson, the
warning sound after a Check with items left, the error sound for a refused
course. The optional heading-level tones in the structure summary (section
10.3) are information, not decoration, and always come with words.

**QL-UI-7 A sound never carries a fact on its own.** Status: To build.
- **Acceptance:** in silent mode Check still speaks its sentence; a moment
  with no sound in the learner's scheme is spoken.

---

## 8. Keyboard

### 8.1 How keys were chosen

- The practice editor uses QUILL's editing keys, unchanged. The family's rule
  is that editor keys are for the editor.
- **No Learn command takes a key that QUILL or QUILL Lite uses**, even for an
  editor command Learn does not carry, so a learner's hands can move between
  Learn and QUILL without a key changing meaning.
- No Learn key equals a family show and hide key (QUILL Ctrl+Alt+Shift+Q,
  Radio Ctrl+Alt+Shift+R, Cast Ctrl+Alt+Shift+F12). Learn sets no system-wide
  key of its own unless the learner chooses one.
- The commonest action gets the shortest key. Rare or destructive actions get
  longer keys and a question first. Every menu item shows its key, and every
  command has a key or a written reason for not having one.

### 8.2 Proposed keys

Each key below was checked on 2026-12-29 as unused by QUILL and QUILL Lite.
Where another family app uses the same key in its own window for something
else, that is noted; app keys belong to their own app, so that is allowed.

| Command | Key | Why this key |
|---|---|---|
| Check My Work | F4 | The commonest action, so one key. Free in both editors. (QUILL Scan uses F4 in its own window.) |
| Check My Work, second key | Ctrl+Alt+/ | QUILL's Check This File. In Learn, checking this file is checking your work, so the same action keeps the same key. |
| Next Hint | Alt+F7 | Free across the whole family, beside F7, the editors' spelling key. |
| Repeat Last Feedback | F9 | The editors' Repeat Last Result. |
| Next Step | Ctrl+Page Down | Free across the family. |
| Previous Step | Ctrl+Page Up | Free across the family. |
| Courses and Lessons | Ctrl+Alt+Page Up | Free across the family; "up" to the contents. |
| Preview (your chosen route) | Alt+Shift+V | QUILL's Preview key. Opens the route chosen in Preferences, in the app by default. |
| Preview in QUILL Learn | Alt+F6 | QUILL's Focus Preview, which shows the preview first if it is hidden. |
| Preview in Browser | Ctrl+Shift+F5 | Free in both editors. (Quill Inkwell and QUILL Scan use it in their own windows.) |
| Next and Previous Area | F6, Shift+F6 | The editors' keys. |
| Show Model Answer | Alt+Shift+F4 | Free across the family. A longer key because it ends the puzzle. Asks first before the first Check. |
| Reset Practice | Ctrl+Alt+Shift+F11 | Free across the family. Destructive, so a long key, a question first, and Undo puts it back. |
| Pause Lesson | Pause | Free across the family. Laptops without a Pause key use the Lesson menu (written reason). |
| Glossary | Ctrl+Alt+F4 | Free across the family. |
| Run My Program (JavaScript and Python tracks only) | Alt+Pause | Free across the family. Most function keys are taken in the editors (Ctrl+Shift+F6, the first choice, is QUILL's Previous Document). Check My Work (F4) also runs the program, so laptops without a Pause key lose nothing; Run is also in the Lesson menu. Open question Q-15. |
| Stop My Program | Ctrl+Pause, or Escape in the Output area | Free across the family. Ctrl+Pause is Ctrl+Break on most keyboards, the long-standing key for stopping a running program. The Output area's Stop button is always one Tab away. |
| Describe Character | Ctrl+Shift+C | The editors' key. In Learn it also says what the symbol means in Markdown at that spot (section 20.4). |
| Tutorials (how to use Learn) | Ctrl+Alt+F1 | The editors' Tutorials key. |
| Help on This Control | F1 | The family's key. |
| Ask AI a Question | Ctrl+6 | The editors' Ask key. Learn has an editor, so it takes the editors' AI keys rather than the small apps', because one of the small apps' keys (Ctrl+F8) is the editors' Copy All. Written as a reason beside the key and a row in the family's parity table. |
| Which AI Am I Using | Ctrl+8 | As above. |
| Choose Your AI | Ctrl+4 | As above. |
| Explain My Mistake (AI) | Ctrl+3 | The editors' key for an app's own AI task. |
| Back Up and Restore Family Settings | Ctrl+Alt+F11, Ctrl+Alt+F12 | The small apps use Ctrl+Shift+F10 and F11, but those are editor keys. The editors' Back Up Settings and Restore Settings are Ctrl+Alt+F11 and F12, the same action, so Learn takes those. Written reason and parity row. |
| Remind Me of the Idea | No key; Lesson menu | Offered on return after a long break, and rarely needed otherwise. Written reason. |
| Open My Work in QUILL or QUILL Lite | No key; File menu | Used once per lesson at most. Written reason. |

**QL-KEY-1 Learn's keys live with the family's other app keys.** Status: To build.
- Learn's keys are a table in the family's app key settings, with the reason
  beside each, in the same shape as Quill Inkwell's.
- **Acceptance:** the generated keyboard reference gains a QUILL Learn section;
  the family's menu-key check passes for Learn.

**QL-KEY-2 No Learn command on an editor key.** Status: To build.
- **Acceptance:** a gate fails if any Learn-only command's key equals any key
  in QUILL's or QUILL Lite's tables, or any family show and hide key.

**QL-KEY-3 Keys follow the learner.** Status: To build.
- Learn's keys can be changed in Preferences with the family's key editor, and
  every lesson shows the key the learner has now.
- **Acceptance:** changing Check My Work changes the menu, the lesson's
  wording and the first-task line the next time each is shown.

---

## 9. The practice editor

### 9.1 Reusing QUILL's editor

The practice editor is **QUILL's own editing surface**, the native Windows
rich edit control that the family has already made work well with screen
readers and braille, used in plain-text mode with Markdown as the document's
language. QUILL Lite uses the same surface. In it, Ctrl+B writes two
asterisks on each side of the selection, because the document is Markdown.

Why reuse rather than build:

1. **Trust.** Years of findings about how screen readers read this control are
   already built in. A new editor would have to rediscover them.
2. **Skills that carry over.** The keys a learner learns are QUILL's keys.
   Learning Markdown in Learn is also learning QUILL.
3. **The family rule.** A second editor is how one app quietly falls ahead of
   or behind QUILL. One editor prevents both.
4. **Shared answers.** The family already keeps one fast, shared copy of "what
   the document says" for the status bar and for checking as you pause.

The practice editor is not a whole QUILL window. It carries the editing
commands and the Markdown tools, and leaves out files, tabs, publishing and
the rest.

**QL-ED-1 The editor is the shared one.** Status: To build.
- **Acceptance:** an automatic test confirms Learn uses no other editing
  control for practice.

**QL-ED-2 The commands the practice editor carries.** Status: To build.

| Group | Commands, on QUILL's keys |
|---|---|
| Basics | Undo, Redo, Cut, Copy, Paste, Select All, Find (Ctrl+F), Find Next (F3), Replace, Go To Line |
| Selecting | The F8 selection family (F8 starts, Shift+F8 completes), Select Paragraph |
| Markdown | Bold (Ctrl+B), Italic (Ctrl+I), Heading 1 to 6 (Ctrl+Alt+1 to 6), body text (Ctrl+Alt+0), Insert Link (Ctrl+K), Insert Table (Ctrl+Alt+T), Insert Markdown Tag (Ctrl+Alt+I), Horizontal Line (Ctrl+Alt+Hyphen), Bulleted List (Ctrl+Shift+L), check a task (Ctrl+Alt+Enter), indent and outdent (Ctrl+] and Ctrl+[) |
| Moving | Next and previous heading (Ctrl+Alt+H, Ctrl+Alt+Shift+H), Heading Organizer (Alt+Shift+O), table cell movement, matching bracket |
| Understanding | Describe Formatting (Ctrl+Shift+D), Describe Character (Ctrl+Shift+C), Reveal Codes (Alt+F3), heading, list and table cues as the caret arrives |
| Spelling | Spell check as you type, and F7 |

- Each lesson can ask learners to **type it themselves**: in the bold lesson,
  Ctrl+B is set aside so the learner types the asterisks. Pressing it says,
  once: "In this lesson, type the asterisks yourself. Ctrl+B works again
  after it."
- **Acceptance:** each command in the table works on QUILL's key; "type it
  yourself" sets aside only the named commands and says so once per lesson.

**QL-ED-3 The editor reads the way QUILL reads.** Status: To build.
- **Acceptance:** arrowing onto a line with two number signs and "Fruit" gives
  the same heading cue in Learn as in QUILL.

### 9.2 Keeping the task, the writing and the feedback apart

The task, the learner's writing and the feedback are three separate places,
never mixed in one. Instructions are never written into the practice text,
because deleting them by accident would lose the task, and the checker would
have to ignore them.

- The task is in the Lesson pane. Its items are also listed in the Feedback
  pane before any Check ("Not checked yet: 1. A level 1 heading called
  Shopping").
- The practice text holds only the learner's writing and any starting text
  the lesson gives.

**QL-ED-4 The task is never inside the practice text.** Status: To build.
- **Acceptance:** the lesson checker fails a lesson whose starting text
  contains its task sentences; deleting all the practice text leaves the task
  untouched.

### 9.3 Status bar

The status bar shows, as text: line and column, the lesson's name, "3 of 4
done" after a Check, and "Saved" or "Not saved: reason". It is reached with
the family's status bar keys and never relies on colour.

---

## 10. Preview: in the app and in your own browser

A sighted learner glances at a preview and sees that the heading is big and
the list has bullets. A screen-reader learner needs the same answer in a form
they can use. Learn offers the result two ways, in the app and in the
learner's own browser, and both always show exactly what the checker saw.

### 10.1 Where this comes from in QUILL

QUILL already has both routes:

- **Preview in the app**: QUILL's side preview, which shows the rendered page
  inside QUILL using the system's built-in web view, updated shortly after
  typing pauses, and its in-app Preview window.
- **Preview in Browser**: QUILL writes the page to a local file in its own
  data folder and opens it in the browser the learner chose in Preferences
  (system default, Edge, Chrome, Firefox, Brave or Opera). It reuses one page
  per document, rewrites that page quietly as the text changes so a reload
  shows the latest, opens the browser only when asked, and deletes its
  preview pages when it closes.
- Both build the page with QUILL's preview page builder and pass it through
  QUILL's preview safety rules: links only to web, email, in-page and relative
  addresses; pictures only from relative paths, secure web addresses or
  embedded pictures that cannot carry script; no scripts, frames or event
  handlers; and a content security policy on every page.

Learn reuses all of that: the web view, the browser choice, the one-page
reuse, the quiet rewrite, the clean-up, the page builder's look (including
dark mode) and the safety rules. The one thing Learn changes is the Markdown
reader inside: Learn's follows the specifications (section 14.2), so the page
matches what the checker accepted. QUILL is offered the same reader (Q-04).

### 10.2 The three tabs of the in-app preview

| Tab | What it is | Best for |
|---|---|---|
| **Structure** (first) | A read-only text area listing what a reader of the page meets, in order, one item per line, indented to show what is inside what. | Hearing or brailling the shape of the result quickly, and checking it is what you meant. |
| **Page** | The rendered page in the built-in web view. The screen reader's usual web keys work: H for headings, K for links, L for lists, T for tables, and table reading keys inside a table. | Experiencing the page as a web reader would. |
| **Typed and Result** | Each part of your writing next to what it becomes, line by line: "You typed: two number signs, space, Fruit. A reader gets: heading, level 2, Fruit." | Understanding why the result is what it is. |

Ctrl+Tab and Ctrl+Shift+Tab move between the tabs. Focus Preview (Alt+F6)
moves focus into the preview, showing it first if hidden.

### 10.3 The Structure tab

For this writing:

    # Shopping

    Things to buy **today**:

    - Apples
    - Bread
      - Rye, if they have it

    See the [Fresh Market website](https://example.org/market).

    ![A basket of red apples](apples.jpg)

    | Item   | Price |
    |--------|------:|
    | Apples |  3.00 |

the Structure tab reads:

    Heading level 1: Shopping
    Paragraph: Things to buy today: (bold: "today")
    List, 2 items
      Item 1: Apples
      Item 2: Bread
        List, 1 item
          Item 1: Rye, if they have it
    Paragraph: See the Fresh Market website. (link: "Fresh Market website", goes to example.org/market)
    Picture: described as "A basket of red apples"
    Table, 2 columns, 1 row plus a header row
      Header row: Item, Price (Price is lined up on the right)
      Row 1: Item: Apples. Price: 3.00
    End of page. 1 heading, 2 lists, 1 link, 1 picture, 1 table.

Each line is a real line of text, read with the arrow keys and panned on a
braille display. Enter on a line moves the caret in the practice editor to
where that item was written. A line about something the checker found starts
with "Check:", so the learner meets the issue where it is.

Table rows are read the way a screen reader reads a table with a proper
header row: each cell with its column's header. That is the lesson the table
lessons teach (section 20.5, lesson 8).

**Read Outline** (a button on the Structure tab, and the Preview menu) speaks
only the headings, in order, with their levels, so the learner can hear the
shape of a longer document in a few seconds. An optional setting plays a
short rising tone for each heading level as it is spoken; the words are
always spoken too.

**QL-PRV-1 A structure summary for every lesson.** Status: To build.
- It covers every element the course teaches: headings, paragraphs, bold,
  italic, strikethrough, lists, task lists (with "checked" or "not checked"),
  links, pictures, quotes, horizontal lines, text shown exactly as typed,
  tables, footnotes and the few web tags the course allows.
- **Acceptance:** for every model answer, the Structure tab lists every
  element of the rendered page, compared automatically with the page itself,
  and Enter on each line moves the caret to where it was written.

**QL-PRV-2 Typed and Result.** Status: To build.
- **Acceptance:** for every model answer, each line of the writing appears with
  what it became; symbols are named in words, using the same names as the
  symbol helper (section 20.4).

**QL-PRV-3 Element lists.** Status: To build.
- From the Preview menu: Headings in This Page, Links in This Page, Tables in
  This Page. Each is a simple list; choosing an item moves the caret to it.
- **Acceptance:** each list shows every element of its kind, in order, with
  its level, its address or its size, and Enter moves the caret there and
  returns focus to the editor.

### 10.4 Preview in your own browser

Learners will read and write on the web with their own browser and their own
screen reader settings, so Learn lets them practise there.

**QL-PRV-4 Preview in Browser.** Status: To build.
- **Preview in Browser** (Ctrl+Shift+F5) writes the rendered page to a local
  file in Learn's own data folder and opens it in the browser chosen in
  Preferences (the same choice QUILL offers).
- **Local only.** The page is a file on the computer. Nothing is uploaded.
  The page asks the network for nothing: pictures from web addresses are not
  loaded unless the learner turns that on, and their descriptions are shown
  in their place, which is also the lesson about descriptions.
- **A proper page.** The page has a title ("Shopping, from QUILL Learn"), its
  language set to the course's language, a main landmark holding the
  learner's writing, and a short header saying which lesson it came from, so a
  screen reader's landmark and heading keys behave as on any good web page.
- **One page, reused.** Repeating Preview in Browser for the same lesson
  rewrites the same file. While that page is the preview in use, Learn also
  rewrites it shortly after typing pauses, so pressing F5 in the browser shows
  the latest writing; Learn never opens a new browser tab on its own. A
  different lesson gets its own page.
- **Tidy.** Preview pages are deleted when Learn closes, and any left by a
  crash are deleted the next time Learn starts.
- **Acceptance:** the page opens in each supported browser; no network request
  is made by the page with default settings (an automatic test watches); the
  page passes the accessibility check (title, language, landmarks, headings);
  ten previews of one lesson leave one file; quitting deletes the files, and
  files left by a forced stop are gone after the next start.

**QL-PRV-5 Preview in QUILL Learn.** Status: To build.
- **Preview in QUILL Learn** (Alt+F6) shows the in-app preview on the tab used
  last, Structure the first time. It updates after Check and shortly after
  typing pauses while visible, and on demand (Refresh, F5 inside the preview
  only). It never speaks when it updates and never moves focus. If the Page tab
  has focus when it updates, it keeps the reading position where it can.
- **Acceptance:** tests confirm no speech and no focus change on update; the
  test sheet confirms the screen reader's web keys work in the Page tab with
  two screen readers, and that the reading position is kept.

**QL-PRV-6 Choose your preview.** Status: To build.
- A setting, "Preview opens", offers In QUILL Learn (the default) or In My
  Browser. Preview (Alt+Shift+V) uses that choice. The two route keys always
  open their own route, whatever the setting.
- **Acceptance:** each setting value sends Alt+Shift+V to its route; Alt+F6
  and Ctrl+Shift+F5 are unaffected by the setting.

**QL-PRV-7 Both routes show exactly what was checked.** Status: To build.
- The checker, the Structure tab, the Page tab and the browser page all come
  from one reading of one moment of the text. A preview made after a Check
  says, in its header, "Checked just now" or "Changed since your last Check".
- **Acceptance:** an automatic test changes the text between reading and
  showing and confirms every view reports the same moment; the browser page
  and the Page tab are identical for every model answer.

**QL-PRV-8 Safe pages.** Status: To build.
- Both routes use the family's preview safety rules (section 10.1).
- **Acceptance:** a collection of hostile writing (script tags, script
  addresses in links, disguised event handlers, pictures that can carry
  script) produces pages with nothing that can run, in both routes.

---

## 11. Braille and low vision

### 11.1 Braille

- The Lesson pane, Feedback details and Structure tab are text, so a braille
  display shows them as text and pans along long lines.
- Feedback list lines are short enough for one or two lines of a 40-cell
  display: "Line 5: picture has no description".
- Markdown is a language of symbols, and braille readers need to know how
  each symbol shows on their display. Every lesson in Unit 1 says how its
  symbols are written in Unified English Braille and that computer braille
  may show them as single cells (section 20.5). The orientation lesson shows
  how to set the screen reader to speak all punctuation while writing
  Markdown, and to show computer braille in the editor if the learner prefers.
- The completion record, the course book and the glossary can be saved as
  text for QUILL's braille tools to turn into a braille file.

**QL-BRL-1 Feedback fits a display.** Status: To build.
- **Acceptance:** every bundled feedback list line is 80 characters or fewer;
  an automatic test enforces it.

**QL-BRL-2 Symbols are taught for braille readers.** Status: To build.
- **Acceptance:** each Unit 1 lesson lists its symbols with their braille
  forms, checked by a braille reviewer (section 16).

**QL-BRL-3 Braille-only completion.** Status: To build.
- **Acceptance:** a tester using braille with speech off completes Unit 1,
  including the table lesson and the project.

### 11.2 Low vision

- Fonts and sizes follow the family editor font setting, in every area.
- Light, dark and the system's high contrast colours, which always win.
- Both previews use a large base font and follow dark mode and forced
  colours.
- Feedback locations are given as line numbers and also shown by selecting
  the line in the editor, which follows high contrast.
- The stacked layout puts one area per row for less side-to-side travel.

**QL-LV-1 Low-vision layout.** Status: To build.
- **Acceptance:** at 200 percent scaling with 24-point text, every area shows
  its text without clipping; the stacked layout is in the View menu and
  remembered.

**QL-LV-2 High contrast always wins.** Status: To build.
- **Acceptance:** in each Windows high contrast theme, Learn's controls use
  only system colours and both previews follow forced colours.

---

## 12. Close, pause and pick up where you left off

People learn in short sessions: on a bus, between meetings, before the
battery dies. Learn must let them stop at any moment, in any way, and come
back to exactly where they were. This is its own requirement area, **QL-RES**.

### 12.1 What is kept, all the time

Learn keeps, for every lesson a learner has opened:

| Kept | Example |
|---|---|
| The practice text | Every character, including what was typed a second ago |
| Caret and selection | Line 4, column 12, with "Bread" selected |
| The part of the lesson | Reading the idea, writing, after feedback, reading the model answer |
| Where in the Lesson pane | The line the caret was on while reading |
| The last feedback | The list as it was, marked "from your last Check" |
| Hints shown | Which hints, for which items |
| How often Check was pressed | Kept for the learner's own record only; never shown as a score |
| Which area had focus | Practice, Lesson, Feedback or Preview, and which preview tab |
| The preview choice | In the app or in the browser |
| Reflections and stretch work | As written |

All of it is saved continuously, not only when closing: about a second after
typing pauses, at least every ten seconds while typing goes on, and at every
change of part, Check, hint or area. Saving always writes a complete new copy
and then swaps it in (the family's safe saving), so a sudden stop leaves the
previous copy or the new one, never a broken file.

**QL-RES-1 Saved continuously and safely.** Status: To build.
- **Acceptance:** a test stops Learn by force while typing and loses at most
  the last second of typing; every row of the table is restored exactly.

**QL-RES-2 Close at any moment, with no question.** Status: To build.
- Alt+F4, closing from the taskbar, Windows restarting or signing out, a
  crash or a power cut: none of them asks "are you sure" and none of them
  loses work. A normal close saves everything first.
- **Acceptance:** for each way of closing (including a forced stop and a
  simulated power cut during saving), reopening restores the session; closing
  never shows a dialog.

### 12.2 Pause

Nothing in Learn is timed, so there is nothing to stop. Pause exists because
people want to say "I am stopping now" and know it is safe.

**QL-RES-3 Pause Lesson.** Status: To build.
- **Pause Lesson** (the Pause key, or Lesson > Pause) saves everything at
  once and says "Paused. Your work is saved. Press Enter or any key in the
  lesson to carry on." The window stays where it is. Optionally (a setting,
  off by default) it minimises Learn.
- Minimising Learn or leaving it idle changes nothing: there are no timers,
  streaks or counters to stop.
- **Acceptance:** Pause writes the session immediately; the next key in the
  lesson continues without any further message.

### 12.3 Coming back

On launch with a lesson in progress, one short sentence says where the learner
was, and focus lands exactly there.

> "Lists: you were fixing a nested list. Your work is as you left it."

The first-task line under the Courses tree also says it, with **Continue**
(Enter) as the default and **Choose Another Lesson** beside it. If the learner
last had focus in the practice editor, Learn opens the lesson and puts focus
in the editor at the saved caret and selection, so their first arrow key is
where they were.

If they have been away a while (seven days by default, changeable, or never),
the sentence adds an offer, never a forced step: "It has been a while. Remind
Me of the Idea is next to Continue." The first-task line then has three
buttons, reached with Tab: **Continue** (the default, Enter), **Remind Me of
the Idea**, which speaks the lesson's own one-sentence summary of the idea and
then continues, and **Choose Another Lesson**.

**QL-RES-4 Come back to exactly where you were.** Status: To build.
- **Acceptance:** for each saved part of a lesson (reading the idea, writing,
  after feedback, model answer, wrap-up), closing and reopening restores the
  lesson, part, text, caret, selection and focus, and the sentence names the
  lesson and what the learner was doing.

**QL-RES-5 The reminder is offered, never forced.** Status: To build.
- **Acceptance:** after the set number of days, the sentence includes the
  offer; ignoring it changes nothing; setting the delay to "never" removes it.

### 12.4 Several lessons at once

A learner may have several lessons and courses in progress. Each keeps its
own place. Recently Studied lists the last five, newest first, each with its
state ("Tables: writing, not checked yet").

**QL-RES-6 Every lesson resumes on its own.** Status: To build.
- **Acceptance:** with three lessons in progress in two courses, opening each
  restores its own state; Recently Studied lists them in order.

### 12.5 Surviving updates, Safe Mode, portable copies and new computers

- **Updates.** Progress and work are stored with the version of each lesson
  they were made against. When a lesson changes, the learner's work is never
  replaced, "done" stays done, and the learner is told plainly once what
  changed (section 15.5).
- **Safe Mode.** Progress and work are kept and usable. Safe Mode turns off
  AI and add-on courses only; a lesson from an add-on course shows "This
  lesson comes from an add-on, which is off in Safe Mode. Your work in it is
  kept."
- **Portable copies.** A portable Learn keeps its progress in its own data
  folder beside the program, like other portable family apps.
- **New computer.** The family backup (Back Up Family Settings) includes
  Learn's folder: progress, practice work, earlier attempts, reflections,
  the playground and Learn's settings. It does not include preview pages or
  any cache, which are remade. The backup's own summary says this in words.

**QL-RES-7 Progress survives updates, Safe Mode, portable use and moving.**
Status: To build.
- **Acceptance:** tests for each: an update that changes a lesson in
  progress; a Safe Mode start; a portable copy moved to another folder; a
  family backup restored onto a clean profile, after which every lesson's
  state is restored.

### 12.6 When something goes wrong

**QL-RES-8 A damaged progress file never stops anyone.** Status: To build.
- A progress or work file that cannot be read is moved aside (the family
  keeps such files in a quarantine folder rather than deleting them), the
  last good copy is used if there is one, and the learner is told once in
  plain words: "Your saved place in 'Tables' could not be read, so the lesson
  starts again from the beginning. Your earlier attempts are in Lesson >
  Earlier Attempts." Learn never crashes over it.
- **Acceptance:** a test damages each kind of file in turn; Learn starts,
  says the sentence, and the damaged file is kept aside.

**QL-RES-9 Two copies of Learn at once.** Status: To build.
- Learn allows one main window per person on a computer. Starting it a second
  time brings the first window to the front instead (the family does this for
  its other apps). If a second copy is started anyway (for example a portable
  copy and an installed one sharing a folder), the second opens the lessons
  read-only, says "QUILL Learn is already open, so this window is read-only
  to keep your work safe", and never writes over the first copy's work.
- **Acceptance:** starting Learn twice brings the first window forward; a
  forced second copy writes nothing.

**QL-RES-10 Saving that fails is never silent.** Status: To build.
- If saving fails (disk full, folder locked by a sync program), the learner is
  told once, the work stays in the window, and Learn retries quietly. The
  status bar shows "Not saved: reason" until it succeeds.
- **Acceptance:** a test makes the folder unwritable; the sentence is spoken
  once; when the folder becomes writable, the next save succeeds and the
  status bar says "Saved".

---

## 13. Progress, review, the playground and completion records

### 13.1 Progress

Each lesson is "not started", "in progress", "done" or "done, using the model
answer". There is no score, no percentage across the course and no streak.
The course row says "7 of 12 lessons done", which is a fact, not a grade.

**QL-PRG-1 Progress is plain facts.** Status: To build.
- **Acceptance:** nothing in Learn's interface shows a percentage, a points
  total, a streak or a rank.

### 13.2 Review

People forget. Review offers, only when the learner asks, a few short practice
items from lessons they finished more than a week ago, or finished after two
or more hints or with the model answer. Each item is a small exercise,
checked like any other. The waiting period grows each time (one day, three,
seven, then twenty-one), worked out when the learner opens Review. Nothing runs
in the background.

There are no reminders or notifications. Review is a menu item and a line at
the top of the Courses tree: "Review: 5 items ready".

**QL-PRG-2 Review only on request.** Status: To build.
- **Acceptance:** with a simulated calendar, items appear at the stated
  intervals; no message ever mentions review unless the learner opens it.

### 13.3 The playground

The playground is a practice editor with both previews and the accessibility
checks from Unit 12 (heading order, picture descriptions, link text, table
header rows), but no lesson. It is where a learner tries things out. Its text
is kept between sessions. Its only check is "Check for Accessibility",
because a playground has no task.

**QL-PRG-3 Playground.** Status: To build.
- **Acceptance:** playground text survives closing; its check runs only the
  accessibility rules; Open My Work in QUILL works from it.

### 13.4 Completion record

The record is a plain document: the learner's name if they choose to add it,
the course, each lesson with the date it was first finished and whether the
model answer was used, and the projects' text if the learner chooses. It can be
saved as a web page (meeting WCAG 2.2 AA), as Markdown or as plain text, or
printed. It does not call itself a certificate and claims nothing beyond what
it lists.

**QL-PRG-4 Completion record.** Status: To build.
- Made on the computer, never uploaded, never signed by QUILL: it is the
  learner's own statement.
- **Acceptance:** the record of a sample profile matches the expected text in
  each format; the web page passes the accessibility check.

**QL-PRG-5 Take your learning with you.** Status: To build.
- A learner or trainer can export all progress and work as one file and
  import it on another computer, as well as through the family backup.
- **Acceptance:** export then import onto a clean profile restores every
  lesson's state.

---

## 14. How work is checked

### 14.1 What the checker must be

The checker reads the learner's writing and the lesson's list of what to look
for, and reports on each item. It must be **right** (it follows the published
rules), **fast** (well under a second), **total** (it answers for any text,
however strange) and **kind** (section 14.6). Only fixed, predictable rules
decide whether a lesson is done. AI never does.

### 14.2 Reading Markdown by the rules

**What QUILL uses today.** QUILL's previews read Markdown with a reader QUILL
wrote itself. It handles headings, lists, code, tables and emphasis well for
everyday documents, but it was not written to follow the CommonMark
specification case by case, and a teaching tool cannot afford "nearly". If
Learn told a learner that one space before a nested list item is fine because
QUILL's preview showed it that way, and GitHub showed it differently, Learn
would be teaching folklore.

**What Learn uses.** Learn reads Markdown with **markdown-it-py**, an
open-source reader that follows the CommonMark specification and passes its
test examples, with GitHub Flavored Markdown's tables and strikethrough
switched on, and small additions for task lists, footnotes and front matter.
It is already inside the family's shared runtime (it arrives with another
library the family uses), it is free to use under the MIT licence, and it
reports where in the text each piece came from, which is how feedback can say
"line 5". Learn would list it as a direct, approved dependency, as the family
does for every library it uses itself.

An alternative is **cmarkgfm**, which wraps GitHub's own reader and so matches
GitHub exactly, but it is compiled code rather than plain Python, it does not
report positions as finely, and it would need to be added to the runtime. The
recommendation is markdown-it-py, with GitHub's own behaviour used as a
second opinion in the accuracy gate (section 16.4). Open question Q-03.

**One reading, everywhere.** The checker, the Structure tab, the Page tab and
the browser page all come from one reading of the text, so they cannot
disagree.

**QL-GRD-1 The reader follows the specifications.** Status: To build.
- **Acceptance:** every example in the CommonMark specification 0.31.2 and
  every extension example in the GitHub Flavored Markdown specification
  0.29-gfm gives the expected page through Learn's reader, apart from
  differences the safety rules make on purpose, each listed; this runs in the
  automatic build checks.

### 14.3 What a lesson says to look for

Each lesson has a short list of **task items**, the same items the learner
reads in "Your task". For each item the lesson file holds, in plain fields:

| Field | Example |
|---|---|
| What the learner is asked | "A level 2 heading called Fruit" |
| Whether it is required or an optional extra | Required |
| What to look for | "A heading, level 2, whose words are Fruit" |
| How strictly to compare words | Ignore capitals and extra spaces (the usual setting) |
| What to say when it is done | "Your level 2 heading, Fruit, is there." |
| What to say when it is not | "There is no level 2 heading called Fruit yet." |
| What to do about it | "Start a new line with two number signs, a space, then Fruit." |
| Three hints | Nudge, rule, example on different words |
| The part of the idea it practises | The "heading levels" paragraph |
| The specification behind it | CommonMark 0.31.2, section 4.2, ATX headings |

"What to look for" is always chosen from a fixed set of **built-in checks**,
with the lesson supplying only the details (which element, which words, how
many). A lesson cannot invent a new kind of check or include anything that
runs. The built-in checks for Markdown:

| Group | What they can look for |
|---|---|
| Structure | That an element exists; how many there are; their order; what is inside what; the heading outline |
| Words | That visible words contain, equal or follow a simple pattern, compared with a chosen strictness |
| Emphasis | That given words are bold, italic, struck through or shown exactly as typed |
| Links and pictures | Where a link goes; its words; that a picture has a description that says what it shows |
| Lists | The items' words; bulleted or numbered; the starting number; whether a task is checked |
| Tables | How many columns and rows; the header row's words; a cell's words; how a column is lined up |
| Text shown exactly as typed | That a block holds given lines; its stated language label, if the lesson asks |
| The finished page | A simple question about the page made (for example, "the page has one main heading") |
| Accessibility | Headings that do not skip levels; one main heading; every picture described, and not by its file name; link words that make sense on their own; tables with a header row; no empty header cells; not too many emoji in a row; plain language. These reuse the rules of QUILL's accessibility checker for writing. |
| How it was typed | Only in a lesson about a particular way of typing something (for example, a lesson about the backslash): that the writing used that way |
| Kept text | That given starting words are still there, for "edit this" exercises |

**QL-GRD-2 Built-in checks only, and each one is safe.** Status: To build.
- Each built-in check only reads the writing and the lesson's details. It
  cannot read files, use the network, look at the clock or see anything else
  on the computer, and it has a time limit.
- **Acceptance:** an automatic test confirms the checks reach nothing outside
  the writing; every check is tested with large amounts of random text
  (section 26).

**QL-GRD-3 Words are compared sensibly.** Status: To build.
- By default, comparisons ignore capitals, extra spaces, the difference
  between straight and curly quotation marks, and different ways of encoding
  the same accented letter. A lesson can ask for stricter.
- **Acceptance:** "Fruit", " fruit ", "FRUIT" and "Fruit" with a non-breaking
  space all match a lesson asking for Fruit.

**QL-GRD-4 Judge the result, not the route.** Status: To build.
- Checks look at what the writing makes, not which characters made it, unless
  the lesson is about those characters. Asterisks and underscores both make
  italic. Hyphens, asterisks and plus signs all make bullets. A heading
  underlined with equals signs is a heading. A "how it was typed" check is
  allowed only in a lesson whose goal names that way of typing.
- **Acceptance:** every lesson's list of other accepted answers passes
  (section 17.3); the lesson checker refuses a "how it was typed" check in a
  lesson whose goal does not mention it.

### 14.4 The report after each Check

For each task item, the report gives:

| Part | Meaning |
|---|---|
| State | Done; started (some of it done); not yet; or could not be checked |
| Required or extra | Whether it counts towards "done" |
| Message | One plain sentence about what is there |
| What to do | Practical advice |
| Where | Line and column, when it is about a place in the writing |
| The idea | A link to the part of the lesson it practises |
| Common mistake | The name of a recognised common mistake, if one was found |

The report as a whole also carries notes ("These lines look like the lesson's
instructions"), whether the lesson is done, and which version of the lesson
and which moment of the text it describes. It is the same shape as the
family's Check This File problems, so the Feedback pane behaves like QUILL's
Problems pane.

**QL-GRD-5 Partly done is said as partly done.** Status: To build.
- An item made of several parts is "started" when some are there, and its
  message says which ("Your list has 3 items; it needs 4."). The count after
  Check counts items fully done, required ones first ("3 of 4 done"). Optional
  extras are mentioned once everything required is done.
- **Acceptance:** sample lessons with several-part items report "started" and
  name the part that is done.

**QL-GRD-6 Every structural item has a place.** Status: To build.
- **Acceptance:** every item about an element in the writing gives a line and
  column; Enter in the Feedback list moves the caret there.

### 14.5 Common mistakes

For each common wrong turn, Learn has a small recogniser and a sentence of
targeted advice, which replaces the general advice when it fits. Recognisers
run only when an item is not done. Each is grounded in the specification
section that explains why the writing behaves as it does.

| Mistake | Recognised when | Advice | Why (specification) |
|---|---|---|---|
| No space after number signs | A line starts with number signs and a letter | "Put a space after the number signs. Without it, Markdown treats the line as ordinary words." | CommonMark 4.2 |
| Too many number signs | Seven or more | "Headings go from one number sign to six. Seven makes ordinary words." | CommonMark 4.2 |
| Spaces inside bold | Two asterisks, a space, words, a space, two asterisks | "Take out the spaces just inside the asterisks." | CommonMark 6.2 |
| Bold never closed | Opening asterisks with no closing pair in the paragraph | "There are two asterisks on line 3 that start bold, but none to end it." | CommonMark 6.2 |
| Underscores inside a word | Underscores used for italic in the middle of a word | "Underscores in the middle of a word do not make italic. Use asterisks." | CommonMark 6.2 |
| A number that is not a list | A line like "1986. A good year." meant as words | "A number, a full stop and a space at the start of a line make a numbered list. Put a backslash before the full stop to keep it as words." | CommonMark 5.2, 2.4 |
| A list that joined the paragraph | A list right after a paragraph line, not starting at 1 | "A numbered list right after a paragraph must start at 1, or have an empty line before it." | CommonMark 5.3, examples 304 and 305 |
| Nested item not indented enough | A sub-item indented by one space | "Indent a sub-item so it lines up with the words of the item above, usually two spaces after a hyphen." | CommonMark 5.2 |
| Space between link parts | Square brackets, a space, round brackets | "Take out the space between the closing square bracket and the opening round bracket." | CommonMark 6.3 |
| Link parts the wrong way round | Round brackets before square | "The square brackets come first, with the words, then the round brackets, with the address." | CommonMark 6.3 |
| Link words that say nothing | "click here", "here", "link", "read more" | "Many screen-reader users list a page's links on their own. 'Click here' tells them nothing there. Say where the link goes." | WCAG 2.2, 2.4.4 |
| A picture described by its file name | Description equals the file name, or just "image" | "Describe what the picture shows, not its file name." | WAI images tutorial |
| "Image of" | Description starts "image of" or "picture of" | "Screen readers already say it is a picture. Start with what it shows." | WAI images tutorial |
| A block of exact text never closed | Three backticks with no closing three | "The block that starts on line 6 never ends, so everything after it is shown exactly as typed. Add three backticks on a line of their own." | CommonMark 4.5 |
| Table with no line under the header | No line of hyphens after the first row | "A table needs a second line of hyphens and pipes under the header row." | GFM 4.10 |
| Too many cells in a row | A row with more cells than the header | "Row 3 has 4 cells and the header has 3. The extra cell is left out of the table." | GFM 4.10 |
| Three hyphens under a line of words | A line of words directly followed by three hyphens | "Three hyphens right under a line of words turn it into a heading. Put an empty line before the hyphens." | CommonMark 4.3, 4.1 |
| An invisible line break | A line break made with two spaces at the end of a line | "That line break is two spaces at the end of the line, which you cannot hear or see. A backslash at the end does the same, and you can hear it." | CommonMark 6.7 |
| An answer to a different lesson | The writing fits another lesson far better | "This looks like the answer to 'Links'. This lesson asks for a heading." | - |

**QL-GRD-7 Mistake recognisers are proven.** Status: To build.
- Each has at least three examples it must catch and three it must not, taken
  where possible from the collection of real learner mistakes (section 26.6).
- **Acceptance:** each lesson's sample mistakes produce their advice (the
  lesson gate).

### 14.6 Wording

- Start with what is there. "Your heading is there. It is level 3; this one
  needs level 2."
- One idea per sentence. Everyday words.
- Say what to do ("Put a space after..."), never "You should have...".
- Never: wrong, incorrect, failed, error, mistake (in learner-facing text),
  simply, just, obviously, easy, of course, oops, or exclamation marks.
- Name the line: "on line 5".
- Never mention how many tries it took.

**QL-FB-1 Never shaming.** Status: To build.
- **Acceptance:** the wording gate checks every bundled sentence and fails on
  the banned words and on sentences over 25 words.

**QL-FB-2 Short when spoken, full when asked.** Status: To build.
- Spoken: one sentence. Feedback list: one line per item. Details: message,
  advice, the idea's one-line summary, and a Go to the Idea button that opens
  that part of the lesson.
- **Acceptance:** tests cover each level and the Go to the Idea route.

**QL-FB-3 Quiet congratulations.** Status: To build.
- "Lesson complete", the next lesson's name, and the family's task-complete
  sound if sounds are on. No exclamation marks and no fanfare.
- **Acceptance:** the wording gate; the sound audit shows only the
  task-complete sound.

### 14.7 Lesson kinds

Markdown is the first **lesson kind**. A lesson kind is everything Learn needs
to teach one sort of writing: how to read it, how to show it, how to describe
its structure, its built-in checks and its common mistakes. Lesson kinds are
part of the app, not of courses, so a course can choose a lesson kind but can
never add one. Section 21 lists the kinds planned for later courses: some
read and check writing as Markdown does (HTML, CSS, data files, patterns),
some work out the result in a simulation (practice GitHub, practice
repository, practice shell), and two run the learner's own program
(JavaScript and Python), under the safety model in section 21.5.

**QL-GRD-8 Lesson kinds are part of the app.** Status: To build.
- **Acceptance:** a course asking for a lesson kind this version does not have
  is refused with "This course needs a kind of lesson this version of QUILL
  Learn does not have yet (name). Check for Updates is in the Help menu."

---

## 15. Robustness: whatever the learner does

We never know what a learner will do or not do. They will paste a whole web
page, delete the task, answer a different lesson, press Check forty times,
close the lid in the middle of a sentence, and ask an AI for the answer. Every
one of those is a normal day. This area is **QL-ROB**.

### 15.1 The checker never crashes and never freezes

**QL-ROB-1 Always an answer.** Status: To build.
- If any check fails inside, that item is marked "could not be checked" with
  "This part could not be checked. Your work is safe. Try Check again. If it
  happens again, use Help > Get Help from Support." The rest of the report is
  still given, and the problem is written once to the log with personal text
  removed.
- **Acceptance:** automatic tests feed large amounts of random text, of every
  kind of character, to every lesson, and an answer always comes back.

**QL-ROB-2 A time limit on every check.** Status: To build.
- Checking happens in the background with a total limit of two seconds and a
  limit for each built-in check. A check that runs out is "could not be
  checked", with a plain reason. The window keeps answering keys throughout.
  A newer Check replaces an older one still running.
- **Acceptance:** deliberately awkward writing (100,000 nested brackets,
  50,000 unclosed asterisks) is answered within the limit; the window keeps
  responding throughout.

**QL-ROB-3 Very long writing.** Status: To build.
- Above about 64 thousand characters, Check still runs and adds: "This is much
  longer than the lesson needs. Extra writing is fine; check that what the
  lesson asks for is there." Above one million characters: "This is too long
  to check here. The task needs only a few lines. Paste it into the
  playground or QUILL to keep it." The writing is always kept in full.
- **Acceptance:** a five-million-character paste is kept, saved and restored;
  Check answers with the sentence at once.

**QL-ROB-4 Any characters.** Status: To build.
- For checking only (never in the learner's writing): different line endings
  count as the same; invisible control characters count as spaces, with a
  note naming the line; tabs follow the specification's rule (a tab moves to
  the next multiple of four columns, CommonMark 2.2); a hidden marker at the
  start of a pasted file is ignored. Emoji, accented letters, right-to-left
  writing and mixed alphabets are ordinary text, and line and column numbers
  match the editor's.
- **Acceptance:** a collection of mixed line endings, tabs and spaces, hidden
  markers, control characters, joined emoji, right-to-left marks, Arabic and
  Hebrew text and combining accents is answered, and each "line 3, column 7"
  lands on the intended character.

**QL-ROB-5 Tabs and spaces mixed.** Status: To build.
- Learn accepts what the specification makes of it, and explains a mix:
  "Line 6 mixes a tab and spaces. Markdown counts a tab as up to four spaces,
  so this item sits deeper than it sounds. QUILL can make Tab type spaces:
  see Decide What Tab Does."
- **Acceptance:** lists indented with tabs, with spaces and with both give the
  specification's structure, and the mixed one gets the advice.

### 15.2 Answers the lesson did not expect

**QL-ROB-6 Empty, nearly empty, or unchanged.** Status: To build.
- Each has its own sentence: "Nothing written yet. The first thing to do: ...";
  "This is the starting text as it was. The first change to make: ...".
- **Acceptance:** the lesson gate checks each state in every lesson.

**QL-ROB-7 The answer to a different lesson.** Status: To build.
- When most items are not done, Learn quietly compares the writing with
  nearby lessons. If another lesson's items are all there, a note says so and
  offers to open that lesson. The writing is never moved.
- **Acceptance:** each model answer, checked in every other lesson of its
  unit, either passes there or produces the note naming its own lesson.

**QL-ROB-8 More than was asked.** Status: To build.
- Extra writing never stops a lesson being done unless the task says "only",
  which is rare and must be said in the task.
- **Acceptance:** every model answer with a paragraph, a heading and a list
  added at the end still passes.

**QL-ROB-9 The starting text deleted, rewritten or moved.** Status: To build.
- In "edit this" lessons, the lesson says which starting words must remain
  and checks for them wherever they are. A learner who rewrote them in their
  own words gets "started" and is told what is missing, not "not yet" for
  everything. Reset Practice brings the starting text back.
- **Acceptance:** samples that reorder, reword and delete starting text give
  the expected states.

**QL-ROB-10 The instructions pasted in.** Status: To build.
- If the writing contains the task's own sentences, those lines are left out
  of word checks and a note says: "Lines 1 to 4 are the lesson's
  instructions. They do no harm; you can delete them."
- **Acceptance:** every model answer with its task pasted at the top still
  passes and carries the note.

**QL-ROB-11 Right, but not what the lesson expected.** Status: To build.
- Checks judge the result (QL-GRD-4). Every lesson also keeps a list of other
  answers reviewers agreed are right, and all must pass.
- A learner who believes their answer is right when the checker disagrees can
  choose **I Think This Is Right**: it saves their writing and the report into
  a file they can send to the course's authors through the family's support
  route. It does not mark the lesson done, but nothing is locked, so they can
  carry on.
- **Acceptance:** the other answers pass; the saved file holds the lesson's
  name and version, the writing and the report, and nothing else.

**QL-ROB-12 Partly right is reported as partly right.** Status: To build.
- The spoken sentence never says "0 of 4" when part of an item is there; it
  says "Started: the list is there; it needs 4 items."
- **Acceptance:** samples for each several-part item.

### 15.3 What learners do, or do not do

**QL-ROB-13 Never pressing Check.** Status: To build.
- Nothing requires Check. Next Step from the practice moves on with a line in
  the Lesson pane: "Not checked. You can come back and check any time." The
  lesson stays "in progress".
- **Acceptance:** moving through a lesson without checking keeps the writing
  and leaves the lesson in progress.

**QL-ROB-14 Pressing Check again and again.** Status: To build.
- Each press restarts the check. The sentence is spoken again only when the
  check finishes, and exactly the same if nothing changed (the learner asked).
  Never "you already checked this". Holding the key down does not pile up
  checks.
- **Acceptance:** fifty presses in two seconds give at most one running check
  and one sentence per finished check.

**QL-ROB-15 Reset, Undo and Redo.** Status: To build.
- Reset Practice asks once: "Put the starting text back? Your current writing
  is kept in Earlier Attempts, and Undo brings it back." Reset is one Undo
  step. Undo and Redo are the editor's own and work across Check, because
  Check never changes the writing.
- **Acceptance:** Reset then Ctrl+Z restores the writing and caret exactly;
  the reset is listed in Earlier Attempts.

**QL-ROB-16 Giving up, skipping ahead, going back.** Status: To build.
- **Acceptance:** tests cover leaving a lesson at every part, skipping a
  lesson, and returning to an earlier one with its writing intact.

**QL-ROB-17 Closing, crashing, power cuts.** Status: To build.
- Section 12 (QL-RES-1, QL-RES-2, QL-RES-8 to QL-RES-10).
- **Acceptance:** as given there.

**QL-ROB-18 Earlier attempts.** Status: To build.
- Up to ten earlier versions of each lesson's writing are kept: on Reset, on
  Use This Answer, on Start Over and once per session. Lesson > Earlier
  Attempts lists them with time and length. Choosing one opens it read-only
  with Restore and Copy.
- **Acceptance:** each of those moments adds an attempt; the eleventh drops
  the oldest; Restore can be undone.

**QL-ROB-19 Copying the model answer.** Status: To build.
- Allowed. Writing that matches the model answer, typed or pasted, passes like
  any other. Learn does not try to detect pasting. The record says "using the
  model answer" only when Use This Answer was chosen, because that is a fact
  Learn knows rather than a guess.
- **Acceptance:** pasting the model answer passes and the lesson is "done".

**QL-ROB-20 Using AI to get answers: a policy without shame.** Status: To build.
- Learn's guide says: "Learn is for you. Use any help you like. You learn most
  by trying first." Learn does not detect, accuse or record outside help. Its
  own tutor hints before it explains, and gives an answer only when asked
  (section 22). A course for a class can turn Learn's tutor off, and so can a
  trainer in Preferences. Learn does not try to stop other programs.
- **Acceptance:** nothing in Learn looks at where pasted text came from or
  how fast it was typed; with the course setting on, the AI items are greyed
  and Why Is This Unavailable (Alt+F1) says "Your course has AI help turned
  off."

### 15.4 Broken or hostile lesson files

**QL-ROB-21 Bad course files are refused, plainly.** Status: To build.
- Every course is checked before use: every field the right kind and size,
  every check one Learn knows with sensible details, every pattern safe and
  quick to use, every link to a part of the lesson present, and sizes within
  limits. Downloaded and add-on courses must also be signed (section 17.5).
- A course that fails is refused, with its reason named once: "The course
  'X' was not opened: lesson 4 asks for a check this version does not know."
  Other courses are not affected.
- **Nothing in a course runs.** No field is treated as a program, a template,
  a file location outside the course, or a web page without the safety
  rules. Lesson text is shown as text.
- **Acceptance:** a collection of damaged and hostile course files (cut short,
  wrong kinds of value, huge text, very deep nesting, file names that try to
  escape the course folder, template tricks, script in text) is refused or
  shown harmlessly, and Learn never crashes.

**QL-ROB-22 Error codes.** Status: To build.
- Every refusal carries a family error code in the QUILL-CORE-LEARN family
  (for example, QUILL-CORE-LEARN-COURSE-INVALID, -COURSE-UNSIGNED,
  -COURSE-TOO-NEW, -CHECK-TIME, -PROGRESS-UNREADABLE), so support can tell
  them apart.
- **Acceptance:** the family's error code audit passes.

**QL-ROB-23 A course newer than the app.** Status: To build.
- **Acceptance:** a course that needs a newer Learn is refused with "This
  course needs QUILL Learn 1.2 or later. Check for Updates is in the Help
  menu.", and the learner's progress in it is kept untouched.

### 15.5 An update changes a lesson the learner is halfway through

**QL-ROB-24 Lessons have versions, and progress moves with them.** Status: To build.
- Every lesson has a permanent name and a version number. Changing what is
  asked raises the version; fixing a typing slip does not.
- When a newer version arrives:
  - **Done stays done.** An update never un-finishes a lesson.
  - **Writing is kept.** The learner's writing is never replaced. A new
    starting text is available through Reset; the old writing stays in the
    editor.
  - **The place is kept.** The learner returns to the same part of the
    lesson, or to the task if that part was removed.
  - **One plain sentence:** "This lesson was updated since you were here.
    Your work is kept. What changed: the task now also asks for a level 3
    heading." Every version change must say what changed.
- A lesson removed from a course keeps its record, listed under "Retired
  lessons" with its writing, read-only.
- **Acceptance:** tests for: a version change with and without a moved part;
  a removed lesson; a renamed course; and an older Learn reading progress
  written by a newer one, which keeps what it does not understand.

### 15.6 Screen-reader situations

**QL-ROB-25 Very long feedback.** Status: To build.
- One spoken sentence (QL-UI-5). A lesson may have at most twelve items.
- **Acceptance:** a test lesson with twelve items not done speaks one sentence.

**QL-ROB-26 Feedback arriving while typing.** Status: To build.
- A check the learner did not ask for (Check As I Pause) is never spoken. A
  check they did ask for is spoken when it finishes, and marked "checked
  before your last change" if they have typed since.
- **Acceptance:** tests for both orders of events.

**QL-ROB-27 Focus is never taken.** Status: To build.
- Section 7.2 and QL-A11Y-5. Background events speak and show in the status
  bar; they never open a dialog, except when two versions of work disagree
  and the learner must choose which to keep.
- **Acceptance:** focus tests over every background event.

**QL-ROB-28 The screen reader restarts.** Status: To build.
- Learn uses the family's screen-reader watchdog, so speech returns after a
  screen reader restarts, and F9 repeats the last feedback.
- **Acceptance:** restarting the screen reader mid-lesson, then F9, repeats
  the last feedback.

### 15.7 Learners' own programs, in the later tracks

Everything above applies to JavaScript and Python lessons too. These add the
cases only a running program can cause. The limits and the rules behind them
are in section 21.5; these requirements say what the learner meets.

**QL-ROB-29 A program that never ends.** Status: To build.
- Stopped at the time limit, with "Your program ran for 5 seconds without
  finishing, so it was stopped. Look for a loop that never ends." Focus stays
  where it was.
- **Acceptance:** an endless loop, an endless loop that prints, and an endless
  loop that waits for input each stop within the limit plus half a second.

**QL-ROB-30 Huge output.** Status: To build.
- Output is cut at 64 thousand characters, said once, and the Output area
  stays responsive; nothing huge is ever spoken.
- **Acceptance:** a program printing a hundred million characters is cut, the
  window stays responsive, and Learn speaks one sentence.

**QL-ROB-31 Errors are teaching moments.** Status: To build.
- An error is shown as words first ("Your program stopped on line 4: it used
  the name 'totl', which it does not know."), then the language's own message
  for those who want it, with Go to Line.
- **Acceptance:** each common error kind in each language has a plain
  sentence, tested against the real runtime's output.

**QL-ROB-32 Asking for input, files or the internet.** Status: To build.
- A program that asks for more input than the lesson gives, opens a file
  outside its practice folder, or tries to reach the internet ends with the
  matching sentence in section 21.5, never a freeze or a crash.
- **Acceptance:** a collection of such programs passes in both languages.

**QL-ROB-33 Starting many programs.** Status: To build.
- A program that tries to start copies of itself, or any other program, is
  stopped and told "This exercise does not allow starting other programs."
- **Acceptance:** the test leaves no process running and the computer stays
  responsive.

**QL-ROB-34 Closing in the middle of a run.** Status: To build.
- Closing Learn, a crash or a power cut during a run leaves nothing running
  and nothing behind but the learner's saved work; the practice folder is
  cleaned up on the next launch if it was not before.
- **Acceptance:** forced-stop tests during a run.

---

## 16. Accuracy and expert review

Learners trust what a teacher says. If Learn says something works, it must
work, on GitHub and anywhere else that follows the specifications. This area
is **QL-ACC**.

### 16.1 The sources every lesson rests on

| Source | Version and address | What it is used for |
|---|---|---|
| CommonMark specification | 0.31.2, 28 January 2024, spec.commonmark.org/0.31.2 | The exact rules for core Markdown, with numbered examples. The final word on what core Markdown does. |
| GitHub Flavored Markdown specification | 0.29-gfm, 6 April 2019, github.github.com/gfm | The rules for tables (section 4.10), task lists (5.3), strikethrough (6.5), extended web addresses as links (6.9) and the web tags GitHub removes (6.11). Built on CommonMark 0.29. |
| GitHub Docs, "Basic writing and formatting syntax" | docs.github.com, current | What GitHub shows in issues, comments and READMEs, including footnotes and alerts, which are GitHub features and not part of either specification. |
| The Markdown Guide | markdownguide.org, current | Clear, well-organised explanations and a good sense of where different programs disagree. |
| John Gruber's original Markdown syntax page | daringfireball.net/projects/markdown/syntax | History: where Markdown came from and its purpose (writing that reads naturally as plain text). Not used for rules where CommonMark is more exact. |
| W3C Web Accessibility Initiative tutorials | w3.org/WAI/tutorials (page structure, images, tables) | How headings, picture descriptions and tables should work for people using assistive technology. |
| WCAG 2.2 | w3.org/TR/WCAG22 | The success criteria behind the accessibility advice (for example 1.1.1 for picture descriptions, 1.3.1 for structure, 2.4.4 and 2.4.6 for link words and headings). |

Specification section and example numbers used in this document were checked
on 2026-12-29: in CommonMark 0.31.2, tabs are section 2.2 (examples 1 to 11);
backslash escapes 2.4 (12 to 24); entity references 2.5 (25 to 41); thematic
breaks 4.1 (43 to 61); ATX headings 4.2 (62 to 79); setext headings 4.3 (80
to 106); indented code blocks 4.4 (107 to 118); fenced code blocks 4.5 (119 to
147); HTML blocks 4.6 (148 to 190); link reference definitions 4.7 (192 to
218); paragraphs 4.8 (219 to 226); blank lines 4.9 (227); block quotes 5.1
(228 to 252); list items 5.2 (253 to 300); lists 5.3 (301 to 326); code spans
6.1 (327 to 349); emphasis and strong emphasis 6.2 (350 to 481); links 6.3
(482 to 571); images 6.4 (572 to 593); autolinks 6.5 (594 to 612); raw HTML
6.6 (613 to 632); hard line breaks 6.7 (633 to 647); soft line breaks 6.8 (648
and 649). In GFM 0.29-gfm, tables begin at example 198, task list items at
279, strikethrough at 491 and extended autolinks at 622.

### 16.2 Where programs differ, and what Learn teaches

Learners will meet Markdown in many programs. Learn teaches the CommonMark
core as "works almost everywhere", GitHub's additions as "works on GitHub and
many other places", and says so in each lesson. The points where programs
most often differ:

| Feature | Status | What Learn says |
|---|---|---|
| Tables | GitHub extension (GFM 4.10), not CommonMark | "Tables work on GitHub, in QUILL and in many other programs, but not everywhere." |
| Task lists | GitHub extension (GFM 5.3) | Same. |
| Strikethrough | GitHub extension (GFM 6.5) | Same; one or two tildes on each side on GitHub. |
| Web addresses that become links by themselves | GitHub extension (GFM 6.9) | "On GitHub a web address becomes a link by itself. Elsewhere, put it inside angle brackets, or make it a proper link with words." |
| Footnotes | GitHub feature, documented in GitHub Docs, in neither specification | "Footnotes work on GitHub and in some other programs." |
| Alerts (note, tip, important, warning, caution) | GitHub feature, documented in GitHub Docs | Taught in Unit 11 as GitHub-only. |
| Line breaks inside a paragraph | Core (CommonMark 6.7, 6.8), but some programs treat every new line as a break | "In most places, one new line joins the lines into one paragraph. Use a backslash at the end of a line for a line break." |
| Web tags written into Markdown | Core allows them (CommonMark 4.6, 6.6); GitHub removes some (GFM 6.11); many programs remove them all | Taught late, with the warning. |

### 16.3 Requirements

**QL-ACC-1 Every lesson names its sources.** Status: To build.
- Each lesson lists the specification sections and examples behind every rule
  it teaches and every check it uses, and the accessibility guidance behind
  its "why this matters" note. These appear in the lesson's About (F1 on the
  lesson), not in the flow of the lesson.
- **Acceptance:** the lesson checker refuses a lesson with a check or rule
  that has no source.

**QL-ACC-2 Two reviews before a lesson ships.** Status: To build.
- Every lesson is reviewed by a person who knows the specifications (for
  correctness and for where programs differ) and by a screen-reader user (for
  whether it can be followed by ear and in braille). Braille forms of symbols
  are checked by a braille reader. Each review is recorded in the lesson's
  file with the reviewer's name and the date.
- **Acceptance:** the lesson checker refuses a bundled lesson without both
  reviews recorded.

**QL-ACC-3 Lessons are tested against the real reader.** Status: To build.
- The accuracy gate runs every example, model answer, other accepted answer
  and sample mistake in every lesson through Learn's reader, and also checks
  each lesson's stated claims about them, written in the lesson file as short
  statements ("this example makes a level 2 heading", "this example does not
  make a list"). If the reader and the lesson disagree, the build fails.
- As a second opinion, the same examples are compared with GitHub's own
  reader in the build checks, and any difference is listed for the reviewer.
- **Acceptance:** a deliberately wrong claim in a test lesson fails the
  build; the second-opinion list is reviewed for every release.

**QL-ACC-4 When the specifications change.** Status: To build.
- When CommonMark or GitHub Flavored Markdown publishes a new version, or
  GitHub changes what it shows, someone named in the course file reads the
  changes, updates Learn's reader if needed, runs the accuracy gate, and
  updates and re-reviews any lesson affected, raising its version so learners
  are told what changed (QL-ROB-24). The course's About lists the
  specification versions it follows.
- **Acceptance:** the course file names the versions; a check in the build
  warns when a newer specification version is announced on the specification
  site (checked by a person at each release, since the build has no network).

**QL-ACC-5 Folklore is called out.** Status: To build.
- Where common advice differs from the specification (for example, "two
  spaces at the end of a line make a line break", which is true but invisible
  and easy to lose), the lesson says what the rule is, what works best for a
  screen-reader user, and why.
- **Acceptance:** the specification reviewer signs off each such note.

---

## 17. How lessons are made

### 17.1 Courses, units, lessons and parts

A **course** (for example, Markdown) holds **units** (for example, Tables),
which hold **lessons**, which hold the **parts** listed in section 6.3. Each
course file records:

- its name, a short description, its language, its version, the Learn
  version it needs, its licence and its authors and credits;
- the specification versions it follows (section 16);
- whether Learn's AI tutor may be used with it;
- its units, in order, each with a title and a one-line summary.

Each lesson records:

- a permanent name, a version, a title, roughly how many minutes it takes
  (honestly), its goal, and the lessons it builds on;
- the idea, the example and the "why this matters" note, each as text;
- the task, as a short numbered list;
- the starting text, and how long an answer it expects;
- for each task item, the fields in section 14.3;
- the common mistakes to look for, each with sample writing that shows it;
- the model answer, with notes on why, and the list of other accepted answers;
- the claims the accuracy gate tests (section 16.3);
- the "listen to the result" notes: what the learner should hear in the
  Structure tab and in the browser;
- the stretch challenge, if any;
- practice items for Review;
- which editor commands the learner should type by hand in this lesson;
- the sources behind each rule and check, and the review record;
- for a new version, what changed.

### 17.2 Writing lessons, and what the app reads

Authors write a course as a folder of Markdown files, one per lesson, because
Markdown is what the course teaches and QUILL is where authors already work.
Each file starts with a short block of labelled settings (title, goal, task
items and so on), followed by the lesson's parts under headings named after
them. A build tool in the family's toolbox turns the folder into one tidy
course file, the only thing the app reads. The build tool refuses anything
that does not fit, and the build checks fail if the course file and its
source have drifted apart.

The course file is stored exactly, byte for byte, because a signature covers
it (section 17.5), as the family already does for Quill Inkwell's community
libraries.

**QL-CNT-1 One format, checked twice.** Status: To build.
- The course format is described once, in the family's schema folder, and
  the build tool and the app both check every course against it.
- **Acceptance:** the build tool refuses a course that does not fit; the
  drift check runs in the build checks; the app reads only built course files.

### 17.3 The lesson checker

The family already has a checker for add-ons. Learn has one for lessons, run
by authors and by the build checks. It checks what the format alone cannot:

- parts in the right order, a "why this matters" note in every lesson, and at
  most twelve task items;
- every item has its sentences, advice, a link to the idea, three hints and a
  source;
- the third hint does not give away the answer;
- "how it was typed" checks appear only in lessons about that way of typing;
- wording rules (section 14.6), and every technical word in the glossary;
- keys are never written in lesson text (they are shown from the learner's
  settings), except inside "type this" examples;
- the lesson practises what it teaches: every picture in its own text has a
  description, every link has meaningful words, headings do not skip levels;
- both reviews recorded (QL-ACC-2);
- a version change says what changed.

### 17.4 Other languages

A translated course is a separate course file with the same lesson names, so
a learner who switches language keeps their progress. Words a task asks for
are translated with it, and comparisons follow the language's own rules for
capitals. Learn's own menus and messages use the family's translation
support. 1.0.0 ships in English; the format is ready for more.

### 17.5 Downloaded courses and add-on courses

- **Downloaded courses** are listed on the family website and each is signed
  with the family's update key, in the same way Quill Inkwell's community
  libraries are signed and checked today. An unsigned or wrongly signed course
  is refused. Downloading happens only when the learner chooses Courses > Get
  More Courses, with their agreement the first time. The download is listed in
  the family's network audit. Safe Mode does not download.
- **Add-on courses** come from Quillins (the family's add-ons), through a new
  "courses" entry in the add-on description. The course is content only, uses
  only built-in checks, is checked like any course, and is left out in Safe
  Mode, which turns add-ons off. An add-on cannot add a lesson kind.

**QL-CNT-2 Signed downloads.** Status: To build.
- **Acceptance:** a changed byte, a missing signature and a signature from an
  unknown key are each refused with a plain sentence; the network audit lists
  the course list and course downloads.

**QL-CNT-3 Add-on courses.** Status: To build.
- **Acceptance:** the family's add-on checker accepts a Quillin with a course
  only if the course passes the lesson checker; Safe Mode hides it and keeps
  the learner's work in it.

**QL-CNT-4 Every course states its licence and credits.** Status: To build.
- **Acceptance:** the lesson checker refuses a course without a licence;
  credits appear in the course's About and in the app's third-party notices.

### 17.6 Contributing

Contributions come as changes to a course's source folder, checked by the
lesson checker and the gates. Contributors agree that their writing is
licensed under the course's licence. A Course Authoring Guide, written for
authors (and kept out of the user guide), explains the format, the built-in
checks, mistakes, accuracy claims, reviews and testing.

---

## 18. Learning from others: teaching ideas, accessibility gaps and licences

Many good projects teach these skills. Learn should take their best teaching
ideas, avoid their accessibility failures, and reuse their words only where
their licences allow. This section names them, which is fine here because it
is research. The licence findings were checked on 2026-12-29 against each
project's own licence file or terms, cited in Appendix C. They are a reading
of public terms, not legal advice; anything Learn adapts is listed for Jeff to
approve (Q-13).

### 18.1 QUILL's own licence, and what it means for course content

QUILL's code is under the MIT licence (Jeff Bishop, 2026). Course content is
writing, not code, and can carry its own licence, stated in the course file
and in the third-party notices. That matters because:

- Content under **CC BY** (attribution) can be adapted into any course, with
  credit.
- Content under **CC BY-SA** (attribution, share-alike) can be adapted, but
  the course that contains it must itself be CC BY-SA. That is compatible with
  Learn being free.
- Content that is **non-commercial only** (CC BY-NC, BY-NC-SA, or terms that
  forbid commercial use) does not fit, even though Learn is free: QUILL is
  MIT-licensed, so anyone may lawfully pass the whole app on, including
  commercially, and a non-commercial piece inside it would make that unlawful
  for that piece. Learn studies such material and does not copy it.
- Content that is **copyrighted with no open licence** can only be studied for
  ideas, or used with written permission.

**Recommendation:** Learn's own original lessons are licensed **CC BY 4.0**,
so trainers and teachers can reuse and adapt them freely. A course that adapts
CC BY-SA material (for example, from the Markdown Guide or MDN) is licensed
**CC BY-SA 4.0**. Open question Q-13.

### 18.2 What others do well, and where screen-reader and braille users struggle

| Project | What it does well for teaching | Where screen-reader and braille users often struggle | Learn's opportunity |
|---|---|---|---|
| freeCodeCamp | Thousands of tiny steps, each with an instant check; real projects; entirely free; a huge community. | A browser code editor and a visual preview side by side; results shown as check marks and colours; the editor's screen-reader mode has to be found and turned on; long pages to navigate between instructions, editor and results. | Tiny checked steps, but in an editor screen readers already trust, with results as words and the preview as structure. |
| The Odin Project | Project-based, teaches people to read documentation and work on their own computer. | Assumes a sighted workflow for much of its setup and tooling; few notes for screen-reader users. | Projects, but every step written to be followed by ear. |
| MDN Web Docs and MDN's Learn area | Accurate, thorough, well-maintained reference and beginner guides, with live examples. | Interactive examples are visual editors; long pages; examples rely on seeing the result. | Accurate references, plus a described result. |
| The Markdown Guide | Clear, friendly explanations; tables of what works in which program; good "best practices" sections. | It is reading, not practice; examples are shown, not checked. | The same clarity, with practice and checking. |
| CommonMark's own tutorial | A ten-minute interactive tutorial and a one-page reference card. | Live typing area with a visual preview beside it; no description of the result. | The same quick start, fully described. |
| Exercism | Practice exercises with automatic tests, and human mentors who give feedback. | Mostly through a web editor or command-line tools; feedback screens are visual. | Kind, specific feedback like a mentor's, without needing a mentor. |
| Khan Academy | Short steps, lots of encouragement, mastery before moving on. | Visual programming environment; drawing-based examples. | Encouragement and mastery without anything visual. |
| Codecademy's free documentation | Short, consistent reference entries. | The lessons themselves are a visual split-screen editor. | Short reference entries in the glossary. |
| W3C WAI tutorials | The definitive guidance on headings, picture descriptions and tables. | (They are written for accessibility, and read well.) | Learn's "why this matters" notes point to them. |
| Python's official tutorial | Clear, carefully reviewed, free; the reference for Python teaching. | Fine to read; practice is left to the reader's own tools. | A future Python track can follow its order. |
| Eloquent JavaScript, Automate the Boring Stuff | Popular, readable books that teach by doing real tasks. | Exercises assume a visual browser console or editor. | Real tasks, done in Learn. |
| The Carpentries (Software, Data and Library Carpentry) | Research-based teaching: short episodes, frequent checks of understanding, "live coding" with mistakes made on purpose, and a code of conduct. | Workshops depend on live visual demonstration; materials are good to read. | Their teaching practices (small steps, deliberate mistakes, checks of understanding) suit Learn exactly. |
| Quorum, and the accessible adaptation of Code.org's Computer Science Principles course | A programming language and course designed from evidence, starting from blind and visually impaired students; avoids hard-to-hear symbols. | Built for accessibility. | Its evidence on what is hard to hear (symbols, punctuation) guides how Learn explains symbols. |
| American Printing House for the Blind and Perkins School for the Blind resources | Long experience teaching blind students technology, including coding resources and teacher guidance. | Built for blind learners. | Their teacher guidance shapes Learn's notes for trainers and teachers. |

### 18.3 Licences

| Project | Licence of the teaching content | Licence of code or examples | May Learn reuse the content? | Conditions | Fits a free, MIT-licensed QUILL? |
|---|---|---|---|---|---|
| freeCodeCamp | Curriculum: "copyright © freeCodeCamp.org", no open licence stated (README licence section) | BSD 3-Clause for the software | No. Study only, or ask permission. | - | Only with permission |
| The Odin Project | Creative Commons, non-commercial without prior authorisation (their FAQ) | MIT for the website code | No. Study only. | Non-commercial | No |
| MDN Web Docs (including Learn) | CC BY-SA 2.5 or any later version | Code samples added since 20 August 2010: public domain (CC0); older: MIT | Yes, with credit, in a CC BY-SA course | Credit "Mozilla Contributors", the page title and link, and what was changed; share-alike | Yes |
| The Markdown Guide | CC BY-SA 4.0 | MIT for the site's code | Yes, with credit, in a CC BY-SA course | Credit, link, changes noted; share-alike | Yes |
| CommonMark specification | CC BY-SA 4.0 | Reference code under open licences | Yes: specification examples may be quoted and adapted with credit | Credit, share-alike | Yes |
| CommonMark tutorial (commonmark.org/help) | Described as open source; no licence found on the page or repository read | - | Study only until a licence is confirmed | - | Unknown |
| GitHub Flavored Markdown specification | Based on the CommonMark specification (CC BY-SA 4.0); confirm the notice on the page before quoting | - | Yes, likely, with credit | Credit, share-alike | Yes |
| GitHub Docs | CC BY 4.0 (the docs repository's licence file) | MIT for the site's code | Yes, with credit | Credit, link, changes noted | Yes |
| John Gruber's Markdown syntax page | Copyright The Daring Fireball Company; no open licence for the page | The original Markdown program is under a BSD-style licence | No. Study and link only. | - | Link only |
| Exercism | Exercises mainly MIT (the shared problem specifications are MIT); user contributions CC BY-NC-SA | MIT | Exercise ideas and test data, yes, with the copyright notice; not user contributions | Keep the MIT notice | Yes |
| Khan Academy | Its own content under CC BY-NC-SA, with terms forbidding commercial use and use for AI training | - | No. Study only. | Non-commercial | No |
| Codecademy Docs | No licence found; contributions were under a contributor agreement | - | No. Study only. | - | Unknown |
| W3C WAI tutorials | W3C Document License (copy whole documents with notice, no changes), except material marked CC BY 4.0 | W3C Software License for marked code | Quote short parts with notice and link; do not adapt the wording | Notice, link, status | Yes, for links and short quotes |
| Python documentation and tutorial | PSF License Version 2 | Examples also Zero-Clause BSD | Yes, with the PSF notice | Keep the notice | Yes |
| Eloquent JavaScript | CC attribution-non-commercial | Code also MIT | Text no; code examples yes under MIT | Non-commercial (text) | Code only |
| Automate the Boring Stuff with Python | CC BY-NC-SA 3.0 | - | No. Study only. | Non-commercial | No |
| The Carpentries | CC BY 4.0 for lessons | MIT for software | Yes, with credit | Credit the Carpentries and the copyright holder, link, note changes | Yes |
| Quorum, Code.org adaptations, APH, Perkins | Not confirmed for this review; Code.org's course material is commonly released non-commercial | - | Study only, unless a licence or permission is confirmed | - | Unknown |

### 18.4 The plan

**Adapt, with credit.**
- The Markdown Guide: its clear explanations of where programs disagree, and
  its best-practice notes, adapted into Learn's own words in the Markdown
  course (which would then be CC BY-SA 4.0).
- GitHub Docs: the GitHub-specific features (alerts, footnotes, mentions,
  task lists on GitHub), adapted into Unit 11 and the GitHub as a
  non-developer course.
- The CommonMark specification: its numbered examples, used as tricky-case
  practice items and accuracy-gate cases, credited.
- MDN: for the later HTML, accessible HTML and CSS tracks.
- The Carpentries: their teaching practices (small steps, checks of
  understanding, deliberate mistakes, a code of conduct for any community
  around the courses), credited in the Course Authoring Guide.
- Python's tutorial and Exercism's MIT exercise data: for the later Python
  and JavaScript tracks.

**How credit is given.** Each adapted lesson's About (F1 on the lesson) names
the source, its title, its link, its licence and what was changed, in the
form each licence asks for (for example: "Adapted from 'Basic Syntax' in the
Markdown Guide by Matt Cone, licensed CC BY-SA 4.0. Rewritten for listening
and shortened."). The course's About lists every source. The app's
third-party notices file lists every source and licence, and the build
checks fail if a course credits a source that the notices file does not list.

**Learn from only.** freeCodeCamp, The Odin Project, Khan Academy, Codecademy,
the CommonMark tutorial, Gruber's syntax page, Eloquent JavaScript's text,
Automate the Boring Stuff, and the accessibility-focused projects whose
licences were not confirmed. Their ideas shape Learn; their words do not
appear in it.

**Link to, never copy.** The W3C WAI tutorials and WCAG: Learn links to them
from every "why this matters" note and quotes only short passages with the
required notice.

**Avoid.** Anything non-commercial or unlicensed, in any bundled course or
downloadable course on the family site. An add-on course from someone else
must state its own licence; Learn shows it in the course's About.

**QL-LIC-1 Reuse follows the licence table.** Status: To build.
- **Acceptance:** every adapted lesson names its source and licence; the
  build checks compare course credits with the third-party notices; Jeff has
  approved each adapted source (Q-13).

**QL-LIC-2 Accessibility gaps are design inputs.** Status: To build.
- The "where users struggle" column is turned into test-sheet rows: for each
  gap named, a row confirms Learn does not have it.
- **Acceptance:** the test sheet includes those rows and they pass.

---

## 19. The Markdown course, in full

### 19.1 Who it is for and how it is shaped

The course is for anyone who writes: email, notes, documents, social posts,
podcast show notes, GitHub issues. It assumes no technical background.
Markdown is introduced as "a simple way to format your writing by typing a
few symbols, so it stays easy to read as plain text and becomes a tidy page
when shown". Every technical word (paragraph, heading, link, table,
specification) is explained the first time it appears.

Thirteen units, 64 lessons, about twelve hours in all at an unhurried pace.
**Unit 1 is the prototype**, a complete first pass through everything in short
lessons, written out in full in section 20.5. Units 2 to 13 go deeper, one
topic at a time, and end with real projects.

Each lesson below gives: its goal; the idea in brief; the task; what the
checker looks for; the common mistakes and their advice; what the learner
listens for in the preview; and its main sources. "CM" means the CommonMark
specification 0.31.2 and "GFM" the GitHub Flavored Markdown specification
0.29-gfm, by section.

**QL-CUR-1 The course is complete and in this order.** Status: To build.
- **Acceptance:** every lesson listed here exists, passes the lesson checker,
  the lesson gate and the accuracy gate, and has both reviews recorded.

### 19.2 Unit 1: First steps (the prototype)

Ten lessons, written in full in section 20.5: 1.0 Start here, the window in a
minute; 1.1 Paragraphs and line breaks; 1.2 Headings; 1.3 Bold and italic; 1.4
Lists; 1.5 Links; 1.6 Pictures and their descriptions; 1.7 Showing text exactly
as typed; 1.8 A first table; 1.9 Project: a one-page event notice.

### 19.3 Unit 2: Writing that reads well as plain text

**2.1 How Markdown sounds.**
- Goal: set up your screen reader to read Markdown comfortably.
- Idea: Markdown's symbols and their names; punctuation levels; reading by
  character; computer braille versus contracted braille in an editor.
- Task: in a short note, find and fix three symbols by reading them
  character by character (a heading with the wrong number of number signs, a
  stray asterisk, a missing hyphen).
- Checker: the three fixes, by structure.
- Mistakes: fixing the wrong symbol ("The stray asterisk is on line 4, after
  the word 'milk'.").
- Listen for: the Typed and Result tab naming every symbol.
- Sources: CM 2.4; family symbol names.

**2.2 Paragraphs, again, and why a new line is not enough.**
- Goal: know exactly when lines join into one paragraph.
- Idea: one new line joins lines into one paragraph (a soft break); an empty
  line starts a new one.
- Task: turn a run-on note of eight lines into four paragraphs.
- Checker: four paragraphs, each with the right first words.
- Mistakes: lines that look separate but join ("Lines 3 and 4 are one
  paragraph. Put an empty line between them.").
- Listen for: "Paragraph" four times in the Structure tab.
- Sources: CM 4.8, 4.9, 6.8.

**2.3 Line breaks you can hear.**
- Goal: break a line inside a paragraph, for an address or a poem.
- Idea: a backslash at the end of a line makes a line break; two spaces also
  do, but you cannot hear them. Learn recommends the backslash.
- Task: write a postal address of four lines as one paragraph with three line
  breaks.
- Checker: one paragraph, three hard line breaks.
- Mistakes: empty lines instead of breaks ("These are four paragraphs. For an
  address, end each line except the last with a backslash.").
- Listen for: the Page tab reading the address line by line.
- Sources: CM 6.7, examples 633 and 634.

**2.4 Spaces Markdown ignores, and spaces it does not.**
- Goal: know which spaces matter.
- Idea: extra spaces between words do not show; spaces at the start of a line
  can matter (four or more make text shown exactly as typed).
- Task: tidy a note where some lines start with spaces by accident.
- Checker: no accidental indented block; text unchanged.
- Mistakes: an indented line becoming exact text ("Line 5 starts with four
  spaces, so it is shown exactly as typed. Remove the spaces.").
- Listen for: no "text shown exactly as typed" in the structure.
- Sources: CM 2.2, 4.4.

### 19.4 Unit 3: Headings and the shape of a document

**3.1 Heading levels as an outline.**
- Goal: plan a document's headings as an outline.
- Idea: level 1 is the title; level 2 for main sections; level 3 inside them.
  Screen-reader users move by heading and by level.
- Task: give a recipe a title, Ingredients and Method sections, and two
  sub-sections under Method.
- Checker: the outline, by level and words.
- Mistakes: two level 1 headings ("A page usually has one level 1 heading,
  its title. Make 'Ingredients' level 2.").
- Listen for: Read Outline.
- Sources: CM 4.2; WAI page structure tutorial; WCAG 1.3.1, 2.4.6.

**3.2 Don't skip levels.**
- Goal: fix headings that jump levels.
- Task: repair a meeting note that jumps from level 1 to level 4.
- Checker: no skipped levels; headings' words kept.
- Mistakes: renumbering everything to level 2 ("The sub-points should be one
  level below their section, level 3.").
- Listen for: Read Outline with a steady rise and fall.
- Sources: WAI page structure tutorial.

**3.3 Underlined headings.**
- Goal: recognise headings written with a line of equals signs or hyphens.
- Idea: another way, common in older documents; Learn's own lessons use number
  signs.
- Task: turn two underlined headings into number-sign headings.
- Checker: same levels and words; written with number signs ("how it was
  typed" check, allowed because the goal names it).
- Mistakes: leaving the underline line in place ("Delete the line of equals
  signs under the heading too.").
- Listen for: unchanged structure.
- Sources: CM 4.3.

**3.4 Moving around by heading in QUILL.**
- Goal: use QUILL's heading keys to move and rearrange.
- Task: move the Method section above Ingredients using the Heading
  Organizer or by cutting and pasting.
- Checker: section order and contents kept.
- Mistakes: moving the heading without its paragraphs ("The Method heading
  moved, but its steps stayed below. Move the whole section.").
- Listen for: Read Outline.
- Sources: QUILL's own commands.

### 19.5 Unit 4: Emphasis

**4.1 Italic for titles and gentle emphasis.**
- Task: italicise two book titles in a reading list.
- Checker: the two titles in italic, nothing else.
- Mistakes: spaces inside the asterisks; underscores mid-word.
- Listen for: the Structure tab's "italic" notes. Note: many screen readers do
  not announce italic by default, so emphasis should never be the only way
  meaning is carried.
- Sources: CM 6.2.

**4.2 Bold for warnings, sparingly.**
- Task: make one important warning bold in a set of instructions.
- Checker: exactly the warning in bold.
- Mistakes: making whole paragraphs bold ("Bold works best on a few words.
  Here, only 'Do not unplug' needs it.").
- Sources: CM 6.2.

**4.3 Strikethrough, on GitHub and elsewhere.**
- Task: strike out a cancelled item in a to-do list.
- Checker: the item struck through.
- Mistakes: one tilde in programs that need two ("Use two tildes on each side
  so it works everywhere strikethrough is supported.").
- Note: strikethrough is a GitHub extension; many screen readers do not
  announce it, so also write "(cancelled)".
- Sources: GFM 6.5.

**4.4 When emphasis does not work, and why.**
- Task: fix five emphasis attempts that do not render.
- Checker: all five render as intended.
- Mistakes: each of the emphasis mistakes in section 14.5.
- Sources: CM 6.2 (left- and right-flanking rules, explained in everyday words
  as "the symbol must touch the word").

### 19.6 Unit 5: Lists

**5.1 Bulleted lists for things in no order.**
- Task: a packing list of six items.
- Checker: one bulleted list of six items.
- Mistakes: no space after the hyphen; a missing empty line before the list
  after a paragraph.
- Listen for: "List, 6 items".
- Sources: CM 5.2, 5.3.

**5.2 Numbered lists for steps.**
- Task: five steps to reset a router.
- Checker: one numbered list, five items, in order.
- Mistakes: the "1986." trap; numbering that restarts.
- Note: the numbers you type need not be in order; the first one sets the
  start. Learn teaches typing them in order anyway, because the plain text
  should read well too.
- Sources: CM 5.2, 5.3, examples 304 and 305.

**5.3 Lists inside lists.**
- Task: a shopping list grouped by shop, with items under each.
- Checker: the nesting, by items' words.
- Mistakes: indenting too little; mixing tabs and spaces.
- Listen for: the Structure tab's nested lists.
- Sources: CM 5.2.

**5.4 More than one paragraph in a list item.**
- Task: add a second paragraph of detail under step 3.
- Checker: step 3 contains two paragraphs; the list is still one list.
- Mistakes: the second paragraph not indented, which ends the list.
- Sources: CM 5.2, 5.3 (loose and tight lists, in everyday words).

**5.5 Task lists.**
- Task: a checklist for moving house, two items checked.
- Checker: a task list with the right items checked.
- Mistakes: brackets without a space inside for an unchecked item.
- Note: a GitHub extension; GitHub lets you check items with a click, and QUILL
  has a key for it.
- Sources: GFM 5.3.

### 19.7 Unit 6: Links

**6.1 Links with words that make sense on their own.**
- Task: rewrite three "click here" links in a newsletter.
- Checker: each link's words describe where it goes; addresses unchanged.
- Mistakes: generic words.
- Listen for: Links in This Page, the way a screen-reader user often meets
  links.
- Sources: CM 6.3; WCAG 2.4.4.

**6.2 Link titles, and why not to rely on them.**
- Idea: the optional title in quotation marks is often not read by screen
  readers or shown on touch screens.
- Task: move information from a title into the link's words.
- Sources: CM 6.3.

**6.3 Reference links for tidy writing.**
- Task: turn four long inline links in an email into reference links.
- Checker: the same four links, now written as references.
- Mistakes: a reference label that does not match ("The link 'agenda' has no
  matching line with [agenda]: and an address.").
- Sources: CM 4.7, 6.3.

**6.4 Web addresses that become links.**
- Task: make two bare addresses into links that work everywhere.
- Checker: both are links.
- Note: GitHub links bare addresses by itself; CommonMark needs angle
  brackets.
- Sources: CM 6.5; GFM 6.9.

**6.5 Links to a part of the same page.**
- Task: a short table of contents linking to three headings.
- Checker: three links to the right headings.
- Mistakes: the address does not match the heading ("Headings become
  addresses in lower case with hyphens for spaces: #getting-there.").
- Note: how headings become addresses differs between programs; Learn
  teaches GitHub's way and says so.
- Sources: GitHub Docs, section links.

### 19.8 Unit 7: Pictures and their descriptions

**7.1 Writing a good description.**
- Task: describe four pictures for a holiday post.
- Checker: each has a description that is not a file name, does not start
  "image of", and is not empty.
- Listen for: the Structure tab and the Page tab.
- Sources: CM 6.4; WAI images tutorial; WCAG 1.1.1.

**7.2 Decorative pictures.**
- Idea: a picture that adds nothing gets an empty description, so screen
  readers skip it; the course explains when that is right.
- Task: decide, for three pictures, which are decorative.
- Checker: the decorative one has an empty description; the others do not.
- Sources: WAI images tutorial (decision tree).

**7.3 Pictures that are links.**
- Task: a logo that links to a website.
- Checker: the description says where the link goes.
- Sources: CM 6.4, 6.3; WAI images tutorial (functional images).

**7.4 Pictures that need more than a sentence.**
- Task: a chart in a report, with a short description and a full description
  in the paragraph after it.
- Checker: the short description, and a paragraph after it that starts with
  the agreed words.
- Sources: WAI images tutorial (complex images).

### 19.9 Unit 8: Quotes, dividing lines and text shown exactly as typed

**8.1 Quoting someone.** Block quotes, and quotes inside quotes, for replying
to email. Checker: the quote and the reply. Sources: CM 5.1.

**8.2 Dividing lines.** A line across the page, and the trap of three hyphens
under words. Checker: one dividing line, no accidental heading. Sources: CM
4.1, 4.3.

**8.3 Short bits of exact text.** Showing a file name or a key press exactly
as typed, inside a sentence, with backticks. Checker: the exact text spans.
Sources: CM 6.1.

**8.4 Blocks of exact text.** A block shown exactly as typed, such as an error
message to send to support, with an optional language label. Checker: the
block's lines, closed properly. Mistakes: the block never closed. Sources: CM
4.5.

### 19.10 Unit 9: When symbols should stay symbols

**9.1 The backslash.** Keeping an asterisk, number sign or hyphen as itself.
Sources: CM 2.4.

**9.2 Lines that start lists or headings by accident.** Hashtags at the start
of a line, years with a full stop, a plus sign. Sources: CM 4.2, 5.2, 2.4.

**9.3 Special characters.** The ampersand and angle brackets, and character
names like the copyright sign. Sources: CM 2.5.

### 19.11 Unit 10: Tables

Tables have their own unit because they are where structure matters most to a
screen-reader user, and where a small slip changes everything.

**10.1 When a table is the right choice.**
- Goal: choose between a table and a list.
- Idea: a table is for information with rows and columns that are compared
  (train times, prices). A list is for one kind of thing. Never use a table
  just to lay things out side by side.
- Task: of three sets of information, put the one that is really a table into
  a table and the others into lists.
- Checker: one table and two lists, with the right contents.
- Listen for: the screen reader's table announcements in the Page tab.
- Sources: WAI tables tutorial.

**10.2 Building a table.**
- Goal: write a table with a header row from scratch.
- Idea: pipes between cells, a header row, a line of hyphens under it; the
  pipes at the start and end of a line are optional but help when reading by
  ear.
- Task: a bus timetable with three columns (Stop, Morning, Evening) and four
  rows.
- Checker: three columns, four rows, the header words, two chosen cells.
- Mistakes: no separator line; too many cells in a row; a missing pipe.
- Listen for: "Listen to your table": the Structure tab reads each row with its
  headers ("Row 2: Stop: Market Square. Morning: 8:15. Evening: 17:40"); the
  Page tab lets the learner move by cell, row and column with the screen
  reader's table keys and hear each header announced.
- Sources: GFM 4.10, examples from 198.

**10.3 Lining up columns.**
- Task: line prices up on the right and names on the left.
- Checker: each column's alignment.
- Mistakes: colons on the wrong side ("A colon on the right of the hyphens
  lines the column up on the right.").
- Note: alignment changes how it looks, not how a screen reader reads it.
- Sources: GFM 4.10.

**10.4 Formatting and pipes inside cells.**
- Task: bold one cell, link another, and include a pipe symbol as text.
- Checker: the formatted cells; the escaped pipe.
- Mistakes: an unescaped pipe splitting a cell ("A pipe inside a cell starts a
  new cell. Put a backslash before it.").
- Sources: GFM 4.10.

**10.5 Tables that read well.**
- Goal: write tables a screen-reader user can follow.
- Idea: headers that name the column clearly; no empty header cells; no
  merged-looking rows; a heading or sentence before the table saying what it
  is; keeping tables small.
- Task: repair a table with an empty header cell, a "notes" row used as a
  heading, and no introduction.
- Checker: every header cell has words; the stray row is gone; a sentence or
  heading before the table.
- Listen for: the table read with every header announced.
- Sources: WAI tables tutorial; WCAG 1.3.1.

**10.6 Editing tables in QUILL.**
- Task: add a column to an existing table using QUILL's table keys, then move
  by cell to check it.
- Checker: the new column in every row.
- Sources: QUILL's Insert Table and table movement.

### 19.12 Unit 11: Extras you will meet on GitHub and elsewhere

**11.1 Footnotes.** For a short report. GitHub feature; not in either
specification. Sources: GitHub Docs.

**11.2 Alerts.** Note, Tip, Important, Warning and Caution boxes on GitHub,
and how they read with a screen reader. Sources: GitHub Docs.

**11.3 Hidden details.** A "details" section someone can open, using the two
web tags GitHub allows for it, and how screen readers present it. Sources: CM
4.6; GitHub Docs.

**11.4 Comments that do not show.** Notes to yourself inside a document.
Sources: CM 4.6.

**11.5 Mentions, issue numbers and emoji names on GitHub.** What they do on
GitHub, why they are plain text elsewhere, and how emoji are read aloud.
Sources: GitHub Docs.

### 19.13 Unit 12: Writing for everyone

**12.1 A whole document's headings.** Audit and fix a long document's outline.
Sources: WAI page structure.

**12.2 Link words, all of them.** Audit every link in a newsletter. Sources:
WCAG 2.4.4.

**12.3 Every picture described.** Audit a post with six pictures. Sources:
WCAG 1.1.1; WAI images.

**12.4 Emoji, symbols, drawings made of characters and diagrams.** Why a row of
emoji or a picture made of characters is a long recital for a screen-reader
user, and how to give a text alternative. Sources: WCAG 1.1.1.

**12.5 Plain language.** Short sentences, everyday words, and QUILL's
plain-language suggestions. Sources: QUILL's plain-language rules.

### 19.14 Unit 13: Real-world projects

Each project has a short brief, a starting outline if wanted, and a checker
made of structure and accessibility checks rather than exact words, because
the writing is the learner's own.

**13.1 A README for a project on GitHub.** Title, what it is, how to get it,
how to use it, how to get help, a licence line. Checks: outline, links with
meaningful words, a list of steps, text shown exactly as typed for a command
or file name.

**13.2 An email to your team.** A Markdown email with a greeting, a short
summary, a list of decisions, a table of who does what by when, and links.
Checks: structure, the table's header row, link words.

**13.3 Podcast show notes.** Episode title, a summary, a list of times and
topics, guest links, a described picture, and a credit line. Checks:
structure, descriptions, link words, a list of times.

**13.4 Meeting notes or a how-to guide.** Headings, numbered steps, a task
list of actions, a quote. Checks: structure, task list.

**13.5 Your own page.** Anything the learner wants, checked only for
accessibility (headings, descriptions, link words, table headers), with an
optional review by the AI tutor (section 22).

---

## 20. The Markdown prototype

The prototype is the first thing to build. It is Unit 1 of the Markdown
course, working end to end in a real QUILL Learn window, with real checking,
both previews, saving and resuming, and the screen-reader and braille
experience finished, not sketched. It is small enough to build quickly and
complete enough that a blind tester can sit down, learn Markdown's basics in
an hour, close it, come back the next day and carry on, with no help.

### 20.1 Scope

**In the prototype:**

| Area | What is included |
|---|---|
| Window | Courses, Lesson, Practice, Feedback and Preview areas; menu bar; status bar; F6 movement; F1 help on every control |
| Lessons | Unit 1, all ten lessons (section 20.5), each with every part from section 6.3 |
| Editor | QUILL's editor surface with the command set in section 9.1 |
| Checking | The built-in checks the ten lessons use; the common mistakes they name; partial credit; hints; the model answer |
| Preview | Structure, Page and Typed and Result tabs; Read Outline; Preview in Browser; the "Preview opens" setting |
| Special touches | The symbol helper, heading-level tones, Typed and Result, "why this matters" notes (section 20.4) |
| Saving | Continuous saving, close without questions, Pause, resume with the return sentence, Recently Studied, recovery after a forced stop |
| Accessibility | Everything in section 4 that applies to these features |
| Robustness | QL-ROB-1 to QL-ROB-19 for these lessons |
| Gates | The family gates for a new app (section 24.1) and the lesson, accuracy and wording gates for these lessons |

**Stubbed or left out:**

| Left out | Why, or what stands in for it |
|---|---|
| Units 2 to 13 | Written after the prototype proves the shape |
| Review | Its data is recorded from the start; the Review screen comes later |
| Playground | A placeholder menu item says "Coming in a later version" |
| Completion record | Later; the progress data needed for it is kept from the start |
| AI tutor | Later; the AI menu shows the family's standard items greyed with a reason |
| Downloaded and add-on courses | Later; the prototype reads its one bundled course |
| Translations | English only |
| Installer, updates and QuillVille listing | The prototype runs from the family's development launcher and a local portable build only, per the family's rule against publishing builds without Jeff's go-ahead |

### 20.2 What it must prove, and how

| It must prove | Acceptance test, run by hand |
|---|---|
| A blind beginner can learn without help | A screen-reader user new to Markdown finishes Unit 1 alone, within about an hour, and can then write a short page with a heading, a list, a link, a described picture and a table. |
| It works by braille alone | A braille user, speech off, finishes lessons 1.1, 1.4 and 1.8 and the project, and reports that every result and every preview was readable on the display. |
| Feedback helps | In every lesson, the tester makes the scripted deliberate mistake (section 20.3) and fixes it from the feedback alone, without the model answer. |
| The previews mean something | The tester describes, from the Structure tab alone, what a reader of their page would meet; then finds the same headings, links and table cells in the Page tab and in their own browser with their screen reader's usual keys. |
| Nothing is said twice | Two screen readers; the tester notes any doubled or unwanted speech; none is acceptable. |
| Close and come back | The tester closes Learn mid-exercise with Alt+F4, and separately the tester's machine is switched off without shutting down; next day both sessions resume exactly, with the return sentence. |
| Low vision | A magnifier user at 300 percent and a high contrast user each complete lessons 1.2 and 1.8. |
| Robust | A tester tries to break it: pasting a long web page, deleting everything, answering the wrong lesson, pressing Check repeatedly. Learn answers kindly every time and never freezes. |

**QL-PRO-1 The prototype is complete for its scope.** Status: To build.
- **Acceptance:** every row of sections 20.1 and 20.2 passes, signed off by
  Jeff with the testers' notes.

### 20.3 The script: first launch to the next day

How to read the script. **Press** is what the learner does. **Screen reader
says** is what the screen reader itself announces (Learn adds nothing to it).
**Learn says** is what Learn speaks and brailles through the announcement
service, which is all Learn ever adds. **Braille shows** is the display's
line. **Focus** is where focus is afterwards. **Sound** is an earcon, if sounds
are on. Exact wording of screen-reader speech varies between screen readers;
the script gives a typical rendering.

#### Scene 1: first launch

1. **Press:** opens QUILL Learn from the Start menu.
   **Screen reader says:** "QUILL Learn. Courses, tree view. Markdown: format
   your writing, 0 of 64 lessons done, collapsed."
   **Learn says:** nothing.
   **Braille shows:** "Markdown: format your writing, 0 of 64 lessons done +"
   **Focus:** the course row in the Courses tree.
   **Panes:** Courses visible; under the tree, the first-task line: "No lesson
   started. Start Lesson (Enter) begins 'Start here: the window in a minute'."
2. **Press:** Enter.
   **Screen reader says:** "QUILL Learn, Start here: the window in a minute.
   Lesson, read-only, edit. Welcome to QUILL Learn."
   **Learn says:** nothing (the screen reader reads the first line because focus
   landed on it).
   **Braille shows:** "Welcome to QUILL Learn."
   **Focus:** first line of the Lesson pane.

#### Scene 2: the orientation, about a minute

The learner arrows down through the orientation's idea. It reads, line by line
(this is the lesson text itself, section 20.5, lesson 1.0):

> Welcome to QUILL Learn.
> You learn here by writing. Each lesson explains one idea, then you try it.
> This window has five areas. F6 moves to the next one.
> The Lesson area, where you are now, is for reading. Arrow keys read it.
> The Practice area is where you write.
> The Feedback area says how your writing went, after you press Check.
> The Preview area shows what your writing becomes.
> Check is F4. Next Hint is Alt+F7. Next Step is Ctrl+Page Down.
> Nothing here is timed. You can close at any moment; your work is kept.
> Press Ctrl+Page Down for your first task.

(Keys are shown from the learner's own settings.)

3. **Press:** Ctrl+Page Down.
   **Screen reader says:** "Your task. Press F6 three times to visit each
   area, then press F4."
   **Learn says:** nothing.
   **Focus:** the task's first line.
4. **Press:** F6.
   **Screen reader says:** "Practice, edit, blank." (The orientation's practice
   area is empty on purpose.)
5. **Press:** F6, F6.
   **Screen reader says:** "Feedback, list. Not checked yet: visit each area,
   then press Check." then "Preview, Structure tab, read-only, edit. Nothing
   written yet."
6. **Press:** F4 (from the Preview area).
   **Learn says:** "All 1 done. Lesson complete. Next: Paragraphs and line
   breaks."
   **Sound:** task complete.
   **Focus:** unchanged, in the Preview area.
7. **Press:** Ctrl+Page Down.
   **Learn says:** "Wrap-up." (focus was not in the Lesson pane, so the part's
   name is said once.)
8. **Press:** F6 until the Lesson pane, arrows through the wrap-up: "You can
   now move around the window with F6, check with F4 and move on with
   Ctrl+Page Down. Next: Paragraphs and line breaks. Press Ctrl+Page Down to
   start it."

#### Scene 3: lesson 1.1, a first paragraph, and a deliberate mistake

9. **Press:** Ctrl+Page Down (in the wrap-up, this opens the next lesson).
   **Screen reader says:** "Goal: write two short paragraphs, and an address
   with line breaks."
   **Focus:** Lesson pane, goal line.
10. The learner reads the idea (section 20.5, lesson 1.1) and the example,
    then presses Ctrl+Page Down to "Why this matters", and again to "Your
    task":
    > 1. Write two short paragraphs about your favourite place.
    > 2. Then write its address as three lines in one paragraph.
11. **Press:** Ctrl+Page Down.
    **Screen reader says:** "Practice, edit, blank."
    **Focus:** practice editor.
12. **The deliberate mistake.** The learner types:
    > I love the beach at Seaton.
    > The sea is cold but the chips are good.
    > 1 Harbour Road
    > Seaton
    > EX12 2LT
    (no empty line between the paragraphs, no line breaks in the address).
13. **Press:** F4.
    **Learn says:** "Started: 1 of 2 done. Next: your writing is one
    paragraph. Put an empty line where the second paragraph starts."
    **Sound:** the warning tone.
    **Braille shows:** the same sentence, then returns to the editor line.
    **Focus:** unchanged, in the editor, at the end.
    (Item 2 is "started" because the address lines are there but are not
    separated.)
14. **Press:** F6 to Feedback.
    **Screen reader says:** "Feedback, list. 1 of 2: Paragraphs: started. Line
    2: all your lines are one paragraph."
    **Press:** Down Arrow.
    **Screen reader says:** "2 of 2: Address: started. Line 3: the address
    lines join into one line."
15. **Press:** Alt+F7 (Next Hint) with item 2 selected.
    **Learn says:** "Hint 1 of 3: Listen to the address in the Structure tab.
    How many lines does it have?"
16. **Press:** Alt+Shift+V (Preview, in the app by default).
    **Screen reader says:** "Preview, Structure tab. Paragraph: I love the
    beach at Seaton. The sea is cold but the chips are good. 1 Harbour Road
    Seaton EX12 2LT."
    **Focus:** Structure tab.
    The learner hears that everything is one paragraph.
17. **Press:** Alt+F7 again.
    **Learn says:** "Hint 2 of 3: A backslash at the very end of a line keeps
    the next line on a new line, inside the same paragraph."
18. **Press:** F6 back to Practice; End of line 2, Enter (an empty line);
    end of line 3 (now line 4), types a backslash; same on the next line.
19. **Press:** F4.
    **Learn says:** "All 2 done. Lesson complete. Next: Headings."
    **Sound:** task complete.
20. **Press:** Alt+F6 (Preview in QUILL Learn).
    **Screen reader says:** "Preview, Structure tab. Paragraph: I love the
    beach at Seaton. The sea is cold but the chips are good."
    **Press:** Down Arrow.
    **Screen reader says:** "Paragraph, with 2 line breaks: 1 Harbour Road,
    line break, Seaton, line break, EX12 2LT."
21. **Press:** Ctrl+Shift+F5 (Preview in Browser).
    **Learn says:** nothing (the browser opening is announced by the screen
    reader: "Seaton, from QUILL Learn, web page").
    The learner reads the page with their browser's usual keys, then Alt+Tab
    back.
22. **Press:** Ctrl+Page Down to the wrap-up, which ends: "Stretch, if you
    like: write a short poem of four lines, one paragraph, with a line break
    after each line."

#### Scene 4: lessons 1.2 to 1.8, in brief

Each follows the same rhythm: read, task, write, Check, one sentence,
Feedback list if wanted, hint if wanted, preview, fix, Check, "Lesson
complete". The scripted deliberate mistake for each, and what Learn says:

| Lesson | Deliberate mistake | Learn says after F4 |
|---|---|---|
| 1.2 Headings | Types "#Trains" with no space | "1 of 3 done. Next: line 1 has no space after the number sign, so it is ordinary words. Put a space after it." |
| 1.3 Bold and italic | Types "** sale **" | "1 of 2 done. Next: on line 2, take out the spaces just inside the asterisks." |
| 1.4 Lists | Writes the list right after a paragraph with no empty line, using "1)" then "2." | "2 of 3 done. Next: line 4 starts a new list because it changes from a bracket to a full stop. Use the same after every number." |
| 1.5 Links | Writes "[Quill Radio] (https://example.org)" | "Started: the link words are there. Next: on line 3, take out the space between the closing square bracket and the opening round bracket." |
| 1.6 Pictures | Describes the picture as "IMG_2041.jpg" | "1 of 2 done. Next: the picture on line 5 is described by its file name. Describe what it shows." |
| 1.7 Exact text | Opens a block with three backticks and never closes it | "1 of 2 done. Next: the block that starts on line 3 never ends, so everything after it is shown exactly as typed. Add three backticks on a line of their own." |
| 1.8 First table | Leaves out the line of hyphens | "0 of 3 done. Next: a table needs a second line of hyphens and pipes under the header row. Without it, these are ordinary lines." |

In lesson 1.8, after fixing it, the learner opens the Structure tab and hears
"Table, 3 columns, 3 rows plus a header row. Header row: Day, Opens, Closes.
Row 1: Day: Monday. Opens: 9:00. Closes: 17:00..." and then, in the Page tab,
presses the screen reader's table key and moves cell by cell, hearing each
column header announced as they move across.

#### Scene 5: the project, finishing the unit, and what comes next

23. Lesson 1.9, the project: a one-page notice for a community event, with a
    title, two short paragraphs, a list of what to bring, a link, a described
    picture and a small table of times.
24. **Press:** F4 after writing it.
    **Learn says:** "All 7 done. Lesson complete. That finishes Unit 1, First
    steps."
    **Sound:** task complete.
25. **Press:** Ctrl+Page Down to the wrap-up, which reads:
    > You finished First steps. You can now write paragraphs, headings, bold
    > and italic, lists, links, described pictures, exact text and tables.
    > That is most of what everyday Markdown uses.
    > Unit 2 goes deeper, starting with how Markdown sounds and how to set up
    > your screen reader for it.
    > Your project is kept. Open My Work in QUILL is in the File menu if you
    > want to use it for real.

    This is the celebration: plain, true, and about what the learner can now
    do. No fanfare, no badge.

#### Scene 6: closing in the middle, and coming back tomorrow

26. Next morning, partway through Unit 2's first lesson, the learner has typed
    half an exercise and selected a word. **Press:** Alt+F4.
    **Learn says:** nothing. No question.
    **Learn does:** saves everything (already saved within the last second).
27. The next day. **Press:** opens QUILL Learn.
    **Screen reader says:** "QUILL Learn. Practice, edit. Milk, selected."
    (The window opens straight into the lesson, in the editor, with "Milk"
    selected, as it was.)
    **Learn says:** "How Markdown sounds: you were fixing the symbols in a
    note. Your work is as you left it."
    **Braille shows:** the sentence, then the editor line with "Milk" marked
    as selected.
    **Focus:** practice editor, same caret and selection.
28. If the learner had been away more than seven days, the sentence ends: "It
    has been a while. Remind Me of the Idea is next to Continue." and focus
    is on the first-task line's Continue button instead, with Remind Me of the
    Idea one Tab away.
29. If they would rather do something else: **Press:** Ctrl+Alt+Page Up.
    **Screen reader says:** "Courses, tree view. Recently Studied: How
    Markdown sounds, writing, not checked yet."

**QL-PRO-2 The script is the specification.** Status: To build.
- Every "Learn says" line in this script is produced exactly as written (with
  keys shown from the learner's settings), and nothing else is spoken by
  Learn.
- **Acceptance:** an automatic test plays scenes 1, 3 and 6 against a
  recording announcement service and compares every announcement with the
  script; the hand-run test sheet repeats it with two screen readers.

### 20.4 The touches that make it special for blind learners

1. **Hear the shape of your writing.** Read Outline speaks just the headings
   with their levels. An optional tone rises with each level, so a long
   document's shape can be heard in seconds; the words are always spoken
   too.
2. **What you typed, and what a reader gets.** The Typed and Result tab pairs
   each line of your writing with what it becomes: "You typed: hyphen, space,
   Apples. A reader gets: list item 1 of 3, Apples." It turns an invisible
   transformation into something you can hear.
3. **The symbol helper.** Describe Character (Ctrl+Shift+C, the editors' key)
   in Learn also says what the symbol means in Markdown at that spot: "Number
   sign. Here: starts a level 2 heading (2 number signs)." or "Asterisk. Here:
   ends bold." The same addition is offered to QUILL's Describe Character in
   Markdown documents, so QUILL is not left behind (QL-FAM-1).
4. **Symbols for every way of reading.** Each lesson gives each new symbol's
   usual spoken names (screen readers differ: number, number sign, pound,
   hash) and its braille form, and the orientation shows how to make the
   screen reader speak all punctuation while writing.
5. **Braille-friendly Markdown.** Feedback lines fit a 40-cell display; the
   Structure tab puts one element per line; the editor shows the learner's
   own text, never decorations; every location is a line and column.
6. **Why this matters, in every lesson.** One or two sentences linking the
   skill to readers: "When you use real headings, screen-reader users can
   jump from section to section. A line of bold words is just a line." Good
   Markdown makes good accessible web pages, and learners hear why.
7. **Real tasks.** Exercises are things people actually write: a note to a
   neighbour, train times, a shopping list, an event notice, a README, an
   email to a team, podcast show notes.
8. **A confident tone.** Feedback starts with what is right, gives one next
   step, and never counts tries. Mistakes are scripted into lessons on
   purpose ("Try it this way first and listen to what happens"), so making
   them is part of learning, not a failure.
9. **It cannot be broken.** Everything in section 15 applies: strange pastes,
   deleted text, wrong lessons, repeated Checks, sudden closes. The learner
   can explore without fear.
10. **Practise where you will really read.** Preview in Browser lets learners
    hear their page with the browser and settings they use every day.

### 20.5 Unit 1 lesson material, in full

How each lesson is set out: **Goal**; **The idea**, written for listening;
**Symbols**, with usual spoken names and their Unified English Braille forms
(computer braille, if the learner has chosen it for the editor, shows each as
one cell); **Example**; **Why this matters**; **Task**; **Starting text**;
**Model answer**; **What is checked**; **Common mistakes and the advice
given**; **Hints**; **Listen to the result**; **Stretch**; **Sources**.

All braille forms are to be confirmed by the braille reviewer before the
lesson ships (QL-ACC-2).

#### Lesson 1.0 Start here: the window in a minute

- **Goal:** find your way around QUILL Learn.
- **The idea:** the text shown in scene 2 of section 20.3, plus: "If your
  screen reader does not read symbols like the number sign or the asterisk,
  set its punctuation level to 'all' while you use QUILL Learn. Your screen
  reader's settings or quick keys can do this. Many people switch it back
  afterwards."
- **Why this matters:** "Knowing where things are means you can spend your
  attention on learning, not on finding your way."
- **Task:** visit each area with F6, then press Check (F4).
- **What is checked:** that the Practice, Feedback and Preview areas have each
  had focus since the task began (a check of the window, not of writing, used
  only in this lesson).
- **Common mistakes:** pressing F4 before visiting all areas: "You have
  visited 2 of the 4 areas. Press F6 to reach the others."
- **Hints:** 1: "F6 moves to the next area. Keep pressing it until you hear
  Preview." 2: "Shift+F6 goes back the other way." 3: "Every area is also in
  the View menu."
- **Stretch:** press F1 in each area and listen to what it is for.

#### Lesson 1.1 Paragraphs and line breaks

- **Goal:** write paragraphs, and an address with line breaks.
- **The idea:**
  > Markdown starts with ordinary writing. If you write a sentence, you get a
  > sentence.
  > A paragraph is a block of writing. To start a new paragraph, leave an
  > empty line. Press Enter twice.
  > If you press Enter only once, the two lines join into one paragraph
  > when your writing is shown as a page. This surprises nearly everybody.
  > Sometimes you want a new line without a new paragraph, as in an address.
  > End the line with a backslash. That is the slanting line above Enter on
  > most keyboards.
  > Some people end the line with two spaces instead. That works too, but you
  > cannot hear or see the spaces, so this course uses the backslash.
- **Symbols:** backslash. Usually spoken "backslash" or "back slash".
  Braille: ⠸⠡ (dots 4-5-6, 1-6).
- **Example:**

      Our street party is on Saturday.

      Bring a chair and something to share.

      Ash Lane\
      Bristol

  becomes: two paragraphs, then a paragraph of two lines, "Ash Lane" and
  "Bristol".
- **Why this matters:** "Paragraphs give a reader places to pause. Screen
  readers can move by paragraph, so clear paragraphs make long writing easier
  to follow."
- **Task:** 1. Write two short paragraphs about a place you like. 2. Then
  write its address as three lines in one paragraph.
- **Starting text:** empty.
- **Model answer:**

      I love the beach at Seaton.

      The sea is cold but the chips are good.

      1 Harbour Road\
      Seaton\
      EX12 2LT

  Other accepted answers: two spaces instead of backslashes; any number of
  sentences; the address before the paragraphs.
- **What is checked:** item 1, at least two paragraphs that are not the
  address (structure: paragraph count); item 2, a paragraph containing at
  least two line breaks (structure: hard breaks inside one paragraph).
- **Common mistakes and advice:** one new line between paragraphs: "Your
  writing is one paragraph. Put an empty line where the second paragraph
  starts." Empty lines between address lines: "The address is three
  paragraphs. Keep its lines together, and end each line except the last with
  a backslash." Backslash followed by a space: "On line 6 there is a space
  after the backslash, so it does not make a line break. Delete the space."
- **Hints:** 1: "Listen to your writing in the Structure tab. How many
  paragraphs does it have?" 2: "An empty line starts a new paragraph. A
  backslash at the end of a line makes a new line inside the paragraph." 3:
  "For example, 'Flat 2\' then on the next line 'High Street' makes two lines
  in one paragraph."
- **Listen to the result:** Structure tab: "Paragraph: ...", "Paragraph: ...",
  "Paragraph, with 2 line breaks: ...". In the browser, read by paragraph with
  the screen reader's paragraph keys.
- **Stretch:** a four-line poem as one paragraph with three line breaks.
- **Sources:** CM 4.8 (paragraphs), 4.9 (blank lines), 6.7 (hard line breaks,
  examples 633 and 634), 6.8 (soft line breaks); the "two spaces" note is
  folklore called out (QL-ACC-5).

#### Lesson 1.2 Headings

- **Goal:** give your writing a title and section headings.
- **The idea:**
  > A heading is a title for a part of your writing.
  > To make one, start a line with a number sign, then a space, then the words.
  > One number sign is the biggest heading, level 1. Use it once, for the
  > title.
  > Two number signs make a level 2 heading, for the main parts. Three make
  > level 3, for parts inside those. You can go to six.
  > The space after the number signs matters. Without it, the line is ordinary
  > words. That is how hashtags stay hashtags.
- **Symbols:** number sign. Usually spoken "number", "number sign", "pound"
  or "hash". Braille: ⠸⠹ (dots 4-5-6, 1-4-5-6).
- **Example:**

      # Village Show

      ## Cakes

      ## Vegetables

  becomes: a level 1 heading "Village Show" and two level 2 headings.
- **Why this matters:** "Screen-reader users jump from heading to heading,
  and many choose a page by its headings first. A line of bold words is not a
  heading; a real heading is."
- **Task:** 1. A level 1 heading: Train Times. 2. A level 2 heading: Weekdays.
  3. A level 2 heading: Weekends. Keep the sentences under each.
- **Starting text:**

      Train Times

      Trains run every half hour.

      Weekdays

      The first train is at 6:10.

      Weekends

      The first train is at 7:40.

- **Model answer:** the same text with "# " before Train Times and "## "
  before Weekdays and Weekends. Other accepted answers: headings underlined
  with equals signs (level 1) or hyphens (level 2); closing number signs at
  the end of the line.
- **What is checked:** each heading by level and words (ignoring capitals and
  spaces); the three sentences are kept (kept-text check); headings do not
  skip levels (accessibility check).
- **Common mistakes and advice:** no space: "Line 1 has no space after the
  number sign, so it is ordinary words. Put a space after it." Wrong level:
  "Weekdays is a level 3 heading. Main parts are level 2: use two number
  signs." Two level 1 headings: "The page has two level 1 headings. Use one
  for the title, and level 2 for the parts." Sentences turned into headings:
  "Line 3 is now a heading. Only the three titles should be headings."
- **Hints:** 1: "Start with the first line, Train Times." 2: "A level 1
  heading starts with one number sign and a space. A level 2 heading starts
  with two." 3: "For example, two number signs, a space, and Prices make a
  level 2 heading called Prices."
- **Listen to the result:** Read Outline: "Level 1, Train Times. Level 2,
  Weekdays. Level 2, Weekends." In the Page tab and the browser, press the
  screen reader's heading key to jump between them, and its level-2 key to hear
  only the level 2 headings.
- **Stretch:** add a level 3 heading, Bank Holidays, under Weekends, with a
  sentence.
- **Sources:** CM 4.2 (ATX headings, examples 62 to 79, including the
  no-space and seven-number-sign cases), 4.3 (setext headings); WAI page
  structure tutorial; WCAG 1.3.1 and 2.4.6.

#### Lesson 1.3 Bold and italic

- **Goal:** make a few words bold or italic.
- **The idea:**
  > To make words italic, put one asterisk on each side, touching the words.
  > To make them bold, put two asterisks on each side.
  > The asterisks must touch the words. With a space between, nothing happens.
  > Use bold for a few important words, not whole paragraphs.
  > Many screen readers do not say that words are bold or italic unless you
  > ask them to. So never let bold or italic be the only way you show
  > something matters. Write it in words too.
  > In this lesson, type the asterisks yourself. Ctrl+B and Ctrl+I work again
  > after it.
- **Symbols:** asterisk, usually spoken "star" or "asterisk". Braille: ⠐⠔
  (dots 5, 3-5). Underscores also work for italic; underscore is spoken
  "underscore" or "underline"; braille ⠨⠤ (dots 4-6, 3-6).
- **Example:** "The shop is **closed on Monday**. Bring your *own* bag."
  becomes: "closed on Monday" bold, "own" italic.
- **Why this matters:** "Emphasis helps sighted readers skim. For screen-reader
  users, the words carry the meaning, so 'Important:' in words is clearer than
  bold alone."
- **Task:** 1. Make "Sale ends Friday" bold. 2. Make the book title "The Long
  Walk" italic.
- **Starting text:** "Sale ends Friday. Every copy of The Long Walk is half
  price."
- **Model answer:** "**Sale ends Friday**. Every copy of *The Long Walk* is
  half price." Other accepted answers: underscores; bold placed inside the
  full stop.
- **What is checked:** the bold words and the italic words (inline checks),
  with nothing else bold; the starting sentence's words kept.
- **Common mistakes and advice:** spaces inside: "On line 1, take out the
  spaces just inside the asterisks." Not closed: "There are two asterisks on
  line 1 that start bold, but none to end it. Add two after 'Friday'." Three
  asterisks used: "Three asterisks make bold and italic together. For bold
  alone, use two." Whole sentence bold: "Only 'Sale ends Friday' needs to be
  bold."
- **Hints:** 1: "Find the words 'Sale ends Friday'." 2: "Two asterisks before
  and two after, touching the words, make them bold." 3: "For example, two
  asterisks, Open now, two asterisks makes 'Open now' bold."
- **Listen to the result:** Structure tab: "Paragraph: Sale ends Friday. ...
  (bold: 'Sale ends Friday'; italic: 'The Long Walk')". In the browser, the
  screen reader may say nothing about the bold: the lesson points this out.
- **Stretch:** make one word both bold and italic.
- **Sources:** CM 6.2 (emphasis and strong emphasis, examples 350 to 481).

#### Lesson 1.4 Lists

- **Goal:** write a bulleted list and a numbered list.
- **The idea:**
  > A bulleted list is for things in no special order. Start each line with a
  > hyphen and a space.
  > A numbered list is for steps. Start each line with a number, a full stop
  > and a space.
  > Leave an empty line before a list, so it does not join the paragraph
  > above.
  > Keep using the same mark. Switching from a hyphen to a plus sign, or from
  > a full stop to a bracket, starts a new list.
  > To put a list inside a list, indent the inner lines so they line up with
  > the words of the line above: two spaces after a hyphen.
- **Symbols:** hyphen, spoken "dash" or "hyphen", braille ⠤ (dots 3-6). Full
  stop, spoken "dot" or "period", braille ⠲ (dots 2-5-6); after a number, a
  number shows with the numeric indicator, so "1." is ⠼⠁⠲.
- **Example:**

      Things to pack:

      - Tickets
      - Water

      1. Lock the door.
      2. Walk to the station.

  becomes: a list of 2 items, then a numbered list of 2 steps.
- **Why this matters:** "Screen readers say 'list, 3 items' before a real
  list, so listeners know how much is coming. Lines that only look like a list
  give no warning."
- **Task:** 1. A bulleted list of three things to bring to a picnic. 2. A
  numbered list of three steps to make tea. 3. Under one picnic item, a list
  of two smaller items.
- **Starting text:** "Picnic" and "Making tea", each followed by an empty line.
- **Model answer:**

      Picnic

      - Blanket
      - Food
        - Sandwiches
        - Apples
      - Drinks

      Making tea

      1. Boil the water.
      2. Pour it on the tea bag.
      3. Wait three minutes.

  Other accepted answers: asterisks or plus signs for bullets; any numbers;
  the nested list under any item.
- **What is checked:** a bulleted list with at least three items; a numbered
  list with at least three items; a list inside an item of the bulleted list.
- **Common mistakes and advice:** no space after the hyphen: "Line 3 needs a
  space after the hyphen." No empty line before the list: "Leave an empty line
  between 'Picnic' and the list, so the list does not join the line above."
  Mixed marks: "Line 4 starts a new list because it changes from a bracket to
  a full stop. Use the same after every number." Inner list not indented
  enough: "The inner list on line 5 needs two spaces at the start, to sit
  under Food."
- **Hints:** 1: "Start with the picnic list. What three things would you
  bring?" 2: "Each item starts with a hyphen and a space. Each step starts
  with a number, a full stop and a space." 3: "For example, a line with two
  spaces, a hyphen, a space and 'Cups' makes an item inside the item above."
- **Listen to the result:** Structure tab: "List, 3 items... Item 2: Food. List,
  2 items...". In the browser, the screen reader's list key moves between the
  lists and says how many items each has.
- **Stretch:** a task list for the picnic with one item checked (a preview of
  Unit 5).
- **Sources:** CM 5.2 (list items), 5.3 (lists, including examples 304 and
  305 on interrupting a paragraph).

#### Lesson 1.5 Links

- **Goal:** add a link with words that say where it goes.
- **The idea:**
  > A link has two parts: the words people hear or see, and the address it
  > goes to.
  > Put the words in square brackets. Straight after, with no space, put the
  > address in round brackets.
  > Choose words that make sense on their own, like "the library's opening
  > times", not "click here".
- **Symbols:** square brackets, spoken "left bracket" and "right bracket" or
  "open square" and "close square", braille ⠨⠣ and ⠨⠜ (dots 4-6, 1-2-6 and
  4-6, 3-4-5). Round brackets, "left paren" and "right paren", braille ⠐⠣
  and ⠐⠜ (dots 5, 1-2-6 and 5, 3-4-5).
- **Example:** "See [the library's opening times](https://example.org/library)."
  becomes: a link with the words "the library's opening times".
- **Why this matters:** "Many screen-reader users bring up a list of a page's
  links. In that list, 'click here' is meaningless, and ten of them are worse.
  Good link words help everyone."
- **Task:** 1. A link to https://example.org/radio with words that say it is
  Quill Radio's page. 2. Rewrite the "click here" link so its words make sense
  on their own.
- **Starting text:** "To read the minutes, [click here](https://example.org/minutes)."
- **Model answer:** "Visit [Quill Radio's page](https://example.org/radio). Read
  [the meeting minutes](https://example.org/minutes)."
- **What is checked:** a link to example.org/radio whose words mention Quill
  Radio; the minutes link still goes to the same address and its words are
  not on the generic list (accessibility check).
- **Common mistakes and advice:** space between: "Take out the space between
  the closing square bracket and the opening round bracket." Wrong way round:
  "The square brackets come first, with the words, then the round brackets,
  with the address." Address without "https://": "Start the address with
  https:// so it goes to the website, not to a file." Generic words: "Many
  screen-reader users list a page's links on their own. 'Click here' tells
  them nothing there. Say where the link goes."
- **Hints:** 1: "Listen to Links in This Page from the Preview menu. What do
  the link words say?" 2: "Words in square brackets, then the address in round
  brackets, with nothing between." 3: "For example, square bracket, the bus
  timetable, square bracket, then the address in round brackets."
- **Listen to the result:** Links in This Page: "Quill Radio's page, goes to
  example.org/radio. The meeting minutes, goes to example.org/minutes." In the
  browser, the screen reader's links list.
- **Stretch:** add a link to an email address using mailto.
- **Sources:** CM 6.3 (links, examples 482 to 571); WCAG 2.4.4.

#### Lesson 1.6 Pictures and their descriptions

- **Goal:** add a picture with a description for people who cannot see it.
- **The idea:**
  > A picture is written like a link with an exclamation mark in front.
  > The words in square brackets are the description, often called alt text.
  > The round brackets hold the picture's file or address.
  > A good description says what the picture shows, as you would to a friend
  > on the phone, in a sentence or less.
  > Do not start with "image of": the screen reader already says it is a
  > picture. Do not use the file name.
- **Symbols:** exclamation mark, spoken "bang" or "exclamation", braille ⠖
  (dots 2-3-5).
- **Example:** "![A black cat asleep on a red cushion](cat.jpg)" becomes: a
  picture described as "A black cat asleep on a red cushion".
- **Why this matters:** "Without a description, a screen reader says the
  file name, or 'image', or nothing. With one, the picture is part of the
  story."
- **Task:** 1. Describe the picture of the village hall. 2. Replace the file
  name used as a description for the cake picture.
- **Starting text:**

      ![](hall.jpg)

      ![IMG_2041.jpg](cake.jpg)

  with a note above them in the lesson: "The first picture shows the brick
  village hall with bunting over the door. The second shows a three-layer
  chocolate cake with candles."
- **Model answer:** "![The brick village hall with bunting over the
  door](hall.jpg)" and "![A three-layer chocolate cake with
  candles](cake.jpg)". Other accepted answers: any description that is not
  empty, not a file name, does not start with "image of" or "picture of", and
  mentions the hall (first) and the cake (second).
- **What is checked:** both pictures have descriptions (accessibility check);
  neither is a file name or starts "image of"; the first mentions "hall" and
  the second "cake" (word checks, generous).
- **Common mistakes and advice:** file name: "The picture on line 3 is
  described by its file name. Describe what it shows." "Image of": "Screen
  readers already say it is a picture. Start with what it shows." Exclamation
  mark missing: "Without the exclamation mark in front, this is a link, not a
  picture."
- **Hints:** 1: "Read the note in the lesson about what the pictures show." 2:
  "The description goes between the square brackets." 3: "For example,
  exclamation mark, square bracket, A red bicycle by a gate, square bracket,
  then the file in round brackets."
- **Listen to the result:** Structure tab: "Picture: described as 'The brick
  village hall with bunting over the door'". In the browser, the pictures are
  not loaded (they are not real files), and the screen reader reads the
  descriptions, which is exactly what someone using a screen reader would hear
  on the real page.
- **Stretch:** decide whether a decorative line of stars between sections
  needs a description (it does not: an empty description).
- **Sources:** CM 6.4 (images, examples 572 to 593); WAI images tutorial;
  WCAG 1.1.1.

#### Lesson 1.7 Showing text exactly as typed

- **Goal:** show a file name, a key press or a message exactly as typed, so
  Markdown leaves it alone.
- **The idea:**
  > Sometimes you want Markdown to leave symbols alone, for example when you
  > send someone the exact words of a message on your screen, or a file name
  > with underscores in it.
  > For a few words inside a sentence, put a backtick on each side. The
  > backtick is usually at the top left of the keyboard, below Escape.
  > For several lines, put three backticks on a line of their own before them,
  > and three more on a line of their own after them.
  > Everything in between is shown exactly as you typed it, in a typewriter
  > style.
- **Symbols:** backtick, spoken "grave", "back quote" or "backtick", braille ⠈⠡
  (dots 4, 1-6).
- **Example:** "Open the file `my_notes.txt`." The underscores stay as typed
  rather than making italic.
- **Why this matters:** "When you send someone the exact words of a message,
  they need every character. Exact text keeps symbols safe, and screen readers
  read it character by character if you ask."
- **Task:** 1. Show the file name budget_2026.xlsx exactly as typed. 2. Show
  the three-line message from the printer exactly as typed.
- **Starting text:** "The file is budget_2026.xlsx. The printer said:" followed
  by three lines: "PAPER JAM *TRAY 2*", "OPEN DOOR #3", "PRESS OK".
- **Model answer:** the file name in backticks; the three lines between two
  lines of three backticks.
- **What is checked:** an exact-text span containing the file name; an exact
  block containing the three lines; nothing after the block shown as exact by
  accident.
- **Common mistakes and advice:** block never closed: "The block that starts
  on line 3 never ends, so everything after it is shown exactly as typed. Add
  three backticks on a line of their own." Quote marks used instead of
  backticks: "Those are quotation marks. The backtick is usually below
  Escape." Only one backtick for the block: "A block needs three backticks on
  a line of their own, before and after."
- **Hints:** 1: "Listen to the file name in the Structure tab. Is part of it in
  italic?" 2: "Backticks on each side of a few words keep them exact." 3: "For
  example, backtick, report_final.docx, backtick."
- **Listen to the result:** Structure tab: "Paragraph: The file is
  budget_2026.xlsx. (exact text: 'budget_2026.xlsx')" and "Exact text block, 3
  lines". In the browser, the block is a separate group the screen reader can
  read line by line.
- **Stretch:** add a language label after the opening backticks and see that
  it changes nothing a reader hears (it can change colours for sighted
  readers in some programs).
- **Sources:** CM 6.1 (code spans, examples 327 to 349), 4.5 (fenced code
  blocks, examples 119 to 147).

#### Lesson 1.8 A first table

- **Goal:** write a small table with a header row, and listen to it.
- **The idea:**
  > A table is for information in rows and columns, like opening times.
  > Write each row on one line, with a pipe between cells. The pipe is the
  > tall straight line, usually Shift with the backslash key.
  > The first row is the header row: it names the columns.
  > Under it, write a line of hyphens with pipes between, one group for each
  > column. This line tells Markdown it is a table.
  > Pipes at the start and end of each line are optional, but they make each
  > line easier to follow by ear.
  > Tables are a GitHub addition to Markdown. They work on GitHub, in QUILL
  > and in many programs, but not everywhere.
- **Symbols:** pipe, spoken "bar", "vertical bar" or "pipe", braille ⠸⠳ (dots
  4-5-6, 1-2-5-6). Colon (for lining up, in the stretch), spoken "colon",
  braille ⠒ (dots 2-5).
- **Example:**

      | Day     | Opens |
      |---------|-------|
      | Monday  | 9:00  |
      | Tuesday | 9:30  |

  becomes: a table of 2 columns and 2 rows plus a header row.
- **Why this matters:** "A screen reader announces a table's size, and, when
  you move across a row, says each column's header before the cell, so you
  always know what a number means. That only works with a real header row."
- **Task:** 1. A table with columns Day, Opens and Closes. 2. Rows for Monday,
  Tuesday and Wednesday. 3. A sentence before the table saying what it is.
- **Starting text:** "Library hours" and the times written as plain lines:
  "Monday 9:00 to 17:00", "Tuesday 9:30 to 17:00", "Wednesday 9:00 to 13:00".
- **Model answer:**

      The library is open at these times:

      | Day       | Opens | Closes |
      |-----------|-------|--------|
      | Monday    | 9:00  | 17:00  |
      | Tuesday   | 9:30  | 17:00  |
      | Wednesday | 9:00  | 13:00  |

  Other accepted answers: no pipes at the start and end of lines; any spacing;
  a heading instead of a sentence before the table.
- **What is checked:** a table with 3 columns whose header words are Day,
  Opens and Closes; 3 rows, whose first cells are the three days; one chosen
  cell ("Wednesday" closes "13:00"); a paragraph or heading before the table;
  every header cell has words (accessibility check).
- **Common mistakes and advice:** no hyphen line: "A table needs a second line
  of hyphens and pipes under the header row. Without it, these are ordinary
  lines." Too many cells: "Row 3 has 4 cells and the header has 3. The extra
  cell is left out of the table." A missing pipe between cells: "On line 5,
  9:30 and 17:00 are in one cell. Put a pipe between them." Empty header cell:
  "The third header cell is empty. Name the column, so a screen reader can
  say it."
- **Hints:** 1: "Start with the header row: Day, Opens, Closes, with pipes
  between." 2: "Under the header row, a line of hyphens with a pipe between
  each group, one group per column." 3: "For example, pipe, Name, pipe, Age,
  pipe, then on the next line pipe, three hyphens, pipe, three hyphens, pipe."
- **Listen to your table:** Structure tab: "Table, 3 columns, 3 rows plus a
  header row. Header row: Day, Opens, Closes. Row 1: Day: Monday. Opens: 9:00.
  Closes: 17:00. Row 2: ..." In the Page tab and the browser, use the screen
  reader's table key to jump to the table, then its keys for moving by cell:
  moving right along a row, the screen reader says the column header and then
  the cell ("Closes, 13:00"); moving down a column, it says the row's first
  cell ("Wednesday"). The lesson asks: "Move to Wednesday's closing time. What
  did your screen reader say before 13:00?"
- **Stretch:** line the times up on the right with a colon on the right of
  each group of hyphens, and listen: nothing changes for a listener, which is
  the point.
- **Sources:** GFM 4.10 (tables, examples from 198); WAI tables tutorial;
  WCAG 1.3.1.

#### Lesson 1.9 Project: a one-page event notice

- **Goal:** put it all together in a real notice.
- **The idea:** "You know enough to make a real page. Here is the plan: a
  title, a short welcome, what to bring, where to find out more, a picture,
  and the times."
- **Why this matters:** "A notice written like this works as an email, on a
  website and on GitHub, and every reader, including people using screen
  readers, can find their way around it."
- **Task:** 1. A level 1 heading with the event's name. 2. Two short
  paragraphs. 3. A level 2 heading, What to bring, and a bulleted list of at
  least three items. 4. A link with meaningful words. 5. A picture with a good
  description. 6. A level 2 heading, Times, and a table with a header row. 7.
  Headings that do not skip levels.
- **Starting text:** empty, with an optional outline (Use Outline button) of
  the headings to fill in.
- **Model answer:** a complete notice for "Ash Lane Street Party", with two
  paragraphs, a list of four items, a link to the council's road-closure page,
  a described picture of last year's party, and a table of Time and What's on.
- **What is checked:** each of the seven items by structure, with free words;
  accessibility checks on every heading, link, picture and table. Words are
  the learner's own, so nothing checks particular words except the two
  required headings.
- **Common mistakes:** any of the earlier lessons' mistakes, with their
  advice; a heading jump: "Times is a level 3 heading after a level 1. Make it
  level 2."
- **Hints:** each item's hints point back to its lesson: "Lesson 1.8 shows
  the table layout. Go to Lesson (Ctrl+Alt+Page Up) and return here
  afterwards; your work is kept."
- **Listen to the result:** Read Outline; Links in This Page; then the whole
  page in the browser, read top to bottom.
- **Stretch:** write the same notice as an email to a neighbour and open it in
  QUILL (Open My Work in QUILL).
- **Sources:** all of the above.

### 20.6 One lesson, as its file describes it

This is lesson 1.2 as its lesson file holds it, described in words.

- **Name and version:** "headings", version 1. Part of course "markdown",
  unit "first-steps", position 3. About 8 minutes.
- **Title:** Headings. **Goal:** give your writing a title and section
  headings. **Builds on:** Paragraphs and line breaks.
- **Type it yourself:** the heading keys (Ctrl+Alt+1 to 6) are set aside.
- **The idea, the example and why this matters:** the texts in section 20.5.
- **Symbols:** number sign, with its spoken names and braille form.
- **Task:** three items: Train Times as level 1; Weekdays as level 2;
  Weekends as level 2. A fourth, hidden from the task list but always checked:
  the three sentences are kept.
- **Starting text:** the seven lines in section 20.5. Expected length: under
  500 characters.
- **Item 1, "Train Times as a level 1 heading":** required. Looks for a
  heading, level 1, whose words equal "Train Times", ignoring capitals and
  spaces. Done: "Your title, Train Times, is a level 1 heading." Not yet:
  "Train Times is not a heading yet." Advice: "Start that line with one number
  sign and a space." Hints as in section 20.5. Practises the "levels"
  paragraph of the idea. Source: CM 4.2.
- **Items 2 and 3:** the same shape, for level 2 and the words Weekdays and
  Weekends.
- **Item 4, "The three sentences are kept":** required, hidden. Looks for the
  three sentences, anywhere, in any paragraph. Not yet: "The sentence about
  the first weekday train is missing." Advice: "Reset Practice brings back the
  starting text, and Undo brings yours back."
- **Accessibility check:** headings must not skip levels.
- **Common mistakes:** no space after the number sign; seven or more number
  signs; two level 1 headings; a sentence made into a heading; each with its
  advice and at least three sample writings that show it.
- **Model answer:** as in section 20.5, with its note: "One number sign for the
  title, two for the parts. The sentences stay as they are."
- **Other accepted answers:** underlined headings; closing number signs; extra
  sentences.
- **Claims for the accuracy gate:** "A line with one number sign, a space and
  Train Times makes a level 1 heading"; "A line with a number sign and no
  space makes a paragraph"; "Seven number signs and a space make a paragraph";
  "Train Times underlined with equals signs makes a level 1 heading".
- **Listen to the result:** Read Outline should say "Level 1, Train Times.
  Level 2, Weekdays. Level 2, Weekends."
- **Stretch:** a level 3 heading, Bank Holidays, under Weekends; optional.
- **Practice items for Review:** two: add a level 2 heading to a short note;
  fix a heading with no space.
- **Sources:** CM 4.2, 4.3; WAI page structure tutorial; WCAG 1.3.1, 2.4.6.
- **Reviews:** specification reviewer and screen-reader reviewer, names and
  dates (to be filled in at review).
- **Licence and credits:** CC BY 4.0, original to QUILL Learn.

### 20.7 The prototype's technical plan

**Build order.** Each step ends with something a tester can try.

| Step | What is built | Ready when |
|---|---|---|
| 1 | The course and lesson format, its schema, the build tool and the lesson checker; the ten lessons written as source files | The lesson checker passes all ten |
| 2 | The Markdown reader (the specification-following reader, wrapped so it reports positions) and the CommonMark and GFM conformance tests | Every specification example passes, apart from listed safety differences |
| 3 | The built-in checks and mistake recognisers the ten lessons use; the report; the wording rules | The lesson gate passes for all ten lessons, including damaged versions |
| 4 | The accuracy gate (claims checked against the reader, GitHub's reader as a second opinion) | A wrong claim fails the build |
| 5 | Progress and saving: continuous safe saving, earlier attempts, the damaged-file handling, versions and the return sentence | Forced-stop and damaged-file tests pass |
| 6 | The window: the five areas, menus, keys, status bar, F1 help, the practice editor with its command set, focus rules | Keyboard-only walk-through of lesson 1.0 |
| 7 | Check, Feedback, hints, model answer, Reset, Pause | Scenes 1 to 3 of the script pass |
| 8 | Previews: Structure, Typed and Result, Page, Read Outline, element lists, Preview in Browser, the setting | QL-PRV-1 to QL-PRV-8 pass |
| 9 | Special touches: the symbol helper, heading tones | Section 20.4 items work |
| 10 | Resume, Recently Studied, two-copy handling | Scene 6 passes |
| 11 | Gates for a new app (section 24.1), F1 help catalogue and help audit, generated keyboard reference | The family's report shows Learn green |
| 12 | Hand testing: screen-reader and braille sessions, fixes | Section 20.2 signed off |

**Testing.** Automatic tests for every requirement in the prototype's scope
(the "Acceptance" lines), the lesson, accuracy and wording gates over the ten
lessons, the recorded-announcement test of the script (QL-PRO-2), the
robustness collections (section 26.5), and the hand-run test sheet (section
26.4) with at least two screen readers, one braille user, one magnifier user
and one high contrast user.

**Estimate.** For one developer working with AI assistance, as the family's
apps are built, plus content and testing time:

| Work | Estimate |
|---|---|
| Steps 1 to 4 (format, reader, checks, gates) | 3 to 4 weeks |
| Steps 5 to 10 (saving, window, checking, previews, touches, resume) | 4 to 5 weeks |
| Step 11 (gates and help) | 1 week |
| Writing and reviewing the ten lessons (in parallel with the above) | 2 to 3 weeks of author time, plus reviewers' time |
| Step 12 (hand testing and fixes) | 2 weeks |
| **Total** | **About 10 to 12 weeks** to a signed-off prototype |

The largest risks to the estimate are the in-app Page tab's behaviour with
different screen readers (the family has met web view quirks before) and the
time real reviewers need; both are in section 28.

---

## 21. Later courses: everyday skills, web pages and programming

The Markdown course comes first and stays written for people with no
technical background. After it, Learn grows in two directions, both
accessible first:

- **Everyday skills**, for the same general audience.
- **Going further**, for people who want to make web pages or write programs.

Every course uses the same window, editor, Feedback pane, previews, saving and
resume, and robustness rules. What changes is the **lesson kind**: how the
writing is read, shown, described and checked (section 14.7). This section
outlines each course at the unit level and says how its lessons are checked,
which is enough to show the design stretches.

### 21.1 Everyday skills

| Course | Units | How lessons are checked |
|---|---|---|
| **Writing accessible documents** | Headings that are real headings; lists and tables that are real; picture descriptions; link words; plain language; checking a document with QUILL's accessibility tools; saving as an accessible PDF or Word document from QUILL | Markdown and QUILL's rich text, by structure and accessibility checks; the last unit checks a document QUILL exports. |
| **Email that is easy to read** | Subject lines; short paragraphs; lists in email; links in email; replying and quoting; signatures; plain text or formatted; email etiquette for teams | Markdown lesson kind with an email preview (how it will look and sound in a mail program); structure checks; a few word checks (a subject line, a greeting). |
| **GitHub for everyone (not just developers)** | What GitHub is; reading a project page; writing a good issue (a bug report or a request); commenting; task lists and mentions; following a project's discussions; keeping your account safe | Markdown lesson kind for writing; a **practice GitHub**: a simulated project page and issue list inside Learn, which never contacts GitHub, so learners can practise "submitting" without anyone seeing. Checks look at the simulated result. |
| **Keyboard skills** | Selecting by word, line, sentence and paragraph; cut, copy and paste; finding and replacing; undo; moving by heading; QUILL's F8 selection | Each exercise checks the *result* of the edit (the text after it), never the keys pressed, so any route counts. |
| **Screen-reader skills for documents and the web** | Reading by character, word, line and paragraph; headings, links, lists and tables in a web page; landmarks; forms; tables, row and column | Exercises in the Page tab ask the learner to find something and type what they found in the practice editor ("Type the closing time on Wednesday"); the check compares the answer. Screen-reader-neutral wording throughout. |
| **Writing for the web and podcasts** | Show notes; blog posts; descriptions for social media pictures; transcripts | Markdown lesson kind; structure and accessibility checks. |

### 21.2 Going further: web pages

| Course | Units | How lessons are checked |
|---|---|---|
| **HTML** | What a web page is; elements and tags; headings and paragraphs; lists; links; pictures with alt; tables with header cells; forms and labels; the page outline and landmarks; validating a page | **HTML lesson kind:** the page is read with a forgiving HTML reader (the one QUILL's Check This File uses), which reports positions; checks look at elements, attributes and words; the Structure tab shows the page as a screen reader would meet it (roles, names, levels). Nothing runs. |
| **Accessible HTML** | Names, roles and states; headings and landmarks; links and buttons; form labels and errors; tables; images and alternatives; ARIA, and when not to use it; testing with your own screen reader | HTML lesson kind with accessibility checks drawn from WCAG 2.2 and the WAI tutorials, and Preview in Browser for testing with the learner's own screen reader. |
| **CSS** | What styles do; colours and contrast; text size and spacing; layout that survives magnification; focus outlines; hiding things accessibly; dark mode and forced colours | **CSS lesson kind:** the style rules are read and checked by property and value; contrast is calculated from the colours; the preview applies the styles to a lesson page, and the Structure tab says what changed in words ("headings are now 150 percent of body text; contrast 7.2 to 1"). Nothing runs. |

### 21.3 Going further: data and programming

| Course | Units | How lessons are checked |
|---|---|---|
| **JSON and YAML** | What data files are; values, lists and objects; nesting; common slips (commas, quotes, indentation); reading settings files; converting between the two | **Data lesson kind:** read with the standard readers QUILL's Check This File already uses; the Structure tab reads the data as a tree; checks look at keys and values. Nothing runs. |
| **Patterns (regular expressions)** | Finding words; any character; sets; repeats; start and end of line; groups; replacing; using patterns in QUILL's Find | **Pattern lesson kind:** the learner's pattern is tried against the lesson's example lines using the family's time-limited pattern matcher; the preview lists which lines matched and what; checks compare with the expected matches. |
| **Git and GitHub, for working on projects** | What version control is; commits; branches; merging; pull requests; reading a history; resolving a conflict | **Practice repository:** a simulated project inside Learn. The learner types the commands they would use; Learn works out what would happen in the simulation and checks the result. No real Git runs and nothing touches the learner's files. |
| **The command line** | What a terminal is; folders and files; moving around; listing, copying, moving and deleting; reading files; searching; screen-reader tips for terminals | **Practice shell:** a simulated set of folders and a fixed list of commands, worked out by Learn. No real commands run. |
| **JavaScript** | Values and variables; text; decisions; repeats; functions; lists and objects; working with text; errors and how to read them; small projects | **JavaScript lesson kind:** the learner's program runs under the safety rules in section 21.5; its output is shown as text; checks compare output, or values returned for given inputs, with the lesson's examples. |
| **Python** | The same shape: values, text, decisions, repeats, functions, lists and dictionaries, files (in a practice folder), errors, small projects | **Python lesson kind:** as JavaScript, under the safety rules. |
| **Screen-reader-friendly coding** | Reading code by line and by symbol; indentation you can hear; naming things clearly; reading error messages; using QUILL's code tools; checking your work with QUILL's Check This File | Exercises in the Python or JavaScript lesson kinds, and in QUILL itself through Open My Work in QUILL. |

### 21.4 How programs are checked

- A lesson gives **test cases** as content: for example, "with the input 5,
  the program prints 120". The code that runs the tests is part of Learn, not
  of the course. So, as for Markdown, nothing in a course runs.
- Results are words: "2 of 3 tests pass. Next: with the input 5, the program
  should print 120, and it printed 24." The details show each test's input,
  expected output and actual output, line by line, and any error message with
  Go to Line.
- Common mistakes have recognisers and advice, as in Markdown (for example, a
  misspelt name: "Line 4 uses 'totl', but the variable is called 'total'.").

### 21.5 The safety model for running learners' programs

Markdown, HTML, CSS, data, pattern, Git and command-line lessons never run
programs: they are read and checked, or worked out in a simulation. Only
JavaScript and Python lessons run the learner's own program. This model
**needs Jeff's explicit approval before it is built**, as the family's list of
outside programs that Check This File may start needed approval (6 November
2026).

**What may run.** Only the learner's own program, which they chose to run by
pressing Run or Check. Never a program from a course, an add-on or the AI
tutor. If the tutor suggests a program, it is shown as text; running it means
the learner puts it in the editor and presses Run themselves.

**What runs it.** For Python, the Python already inside the family's shared
runtime. For JavaScript, the JavaScript runtime already bundled with the
shared runtime (used today for Quill Radio's and Cast's video features), which
by design is given no permission to read files, use the network or start other
programs unless told to, and Learn never tells it to. Neither is ever looked
for elsewhere on the computer, and nothing is downloaded.

**The limits on every run:**

| Limit | Value | What the learner hears when it is reached |
|---|---|---|
| Time | 5 seconds (a lesson may set less) | "Your program ran for 5 seconds without finishing, so it was stopped. Look for a loop that never ends." |
| Output | 64 thousand characters kept | "Your program printed more than 64 thousand characters, so the rest was cut." |
| Memory | 256 megabytes | "Your program used more memory than allowed, so it was stopped." |
| Other programs | None: the run may not start any other program | "This exercise does not allow starting other programs." |
| Network | None | "This exercise does not use the internet." |
| Files | Only a practice folder made for the run, holding any files the lesson supplies, and deleted afterwards. Nothing else on the computer can be read or written. | "This exercise can only use its own practice files." |
| Input | Only the lesson's example input | "Your program asked for more input than this exercise gives it." |

**Stop.** A Stop button and a key stop a run at once, together with anything it
started, and say "Stopped."

**How it fits the family's rules.**
- Every outside program the family starts goes through its one safe runner,
  which uses a fixed list of arguments, never a command shell, a time limit,
  and stops the whole family of processes when time runs out. Learn uses it
  too, and passes the learner's program in by the program's input, never on a
  command line.
- The family keeps short, fixed lists of outside programs it may start (one
  for AI engines, one for Check This File's checkers). Learn would have its own
  list of exactly two (the runtime's Python and the bundled JavaScript
  runtime), separate from the others and not widening them, held fixed by a
  test.
- The family already has a small Python sandbox for the AI assistant's
  snippets. Its own notes say it is a speed bump, not a security wall, and is
  fine for a person's own snippets. Learn would use its layers (a separate,
  isolated Python; a cleared environment; a blocked list of dangerous
  features) with its own list of allowed building blocks, and add a limit of
  one process, which the sandbox does not yet set. The family's notes are
  honest that a Python run still has the person's own network rights at the
  Windows level; no extra Windows-level network wall is planned (Q-14, decided 2026-12-29:
  no need to block).
- Safe Mode turns running programs off. Every other lesson works in Safe Mode.

**QL-SEC-1 A fixed list of two runners.** Status: To build. Needs Jeff's approval.
- **Acceptance:** a test holds the list fixed; no other program can be started
  from Learn.

**QL-SEC-2 No network and no files outside the practice folder.** Status: To build.
- **Acceptance:** a collection of programs that try to reach the internet, open
  files elsewhere, read the environment or escape the sandbox is refused or
  fails safely every time, and no connection is made.

**QL-SEC-3 Time, output, memory and process limits.** Status: To build.
- **Acceptance:** a never-ending loop, an attempt to start many processes, a
  huge list and an endless print are each stopped within the limits; the
  computer stays responsive; nothing is left running.

**QL-SEC-4 Stop always works.** Status: To build.
- **Acceptance:** Stop ends a run within half a second and says "Stopped."

**QL-SEC-5 Safe Mode turns running off.** Status: To build.
- **Acceptance:** in Safe Mode, Run and Check in a program lesson say
  "Running programs is off in Safe Mode." and nothing starts.

**QL-SEC-6 Never.** Status: To build.
- Never run a program the learner did not choose to run; never run a
  program from a course, add-on or AI; never download a runtime or package;
  never use a command shell; never keep a runner going between runs.
- **Acceptance:** review checklist and the tests above.

---

## 22. AI as an optional tutor

### 22.1 What it is for

A good human tutor does not do the work for you. They notice where you are
stuck, ask a question, point at the rule, and explain only when you need it.
Learn's AI tutor is designed to behave like that, and only when asked. It is
optional, it never decides whether a lesson is done, and Learn is complete
without it.

| Feature | What the learner asks | What the tutor does |
|---|---|---|
| **Explain My Mistake** (Ctrl+3) | "Why is this not working?" about the selected Feedback item | Explains that item in different words from the lesson, linked to the learner's own writing, and ends with a question or a next step, not the fix. |
| **Another Hint** | "One more hint, please" when the three built-in hints are used up | A fourth hint, a little more specific, still not the answer. |
| **Is My Approach OK?** | "Is this a good way to do it?", even when Check says done | Comments on clarity and accessibility (for example, "your link words are good; your table could use a sentence before it"), without changing the result of Check. |
| **More Practice** | "Give me another exercise like this" | Writes a short exercise in the lesson's own format, using only the lesson's built-in checks. Learn's lesson checker checks it before showing it; if it does not pass, Learn says so and does not use it. The learner's work on it is checked by Learn's checker, as always. |
| **Review My Project** | In a project lesson, "Please look over my page" | Gives three strengths and up to three suggestions, in plain words, for writing and accessibility. |
| **Ask About This Lesson** (Ctrl+6) | Any question | Answers in the context of the lesson, briefly. |

### 22.2 Which AI, and signing in

The tutor uses **Choose Your AI** (Ctrl+4), the family's one way of picking
an AI, so it works the same as in every other family app. Its routes:

- **Sign in with ChatGPT** (recommended). The learner signs in with the
  ChatGPT account they already have, in their browser. Learn then uses their
  plan directly: no API key, nothing to buy from QUILL, and no QUILL server in
  between. As in the other family apps, Learn signs in as its own app, "QUILL
  Learn", which the learner sees in their ChatGPT settings and can sign out of
  separately. The sign-in token is kept in Windows' own credential store, the
  family's existing practice. Requests ask OpenAI not to store them, as the
  family's ChatGPT support already does. For a learner who already has
  ChatGPT, this is the simplest route and the most capable.
- **QUILL's free AI**, the family's hosted service, with its daily limits.
- **Your own API key**, for OpenAI or Google Gemini.

Which AI Am I Using (Ctrl+8) says, in one sentence, which route is in use. The
family's error messages for ChatGPT (signed out, limit reached, busy, failed)
are used unchanged, so a learner hears the same sentence in Learn as in QUILL.

### 22.3 Consent, and exactly what is sent

- **Agreement first.** Before the first request, the family's AI agreement is
  shown (the same versioned agreement QUILL uses). Declining leaves the
  tutor present and unused; Learn is otherwise unchanged.
- **See what will be sent.** Every request has a **What Will Be Sent** button
  in its window, which opens a read-only text area with exactly the text that
  will go: the lesson's title and task, the selected feedback item, the
  learner's writing for this exercise and their question. Nothing else: not
  other lessons, not their progress, not their name, not files.
- **Leave out my writing.** A checkbox (on by default) can be turned off to
  send only the task and the question.
- **Nothing automatic.** The tutor is never called in the background. Each
  request is one the learner made.

### 22.4 How the tutor is told to teach

Every request includes the same short instructions, written in the lesson's
language. In plain words, they tell the AI:

1. You are a patient tutor for a person who may be using a screen reader or
   braille. Be brief: three to six short sentences.
2. Teach; do not do the work. Give a hint or ask a question first. Explain if
   asked again. Give a full answer only if the learner explicitly asks for
   the answer, and then explain each part.
3. Use the lesson's own words for things (for example "number sign" and
   "backtick"), and name symbols in words, not only as symbols.
4. Do not use tables, drawings made of characters, or emoji. Use short
   paragraphs and simple lists.
5. Follow the CommonMark and GitHub Flavored Markdown rules. If unsure,
   say so.
6. Never say whether the lesson is passed or failed. Learn's checker decides.
7. Encourage. Start with what is good. Never use the words wrong, failed,
   simply or just.

Learn also checks the reply: if the learner did not ask for the answer and the
reply contains the model answer's key lines, Learn holds the reply back and
says: "The tutor's reply gave away the answer. Show It Anyway, or Ask for a
Hint Instead?" That keeps the "hint first" promise even when the AI does not.

### 22.5 How replies are presented

- A reply opens in the family's accessible AI reply window, the same one
  QUILL's Ask uses, where replies are readable as text, headings in a reply sit
  under the reply's own heading, and the learner can move between replies.
- The first sentence is spoken and brailled when the reply arrives, with "More
  in the reply window" if it is longer, following GATE-13: the reply is a
  background result the screen reader would not otherwise announce.
- Escape returns focus to where the learner was.
- Copy Reply and Ask a Follow-up are buttons in that window.

### 22.6 Safety, offline and Safe Mode

- **Learn works fully without AI.** Every lesson, check, hint, preview and
  model answer is local.
- **Safe Mode** turns the tutor off, as it turns off AI in every family app.
- **A course or a trainer can turn the tutor off** (QL-ROB-20).
- **Network.** The tutor's requests go only to the AI route the learner chose,
  through the family's existing AI connections, which are already listed in
  the family's network audit. Learn adds an entry naming itself as a user of
  those connections, so the audit stays complete.
- **AI never judges.** No lesson is ever marked done by AI.

**QL-AI-1 The tutor teaches, hint first.** Status: To build.
- **Acceptance:** tests with a stand-in AI confirm the instructions are sent
  with every request; a reply that contains the answer when the learner asked
  only for a hint is held back with the sentence in section 22.4.

**QL-AI-2 Choose Your AI, with ChatGPT sign-in recommended.** Status: To build.
- **Acceptance:** each route works with Learn's tutor; the ChatGPT sign-in
  shows "QUILL Learn" as the app name; Which AI Am I Using names the route.

**QL-AI-3 Consent and exactly what is sent.** Status: To build.
- **Acceptance:** no request is made before the agreement; What Will Be Sent
  shows exactly the bytes sent (compared in a test); turning off "include my
  writing" removes it.

**QL-AI-4 The checker decides.** Status: To build.
- **Acceptance:** no code path marks a lesson done from an AI reply; More
  Practice exercises are refused if they fail the lesson checker.

**QL-AI-5 Off switches.** Status: To build.
- **Acceptance:** in Safe Mode, with a course's AI off, or with the trainer
  setting off, every AI item is greyed and Why Is This Unavailable (Alt+F1)
  gives the reason.

**QL-AI-6 Accessible replies.** Status: To build.
- **Acceptance:** the test sheet confirms replies are readable by line and by
  heading with two screen readers and on a braille display, and that only the
  first sentence is spoken on arrival.

**QL-AI-7 The AI menu has the family's shape.** Status: To build.
- Learn's AI menu follows the family's AI menu layout: Ask; Learn's own AI
  features (Explain My Mistake, Another Hint, Is My Approach OK?, More
  Practice, Review My Project); Which AI Am I Using and Choose Your AI; then
  Accounts and Usage.
- **Acceptance:** the family's AI menu layout test passes for Learn.


### 22.7 When students do the unexpected: the tutor as a second pair of eyes

Section 15 makes the checker robust to anything a learner types: it never
crashes, never hangs and always says something true. But "something true" is
not always "something helpful". A learner can do something no lesson author
foresaw: paste a whole web page, write the right answer in a way nobody
expected, mix three mistakes so each hides the others, or answer a different
question from the one asked. The built-in common mistakes (section 14.5)
cover what authors predicted; the tutor covers the rest.

- **When it is offered.** When Check says "not yet" and none of the lesson's
  known mistakes matched, the Feedback area adds one line: "This does not look
  like a mistake this lesson knows about. Ask the tutor what happened?
  (Ctrl+3)". When the learner has pressed Check three times on the same
  exercise without progress, the same line is offered once more, gently. It is
  never offered when AI is off, and it is never automatic.
- **What the tutor is given.** Not just the learner's text, but what Learn's
  checker found: which checks passed, which did not, and what the reader saw
  in the learner's writing (for example "a heading of level 3 where the task
  asks for level 2", "a list that ends after the second item because of a
  blank line"). The tutor explains a result Learn has already established; it
  does not invent its own. This is what keeps its explanations accurate: it is
  asked "why might the checker have seen this?", not "is this right?".
- **What the learner hears.** A short, plain explanation of what probably
  happened and one thing to try, in the lesson's words, through the reply
  window (section 22.5). If the learner's writing does what the task asks in
  an unusual way, the tutor may say so, and Learn offers **Tell the Lesson
  Author** (section 22.10) so the lesson can learn to accept it.
- **It never changes the result.** The lesson stays "not yet" until Learn's
  checker says "done". If the tutor believes the learner is right and the
  checker is wrong, Learn says: "The tutor thinks your answer may be right. The
  lesson's checker does not accept it yet. You can send it to the lesson
  author, or move on and come back." Moving on is always allowed (section 6).

### 22.8 Writing the checker cannot judge

Some of what the course teaches is about judgement, not syntax: whether a
picture's description says what matters, whether link words make sense on
their own, whether a table needs a sentence before it, whether a heading says
what its section is about, whether writing is plain. The checker can test the
measurable parts (a description is present, link words are not "click here",
a table has a header row). It cannot tell good from adequate.

- **Ask for a Second Opinion.** In lessons that teach judgement (Units 7, 10,
  12 and 13 of the Markdown course), the tutor can comment on those qualities
  against the lesson's own short list of what good looks like, written by the
  lesson author. The tutor's comments are labelled "The tutor's opinion", are
  never a score, and always start with what is good.
- **Lesson authors decide where this is offered.** A lesson's file says which
  of its qualities the tutor may comment on. A lesson with no such list offers
  only Explain My Mistake and Ask About This Lesson.

### 22.9 Asking in your own words, and conversation within a lesson

- **Type or dictate.** The learner asks in a plain text box, or by voice
  through QUILL Transcribe's dictation, which the family already provides.
  Learn adds no microphone code of its own.
- **One conversation per exercise.** Follow-up questions keep their context
  within the exercise, so "and what about the second line?" works. The
  conversation is saved with the learner's progress, so it is still there
  after a pause or a restart (section 12), and it is listed in the reply
  window by question.
- **Forget This Conversation** removes it from the learner's computer at once.
  Moving to the next exercise starts a new conversation; earlier ones stay
  readable from that lesson until the learner forgets them.
- **Short by design.** Each reply is three to six sentences unless the learner
  asks for more ("Explain in more detail"), because long replies are slow to
  hear and to read in braille.

### 22.10 AI behind the scenes: helping lesson authors, never replacing them

AI can help make lessons; it never publishes them.

- **Drafting.** The lesson authoring tool (section 17) can ask an AI for
  draft extra exercises, alternative explanations, likely common mistakes and
  their kind explanations. Every draft is marked as a draft, must pass the
  lesson checker, and must be read and accepted by a human author before it
  can enter a course.
- **Accuracy.** No AI-drafted statement about Markdown enters a course
  without the citation and expert review that section 16 requires of
  everything. "The AI said so" is never a source.
- **Tell the Lesson Author.** From the reply window or the Feedback area, a
  learner can send the exercise, their writing and the tutor's explanation to
  the course's feedback address, through the family's existing support message
  window, only when they choose and after seeing exactly what will be sent. It
  is how lessons learn to accept correct answers nobody predicted. Nothing is
  ever collected automatically; Learn has no telemetry.

### 22.11 Limits, cost and when the AI is unavailable

- **No AI is ever needed to finish a course.** Every lesson can be completed
  with Learn's own checks, hints and model answers.
- **Limits are said plainly.** With QUILL's free AI, the family's daily limit
  applies, and Learn says how many tutor questions remain today when it is low
  ("Three tutor questions left today"), never as a nag. With the ChatGPT
  sign-in, the learner's own plan's limits apply, and the family's existing
  messages say when one is reached.
- **Offline, signed out or busy.** The AI items stay in the menu, greyed, and
  Why Is This Unavailable (Alt+F1) gives the reason and the fix in one
  sentence. A request that fails keeps the learner's question, so it can be
  sent again with one key.
- **Nothing waits on the AI.** A request runs in the background; the learner
  can keep editing, checking and previewing. Escape in the waiting window
  cancels the request.

**QL-AI-8 The tutor explains what the checker found.** Status: To build.
- When Check finds no known mistake, or the learner has checked three times
  without progress, Explain My Mistake is offered once in Feedback, and the
  request carries the checker's findings as well as the learner's writing.
- **Acceptance:** tests with a stand-in AI confirm the findings are sent and
  shown in What Will Be Sent; the offer appears only in those two cases, never
  with AI off; the lesson result never changes from an AI reply.

**QL-AI-9 A second opinion on judgement, never a score.** Status: To build.
- Offered only in lessons whose file lists qualities the tutor may comment on.
- **Acceptance:** lessons without the list do not offer it; replies are
  labelled "The tutor's opinion"; the lesson checker refuses a lesson file
  whose list is empty or malformed.

**QL-AI-10 Conversations that survive a pause, and can be forgotten.** Status: To build.
- **Acceptance:** a follow-up keeps context within an exercise; after closing
  and reopening Learn the conversation is listed again; Forget This
  Conversation removes it from disk (checked in a test); dictated questions
  arrive through QUILL Transcribe with no microphone code in Learn.

**QL-AI-11 Authors use AI for drafts only.** Status: To build.
- **Acceptance:** the authoring tool marks AI drafts; a course containing an
  unaccepted draft, or a statement without a citation, fails the lesson
  checker and the accuracy gate (section 16).

**QL-AI-12 Tell the Lesson Author, by choice only.** Status: To build.
- **Acceptance:** nothing is sent without the learner pressing Send after
  seeing the exact text; the message goes through the family's support
  window; no request is made by Learn on its own.

**QL-AI-13 Limits and failures said once, plainly.** Status: To build.
- **Acceptance:** with the free AI near its limit, the remaining count is
  said once per session; offline, signed out and busy each give one sentence
  through Alt+F1; a failed request keeps the question for one-key resend;
  editing and Check keep working while a request is in flight.

---

## 23. How QUILL Learn is built

This section is in plain words. It names existing family parts briefly, only
where reuse matters; Appendix A lists them.

### 23.1 The layers

Learn follows the family's layering exactly:

| Layer | What lives there for Learn |
|---|---|
| The shared core (no windows) | The course and lesson model; reading and checking courses; the Markdown reader and the built-in checks; the report the checker produces; progress and saving; the wording rules; the later lesson kinds and the safe runners. Fully type-checked, as the family's core always is. |
| The shared interface | Learn's window, its areas, menus, the practice editor (QUILL's editor surface), the preview tabs and the AI windows. |
| The app | Learn's entry point and its command handlers, split into small feature pieces as the family prefers, under the family's module size budget. |
| The packaging shell | Learn's installer and launcher only. No feature code, as for every QuillVille app. |

### 23.2 How a Check flows

1. The learner presses Check. Learn takes a copy of the writing and gives it
   to a background worker, through the family's task manager, so the window
   never waits.
2. The worker reads the writing once with the Markdown reader, producing a
   map of its structure with line and column positions.
3. Each task item's built-in check, the accessibility checks and the mistake
   recognisers look at that one map. Each has a time limit; one that runs out
   is reported as "could not check this item", never a freeze (QL-ROB-1).
4. The results become one report: items, states, sentences, positions and the
   one-sentence summary.
5. Back on the window's own thread, through the family's usual route for
   that, the Feedback pane is filled, the summary is spoken and brailled
   through the announcement service, the sound is played if sounds are on,
   and progress is saved.
6. The same map produces the Structure tab, the Typed and Result tab and the
   page for the Page tab and the browser, which is why they can never
   disagree with the checker.

### 23.3 Reused, not rebuilt

| Need | Reused family piece |
|---|---|
| Editing | QUILL's editor surface and Markdown commands, as QUILL Lite uses them |
| Speaking and brailling | The family's announcement service, with tiers (family rule 12) |
| Sounds | The family's sound events and feedback setting (sound, speech, both or silent) |
| Safe saving | The family's atomic save and damaged-file handling |
| Background work | The family's task manager |
| Help | The family's F1 help engine and per-app help catalogue |
| Dialogs | The family's dialog contract |
| Preview pieces | QUILL's preview safety (cleaning the page, blocking outside content), its browser choice and its reader pages folder |
| Element lists | QUILL's outline and link lists, and its table movement |
| AI | Choose Your AI, the ChatGPT sign-in, QUILL's free AI and own-key routes, the AI agreement, the AI menu layout and the AI reply window |
| Running outside programs | The family's safe runner; the AI assistant's Python sandbox; the bundled JavaScript runtime |
| Signed downloads | The signing and checking Quill Inkwell's community libraries use |
| Add-ons | Quillins, with a new "courses" entry |
| Backup | The family's backup and restore, with Learn's progress added |
| Versions | The family's "report your own installed version" helper |
| Problems | QUILL's problem model and its Markdown accessibility rules, which Learn's accessibility checks share |

### 23.4 The Markdown reader

QUILL's own preview today uses a small hand-written Markdown converter. It is
quick and works well for previews, but it does not follow the CommonMark
specification in every detail, and a teacher must. Learn uses a reader that
passes the specification's own tests and supports the GitHub tables, task
lists, strikethrough and footnotes it teaches. The recommended choice is the
Python reader already inside the shared runtime (installed today as part of
another component), with its GitHub add-ons added to the runtime. The
alternative is GitHub's own reader, packaged for Python, kept as the second
opinion in the accuracy gate. Open question Q-03. Whether QUILL's preview
should move to the same reader, so a learner's page looks the same in QUILL,
is open question Q-04.

**QL-ARC-1 The family's layering.** Status: To build.
- **Acceptance:** the family's import-boundary and reachability checks pass;
  the shared core has no window code; the packaging shell has no feature code.

**QL-ARC-2 One reading for everything.** Status: To build.
- **Acceptance:** a test confirms the checker, the Structure tab, the Typed
  and Result tab, the Page tab and the browser file are all produced from the
  same reading of the same text.

**QL-ARC-3 The window never waits for checking.** Status: To build.
- **Acceptance:** with a checker made deliberately slow in a test, the window
  keeps answering keys, and Check reports "could not check this item" at the
  limit.

**QL-ARC-4 Learn's data lives with the family's data.** Status: To build.
- Progress, settings and earlier attempts live in the family's data folder,
  respect portable mode and the family's synced data folder, and are listed
  in the family's data-format ledger and backup inventory.
- **Acceptance:** the family's data-format and backup gates pass with Learn's
  files listed.

---

## 24. Gates

### 24.1 Family gates a new app must pass

Learn joins every family gate from its first build: no over-announcing; what
is spoken is brailled; no duplicate access keys; F1 answers everywhere, with
Learn's help catalogue and help audit added to the family's report; every menu
item shows its key; DPI awareness and no fixed pixel sizes; the dialog
contract; reachability; the network audit; Safe Mode; error codes; module
size budgets; the generated keyboard, help and settings references; the
settings vocabulary; own-version reporting; plain-text release notes; the app
icon; the data-format ledger; the backup inventory; and the family
interaction contracts.

**QL-GATE-1 Learn is green in the family's report.** Status: To build.
- **Acceptance:** the family's platform report lists Learn's help audit and
  shows every gate passing.

### 24.2 Learn's own gates

| Gate | What it does | Fails when |
|---|---|---|
| **Lesson content** | Runs every lesson's checks against its model answer, its other accepted answers, its starting text, each common mistake's samples, and a set of damaged versions made automatically (a symbol removed, a line joined, a heading level changed, a table cell dropped, and so on) | The model answer is not "done"; the starting text is "done"; a mistake's sample is not recognised as that mistake; a damaged version that should fail passes |
| **Accuracy** | Runs every claim and example in every lesson through the reader, and through GitHub's reader as a second opinion | A lesson's words and the reader disagree; the two readers disagree on something a lesson claims works "everywhere" |
| **Wording** | Applies the wording rules to every sentence a learner can see or hear | A forbidden word, an over-long spoken sentence, a key written into lesson text, a missing glossary entry |
| **Help** | The family's F1 audit over Learn's windows | A control has no authored help |
| **Keys** | Learn's keys against the editors' tables and the family's show and hide keys | A Learn-only command uses an editor key |
| **Rendering** | The specification test suites for CommonMark and GitHub's tables, task lists and strikethrough | The reader fails an example, apart from listed safety differences (raw web code is cleaned) |
| **Runners** | The fixed list of runners and the safety collections (section 21.5) | The list changes, or a safety test fails |
| **Credits** | Course credits against the third-party notices | A course credits a source the notices do not list |

**QL-GATE-2 Learn's own gates run in the build checks.** Status: To build.
- **Acceptance:** each gate in the table fails on a deliberately broken
  example and passes on the real courses.

---

## 25. Documentation and support

- **A user guide**, "Learning with QUILL Learn", written for learners and
  trainers: what Learn is, the window, checking, hints, previews, closing and
  coming back, braille and low vision, the AI tutor, privacy, and Safe Mode.
  It contains no developer material (no running from source, no installing
  tools, no build steps, no repository paths), following the family's rule
  for user guides.
- **A trainer's note**, for people who teach blind and low-vision learners:
  how a class might use Learn, the trainer setting that turns the AI tutor off,
  and how to export a completion record.
- **The generated references**: Learn's section in the keyboard reference,
  its F1 help in the help reference, and its settings in the settings
  inventory, all made from the code so they cannot drift.
- **A Course Authoring Guide**, for authors and reviewers, kept separate from
  the user guide.
- **What's New**, written as plain text, as the family publishes all notes.
- **A page on the family website** and a QuillVille listing, when Jeff says
  it may be published.
- **Support** through the family's usual email support; no web form.

**QL-DOC-1 The user guide teaches only what is bound and true.** Status: To build.
- **Acceptance:** the family's documentation key checks pass for the guide; a
  review confirms no developer content.

**QL-DOC-2 Help in every window.** Status: To build.
- **Acceptance:** F1 in every Learn window speaks the window's purpose and the
  control's help; the help reference includes Learn.

---

## 26. Testing

### 26.1 Automatic tests

Every requirement's Acceptance line is a test or a row on the hand-run sheet.
Automatic tests cover the core (courses, checking, progress, saving), the
window with a recording announcement service (what was spoken, in what tier,
and when), focus, and the gates.

### 26.2 Property and fuzz tests

Using the property-testing tool the family already uses in its tests, the
checker is given generated text of every kind (empty; very long; every
Unicode range; emoji; right-to-left text; mixed line endings; tabs and
spaces; control characters; deeply nested lists and quotes; thousands of
symbols in a row). It must always return a report within its limit, never
crash, and always say the same thing for the same text.

### 26.3 Specification tests

The CommonMark and GitHub Flavored Markdown test suites run against the reader
(the rendering gate).

### 26.4 The hand-run test sheet

| Who | Setup | Covers |
|---|---|---|
| Screen-reader users | At least two different Windows screen readers, current versions | Every scene of the prototype script; every preview; the AI windows; resume |
| Braille users | A 40-cell display, speech off; contracted and computer braille | Lessons 1.1, 1.4, 1.8 and 1.9; the Feedback pane; the Structure tab |
| Magnifier users | Windows Magnifier and one other magnifier at 300 percent | Lessons 1.2 and 1.8; focus visibility |
| High contrast users | Windows high contrast themes, light and dark | Every area |
| Keyboard-only users | No mouse | Everything |
| Learners new to Markdown | No technical background | Unit 1 alone, timed only to report, never as a target |

### 26.5 Robustness collections

Standing collections of awkward input, each run by the lesson content gate:
pasted web pages, pasted documents, binary files opened by mistake, the task
text pasted back, an answer to every other lesson, and, for program lessons,
the hostile programs in sections 15.7 and 21.5.

### 26.6 Real mistakes

The common mistakes each lesson recognises should come from real learners.
Because the family collects nothing, these are gathered only from testers and
volunteers who agree, by hand, with their writing shared knowingly and
anonymised, and added to the mistake samples. Learn never sends anything to
gather them.

**QL-TST-1 Every Acceptance line is tested.** Status: To build.
- **Acceptance:** a traceability list shows each requirement ID with its test
  or sheet row.

**QL-TST-2 Property tests over the checker.** Status: To build.
- **Acceptance:** the property tests run in the build checks with a fixed
  seed and a time limit, and pass.

**QL-TST-3 Hand-run sign-off.** Status: To build.
- **Acceptance:** the sheet in section 26.4 is completed and signed off by
  Jeff before each release.

---

## 27. Roadmap and what ships in 1.0.0

| Phase | What | Ends when |
|---|---|---|
| 1. Prototype | Unit 1, the window, checking, both previews, saving and resume (section 20) | Section 20.2 signed off |
| 2. The full Markdown course | Units 2 to 13, Review, the playground, the completion record, Recently Studied across courses | All 64 lessons pass their gates and both reviews |
| 3. AI tutor | Section 22 | QL-AI-1 to QL-AI-7 pass |
| 4. Release 1.0.0 | Installer, updates, help, guide, QuillVille listing; downloadable courses (the Markdown course among them) and add-on courses through the signed course list and Quillin courses (Q-07) | QL-CNT-2 and QL-CNT-3 pass; Jeff says publish |
| 5. Everyday courses | Accessible documents, email, GitHub for everyone, keyboard skills, screen-reader skills, writing for the web and podcasts | Each course passes its gates and reviews |
| 6. More downloadable courses | New courses published to the signed course list as they are written (the mechanism itself ships in 1.0.0, Q-07) | Each course passes its gates and reviews |
| 7. Web page tracks | HTML, accessible HTML, CSS | Each track passes its gates and reviews |
| 8. Data and simulated tools | JSON and YAML, patterns, Git and GitHub (practice repository), the command line (practice shell) | As above |
| 9. Programming tracks | JavaScript, Python, screen-reader-friendly coding | Jeff approves the safety model (section 21.5) and QL-SEC-1 to QL-SEC-6 pass |

**1.0.0** is phases 1 to 4: the complete Markdown course with the AI tutor,
and downloadable and add-on courses (Q-07, decided 2026-12-29).
The family's release rules apply: nothing is uploaded or published until Jeff
says so, and the app reports its own installed version.

---

## 28. Risks

| Risk | Effect | What reduces it |
|---|---|---|
| The in-app Page tab behaves differently with different screen readers | A preview some learners cannot use | Preview in Browser as the equal alternative; the Structure tab; hand testing with two screen readers from the first build |
| Lessons teach something a program does not do | Lost trust | The accuracy gate; two readers; the specification reviewer |
| Feedback feels like a test | Learners stop | Wording rules; "done" and "not yet"; no counts of tries; confidence-building tone reviewed by screen-reader users |
| Checks too strict, rejecting correct work | Frustration | Grade the outcome, not the typing; other accepted answers; the lesson content gate's damaged versions; real-mistake samples |
| Checks too loose, passing wrong work | False confidence | Damaged versions that must fail; mistake samples |
| Too much speech | Learners mute Learn | GATE-13; one sentence after Check; tiers (family rule 12) |
| Reviewers' time | Delay | Start reviews with Unit 1 during the prototype; a short review form |
| Licences misread | Content that cannot be shipped | The licence table; Jeff's approval of each adapted source; original writing by default |
| Running programs | A learner's computer harmed | Programs only in the later tracks; the safety model; Jeff's approval first; Safe Mode off switch |
| AI gives away answers | Less learning | Hint-first instructions; the answer-leak check; the checker decides |
| The reader is a new runtime dependency | Size and upkeep | It is already in the runtime; its add-ons are small and pure Python |
| Laptops without a Pause key | Pause and Run harder to reach | Menu items; Check also runs; keys can be changed (Q-15) |

---

## 29. Open questions for Jeff, with recommended answers

**Decisions (Jeff, 2026-12-29):** Q-01 to Q-06 take the recommended answers.
Q-07 is changed: courses are downloadable, the Markdown course included,
as well as add-on courses, in 1.0.0. Q-14 is changed: no network blocking.
Every other question (Q-08 to Q-13 and Q-15 to Q-22) takes the recommended
answer. Nothing is left open.

| ID | Question | Recommended answer |
|---|---|---|
| Q-01 | Is "QUILL Learn" the name? | Yes. It says what it is and sits with the family's names. |
| Q-02 | A separate QuillVille app, or a part of QUILL? | A separate app, built from shared parts, so it can be small and focused, while QUILL keeps its Tutorials window for learning QUILL itself. |
| Q-03 | Which Markdown reader? | The specification-following Python reader already in the runtime, with its GitHub add-ons; GitHub's reader as the accuracy gate's second opinion. |
| Q-04 | Should QUILL's preview move to the same reader? | Yes, after Learn's prototype, so a learner's page looks the same in QUILL. A separate piece of work. |
| Q-05 | May the learner see the model answer before trying? | Yes, after one Check or with a question first, never hidden; it is the learner's choice. |
| Q-06 | Is the AI tutor in 1.0.0? | Yes, as phase 3, because it is optional and reuses family parts. |
| Q-07 | Are downloaded and add-on courses in 1.0.0? | **Decided (Jeff, 2026-12-29): yes.** Courses are downloadable, the Markdown course included, as well as add-on courses. The signed course list and Quillin courses move into 1.0.0 (phase 4). |
| Q-08 | What does the completion record say? | "Completed the Markdown course in QUILL Learn", with the date and the lessons, and plainly "This is not a qualification." |
| Q-09 | May Learn play a sound when a lesson is done? | Yes, the family's task-complete sound, through the feedback setting. No celebration fanfare (the family contracts). |
| Q-10 | Heading-level tones on by default? | Off by default, offered in the orientation. Some learners love them; others find them noise. |
| Q-11 | Where does progress live, and is it in the family backup? | In the family data folder, respecting portable mode and sync; yes, in the family backup. |
| Q-12 | Should Learn be held from the release wave until the Markdown course is complete? | Yes. Release 1.0.0 only with the complete course, in a later wave. |
| Q-13 | Licences: Learn's own content, and which outside sources may be adapted? | Learn's own lessons CC BY 4.0; a course adapting CC BY-SA material is CC BY-SA 4.0; approve the Markdown Guide, GitHub Docs, the CommonMark specification, MDN, the Carpentries, the Python tutorial and Exercism's MIT data as adaptable sources; everything else is study only. |
| Q-14 | Should the programming tracks block the network at the Windows level (an "app container")? | **Decided (Jeff, 2026-12-29): no, no need to block.** The other limits stand (time, output, memory, one process, its own practice folder, Stop, off in Safe Mode). |
| Q-15 | Keys for Run and Stop in the programming tracks? | Alt+Pause for Run and Ctrl+Pause (Ctrl+Break) or Escape for Stop, with Check also running the program and a Lesson menu item for each. Revisit when the programming tracks are built. |
| Q-16 | Approve the safety model for running learners' programs (section 21.5)? | Approve it in principle now, so the design can stand; approve the build when phase 9 starts. |
| Q-17 | Does Learn give QUILL anything back in the same change? | Yes: the symbol helper in Describe Character for Markdown documents, the Typed and Result idea for QUILL's preview, and the reader (Q-04), so QUILL is never behind Learn. |
| Q-18 | Who are the first reviewers? | **Decided (Jeff, 2026-12-31): the prototype does not need three reviewers, and nobody has to be named before it starts.** Each lesson is still reviewed before release. |
| Q-19 | Is Learn translated in 1.0.0? | English only; the format is ready for translations later. |
| Q-20 | Trainer settings: how much? | One setting only for 1.0.0: turn the AI tutor off. No classroom system. |
| Q-21 | Should the tutor offer a second opinion on judgement (descriptions, link words, plain writing) in 1.0.0? | Yes, only in lessons whose author lists the qualities it may comment on, labelled as the tutor's opinion and never a score. |
| Q-22 | Should the tutor be offered automatically when a learner seems stuck? | Offered once, in the Feedback area, after no known mistake matches or three checks without progress. Never opened automatically. |

---

## 30. Requirement areas

| Area | Meaning | Section |
|---|---|---|
| QL-A11Y | Accessibility at the core | 4 |
| QL-FAM | Place in the family | 5 |
| QL-EXP | The learner experience | 6 |
| QL-UI | The main window | 7 |
| QL-KEY | Keyboard | 8 |
| QL-ED | The practice editor | 9 |
| QL-PRV | Previews | 10 |
| QL-BRL | Braille | 11 |
| QL-LV | Low vision | 11 |
| QL-RES | Close, pause and resume | 12 |
| QL-PRG | Progress, review, playground and records | 13 |
| QL-GRD | How work is checked | 14 |
| QL-FB | Feedback | 14 |
| QL-ROB | Robustness | 15 |
| QL-ACC | Accuracy and review | 16 |
| QL-CNT | Course content and format | 17 |
| QL-LIC | Licences and credits | 18 |
| QL-CUR | The Markdown course | 19 |
| QL-PRO | The prototype | 20 |
| QL-SEC | Safety for learners' programs | 21.5 |
| QL-AI | AI tutor | 22 |
| QL-ARC | How it is built | 23 |
| QL-GATE | Gates | 24 |
| QL-DOC | Documentation | 25 |
| QL-TST | Testing | 26 |

---

## 31. Appendix A: existing family pieces reused

In plain words, with the family's module names for those who will build it:

- **The editor surface** QUILL and QUILL Lite share (the rich edit document), with
  QUILL Lite's Markdown typing behaviour.
- **The preview** pieces in QUILL: the browser preview module (page building,
  browser choice, reader pages), preview safety (cleaning pages, offline
  images, the content rules) and the preview handlers in QUILL's window.
- **Structure tools**: the outline, the link inventory, table movement,
  structure announcements and Reveal Codes.
- **Checking**: the problems model (problems and reports) and QUILL's Markdown
  accessibility rules (heading jumps, picture descriptions, link words, table
  headers, plain language).
- **Tutorials**: the tutorial model, its progress store and the shared
  Tutorials window, which Learn sits beside, not inside.
- **Speech, braille and sound**: the announcement service, the action feedback
  setting, the sound events and the screen-reader watchdog.
- **Saving**: the atomic save functions and the damaged-file quarantine.
- **First task and empty states**: the family's first-task line and empty-state
  sentences.
- **Hand-offs**: opening work in QUILL or QUILL Lite.
- **Running programs**: the safe subprocess runner, the Python sandbox and the
  bundled JavaScript runtime.
- **AI**: the AI menu layout, the ChatGPT account and client, QUILL's free AI,
  own-key routes, the gateway privacy agreement and the AI error messages.
- **Distribution**: the release catalogue, QuillVille's listings, the app icon
  builder, the community library signing and the update feed's checking.
- **Rules**: the family rules and the family interaction contracts.

---

## 32. Appendix B: glossary

| Word | Meaning in this document |
|---|---|
| Accessibility check | A built-in check for writing that works for everyone: headings, picture descriptions, link words, table headers |
| Alt text | A picture's description, read by screen readers |
| Announcement service | The family's one route for speaking and brailling |
| Braille display | A device that shows text as raised dots |
| Built-in check | One of the fixed checks Learn knows; lessons choose them, never add them |
| CommonMark | The published specification for Markdown |
| Course | A set of units on one subject |
| Earcon | A short sound that means something |
| GitHub Flavored Markdown | GitHub's specification, CommonMark plus tables, task lists, strikethrough and more |
| Lesson kind | Everything Learn needs to teach one sort of writing |
| Markdown | A simple way of formatting writing with typed symbols |
| Model answer | One correct answer the lesson can show |
| Quillin | A family add-on |
| Reader | The part of Learn that reads Markdown into its structure |
| Safe Mode | The family's mode that turns off AI, add-ons and other extras |
| Screen reader | Software that speaks and brailles what is on screen |
| Specification | A published, numbered set of rules |
| Unit | A group of lessons on one topic |

---

## 33. Appendix C: sources consulted

All read on 2026-12-29.

**Specifications and expert references**
- CommonMark Spec 0.31.2: https://spec.commonmark.org/0.31.2/
- GitHub Flavored Markdown Spec 0.29-gfm: https://github.github.com/gfm/
- GitHub Docs, Basic writing and formatting syntax: https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax
- John Gruber, Markdown syntax: https://daringfireball.net/projects/markdown/syntax
- The Markdown Guide: https://www.markdownguide.org/ and its licence at https://www.markdownguide.org/about/
- W3C WAI tutorials (page structure, images, tables): https://www.w3.org/WAI/tutorials/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- Using WAI material: https://www.w3.org/WAI/about/using-wai-material/

**Teaching projects and their licences**
- freeCodeCamp: https://github.com/freeCodeCamp/freeCodeCamp (README and LICENSE.md)
- The Odin Project FAQ: https://www.theodinproject.com/faq
- MDN attribution and licensing: https://developer.mozilla.org/en-US/docs/MDN/Writing_guidelines/Attrib_copyright_license
- GitHub Docs licence: https://github.com/github/docs (LICENSE and LICENSE-CODE)
- Exercism problem specifications: https://github.com/exercism/problem-specifications (LICENSE)
- Khan Academy terms: https://www.khanacademy.org/about/tos
- Codecademy Docs: https://github.com/Codecademy/docs
- CommonMark tutorial: https://commonmark.org/help/
- Python documentation licence: https://docs.python.org/3/license.html
- Eloquent JavaScript: https://eloquentjavascript.net/
- Automate the Boring Stuff with Python: https://automatetheboringstuff.com/
- The Carpentries lesson licence: https://github.com/carpentries/lesson-example (LICENSE.md)
- Quorum: https://quorumlanguage.com/
- AccessComputing and DO-IT, University of Washington: https://www.washington.edu/doit/ and https://www.washington.edu/accesscomputing/
- American Printing House for the Blind: https://www.aph.org/
- Perkins School for the Blind: https://www.perkins.org/

**Family sources** (in the QUILL repository): the family rules, the family
interaction contracts, the tutorials model, QUILL's preview and preview safety,
the problems model and Markdown accessibility rules, the Python sandbox, the
safe subprocess runner, the JavaScript runtime notes, the ChatGPT account and
client, the AI menu layout, the community library signing, and the key tables
for QUILL, QUILL Lite and every QuillVille app.
