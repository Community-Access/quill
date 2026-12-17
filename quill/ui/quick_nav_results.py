"""Keep Quick Nav's visible results and activation on the same query."""

from __future__ import annotations

from typing import Any

from quill.core.quick_nav import NavItem, filter_nav_items, nav_item_display


class QuickNavResults:
    def __init__(
        self,
        items: list[NavItem],
        search: Any,
        categories: Any,
        values: list[str | None],
        results: Any,
        settings: Any,
        wx: Any,
    ) -> None:
        self.items = items
        self.search = search
        self.categories = categories
        self.values = values
        self.results = results
        self.min_chars = max(1, int(getattr(settings, "quick_nav_min_chars", 1) or 1))
        self.delay = int(getattr(settings, "quick_nav_debounce_ms", 250) or 0)
        self.call_later = getattr(wx, "CallLater", None)
        self.timer: Any = None
        self.filtered: list[NavItem] = []
        self.shown: tuple[str, str | None] | None = None
        self.closed = False

    def _stop(self) -> None:
        timer, self.timer = self.timer, None
        if timer is not None:
            timer.Stop()

    def close(self) -> None:
        self.closed = True
        self._stop()

    def schedule(self, _event: object) -> None:
        self._stop()
        if self.delay > 0 and callable(self.call_later):
            self.timer = self.call_later(self.delay, self.refresh)
        else:
            self.refresh()

    def refresh(self, _event: object = None) -> None:
        if self.closed:
            return
        self._stop()
        index = self.categories.GetSelection()
        category = self.values[index] if 0 <= index < len(self.values) else None
        raw = self.search.GetValue()
        query = raw if len(raw.strip()) >= self.min_chars else ""
        if self.shown == (query, category):
            return
        # Preserve the item, never the old row number. An explicitly cleared
        # selection in a populated list must not turn into a jump to row zero.
        previous = self._selected()
        cleared = bool(self.filtered) and previous is None
        self.filtered = filter_nav_items(self.items, query, category)
        self.shown = query, category
        self.results.Set([nav_item_display(item) for item in self.filtered])
        if self.filtered and not cleared:
            row = 0
            if previous is not None:
                row = next((i for i, item in enumerate(self.filtered) if item is previous), 0)
            self.results.SetSelection(row)

    def _selected(self) -> NavItem | None:
        index = self.results.GetSelection()
        return self.filtered[index] if 0 <= index < len(self.filtered) else None

    def accept(self) -> NavItem | None:
        self.refresh()
        return self._selected()
