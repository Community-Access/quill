"""What every podcast setting does, and the misreading it prevents.

The rule (list.md section 3): **what it does, then the misreading it prevents,
in that order, in one added sentence.** Not a doc page -- a doc page is
something somebody has to decide to go and read, and the moment a setting is
misread is the moment they are standing on it.

Every misread in this area has been about the second half, and they rhyme:

* *does this apply to what I already have, or only to what comes next?*
  (auto-download, auto-trim, delete-after-playing, the download folder)
* *does "keep" mean the episode, or just the file?* (retention, the storage
  cap, the Inbox limit -- three different answers, all of them "just the file",
  and none of them said so)
* *does turning this off mean it never happens, or only that it does not happen
  by itself?* (the metered guard, automatic downloads, the feed check)

Here rather than beside each control for three reasons. The strings are read by
two dialogs -- the shared default and the per-show override -- and a rule that
holds in one and not the other is worse than no rule. They are the file's own
subject, so they can be *checked*: ``test_settings_help.py`` asserts that every
one of them says what it does not do, which is not a thing you can assert about
a literal buried in a sizer. And the dialogs were at their GATE-11 ceilings,
where growing the words meant not growing them.

wx-free, strict-typed, pure data.
"""

from __future__ import annotations

#: Shared defaults, on the Podcast Settings dialog.
HELP: dict[str, str] = {
    "playback_default": (
        "Whether a podcast you have just followed downloads its episodes or "
        "streams them. It changes only podcasts you follow from now on -- ones "
        "you already follow keep whatever they are set to, and you can still "
        "download or stream any single episode whatever this says."
    ),
    "retention": (
        "What happens to downloaded *files* as they age. It never removes an "
        "episode from a podcast's list, unfollows anything, or forgets where you had "
        "got to: a deleted file downloads again on request, in the same place "
        "in the same list."
    ),
    "keep_last_n": (
        "How many of a show's newest downloads to keep on disk, when retention "
        "is set to keep only the most recent. Older episodes stay listed and "
        "stay playable -- what goes is the file, not the episode."
    ),
    "auto_download": (
        "How many of a podcast's newest episodes to fetch without being asked, when "
        "you follow it and on every refresh. Newest first, and never backwards: it "
        "does not go and collect a podcast's back catalogue, which is what Always "
        "Sync is for."
    ),
    "inbox_max": (
        "At most this many episodes in the Inbox per podcast; 0 means no limit. "
        "Trimming never deletes -- episodes stay unplayed in their podcast's own "
        "list, and anything played, started or queued is never trimmed."
    ),
    "history_days": (
        "How long QUILL Cast keeps a record of what you listened to and when. "
        "It never leaves this computer either way. Choosing not to keep one "
        "means nothing is written at all, not that it is deleted afterwards."
    ),
    "metered": (
        "With this off, downloads QUILL Cast starts by itself wait until you "
        "are off a metered connection. A download you ask for by name always "
        "happens, metered or not."
    ),
    "volume_boost": (
        "Makes quiet podcasts louder. It is playback gain: nothing on disk "
        "changes and your system volume is untouched. This is the default for "
        "every podcast -- the one that actually matters is the per-podcast "
        "override, because one badly-mastered show is exactly what a single "
        "setting cannot fix."
    ),
    "download_notify": (
        "One desktop notification when the download queue goes quiet, not one "
        "per episode. Off by default. Nothing leaves this computer, and quiet "
        "hours hold it back like any other background news -- the downloads "
        "themselves still run."
    ),
    "streaks": (
        "Whether the Statistics window reports how many days in a row you have "
        "listened. Off unless you ask for it -- a streak is a nudge, and a nudge "
        "nobody asked for is pressure. It changes what Statistics shows and "
        "nothing about what is played, downloaded or kept."
    ),
    "delete_after_days": (
        "Delete a downloaded file once it is this many days old; 0 means never. "
        "Queued and part-played episodes are never deleted, and the episode "
        "itself stays in its list either way."
    ),
    "delete_after_playing": (
        "Remove a downloaded file once you have finished the episode, however "
        "you finish it -- playing it to the end, or marking it played. Not the "
        "age rule above and not the storage cap: it composes with both. It "
        "never touches a running download, and never goes back over episodes "
        "you finished before switching it on."
    ),
    "storage_cap": (
        "A ceiling on total podcast download storage. When it is exceeded, "
        "already-played downloads are removed oldest first; a queued or "
        "part-played episode is never removed, so the cap can be exceeded "
        "rather than take one."
    ),
    "playback_cache": (
        "Save a streamed episode's audio as it plays, so playback continues "
        "through a dropped connection, chapters can be found in it, and keeping "
        "it costs no second download. It is not a download: the audio is "
        "removed automatically, it does not appear in Downloads, and the "
        "episode you are listening to is never the one removed."
    ),
    "playback_cache_cap": (
        "How much room streamed episodes may use between them. The "
        "least-recently-played goes first, and the episode playing now is never "
        "removed -- so this is a target rather than a hard limit."
    ),
    "launch_view": (
        "Which part of the library QUILL Cast opens on. It changes where you "
        "land, nothing else: no episode is played, and Resume Last Episode on "
        "Launch is the separate setting for that."
    ),
    "download_folder": (
        "Where downloaded episodes are saved; blank uses the default podcasts "
        "folder. Changing it also moves downloads that are still waiting; one "
        "already part downloaded finishes in the old folder, and files already "
        "on disk stay where they are and keep playing from there."
    ),
    "download_folder_button": "Choose a download location",
    "unsubscribe_files": (
        "What to do with a podcast's downloaded episode files when you stop "
        "following it. It is asked at the moment you unfollow either way; this "
        "only decides what the answer starts as."
    ),
    "download_queued": (
        "An episode you queue is one you mean to play, so fetch it even if it "
        "is older than the automatic download count. It does not queue "
        "anything -- it only downloads what you have already queued yourself."
    ),
    "download_inbox": (
        "Download episodes as they arrive in the Inbox. Off by default: the "
        "Inbox is where episodes wait to be triaged, not a commitment to listen "
        "to them."
    ),
    "inbox_mode": (
        "Which podcasts send their new episodes to the Inbox: only the ones you "
        "mark, or every podcast except the ones you leave out. To mark a podcast or "
        "leave it out, open its menu with Shift+F10. When every podcast goes in, "
        "one you start following brings only its newest episode; the older ones "
        "stay in its own list. Podcasts left out keep all their episodes, in the "
        "podcast list."
    ),
    "inbox_leave_when_queued": (
        "Once you add an episode to the Play Queue, it leaves the Inbox. It is not "
        "marked as played, and its download stays. Ctrl+Z undoes both. Taking it "
        "out of the queue later does not put it back in the Inbox. Episodes that "
        "Auto-Queue adds by itself stay in the Inbox, so you still hear about them."
    ),
    "inbox_clear_opens_queue": (
        "After you use Clear Inbox, Cast opens the Play Queue on its first episode. "
        "If the queue is empty, you stay where you are. Nothing starts playing."
    ),
    "continue_queue": (
        "Auto-advance through the Play Queue. On by default -- this is what "
        "QUILL Cast has always done. It plays what is queued and stops there; "
        "it does not carry on into a show's other episodes."
    ),
    "prebuffer": (
        "Fetch the start of the next queued episode before the current one "
        "ends, so there is no pause between them. Off by default because it "
        "uses data speculatively, which matters on a metered connection. It is "
        "not a download and keeps nothing."
    ),
    "continue_group": (
        "Carry on with the podcast's next unplayed episode once the queue runs "
        "out. It never starts a podcast you were not already listening to, and "
        "with this and auto-advance both off, playback stops at the end of the "
        "episode you started."
    ),
    "name_first": (
        "In the Inbox, New Episodes and other cross-show lists, put the podcast "
        "name first so rows group by show when you skim by first letter. It "
        "changes how rows read, never what order they are in -- Sort Episodes "
        "is the setting for that."
    ),
    "always_sync": (
        "Backfill and download a show's whole catalogue, not just its new "
        "episodes; works best with retention set to keep all. This is the one "
        "setting that reaches backwards, which is why it is separate from the "
        "automatic download count."
    ),
    "auto_trim": (
        "Trim leading and trailing silence from each finished download. It "
        "rewrites the downloaded file, so it applies to new downloads only and "
        "cannot be undone on one already trimmed -- the episode can always be "
        "downloaded again."
    ),
    "normalize": (
        "Even out volume across downloaded episodes, using the audiobook "
        "builder's loudness pass. Like trimming, it rewrites the file as it "
        "lands: new downloads only, and never what is already on disk."
    ),
    "reconnect": (
        "When the connection drops mid-download, retry automatically instead of "
        "landing in Failed. The partial file resumes from where it stopped "
        "rather than starting again, so a retry costs no second download."
    ),
    "reconnect_attempts": (
        "How many times to try reconnecting before giving up on a download. "
        "Giving up leaves the episode in Failed, where Retry still works -- "
        "nothing is discarded."
    ),
    "reconnect_wait": (
        "How long to wait before each reconnect attempt. Longer suits a "
        "connection that drops for a while; it never delays a download that is "
        "running normally."
    ),
}

