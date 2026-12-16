# Share Now Playing for QUILL Player

Choose **Plugins > Share Now Playing** while a track plays. You need
an account set up in QUILL's Mastodon Accounts. Edit the text. Check
the account and who can see your post. Press **Send** to publish or
**Escape** to discard the draft.

For a known Cast episode you may be asked to include a link to your
place. Answer **Yes** only when its feed address and episode ID are
public. **No** keeps just the text. Check the whole draft before sending.

## How the sample works

This player.command handler gets a snapshot of titles, tags and the
listening position. It returns plain draft text in the worker's private
reply key `__quill_player_result__`. It has no network permission.
Player alone can attach a Cast link. The shared QUILL Post to Mastodon
dialog keeps the account details and sends only the edited text with
the chosen audience and language. It sends no recording.

To switch the sample off, open **Plugins > Manage Plugins**, select
Share Now Playing, and press Disable. Safe Mode turns off all plugins.
