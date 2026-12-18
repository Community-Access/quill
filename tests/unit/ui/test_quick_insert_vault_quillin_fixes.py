from pathlib import Path


def test_quick_insert_uses_range_replacement_not_full_buffer_change() -> None:
    source = Path("quill/ui/main_frame_quick_insert.py").read_text(encoding="utf-8")
    assert "replace_as_one_undo" in source
    assert "editor.ChangeValue(new_text)" not in source
    assert "document_text[:caret] + text" not in source


def test_vault_publish_command_is_preparation_not_send() -> None:
    source = Path("quill/ui/main_frame_vault.py").read_text(encoding="utf-8")
    assert '"Prepare Note for Publishing"' in source
    assert "no note was published" in source


def test_quillin_timer_reload_stops_and_unbinds_each_timer() -> None:
    source = Path("quill/ui/main_frame_quillins.py").read_text(encoding="utf-8")
    assert "timers.append((timer, handler))" in source
    assert "self.frame.Unbind(self._wx.EVT_TIMER" in source
    assert "timers.pop(quillin_id, [])" in source
