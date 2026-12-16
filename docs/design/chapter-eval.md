# Measuring chapter finding

A developer note for R-CHAPTERS ("measured first"). It covers how to build the corpus, how to run the score, how to read the numbers, and how to add a finder. Nothing here runs inside the app.

## What it measures

Some podcasts publish their own chapters (`<podcast:chapters>`) **and** a timed transcript (`<podcast:transcript>` as WebVTT, SRT or JSON). For those episodes, the published chapters are the answer. The harness hides them, lets a finder guess from the transcript, and compares the guess with what the publisher wrote.

A clue is kept only if it moves these numbers. A clue that does not is dropped, however sensible it sounds.

## The pieces

- `quill/core/podcasts/chapter_eval.py` is the scorer. It is pure and strict-typed.
- `quill/core/podcasts/chapter_eval_cases.py` holds the case format and the corpus loader.
- `quill/core/podcasts/chapter_segment.py` is the shipped tier 3 segmenter. `chapter_inference.py` re-exports it.
- `quill/core/podcasts/chapter_finders_experimental.py` holds the finder registry and the variants under test. **Nothing in the app imports it.**
- `quill/tools/chapter_eval_corpus.py` is the corpus builder. It needs the network.
- `quill/tools/chapter_eval_feeds.json` is the committed feed list: show names and feed addresses only.
- `quill/tools/chapter_eval.py` is the harness. It works offline.
- `tests/unit/core/podcasts/fixtures/chapter_eval/` is a three-case synthetic corpus, written for the tests.

## Building the corpus

The builder is run by a person, never by the app, and it is the only part that reaches the network:

```
python -m quill.tools.chapter_eval_corpus probe --feeds quill/tools/chapter_eval_feeds.json
python -m quill.tools.chapter_eval_corpus build --feeds quill/tools/chapter_eval_feeds.json
```

- `probe` reads each feed and says how many of its newest episodes carry both tags. It reads no transcripts.
- `build` keeps up to `--per-feed` episodes per feed (default 3), looking at the newest `--scan` episodes (default 25). It skips episodes with fewer than `--min-chapters` published chapters (default 3), and it skips transcripts that carry no timings.
- `--with-audio` also downloads each episode's audio, for the silence tier. It is off by default because of size.

Feeds, chapters and transcripts are fetched and parsed by Cast's own code: `feed_reader.fetch_and_parse_feed`, `chapters.fetch_and_parse_chapters` and `transcripts.fetch_transcript_cues`. The audio download is the tool's one fetch of its own, and it has an entry in the network egress audit.

