# QUILL Cast 2.1.0 — source review notes

Review candidate, build 1. This document is not a release announcement or signed update. The published stable version is unchanged.

The 2.1.0 candidate combines independently editable interface profiles (Simple includes chapters), public podcast Collections, safe local collection episode playback and manual queue, optional manual metadata synchronization, and consistent episode transcription. The normal Cast library and existing Radio/QUILL readers remain independent of restricted collection memberships.

## Review checklist

- View > Interface Profiles, switch and customize the three built-in profiles or your own; verify Simple includes chapter controls and a one-time upgrade choice preserves the existing experience.
- Switch Advanced to Simple or Standard and back; verify Ask, Which AI Am I Using, Choose Your AI and Cast episode AI actions respond once when visible (#5375).
- Podcasts > Collections, follow a public OPML source, refresh/search, review metadata and entries, explicitly follow/unfollow individual podcasts or a reviewed batch. Removing the publisher bookmark does not remove independent memberships or personal subscriptions.
- Open My Collection Podcasts, explicitly Download and Play a public MP3, check volume/device selection, pause/seek and Stop, add the verified file to its local queue and manually play/reorder/remove. No direct guarded streaming, automatic download, auto-next or ordinary shared-library enrollment.
- If you choose, manually configure the existing folder sync categories for collection bookmarks and guarded memberships. Review conflicts; received memberships remain pending until explicit refresh validates their public publisher source.
- From an ordinary eligible episode, Transcribe Episode; for guarded Collections use an already verified local file. Confirm the intended audio and existing provider/processing permissions before any external processing.
- Keyboard, JAWS/NVDA, native menus, focus, contextual F1, local playback and mixed-version protection must be tested before a public release. No Radio receiver or network-casting changes are part of this scope.

Do not alter the signed feed, build or distribute an installer, promote, or advertise availability until release approval.
