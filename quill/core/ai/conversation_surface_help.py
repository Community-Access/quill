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
