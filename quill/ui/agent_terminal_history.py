"""One explicit Terminal history recall, using the existing native draft and owner."""

from __future__ import annotations

from copy import copy
from typing import Any

import wx

from quill.ui.agent_publication_scope import (
    PUBLICATION_HELD,
    ConversationPublicationLease,
    composer_position,
)
from quill.ui.conversation_read_privacy import owner_protected

HISTORY_HELD = "Exit Presenting before recalling instruction history."


class HistoryReviewLease:
    """A history selection can never replace a changed or foreign native draft."""

    def __init__(
        self, panel: Any, composer: Any, publication: ConversationPublicationLease
    ) -> None:
        self.panel = panel
        self.composer = composer
        self.publication = publication
        self.history = panel._history
        self.history_state = self.history.navigation_snapshot()
        self.draft = composer_position(composer)
        self.draft_selection = panel._draft_selection

    @classmethod
    def capture(cls, panel: Any, composer: Any) -> HistoryReviewLease | None:
        publication = ConversationPublicationLease.capture(panel, lambda: panel._model)
        if publication is None:
            return None
        try:
            lease = cls(panel, composer, publication)
            if lease.valid:
                return lease
        except (AttributeError, RuntimeError, TypeError, ValueError):
            pass
        publication.close()
        return None

    @property
    def source_current(self) -> bool:
        try:
            return bool(
                self.publication.valid
                and self.panel._composer() is self.composer
                and self.panel._history is self.history
                and self.history.navigation_snapshot() == self.history_state
                and self.panel._draft_selection == self.draft_selection
                and self.composer
                and self.composer.IsEditable()
                and self.composer.IsEnabled()
            )
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return False

    @property
    def valid(self) -> bool:
        try:
            return self.source_current and composer_position(self.composer) == self.draft
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return False

    def close(self) -> None:
        self.publication.close()


def recall_history(panel: Any, composer: Any, *, previous: bool) -> bool:
    """Arrow recall on an exact single-line draft; protected arrows remain navigation."""
    if owner_protected(panel):
        return False
    lease = HistoryReviewLease.capture(panel, composer)
    if lease is None:
        panel._announce(PUBLICATION_HELD)
        return True
    try:
        # Only the cursor and remembered draft on this ephemeral copy may move.
        # The existing history remains untouched if the owner/record/draft changed.
        candidate = copy(lease.history)
        was_navigating = candidate.navigating
        value = lease.draft[0]
        new = candidate.previous(value) if previous else candidate.next(value)
        if not was_navigating and not candidate.navigating:
            return False
        if not lease.valid:
            panel._announce(PUBLICATION_HELD)
            return True
        # ChangeValue is the existing native recall path; it never sends.
        composer.ChangeValue(new)
        if not lease.source_current or composer.GetValue() != new:
            return True
        panel._history = candidate
        if previous and not was_navigating:
            panel._draft_selection = lease.draft[1]
        if was_navigating and not candidate.navigating:
            composer.SetSelection(*lease.draft_selection)
        else:
            composer.SetInsertionPointEnd()
        return True
    except (AttributeError, KeyError, RuntimeError, ValueError):
        panel._announce("The instruction history recall could not be completed.")
        return True
    finally:
        lease.close()


def retire_history_dialog(dialog: Any) -> None:
    """Immediately hide/clear raw native query or result controls on owner retirement."""
    if not dialog:
        return
    try:
        # The native TextEntryDialog also exposes the text as its own value.
        set_value = getattr(dialog, "SetValue", None)
        if callable(set_value):
            set_value("")
        children = list(dialog.GetChildren())
        while children:
            child = children.pop()
            children.extend(child.GetChildren())
            if isinstance(child, wx.TextCtrl):
                child.ChangeValue("")
            elif isinstance(child, (wx.ListBox, wx.Choice)):
                child.Clear()
            elif isinstance(child, wx.ListCtrl):
                child.DeleteAllItems()
    finally:
        if dialog.IsModal():
            dialog.EndModal(wx.ID_CANCEL)
        else:
            dialog.Hide()
