# SwiftLetter: Michael's side (parked)

Parked on 2026-11-28 at Jeff's direction. This was item 20 of `report.md` (SwiftLetter Phases 2 and 3 and the Scribe commands, Michael's order). It is Michael's work to direct: nothing merges until he has verified it, and Phase 2 and Phase 3 start only after his review of Phase 1. It was taken off the numbered list so the list counts only work we can finish ourselves; this file keeps all of it. To resume, move it back into `report.md` as a numbered item.

Former table row: 20 | SwiftLetter Phases 2 and 3 and the Scribe commands (Michael's order) | Large | New sessions | Michael's review of Phase 1


**Waiting on Michael (payown), no action from us until he replies:** review of `27b9da596` on `feat/swiftletter` (Jeff merged #1999 and #2000 there before Michael's answers; nothing from it has shipped); review and merge of payown/SwiftLetter #12 (lock), #13 (stored content), #17 (review state), #14 (test), #15 (row fields and the InnoDB sentence), #16 (GPL LICENSE; the release ZIP doesn't package the root LICENSE; PhpWord is LGPL-3.0-only), #18 (dashboard WCAG 2.2 AA) and #19 (macOS shortcuts). #11 is merged; it runs twice on branch PRs, so limit its `push` trigger to `main`. #18 and #19 conflict on `CLAUDE.md` and `build/`: the second to merge rebases and runs `npm run build`.

**Unanswered questions to Michael:** the cut-off answer to item 1; anyone else to include (item 37); whether his editor branch builds on #2003 or we rebase onto it; merge order; whether Restore's confirmation moves into the dialog Delete uses (the versions route gives only `user_id`, so Restore buttons show version and time, not who). **Our follow-ups from #17:** announce the sidebar's change to "changed" after a save; give "Changed since review" its own colour. **Not yet verified:** no real screen-reader run (NVDA, JAWS, Narrator and braille, item 29); `tests/browser-local.cjs` not run; nothing on Michael's Local site; the 1.1.0-rc.1 install on our test site (item 34; back up first; fictional content; an editor and a contributor; the stale-save test); the live 1.1 tests (open, contributor save, 412, 409, Reopen); the ear check of the opening sentence and refusal dialog.

**Michael's rules:** nothing to `main`; nothing merges until he has verified it; server work on branches from `feat/quill-article-save`, one change per branch with a regression test. Phase order: Phase 1 (done), then Phase 2 (versioned reorder, item 15; then revision-based review and history, item 16), then Phase 3 (DOCX export job API, 19; authenticated REST download, 20; split audio by article with the consent notice from the API, 18; DOCX import keeping alt text and structure with private draft images, 21; alt text only as an editable suggestion, 22), then the Scribe commands (items 31 and 32). Newsletter delete must go to Trash before QUILL exposes it (17). The QUILL editor and the Markdown or HTML round trip (13) are covered by #2115; stop the remote save if QUILL can't preserve something. Finish the Section 1 server fixes before 1.1.0 final, in this order: lock check, stored content returned, review reset, and a test that a published newsletter waits for review (24). The QUILL guide chapter and F1 help (30). Item 35: the macOS wording is Jeff's open decision.

**Decisions that shape the code** (Michael's answers of 2026-11-22; the numbers are his; the full Q&A is in the backed-up `michael.md`):

- 1: the live newsletter and its Word file stay unchanged until review.
- 2: another user's active post lock returns 409 with "Pat Reyes is editing this article in WordPress. Your changes are still in QUILL." Expired and own locks don't block; no automatic retry.
- 3: 412 stays small; Compare with Site fetches the article through the authenticated edit route.
- 4: the save answer returns the stored title and content plus `edit_version`; QUILL tells the editor when WordPress changed the content and uses the stored version as the next baseline; it never silently replaces the local copy.
- 5 and 6: a title-only rename or a text-changing restore clears review. The slug `changed` means "Changed since review". The three states are Reviewed, Not reviewed and Changed since review; only Reviewed counts toward publishing; the old reviewer and time are kept as history.
- 7 and 8: `modified_gmt` and `modified_by` on article rows (`null` shows "Editor unknown"); `can_edit` is separate from `can_review`.
- 9: use the array order and show "3 of 8"; never re-sort.
- 10: speak `message` verbatim and never read the code aloud.
- 11: accept 1.x, refuse 2.x once; missing flags mean off.
- 12: keep the three-page limit and More, and say how many remain; no search or status filter in Phase 1.
- 14: self-hosted WordPress only for Phase 1.
- 15: reorder uses a version token, the request names every article once, 409 returns the current order, no automatic retry.
- 17: copy makes a separate article.
- 20: use a REST download route with `Cache-Control: private, no-store`.
- 23: QUILL uses its own AI only on explicit request.
- 26: WCAG 2.2 AA; the dashboard list is set.
- 27: use `event.code` on Mac.
- 28: CI contract tests run against a disposable WordPress with InnoDB, with shared fixtures.
- 31: BRF, DAISY, MP3 and EPUB come from Scribe from the approved DOCX after confirmation; don't send files back to SwiftLetter automatically; a separate "Attach to Newsletter" action comes later.
- 33: Michael will approach Mike at Pneuma himself; SwiftLetter must not reuse QUILL's client ID.
- 35: Michael develops on macOS 27.0.1, Apple Silicon, Python 3.14.10; shared SwiftLetter code must keep working on Mac though QUILL's next release is Windows-only.
- 36: Jeff may push follow-up commits to the #1999 and #2000 branches; `changed` is the slug; keep the `review_confirmed` fallback.
- 38 to 40: LICENSE is GPL-2.0-or-later; stop tracking `.claude/settings.local.json`; remove the committed exports and ZIPs from the tree, with no history rewrite for now.
