# Quill Inkwell screen-reader and input test matrix

This matrix records whether an abbreviation typed in each program, with each
screen reader and from each way of typing, expands and arrives exactly. It is
the record that IW-SR-2, IW-SR-3 and IW-TXT-5 in the Inkwell PRD ask for. No
cell has been run yet: every result below is "Not yet run" until the owner
records it.

## How to run one cell

1. Start the screen reader named in the row, then Quill Inkwell.
2. Make an abbreviation `zzt` that expands to
   `Inkwell test: Quick brown fox, 12345, café.`
3. In the program, put the cursor in an empty text field. First press your Test
   Expansion key, or choose Abbreviations > Test Expansion Here. Write down what
   Inkwell says: passed, failed, cannot tell, or not tested.
4. Then type `zzt` and a space. Write down whether it expanded, whether the
   text is exact, and what the screen reader said while it was typed.
5. Record the result as **Pass**, **Fail: what happened**, or **Cannot tell**
   (the program cannot be read back). Add the date and the versions of
   Windows, the screen reader and the program.

A cell that fails with the default method (real keys) is run again with the
Unicode method. If that passes, the program gets a row in Inkwell's typing
method table, and the cell records which method passed.

## Screen readers

| Row | Screen reader and setting |
| --- | --- |
| N1 | NVDA, "Handle keys from other applications" on (the default) |
| N2 | NVDA, "Handle keys from other applications" off |
| J1 | JAWS, default settings |
| R1 | Narrator, default settings |
| X1 | No screen reader |

## Programs, by screen reader

Each cell is the result for that program with that screen reader.

| Program | N1 | N2 | J1 | R1 | X1 |
| --- | --- | --- | --- | --- | --- |
| Word | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Outlook, new message | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Chrome, a web form | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Edge, a web form | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Firefox, a web form | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Teams, a chat message | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Slack, a message | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Notepad | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| Windows Terminal | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| An Electron app, such as Visual Studio Code | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |
| A Java app | Not yet run | Not yet run | Not yet run | Not yet run | Not yet run |

## Ways of typing (IW-SR-3 and IW-TXT-5)

Run these in Notepad and in Word with the screen reader named.

| Row | Way of typing | Screen reader | Notepad | Word |
| --- | --- | --- | --- | --- |
| B1 | Braille keyboard on a braille display, through NVDA | NVDA | Not yet run | Not yet run |
| B2 | Braille keyboard on a braille display, through JAWS | JAWS | Not yet run | Not yet run |
| D1 | Windows voice typing (Windows+H) | NVDA | Not yet run | Not yet run |
| D2 | Dictation in another program, such as Dragon | JAWS | Not yet run | Not yet run |
| D3 | QUILL Transcribe dictation | NVDA | Not yet run | Not yet run |
| K1 | Windows On-Screen Keyboard (osk.exe) | No screen reader | Not yet run | Not yet run |
| K2 | Touch keyboard | Narrator | Not yet run | Not yet run |
| K3 | An AAC or switch program, such as Grid 3 | No screen reader | Not yet run | Not yet run |

What to expect before running: Inkwell watches keys at the Windows level, so it
sees a key that another program presses on your behalf as well as one you
press, including a character sent as a Unicode keystroke rather than a key
(handled since 2026-12-28; before that, such characters never expanded). A
braille keyboard typed through NVDA or JAWS, the On-Screen Keyboard and most
switch programs send keys one of these two ways. Dictation often inserts a whole
phrase at once without pressing keys; then the abbreviation does not expand as
you speak, and the Expand Word key expands it afterwards. The matrix confirms
or corrects each of these.

## Results so far

None recorded. Typing with real keys rather than Unicode keystrokes is the
default for every screen reader. It is the only method with a field result:
JAWS announced each Unicode keystroke as a key of its own (2026-10-12).
