# Night Mode for QUILL Player

Even out loud and quiet passages, with a gentle lift for voices.

## Try it

1. Start a track. Press **Alt+G** and pick **Night Mode (plugin)**.
2. Press **Alt+A**. With the new row selected, press Enter.
3. Try **Use stronger compression**. Use a six to one ratio instead of four to one.
4. Save the plugin setting. It applies wherever this plugin is used.
5. In Player Effects, listen to the preview, choose a scope and save
   the chain. Escape cancels chain edits. A plugin setting you already
   saved stays in effect.

## How it works

The manifest requests player.effect, storage for this worker's reply,
and read access to this plugin's own preference. The handler returns
a short audio filter to the host under the key `__quill_player_result__`.
The host checks the filter names, parameters and numeric limits before
it sends anything to the native player. The plugin receives no file,
address or audio. It needs no network access.

To switch it off, open **Plugins > Manage Plugins**, choose **Night Mode**
and press Disable. Safe Mode also bypasses all plugins. A saved
chain remembers the row, so you can turn it back on later.
