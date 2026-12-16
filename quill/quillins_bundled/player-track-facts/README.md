# Track Facts for QUILL Player

Play a track. Press **Ctrl+Shift+I** or choose **Plugins > Track Facts**.
You will hear its title and any artist, album, date, genre, track number,
bit rate and ReplayGain that Player could read. These fields depend on
the recording. Press the key again to repeat them.

Player reads local tags in a background task. A stream supplies its
display title only. This sample gets no file path or stream address.
It does not open any file, look up tags online or receive audio.

The manifest targets Player and asks for player.announcer and storage.
The handler writes one short sentence group to the worker's private
reply key `__quill_player_result__`. Player speaks it only if the same
item and plugin are still active. There is no automatic announcement
on a track change.

Use **Plugins > Manage Plugins** to turn Track Facts off or on.
Safe Mode skips all plugins.