#: Per-show overrides, on the Show Settings dialog. Separate because every one
#: of them has the same extra thing to say: *this show only*, and clearing it
#: goes back to the shared default rather than to off.
SHOW_HELP: dict[str, str] = {
    "inbox": (
        "Checked, this podcast's new episodes go to the Inbox. Clear it to keep "
        "them out; they still arrive in the podcast's own list. Preferences, The "
        "Inbox sets what happens to podcasts you have not changed here."
    ),
    "auto_download": (
        "How many of this show's newest episodes to download automatically, "
        "instead of the shared setting. Newest first: it does not fetch this "
        "show's back catalogue."
    ),
    "auto_queue": (
        "A new episode of this show joins the Play Queue on refresh, skipping "
        "the Inbox. Only episodes found from now on -- it does not queue what "
        "is already sitting in the Inbox."
    ),
    "notify": (
        "Speak and braille this show's new episode titles when the background "
        "check finds them, and show a tray notification. It reports; it "
        "downloads nothing and queues nothing on its own."
    ),
    "queue_expiry": (
        "Remove this show's episodes from the Play Queue once they have waited "
        "this long. They go to Recently Expired and can be restored -- nothing "
        "is deleted, and a downloaded file is untouched."
    ),
    "inbox_max": (
        "At most this many of this show's episodes in the Inbox; 0 means no "
        "limit. Trimming never deletes: episodes stay unplayed in the podcast's "
        "own list."
    ),
    "inbox_age": (
        "Drop this show's episodes out of the Inbox once they are older than "
        "this. Out of the Inbox, not out of the library -- they stay in the "
        "podcast's own list, unplayed."
    ),
    "delete_after_days": (
        "Delete this show's downloaded files once they are this many days old; "
        "0 means never. Queued and part-played episodes are never deleted, and "
        "the episodes themselves stay listed."
    ),
    "playback_cache": (
        "Save this podcast's streamed audio as it plays, so playback continues "
        "through a dropped connection and chapters can be found in it. It is "
        "not a download and keeps nothing permanently."
    ),
    "volume_boost": (
        "Makes this podcast louder, and only this one. It is playback gain: "
        "nothing on disk changes, your system volume is untouched, and no "
        "other show is affected. This is the setting that fixes one "
        "badly-mastered show without making everything else too loud."
    ),
    "reset": (
        "Drop every override for this podcast so it follows Podcast Settings "
        "again. It changes settings only -- no episode, download or queue entry "
        "is touched."
    ),
}


