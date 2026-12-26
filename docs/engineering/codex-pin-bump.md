# Moving the Codex pin

**Status:** written 2026-12-25 for issue #2570. The pin today is OpenAI Codex
`rust-v0.166.0`.

QUILL ships one copy of OpenAI's Codex app-server, `codex-app-server.exe`, in
the shared runtime. It is checked against a SHA-256 hash before every launch.
Moving to a newer Codex release is called a pin bump. This page is the
procedure, the record of what the pinned program says on the wire, and the
decision about the helper programs that are left out.

## Why there is a procedure

Sign in with ChatGPT is a preview, and the part of the protocol QUILL uses for
its own tools (`dynamicTools`) is experimental. The program has no command
that prints its protocol. A silent change would break approvals for people who
cannot see the failure. So the change has to fail a test on the build machine
instead.

## What you need

- The build machine, with the Windows SDK (`signtool`) and Python.
- The new release's tag, for example `rust-v0.167.0`, from the
  `openai/codex` releases page.
- No account. Nothing in this procedure signs in, and nothing calls OpenAI.

## The steps

Do them in order. Stop at the first one that fails.

### 1. Read what changed

Read the release notes for every release between the old tag and the new one.
Look for changes to the app-server protocol, to feature switches, to the
approval messages and to sign-in.

Then re-read `docs/design/ai-platform-facts.md`. If the release changes a fact
there, change the fact and its date in the same pull request.

### 2. Change the pin, in two files

1. In `quill/core/ai/codex_binary.py`, set `CODEX_VERSION` to the new version
   and `CODEX_APP_SERVER_SHA256` to the hash of the unpacked exe. Update the
   date in the comment above it.
2. In `scripts/fetch_build_deps.py`, set `CODEX_SHA256` to the hash of the
   zipped release asset, and `CODEX_LICENSE_SHA256` and `CODEX_NOTICE_SHA256`
   if the licence or notice text changed. The version and the exe hash are
   imported from `codex_binary.py`, so they are not typed twice.

Take each hash from two places and make sure they agree: the digest GitHub
shows for the release asset, and the file you fetched.

### 3. Stage the new program

```powershell
python scripts/fetch_build_deps.py --only codex --force
```

This fetches the zipped asset, checks both hashes, and puts the exe, its
licence and its notice in `build\deps\codex`. It refuses a file that does not
match the pin.

### 4. Check OpenAI's signature

```powershell
Get-AuthenticodeSignature build\deps\codex\codex-app-server.exe | Format-List Status, SignerCertificate
```

The status must be `Valid` and the signer must be OpenAI. QUILL ships the exe
exactly as OpenAI signed it. `scripts/code_signing.py` skips the whole
`tools\codex` folder (`VENDOR_SIGNED_TOOL_DIRS`), because signing it again
would change its bytes and break the hash check.

### 5. Record the protocol again

```powershell
python scripts/record_codex_protocol.py
```

This starts the staged program the way QUILL starts it and walks it through
the handshake, a thread, a tool call, both built-in approvals, a steer, an
interrupt, a refused sign-in and a resume. It writes every message to
`tests/unit/core/ai/fixtures/codex_protocol.json`.

It needs no account and uses no network. The model is a small scripted server
inside the script, on this computer only. The script refuses a program that
does not match the pin.

`python scripts/record_codex_protocol.py --check` compares without writing.
Use it to confirm that a recording is repeatable.

### 6. Read the difference

```powershell
git diff --stat tests/unit/core/ai/fixtures/codex_protocol.json
```

Read the change in `model_tools_offered` first. That list is gate G3: the
tools the program puts in front of the model, with every QUILL switch as it
is. A new name there is a new built-in tool. Find its switch, add it to
`DISABLED_FEATURES` in `quill/core/ai/codex_app_server.py`, and record again.

Then read the messages. A renamed method, a moved field or a new approval
answer shows here.

### 7. Run the tests

```powershell
pytest tests/unit/core/ai/test_codex_protocol_fixture.py -q
pytest tests/unit/core/ai/test_codex_binary.py tests/unit/core/ai/test_codex_engine.py -q
pytest tests/unit/core/ai/test_vendor_tools_per_engine.py tests/unit/core/ai/test_engine_form_questions.py -q
pytest tests/unit/scripts/test_fetch_build_deps.py tests/unit/scripts/test_code_signing.py -q
```

The first file is the drift test. It fails when:

- the pin moved and the recording did not;
- a field QUILL reads is no longer where the program puts it;
- QUILL sends something the program was never seen to accept;
- the hand-written fake (`codex_fake_app_server.py`) says something the real
  program does not;
- the list of tools offered to the model changed.

Fix QUILL or the fake until it passes. Do not edit the recording by hand.

### 8. Check with a real plan

The recording cannot show three things, because they need a real ChatGPT
sign-in. Check them by hand on an account arranged for testing:

- G1: one real turn, and the path when the plan's limit is reached.
- G2: a turn that outlasts the sign-in renews and carries on.
- The plan's rate limits (`account/rateLimits/read`). Without a sign-in the
  program refuses this request, and the recording holds that refusal.

### 9. Update the notices and the changelog

Update the Codex entry in `quill/data/third_party/components.json` (version
and date), re-run the third-party notices build, and add a changelog line that
names the new version.

## What the recording found on 2026-12-25

The first recording, of `rust-v0.166.0`, was made on 2026-12-25 from the
program staged in `build\deps\codex`. It found four things.

1. **The protocol QUILL uses is the protocol the program speaks.** Every
   request QUILL sends was accepted, and every field QUILL reads was present.
