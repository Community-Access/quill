# The ChatGPT tasks live check

**Status:** written 2026-12-25. This is a hidden test route, off for everyone.
This page is how to run the one check that needs a real ChatGPT sign-in, and
how to read the answer.

## What the check answers

Codex tasks are paused (see `codex-g3-live-check.md`). This route runs Do a
Document Task on My ChatGPT plan without Codex at all. QUILL runs its own tool
loop, the one Ollama practice mode already uses, and sends QUILL's tools to
OpenAI as plain function tools. Every tool call still goes through QUILL's
approvals, the activity log and Review AI Changes.

The question is whether OpenAI accepts this on a real plan: does the model
call QUILL's tool, and does the request come back completed?

The route follows OpenAI's rules for plan requests from other apps. Each
request has `store` off and `stream` on. It sends the whole conversation every
time, puts the instructions in `instructions`, and offers function tools only.
Requests are sent only while a task you started is running, and a task is
never repeated.

## Before you start

- You need a ChatGPT plan you are willing to use for testing. The task is a
  few requests on it.
- You run QUILL from the source folder, `C:\QUILL`.

## Step 1: turn the route on for one session

The switch is a setting called `QUILL_CHATGPT_TASKS_LIVE_CHECK`. It lasts only
as long as the PowerShell window you set it in.

1. Close QUILL.
2. Open PowerShell. Press Windows, type PowerShell, and press Enter.
3. Type these three lines, pressing Enter after each:

   ```powershell
   $env:QUILL_CHATGPT_TASKS_LIVE_CHECK = "1"
   cd C:\QUILL
   python -m quill
   ```

QUILL starts. Leave the PowerShell window open while you test.

To start the log with a clean slate, close QUILL first and rename `quill.log`
in `%APPDATA%\Quill\logs` to `quill-before-check.log`. QUILL makes a new one
when it starts.

## Step 2: run the task

1. In QUILL, press Ctrl+4 for Choose Your AI.
2. Go to My ChatGPT plan. Sign in to your ChatGPT plan if it asks. Press Use
   This, then close Choose Your AI. It uses the same model as Ask on My
   ChatGPT plan.
3. Press Ctrl+N for a new document. Type these three lines:

   ```text
   Shopping list
   Apples
   Bread
   ```

4. Press Ctrl+3 for Do a Document Task. Type this task exactly, then press
   Enter:

   ```text
   Read this document with your tool and tell me how many lines it has. Do not change anything.
   ```

5. Answer any approval QUILL asks. Allow reading the document.
6. Wait until the task says it finished, or failed.
7. Close QUILL, so the last log lines are written.

If Ctrl+3 says agent tasks need a connection that runs tasks, the switch was
not set in the PowerShell window QUILL was started from. Go back to step 1.

## Step 3: read the log

In the same PowerShell window, type this line, then press Enter:

```powershell
Select-String -Path "$env:APPDATA\Quill\logs\quill.log" -Pattern "ChatGPT tasks:" | ForEach-Object Line
```

It reads out only the lines for this check. They never contain your sign-in,
the task you typed or the document's text. If you moved QUILL's data folder,
use the `logs` folder inside it instead.

The first two lines say which model was used and which tools were offered:

```text
ChatGPT tasks: model gpt-6.
ChatGPT tasks: function tools offered: doc_read_outline, doc_read_section, doc_read_document, ...
```

The model you see is the one chosen for My ChatGPT plan. The tool list is
longer than shown here, and its order may differ. Every name should start
`doc_`: those are QUILL's own tools, and no other kind is ever offered.

There are four kinds of answer after that.

### Answer A: QUILL's tool is called and the turn completes

```text
ChatGPT tasks: tool call doc_read_document, call id call_abc123.
ChatGPT tasks: turn ended (completed); QUILL tool calls in this turn: 1.
```

The tool name may differ, and the count may be more than 1. The task window
says the document has three lines. **The route works on a real plan.**

### Answer B: the turn completes with no tool call

```text
ChatGPT tasks: turn ended (completed); QUILL tool calls in this turn: 0.
```

OpenAI accepted the tools, but the model answered without calling one. Run
the task once more. If it happens again, the route works but this model does
not use tools; try another model for My ChatGPT plan in Choose Your AI.

### Answer C: OpenAI refused the request

A line names OpenAI's own code, then the turn ends with an error:

```text
ChatGPT tasks: OpenAI error subscription_sharing_unsupported_capability; error.param: tools.
ChatGPT tasks: turn ended (error, QUILL-AI-CHATGPT-UNSUPPORTED); QUILL tool calls in this turn: 0.
```

- `subscription_sharing_unsupported_capability`: the plan does not take
  something in the request. `error.param` names the part, such as `tools`.
  Record it; that is what to change.
- `subscription_sharing_route_not_supported`: OpenAI does not take plan
  requests of this kind from other apps. **The route is not allowed.**
- `subscription_sharing_usage_limit_exceeded`: your plan's usage limit is
  reached. The task pauses with the limit sound, and QUILL says it cannot
  tell when the limit resets. Try again after it resets; this says nothing
  about the route.

### Answer D: no `ChatGPT tasks:` lines at all

The route did not run. Either the switch was not set (see the end of step 2),
or the task stopped before its first request, for example because the model
chosen for My ChatGPT plan is not one your plan lists. The task window says
which.

A line ending `turn ended (stopped)` means Stop was pressed during the task.

## Step 4: turn the route off again

Close QUILL and close the PowerShell window. The switch goes with it. Nothing
was saved, so the next start is exactly as before.

## Where each piece lives

| What | Where |
| --- | --- |
| The switch | `quill/core/ai/chatgpt_tasks_live.py` |
| The request, the parse and the log lines | `quill/core/ai/harness/chatgpt_tools.py` |
| The loop it shares with Ollama practice mode | `quill/core/ai/harness/loop_session.py` |
| The claim that depends on the switch | `quill/core/ai/connection_caps.py` |
| Where the task engine is chosen | `quill/ui/hosted_ai_copilot_route.py` |
| The tests, all offline | `tests/unit/core/ai/test_chatgpt_tasks_live.py` |