**The corpus lives outside the repository**, by default in `%LOCALAPPDATA%\QuillVille\dev\chapter-eval\`. Transcripts are other people's copyrighted work, so only the feed list is committed. Everything downloaded is treated as data: it is parsed as JSON, WebVTT or SRT, and never executed.

### The case format

There is one JSON file per episode, at `<show>/<episode>-<hash>.json`:

```
{
  "format": "quill-chapter-eval/1",
  "episode_id": "...", "show_title": "...", "episode_title": "...", "feed_url": "...",
  "duration_ms": 3600000,
  "chapters": [{"start_ms": 0, "title": "Intro"}],
  "cues": [{"start_ms": 0, "end_ms": 4100, "text": "...", "speaker": ""}],
  "audio_path": "optional, relative to the case file"
}
```

Files whose names start with `_`, such as the builder's `_manifest.json`, are not cases.

## Running the score

```
python -m quill.tools.chapter_eval run
python -m quill.tools.chapter_eval run --candidate pause --candidate signposts
python -m quill.tools.chapter_eval run --tier cascade --json
python -m quill.tools.chapter_eval list
```

- `--corpus DIR` points at another corpus. The default is the folder above.
- `--tier transcript|silence|cascade` picks the baseline. The default, `transcript`, is the shipped tier 3.
- `--candidate transcript-old` scores tier 3 as it was before 15 December 2026, for comparison.
- `--candidate NAME`, which may be repeated, adds a finder from the registry. Each one is printed beside the baseline with the differences.
- `--json` prints the same numbers, plus one row per episode, as JSON.

The report is plain text, one line per row, with no box drawing, so it reads well with a screen reader.

## Reading the numbers

**Boundaries.** A "break" is the start of every published chapter except the opening one. A start within the first second counts as the opening.

- Guesses are matched to breaks one-to-one, greedily, nearest pair first.
- **Precision** is the share of guesses that matched a real break.
- **Recall** is the share of real breaks that were found.
- **F1** is their harmonic mean.

Each is reported at 15, 30 and 60 seconds. 30 seconds is the headline: a break within half a minute is one a listener would accept as the same break. The gap between the three tolerances tells you whether a finder is roughly right or exactly right.

**Micro and macro.** Micro pools every break in the set. Macro averages the episodes. Shows with many short chapters dominate micro, so read both.

**Mean offset** is the average distance of the matched breaks, at each tolerance.

**Pk and WindowDiff** are the standard segmentation error rates. Lower is better, and 0.0 is perfect. Both slide a probe across the episode in one-second steps. The probe is half the mean published section long.

- Pk asks whether the two ends of the probe are in the same section, for both answers.
- WindowDiff asks whether the probe holds the same number of breaks. That makes it harsher on a finder that cuts one section into several.

Proposing nothing, or proposing everything, scores near 0.5.

**Title overlap** is the Dice overlap of the content words in a guessed title and in the matched published title. It is case-folded, and function words and numbers are dropped. It is reported for later work on naming. It is never the headline, because a good title can share no words with the publisher's.

**The `even` floor.** `even` cuts the episode into equal slices, as many as the publisher wrote. It knows the count and nothing else. A finder that loses to `even` knows less about where the breaks are than the episode's length does.

## Adding a finder

Write a function in `chapter_finders_experimental.py`. It takes an `EvalCase` and returns a list of `Mark` (start in milliseconds, plus a title), or `None` when it cannot run on that case. Then add one line to `FINDERS`.

- A finder may read `case.cues`, `case.duration_ms` and `case.audio_path`.
- It must never read `case.chapters`, because that is the answer. `test_finders_never_read_the_answer` runs every finder with the chapters removed and fails if the result changes. `even` is the one documented exception: it reads the count.

Run it with `--candidate NAME`. Keep it only if it beats the baseline at 30 seconds without making Pk and WindowDiff worse, and say in the pull request which shows it helped and which it hurt. Wiring a finder into the app is a separate change, and it comes after the evidence.

## Baseline and first variants, 15 December 2026

The corpus has 27 episodes from 9 podcasts, 3 each: Podcasting 2.0, No Agenda, Practical AI, LINUX Unplugged, This Week in Bitcoin, Build Your SaaS, Podcast Insider, School of Podcasting and The Audacity to Podcast. There are 460 published breaks. Moe Factz was dropped because its chapter files could not be read.

**Baseline: the shipped tier 3 (`transcript`), micro.**

| Tolerance | Precision | Recall | F1 | Macro F1 | Mean offset |
|---|---|---|---|---|---|
| 15 s | 13.6 | 11.7 | 12.6 | 11.3 | 6.5 s |
| 30 s | 21.7 | 18.7 | 20.1 | 19.2 | 13.0 s |
| 60 s | 37.9 | 32.6 | 35.0 | 33.1 | 25.5 s |

- Pk is 0.475 and WindowDiff is 0.519.
- The finder proposed 396 breaks against 460 published.
- Title overlap is 4.6%.
- The `even` floor scores F1 27.9 at 30 s, and its Pk is 0.495.
- `cascade` equals `transcript`, because the corpus has no audio, so the silence tier cannot run.

**The variants (F1 at 30 s, micro, with the change against the baseline).**

| Finder | F1 at 15 s | F1 at 30 s | F1 at 60 s | Pk | WindowDiff |
|---|---|---|---|---|---|
| `transcript` (baseline) | 12.6 | 20.1 | 35.0 | 0.475 | 0.519 |
| `depth` (control) | 15.3 (+2.7) | 22.9 (+2.8) | 36.2 (+1.2) | 0.457 | 0.489 |
| `pause` | 18.0 (+5.4) | 26.5 (+6.4) | 37.2 (+2.1) | 0.445 | 0.480 |
| `signposts` | 15.4 (+2.8) | 23.5 (+3.4) | 35.7 (+0.7) | 0.458 | 0.492 |
| `pause+signposts` | 17.2 (+4.6) | 25.5 (+5.4) | 35.9 (+0.9) | 0.450 | 0.482 |
| `pause-order` | 12.5 (-0.1) | 20.6 (+0.5) | 35.1 (+0.1) | 0.473 | 0.520 |
| `signposts-order` | 13.5 (+0.9) | 21.2 (+1.1) | 35.2 (+0.2) | 0.473 | 0.518 |
| `pause-snap` | 12.4 (-0.2) | 19.4 (-0.7) | 34.6 (-0.5) | 0.475 | 0.520 |
| `signposts-snap` | 13.1 (+0.5) | 20.8 (+0.7) | 34.8 (-0.2) | 0.473 | 0.518 |

How to read it:

- A clue only helps once candidates that are too close together are settled by **depth** rather than by time order. With the shipped earliest-wins rule (`-order`), a shallow dip just before a clue shuts the clue out, and both clues come to about nothing.
- `depth` on its own is worth about 3 points.
- A pause of 2 s or more, on top of `depth`, is worth about 3.6 more. It helped in 6 of the 9 shows, tied in 2, and cost about 3 points in 1 (School of Podcasting).
- Signposts fire rarely in this corpus, a few times an episode at most, and add about 0.6 over `depth`.
- Adding signposts to pauses made things slightly worse.

Limits of this measurement:

- 27 episodes is small, so a difference of a point or two is within noise.
- Some publishers' chapters are fine-grained. Podcasting 2.0 and No Agenda average 36 and 40 chapters an episode, often single songs, messages or clips, and these dominate the micro numbers.
- Some hosting platforms offer machine-made chapters. The corpus does not record which publishers wrote theirs by hand.
- Only Practical AI and Build Your SaaS mark speakers, so a speaker-change clue cannot be measured here yet.
- No audio was downloaded, so the silence tier was not scored.

## Promoted: depth thinning and the pause clue, 15 December 2026 (#4464)

The `pause` variant is now the shipped tier 3, in `chapter_segment.py`:

- Close candidate breaks are settled by depth, deepest first, not by time order.
- A gap of 2 s or more between one line's end and the next line's start lowers the cohesion score there by one spread.
- The parser now keeps each cue's end time (WebVTT, SRT and Podcasting 2.0 JSON). A transcript without end times gets no pause clue, and the finder then behaves like `depth`.

The old finder stays in the registry as `transcript-old`. `test_the_pause_variant_is_the_shipped_finder` holds `pause` and `transcript` together. Nothing changes for an episode with chapters of its own: the feed's chapters, ID3 chapters and show-note times are still asked first, and an inferred list never replaces them.

**Before and after, micro, on the same 27 episodes.**

| Finder | F1 at 15 s | F1 at 30 s | F1 at 60 s | Pk | WindowDiff | Breaks proposed | Title overlap |
|---|---|---|---|---|---|---|---|
| Before (`transcript-old`) | 12.6 | 20.1 | 35.0 | 0.475 | 0.519 | 396 | 4.6% |
| After (`transcript`) | 18.0 (+5.4) | 26.5 (+6.4) | 37.2 (+2.1) | 0.445 | 0.480 | 363 | 5.8% |

- Precision at 30 s rose from 21.7 to 30.0, and recall from 18.7 to 23.7. Macro F1 at 30 s rose from 19.2 to 25.6.
- At 30 s it is still just below the `even` floor (27.9), but 1.4 points from it rather than 7.8.
- Title overlap rose only because different breaks were matched. The titles are made the same way.
- The three synthetic fixtures score 100 before and after.

## Titles without AI, measured: nothing promoted, 15 December 2026 (#4465)

Five ideas for naming a section without AI were measured as `title-<idea>` variants. They live in `quill/core/podcasts/chapter_titles_experimental.py`, and nothing in the app imports them. Each variant uses the shipped breaks, so only the title overlap moves.

Every idea's title first passes the same listening rules (`tidy_title`): 2 to 6 words, sentence case, no filler such as "so", "um" or "you know", no trailing "and" or "the", and never a cut word. When an idea has nothing to offer, the tidied opening is used instead.

| Variant | What it names a section from | Title overlap |
|---|---|---|
| `transcript` (shipped) | The first 60 characters, cut at a word | 5.8% |
| `title-opening` | The first sentence, tidied | 4.4% |
| `title-tfidf` | The three most distinctive words against the episode's other sections | 6.4% |
| `title-tfidf-2` | The same, two words | 5.3% |
| `title-phrase` | The longest run of content words in the first sentences | 6.4% |
| `title-question` | A question of 3 to 6 words asked near the break | 5.4% |
| `title-entity` | A name said at least twice in the section | 5.1% |
| `title-entity+tfidf` | The name, else the distinctive words | 6.0% |

The bar was about 2 points above the baseline, which is the noise on this corpus. The best ideas gain 0.6 over the shipped titles, and 1.8 over the 4.6% measured before #4464. Neither clears the bar, so **nothing was promoted**, and the shipped titles are unchanged.

What the numbers hide:

- The two best ideas sound worse than they score. `tfidf` gives word lists such as "Disaster mine and torn", and `phrase` gives fragments such as "Case I'm".
- Tidying the opening costs overlap (5.8% to 4.4%). The shipped title carries about ten words, and shorter titles have fewer chances to share a word with the publisher's.
- Questions of 6 words or fewer are rare near a break, so `question` mostly falls back to the opening.
- Publishers' titles are often wordplay ("The Sipping Sage") or numbered lists, which no word-picking idea can match. Naming may need AI, or a different measure than word overlap.
