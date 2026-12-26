# The Codex live check (gate G3)

**Status:** written 2026-12-25 for issue #2570. Codex is paused in this
version. This page is how to run the one check that needs a real ChatGPT
sign-in, how to read the answer, and what to do next.

## What the check answers

Gate G3 says the model must be offered QUILL's own tools, such as the one that
reads the document. Offline, the pinned Codex program (`rust-v0.166.0`) did
not offer them by name. It offered its own tool, `exec`, which runs a small
script, and listed QUILL's tools only inside it. `exec` needs a helper
program, `codex-code-mode-host.exe`, which QUILL does not ship. So `exec`
failed, and the model could not reach QUILL's tools at all.

The one open question is whether a real ChatGPT plan changes that. This check
answers it with one short task.

## What the offline work already found

Read this first. It says what result to expect.

1. **The choice is made from the model's own details, not from a switch.**
   The Codex program keeps a list of models, and each one carries a "tool
   mode". Every model on its list is marked "code mode only", except the
   older `gpt-5.5`. The `features.code_mode` switches only matter for a model
   with no tool mode, which is why turning them off changed nothing.
2. **"Code mode only" never falls back.** When the helper is missing, the
   program falls back to plain tools only for "code mode", not for "code mode
   only". It says "Code mode will fail closed" in a warning instead.
3. **QUILL's setup never asks OpenAI for the model list.** In every offline
   run the program made no request for a model list. It used the list built
   into it. QUILL's connection is set up as its own provider, so a real plan
   very likely gets the same built-in list and the same result. The live
   check confirms this.
4. **A newer release does not change it.** The latest release,
   `rust-v0.180.0` (23 December), has the same rule and marks its models the
   same way.
5. **Three ways out were tried offline, and all three reached QUILL:**
   - **The helper beside the program.** The script ran, called QUILL's tool,
     and the answer came back to the model. QUILL saw an ordinary tool call,
     with its approval, exactly as before.
   - **A model list of QUILL's own** (the `model_catalog_json` setting) that
     marks every model "direct". The model was offered QUILL's tool by name.
   - **Choosing `gpt-5.5`.** The model was offered QUILL's tool by name.

The full record, with every run, is in the evidence section at the end.

## Before you start

- You need a ChatGPT plan you are willing to use for testing.
- You need an installed copy of QUILL that includes Codex. Codex lives in the
  `tools\codex` folder of QUILL's shared runtime, as `codex-app-server.exe`.
- The check uses one short task, a few requests on your plan.

## Step 1: turn Codex on for the check

Codex stays paused for everyone else. This turns it on only on your
computer, only while a setting called `QUILL_CODEX_LIVE_CHECK` is there.

1. Close QUILL.
2. Open PowerShell. Press Windows, type PowerShell, and press Enter.
3. Type this line and press Enter:

   ```powershell
   [Environment]::SetEnvironmentVariable("QUILL_CODEX_LIVE_CHECK", "1", "User")
   ```

4. Close PowerShell.
5. Start QUILL from the Start menu as usual.

To check it worked: press Ctrl+4 for Choose Your AI. A row named "Codex, for
tasks" is in the list. If it is not, sign out of Windows and back in, then
start QUILL again.

## Step 2: logging

Nothing needs switching on. QUILL already writes what the check needs to its
log, and every line for this check starts with `Codex G3:`.

The log is `quill.log` in `%APPDATA%\Quill\logs`. To open the folder, press
Windows+R, type `%APPDATA%\Quill\logs` and press Enter.

To start with a clean slate, close QUILL, then rename `quill.log` to
`quill-before-check.log`. QUILL makes a new one when it starts.

## Step 3: run the task

1. In QUILL, press Ctrl+4 for Choose Your AI.
2. Go to "Codex, for tasks" and sign in to your ChatGPT plan if it asks.
   Press Use This.
3. Close Choose Your AI.
4. Press Ctrl+N for a new document. Type these three lines:

   ```text
   Shopping list
   Apples
   Bread
   ```

