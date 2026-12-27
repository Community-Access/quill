"""What the AI Conversation window's own windows are for: F1's closing paragraph.

The windows opened from the second row of the AI Conversation window both
editors share (``quill/ui/hosted_ai_chat_more.py``). Written once, here, and
merged into the shared catalogue (:mod:`quill.core.editor_tools_surface_help`),
so QUILL and QUILL Lite read the same paragraph. Keyed by window title; one to
three sentences, to the listener, no key tours.

wx-free.
"""

from __future__ import annotations

__all__ = ["CONVERSATION_PURPOSES"]

CONVERSATION_PURPOSES: dict[str, str] = {
    "Saved Conversation Placement": (
        "Choose how to organize the selected closed saved conversation. Pin, settle, or return "
        "it to active; snooze is available when AI task notifications are on. No new work "
        "starts, and the saved messages remain unchanged."
    ),
    "Choose how you work with an AI agent": (
        "Review a preset and keep only the changes you want. The sample is illustrative "
        "and plays only when you choose Play; nothing is sent to the AI."
    ),
    "Practice an Agent Look": (
        "Learn the selected native reader using a synthetic newsletter. Review and decide "
        "each sample change, undo or close without changing any real file or task."
    ),
    "My Voice Commands": (
        "Manage your exact local voice phrases and optional review corrections. "
        "Nothing listens, sends, or approves an action until you explicitly use a "
        "supported control."
    ),
    "Start local voice conversation": (
        "Choose whether recognized ordinary text may be submitted automatically in this "
        "text-only conversation. No microphone opens until you give consent and start."
    ),
    "Voice conversation silence": (
        "Choose how long ordinary speech must be quiet before a text-only request can send."
    ),
    "Send ordinary text on release": (
        "Enable automatic ordinary text requests only after a deliberate hold and release "
        "of the local dictation key in this conversation. Commands and approvals stay in review."
    ),
    "Compare Two Independent Fork Replies": (
        "Choose a second completed fresh fork from the same reviewed source, using "
        "a different configured text-only AI and the exact same first message. Read "
        "the two bounded excerpts privately. Nothing is sent, chosen or applied."
    ),
    "Send Last Answer to Another Agent": (
        "Review the selected fork's last answer with two configured text-only AIs. "
        "At most two more requests can use your plan or billing, each only when "
        "you review and choose Send Reviewed Text. Nothing else is sent or applied."
    ),
    "Second Opinion": (
        "Ask a different AI you have set up to review the last answer. Choose the AI, "
        "read exactly what will be sent, then choose Send for Review; nothing is sent "
        "before that. The review is labelled with which AI wrote it, is shown only "
        "here, and is not added to the conversation or sent to the first AI."
    ),
    "Ask Aside": (
        "Ask a side question about the conversation or task without adding it to "
        "either. The question is sent with what has been said so far, and the answer "
        "is shown and kept here only until that window closes; in a task the AI may "
        "only read. Escape stops a question that is still being answered."
    ),
    "Find in Saved Conversations": (
        "Search the text of every saved AI conversation for words you remember. Each "
        "result is a sentence: the conversation, when the message was said, and the "
        "words around the match. Enter opens that conversation on that message. "
        "Escape stops a search that is running, and results are kept for ten minutes."
    ),
    "Links and Files in This Conversation": (
        "Every file path and web link the AI named in this conversation, newest "
        "reply first, each with what kind of thing it is. Open asks first and only "
        "ever opens a document to read, a folder, or a web page; programs, scripts "
        "and shortcuts are never opened, and nothing is ever run."
    ),
    "Open From an AI Reply": (
        "Asks before anything named by the AI is opened, showing the whole path or "
        "address. No is the default and opens nothing."
    ),
}
