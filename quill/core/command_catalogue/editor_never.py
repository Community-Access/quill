"""QUILL's NEVER rows: named so the palette and the refusals can find them.

A sentence never reaches these. They have rows only because the palette searches
their aliases ("quit", "settings", "theme") and a refusal can say where each one
is ("It's in File, Exit").
"""

from __future__ import annotations

from quill.core.command_catalogue.editor_insight import INSIGHT_ROWS
from quill.core.command_catalogue.editor_scribe import SCRIBE_ROWS
from quill.core.command_catalogue.spec import CommandSpec, Risk

__all__ = ["NEVER_ROWS"]

_N = Risk.NEVER

NEVER_ROWS: tuple[CommandSpec, ...] = (
    CommandSpec(
        "app.command_key",
        "Say or Type a Command",
        risk=_N,
        group="Tools",
        where="F11",
    ),
    CommandSpec(
        "tools.language_servers",
        "Language Servers",
        aliases=("language servers", "code servers", "intellisense settings"),
        risk=_N,
        group="Navigate",
        where="Navigate, Code, Language Servers",
    ),
    CommandSpec(
        "app.exit",
        "Exit",
        aliases=("quit", "leave", "shut down"),
        risk=_N,
        group="File",
        where="File, Exit",
    ),
    CommandSpec(
        "file.restore_backup",
        "Restore a Backup",
        aliases=("recover", "previous version", "undelete"),
        risk=_N,
        group="File",
        where="File, Restore a Backup",
    ),
    CommandSpec(
        "file.backup_family_settings",
        "Back Up Family Settings",
        aliases=("new computer", "move settings", "family backup"),
        risk=_N,
        group="File",
        where="File, Back Up Family Settings",
    ),
    CommandSpec(
        "file.restore_family_settings",
        "Restore Family Settings",
        aliases=("new computer", "bring settings", "family restore"),
        risk=_N,
        group="File",
        where="File, Restore Family Settings",
    ),
    CommandSpec(
        "file.open_url",
        "Open a Web Address",
        aliases=("web address", "link", "internet"),
        risk=_N,
        group="File",
        where="File, Open a Web Address",
    ),
    CommandSpec(
        "power.document_provenance",
        "Document Provenance",
        aliases=("provenance", "knobe", "where this came from"),
        risk=_N,
        group="File",
        where="File, Document Provenance",
    ),
    CommandSpec(
        "tools.manage_mastodon_accounts",
        "Mastodon Accounts",
        risk=_N,
        group="Tools",
        where="Tools, Share, Mastodon Accounts",
    ),
    CommandSpec(
        "tools.view_mastodon_profile",
        "View Mastodon Profile",
        risk=_N,
        group="Tools",
        where="Tools, Share, View Mastodon Profile",
    ),
    CommandSpec(
        "tools.mastodon_add_user_to_list",
        "Add a User to a Mastodon List",
        risk=_N,
        group="Tools",
        where="Tools, Share, Add a User to a Mastodon List",
    ),
    # WriteFreely sends a document to a blog and signs in and out: a person
    # chooses where it goes in the window, so no sentence reaches either.
    CommandSpec(
        "tools.publish_to_writefreely",
        "Publish to WriteFreely",
        aliases=("writefreely", "write.as", "blog post"),
        risk=_N,
        group="Tools",
        where="Tools, Share, Publish to WriteFreely",
    ),
    CommandSpec(
        "tools.writefreely_sign_out",
        "Sign Out of WriteFreely",
        risk=_N,
        group="Tools",
        where="Tools, Share, Sign Out of WriteFreely",
    ),
    # Micropub (Micro.blog and IndieWeb sites), the same shape as WriteFreely.
    CommandSpec(
        "tools.publish_to_micropub",
        "Publish to Micro.blog or Micropub",
        aliases=("micro.blog", "micropub", "indieweb", "blog post"),
        risk=_N,
        group="Tools",
        where="Tools, Share, Publish to Micro.blog or Micropub",
    ),
    CommandSpec(
        "tools.micropub_sign_out",
        "Sign Out of Micro.blog or Micropub",
        risk=_N,
        group="Tools",
        where="Tools, Share, Sign Out of Micro.blog or Micropub",
    ),
    # Ghost, the same shape again.
    CommandSpec(
        "tools.publish_to_ghost",
        "Publish to Ghost",
        aliases=("ghost", "ghost blog", "blog post"),
        risk=_N,
        group="Tools",
        where="Tools, Share, Publish to Ghost",
    ),
    CommandSpec(
        "tools.ghost_sign_out",
        "Sign Out of Ghost",
        risk=_N,
        group="Tools",
        where="Tools, Share, Sign Out of Ghost",
    ),
    CommandSpec(
        "power.export_knobe",
        "Export as KNOBE",
        aliases=("knobe", "seal", "provenance record", "publish with provenance"),
        risk=_N,
        group="File",
        where="File, Export, KNOBE File",
    ),
    CommandSpec(
        "power.save_knobe_adaptation",
        "Save as KNOBE Adaptation",
        aliases=("knobe adaptation", "accessible adaptation", "derivative"),
        risk=_N,
        group="File",
        where="File, Export, KNOBE Adaptation",
    ),
    *SCRIBE_ROWS,  # Scribe for Documents (editor_scribe.py)
    *INSIGHT_ROWS,  # seeing what an AI task is doing (editor_insight.py)
    # Find in Saved Conversations (#2535): a search window the person types in,
    # opened by their own key or menu choice like the conversation window itself.
    CommandSpec(
        "tools.hosted_ai_find_conversations",
        "Find in Saved Conversations",
        aliases=("find in saved conversations", "search my conversations", "old ai answers"),
        risk=_N,
        group="AI",
        where="AI, Find in Saved Conversations",
    ),
    CommandSpec(
        "app.preferences",
        "Settings",
        aliases=("settings", "options", "configure"),
        risk=_N,
        group="Tools",
        where="Tools, Settings",
    ),
    CommandSpec(
        "app.preferences_hub",
        "Preferences Hub",
        aliases=("preferences hub", "recipes", "working modes", "quillin", "glow", "pages"),
        risk=_N,
        group="Tools",
        where="Tools, Preferences Hub",
    ),
    CommandSpec(
        "tools.ai_hub",
        "AI Hub",
        risk=_N,
        group="AI",
        where="AI, AI Hub",
    ),
    CommandSpec(
        "app.announcement_self_test",
        "Speech and Braille Self-Test",
        aliases=("speech test", "braille test", "output check"),
        risk=_N,
        group="Help",
        where="Help, Troubleshooting",
    ),
    CommandSpec(
        "app.say_check",
        "Check What QUILL Says",
        aliases=("testsay", "say test", "speech check", "over-announcing"),
        risk=_N,
        group="Help",
        where="Command Palette",
    ),
    CommandSpec(
        "app.report_editor_surface",
        "Report the Editor Surface",
        aliases=("braille diagnostic", "surface class", "emulation"),
        risk=_N,
        group="Help",
        where="Help, Troubleshooting",
    ),
    CommandSpec(
        "app.braille_ab",
        "Compare Braille Surfaces",
        aliases=("braille compare", "test display", "cell dots", "emulate system edit"),
        risk=_N,
        group="Help",
        where="Help, Troubleshooting",
    ),
    CommandSpec(
        "edit.replace_all",
        "Replace All",
        aliases=("substitute", "swap"),
        risk=_N,
        group="Edit",
        where="Edit, Replace",
    ),
    CommandSpec(
        "edit.copy_to_next_slot",
        "Copy to the Next Tray Slot",
        aliases=("clipboard tray", "multi copy"),
        risk=_N,
        group="Edit",
        where="Edit, Copy Tray",
    ),
    CommandSpec(
        "view.toggle_dark_mode",
        "Dark Mode",
        aliases=("theme", "light", "night", "appearance"),
        risk=_N,
        group="View",
        where="View, Dark Mode",
    ),
    CommandSpec(
        "view.send_to_tray",
        "Send to Tray",
        aliases=("minimize", "background", "hide"),
        risk=_N,
        group="View",
        where="View, Send to Tray",
    ),
    CommandSpec(
        "verbosity.where_am_i",
        "Where Am I, in Detail",
        aliases=("position", "location", "context", "orient"),
        risk=_N,
        group="Navigate",
        where="Navigate, Where Am I",
    ),
    CommandSpec(
        "tools.copy_diagnostic_summary",
        "Copy a Diagnostic Summary",
        aliases=("debug info", "support report"),
        risk=_N,
        group="Help",
        where="Help, Troubleshooting",
    ),
    CommandSpec(
        "tools.check_updates",
        "Check for Updates",
        aliases=("updates", "new version"),
        risk=_N,
        group="Help",
        where="Help, Check for Updates",
    ),
    CommandSpec(
        "file.save_to_remote",
        "Save to Remote",
        risk=_N,
        group="File",
        where="File, Save to Remote",
    ),
    CommandSpec(
        "file.github_save_back",
        "Save to GitHub",
        risk=_N,
        group="File",
        where="the GitHub menu",
    ),
)
