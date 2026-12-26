# AI platform facts and terms

**Last verified:** 2026-11-02, from primary sources (first pass 2026-10-31).

**Last re-read for a release:** not yet recorded. Write the date here each
time the release checklist's re-read is done (`docs/release/RELEASE.md`,
"AI engine terms and platform facts").

**Status:** the record. Copied on 2026-12-25 from GitHub issue #2594,
"Reference: platform facts and terms for the Codex app-server and the Copilot
SDK", so the facts can be read in the repository. Issue #2594 holds the same
text.

These are the facts about the Codex app-server, the Microsoft Copilot SDK and
the Claude Agent SDK that QUILL's AI engines depend on, with the terms each
vendor sets. "Unknown" means no source was found.

**Why this page exists:** these facts are expensive to find again, and some of
the sources refuse automated reads.

**How to use it:** re-read the sources before each release that ships an AI
engine, together with the three sources in issue #2572. Change a fact here
when its source changes, and change the "Last verified" date. A fact that has
been checked against the running program says so under "Later notes".

The text below is the issue's own. Notes added later are marked "Later note"
and dated.

## Codex app-server on a ChatGPT plan (Sign in with ChatGPT, a preview)

- Launch `codex app-server --listen stdio://` with `-c` overrides (`model_provider="openai_chatgpt_plan"`, `base_url=https://api.openai.com/v1`, `env_key="ACCESS_TOKEN"`, `wire_api="responses"`, `requires_openai_auth=false`, `supports_websockets=false`). Rust, Apache-2.0, pinned release rust-v0.166.0; the exe is about 284 MB (92 MB zipped). Newline-delimited JSON-RPC: `initialize` (clientInfo name matches the agent name), `thread/start` (`model`, `cwd`, `approvalPolicy`, `sandbox`, `config`, `dynamicTools` experimental), `turn/start`, `turn/interrupt`, `turn/steer`, streaming `item/*` events, approvals (`accept`, `acceptForSession`, `decline`, `cancel`), app tools via `item/tool/call`, `account/rateLimits/read` (whether it reports under SIWC: unknown).
- The token goes in the child's `ACCESS_TOKEN` environment variable; to renew, restart and `thread/resume`. Feature switches to turn off built-ins: `features.shell_tool`, `unified_exec`, `apps`, `plugins`, `image_generation`, `hooks`, `web_search="disabled"`; whether `apply_patch` can be removed is unknown, so the backstop is `sandbox: read-only` plus declining file-change approvals. Keep `defer_loading` false (`tool_search` fails under app-server).
- The plan refuses audio and video input, Files API, transcription, image generation, file search, Code Interpreter, native computer use, hosted MCP and connectors; requires `store:false` and `stream:true`; `system` items rejected; fifteen request fields omitted. Usage errors `subscription_sharing_usage_limit_exceeded` (429) and `subscription_sharing_usage_unavailable` (503): pause, never loop, OpenAI never silently switches billing; no usage API.
- Terms (archive of 2026-10-21; live page refuses automated reads): requests must originate from the user's own runtime; express consent for background use; the plan is used only for the application the user connected; no pooling or transfer; never alter or reverse engineer the SIWC software (never patch the exe).

## Microsoft Copilot SDK 2.0.1 (GitHub Copilot)

