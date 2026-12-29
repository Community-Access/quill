"""Quill Inkwell's tools for the text in any program (IW-SPELL, IW-SEL, IW-WRITE, IW-CMD).

The rules, wx-free and strict-typed; the windows are in ``quill/apps/inkwell_tools*``
and the reading of other programs is in ``quill/platform/windows/selection_text.py``.

* :mod:`.settings` -- what these tools keep: the Inkwell key and its letters,
  Alt-code favourites, recent and favourite symbols, saved prompts, the notes
  for each program and Table Capture's separator.
* :mod:`.text_tools` -- change case and the counts, on any text.
* :mod:`.alt_codes` -- a character from its Alt code, and your own codes.
* :mod:`.word_info` -- the word before the cursor: its letters, the phonetic
  alphabet, syllables, senses, synonyms and opposites.
* :mod:`.symbols` -- every emoji and symbol, found by name.
* :mod:`.prefix` -- the optional Inkwell key and the letters after it.
* :mod:`.change_review` -- an AI's changes, word by word, to accept or reject.
* :mod:`.ai_presets` -- the AI presets for a selection, and saved prompts.
* :mod:`.how_to` -- "Ask Inkwell how to": answers from the user guide.
* :mod:`.tables` -- a captured table as plain text, with your separator.
* :mod:`.notes` -- Quick Note's file names and folder.
"""
