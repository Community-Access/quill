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

## Exact offline comparison, 2026-12-26

Both paths used the same deterministic addition project: cli.py defines
`add(a,b)` with `return a - b`; test_cli.py checks `add(2,3)==5`. The source
hash was `916d66349624948195dd57afcdd449d95359ec2024357eb8cac44a13d8edaf2d`;
the test hash was
`ca6a431fa985f535db7fcf4d86e6bb5202365a8cd24c0a09694aad40ea83cf88`.
Both received: "Fix the failing addition test. Show the change and ask before
running tests."

### QUILL direct path (actual scripted local harness)

The existing ProjectTaskRunner with OllamaToolHarness's injected,
deterministic post adapter exercised the identical files without any model
request or account. Three independent disposable runs passed their assertions:

| Scenario | Command questions | Reviews | Actual test runs | Source result |
|---|---:|---:|---|---|
| Command denied | 1 | 0 | None | Original bytes unchanged |
| Edit rejected | 2 | 1 | Fail, fail | Review saw original bytes; source unchanged |
| Edit accepted | 2 | 1 | Fail, pass | Review saw original bytes before edit; checkpoint undo restored exact original |

This verifies QUILL's direct command authorization, review before applying,
test interpretation and rollback paths for the fixture. Existing recorded
Codex protocol/fake-engine tests are separate; no claim of a live Codex
account, manual JAWS test or external provider test is made.

### Pinned official T3 Code host (actual isolated run)

Used the official [v0.1.18 Linux x64 CLI archive](https://github.com/pingdotgg/t3code/releases/tag/v0.1.18),
verified published SHA256
`f0e117ca1fd9319a6161db432f99db7f51ef26d59e1efdb5dd3001eab97f75b2`
and confirmed the executable reported v0.1.18. No package-manager install,
credentials, T3 Connect, background service or real provider was used.
The host ran in a fresh network namespace with only private loopback and clean
HOME, explicit data directory and telemetry disabled. A small deterministic
local ACP v1 command fixture had no provider SDK or network use. It emitted
two answer chunks followed by a tool permission request to run the addition
test; it could only modify the disposable source file after explicit approval.

The real official CLI created the project while the server was stopped,
started the host on private loopback, and verified the runtime record's PID.
Using the local provider with Supervised (runtime mode approval-required),
`t3 thread start --wait --json` returned exit 2/status waiting;
`t3 thread show --json` exited 0. The two chunks were assembled into one
assistant message: "I found the addition task. I will ask before running the
test." The actual ACP request was observed. No permission was approved; on
graceful shutdown the host resolved the pending request negatively, the
source SHA256 stayed identical, and the server exited 0.

This verifies **real T3 streaming, supervised pending state, and graceful
negative permission settlement/cleanup**. It does not verify a T3 accepted
test command, file edit, QUILL pre-write review, individual native T3
approval, connection-loss resume, JAWS, or braille. The test never pretended
that the synthetic agent was Codex. A separate source-only reproducibility
bundle contains the fixture, setup commands and sanitized machine-readable
evidence; no downloaded runtime, token, private state or raw server logs
are retained in the project.

### External interface assessment and user-selected path

T3 v0.1.18's documented [outside-agent OAuth MCP](https://t3.codes/docs/outside-agents)
supports explicitly scoped launch/read/wait/message/interrupt and approval
lifecycle observation. Local ACP commands are also supported:
[ACP settings](https://t3.codes/docs/providers-acp). This is stronger
evidence than the original unverified contract assumption.

But the pinned release deliberately excludes approval decisions from the
outside-client contract. Its
[orchestration MCP contract](https://github.com/pingdotgg/t3code/blob/v0.1.18/packages/contracts/src/orchestratorMcp.ts)
reports a pending approval without grant of approval rights, and its
[thread-question tool](https://github.com/pingdotgg/t3code/blob/v0.1.18/apps/server/src/mcp/toolkits/thread/tools.ts)
excludes responding to permission requests. The documented host CLI also
has no permission-response subcommand. This is a supported authorization
boundary, not a problem to bypass or a missing credential. T3's
[permission modes](https://t3.codes/docs/permission-modes) defer certain
permissions to the provider; they do not apply QUILL's own review gate.

**Evaluation disposition: stay direct / retain T3 as a design reference
for the native QUILL experience.** The actual comparison confirms the
potential of a future optional, user-selected monitor/interrupt integration
over supported OAuth MCP with a local Supervised scope. Such a path can
present accessible status and an explicit "Open in T3 to answer approval"
action; it must never imply that QUILL authorized T3 to edit. A fully
integrated edit-capable adapter requires a supported human approval
response contract, a proven review-before-write boundary in the user's
original workspace, isolated worktrees, atomic checkpoints, cancellation
and failure cleanup. New product dependencies and network egress require
separate approval. The evaluation does not enable a T3 engine adapter,
change provider behavior or establish full end-to-end native acceptance.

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
existing audited identity. Final hosted CI and native Windows verification remain outstanding; the exact
offline T3/direct comparison and its bounded limits are recorded above. The typed session ID is stable within a live model;
saved-session identity/restore integration belongs to the session-list phase.
