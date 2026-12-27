"""A single explicit conversation publication, bound to its actual owner and records."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_views_host import agent_window_is_live
from quill.ui.conversation_read_privacy import ReadReviewScope, owner_protected, owners
from quill.ui.outcome_announce import CLIPBOARD_FAILED

PUBLICATION_HELD = "The conversation or its privacy context changed. Nothing was shared."


class ConversationPublicationLease:
    """Use only for an existing explicit copy, quote, insert or reading-copy action.

    The actual raw model remains authoritative. This is a short-lived identity
    check around one publication, not an export grant, writer, or Presenting mode.
    """

    def __init__(
        self,
        parent: Any,
        current_model: Callable[[], ConversationModel],
        *,
        selected: Callable[[], str] | None = None,
    ) -> None:
        self._parent = parent
        self._scope = ReadReviewScope(parent)
        self._ancestors = tuple(owners(parent))
        self._current_model = current_model
        self._selected = selected
        self._model: ConversationModel | None = None
        self._session = ""
        self._record_id = ""
        self._records: tuple[Any, ...] = ()
        self._runtime: tuple[Any, ...] | None = None
        self._views: list[tuple[Any, Any, Any, Any]] = []
        if self._scope.protected or not self._scope.valid:
            return
        model = current_model()
        if not isinstance(model, ConversationModel):
            return
        self._model, self._session = model, model.session.id
        if selected is not None:
            identity = selected()
            if not identity:
                self._model = None
                return
            self._record_id = identity
            self._records = (model.record(identity),)
        else:
            self._records = model.records
        for window in self._ancestors:
            view = getattr(window, "_views", None)
            if view is not None:
                self._views.append((
                    window,
                    view,
                    getattr(view, "_dispatch", None),
                    getattr(view, "active_panel", None),
                ))
            key = getattr(window, "_runtime_key", "")
            if key and self._runtime is None:
                self._runtime = (window, window._runtime_owner, key, window.GetParent())

    @classmethod
    def capture(
        cls,
        parent: Any,
        current_model: Callable[[], ConversationModel],
        *,
        selected: Callable[[], str] | None = None,
    ) -> ConversationPublicationLease | None:
        try:
            lease = cls(parent, current_model, selected=selected)
            if lease.valid:
                return lease
            lease.close()
        except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
            pass
        return None

    @property
    def record_id(self) -> str:
        return self._record_id

    @property
    def valid(self) -> bool:
        try:
            current_ancestors = tuple(owners(self._parent))
            if (
                self._model is None
                or not self._scope.valid
                or self._scope.protected
                or len(current_ancestors) != len(self._ancestors)
                or any(a is not b for a, b in zip(current_ancestors, self._ancestors, strict=True))
                or not all(agent_window_is_live(window) for window in self._ancestors)
                or self._current_model() is not self._model
                or self._model.session.id != self._session
            ):
                return False
            if any(
                getattr(window, "_views", None) is not view
                or getattr(view, "_dispatch", None) is not dispatch
                or not getattr(dispatch, "active", True)
                or getattr(view, "active_panel", None) is not active
                for window, view, dispatch, active in self._views
            ):
                return False
            if self._runtime is not None:
                window, owner, key, parent = self._runtime
                if (
                    window._runtime_owner is not owner
                    or window.GetParent() is not parent
                    or getattr(parent, "_quill_agent_runtime_owner", None) is not owner
                    or window._runtime_key != key
                    or key != self._session
                    or not owner.host.owns_registered_model(key, self._model)
                ):
                    return False
            if self._selected is not None:
                return bool(
                    self._selected() == self._record_id
                    and self._model.record(self._record_id) is self._records[0]
                )
            current = self._model.records
            return len(current) == len(self._records) and all(
                before is after for before, after in zip(self._records, current, strict=True)
            )
        except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
            return False

    def close(self) -> None:
        self._scope.close()


def composer_position(control: Any) -> tuple[str, tuple[int, int], int, int | None]:
    """The native draft still belongs to this control, including programmatic revisions."""
    return (
        control.GetValue(),
        tuple(control.GetSelection()),
        control.GetInsertionPoint(),
        getattr(control, "draft_revision", None),
    )


def copy_selected_message(self: Any, copy: Callable[[Any, str], bool]) -> None:
    if owner_protected(self):
        self._announce("Exit Presenting before copying this message.")
        return
    if not self._messages.selected():
        return
    lease = ConversationPublicationLease.capture(
        self, lambda: self._model, selected=self._messages.selected
    )
    if lease is None:
        self._announce(PUBLICATION_HELD)
        return
    publication_started = False
    try:
        message = self._message()
        if message is not None:
            if not lease.valid:
                self._announce(PUBLICATION_HELD)
                return
            publication_started = True
            self._announce("Copied." if copy(wx, message.text) else CLIPBOARD_FAILED)
    except (AttributeError, KeyError, RuntimeError, ValueError):
        self._announce(
            "The action could not be confirmed. Review before trying again."
            if publication_started
            else PUBLICATION_HELD
        )
    finally:
        lease.close()


def quote_selected_message(self: Any, quote: Callable[[ConversationModel, str], str]) -> None:
    if owner_protected(self):
        self._announce("Exit Presenting before quoting in the composer.")
        return
    if self._review_only_exit is not None:
        self._announce("Close this read-only review to write a reply in the conversation.")
        return
    composer = self._composer()
    if not self._messages.selected() or composer is None:
        return
    lease = ConversationPublicationLease.capture(
        self, lambda: self._model, selected=self._messages.selected
    )
    if lease is None:
        self._announce(PUBLICATION_HELD)
        return
    publication_started = False
    try:
        model = self._model
        before = composer_position(composer)
        # Never replace an existing draft or submit the quote.
        prefix = "\n\n" if before[0].strip() else ""
        text = prefix + quote(model, lease.record_id)
        if (
            not lease.valid
            or self._composer() is not composer
            or not composer.IsEditable()
            or not composer.IsEnabled()
            or composer_position(composer) != before
        ):
            self._announce(PUBLICATION_HELD)
            return
        end = composer.GetLastPosition()
        composer.SetInsertionPoint(end)
        expected_revision = before[3] + 1 if before[3] is not None else None

        def positioned() -> bool:
            return (
                self._model is model
                and self._composer() is composer
                and composer_position(composer) == (before[0], (end, end), end, expected_revision)
            )

        if (
            not lease.valid
            or not composer.IsEditable()
            or not composer.IsEnabled()
            or not positioned()
        ):
            # Restore only our own exact caret move, never a newer user edit
            # or selection that arrived while the control was repositioned.
            if positioned() and composer.IsEditable() and composer.IsEnabled():
                composer.SetInsertionPoint(before[2])
                composer.SetSelection(*before[1])
            self._announce(PUBLICATION_HELD)
            return
        publication_started = True
        composer.WriteText(text)
        if lease.valid and self._composer() is composer:
            composer.SetFocus()
    except (AttributeError, KeyError, RuntimeError, ValueError):
        self._announce(
            "The action could not be confirmed. Review before trying again."
            if publication_started
            else PUBLICATION_HELD
        )
    finally:
        lease.close()


def copy_hosted_last(self: Any, copy: Callable[[Any, str], bool]) -> None:
    if owner_protected(self):
        self._announce("Exit Presenting before copying this reply.")
        return
    lease = ConversationPublicationLease.capture(self, lambda: self._conversation.model)
    if lease is None:
        self._announce(PUBLICATION_HELD)
        return
    publication_started = False
    try:
        answer = self._conversation.last_answer()
        if not answer:
            self._announce("There is no reply yet.")
            return
        if not lease.valid:
            self._announce(PUBLICATION_HELD)
            return
        publication_started = True
        if copy(wx, answer):
            self._announce("Copied.")
        else:
            self._announce(CLIPBOARD_FAILED)
    except (AttributeError, KeyError, RuntimeError, ValueError):
        self._announce(
            "The action could not be confirmed. Review before trying again."
            if publication_started
            else PUBLICATION_HELD
        )
    finally:
        lease.close()


def insert_hosted_last(self: Any) -> None:
    if owner_protected(self):
        self._announce("Exit Presenting before inserting this reply.")
        return
    lease = ConversationPublicationLease.capture(self, lambda: self._conversation.model)
    if lease is None:
        self._announce(PUBLICATION_HELD)
        return
    publication_started = False
    try:
        insert = self._on_insert
        answer = self._conversation.last_answer()
        if not answer:
            self._announce("There is no reply yet.")
            return
        if insert is not None:
            if not lease.valid or self._on_insert is not insert:
                self._announce(PUBLICATION_HELD)
                return
            publication_started = True
            insert(answer)
            self._announce("Inserted. Press Control Z to undo.")
    except (AttributeError, KeyError, RuntimeError, ValueError):
        self._announce(
            "The action could not be confirmed. Review before trying again."
            if publication_started
            else PUBLICATION_HELD
        )
    finally:
        lease.close()