#: Episode Filters, on the per-podcast filter editor and its rule editor.
#: A third table rather than more ``SHOW_HELP`` keys because these controls
#: answer a different question: not "what value should this setting have"
#: but "what will this rule *do to my episodes*" -- and the misreading each
#: one prevents is always the same one, that filtering deletes something.
FILTER_HELP: dict[str, str] = {
    "enabled": (
        "Whether this podcast's rules decide what happens to its new episodes. "
        "With it off nothing is filtered, but Preview still runs -- so you can "
        "see what a rule would do before it does anything."
    ),
    "mode": (
        "Whether the rules say what to leave out or what to let in. Keep only "
        "matching episodes is the sharp one: anything no rule matches stops "
        "arriving in the Inbox, though it is never deleted and stays in this "
        "podcast's episode list."
    ),
    "rules": (
        "Your rules for this podcast, each with its own on and off. Rules are "
        "combined with or -- an episode need match only one of them -- and a "
        "rule that is switched off or has nothing to match never counts."
    ),
    "scopes": (
        "Which parts of QUILL Cast honour this filter. Check as few or as many "
        "as you like: keeping an episode out of the Inbox does not hide it "
        "from the podcast's episode list unless you say so. Nothing here "
        "deletes anything, and anything hidden is still listed under Filtered "
        "out in the episode list's own filter."
    ),
    "exempt": (
        "Exempt this one episode from its podcast's filter, everywhere the "
        "filter applies -- or put it back under the rules. It changes this "
        "episode only, never the rules themselves, and an exemption is not "
        "undone by editing them afterwards."
    ),
    "filtered_out_view": (
        "Choose Filtered out in the episode list's filter to see exactly what "
        "this podcast's rules are holding back. They were never deleted and "
        "nothing about them changed -- every episode action still works on "
        "them from there."
    ),
    "add_rule": (
        "Write a new rule for this podcast. It changes nothing until you save, "
        "and even then it only decides where future episodes go, not what "
        "happens to the ones you already have."
    ),
    "edit_rule": (
        "Change the highlighted rule. Nothing is applied until you save the "
        "filter, and no episode is deleted at any point."
    ),
    "delete_rule": (
        "Remove the highlighted rule from this podcast. It deletes the rule, "
        "never an episode -- and episodes it filtered out before stay out "
        "until you queue them yourself."
    ),
    "toggle_rule": (
        "Switch the highlighted rule on or off without deleting it. A rule "
        "that is off is not applied and does not count toward the filter "
        "doing anything at all."
    ),
    "preview": (
        "Try these rules against the 50 newest episodes already stored, and "
        "report what each one would be. It is a dry run: nothing is filtered, "
        "queued, removed or downloaded, and it works even while the filter "
        "itself is switched off."
    ),
    "preview_results": (
        "What each of the 50 newest stored episodes would be under the rules "
        "as they stand -- filtered or kept, said first. It reports; it has not "
        "changed anything."
    ),
    "needs_review": (
        "A refresh found these rules rejecting every single new episode. "
        "Nothing was lost -- the episodes are in this podcast's list -- but "
        "the rules may not mean what you intended. Reviewing and saving "
        "clears this notice."
    ),
    "rule_name": (
        "Your own name for this rule, so a list of them can be told apart. It "
        "is a label only -- it is never matched against an episode title."
    ),
    "rule_enabled": (
        "Whether this rule is applied. Switching it off leaves the rule "
        "written down but out of force; it does not delete it and does not "
        "bring back episodes it filtered before."
    ),
    "rule_kind": (
        "How the title is matched: wildcards, where star means any text and "
        "question mark means one character, or a full regular expression. "
        "Choose no title rule to match on duration alone rather than on words."
    ),
    "rule_pattern": (
        "The title pattern this rule looks for. It has to describe the whole "
        "title, not just part of it -- put a star at each end to mean "
        "'contains'. This box tests the title only; to test the show notes, the "
        "people on the episode or anything else, add a test below."
    ),
    "rule_case": (
        "Whether capital letters have to match too. Off by default, because "
        "publishers change their own capitalisation and a rule that stops "
        "working for that reason gives no sign it has stopped."
    ),
    "rule_duration": (
        "Only match episodes at least this long, in minutes; 0 asks nothing "
        "about length. An episode whose feed does not say how long it is never "
        "matches a duration rule -- a missing length is not a short episode."
    ),
    "rule_match_any": (
        "Whether every test in this rule has to hold, or any one of them is "
        "enough. Any one lets a single rule say 'a trailer, or anything under "
        "five minutes' with one name and one switch. It changes nothing about "
        "which tests the rule has, only how many of them must agree."
    ),
    "rule_tests": (
        "More tests for this rule, beyond the title pattern and minimum "
        "length above: the show notes, the people on the episode, the "
        "episode type the publisher gave it, a maximum length, its age, "
        "season or number. Each can be a word to look for, a wildcard or a "
        "regular expression, or a number to compare. A rule with no tests "
        "here still works from the pattern and length above; nothing is "
        "required."
    ),
    "rule_add_test": "Add another test to this rule. Nothing is saved until the filter is.",
    "rule_edit_test": (
        "Change the selected test. The other tests stay as they are, and "
        "nothing is saved until the filter is."
    ),
    "rule_remove_test": "Take the selected test out of this rule. No episode is affected.",
    "rule_try": (
        "Try this rule, as it stands in this window, on the podcast's 50 "
        "newest episodes, and hear how many it catches and which. Nothing "
        "changes; adjust the pattern and try again until it catches what "
        "you meant."
    ),
    "rule_try_result": (
        "What Try It found: the count, then the first few titles it caught. "
        "Read only; nothing here changes the rule or the episodes."
    ),
    "test_field": (
        "What this test looks at. A feed that does not say a length, a date, "
        "a season or a number never matches a number test -- a missing fact "
        "is not a zero. An episode with no type counts as a full episode."
    ),
    "test_op": (
        "How to compare. Words are found anywhere in the text; a wildcard "
        "covers the whole text, with a star for any run of text and a "
        "question mark for one character; a regular expression is found "
        "anywhere unless you anchor it with a caret and a dollar sign. The "
        "choice never changes the text you typed, only how it is read."
    ),
    "test_value": (
        "What to look for, or the number to compare with. Lengths are in "
        "minutes and ages in days; nothing else about the episode is read."
    ),
    "test_case": (
        "Whether capital letters have to match too. Off by default, because "
        "publishers change their own capitalisation; on, a title in capitals "
        "does not match a pattern in lower case."
    ),
    "filter_like_this": (
        "Draft an Episode Filter rule from this episode: what it has in "
        "common with its siblings -- a type, a series name, an unusual "
        "length -- checked against the newest episodes before it is offered. "
        "You see the rule and change it before anything is saved; nothing is "
        "filtered until you save it."
    ),
    "apply_existing": (
        "Also apply this filter once to episodes already in your Inbox or Play "
        "Queue for this podcast. It removes them from those two places only: "
        "nothing is deleted, played state and downloads are untouched, and the "
        "episode playing right now keeps its place in the queue."
    ),
}


def describe(key: str, *, per_show: bool = False) -> str:
    """The help text for *key*, or an empty string if there is none.

    Empty rather than a placeholder: a control with no help says nothing, and
    a control that says "no description available" says nothing twice.
    """
    table = SHOW_HELP if per_show else HELP
    return table.get(key, "")


__all__ = ["FILTER_HELP", "HELP", "SHOW_HELP", "describe"]