2. **A file-change approval names no file.** The files are on the item the
   program starts just before the approval. QUILL used to show the person an
   approval question with nothing after "The engine's own write tool:". It
   now reads the files from that item. Fixed with #2546.
3. **The fake's sign-in failure was not the program's.** The fake reported a
   refused sign-in as a plain word. The program reports an HTTP status inside
   an object. QUILL read both correctly. The fake was changed to match.
4. **Gate G3 is not met as recorded, and this needs the owner.** See the next
   section.

## Open finding: the tools the model is offered

Gate G3 says the model must be offered only QUILL's tools, plus the engine's
own tools a person turned on for a project.

With every QUILL switch as it is, the pinned program offered the scripted
model these, in every thread:

- `exec`, `wait`, `request_user_input` and `request_user_input_async`;
- six tools for working with other agents: `spawn_agent`, `send_message`,
  `list_agents`, `wait_agent`, `interrupt_agent` and `followup_task`.

QUILL's own tool was not offered by name. It was listed inside the
description of `exec`, as something to call from a script that `exec` runs.
The same description also listed `apply_patch`, three tools for reading from
connected tool servers, and a clock.

`exec` needs a helper program, `codex-code-mode-host.exe`, that QUILL does not
ship. The program says so in a warning at the start of each turn. A call to
`exec` came back with "failed to spawn code-mode host".

Three things were tried and changed nothing: turning off the `code_mode`,
`code_mode_only` and `code_mode_host` switches, and asking for three other
model names.

What this does and does not show:

- **It shows** what the program sends to the model's address when the model's
  details come from the program itself. The recorder's model is on this
  computer, so the program could not ask OpenAI what the model supports.
- **It does not show** what happens on a real plan. OpenAI's service may tell
  the program to offer tools to the model in the plain way. Then QUILL's tools
  are offered by name, and this finding does not apply.
- A tool call by name did reach QUILL (`item/tool/call`) and worked. So the
  wire is right. The open question is only which tools a real model is shown.

**Update, later on 2026-12-25:** Codex was paused while this was checked,
then turned back on the same day: QUILL now ships the code-mode helper,
`codex-code-mode-host.exe`, beside the program, and Codex is being verified
on real plans (`quill/core/ai/codex_pause.py`). At a pin bump, move the
helper's two pins in `scripts/fetch_build_deps.py` with the program's. The cause was found offline: every
model on the pinned program's built-in list except `gpt-5.5` is marked "code
mode only", which never falls back to plain tools. The step-by-step live check,
the evidence and the options are in `docs/engineering/codex-g3-live-check.md`.

**What the owner needs to do:** run one real Codex task with a document tool,
with logging on, and confirm that the model called QUILL's tool. If it did
not, the Codex engine cannot use QUILL's tools on this pin, and the fix is a
different pin or shipping the helper. The drift test freezes today's list
(`ENGINE_TOOLS_OFFERED` in `test_codex_protocol_fixture.py`), so any change at
the next pin bump is seen.

## Decision: the sandbox helper programs are left out

**Decision (2026-12-25):** QUILL ships only `codex-app-server.exe`. The
Windows sandbox helper programs are not shipped. This settles decision 1 of
the AI decisions of record ("measure whether the sandbox helpers are needed
with the shell off and leave them out if not").

**What was measured**, on the pinned program with no helper beside it:

| Case | Result |
| --- | --- |
| Shell off (QUILL's default), a turn that calls a QUILL tool | Completed. No helper was asked for. |
| Shell off, a turn stopped with Stop | Ended as interrupted. No helper was asked for. |
| The engine's own shell turned on for a project, command declined | Declined cleanly. |
| The engine's own shell turned on, command accepted | The command ran and returned its output. |
| The engine's own file changes turned on, change accepted | The file was written. |

**Sizes.** The exe is 283,894,064 bytes (about 271 MB; 92 MB as the zipped
release asset). The helper programs are separate release assets.
`scripts/fetch_build_deps.py` has never fetched them, so there is no copy on
the build machine to measure, and this procedure downloads nothing extra. The
figure in the plan was about 80 MB. Leaving them out saves that from every
install.

**Why leaving them out is safe:**

- With the shell off, which is QUILL's default, the program never runs a
  command, so it has nothing to sandbox.
- With the engine's own shell turned on for a project, each command is asked
  about first. An accepted command runs as the person, without a sandbox.
  That is exactly what the Engine Tools warning already says: "its shell can
  do anything your account can."
- Each thread also starts read-only unless the person turned on the engine's
  own file changes.

**What would change this decision:** a release that refuses to run an approved
command without a helper, or a decision to offer the engine's own shell with
less risk than "anything your account can".

The helper that `exec` needs (`codex-code-mode-host.exe`) is a different
program. Whether to ship it depends on the open finding above.

## Where each piece lives

| What | Where |
| --- | --- |
| The pin and the check before launch | `quill/core/ai/codex_binary.py` |
| Fetching and staging the program | `scripts/fetch_build_deps.py`, `scripts/StageMediaTools.ps1` |
| Never signing it again | `scripts/code_signing.py`, `VENDOR_SIGNED_TOOL_DIRS` |
| The build fingerprint that includes it | `scripts/build_fingerprint.py` |
| The licence notice | `quill/data/third_party/components.json` |
| Starting it and its switches | `quill/core/ai/codex_app_server.py` |
| The recorder | `scripts/record_codex_protocol.py` |
| The recording | `tests/unit/core/ai/fixtures/codex_protocol.json` |
| The drift test | `tests/unit/core/ai/test_codex_protocol_fixture.py` |
| The hand-written fake | `tests/unit/core/ai/codex_fake_app_server.py` |
