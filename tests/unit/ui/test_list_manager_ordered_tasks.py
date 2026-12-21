"""List Manager keeps an ordered task list ordered ("1. [ ] x" is not a bullet)."""

from __future__ import annotations

from quill.ui.main_frame_list_manager import ListManagerMixin, _ListManagerItem, _ListManagerState


class _Manager(ListManagerMixin):
    def _indent_width(self) -> int:
        return 2

    def _indent_unit(self) -> str:
        return "  "


def _round_trip(lines: list[str]) -> str:
    manager = _Manager()
    items = []
    for line in lines:
        indent, kind, bullet, checked, body = manager._parse_list_manager_line(line)  # type: ignore[misc]
        items.append(
            _ListManagerItem(
                kind=kind,
                text=body,
                level=len(indent) // 2,
                bullet=bullet,
                checked=checked,
            )
        )
    state = _ListManagerState(start=0, end=0, trailing_newline=False, base_indent="", items=items)
    return manager._render_list_manager_block(state)


def test_ordered_task_items_stay_numbered_and_keep_their_state() -> None:
    out = _round_trip(["1. [ ] one", "2. [x] two", "3. [ ] three"])
    assert out.splitlines() == ["1. [ ] one", "2. [x] two", "3. [ ] three"]


def test_bulleted_tasks_and_plain_ordered_items_are_unchanged() -> None:
    out = _round_trip(["- [ ] a", "* [x] b", "1. plain"])
    assert out.splitlines() == ["- [ ] a", "* [x] b", "1. plain"]


def test_ordered_tasks_renumber_after_a_removal() -> None:
    assert _round_trip(["1. [ ] one", "5. [x] two"]).splitlines() == ["1. [ ] one", "2. [x] two"]
