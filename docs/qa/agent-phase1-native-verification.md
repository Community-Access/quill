# Agent experience Phase 1 native adapter verification (#5211)

The shared native task and hosted conversation windows in QUILL and QUILL
Lite offer a window-local View > Agent Look chooser for Classic or Answer
List. The existing Classic transcript, composer and task lifecycle remain
the same controls and model. Existing installations retain Classic unless
the person explicitly chooses a new look. Look and Tab choices are stored
separately for each window type in the running app's own data folder.

In Answer List, Sessions lists currently open model-backed conversations in
this process, with pending requests grouped first. Messages is a stable
oldest-first list of meaningful messages and decisions, not every tool
operation. Each row has a position, speaker, and text. The adjacent native
read-only Message review field contains the selected message; select or copy
any part. A new answer must not dislodge a reader from the selected row or
interrupt an unsent draft.

Default Tab from Messages moves to the review field, Enter opens the
formatted view with native text fallback. The alternate setting puts review
on Enter and the existing composer on Tab. Shift+Tab from review returns to
Messages. C copies, B opens code blocks, Q jumps to an unresolved request, D
reviews the turn's file-change decisions (not a claim that changes applied),
and R inserts an explicit quote after any existing draft without sending it.

## Window-local key audit

Ctrl+Shift+L opens Agent Look only inside a task or hosted conversation
window: the same chord remains list-formatting in the full and Lite editors.
A conflicting customized task-insight key takes precedence and the native
View menu still offers Agent Look. Alt+F1 provides accessibility help for
the focused control; Alt+F2 opens the selected message as accessible plain
text. Neither chord is rebound at editor or family scope.

## Remaining acceptance

The offline projection stress test appends 48 routine operations and a
later answer with no list reset, selection change or rewrite of the
focused row. The native display test exercises the real panel/controller
with a preserved draft and review selection; it requires an available wx
display, and the Windows run must still pass. Run the actual Document
Task, Project Task, and default Ask paths in both products, test with
JAWS/NVDA, inspect F1 help and menu behavior, and verify persistence
through process restart and across window types.

The separate legacy full-editor WebView Ask route is not changed in this
slice: retaining its live draft and approvals takes precedence over
replacing it. The first-run look recommendation, durable session library,
additional looks, shared composer enhancements, global oldest-waiting
command integration and broader release documentation remain later work.
