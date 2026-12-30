# What's new in QUILL Player 1.1.0

Development notes for the 1.1.0 review candidate, not an announcement that it
has shipped.

## Come back to the same place

Your local last listening session can now come back when Player starts.
Preferences has a Startup page: restore paused (the default), restore and
resume playback, or start fresh. The remembered track, playlist and time are
kept across exit and periodic checkpoints. Use File > Continue Listening to
play it, or File > Forget Last Session to clear only this checkpoint. Your
individual listening positions and bookmarks stay.

Opening a file explicitly takes priority. Player does not reconnect to remote
streams or network paths automatically, and refuses an unavailable or changed
track rather than opening the wrong file.

## Choose your Windows player

The installed app registers supported audio and playlist extensions in Windows
Default apps and Open with. In Preferences, Set as Default Media Player opens
the Windows settings page. Choose QUILL Player for the types you want; no
default changes until you select one. Portable copies do not register.
