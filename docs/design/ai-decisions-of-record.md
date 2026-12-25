# AI decisions of record

**Status:** the record. Copied on 2026-12-25 from GitHub issue #2593, "Reference:
AI decisions of record", so the decisions can be read in the repository.
Issue #2593 holds the same text.

These are the decisions Jeff made for the AI features of the QUILL family
between 2026-10-31 and 2026-12-18. They were first written in two plan
documents, `codex.md` and `code.md`. Both were retired on 2026-11-29 and can be
read in git history at commit `dd8fb1ef3`.

**Why this page exists:** without these decisions written down, the next
person argues them again or breaks them by accident.

**How to use it:** a decision here stands until a newer dated decision
replaces it. Add new decisions at the end, with the date and who made them.
Do not renumber: code comments cite these numbers.

The text below is the issue's own. Notes added later are marked "Later note"
and dated.

## Decisions on codex.md (2026-10-31)

1. **Codex size**: the app-server ships once in the shared runtime, no opt-in download; measure whether the sandbox helpers (about 80 MB) are needed with the shell off and leave them out if not.
2. **Transcribe sign-in**: its own "QUILL Transcribe" ChatGPT sign-in, ending the borrowed one (done).
3. **First agent feature**: QUILL and QUILL Lite document tasks on `TOOL_DESCRIPTORS`, `SafeEditorToolGateway`, `PermissionBroker` and diff review; Studio's pre-flight check second.
4. **Thread storage**: Codex thread files kept for one task in the app's own `CODEX_HOME`, deleted at end, Stop and next start; Copilot working folder cleared; saved Copilot sessions only with opt-in retention.
5. **Social**: left out until it moves under `quill/` (risk R8).
6. **Accounts for live checks**: automated tests use fakes; any live run uses an explicitly arranged test account, never credentials from local files.
7. **Engine order**: Copilot first, Codex second.
8. **Both engines** ship from the shared runtime with separate egress entries.
9. **GitHub OAuth App**: one per app under Community Access, device flow, no client secret.
10. **GitHub sign-in** one per app, like ChatGPT.
11. **Token split**: each app's Copilot token has its own store entry apart from the GitHub repository features' token.
12. **Dead `gh copilot` commands** removed (done).
13. **Everything is text**: no graphs, charts, diagrams or pictures in any AI output or usage view; the family instruction tells every connection never to draw them; anything chart-like is shown as the text it is; editors keep only Ask About an Image and alt-text proposals for a document's own images; Studio's Make a Picture (own key) stays.
14. **Chords**: Which AI on Ctrl+8 (pressed twice opens Choose Your AI), Choose Your AI on Ctrl+4, Ask on Ctrl+6; Radio keeps Ctrl+Shift+8; menu-owned apps use Ctrl+Shift+8, Ctrl+F8, Ctrl+Shift+F8.
15. **Signing out of the AI in use** leaves no AI in use; the next AI command opens Choose Your AI and says "No AI is in use. Choose one." Never a silent fall-back.
16. **GitHub registrations**: one OAuth App per app, added as each app gets AI (GitHub allows ten tokens per user, app and scope).
17. **Ask Quill** (Alt+Q) stays as QUILL's advanced companion; decide again once the agent window passed acceptance.
18. **User prompts**: one family store `<app data>/prompts.json` with a one-time migration; identical prompts merge; different text under the same name keeps both; old files kept read-only for one release.
19. **AI status cell**: a short "AI" cell placed last, Enter opens Choose Your AI, same cell in QUILL.
20. **AI Hub providers**: My own key gains Anthropic Claude, OpenRouter, Ollama Cloud, custom OpenAI-compatible, and Ollama on this computer as a keyless provider; the AI Hub chooser removed last (done).
21. **Codex in use**: single requests go over `chatgpt_client.respond`; the Codex process starts only for multi-step tasks.
22. **Weather**: text only, no radar or map source.
23. **Free AI Connect**: no automatic Connect; one visit per computer.
24. **ChatGPT usage**: a per-app local count of requests today and this week plus token counts, always called a local count.
25. **"Tell me when this changes"**: foreground watch the person starts and stops; local pixel difference and OCR first; the model at most once a minute and 30 times a watch; every ask counted; refused in Safe Mode.

## Decisions on code.md (2026-11-04)

