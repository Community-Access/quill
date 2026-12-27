"""One modal opening, with verified agent owner/epoch and native lifetime."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any
from weakref import ReferenceType, ref

from quill.core.ai.conversation_model import ConversationModel
from quill.core.announce.presentation_transition import ReplayLease
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, agent_window_is_live

HELD = "Exit Presenting before opening this unverified message snapshot."


def owners(parent: Any) -> Iterator[Any]:
    seen: set[int] = set()
    for _ in range(32):
        if parent is None or id(parent) in seen:
            return
        seen.add(id(parent))
        yield parent
        get_parent = getattr(parent, "GetParent", None)
        if not callable(get_parent):
            return
        try:
            parent = get_parent()
        except RuntimeError:
            return


@dataclass(frozen=True, slots=True)
class _ReadOwner:
    service: AnnouncementService | None
    current: Callable[[], bool]
    protected: Callable[[], bool]
    windows: tuple[Any, ...] = ()


def _unverified() -> _ReadOwner:
    return _ReadOwner(None, lambda: False, lambda: True)


def _window_model(window: Any) -> Any:
    conversation = getattr(window, "_conversation", None)
    return (
        conversation.model
        if conversation is not None and hasattr(conversation, "model")
        else getattr(window, "_model", None)
    )


def _native_owner(window: Any) -> _ReadOwner | None:
    view = getattr(window, "_views", None)
    binding = getattr(view, "_voice", None)
    if binding is None:
        return None  # standalone app Ask and ordinary non-agent readers
    try:
        hooks = binding.hooks
        owner, settings, service = hooks.owner, hooks.settings, hooks.announcements
        model = view.model
        if (
            owner is None
            or not isinstance(model, ConversationModel)
            or not isinstance(service, AnnouncementService)
            or hooks.app not in ("quill", "lite")
        ):
            return _unverified()
        full = getattr(owner, "_frame", None) if hooks.app == "quill" else None
        frame = getattr(full, "frame", None)
    except (AttributeError, RuntimeError):
        return _unverified()

    def current() -> bool:
        return (
            agent_window_is_live(window, view)
            and view.window is window
            and window._views is view
            and LIVE_AGENT_VIEWS.get(model.session.id) is view
            and view.model is model
            and _window_model(window) is model
            and view._voice is binding
            and not binding.closed
            and binding.hooks is hooks
            and hooks.owner is owner
            and hooks.settings is settings
            and hooks.announcements is service
            and owner.settings is settings
            and (
                hooks.app == "lite"
                or (
                    full is not None
                    and owner._frame is full
                    and full.frame is frame
                    and agent_window_is_live(frame)
                    and full._announcement_service is service
                )
            )
        )

    return _ReadOwner(
        service,
        current,
        lambda: presenting(window) or presenting(owner) or presenting(full),
        (window, frame) if frame is not None else (window,),
    )


def register_legacy_read_owner(dialog: Any, chat: Any) -> None:
    """Actual Ask constructor explicitly binds its controller, not a wx parent guess."""
    dialog._legacy_read_controller = ref(chat)


def _legacy_owner(dialog: Any) -> _ReadOwner | None:
    reference = getattr(dialog, "_legacy_read_controller", None)
    if reference is None:
        return None
    if not isinstance(reference, ReferenceType):
        return _unverified()
    chat = reference()
    try:
        owner = chat._presentation_owner
        if chat.dialog is not dialog or owner._ask_quill_dialog is not chat:
            return _unverified()
        model, settings, frame = chat._model, owner.settings, owner.frame
        service = owner._announce_service()
    except (AttributeError, RuntimeError):
        return _unverified()
    if not isinstance(service, AnnouncementService) or not isinstance(model, ConversationModel):
        return _unverified()

    def current() -> bool:
        return (
            reference() is chat
            and dialog._legacy_read_controller is reference
            and chat.dialog is dialog
            and not getattr(chat, "_closed", False)
            and chat._presentation_owner is owner
            and owner._ask_quill_dialog is chat
            and owner._announcement_service is service
            and owner.settings is settings
            and owner.frame is frame
            and agent_window_is_live(dialog)
            and agent_window_is_live(frame)
            and chat._model is model
        )

    return _ReadOwner(
        service,
        current,
        lambda: presenting(dialog) or presenting(owner),
        (dialog, frame),
    )


def _read_owner(ancestors: tuple[Any, ...]) -> _ReadOwner | None:
    for window in ancestors:
        owner = _legacy_owner(window) or _native_owner(window)
        if owner is not None:
            return owner
    return None


def _current(owner: _ReadOwner | None) -> bool:
    try:
        return owner is None or owner.current()
    except (AttributeError, RuntimeError):
        return False


def _protected(ancestors: tuple[Any, ...], owner: _ReadOwner | None) -> bool:
    try:
        if owner is not None:
            return (
                not _current(owner)
                or owner.protected()
                or (owner.service is not None and owner.service.presentation_active)
                or any(presenting(window) for window in ancestors)
            )
        return any(
            presenting(window)
            or (
                isinstance(
                    service := getattr(window, "_announcement_service", None),
                    AnnouncementService,
                )
                and service.presentation_active
            )
            for window in ancestors
        )
    except (AttributeError, RuntimeError):
        return True


def owner_protected(parent: Any) -> bool:
    ancestors = tuple(owners(parent))
    return _protected(ancestors, _read_owner(ancestors))


class ReadReviewScope:
    """One read snapshot; ordinary model appends do not invalidate the opening."""

    def __init__(self, parent: Any) -> None:
        self.parent = parent
        self._ancestors = tuple(owners(parent))
        self._owner = _read_owner(self._ancestors)
        self.protected = _protected(self._ancestors, self._owner)
        self._epochs: dict[AnnouncementService, int] = {}
        if self._owner is not None:
            service = self._owner.service
            if service is not None:
                self._epochs[service] = service.presentation_epoch
        else:
            for window in self._ancestors:
                service = getattr(window, "_announcement_service", None)
                if isinstance(service, AnnouncementService):
                    self._epochs[service] = service.presentation_epoch
        self._active = True
        self._leases: list[ReplayLease] = []
        self._invalidate: Callable[[], None] | None = None
        self._watches: list[tuple[Any, Callable[..., None]]] = []
        self._timer: Any = None

    @property
    def valid(self) -> bool:
        if self._watches:
            from quill.ui.surface_lifetime import window_is_going

            if any(window_is_going(window) for window, _handler in self._watches):
                return False
        return (
            self._active
            and _current(self._owner)
            and all(service.presentation_epoch == epoch for service, epoch in self._epochs.items())
            and (self.protected or not _protected(self._ancestors, self._owner))
        )

    def _retire(self) -> None:
        if self._active:
            invalidate = self._invalidate
            self.close()
            if invalidate is not None:
                invalidate()

    def check(self) -> bool:
        if not self.valid:
            self._retire()
            return False
        return True

    def bind(self, invalidate: Callable[[], None]) -> None:
        self._invalidate = invalidate
        for service, epoch in self._epochs.items():
            if self._active:
                lease = ReplayLease(service, epoch, self._retire)
                if self._active:
                    self._leases.append(lease)
                else:
                    lease.close()
        if not self.valid:
            self._retire()

    def bind_native(self, dialog: Any, invalidate: Callable[[], None]) -> None:
        """Watch actual modal/owner lifetimes only while the dialog is open."""
        import wx

        from quill.ui.surface_lifetime import destroy_event_matches, window_is_going

        self.bind(invalidate)
        if not self._active:
            return
        targets = self._owner.windows if self._owner is not None else ()
        seen: set[int] = set()
        for window in (dialog, *targets):
            if id(window) in seen:
                continue
            seen.add(id(window))
            if window_is_going(window):
                self.close() if window is dialog else self._retire()
                return
            try:
                window_id = window.GetId()

                def destroyed(event: Any, target: Any = window, identity: int = window_id) -> None:
                    if destroy_event_matches(event, target, identity):
                        self.close() if target is dialog else self._retire()
                    event.Skip()

                window.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
                self._watches.append((window, destroyed))
            except RuntimeError:
                self.close() if window is dialog else self._retire()
                return

        if self._owner is None:
            return  # ordinary non-agent and standalone paths retain original behavior

        def poll() -> None:
            self._timer = None
            if not self._active:
                return
            if window_is_going(dialog):
                self.close()
                return
            if not self.valid or any(window_is_going(window) for window in targets):
                self._retire()
                return
            self._timer = wx.CallLater(100, poll)

        poll()

    def close(self) -> None:
        self._active = False
        self._invalidate = None
        timer, self._timer = self._timer, None
        if timer is not None:
            try:
                timer.Stop()
            except RuntimeError:
                pass  # already retired native timer
        for lease in self._leases:
            lease.close()
        self._leases.clear()
        watches, self._watches = self._watches, []
        if watches:
            import wx

            for window, handler in watches:
                try:
                    if window:
                        window.Unbind(wx.EVT_WINDOW_DESTROY, handler=handler)
                except RuntimeError:
                    pass  # native owner/dlg already destroyed
