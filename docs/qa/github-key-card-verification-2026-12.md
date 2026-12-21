# GitHub Workbench key card: verification record (GH-R-115, tracker #4719 row #2217)

Help > Make a Key Card... (`Alt+Shift+F2`) in the GitHub Workbench writes the print card and the braille-ready text file from the window's own key table. QUILL and QUILL Lite open the same Workbench window, so both reach the one command.

## What is recorded here

This page separates what a test proves from what only a person with a screen reader, a braille display or a talking-book player can prove. Nothing below is marked passed that was not run.

### Automated evidence (run 2026-12-21, Windows, Python 3.14)

| Check | Test | Result |
| --- | --- | --- |
| The command is a Help menu row on `Alt+Shift+F2` and a registered verb | `tests/unit/ui/test_github_workbench_key_card.py::test_the_command_is_a_menu_row_with_a_key_and_a_verb` | Passed |
| It writes both files beside the chosen name and says the folder and both names | `::test_it_writes_the_print_card_and_the_braille_file_and_says_where` | Passed |
| Cancel writes nothing and says nothing | `::test_cancel_writes_nothing` | Passed |
| An unwritable place is said, not raised | `::test_a_folder_that_cannot_be_written_is_said_not_raised` | Passed |
| The committed cards equal what the generator writes, so a card cannot teach a key the window lacks | `tests/unit/tools/test_github_key_card.py` | Passed |
| Every Workbench key is on both cards; the braille file fits 40 cells by 25 lines and is plain ASCII | `tests/unit/tools/test_github_key_card.py` | Passed |
| The print card is accessible HTML (lang, title, main landmark, captions, column headers) | `tests/unit/tools/test_github_key_card.py::test_the_print_card_is_accessible_html` | Passed |

### Still needs a person (not run)

Record each line as Passed, Failed or Not tried, with the product and version, when it is done.

1. NVDA and JAWS: open Help, find Make a Key Card..., press Enter. The Save As box names its purpose, the file name is read, and after Save the spoken result gives the folder and both file names.
2. The same with the menu closed, using `Alt+Shift+F2` only.
3. Open the saved web page in a browser with a screen reader: each menu is a heading, each table reads with its caption and its Key and What it does column headers.
4. Open the braille-ready text in QUILL's Braille Mode and on a 40-cell display: no line is cut, and a page ends at the form feed.
5. Emboss or preview the braille file with a translator, if one is to hand.
6. Open the web page in QUILL, Save As a Word document and check headings and tables survive; export a DAISY 2.02 text-only book and open it in a hardware or software DAISY player.

## Word, DAISY and audio editions

- **Word and DAISY:** QUILL makes both from the card itself (open the web page, then Save As for Word, or the DAISY export). They are documented in the Workbench guide, chapter 12, so they hold the same keys as the window. No separate generator was added, because a second one would be a second place for the keys to drift.
- **Recorded audio:** not produced. Nothing in QUILL records a spoken edition of the card, and a recording goes out of date the first time a key changes. The card's keys are heard through Help > Key Describer and the spoken tour. If a recorded edition is wanted, it is a human recording made from a card generated at release time, and belongs to the release docs pass.
