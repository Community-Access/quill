"""Social navigation tree."""

from __future__ import annotations

NAV_TREE = [
    (
        "Home",
        "home",
        [
            ("Unified Home", "home:all"),
            ("Unread", "home:unread"),
        ],
    ),
    (
        "Attention",
        "attention",
        [
            ("Mentions", "attention:mentions"),
            ("Notifications", "attention:notifications"),
            ("Flagged", "attention:flagged"),
        ],
    ),
    (
        "Library",
        "library",
        [
            ("Bookmarks", "library:bookmarks"),
            ("Favourites", "library:favourites"),
            ("Saved Searches", "library:searches"),
        ],
    ),
    (
        "Publishing",
        "publishing",
        [
            ("Drafts", "pub:drafts"),
            ("Queue", "pub:queued"),
            ("Scheduled", "pub:scheduled"),
            ("Failed", "pub:failed"),
            ("Sent", "pub:published"),
        ],
    ),
    (
        "Discover",
        "discover",
        [
            ("Search Results", "discover:search"),
            ("Catch Up", "discover:catchup"),
        ],
    ),
    (
        "GitHub",
        "github",
        [
            ("Notifications", "gh:notifications"),
            ("Issues", "gh:issues"),
            ("Pull Requests", "gh:prs"),
            ("Discussions", "gh:discussions"),
            ("Releases", "gh:releases"),
        ],
    ),
]
