# Verifying agent tasks on My ChatGPT plan

**Status:** written 2026-12-25. The route is on for everyone in QUILL 1.0 and
QUILL Lite 2.0. It began behind a hidden switch for a live check; the owner
turned it on for everyone the same day, so the switch is gone. This note says
how the route works, how to verify it on a real plan, and how to read the log.

## What the route is

Do a Document Task, Do a Project Task and every app's own AI task run on My
ChatGPT plan without Codex. QUILL runs its own tool loop, the one Ollama
practice mode uses, and sends QUILL's tools to OpenAI as function tools. Every
tool call still goes through QUILL's approvals, the activity log and Review
AI Changes.

The route follows OpenAI's rules for plan requests from other apps (the terms
read on 2026-12-25 are recorded in `docs/design/ai-platform-facts.md`). Each
request has `store` off and `stream` on. It sends the whole conversation every
time, puts the instructions in `instructions`, and offers function tools only.
Requests are sent only while a task the person started is running, and a task
is never repeated.

## Verifying it on a real plan

You need a ChatGPT plan you are willing to use for testing. The task is a few
requests on it.

1. Start QUILL. To start the log with a clean slate first, close QUILL and
   rename `quill.log` in `%APPDATA%\Quill\logs` to `quill-before-check.log`.
2. Press Ctrl+4 for Choose Your AI. Go to My ChatGPT plan and sign in if it
   asks. Its About line says "Agent tasks: yes." Press Use This, then close
   Choose Your AI.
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
6. Wait until the task says it finished, or failed, then close QUILL so the
   last log lines are written.

The same steps work in QUILL Lite.

## Reading the log

In PowerShell, type this line, then press Enter:

```powershell
Select-String -Path "$env:APPDATA\Quill\logs\quill.log" -Pattern "ChatGPT tasks:" | ForEach-Object Line
```

The lines never contain the sign-in, the task you typed or the document's
text. If the data folder was moved, use the `logs` folder inside it instead.

The first two lines say which model was used and which tools were offered:

```text
ChatGPT tasks: model gpt-6.
ChatGPT tasks: function tools offered: doc_read_outline, doc_read_section, doc_read_document, ...
```

The model is the one chosen for My ChatGPT plan. The tool list is longer than
shown here, and its order may differ. Every name starts `doc_` in a document
task and `project_` in a project task: those are QUILL's own tools, and no
other kind is ever offered.

### It works: a tool call, then a completed turn

```text
ChatGPT tasks: tool call doc_read_document, call id call_abc123.
ChatGPT tasks: turn ended (completed); QUILL tool calls in this turn: 1.
```

The tool name may differ, and the count may be more than 1. The task window
says the document has three lines.

### A completed turn with no tool call

```text
ChatGPT tasks: turn ended (completed); QUILL tool calls in this turn: 0.
```

OpenAI accepted the tools, but the model answered without calling one. Run
the task once more. If it happens again, try another model for My ChatGPT plan
in Choose Your AI.

### OpenAI refused the request

A line names OpenAI's own code, then the turn ends with an error:

```text
ChatGPT tasks: OpenAI error subscription_sharing_unsupported_capability; error.param: tools.
ChatGPT tasks: turn ended (error, QUILL-AI-CHATGPT-UNSUPPORTED); QUILL tool calls in this turn: 0.
```

- `subscription_sharing_unsupported_capability`: the plan does not take
  something in the request. `error.param` names the part, such as `tools`;
  that is what to change. File it as a bug with the line.
- `subscription_sharing_route_not_supported`: OpenAI refused plan requests
  of this kind from other apps. File it at once: the route is refused for
  everyone.
- `subscription_sharing_usage_limit_exceeded`: the plan's usage limit is
  reached. The task pauses with the limit sound, and QUILL says it cannot
  tell when the limit resets. This says nothing about the route.

### No `ChatGPT tasks:` lines at all

The task stopped before its first request, for example because the model
chosen for My ChatGPT plan is not one the plan lists. The task window says
which.

A line ending `turn ended (stopped)` means Stop was pressed during the task.

## Where each piece lives

| What | Where |
| --- | --- |
| The request, the parse and the log lines | `quill/core/ai/harness/chatgpt_tools.py` |
| The loop it shares with Ollama practice mode | `quill/core/ai/harness/loop_session.py` |
| The plan's claim that it runs tasks | `quill/core/ai/connection_caps.py` |
| Where the task engine is chosen | `quill/ui/hosted_ai_copilot_route.py` |
| The tests, all offline | `tests/unit/core/ai/test_chatgpt_plan_tasks.py`, `tests/unit/apps/test_lite_task.py` |
