# Spike: questions and forms an engine asks in the middle of a task

Status: spike finished 2026-12-25 (issue #2546). It came from `kelly.md` item 35
and `codex.md` 2B.8, "Accessible interaction".

**Decision, 2026-12-25: a form QUILL cannot show is declined at once, and the
person is told so in one plain sentence.** QUILL does not open a window that
offers only Decline or Answer Later for it. The reasons are in "Why decline
without asking" below.

## The question

An agent engine can stop in the middle of a turn and ask the person something.
A question a screen reader can read and answer is fine. A form that cannot be
shown to a screen reader is a trap: the task waits and the person does not
know why. What do GitHub Copilot's and Codex's questions become in QUILL
today, and what should happen to a form QUILL cannot show?

## How to read this note

Every claim is marked:

- **Verified (ran)**: a test in the tree runs it. The test is named.
- **Verified (read)**: read in QUILL's source.
- **Not checked**: needs the real engine, which this spike did not run.

No engine binary and no account was used. The Codex half runs against the
hand-written fake app-server (`tests/unit/core/ai/codex_fake_app_server.py`).

## Short answer

1. **GitHub Copilot's questions are native dialogs.** A question with choices
   opens a standard single-choice list. A question without choices opens a
   standard text box. Both go through `show_modal_dialog`.
2. **Codex's two question shapes are never shown.** An MCP-style elicitation
   form is declined. A list of questions with options is answered "not
   offered". In both cases the task goes on.
3. **The person now hears a plain sentence**, once in a turn: "Codex asked a
   question with a form QUILL cannot show yet. QUILL declined it, and the task
   goes on without that answer." Before this spike the transcript showed the
   engine's own method name, and nothing was spoken.
4. **Forms are not supported, so there are no required fields or limits to
   speak.** That part of the issue does not apply until a form window exists.

## What each engine sends, and what QUILL does

### GitHub Copilot: a question, some choices, and whether typing is allowed

Copilot's SDK calls `on_user_input_request` with a question, a list of choice
strings, and a flag saying whether a typed answer is allowed
(`quill/ai_packs/copilot_tool_session.py`, `_on_user_input_request`).
**Verified (read).**

- The window that shows it is `quill/ui/agent_window_questions.py`. With
  choices it is a `wx.SingleChoiceDialog`, with an extra row "Enter a different
  answer" when typing is allowed. Without choices it is a `wx.TextEntryDialog`.
  The title names who is asking, for example "GitHub Copilot needs your
  answer". Focus goes back to where it was. **Verified (ran):**
  `tests/unit/ui/test_agent_window.py`,
  `test_user_input_choice_uses_labeled_native_prompt_and_restores_focus`.
- Cancel is never turned into a guess. The engine is told "The user chose not
  to answer." **Verified (ran):** `tests/unit/core/ai/test_copilot_tool_session.py`,
  `test_cancelling_user_input_is_explicit_and_never_becomes_a_guess`.
- A request with no question, with choices that are not text, or with a flag
  that is not true or false is refused with an error. **Verified (ran):**
  `test_user_input_rejects_malformed_requests`.
- A task with no window to ask in fails with a clear error instead of
  answering for the person. **Verified (ran):**
  `test_user_input_fails_explicitly_when_no_interaction_bridge_exists`.

This shape has one field and no schema. There is nothing in it that QUILL
cannot show, so there is nothing to decline.

### Codex: two shapes, neither shown

The Codex app-server can send two requests that ask the person something
(`quill/core/ai/codex_app_server.py` lists the server's requests).
**Verified (read).**

| Request | What it is | What QUILL answers |
| --- | --- | --- |
| `mcpServer/elicitation/request` | A connected tool server asks for a form to be filled in. The form is described by a schema: fields, types, which are required, length limits. | `{"action": "decline"}` |
| `item/tool/requestUserInput` | The engine asks one or more questions, each with a list of options. | A "method not found" error with the words "QUILL does not offer this." |

Both are handled in `quill/core/ai/harness/codex.py`, `_on_request`. Both are
written to the activity log as an engine defect with the method name, and both
put the same plain sentence in the transcript. **Verified (ran):**
`tests/unit/core/ai/test_engine_form_questions.py`. That file spells out both
method names, so a rename fails a test.

**The question list can really arrive.** Run offline against the pinned
binary on 2026-12-25 (`scripts/record_codex_protocol.py`, issue #2570), the
binary offered the model a `request_user_input` function in every thread, with
QUILL's switches as they are. So a model can ask this way today, and the
plain sentence is what the person gets. **Verified (ran).** The elicitation
form still needs a connected tool server, and QUILL connects none.

**Not checked:** the exact fields the pinned binary puts in either request, and
what the model does after a decline. The fake sends a reasonable form, and
QUILL reads none of its fields.

## Why decline without asking

The issue suggested a window that says the form cannot be shown and offers
only Decline or Answer Later. QUILL declines at once instead. Four reasons:

1. **The form should never arrive.** QUILL starts every Codex thread with
   Codex's apps, plugins and MCP apps turned off, and offers the model only
   QUILL's own tools (`DISABLED_FEATURES` in `codex_app_server.py`). A form
   from a connected tool server means a server QUILL did not connect. That is
   a fault to log, not a question to put to the person.
2. **A window with one real choice is an interruption with no decision in
   it.** The person would stop, read, and press the only button that does
   anything.
3. **Answer Later would have nothing to come back to.** The approval window's
   "answer later" works because the same question can be opened again and
   answered. With no form window, later is the same as never, and the turn
   would wait the whole time.
4. **A refusal that says why is not a trap.** The person hears what happened
   and that the task went on. They can then tell the engine the answer in
   their own words as a follow-up.

## What the person hears and reads

- **Sentence:** "Codex asked a question with a form QUILL cannot show yet.
  QUILL declined it, and the task goes on without that answer."
  (`form_declined` in `quill/core/ai/agent_task_words.py`.)
- **Tier:** worth knowing. Not "needs you", because nothing waits on the
  person.
- **How often:** written to the transcript each time; spoken at most once in a
  turn, in every narration mode, through the task window's announcement hook,
  so it is brailled as well.
- **No key is named** in it. `tests/unit/core/ai/test_no_keys_in_spoken_results.py`
  runs it as a sample.
- **The raw record** stays in the activity log: "Codex sent
  mcpServer/elicitation/request, which QUILL never allows; declined."

## What is still open

- **Codex's question list could be shown.** `item/tool/requestUserInput` is
  close to Copilot's shape: a question and some options. It could use the same
  two native dialogs, one question at a time. That needs the pinned binary to
  confirm the request and answer shapes first, because a wrong answer shape is
  worse than a refusal. It is not built.
- **A real form window.** If QUILL ever connects tool servers for an engine,
  elicitation forms become legitimate. Then each field needs a labelled native
  control, required fields and limits spoken as part of the field's name or
  help, and Decline and Answer Later as real choices. Until then the decline
  stands.
- **A screen-reader pass** on the spoken sentence with NVDA, JAWS and
  Narrator, against a real Codex turn that triggers it. With Codex's tool
  servers off this is hard to trigger on purpose; the fake is the only source
  today.

## What would change this decision

Any one of these reopens it:

- QUILL starts connecting MCP tool servers to an engine.
- An engine starts using elicitation for its own built-in questions.
- The activity log shows these declines happening in real use.
