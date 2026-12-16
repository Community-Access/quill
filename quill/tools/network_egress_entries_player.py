"""Player's user-approved handoffs to existing network clients."""

PLAYER_EGRESS = {
    "apps/player_sharing.py::review_share": (
        "Share Now Playing is a player.command worker without network permissions. "
        "The person chooses Share, optionally includes a Cast link and reviews an editable "
        "draft in QUILL's Mastodon composer. No account lookup on the network. Only Send "
        "passes text, visibility and language to the selected server through the existing "
        "Mastodon client (core/mastodon/client.py::_http_payload), which returns a post URL. "
        "No audio is uploaded. Safe Mode disables the command and rejects composition."
    ),
    "apps/player_catalogue.py::_open_plugin_pick": (
        "A source plugin proposes titles and addresses or existing playlist row numbers. "
        "After a user selects a result and explicitly chooses Yes on its destination, "
        "the existing playback engine can open the selected stream, sending the media "
        "request and receiving audio. Decline is the default. Safe Mode loads no sources."
    ),
}
