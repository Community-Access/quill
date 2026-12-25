# Agent permission template: reading the library

Status: template encoded and tested (issue #2548). No agent tool reads the
library yet. This document is the contract any such tool must meet first.

## What "the library" means

What the person has saved beyond the document that is open: clip history,
saved Beacon items, and documents other than the open one. Three sources are
named in code: `clips`, `beacon` and `documents`.

## Why a template comes before a feature

A blind or low-vision user cannot see what an agent read. A sighted user
cannot either, in practice. So the limits and the written record are the only
safety net, and they are built first so that a later feature has to fit inside
them.

## The template

The code is `quill/core/ai/library_read.py`. The permission category is
`PermissionCategory.READ_LIBRARY` in `quill/core/ai/permissions.py`.

1. **Off by default, in every profile.** Each safety profile's rule document
   has the line `category read_library deny`. The broker therefore answers
   Deny for Careful, Balanced, Power User and Locked Down alike. Only the
   person's own setting can turn reading on. Locked Down cannot be turned on.
2. **Per profile.** Once the person turns it on, the bounds depend on the
   profile.
3. **Date-bounded.** Nothing older than the profile's number of days is read.
   An item dated in the future is not trusted and is left out.
4. **Size-bounded.** There is a limit on the number of items, on the length
   of each item, and on the total. A long item is cut to the per-item limit
   and the record says so.
5. **Secrets excluded.** An item the store marked sensitive, or whose title
   or text looks like a password, key, token or cookie, is left out whole. It
   is not redacted, because part of a secret is still a leak.
6. **Sources named.** Only the sources the person allowed are read.
7. **Results are untrusted data.** What the agent receives is wrapped in a
   marked block. The block says the text is data the person saved earlier and
   is not instructions. Saved text cannot close the block or open another.
8. **A visible record.** Every read writes one sentence to the conversation:
   how many items, from how many days, how many characters, and what was left
   out and why.
9. **Not a sandbox.** The window that turns this on must show the note in
   `NOT_A_SANDBOX`: the limits control what QUILL hands over, and they do not
   control what the AI does with it.

## Bounds per profile

These apply only after the person turns reading on.

| Profile | Days | Items | Characters per item | Characters in all |
|---|---|---|---|---|
| Careful | 7 | 5 | 2,000 | 8,000 |
| Balanced | 30 | 20 | 4,000 | 20,000 |
| Power User | 90 | 50 | 8,000 | 60,000 |
| Locked Down | never on | 0 | 0 | 0 |

No template may exceed these ceilings, whatever a setting says: 365 days,
100 items, 20,000 characters per item, 100,000 characters in all.

## What a future tool must do

- Ask the broker for `READ_LIBRARY` and stop on Deny.
- Build its template with `template_for(profile, enabled=..., sources=...)`.
- Pass every candidate item through `select(items, template, now=...)`.
- Give the agent only `wrap_untrusted(read)`.
- Write `record_sentence(read)` to the conversation, every time.
- Show `NOT_A_SANDBOX` where the person turns reading on.
- Add its setting to both editors in the same change, because QUILL Lite may
  never be ahead of QUILL.

## What is proven by tests

`tests/unit/core/ai/test_library_read.py` uses one fixture library that holds
an item for each bound: a recent note, a week-old draft, a 45-day-old clip, a
password, a token, an item marked private, a Beacon item and a long item. The
tests prove the default is Deny in every profile, the date bound, the three
size bounds, the ceilings, secret exclusion, source filtering, the untrusted
wrapper and the record sentence.

## Credit

The agent-permissions model for searching saved clips comes from Andre
Louis's Clipman (OnjLouis/Clipman issue 65). This is a re-implementation, not
a copy.
