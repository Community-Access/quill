"""Purposes for the shared F1 dialog help and its published reference."""

from quill.core.family_backup_help import family_backup_purposes

PURPOSES = {
    "QUILL Social": "Browse feeds and posts. Press F1 in the main window for the keyboard guide.",
    "Insights": "Review activity for your posts.",
    "Summary": "Read the summary of the selected content.",
    "Accessibility check": "Review accessibility findings before posting.",
    "Send to QUILL": "Check the saved location and text of the thread.",
    "Add Account": "Choose a network and sign in to the account you want to use.",
    "Preferences": "Change how Social reads and displays items.",
    "Drafts": "Review saved posts and choose one to edit.",
    "Publishing calendar": "Review scheduled posts and check for conflicts.",
    "Command Center": "Find a command by name and press Enter to run it.",
    "Compose": "Write a post, check the account and review attachments before sending.",
    "Reply": "Write a response to the selected post.",
    "New Smart Folder": "Choose which items to collect automatically.",
    "Edit Smart Folder": "Change which items match this folder.",
    "Notification Policies": "Choose which notifications to hear and when.",
    "Plugin Manager": "Review the available plugins and their status.",
    "Outbox": "Check which posts still need to be sent.",
    "Media player": "Control playback and review available captions.",
    "QUILL Social Help": "Review keyboard commands and their current shortcuts.",
    "New Folder": "Choose a name and a parent folder.",
    "Add Feed": "Find feeds at a site and choose one to follow.",
    "Find Text": "Search for text in the current view.",
    "New Filter": "Specify which posts the rule should match.",
    "Edit Filter": "Change which posts this rule matches.",
    "Safety Center": "Manage filters, muted accounts and blocked accounts.",
    "Queue schedule": "Set times for queued posts and periods to avoid.",
    "Approvals": "Check the status and history of posts awaiting approval.",
    **family_backup_purposes(
        "QUILL Social's",
        "Your accounts, posts and feeds are left out too; Export OPML saves your feeds.",
    ),
}
PREFIX_PURPOSES = {"Feed settings: ": "Set the refresh interval and article rules for this feed."}


def purpose_for_title(title: str) -> str:
    for prefix, text in PREFIX_PURPOSES.items():
        if title.startswith(prefix):
            return text
    return PURPOSES.get(title, "")


def is_known_title(title: str) -> bool:
    return bool(purpose_for_title(title))
