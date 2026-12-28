"""Fail-closed transactions for editing text in external Windows targets.

A target probe is advisory until this module captures a session and revalidates
it immediately before mutation. Selection text is treated as a compare-before-
write value. The transaction never logs document text and never falls back from
a partial keyboard injection, because a partial write may already have changed
the target.

Windows-only, wx-free.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from quill.core.external_text import (
    ExternalTextReason,
    OperationResult,
    OperationStatus,
    SelectionSnapshot,
    TargetSnapshot,
    TargetState,
    TextCapability,
    TextReplacement,
)
from quill.platform.windows.clipboard_problems import CLIPBOARD_PROBLEMS, PASTE_WAIT_PROBLEMS
from quill.platform.windows.clipboard_transaction import (
    ClipboardOutcome,
    ClipboardPort,
    ClipboardStatus,
    ClipboardTransaction,
    PasteWait,
    WindowsClipboardPort,
    rich_payload,
)
from quill.platform.windows.text_injector import (
    MODIFIER_WAIT_S,
    InjectionResult,
    move_caret_left_checked,
    send_backspaces_checked,
    send_paste_checked,
    send_text_checked,
)
from quill.platform.windows.typed_readback import (
    TYPE_SETTLE_S,
    Arrival,
    ReadAround,
    check_arrival,
    prefers_clipboard,
    wait_for_arrival,
)

__all__ = [
    "SelectionCapture",
    "TargetProbe",
    "TextSession",
    "TextSessionCapture",
    "TextTransaction",
]

#: Long enough for one keyboard step to wait out a held Alt, Ctrl or Windows
#: key (``MODIFIER_WAIT_S``) and still finish: at 1.0 s against a 2.0 s wait, a
#: transaction could erase an abbreviation and then give up (#4714 row 44).
_DEFAULT_TIMEOUT_S = MODIFIER_WAIT_S + 1.0
#: The longest we wait for a target to take a paste before restoring the clipboard.
_DEFAULT_PASTE_SETTLE_S = 0.5


class TargetProbe(Protocol):
    """Callable boundary for capturing the focused target."""

    def __call__(self) -> TargetSnapshot:
        """Return the current target snapshot."""
        ...


class SelectionCapture(Protocol):
    """Callable boundary for capturing text from one target."""

    def __call__(self, target: TargetSnapshot) -> SelectionSnapshot | None:
        """Return a bounded selection snapshot for *target*."""
        ...


@dataclass(frozen=True, slots=True)
class TextSession:
    """The target and optional selection captured before an operation."""

    target: TargetSnapshot
    selection: SelectionSnapshot | None = None


@dataclass(frozen=True, slots=True)
class TextSessionCapture:
    """Result of capturing a target session without raising platform errors."""

    session: TextSession | None
    result: OperationResult | None = None


class TextTransaction:
    """Capture, revalidate, and perform one external text operation."""

    def __init__(
        self,
        target_probe: TargetProbe,
        selection_capture: SelectionCapture | None = None,
        *,
        clipboard: ClipboardPort | None = None,
        send_text: Callable[[str], InjectionResult] = send_text_checked,
        send_backspaces: Callable[[int], InjectionResult] = send_backspaces_checked,
        send_paste: Callable[[], InjectionResult] = send_paste_checked,
        move_caret: Callable[[int], InjectionResult] = move_caret_left_checked,
        clock: Callable[[], float] = time.monotonic,
        timeout_s: float = _DEFAULT_TIMEOUT_S,
        paste_consumed: Callable[[], bool] | None = None,
        paste_settle_s: float = _DEFAULT_PASTE_SETTLE_S,
        cancelled: Callable[[], bool] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        read_around: ReadAround | None = None,
        type_settle_s: float = TYPE_SETTLE_S,
    ) -> None:
        self._target_probe = target_probe
        self._selection_capture = selection_capture
        self._clipboard = clipboard
        self._send_text = send_text
        self._send_backspaces = send_backspaces
        self._send_paste = send_paste
        self._move_caret = move_caret
        self._clock = clock
        self._timeout_s = max(0.0, float(timeout_s))
        self._started_at = 0.0
        self._paste_consumed = paste_consumed
        self._paste_settle_s = max(0.0, float(paste_settle_s))
        self._cancelled = cancelled
        self._sleep = sleep
        #: Reads the text either side of the caret, so typed text is reported
        #: applied only once it is seen to have arrived as typed (#5122).
        self._read_around = read_around
        self._type_settle_s = max(0.0, float(type_settle_s))

    def capture_session(
        self,
        *,
        capability: TextCapability,
        include_selection: bool = False,
    ) -> TextSessionCapture:
        """Capture and validate a target before any external mutation."""
        self._started_at = self._clock()
        try:
            target = self._target_probe()
        except Exception:  # noqa: BLE001
            return TextSessionCapture(
                None,
                self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.ADAPTER_UNAVAILABLE,
                    "The focused target could not be inspected.",
                    capability=capability,
                ),
            )

        problem = self._target_policy_result(target, capability)
        if problem is not None:
            return TextSessionCapture(None, problem)
        if self._expired():
            return TextSessionCapture(
                None,
                self._timeout_result(target, capability),
            )

        selection = None
        if include_selection:
            selection_result = self._capture_selection(target, capability)
            if isinstance(selection_result, OperationResult):
                return TextSessionCapture(None, selection_result)
            selection = selection_result
        return TextSessionCapture(TextSession(target, selection))

    def insert_text(
        self,
        text: str,
        *,
        use_clipboard: bool = False,
        caret_from_end: int = 0,
    ) -> OperationResult:
        """Insert *text* at a validated external caret."""
        captured = self.capture_session(capability=TextCapability.INSERT_TEXT)
        if captured.session is None:
            return captured.result or self._generic_failure()
        session = captured.session
        problem = self._revalidate(session, TextCapability.INSERT_TEXT)
        if problem is not None:
            return problem
        return self._deliver(
            session,
            text,
            capability=TextCapability.INSERT_TEXT,
            use_clipboard=use_clipboard,
            caret_from_end=max(0, int(caret_from_end)),
        )

    def replace_selection(
        self,
        replacement: TextReplacement,
        *,
        use_clipboard: bool = False,
    ) -> OperationResult:
        """Replace one captured selection after compare-before-write checks."""
        captured = self.capture_session(
            capability=TextCapability.REPLACE_SELECTION,
            include_selection=True,
        )
        if captured.session is None:
            return captured.result or self._generic_failure()
        session = captured.session
        if session.selection is None:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.NO_CAPABILITY,
                "The target did not provide a selection.",
                target=session.target,
                capability=TextCapability.REPLACE_SELECTION,
            )

        problem = self._validate_selection(
            session.selection,
            session.target,
            replacement.expected_source,
            capability=TextCapability.REPLACE_SELECTION,
        )
        if problem is not None:
            return problem
        problem = self._revalidate(
            session,
            TextCapability.REPLACE_SELECTION,
            expected_source=replacement.expected_source,
            selection_before=session.selection,
        )
        if problem is not None:
            return problem
        return self._deliver(
            session,
            replacement.replacement_text,
            capability=TextCapability.REPLACE_SELECTION,
            use_clipboard=use_clipboard,
            operation_message="Selection replaced.",
            affected_characters=len(replacement.replacement_text),
            expected_source=replacement.expected_source,
            selection_before=session.selection,
        )

    def replace_typed_text(
        self,
        text: str,
        *,
        backspace_count: int,
        trailing_text: str = "",
        use_clipboard: bool = False,
        caret_from_end: int = 0,
        html: str = "",
    ) -> OperationResult:
        """Replace a just-typed prefix in one target-bound operation; *html*
        (formatted) is pasted only where the target takes it (:func:`rich_payload`)."""
        captured = self.capture_session(capability=TextCapability.INSERT_TEXT)
        if captured.session is None:
            return captured.result or self._generic_failure()
        session = captured.session
        problem = self._revalidate(session, TextCapability.INSERT_TEXT)
        if problem is not None:
            return problem
        return self._deliver(
            session,
            text,
            capability=TextCapability.INSERT_TEXT,
            use_clipboard=use_clipboard,
            trailing_text=trailing_text,
            backspace_count=max(0, int(backspace_count)),
            caret_from_end=max(0, int(caret_from_end)),
            html=html,
        )

    def _capture_selection(
        self, target: TargetSnapshot, capability: TextCapability, *, check_expiry: bool = True
    ) -> SelectionSnapshot | OperationResult:
        if self._selection_capture is None:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.ADAPTER_UNAVAILABLE,
                "The target has no selection reader.",
                target=target,
                capability=capability,
            )
        try:
            selection = self._selection_capture(target)
        except Exception:  # noqa: BLE001
            return self._result(
                OperationStatus.FAILED,
                ExternalTextReason.ADAPTER_UNAVAILABLE,
                "The target selection could not be inspected.",
                target=target,
                capability=capability,
            )
        if selection is None:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.NO_CAPABILITY,
                "The target did not provide a readable selection.",
                target=target,
                capability=capability,
            )
        if not selection.belongs_to(target):
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.STALE_TARGET,
                "The selection belongs to a different focused target.",
                target=target,
                capability=capability,
            )
        if check_expiry and self._expired():
            return self._timeout_result(target, capability)
        return selection

    def _revalidate(
        self,
        session: TextSession,
        capability: TextCapability,
        *,
        expected_source: str | None = None,
        selection_before: SelectionSnapshot | None = None,
        check_expiry: bool = True,
    ) -> OperationResult | None:
        try:
            current_target = self._target_probe()
        except Exception:  # noqa: BLE001
            return self._result(
                OperationStatus.FAILED,
                ExternalTextReason.ADAPTER_UNAVAILABLE,
                "The focused target could not be revalidated.",
                target=session.target,
                capability=capability,
            )
        if not session.target.same_identity(current_target):
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.STALE_TARGET,
                "The focused target changed before the operation could be applied.",
                target=session.target,
                capability=capability,
            )
        problem = self._target_policy_result(current_target, capability)
        if problem is not None:
            return problem
        if selection_before is not None and expected_source is not None:
            current_selection = self._capture_selection(
                current_target, capability, check_expiry=check_expiry
            )
            if isinstance(current_selection, OperationResult):
                return current_selection
            problem = self._validate_selection(
                current_selection,
                current_target,
                expected_source,
                capability=capability,
                previous=selection_before,
            )
            if problem is not None:
                return problem
        if check_expiry and self._expired():
            return self._timeout_result(current_target, capability)
        return None

    def _deliver(
        self,
        session: TextSession,
        text: str,
        *,
        capability: TextCapability,
        use_clipboard: bool,
        operation_message: str = "Text inserted.",
        affected_characters: int | None = None,
        expected_source: str | None = None,
        selection_before: SelectionSnapshot | None = None,
        caret_from_end: int = 0,
        backspace_count: int = 0,
        trailing_text: str = "",
        html: str = "",
    ) -> OperationResult:
        payload = text + trailing_text
        rich = rich_payload(session.target, html, trailing_text)
        affected = len(payload) if affected_characters is None else affected_characters
        if backspace_count:
            try:
                payload.encode("utf-16-le")
            except UnicodeEncodeError:
                return self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.FAILED,
                    "The replacement text could not be encoded for Windows.",
                    target=session.target,
                    capability=capability,
                )
        typing = (session, payload, capability, operation_message, affected)
        caret_steps = caret_from_end + len(trailing_text) if caret_from_end else 0
        # An editor known to garble fast typing gets the clipboard (#5122).
        # Formatting cannot be typed, so a target that takes it is pasted.
        use_clipboard = use_clipboard or bool(rich) or prefers_clipboard(session.target)
        if not use_clipboard:
            # The time limit is decided here, before anything is erased (#4714
            # row 44). Once the abbreviation is gone the only safe ending is its
            # expansion, so the clock is never asked between erase and type.
            if self._expired():
                return self._timeout_result(session.target, capability)
            erased = self._send_backspaces(backspace_count)
            if not erased.complete:
                return self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.PARTIAL_INJECTION,
                    "Only part of the keyboard input was delivered.",
                    target=session.target,
                    capability=capability,
                )
            return self._type_payload(*typing, caret_steps)

        clipboard = self._clipboard or WindowsClipboardPort()
        clipboard_transaction = ClipboardTransaction(
            clipboard,
            clock=self._clock,
            timeout_s=self._timeout_s,
        )
        captured = clipboard_transaction.capture()
        problem = self._clipboard_problem(
            captured,
            target=session.target,
            capability=capability,
        )
        if problem is not None:
            return problem

        problem = self._revalidate(
            session,
            capability,
            expected_source=expected_source,
            selection_before=selection_before,
        )
        if problem is not None:
            return self._restore_or_return(clipboard_transaction, problem)

        # Commit the payload to the clipboard *before* erasing anything. If the
        # clipboard cannot be written (busy, changed under us, target moved),
        # the typed abbreviation is still on screen and the person's clipboard
        # is restored -- erasing first would lose their text for nothing.
        written = clipboard_transaction.write_text(payload, html=rich)
        problem = self._clipboard_problem(
            written,
            target=session.target,
            capability=capability,
        )
        if problem is not None:
            return self._restore_or_return(clipboard_transaction, problem)

        problem = self._revalidate(
            session,
            capability,
            expected_source=expected_source,
            selection_before=selection_before,
        )
        if problem is not None:
            return self._restore_or_return(clipboard_transaction, problem)

        if not clipboard_transaction.still_owns_payload():
            return self._clipboard_changed(session, capability)
        try:
            erased = self._send_backspaces(backspace_count)
        except Exception:  # noqa: BLE001
            erased = InjectionResult(1, 0)
        if not erased.complete:
            return self._restore_or_return(
                clipboard_transaction,
                self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.PARTIAL_INJECTION,
                    "Only part of the keyboard input was delivered.",
                    target=session.target,
                    capability=capability,
                    fallback="clipboard",
                ),
            )
        # From here the typed text is gone, so the clock is not asked again
        # (#4714 row 44): the paste completes, or the text is typed instead.
        problem = self._revalidate(
            session,
            capability,
            expected_source=expected_source,
            selection_before=selection_before,
            check_expiry=False,
        )
        if problem is not None:  # another control is in front: type nothing there
            return self._restore_or_return(clipboard_transaction, problem)

        if not clipboard_transaction.still_owns_payload():
            # Someone copied after the erase. Their clipboard is theirs, so it is
            # neither pasted nor restored over; the expansion is typed instead.
            return self._type_payload(*typing, caret_steps)
        consumed = self._paste_consumed or self._selection_taken(session, expected_source)
        settle_s = self._paste_settle_s
        if consumed is None:
            # A read-back confirms early, so it can afford the typing settle (#5122).
            consumed = self._arrival_probe(session.target, payload, caret_steps)
            settle_s = max(settle_s, self._type_settle_s) if consumed else settle_s
        try:
            injection = self._send_paste()
        except Exception:  # noqa: BLE001
            injection = InjectionResult(4, 0)
        if not injection.complete:
            return self._restore_or_return(
                clipboard_transaction,
                self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.PARTIAL_INJECTION,
                    "Only part of the paste keyboard input was delivered.",
                    target=session.target,
                    capability=capability,
                    fallback="clipboard",
                ),
            )
        caret_move = InjectionResult(0, 0)
        if caret_steps:
            try:
                caret_move = self._move_caret(caret_steps)
            except Exception:  # noqa: BLE001
                caret_move = InjectionResult(1, 0)
        # Ctrl+V is only a request: the target reads the clipboard when it gets to
        # the message. Restoring now would hand it the person's old clipboard, so
        # wait until the paste is seen to land (or a bounded settle time passes,
        # which is reported as unconfirmed rather than as success).
        waited = clipboard_transaction.wait_for_paste(
            consumed, self._cancelled, settle_s, self._sleep
        )
        restored = clipboard_transaction.restore()
        if restored.status not in {ClipboardStatus.RESTORED, ClipboardStatus.CHANGED}:
            restore_problem = self._clipboard_problem(
                restored, target=session.target, capability=capability
            )
            return restore_problem or self._generic_failure()
        if not caret_move.complete:
            return self._result(
                OperationStatus.FAILED,
                ExternalTextReason.PARTIAL_INJECTION,
                "Only part of the caret movement was delivered.",
                target=session.target,
                capability=capability,
                fallback="clipboard",
            )
        if waited is not PasteWait.CONSUMED:
            status, reason, message = PASTE_WAIT_PROBLEMS[waited]
            return self._result(
                status,
                reason,
                message,
                target=session.target,
                capability=capability,
                fallback="clipboard",
            )
        return self._result(
            OperationStatus.APPLIED,
            ExternalTextReason.APPLIED,
            operation_message,
            target=session.target,
            capability=capability,
            fallback="clipboard",
            affected_characters=affected,
        )

    def _type_payload(
        self,
        session: TextSession,
        payload: str,
        capability: TextCapability,
        operation_message: str,
        affected: int,
        caret_steps: int,
    ) -> OperationResult:
        """Type *payload* and move the caret: the end of every erase that landed."""
        verify = self._arrival_probe(session.target, payload, caret_steps) is not None
        injection = self._send_text(payload)
        if not injection.complete:
            return self._result(
                OperationStatus.FAILED,
                ExternalTextReason.PARTIAL_INJECTION,
                "Only part of the keyboard input was delivered.",
                target=session.target,
                capability=capability,
            )
        if caret_steps:
            caret_move = self._move_caret(caret_steps)
            if not caret_move.complete:
                return self._result(
                    OperationStatus.FAILED,
                    ExternalTextReason.PARTIAL_INJECTION,
                    "Only part of the caret movement was delivered.",
                    target=session.target,
                    capability=capability,
                )
        if verify and self._read_around is not None:
            arrival = wait_for_arrival(
                session.target,
                payload,
                caret_steps,
                self._read_around,
                clock=self._clock,
                sleep=self._sleep,
                settle_s=self._type_settle_s,
            )
            if arrival is Arrival.MISSING:
                return self._result(
                    OperationStatus.NEEDS_REVIEW,
                    ExternalTextReason.TYPED_UNCONFIRMED,
                    "The text may not have arrived as typed, so check it.",
                    target=session.target,
                    capability=capability,
                )
        return self._result(
            OperationStatus.APPLIED,
            ExternalTextReason.APPLIED,
            operation_message,
            target=session.target,
            capability=capability,
            affected_characters=affected,
        )

    def _arrival_probe(
        self, target: TargetSnapshot, payload: str, caret_steps: int
    ) -> Callable[[], bool] | None:
        """A check that *payload* is now around the caret, or None when it cannot tell.

        Asked before sending: text already there (the same words twice) or
        unreadable means a later read would prove nothing (#5122).
        """
        read = self._read_around
        if read is None or check_arrival(target, payload, caret_steps, read) is not Arrival.MISSING:
            return None
        return lambda: check_arrival(target, payload, caret_steps, read) is Arrival.ARRIVED

    def _selection_taken(
        self, session: TextSession, expected_source: str | None
    ) -> Callable[[], bool] | None:
        """Evidence a selection paste landed: the selection no longer holds the source.

        The bounded selection reader already checked it held *expected_source*
        before Ctrl+V; once the target takes the paste the selection collapses
        or moves. Insertion has no such before-and-after without reading the
        document, so it has no probe and its paste is reported unconfirmed.
        """
        capture = self._selection_capture
        if capture is None or not expected_source:
            return None
        target = session.target

        def taken() -> bool:
            current = capture(target)
            return (
                current is not None
                and current.belongs_to(target)
                and current.selected_text is not None
                and current.selected_text != expected_source
            )

        return taken

    def _validate_selection(
        self,
        selection: SelectionSnapshot,
        target: TargetSnapshot,
        expected_source: str,
        *,
        capability: TextCapability,
        previous: SelectionSnapshot | None = None,
    ) -> OperationResult | None:
        if not selection.belongs_to(target):
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.SELECTION_CHANGED,
                "The selection changed before the operation could be applied.",
                target=target,
                capability=capability,
            )
        if selection.selected_text is None:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.NO_CAPABILITY,
                "The target did not provide selected text.",
                target=target,
                capability=capability,
            )
        if selection.selected_text != expected_source:
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.SOURCE_CHANGED,
                "The selected source text changed before the operation could be applied.",
                target=target,
                capability=capability,
            )
        if previous is not None and self._selection_revision_changed(previous, selection):
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.SELECTION_CHANGED,
                "The selection changed before the operation could be applied.",
                target=target,
                capability=capability,
            )
        return None

    @staticmethod
    def _selection_revision_changed(
        previous: SelectionSnapshot, current: SelectionSnapshot
    ) -> bool:
        if (
            previous.selection_start != current.selection_start
            or previous.selection_end != current.selection_end
            or previous.caret_position != current.caret_position
        ):
            return True
        if previous.revision and current.revision and previous.revision != current.revision:
            return True
        if previous.full_text is not None and current.full_text is not None:
            return previous.full_text != current.full_text
        return False

    def _target_policy_result(
        self, target: TargetSnapshot, capability: TextCapability
    ) -> OperationResult | None:
        if not target.target_id:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.NO_TARGET,
                "No focused text target was found.",
                target=target,
                capability=capability,
            )
        if target.privilege_match is False or target.state == TargetState.ELEVATED:
            return self._result(
                OperationStatus.DENIED,
                ExternalTextReason.ELEVATED_TARGET,
                "The focused application requires matching privilege.",
                target=target,
                capability=capability,
            )
        if target.state == TargetState.DENIED:
            return self._result(
                OperationStatus.DENIED,
                ExternalTextReason.DENIED_TARGET,
                "This focused target is protected by policy.",
                target=target,
                capability=capability,
            )
        if target.state == TargetState.PROTECTED or target.protected:
            return self._result(
                OperationStatus.PROTECTED,
                ExternalTextReason.PROTECTED_TARGET,
                "This focused target cannot be edited by Inkwell.",
                target=target,
                capability=capability,
            )
        if target.state == TargetState.READ_ONLY:
            if target.supports(capability):
                return None
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.READ_ONLY,
                "The focused target is read-only.",
                target=target,
                capability=capability,
            )
        if target.state == TargetState.UNKNOWN:
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.UNKNOWN_TARGET,
                "The focused target could not prove the requested capability.",
                target=target,
                capability=capability,
            )
        if target.state != TargetState.SUPPORTED or not target.supports(capability):
            return self._result(
                OperationStatus.UNSUPPORTED,
                ExternalTextReason.NO_CAPABILITY,
                "The focused target does not support this text operation.",
                target=target,
                capability=capability,
            )
        return None

    def _clipboard_changed(
        self, session: TextSession, capability: TextCapability
    ) -> OperationResult:
        return self._result(
            OperationStatus.STALE,
            ExternalTextReason.CLIPBOARD_CHANGED,
            "The clipboard changed during the text operation.",
            target=session.target,
            capability=capability,
            fallback="clipboard",
        )

    def _clipboard_problem(
        self,
        outcome: ClipboardOutcome,
        *,
        target: TargetSnapshot,
        capability: TextCapability,
    ) -> OperationResult | None:
        message = CLIPBOARD_PROBLEMS.get(outcome.status)
        if message is None:
            return None
        status, reason, text = message
        return self._result(
            status,
            reason,
            text,
            target=target,
            capability=capability,
            fallback="clipboard",
        )

    def _restore_or_return(
        self,
        clipboard_transaction: ClipboardTransaction,
        problem: OperationResult,
    ) -> OperationResult:
        if not clipboard_transaction.has_written:
            return problem
        restored = clipboard_transaction.restore()
        if restored.status is ClipboardStatus.CHANGED:
            return self._result(
                OperationStatus.STALE,
                ExternalTextReason.CLIPBOARD_CHANGED,
                "The clipboard changed during the operation; newer contents were preserved.",
                target_id=problem.target_id,
                capability=problem.capability,
                fallback="clipboard",
            )
        if restored.status is not ClipboardStatus.RESTORED:
            return self._result(
                OperationStatus.FAILED,
                ExternalTextReason.FAILED,
                "The operation stopped and the clipboard could not be restored.",
                target_id=problem.target_id,
                capability=problem.capability,
                fallback="clipboard",
            )
        return problem

    def _result(
        self,
        status: OperationStatus,
        reason: ExternalTextReason,
        message: str,
        *,
        target: TargetSnapshot | None = None,
        target_id: str | None = None,
        capability: TextCapability | None = None,
        fallback: str | None = None,
        affected_characters: int = 0,
    ) -> OperationResult:
        return OperationResult(
            status=status,
            reason=reason,
            message=message,
            target_id=target_id if target_id is not None else (target.target_id if target else ""),
            capability=capability,
            fallback=fallback,
            affected_characters=affected_characters,
        )

    def _timeout_result(
        self,
        target: TargetSnapshot,
        capability: TextCapability,
        affected_characters: int = 0,
        *,
        fallback: str | None = None,
    ) -> OperationResult:
        return self._result(
            OperationStatus.TIMEOUT,
            ExternalTextReason.TIMEOUT,
            "The text operation exceeded its time limit.",
            target=target,
            capability=capability,
            fallback=fallback,
            affected_characters=affected_characters,
        )

    def _expired(self) -> bool:
        return self._clock() - self._started_at > self._timeout_s

    def _generic_failure(self) -> OperationResult:
        return self._result(
            OperationStatus.FAILED,
            ExternalTextReason.FAILED,
            "The text operation failed.",
        )
