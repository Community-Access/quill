# Native Agent Look practice: local newsletter only

In the native Agent window, View / Practice an Agent Look lists only the
available looks for that host. The six onboarding cards map to Terminal,
Workbench, Answer list, Document, Answer list for Talk and listen, and Guided
where supported. Classic, Outline, Changes and Braille-first also have
practice readers when available. No voice configuration or microphone is
needed to practice Talk and listen's Answer list reader.

Open a practice look. The Sample page is a fixed in-memory newsletter.
Choose Run sample request to produce two deterministic offline heading
suggestions; no provider, document, project or command is accessed. Read the
result with the selected look's genuine native reader. Use Review changes to
open the explicit sample review page. Select Community news and read both
the removed level 3 and added level 2 heading in the review text. Accept
selected applies only that hunk to the in-memory sample. The second row
automatically becomes selected; review the level 4 and proposed level 2
Coming events heading and Reject selected. Return to Sample to verify
Community news is level 2 and Coming events is still level 4. Undo sample
change restores the first heading only. Close practice discards every
sample change. No real document, settings, permissions or agent are changed.

Repeat in Full and Lite for available looks. Check keyboard focus, Control Tab,
F1, the look's actual reader, each full before/after review and resulting
selection. Pause during review disables decisions until Resume. A repeated
decision, foreign sample record or closed sample cannot apply a change.
Automated tests use the actual in-memory model and real diff; native screen
reader and physical braille verification remain separate.
