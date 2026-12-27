# Return to Open Idle Task

The native View menu of an editor-owned agent task offers **Return to Open Idle
Task**. Unlike Sessions Enter, it is available in Classic as well as the
other looks, limits choices to actual visible idle task windows registered to
the same application owner, and returns to the same last live child control
rather than forcing the conversation reader. The existing draft, caret and
selection are not reset.

Choose another idle task in the native chooser. Cancel does nothing; OK
explicitly returns to the existing window and control only if the registered
owner, task/model, native runner/approval/bridge identity, both source and
target revisions and idle state are still exact. Active or pending tasks,
held instructions, queued messages, pending reviews, modal windows,
Presenting, closed/released windows, minimized or hidden windows and stale
controls are not eligible. There is no automatic focus, provider request,
new task, file mutation or request settlement.

Verify with two open idle task windows of one editor owner. Type an unsent
draft and set its caret/selection, return to the other task, and choose the
first from View. It must be exactly the existing frame and prior focused
control with the same draft/selection. Repeat with a focused reading field.
Cancel, change an offered task or open a modal during selection; no return to
a stale or unsafe task may occur. Windows native screen-reader/focus and
integrated generated reference/inventory checks are required.

## Why true detach is not enabled

The application AgentHost owns already-prepared TaskManager operations and
the actual conversation model, but native AgentWindow/ProjectTaskWindow
still owns runner emission, approval and document/app/project presentation
callbacks, completion and focus/event handlers. Close explicitly stops work;
destroying a window releases the actual controller and its callbacks. Keeping
a hidden window alive would not be a genuine detach and could leave modal
permissions or a suspended worker attached to obsolete controls.

A safe future detach requires moving those actual callbacks and all pending
presentation authority to a durable application-owned task controller before
any UI is destroyed; reattachment must use the exact same pending broker and
model/runner identity, with no duplicate work or task restart. This increment
does not claim any of that capability, or reopening a stopped/closed task
from disk.
