from pathlib import Path

from quill.core.ai import sessions
from quill.core.ai.agent_saved_session_index import load_selected_chat, saved_chats


def test_saved_index_reuses_actual_store_and_revalidates_selection(tmp_path: Path) -> None:
    stored = sessions.new_session("Example conversation")
    stored = sessions.append_turn(stored, sessions.ROLE_USER, "Question")
    stored = sessions.append_turn(stored, sessions.ROLE_ASSISTANT, "Answer")
    sessions.save_session(stored, directory=tmp_path)
    entries = saved_chats(tmp_path)
    assert len(entries) == 1
    item = entries[0]
    assert item.title == "Example conversation"
    assert item.message_count == 2
    assert item.as_session().id == item.row_id
    assert load_selected_chat(tmp_path, item.row_id) == stored
    assert saved_chats(tmp_path, open_ids=(stored.session_id,)) == ()
    assert load_selected_chat(tmp_path, stored.session_id) is None
    assert load_selected_chat(tmp_path, "stored-chat:../../secret") is None
    sessions.delete_session(stored.session_id, directory=tmp_path)
    assert load_selected_chat(tmp_path, item.row_id) is None
