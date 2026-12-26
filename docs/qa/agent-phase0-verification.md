# Agent experience Phase 0 verification (#5209)

The accessible agent project (#5205) uses the 23 recorded decisions in its
section 15. Phase 0 preserves the existing Classic controls and commands in
QUILL and QUILL Lite. Task windows, AI Conversation and Ask QUILL consume one
typed conversation model per window, and future looks subscribe to that model.
The provider request/history, approval broker, review gate and engine ownership
remain unchanged. No new commands, provider dependencies or network endpoints
are introduced in this slice.

## Section 11 key audit

Checked the current baseline fcf28f77 against DEFAULT_KEYMAP, APP_KEYMAPS,
the Lite command table, the dynamic Open Recent rows and family-wide
hotkeys. The following are proposals for future phases, not new defaults:

| Verb | Existing chord / conflict | Disposition |
|---|---|---|
| Send, steer | Enter / Ctrl+Enter and Ctrl+Shift+Enter in composer; main editor Ctrl+Enter = page break, Ctrl+Shift+Enter = trim blank lines | Preserve composer scope and configured send preference. |
| Stop | Ctrl+. is Word Prediction in QUILL, Radio Stop, and Workbench Next Unread | Scope proposal to agent window only; keep existing Stop button and editor leader K. |
| Accessible View | Alt+F2 = Use My Own AI Key in editor and apps | Window-local only, per Q11; do not reassign the global command. |
| Accessibility Help | Alt+F1 = Why Unavailable; workbenches use glossary | Window-local only, per Q11; preserve ordinary F1 context help. |
| Next/previous pane | F6/Shift+F6 = next/previous region in editor, corresponding pane actions in workbenches | Preserve family verbs; future looks use same keys within their own window. |
| Waiting request | Leader Shift+W | Existing QUILL binding; Lite menu and agent window button remain available. |
| Turn Status | Leader Shift+U | **Not N**: reserved leader key collision was fixed in #5216. Preserve existing binding. |
| Repeat last result | F9 | Existing family command; use same meaning in all looks. |
| Recent ten | Alt+1..0 = editor documents, Radio favorites and workbench commands | Keep existing scoped agent-window recent-ten bindings. |
| Push to talk | Ctrl+F9 = Locked Dictation; Radio and Studio AI Watch also use it | Reuse dictation habit only in agent composer, per Q14; no global rebinding. |
| Code block list/copy, look chooser, Brief Me | No approved default in section 11 | Assign when controls exist and audit local collisions then; don't reserve global chords. |

Open Recent uses Alt+Shift+1..8 dynamically, and Alt+Shift+backslash is a
system-wide Transcribe key. AltGr-accessible punctuation remains excluded.
Existing keymap comments explain the editor's family-rule precedence; no
keymap change is needed for the Classic-only slice.

## #4450 T3 Code comparison fixture

Use a fresh disposable project, with `cli.py` defining `add(a,b)` incorrectly
and a unittest expecting `add(2,3)==5`. The existing account-free direct-path
fixture `tests/unit/core/ai/test_project_acceptance.py` already supplies these
files and a scripted tool engine. It covers read, edit, review, failure, repair,
pass, and undo. Also exercise direct Codex's recorded pinned protocol and fake
app-server through `test_codex_protocol_fixture.py` and `test_codex_engine.py`.

For native Windows QUILL and Lite Developer profiles, open the disposable
project and run the same instruction, "Fix the failing addition test. Show
the change and ask before running tests." Park the transcript caret and a
selection before streaming. Confirm each approval restores focus, review each
file/hunk, reject and rerun, then accept and run tests. Navigate to failure,
Stop on a waiting approval, and simulate host connection loss. Capture keyboard
and speech/braille output; never claim a manual JAWS result from an automated
check. The account-free model and transcript gates cover record IDs and append
behavior independently of the chosen engine.

For the same fixture using T3, pin a released host and isolate its data,
worktree, and credentials. T3's published local headless CLI supports thread
start/send/show and JSON results
([CLI reference](https://t3.codes/docs/cli)), and its source contains typed
contracts ([contracts](https://github.com/pingdotgg/t3code/tree/main/packages/contracts)).
Its documented Supervised permission mode still delegates provider-specific
command approvals; see [permission modes](https://t3.codes/docs/permission-modes).
The orchestration contract is also evolving
([design](https://github.com/pingdotgg/t3code/blob/main/docs/orchestration-v2/README.md)).
These are promising, but not proof of a supported external versioned interface
for streaming, cancellation, QUILL approval broker interception and reviewed
patches before any source file changes. Run with a fake provider and loopback
only, compare against the direct path, check cancellation/cleanup and verify
the project remains unchanged after denial. Do not start a live-account task,
add an external dependency, expose a network service, or allow T3 to bypass
QUILL review merely to complete a fixture.

**Provisional outcome: design reference only; stay direct in the current
product.** The pinned T3 host is not installed in the test environment and the
actual T3 execution is not verified. Optional user-selected adapter remains
conditional on proven stable integration and separate dependency approval.
This is an explicitly outstanding Phase 0 acceptance item, not a passed test.

## Regression gate

Run the model tests and the existing native gates:

```
pytest tests/unit/core/ai/test_conversation_model.py tests/unit/core/ai/test_hosted_chat.py
pytest tests/unit/ui/test_transcript_append_gate.py tests/unit/ui/test_agent_window.py tests/unit/ui/test_hosted_ai_chat.py
pytest tests/unit/core/ai/test_codex_protocol_fixture.py tests/unit/core/ai/test_codex_engine.py tests/unit/core/ai/test_project_acceptance.py
python -m quill.tools.platform_report
```

The native gate requires a real display; Windows hosted CI and JAWS/braille
acceptance are separate. Record actual results on the phase PR; do not close
pre-existing linked issues.

### Local verification, 2026-12-26

The focused model, hosted history, direct Codex recorded protocol and fake
engine, project acceptance, project task runner, and change-set suites passed
162 tests. The model distinguishes actual approval identities from diagnostic
event text, snapshots proposed review hunks and accepted choices without
applying files, and settles cancellations and limits truthfully. Native wx
tests cannot create an X display in the Linux checkout; the append-only
static gate passed, and the native selection/focus gates require hosted
Windows verification. The initial full scorecard passed 70 of 71 gates; the
one flagged renamed dialog construction method was restored, preserving its
existing audited identity. Final hosted CI and a real pinned T3 comparison
remain outstanding. The typed session ID is stable within a live model;
saved-session identity/restore integration belongs to the session-list phase.
