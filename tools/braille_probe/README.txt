QUILL Braille and Speech Probe
==============================

What this is
------------
A small test program for people who use a screen reader, with or without a
braille display. It shows one control at a time: an edit box, a list, a
message that interrupts you, and so on. For each one it tells you which keys
to press and then asks what you heard and what the display showed. At the end
it writes a report you send back to the QUILL team.

It exists because braille does not always follow the cursor in the QUILL apps,
and the cause differs between screen readers, displays and kinds of control.
Your answers tell us which controls work with your setup and which do not.

Nothing is sent anywhere. The report stays on your computer until you send it.

How to run it
-------------
Unzip QuillBrailleProbe-1.5.0-portable.zip anywhere, open the
QuillBrailleProbe folder and run QuillBrailleProbe.exe. Nothing is installed
and no administrator password is needed. To remove it, delete the folder.

The program is not code signed. Windows SmartScreen may say "Windows protected
your PC". Choose More info, then Run anyway.

Taking the test
---------------
1. Start your screen reader and connect your braille display first.
2. Fill in the first page: screen reader, version, display, and your settings.
3. Choose how much to test. The setup page starts on the decision set:
   15 steps, about 10 minutes, the ones we need first. The concerns set is
   every open question (about 90 minutes). The quick set, the full set and
   the sets from earlier versions are still there. You can stop at any time
   and carry on later: the program remembers where you were and what you
   typed on the setup page.
4. On each step: read the instructions, press the keys, then answer the
   questions. Every question is a list of answers, so there is little to
   type. If speech and braille were both right, press Alt+G: it gives the
   right answer to every question on the step and moves on. Alt+N is Next
   and Alt+P is Previous. Alt+I returns to the instructions. F6 jumps from
   the sample to the questions and Shift+F6 jumps into the sample. Every
   question has an answer for "did not test" and for "no braille display",
   so no step can block you.
5. On the last page choose Copy report to clipboard, or Save report.

Two things on the setup page that are new in 1.5
------------------------------------------------
- JAWS settings name (JAWS users). In this tool press JAWS Key+Q. JAWS says
  which settings are loaded. Type what it says into this field.
- Screen scaling mode. Leave it as it is for your first run. If we ask you
  to, choose another mode: the tool closes and starts again in that mode,
  and you repeat the decision set. It changes this tool only, not Windows.

Repeat Last Message
-------------------
Ctrl+Shift+R (File menu) sends the last test message again, to speech and
to the display.

The log
-------
Each run also writes a log file beside the report, named
braille-probe-log- and the date and time. It lists each key you pressed in a
sample, where the caret went, each message the tool sent and how, and your
answers. It holds nothing you typed outside this tool. Please send it with
the report: it lets us see what happened without asking you to repeat a step.

About this folder
-----------------
braille.md, in this folder, is the plan these steps decide. You do not need
to read it to take the test. Its section "Concern to step map" says what
each step is for.

The JAWS braille setting (JAWS users only)
------------------------------------------
The setup page can install a JAWS setting for this tool. It is a diagnostic
from earlier rounds, not a fix, and none of the new test sets needs it.
Please leave it alone unless we ask. If you installed one before, choose
Remove on the setup page first, then close the tool and open it again. It is
also removed by deleting QuillBrailleProbe.jss, .jsb and .jcf from your JAWS
settings folder. Nothing else in JAWS is changed.

Sending the report
------------------
Paste the report into an email or a GitHub issue, or attach the saved file.
Reports are saved in your Documents folder, in "QUILL Braille Probe".

The report ends with a section called Decisions: what your answers settle,
worked out by the tool.

The report holds your answers, the name and version of your screen reader and
display as you typed them, your Windows version, and technical facts about
each control. It holds no documents, no file names and no account details.

For the QUILL team
------------------
Source: tools\braille_probe in the QUILL repository.
  braille_probe.py       the wizard and the report
  scenarios_standard.py  stock controls in every style the apps use
  quill_cases.py         QUILL's own wrapped controls, built from QUILL code
  scenarios_v15.py, scenarios_v15b.py   the 1.5 steps (B, K, X, H, R, P, Z)
  surfaces\              the four candidate editor surfaces
  checks.py              the fixed-choice questions
  decisions.py           answers in, verdicts out; also prints the concern map
  probelog.py            the session log
  bridges.py             every way an app can speak or braille a message
  jaws_setting.py        the optional JAWS setting the setup page can install
  build.ps1              builds the portable zip
Run from source:  python braille_probe.py
Check every step builds:  python braille_probe.py --selftest out.txt
Unit tests:  python -m pytest tests
What each step's result decides is tracked in braille.md at the repository root.