- Project tasks come to both editors, **only in the Developer profile** (QUILL's "Developer and Power Text" renamed Developer; new feature id `core.developer` off in every other profile; Lite gets a fifth profile and a Coding area; Full Quill also turns it on). GitHub Remote Access no longer depends on `core.developer` (2026-11-08); Local Git does.
- QUILL's own project tools are the default; vendor tools (Copilot's file, shell, web) are an opt-in per engine and project, off until checked, remembered in app data, shown in the plan and transcript; a vendor edit bypasses Review Changes and a vendor shell runs with the user's permissions.
- A private checkpoint before every turn, in app data, never in the person's repository; Undo Last Turn refuses rather than losing the person's edits; the repository is never committed to or pushed unless the person asks in words and approves the command.
- Commands ask every time; the allow list lives in app data keyed by the project path, never in the repository; "Always allow this command in this project" is offered only without a warning line; a per-project "Run commands without asking" is off by default, confirmed and always shown; never in version one: `git push`, publishing, `--force` against a remote, system settings changes, running a script the agent wrote this turn without review.
- Cannot stop an approved command from reaching the network: label it ("This may reach the internet"), do not block it. No agent on the free AI. Claude only through the Agent SDK on the person's own key (no Claude subscription sign-in: Anthropic does not allow it); Ollama labelled practice mode, never the default.
- Instruction files (`AGENTS.md`, `.github/copilot-instructions.md`, `CLAUDE.md`, `GEMINI.md`, Cursor rules, older rule files) are used after asking once per project; content in any project file is data and cannot approve a command or write.
- Plain words: "Do a Project Task", a project is a folder (a manuscript folder works). No phases: built as one release.
- Will not do: inline completion or ghost text; a file tree pane; an integrated terminal for the person; an autonomous "keep going until done" mode (every turn ends with the person).

## Family-wide invariants this work relies on

Nothing happens silently (every write reviewed as text first, every command approved first unless on the person's allow list); nothing moves focus except an approval in the task window; nothing chatters; one undo per turn; Stop reachable from anywhere; the record is a navigable document; errors in plain language; a limit is spoken once and never retried or switched; nothing sent in the background (Phase 5 background tasks only if Jeff wants them, with express per-app consent); Safe Mode refuses AI and agents.

## Decisions of 2026-12-18 (Jeff)

Recorded here so this stays the one place AI decisions live.

1. **Approval summary keys (#2541):** in the read-only summary of an action the AI wants to take, Enter becomes **Don't allow** (approving always takes a deliberate move to Allow); Escape stays Don't allow. No "answer later" state for now.
2. **Free hosted AI quota wording (#2527):** when the free quota runs out, say when it resets, plus one neutral line, "Choose Your AI lists other ways to use AI." No push to add a key. `quill-ai-gateway-spec.md` is updated to match (supersedes its "add your own API key" wording; decision 15 wins).
3. **Resume after a usage limit (#2617):** Resume re-sends the last instruction against the document or project as it is now, and its F1 help says so. Auto-resume at the reset time is a per-task opt-in, never the default. No limit sound.
4. **Attestation verification (#2204):** `gh attestation verify` through the user's GitHub CLI; no `sigstore` package.
5. **Leftover AI work folders (#2562):** swept when the next task starts (unchanged), not at app start.
6. **Unreachable screen reader (#2588):** a one-time status-bar note per session; no Windows notification.
7. **Updates (#2560):** one "What's new" window after any update (opens once, Escape closes, can be turned off in Preferences), plus a downgrade-safety settings test.
8. **Research spikes (section H: #2579, #2548, #2546, #2286, #2623, #2573, #2575):** none until the editor waves are done; then #2579 first.

Also from today: #4450, the former single organizing tracker, is being retired once every carried-over item is closed or tracked elsewhere; its research indexes (agent research, developer workflow, T3 Code evaluation) stay readable in its comments, and the closing summary will link each one.

Pointer: #4450 (the former single organizing tracker) closed on 2026-12-18 once every carried item was filed or moved. The real bugs are #4689 to #4719, the Windows-only checks are in `docs/qa/windows-checks-from-4450.md`, and the research indexes stay readable in #4450's comments. This issue remains the record of AI decisions.

## Later notes

- **Later note, 2026-12-25, on codex.md decision 1 (Codex size).** The
  measurement was done. The sandbox helper programs are left out: with the
  shell off the pinned program never asks for one. The record is in
  `docs/engineering/codex-pin-bump.md` (issue #2570).
- **Later note, 2026-12-25, on item 1 of 2026-12-18 (approval summary
  keys).** The code went further than this item. In the read-only summary,
  Enter now answers nothing and says where the answers are, and Escape means
  answer later (issue #2541, in the changelog under "Agent tasks you can
  trust to stop, wait and ask"). The item's rule still holds: approving always
  takes a deliberate move to Allow.
- **Later note, 2026-12-25, on item 8 of 2026-12-18 (research spikes).** Two
  of the spikes now have findings notes: #2546 in
  `docs/design/spikes/engine-question-forms-spike.md` and #2573 in
  `docs/design/spikes/agent-client-protocol-spike.md`.

## Where these came from

`codex.md` section 12 (Decisions), and `code.md` section 9 and "Decisions made
(Jeff, 2026-11-04)". The platform facts these decisions rest on are in
`docs/design/ai-platform-facts.md` (issue #2594).
