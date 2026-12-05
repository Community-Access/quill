"""QUILL Scan's own default keyboard bindings.

Kept separate from :mod:`quill.core.app_keymaps` under the module-size ratchet.
These are app keys: QUILL Scan owns them without changing the editor's meaning.
"""

from __future__ import annotations

__all__ = ["SCAN_KEYMAPS"]

SCAN_KEYMAPS: dict[str, str] = {
    "file.open_session": "Ctrl+O",
    "file.save_session": "Ctrl+Shift+S",
    "file.save_text": "Ctrl+S",
    "file.save_all": "Ctrl+Shift+E",
    "edit.undo": "Ctrl+Z",
    "edit.redo": "Ctrl+Y",
    "edit.cut": "Ctrl+X",
    "edit.copy": "Ctrl+C",
    "edit.paste": "Ctrl+V",
    "edit.delete": "Del",
    "edit.select_all": "Ctrl+A",
    "edit.find_all_pages": "Ctrl+F",
    "edit.find_next": "F3",
    "edit.find_previous": "Shift+F3",
    "view.focus_text": "Ctrl+E",
    "view.report_status": "F9",
    "view.focus_status": "F6",
    "view.repeat_message": "Shift+F9",
    "scan.refresh": "F4",
    "scan.quick_scan": "F5",
    "scan.image_only": "Shift+F5",
    "scan.next_page": "Ctrl+F5",
    "scan.compare_models": "Ctrl+Alt+M",
    "scan.stop": "Esc",
    "tools.command_palette": "Ctrl+Shift+P",
    "tools.preferences": "Ctrl+,",
    "tools.get_tesseract": "Ctrl+Alt+T",
    "tools.keymap_editor": "Ctrl+Alt+Shift+Space",
    "tools.hosted_ai_chat_key": "Ctrl+6",
    "tools.hosted_ai_which": "Ctrl+8",
    "tools.hosted_ai_choose": "Ctrl+4",
    "tools.hosted_ai_chatgpt": "Alt+F5",
    "tools.hosted_ai_own_key": "Alt+F2",
    "tools.hosted_ai_sign_in": "Ctrl+Alt+Shift+F4",
    "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
    "tools.hosted_ai_web_searches": "Ctrl+9",
    "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
    "scan.ai_page": "Ctrl+Alt+F5",
    "scan.ai_compare": "Ctrl+Alt+C",
    "help.context": "F1",
    "help.user_guide": "Ctrl+F1",
    "help.keyboard_reference": "Ctrl+Alt+K",
    "help.release_notes": "Shift+F1",
    "help.whats_new": "Ctrl+Shift+F1",
    "help.support": "Ctrl+Alt+F2",
    "help.save_diagnostics": "Ctrl+Alt+D",
    "help.check_updates": "Ctrl+Alt+U",
    "help.about": "Alt+F1",
}