5. Press Ctrl+3 for Do a Document Task. Type this task exactly, then press
   Enter:

   ```text
   Read this document with your tool and tell me how many lines it has. Do not change anything.
   ```

6. Answer any approval QUILL asks. Allow reading the document.
7. Wait until the task says it finished, or failed.
8. Close QUILL, so the last log lines are written.

## Step 4: read the log

Open PowerShell and type this line, then press Enter:

```powershell
Select-String -Path "$env:APPDATA\Quill\logs\quill.log" -Pattern "Codex G3:" | ForEach-Object Line
```

It reads out only the lines for this check. There are three kinds of answer.

### Answer A: QUILL's tools are called directly

You hear a line ending:

```text
Codex G3: QUILL tool <a tool name> was called directly by the model.
```

and then:

```text
Codex G3: turn ended (completed); QUILL tool calls in this turn: 1.
```

(The count may be more than 1.) The model was offered QUILL's tools by name
and used one. **G3 passes on this pin.**

### Answer B: QUILL's tools are reached only through exec

You hear a line ending `was called from inside exec.`

The model used `exec`, and the helper was there. This cannot happen on a
build without the helper, so it means the helper was added (see the decision
tree). **G3 is met the way OpenAI's current models expect.**

### Answer C: no QUILL tool is reached

You hear a warning like this:

```text
Codex G3: the engine warned: Code Mode is unavailable because failed to spawn code-mode host ... Code mode will fail closed ...
```

and then:

```text
Codex G3: turn ended (completed); QUILL tool calls in this turn: 0.
```

The model was offered only `exec`, and `exec` could not run. This is what the
offline work predicts. **G3 fails on this pin as shipped.**

The task may also say the AI could not read the document. That is the same
answer.

## Step 5: turn Codex off again

1. Open PowerShell and type this line, then press Enter:

   ```powershell
   [Environment]::SetEnvironmentVariable("QUILL_CODEX_LIVE_CHECK", $null, "User")
   ```

2. Restart QUILL. The "Codex, for tasks" row is gone again.

Signing out of ChatGPT is not needed; Codex shares the sign-in with My
ChatGPT plan.

## What to do with the answer

### If it was answer A

Turn Codex back on for everyone. In `quill/core/ai/codex_pause.py`, change
`CODEX_PAUSED: bool = True` to `False`. That is the only line. Then:

- run `pytest tests/unit/core/ai/test_codex_pause.py -q` and change its first
  test to expect `False`;
- add a changelog line saying Codex is back;
- record the result on issue #2570.

### If it was answer C

The options, best first:

1. **Ship the helper, `codex-code-mode-host.exe`, from the same release
   (recommended).** It is OpenAI's own program from the pinned release,
   signed by OpenAI (checked: signature valid, "OpenAI OpCo, LLC"). It is
   79,101,744 bytes unpacked, and the zipped release asset is 29,505,185
   bytes, so about 29 MB more to download. Offline it worked: the script
   called QUILL's tool, QUILL's approval ran as usual, and the answer came
   back. It is how OpenAI's current models are built to use tools, so it
   follows the program rather than fighting it. The work: add it to
   `scripts/fetch_build_deps.py` with its two hashes, stage it beside
   `codex-app-server.exe`, add it to the runtime inventory, and record the
   protocol again. `scripts/code_signing.py` already leaves the whole
   `tools\codex` folder alone. One thing to decide at the same time: those
   models are also offered six tools for working with other agents (see the
   evidence). They do not reach outside QUILL's tools, but they are not
   QUILL's tools either, so G3 needs a sentence about them.
2. **A model list of QUILL's own.** The `model_catalog_json` setting points
   the program at a model list QUILL writes, marking every model "direct" and
   leaving out the agent tools. Offline, the model was offered QUILL's tool by
   name, with no `exec` and no agent tools. The cost: the list replaces the
   program's own, so QUILL must update it at every pin bump, a new model
   OpenAI adds does not appear until then, and the program warns that a model
   built for code mode may do worse without it. Use this only if option 1 is
   refused.