- MIT SDK `microsoft-copilot-sdk==2.0.1` (import `copilot`); the SDK-pinned `runtime.node` loads in-process from the shared runtime; QUILL ships no `copilot.exe` and downloads nothing at first use. GitHub became Microsoft Copilot SDK on 2026-10-28, phased with no dates.
- Sessions: `create_session` options (`model`, `tools`, `available_tools`, `on_permission_request`, `streaming`, `system_message`, `provider` for BYOK, `reasoning_effort`, `working_directory`); `send_and_wait`; events `assistant.message_delta`, `session.idle`, `permission.requested`, `assistant.usage`. Deny by default without a permission handler. `available_tools` is an allowlist and must never be empty (CLI issue #5306). Custom tools are plain Python handlers; whether a tool result can carry an image is unknown, so pictures go as attachments for models that see.
- Auth: the app does its own device-flow sign-in and passes `github_token` (`gho_` tokens; classic `ghp_` unsupported); usage is billed to the user's subscription; since 2026-06-01 Copilot bills in GitHub AI Credits. Quota via `account.getQuota` (used, entitlement, remaining percent, reset date, -1 unlimited); never convert credits to money.
- A ChatGPT plan cannot run inside the Copilot harness (SDK and CLI BYOK take only key or bearer token); QUILL presents both as separate connections in one window. An organisation can switch Copilot off for its members (say so in one sentence). Telemetry of the runtime: unknown (measure at G5).

## Claude Agent SDK and others

- Anthropic does not allow third parties to offer claude.ai login or rate limits for products built on the Agent SDK, so Claude is an API key only; branding is "Claude Agent", never "Claude Code". QUILL denies every Claude Code built-in by name (a `"*"` deny would also deny QUILL's own MCP tools) and allows only its own tools; `permission_mode="default"`; the text-only pack uses `disallowed_tools=["*"]`.
- Ollama: loopback only (`_post` refuses any other address), labelled practice mode. OpenAI-compatible and Gemini own-key connections use SDK BYOK for tasks.

## Engine gates (each engine passes all)

G1 real-account turn and limit path; G2 token refresh keeps the conversation; G3 the recorded tool list holds only QUILL's tools plus explicitly enabled vendor tools (on Codex, code mode also offers `exec` and `wait`, which run QUILL's tools from a script, and six tools for working with other agents; none of them can reach anything outside QUILL's tools, so whatever they do arrives as a call to one of QUILL's tools and goes through QUILL's approvals); G4 Safe Mode refuses, Stop and shutdown bounded; G5 ten-minute network capture shows only the vendor's hosts; G6 pictures as attachments only when the model sees.

## Risks to keep in view

R1 borrowed sign-in (fixed); R2 preview programmes; R3 built-in tools could gain a default-on tool; R4 size; R5 never amend the SIWC software; R6 the shared five-hour plan limit (cap turns and frames, say when a task is large); R7 confidently wrong output to someone who cannot check (everything is a proposal); R8 Social outside `quill/`; R9 terms page blocks automated reads; R11 SDK owner change; R12 tool filtering sharp edges; R13 images through tools unknown; R14 fewer users have Copilot than ChatGPT; R15 organisations can switch Copilot off.

## The release-time re-read

Linked task: **#2572** (keep up with vendor churn: SDK owner change, Sign in with ChatGPT and Copilot terms) is the release-time task that re-reads this reference. Re-read both together before each release that ships an AI engine. (Reference stays open, per Jeff 2026-12-18; the `accessibility` label was removed because the accessibility-report bot treated it as a barrier report.)

The checklist entries are pre-tag items 8 and 9 in `docs/release/RELEASE.md`.

## Later notes

- **Later note, 2026-12-25 (issue #2570).** The pinned Codex program's
  protocol is now recorded from the program itself, in
  `tests/unit/core/ai/fixtures/codex_protocol.json`, and a test fails when
  QUILL disagrees with it. The procedure for moving the pin is in
  `docs/engineering/codex-pin-bump.md`.
- **Later note, 2026-12-25, on gate G3 and risk R3.** That recording found
  that the pinned program offers the model tools of its own, and offers
  QUILL's tools only from inside one of them. It was made without a sign-in,
  so it may not be what a real plan does. It is written up as an open finding
  in `docs/engineering/codex-pin-bump.md` and needs a real run to settle.
- **Later note, 2026-12-25, on `account/rateLimits/read`.** Still unknown
  under Sign in with ChatGPT. Without a sign-in the pinned program refuses
  the request ("codex account authentication required to read rate limits").
- **Later note, 2026-12-25, on the launch line.** The standalone
  `codex-app-server.exe` takes no `app-server` subcommand. QUILL starts it as
  `codex-app-server.exe --listen stdio://` with the `-c` overrides
  (`quill/core/ai/codex_app_server.py`).
- **Later note, 2026-12-25: the terms read again, and agent tasks on the plan
  without Codex.** The Sign in with ChatGPT terms were read on the live page
  on 2026-12-25 (the version effective 4 November 2026), with the developer
  docs for open-source token sharing. What that reading settled:
  - **Function tools are supported on this route.** A Responses API request on
    the plan may carry the app's own function tools. Hosted and built-in tools
    (image generation, file search, code interpreter, hosted MCP, computer use,
    tool search) and `programmatic_tool_calling` are not.
  - **Plan usage is open at launch to open-source projects.** QUILL is public
    under the MIT licence, so it qualifies.
  - **The request rules, unchanged and now applied to tasks:** `store: false`
    and `stream: true` on every request; the whole conversation in `input`
    every time, never `previous_response_id`; system text in `instructions`,
    never a system-role item; none of `background`, `conversation`,
    `max_output_tokens`, `max_tool_calls`, `metadata`, `temperature`, `top_p`,
    `truncation`, `user`, `safety_identifier`, `prompt` or `multi_agent`; a
    turn succeeds only on `response.completed`; the model is one the account
    lists (`/v1/models`, visibility "list"); requests only from the person's own
    action, and no background use.
  - **The errors:** `subscription_sharing_usage_limit_exceeded` (429) is a
    limit pause with no reset time inferred from it;
    `subscription_sharing_unsupported_capability` (400) names the refused part
    in `error.param`; `subscription_sharing_route_not_supported` (403) means
    the route is refused.

  So My ChatGPT plan now runs Do a Document Task, Do a Project Task and every
  app's own task through QUILL's own tool loop
  (`quill/core/ai/harness/chatgpt_tools.py`), the loop Ollama practice mode
  uses, with QUILL's tools sent as function tools and no Codex program
  involved. Codex runs tasks too, on the same plan (see the next note). How the route
  was verified, and the log lines that show it working, are in
  `docs/engineering/chatgpt-tasks-live-check.md`.

- **Later note, 2026-12-25: Codex is not paused.** Owner decision: "We will
  test it before we ship." Codex is offered again in every app that offers it
  (`CODEX_PAUSED = False` in `quill/core/ai/codex_pause.py`, kept as the one
  line that withholds it; no environment switch, no fallback and no sentence
  any more). The models of the pinned program (`rust-v0.166.0`) are "code mode
  only", so QUILL now ships OpenAI's code-mode helper from the same release as
  `tools\codex\codex-code-mode-host.exe` (zip SHA-256
  `bc98c781efea7410f8f92a8dd2474783c04f1b2563140233cb1dfb599c032a28`, exe
  `977c1f01c9efac0bfe1b9032717c95f92e1c965c8441a8dacbfe824c5c79a527`),
  `docs/engineering/codex-g3-live-check.md` option 1. Signed by OpenAI and
  never re-signed. Auto keeps a task on My ChatGPT plan when both are ready,
  because the plan comes first in the registry order and runs tasks itself.

## Where these came from

`codex.md` sections 2, 2B, 2C, 7, 9, 10 and 11, and `code.md` sections 3 and
8, both retired on 2026-11-29 and readable in git history at commit
`dd8fb1ef3`. The decisions built on these facts are in
`docs/design/ai-decisions-of-record.md` (issue #2593).
