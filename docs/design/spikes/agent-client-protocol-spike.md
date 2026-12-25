# Spike: external command-line agents and the Agent Client Protocol

Status: written 2026-12-25 for issue #2573. It came from `code.md` section 3.7
(the Agent Client Protocol watch item) and point 4 of the parked AI agent
workbench plan.

**Decision: no-go.** QUILL does not become an Agent Client Protocol client,
and no external command-line agent is added. This keeps the decision recorded
on 2026-11-04 ("do not build on ACP in this release; re-read it after").
Nothing was built and nothing under `quill/` was changed.

## The question

The Agent Client Protocol, ACP for short, lets an editor host an agent made by
somebody else. In ACP the editor, not the agent, can provide file reads and
writes, terminals and permission questions.

That is the attraction. If QUILL were an ACP client, one piece of work could
bring in many agents, and every edit would still go through Review Changes.
Blind developers already use agent programs in terminals that are hard to
read. A session that reads well and can be steered, whichever engine is behind
it, is the ground QUILL can defend.

So the question was: has ACP matured enough to build on, and should QUILL add
an external command-line agent now?

## How this note was made

It was written from three sources only:

- the text of issue #2573;
- the retired plan documents in git history (`code.md` section 3.7 and its log
  entry of 2026-11-04, and the parked AI agent workbench plan, all at commit
  `dd8fb1ef3`);
- QUILL's own code under `quill/core/ai/harness` and `quill/ai_packs`.

**No web research was done for this note.** It does not re-read ACP as it
stands today. It records the last re-read, the decision, the reasons, and what
would reopen it. The re-read that the issue asks for is still to be done by a
person, and "What would reopen this" below says when.

## What the last re-read found (2026-11-04)

From the plan's own log:

- GitHub Copilot CLI's ACP server was still a public preview.
- Codex and Claude reached ACP only through adapters. Some of those adapters
  were third-party.
- Sources disagreed about which adapters were official.

The plan's earlier text marked its description of ACP as "inferred from the
ACP design as published, to verify before any work". So even the attraction
above is a reading of the design, not something QUILL has run.

## What QUILL's code shows

QUILL already has the layer an ACP client would plug into, and it already
does the thing ACP was wanted for.

- **One session contract.** `ToolSession` in
  `quill/core/ai/harness/__init__.py` is five members: a session id, `run`,
  `cancel`, `send` and `end`. Every engine that can do a task implements it.
- **Three engines behind it today, each through its maker's own interface.**
  GitHub Copilot through the Copilot SDK
  (`quill/ai_packs/copilot_tool_session.py`), Codex through its app-server
  (`quill/core/ai/harness/codex.py`), and Claude through the Claude Agent SDK
  (`quill/ai_packs/claude_tool_session.py`). QUILL's own loop serves own-key
  and local models (`quill/core/ai/harness/loop_session.py`).
- **The editor already provides the tools.** Each engine is given QUILL's own
  tools and nothing else by default. Every write goes through Review Changes
  and every command through an approval question. An engine's own file, shell
  and web tools are off until a person turns them on for one project, and
  they still ask each time (`quill/core/ai/vendor_tools.py`).
- **Permissions are already QUILL's.** Each engine's permission request is
  turned into the same accessible approval window, and a request QUILL does
  not offer is refused and logged.
- **No ACP code exists.** There is no ACP client, adapter or dependency in
  the tree. The plan's research into Copilot CLI's ACP server was noted as
  "investigated while planning, but QUILL does not use either interface".

So ACP would not give QUILL anything it lacks for the three engines it has.
Its value would be a fourth, fifth and sixth agent for one integration.

## Why no-go

1. **It was a preview, reached through adapters QUILL does not control.** A
   blind user learns about a protocol change only when a task breaks. QUILL
   limits that risk with pinned versions and thin adapters over interfaces
   the vendors themselves publish. A preview protocol with third-party
   adapters in the middle adds a layer that can change without notice, with
   nobody QUILL can ask.
2. **The engines people have are already covered.** Copilot, Codex and Claude
   each work through their own interface, with a fake-engine test suite for
   each. Replacing three working adapters with one preview protocol would be
   a rewrite for no gain to the person using it.
3. **The promise ACP was wanted for is already kept.** Review Changes, the
   approval question, the checkpoint before each turn and Undo Last Turn sit
   in QUILL's own tool layer. They do not depend on the protocol.
4. **The permission window would still be QUILL's work.** ACP moves
   permission prompts to the editor, and that is good. It does not make them
   accessible. Each agent's prompts would still need translating into
   QUILL's approval window, one agent at a time, which is the work an adapter
   already is.
5. **There is a rule about terminals.** The parked plan says: add external
   command-line agents only one at a time, and only where an adapter can
   translate their events and permissions into QUILL's own accessible stream
   and gate. Never pass a terminal through and call it accessible. Never
   default to bypass. No external agent has been shown to meet that.
6. **The order of work says not yet.** The AI decisions of record
   (2026-12-18, item 8) put the research spikes after the editor waves. And
   the issue lists a dependency, the shared session contract, that comes
   first.

## What would reopen this

Re-read ACP, and write a new dated section here, when any one of these is
true:

- ACP leaves preview for GitHub Copilot CLI.
- An engine QUILL already ships publishes its own ACP adapter, kept current
  by that engine's maker.
- People ask for an agent that QUILL can reach no other way.
- A vendor withdraws the interface QUILL uses today and offers ACP in its
  place.

A go then needs all of these, in this order:

1. The re-read, from the protocol's own published documents, with the date.
2. One agent only, behind the existing `ToolSession` contract, with a fake
   agent and tests like the ones Copilot and Codex have.
3. The agent's file reads and writes, terminals and permission requests all
   served by QUILL: writes through Review Changes, commands through the
   approval question, nothing passed through a terminal.
4. The engine gates G1 to G6 passed for that agent, as for every engine.
5. The agent built in the shared package, so QUILL Lite gets it in the same
   change.

## What is left open

- The re-read itself. This note is the record of the standing decision, not a
  new look at the protocol.
- Whether the answer on which adapters are official has changed since
  2026-11-04. That is the first thing a re-read should settle.
