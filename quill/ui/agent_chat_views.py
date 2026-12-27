"""Native ordinary text-chat view wiring, separate from task view host."""

from typing import Any

import wx


def build_hosted_chat_views(
    window: Any, panel: wx.Panel, sizer: wx.Sizer, *, ask: bool, factory: Any
) -> Any:
    """Use the same native look for both hosted chat and application Ask."""

    def open_saved(identity: str) -> None:
        from quill.core.ai.agent_saved_session_index import load_selected_chat

        if window._busy or window._message.GetValue().strip():
            window._announce(
                "Finish the current reply or clear your unsent draft "
                "before opening a saved conversation."
            )
            return
        selected = load_selected_chat(window._store, identity)
        if selected is None:
            window._announce("That saved conversation is no longer available.")
        else:
            window.load_session(selected)

    return factory(
        window._conversation.model,
        lambda row: window._append_classic(row.classic_text or ""),
        window=window,
        parent=panel,
        sizer=sizer,
        classic=window._transcript,
        composer=lambda: getattr(window, "_message", None),
        announce=window._announce,
        window_kind="ask" if ask else "conversation",
        saved_directory=window._store,
        saved_identity=lambda: getattr(window._session, "session_id", ""),
        open_saved=open_saved if window._store is not None else None,
        guided_available=True,  # text-only conversation: no agent tool path
    )
