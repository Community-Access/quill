# QUILL release work • 12 December 2026

Inventory at 04:36 UTC on main `6665bd3efd07e0198d47fb29c92ee969666a83fc` with local verification updates below. **Hold release.** Work on Cast first and Radio next. Follow #4164 in order for clearance. Check installation, runtime and recovery first, then library preservation, then network and privacy, then UI lifetime and responsiveness. The intended handoff remains Radio Beta before Cast. Publishing and the subsequent soak are separate decisions. This log supplements #2273 and #2262. [Prior evidence and original plan](https://github.com/Community-Access/quill/blob/b2d24a9319937cb08be716af6f8bc63e4e5d65ce/in.md).

## Integration checkpoint at 05:02 UTC

**18 active commitments remain in scope.** Keep iHeart on with its present defaults and behavior. #3955 remains open, #4205 is paused, and no provider authorization or permission to publish follows from this deferral. The 71 deferred UI rows have a different unit and are unchanged.

The current local combination `9e8779ef8e191569df1629f88caf59c675605472` leaves #4205 out and includes #4207, #4208 and #4209. Across the changed tests and two additional update entry points, 473 passed, 16 skipped and the same two Windows-only checks failed on Linux. The docs artifact check and type checks on 26 core files passed. This supersedes the earlier integration for product behavior.

The main branch was still `6665bd3e` at the integration check. The table below records the earlier results on a disposable combined tree, `b46bbdb14b2c3f29e3bbb399ae0d70a94a0d7ad8`, with 20 open PRs. No release channel changed.