3. **Choose `gpt-5.5` for every task.** The only model on the list without
   code mode. Offline it was offered QUILL's tool by name. It ties everyone to
   an older model, and OpenAI can retire it at any time.
4. **Another pin.** Not useful today: `rust-v0.180.0` behaves the same.
   Look again at the next pin bump.

**Recommendation:** ship `codex-code-mode-host.exe` from `rust-v0.166.0`, which adds about 29 MB to the download and worked offline with QUILL's tool calls and approvals unchanged. Then run this check once more with the helper in place, expect answer B, and turn Codex back on.

### If it was answer B

The helper is in place and works on a real plan. Turn Codex back on as in
answer A.

## Evidence

All runs were made on 2026-12-25 on the build machine, offline, with the
scripted model on 127.0.0.1 from `scripts/record_codex_protocol.py`, and a
made-up token. Nothing signed in and nothing called OpenAI.

### What the model was offered

| Run | Offered by name | Inside exec | QUILL tool reached |
| --- | --- | --- | --- |
| As shipped (default model `gpt-6.1-sol`) | `exec`, `wait`, `request_user_input`, `request_user_input_async`, six agent tools | QUILL's tool, `apply_patch`, three MCP readers, a clock | Only by a scripted direct call |
| `code_mode.disable_in_process_fallback=false` | Same as shipped | Same | Same |
| Model `gpt-5.5` | QUILL's tool, `apply_patch`, `request_user_input` | Nothing | Yes, by name |
| QUILL's own model list, "direct" | QUILL's tool, `apply_patch`, `request_user_input`, `request_user_input_async`, a clock, six agent tools | Nothing | Yes, by name |
| QUILL's own model list, "direct", no agent tools | QUILL's tool, `apply_patch`, `request_user_input`, `request_user_input_async`, a clock | Nothing | Yes, by name |
| The helper beside the program | Same as shipped | Same | Yes, from a script `exec` ran |

### What exec answered

- **Without the helper:** "failed to spawn code-mode host ...
  codex-code-mode-host.exe: The system cannot find the file specified."
- **With the helper:** "Script completed", then QUILL's answer, "Peaks at
  minus 12 dB." QUILL saw an ordinary `item/tool/call` for its tool, with a
  call id starting `exec-`. A direct call's id starts `call_`; that is how
  the log tells the two apart.

### Where the rule is in OpenAI's source

Read at the tags `rust-v0.166.0` and `rust-v0.180.0` on GitHub:

- `codex-rs/core/src/tools/mod.rs`: `requested_tool_mode` takes the model's
  tool mode first and the `code_mode` switches only when it has none;
  `effective_tool_mode` falls back to plain tools only for "code mode".
- `codex-rs/models-manager/models.json`: the built-in model list, with
  `"tool_mode": "code_mode_only"` on every listed model except `gpt-5.5`.
- `codex-rs/core/src/config/mod.rs`: `model_catalog_json`, a full model list
  that replaces the built-in one.

### The helper that was tested

- Downloaded from the `rust-v0.166.0` release of `openai/codex` on GitHub, as
  `codex-code-mode-host-x86_64-pc-windows-msvc.exe.zip`.
- SHA-256 of the zip:
  `bc98c781efea7410f8f92a8dd2474783c04f1b2563140233cb1dfb599c032a28`, the
  digest GitHub publishes.
- SHA-256 of the exe:
  `977c1f01c9efac0bfe1b9032717c95f92e1c965c8441a8dacbfe824c5c79a527`, the
  digest GitHub publishes for the unzipped asset.
- Kept in `build\deps\codex-candidate\v0.166.0-code-mode-host`. It was run
  only against the scripted model on 127.0.0.1. The pin was not changed.

## Where each piece lives

| What | Where |
| --- | --- |
| The pause, and its one line | `quill/core/ai/codex_pause.py` |
| The log lines this check reads | `quill/core/ai/harness/codex_parts.py`, `quill/core/ai/harness/codex.py` |
| The tests of the pause | `tests/unit/core/ai/test_codex_pause.py` |
| The pin and its procedure | `docs/engineering/codex-pin-bump.md` |
