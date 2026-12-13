from __future__ import annotations

from pathlib import Path

from quill.ui.main_frame_vault import relative_note_path


def test_note_under_vault_returns_posix_relpath() -> None:
    assert relative_note_path(Path("/vault"), Path("/vault/sub/note.md")) == "sub/note.md"


def test_note_outside_vault_returns_none() -> None:
    assert relative_note_path(Path("/vault"), Path("/elsewhere/note.md")) is None


def test_no_document_path_returns_none() -> None:
    assert relative_note_path(Path("/vault"), None) is None


def test_no_vault_root_returns_none() -> None:
    assert relative_note_path(None, Path("/vault/note.md")) is None


# -- #3835 row 23: Enter on a sync-conflict row opens the conflicted note ----


def test_sync_conflict_row_opens_its_note(monkeypatch) -> None:  # noqa: ANN001
    from types import SimpleNamespace

    import quill.ui.dialog_contract as dialog_contract
    import quill.ui.vault_dialogs as vault_dialogs
    from quill.ui.main_frame_vault import VaultMixin

    class _View:
        def __init__(self, _wx, *, heading, items, on_activate) -> None:  # noqa: ANN001
            self.items = items
            self.on_activate = on_activate

        def populate(self, _dialog):  # noqa: ANN001, ANN202
            return SimpleNamespace(Add=lambda *a, **k: None)

        def activate_selected(self) -> None:  # Enter on the first row
            self.on_activate(self.items[0][1])

    class _Dialog:
        def __init__(self, *a, **k) -> None:  # noqa: ANN002, ANN003
            pass

        def CreateStdDialogButtonSizer(self, _flags):  # noqa: N802, ANN001, ANN202
            return object()

        def Destroy(self) -> None:  # noqa: N802
            pass

    monkeypatch.setattr(vault_dialogs, "VaultListDialog", _View)
    monkeypatch.setattr(dialog_contract, "apply_modal_ids", lambda *a, **k: None)
    fake_wx = SimpleNamespace(
        Dialog=_Dialog,
        DEFAULT_DIALOG_STYLE=0,
        RESIZE_BORDER=0,
        OK=1,
        CANCEL=2,
        EXPAND=0,
        ALL=0,
        ID_OK=5100,
        ID_CANCEL=5101,
    )

    class _Frame(VaultMixin):
        def __init__(self) -> None:
            self._wx = fake_wx
            self.frame = object()
            self.opened: list[tuple[str, int]] = []
            self.announced: list[str] = []

        def _show_modal_dialog(self, _dialog, _title):  # noqa: ANN001, ANN202
            return fake_wx.ID_OK

        def _open_vault_note(self, rel_path: str, offset: int) -> None:
            self.opened.append((rel_path, offset))

        def _announce(self, message: str) -> None:
            self.announced.append(message)

    frame = _Frame()
    result = SimpleNamespace(conflicts=("notes/a.md",), message="1 note(s) changed")

    frame._on_sync_done(result)  # noqa: SLF001

    assert frame.opened == [("notes/a.md", 0)]
    assert frame.announced == ["1 note(s) changed"]