| Scope | Evidence |
|---|---|
| #4164 and #4163 combined | All 20 heads merged locally without conflicts. Across 37 changed test files, 452 passed, 16 skipped and two Windows updater tests failed on Linux because of Windows path semantics and the absence of cmd.exe. [Both passed on Windows for #4175](https://github.com/Community-Access/quill/actions/runs/48928700368/job/150488101793). The combined tree still needs Windows validation. |
| Preservation and order | 223 checks passed together, including RFC 2822 sorting in quick plays and queue selection, retention, stale saves, Radio conflicts, note transactions and the local schedule. These overlap the first run. The persistence audit classified 339 sites, with one stale entry and 16 versioning backlog entries. Ruff and formatting passed across 104 files, strict type checks passed on 25 core files, module and documentation checks passed. |
| Windows selection | Subsequent #4207 on `6e1c595d` found two more paths within gate 9. A portable launcher could be mistaken for its installed shared runtime. A missing ZIP could produce a Setup offer. Nine Check for Updates cases failed first, 28 focused checks passed after the change with local release fixtures. The old executable remains unchanged. |
| CI | #4170, #4175, #4176, #4177 and #4178 passed 14 jobs each. The required Windows coverage job was still queued for each. #4179 had a required unrelated sign-in test failure on shard 7. Retry that job through the usual workflow when the run finishes. |
| Website | Merges to main that touch docs trigger GitHub Pages. [#4168](https://github.com/Community-Access/quill/actions/runs/48927356568/job/150480988237) and [#4172](https://github.com/Community-Access/quill/actions/runs/48929427708/job/150487759649) triggered successful automatic deployments. Hold #4176, #4178 and #4209 pending clearance for website publication. No app release was made. |

For historical comparison only, the earlier combined tree used #4170, #4175, #4176, #4177, #4178, #4179, #4181, #4184, #4185, #4186, #4187, #4193, #4199, #4200, #4201, #4202, #4203, #4204, #4205 and #4206. It excludes #4207, the held Community Picks patch and the follow-up Cast guide. The main-branch inventory below stays at its stated snapshot until the fixes land.

## What still blocks release?

Keep the original 19 IDs for traceability. Five P0 groups, three P1 groups, three active release checks and seven parallel Capture requirements remain in scope. ID 11 is deferred. A PR number indicates work in review unless a merge is recorded below.

| ID | Blocks Cast or Radio? | User impact and evidence | Remaining work |
|---|---|---|---|
| 1 | Yes | Companion setup needs a published checksum. #4176 reproduced six failures and passed 50 local checks. | Verify CI and merge. #3850 has broader coverage. |
| 2 | Yes | Podcast downloads must respect destination policy at initial and redirected requests. #4185 passed 155 offline checks. | Verify CI and merge without removing ordinary HTTP support. |
| 3 | Yes | An edit after Community Picks approval needs a fresh review. Local `1ae7d847` failed closed on missing or ambiguous history. Eight regressions reproduced, 199 checks passed after repair. | Publication hold. The main-branch script path can trigger a signing and publishing workflow. Obtain a safe integration route before landing. |
| 4 | Yes | #3844 member #3242 could delete the sole local copy of an import via retention or Recently Expired. #4199 reproduced ten losses with disposable files. All 144 checks passed after repair including reclaimable downloads. | Verify CI and merge. |
| 5 | Yes | #3843 member #3249 needs serialized note edits, strict reads and preservation of unknown fields in #4186. #3558 is a separate acceptance test within this group. #4166 already stops stale Radio writes. #4200 retries a single conflict against the same show and refuses an unreadable library. | Verify both PRs. #4186 passed 89 checks including two real processes writing a disposable store. Radio browse and refresh passed 57 checks including another writer changing position, follows, folders and interval. |
| 6 | Yes | Cast schedules used the wrong hour near DST. #3859 members #3532 and #3268 failed eight checks. Local `2d27ffe1` passed 49 checks each in UTC and New York and 19 in Kathmandu. | #4203 awaits CI. Independent ordering tests passed in the combined tree. |
| 7 | Yes | Cast actions can lose edits or block operation. #4177 retains play position through refresh, #4178 protects existing exports, #4179 rechecks a late feed lookup, #4181 clears stale episode targets, #4186 guards note deletion, #4187 and #4193 move slow work off the UI. Filtered filing could choose the library root by mistake. | Land scoped changes. Four folder regressions reproduced and 29 checks passed on #4204. Real FFmpeg exported new numbered names while preserving originals. |
| 8 | Yes | Radio catalog outages or incomplete input could replace usable data. #4184 covers acceptance and recovery with fixtures. | Verify CI and merge. No live catalog change. |
| 9 | Yes | Windows installation, upgrade, restart and rollback passed on a disposable preview below. | Verify #4207 and #4208, the final candidate and remaining recovery scenarios in #3964. |
| 10 | Yes | Cast Play through Radio must survive a damaged earlier queue entry. Local `ebe57d40` reproduced a timer exception and passed 124 focused checks with a synthetic profile. | Land #4202 and verify actual process coexistence on [#4208 hosted Windows](https://github.com/Community-Access/quill/actions/runs/48933593674). The historical baseline passed a fresh installed and portable rollback with both profiles intact. The paired candidate remains pending. |
| 11 | No | Deferred by the release owner. Keep iHeart unchanged. | Leave #3955 and #4205 open and paused. |
| 12 | Yes | Stable users need accurate instructions. #4168 separates Radio 3.0.4 guidance from preview work. | Combined Cast guide and tutorials in #4209 passed HTML parity, ZIP, XHTML and docs checks. Recheck release-facing guides against the integrated builds and the actual live link before release. |

## Capture #4163

#4206 at `31f43f1b` integrates items 14–19 on the exact head of #4170. The combined focused run passed 164 checks with 32 skips. A broader pass had 380 passes, 82 skips and one wx test that could not open a Linux display. [Windows packaging](https://github.com/Community-Access/quill/actions/runs/48932882483/job/150499194331) passed. Installed and portable main windows opened and exited cleanly, with isolated portable data. Synthetic preflight, first packet, pause, resume and unmute checks confirm that startup mute also covers the recording probe. The guide and PRD have HTML and EPUB copies.

These seven commitments apply to Capture. None is a separate Cast or Radio release condition.

| ID | Blocks Cast or Radio? | Feature | Evidence still needed |
|---|---|---|---|
| 13 | No | #4170, default-off system audio with explicit default-No consent, no automatic fallback and separate mic. | 38 focused checks and Windows package run 48928600300 passed. Verify remaining CI and physical Windows routing. |
| 14 | No | Select a verified app file before launch, reject changed files, ambiguous matches and unapproved sources. | 44 offline checks passed. Integrate startup mute and verify on Windows. |
| 15 | No | Persist source choices, track assignments, levels, positions and mute without persisting system audio consent. | Recheck restored devices and app identities in the combined host. |
| 16 | No | Stereo placement by source or track with exact values and Center. | 39 focused controls and FFmpeg checks passed. Verify final combined mix. |
| 17 | No | Test one source using its gain and position without recording the sound. | Synthetic chime tests passed. Check actual routing and isolation. |
| 18 | No | Live monitor plus original offline music and speech. | Synthetic headphone sink passed channel and gain checks. Physical devices remain untested. |
| 19 | No | Replay a five-second excerpt, compare and undo. | Synthetic monitor produced 240,000 stereo frames and discarded the excerpt. Check integrated controls, cancellation and device loss. |

Zero percent level represents a −60 dB floor. Mute is a separate control. All device and process tests above used controlled substitutes unless explicitly identified as Windows package runs.

## Windows evidence

[#4175 hosted candidate](https://github.com/Community-Access/quill/actions/runs/48928700354/job/150485383666) and [baseline](https://github.com/Community-Access/quill/actions/runs/48928700354/job/150485383930) passed on `c1cad70796b3515753ffa7d2cf9eadaf2186e440`. The pinned official 3.0.4 installed and portable launchers opened visible windows before and after the upgrade to unsigned 3.0.5-dev.20261212.6 and rollback. Installed runtime changed from 3.13 to 3.14-dev and back. The portable copy used its own pythonw. Separate synthetic profiles retained stations, nicknames, folder, volumes, podcast subscription, manual refresh, sort and 123-second resume through restart, rollback and uninstall. Missing setup recovery was exercised.

- Setup SHA-256 `d19ea5a615e26691d327e66fe76c419f7a73611d01ea2c4e9a90842584287115`
- Portable SHA-256 `05af303eeaf8a143f9b18e859d334e7dbf40da0c7fd5645f1dbdbe3fd65f2f1d`
- The old portable launcher failed from a path with spaces. The baseline used a simple path. The updated launcher passed the spaced path check. This exercised the checked-out update helper. The old download UI, standard-account prompts, failure on first launch and a final 4.0 build remain unverified.

## Landed evidence

- #4169 `2ac3a636`, #4166 `b19ee099` shared library revision protection, #4168 `1647d4a3` Radio device, search, portable, alarms and guide, #4174 `18e124f3` runtime repair. #3964 exit-to-tray has 11 Windows checks and 12 local command combinations.
- #4173 `9480349a` closed #3813 after 63 focused checks and [Windows privacy and list tests](https://github.com/Community-Access/quill/actions/runs/48922141124/job/150463684030). #4167 `8e859df2` closed #3809 after all 23 rows, 44 focused checks and 101 popup lifetime checks with [Windows CI](https://github.com/Community-Access/quill/actions/runs/48922135451/job/150463778585).
- Weather #4171 `82afd098` passed 75 native Windows alert tests. Scan #4172 `6665bd3e` passed 157 with two skips plus [unsigned Windows setup, OCR, PDF, two launches and uninstall](https://github.com/Community-Access/quill/actions/runs/48925807799/job/150476841329). Physical braille and scanner hardware remain untested.
- #3811 newest remembered search now uses index zero. #3907 `21456403` passed the focused newest-query regression on main.

## Inventory and deferrals

At the snapshot above, 16 directly relevant open issues or trackers were #4164, #3806, #3807, #3808, #3810, #3811, #3812, #3814, #2222, #2223, #2249, #2250, #2247, #3996, #4163 and #3955. Another 23 shared or mixed trackers contain related references. They are #3865, #4056, #3964, #3843, #3844, #3845, #3846, #3847, #3848, #3850, #3852, #3854, #3855, #3859, #3862, #2257, #2258, #2261, #2262, #2273, #2233, #2246 and #3842. These are source IDs, with overlapping criteria. No excluded-product count was inferred from the repository total.

Of the original 96 unchecked UI rows, 16 were verified and 80 remain in the nine families. **Nine map to active work and 71 are deferred** within that set. #4163 contributes seven separate active requirements. Shared family cross-references such as #3249 and #3558 are counted once under the same preservation group. No repository-wide deferred total is established. A row below records the first source location from the issue for lookup and preserves the whole original criterion, including multi-file cases. A deferred row has no new verification claim.

**No release block assigned in this pass** to other proposals or unrelated work. Leave deferred tickets and PRs open. No duplicate consolidation. #3525 public OAuth import remains disabled by `future.youtube_oauth`. Skip other apps, including Lite, Transcribe, Beacon, Converter, editor and standalone Studio work, the multi-app guide audit, GitHub integration, WordPress, QUILLPress and Auphonic. Retain required shared CI. Signing and hands-on JAWS, NVDA, Narrator and braille checks are deferred. The #4163 manual matrix retains microphone keys, button announcements, application inclusion and track controls for later.

| UI family | Unchecked | Active | Deferred |
|---|---:|---:|---:|
| #3806 | 2 | 1 | 1 |
| #3807 | 13 | 2 | 11 |
| #3808 | 19 | 2 | 17 |
| #3809 | 0 | 0 | 0 |
| #3810 | 23 | 2 | 21 |
| #3811 | 14 | 0 | 14 |
| #3812 | 6 | 0 | 6 |
| #3813 | 0 | 0 | 0 |
| #3814 | 3 | 2 | 1 |

| Family | Source in reported revision | Active work or disposition |
|---|---|---|
| #3806 | `quill/ui/podcasts/chapter_analysis.py:186-205` | Deferred |
| #3806 | `quill/ui/podcasts/new_feed_dialog.py:119-169` | #4179 |
| #3807 | `quill/ui/podcasts/feed_check_dialog.py:251-282,354-356` | Deferred |
| #3807 | `quill/ui/podcasts/episode_notes_dialog.py:123-156` | #4186 |
| #3807 | `quill/ui/podcasts/now_playing_window.py:149-165,507-521` | Deferred |
| #3807 | `quill/ui/podcasts/save_snapshot.py:69-118` | #4177 |
| #3807 | `quill/ui/radio/captions_window.py:169-192,109-115` | Deferred |
| #3807 | `quill/ui/radio/favorites_manager_dialog.py:257, 372, 426-427` | Deferred |
| #3807 | `quill/ui/radio/transport_keys.py:223-233, 391-412` | Deferred |
| #3807 | `quill/ui/podcasts/main_panel.py:372-377` | Deferred |
| #3807 | `quill/ui/radio/bookmarks_wiring.py:63-70, 104-123` | Deferred |
| #3807 | `quill/ui/radio/browse_actions.py:275-287, 311-326` | Deferred |
| #3807 | `quill/ui/radio/download_runner.py:267-288, 339` | Deferred |
| #3807 | `quill/ui/radio/song_history_commands.py:109-111 and song_history_dialog.py:363-368` | Deferred |
| #3807 | `quill/ui/radio/station_browser_dialog.py:856-888` | Deferred |
| #3808 | `quill/ui/podcasts/chapter_list_actions.py:255-270` | #4178 |
| #3808 | `quill/ui/podcasts/clip_editor_dialog.py:225-226` | Deferred |
| #3808 | `quill/ui/podcasts/show_settings_dialog.py:268-307, 405-406` | Deferred |
| #3808 | `quill/ui/podcasts/chapter_cues.py:194-235` | Deferred |
| #3808 | `quill/ui/podcasts/clips_window.py:289-293, 329-363, 297-318` | #4178 |
| #3808 | `quill/ui/podcasts/live_settings.py:95-102, 143-157` | Deferred |
| #3808 | `quill/ui/podcasts/podcast_settings_dialog.py:129-133, 386-394, 513-516` | Deferred |
| #3808 | `quill/ui/podcasts/places_host.py:566-578` | Deferred |
| #3808 | `quill/ui/podcasts/subscription_backfill.py:21-26` | Deferred |
| #3808 | `quill/ui/radio/calendar_dialog.py:340-347,536-546` | Deferred |
| #3808 | `quill/ui/radio/local_media_manage.py:209-223` | Deferred |
| #3808 | `quill/ui/radio/scrobble_commands.py:249-266, 275-281` | Deferred |
| #3808 | `quill/ui/radio/schedule_recording_dialog.py:609-618, 664-673` | Deferred |
| #3808 | `quill/ui/radio/second_output_ui.py:98-111` | Deferred |
| #3808 | `quill/ui/radio/song_marks_ui.py:248-255` | Deferred |
| #3808 | `quill/ui/radio/station_browser_dialog.py:916-946, 948-952` | Deferred |
| #3808 | `quill/ui/radio/station_browser_dialog.py:714-772, 1119-1121` | Deferred |
| #3808 | `quill/ui/radio/video_commands.py:238-318` | Deferred |
| #3808 | `quill/ui/radio/youtube_comments_window.py:227-245,195-205` | Deferred |
| #3810 | `quill/ui/podcasts/clip_post_flow.py:77, 152-153` | #4187 |
| #3810 | `quill/ui/podcasts/manager_search_everywhere.py:34-45` | #4193 |
| #3810 | `quill/ui/podcasts/now_playing_window.py:149-170,201-202,248-263` | Deferred |
| #3810 | `quill/ui/podcasts/playlist_rules_dialog.py:106-188, 250-267` | Deferred |
| #3810 | `quill/ui/podcasts/player_controller.py:276, 370` | Deferred |
| #3810 | `quill/ui/radio/acb_podcasts_wiring.py:83-122` | Deferred |
| #3810 | `quill/ui/radio/bounded_playback_ui.py:349-376, 387-416, 466-486, 554-576` | Deferred |
| #3810 | `quill/ui/radio/browse_tree_menu.py:381-437` | Deferred |
| #3810 | `quill/ui/radio/catalog_status_dialog.py:47-52,128-145` | Deferred |
| #3810 | `quill/ui/radio/local_media_rows.py:30-47` | Deferred |
| #3810 | `quill/ui/radio/test_recording_controls.py:285-305, 354-381, 275` | Deferred |
| #3810 | `quill/ui/podcasts/cast_ai_task.py:325,341-345,369-370` | Deferred |
| #3810 | `quill/ui/podcasts/chapter_analysis.py:119-143 and 55-63` | Deferred |
| #3810 | `quill/ui/podcasts/episode_selection.py:52-54,69-70` | Deferred |
| #3810 | `quill/ui/podcasts/export_audio.py:221` | Deferred |
| #3810 | `quill/ui/podcasts/feed_refresh_snapshot.py:29-91` | Deferred |
| #3810 | `quill/ui/podcasts/refresh_audio_command.py:46-47, 67-108` | Deferred |
| #3810 | `quill/ui/radio/catalog_ui.py:118-152,169-208` | Deferred |
| #3810 | `quill/ui/radio/local_media_playback.py:205-211` | Deferred |
| #3810 | `quill/ui/radio/output_device_guard.py:83-90, 134, 169-171, 198, 204-205, 226` | Deferred |
| #3810 | `quill/ui/radio/opened_files_ui.py:102-129, 138, 201-212` | Deferred |
| #3810 | `quill/ui/radio/youtube_live_chat_window.py:229,304-315` | Deferred |
| #3810 | `quill/ui/radio/youtube_takeout_ui.py:91-98 with quill/core/radio/youtube_channels.py:126-1` | Deferred |
| #3811 | `quill/ui/podcasts/preferences_window.py:304-313, 344-346, 527-530` | Deferred |
| #3811 | `quill/ui/podcasts/preferences_window.py:464-474, 306-313` | Deferred |
| #3811 | `quill/ui/podcasts/playlist_rules_dialog.py:139,152` | Deferred |
| #3811 | `quill/ui/radio/local_media_ui.py:369-402` | Deferred |
| #3811 | `quill/ui/radio/youtube_sponsorblock_ui.py:74-117` | Deferred |
| #3811 | `quill/ui/radio/youtube_live_chat_window.py:435-455` | Deferred |
| #3811 | `quill/ui/podcasts/export_audio.py:67-68` | Deferred |
| #3811 | `quill/ui/podcasts/manager_actions.py:303-316 vs mark_played_confirm_dialog.py:21-40` | Deferred |
| #3811 | `quill/ui/podcasts/palette_commands.py:78-101` | Deferred |
| #3811 | `quill/ui/podcasts/show_settings_panel.py:146-166, 74-87, 249-267` | Deferred |
| #3811 | `quill/ui/radio/browse_tree_menu.py:463-469` | Deferred |
| #3811 | `quill/ui/radio/calendar_verbs.py:116-178` | Deferred |
| #3811 | `quill/ui/radio/favorites_details.py:105-115` | Deferred |
| #3811 | `quill/ui/radio/mpv_live_extras.py:139-148` | Deferred |
| #3812 | `quill/ui/podcasts/clip_host.py:145-175, 112-123, 189-194` | Deferred |
| #3812 | `quill/ui/radio/recordings_manager_dialog.py:93-96, 107, 194-197` | Deferred |
| #3812 | `quill/ui/radio/song_history_dialog.py:398-412, quill/ui/radio/song_facts.py:82-86, song_hi` | Deferred |
| #3812 | `quill/ui/podcasts/storage_delete.py:74-107` | Deferred |
| #3812 | `quill/ui/radio/favorite_hotkeys_ui.py:43-50, 79` | Deferred |
| #3812 | `quill/ui/radio/youtube_video_window.py:267-279,296-321` | Deferred |
| #3814 | `quill/ui/podcasts/folder_picker_dialog.py:227-256, 162, 150-151, 329-331` | #4204 |
| #3814 | `quill/ui/podcasts/episode_list.py:304-307 with 539-545` | #4181 |
| #3814 | `quill/ui/radio/youtube_live_chat_window.py:264-296` | Deferred |
