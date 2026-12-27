"""Detached beta rows have one owner, even if a Python wrapper is retained."""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps import converter_menu


class _Item:
    def __init__(self) -> None:
        self.attached = True
        self.destroyed = 0

    def Destroy(self) -> None:
        assert not self.attached, "the menu bar owns attached rows"
        assert self.destroyed == 0, "the detached item was already destroyed"
        self.destroyed += 1


class _Menu:
    def Remove(self, item: _Item) -> _Item:
        assert item.attached
        item.attached = False
        return item

    def Insert(self, _position: int, item: _Item) -> _Item:
        assert not item.attached and not item.destroyed
        item.attached = True
        return item


class _Frame:
    def __init__(self) -> None:
        self.callback = None
        self.bar = object()

    def GetId(self) -> int:
        return 42

    def GetMenuBar(self):
        return self.bar

    def SetMenuBar(self, bar) -> None:
        self.bar = bar

    def Bind(self, _event, callback) -> None:
        self.callback = callback


def _generation(host):
    menu = _Menu()
    items = [_Item() for _ in range(5)]
    rows = [(menu, item, index) for index, item in enumerate(items)]
    host._auphonic_rows = rows
    host._auphonic_shown = True
    host._auphonic_bar = host.frame.bar
    converter_menu.show_auphonic_rows(host)
    return rows, items


def test_retire_hidden_old_generation_without_destroying_new_or_attached_rows() -> None:
    host = SimpleNamespace(frame=_Frame(), _settings=SimpleNamespace(auphonic_beta=False))
    old_rows, old_items = _generation(host)
    assert all(not item.attached for item in old_items)
    host.frame.bar = object()
    new_rows, new_items = _generation(host)
    converter_menu.retire_auphonic_rows(old_rows, shown=False)
    converter_menu.retire_auphonic_rows(old_rows, shown=False)
    assert old_rows == []
    assert all(item.destroyed == 1 for item in old_items)
    assert len(new_rows) == 5 and all(not item.destroyed for item in new_items)
    host._settings.auphonic_beta = True
    converter_menu.show_auphonic_rows(host)
    assert all(item.attached for item in new_items)
    # Attached rows are still native-owned; the previous bar destroys them.
    converter_menu.retire_auphonic_rows(new_rows, shown=True)
    assert new_rows == [] and all(not item.destroyed for item in new_items)


def test_frame_destroy_releases_hidden_rows_once_not_on_child_destroy() -> None:
    host = SimpleNamespace(frame=_Frame(), _settings=SimpleNamespace(auphonic_beta=False))
    rows, items = _generation(host)
    converter_menu.bind_auphonic_lifetime(host, SimpleNamespace(EVT_WINDOW_DESTROY=object()))
    assert host.frame.callback is not None
    seen = []

    def event(id_):
        return SimpleNamespace(GetId=lambda: id_, Skip=lambda: seen.append(id_))

    host.frame.callback(event(43))
    assert len(rows) == 5 and all(not item.destroyed for item in items)
    host.frame.callback(event(42))
    host.frame.callback(event(42))
    assert seen == [43, 42, 42]
    assert rows == [] and all(item.destroyed == 1 for item in items)
    assert host._auphonic_bar is None


def test_actual_rebuild_submits_retirement_only_after_replacement(monkeypatch) -> None:
    from inspect import unwrap

    from quill.apps.converter import QuillConverterFrame

    host = SimpleNamespace(
        frame=_Frame(),
        _settings=SimpleNamespace(auphonic_beta=False),
        _windows=SimpleNamespace(install=lambda *_a: None, register=lambda *_a: None),
    )
    old_rows, old_items = _generation(host)

    def build(owner, _wx, **_kwargs):
        new_bar = object()
        # Keep newly hidden rows off the attached old bar during construction.
        menu = _Menu()
        owner._auphonic_rows = [(menu, _Item(), i) for i in range(5)]
        owner._auphonic_shown = True
        owner._auphonic_bar = new_bar
        converter_menu.show_auphonic_rows(owner)
        return new_bar

    monkeypatch.setattr(converter_menu, "build_menu_bar", build)
    unwrap(QuillConverterFrame._build_menu_bar)(host)
    assert old_rows == [] and all(item.destroyed == 1 for item in old_items)
    assert len(host._auphonic_rows) == 5
    assert all(not item.destroyed for _menu, item, _pos in host._auphonic_rows)


def test_failed_attachment_retires_attempted_rows_but_not_previous(monkeypatch) -> None:
    from inspect import unwrap

    import pytest

    from quill.apps.converter import QuillConverterFrame

    host = SimpleNamespace(
        frame=_Frame(),
        _settings=SimpleNamespace(auphonic_beta=False),
        _windows=SimpleNamespace(install=lambda *_a: None, register=lambda *_a: None),
    )
    old_rows, old_items = _generation(host)
    new_items = []

    def build(owner, _wx, **_kwargs):
        new_bar = object()
        menu = _Menu()
        new_items.extend(_Item() for _ in range(5))
        owner._auphonic_rows = [(menu, item, i) for i, item in enumerate(new_items)]
        owner._auphonic_shown = True
        owner._auphonic_bar = new_bar
        converter_menu.show_auphonic_rows(owner)
        return new_bar

    def fail(_bar):
        raise RuntimeError("attachment failed")

    monkeypatch.setattr(converter_menu, "build_menu_bar", build)
    monkeypatch.setattr(host.frame, "SetMenuBar", fail)
    with pytest.raises(RuntimeError, match="attachment failed"):
        unwrap(QuillConverterFrame._build_menu_bar)(host)
    # The real shared generation wrapper restores host's previous fields.
    # Its original row cache has not been mutated or destroyed.
    assert len(old_rows) == 5 and all(not item.destroyed for item in old_items)
    assert all(item.destroyed == 1 for item in new_items)
