# Agent Phase 1 follow-on verification

This follow-on adds saved conversation navigation, shared oldest-waiting routing, a native read-only Answer List for legacy Ask, and Plan First in the document, project, Radio and Cast task windows.

## Saved conversations and waiting decisions

In QUILL and QUILL Lite, open an AI Conversation or Ask window and choose Answer List from Agent Look. Navigate to Sessions. Existing saved conversations are listed from the application's own local store, read in the background so typing and review remain responsive. Open conversations take precedence over their saved copies. Press Enter on a saved row to reopen it using the existing conversation loader. If a reply is still running or an unsent draft is present, the row does not replace it. Finish or clear the draft first. A removed saved conversation is reported rather than opened by stale row number.

The editor's Answer Waiting Request command now selects the actual oldest unresolved request across the live broker queues rather than the first window. It opens the existing Activity row and never answers a request. The row stays where it was after the decision.

Legacy full-editor Ask retains its original WebView or fallback composer. Its **Answer List Review** button opens a native, read-only projection of the same conversation model, with Messages, a full review field, formatted/text review, and Close. It does not rebuild the WebView, replace the draft, or silently switch engines. The original Message List remains available. This is a review surface, not a complete legacy composer/look replacement. Native embedded WebView keyboard/focus behavior still needs Windows verification.

## Plan First

Open Do a Document Task or Do a Project Task in either editor. For a document task, choose Plan First on the task's checkbox or local Task menu, enter an instruction and Send. A first ordinary project task does the same read-only stage even with Plan First unchecked, unless Coach mode is on. Until an exact plan has been explicitly approved and started, subsequent ordinary instructions remain read-only. The Plan First checkbox requests another plan review on a later turn. This stage uses the existing permission broker tightened to allow only read/search tools, no document or project mutations, no commands and no vendor tools. Coach mode is separate and cannot be used to silently authorize an execution.

When the plan is ready, its actual text remains in the conversation. A real pending decision appears in Agent Activity and the shared oldest-waiting route. Review Plan opens the editable, read-only-task review with these explicit choices:

- **Approve and Start:** the exact reviewed text is sent as a new supervised task, still subject to normal permission checks, per-action approval, and existing review. No task-wide tool grant follows from approving the plan.
- **Approve, Don't Start:** keep the text without starting any worker.
- **Keep Planning:** send the edited plan and optional clarification as another strictly read-only planning turn.
- **Answer Later / Escape:** leave the review pending. Stop dismisses the review without execution.

Reading, editing, pressing Enter in the plan text or opening the review doesn't authorize execution. The ordinary screen-reader status and pending queue describe the stage. An unsent draft is preserved during review, and queued messages remain waiting across the protected plan/execution boundary instead of launching another task automatically. If the provider pauses an approved turn, resuming goes through read-only planning and a new explicit review instead of reusing its approval token.

Radio's **Find and Record** and Cast's **Find and Follow** expose the same Plan First controls. Planning is restricted to explicitly audited local reads: Radio favorites, recent songs and recording schedules; Cast followed podcasts and their already available episode lists. No directory or feed requests, playback, recordings, queue changes, following, folder changes, automatic context callbacks or vendor tools are offered during this stage. An approved execution creates a fresh supervised tool session, rechecks current app information and still asks before each protected action. Temporary IDs from planning must not be reused to identify a station, podcast or episode. Studio's preflight and mixer task does not yet offer this option. On a later ordinary project turn after the initial reviewed start, an informational plan message is not another approval; normal tool permissions still apply. The optional Plan First control requests a new protected review. The full project/task session resume, legacy WebView look parity, and atomic Restore to Before Turn are outside this verified follow-on.

## Verification

Core and fake-worker host tests exercise the actual document/project and Radio/Cast registries, the real shared project task factory in both editors, initial ordinary pre-action review, one-time edited review authorization, read-only broker floor, Guided supervised policy prerequisite, draft retention, saved identity revalidation, global oldest pending broker ordering and protected queued-message behavior. No live AI service, microphone or cloud account was invoked.

The Windows native suites must run before claiming native accessibility/packaging success. In this checkout, real wx display tests cannot initialize the X display; an isolated virtual display also failed to establish local sockets. Native test cases remain present for Windows CI, not falsely reported as passing.
