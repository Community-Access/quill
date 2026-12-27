"""Local, owner-thread task host foundation (#5206).

Own a real ConversationModel and a TaskManager operation independently of a
view. There is deliberately no socket, launch-from-message API, timer, engine
factory or saved-session writer here. Only the trusted in-process app owner
can register/start the existing runner adapter. Its normal approval broker
remains responsible for every file, tool and provider permission.

A read-only client is a scoped in-process capability, not an IPC security
boundary against arbitrary code already executing in this process. Any later
loopback transport needs its own authenticated protocol and threat review.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from queue import Empty, SimpleQueue
from typing import Any

from quill.core.ai.agent_lifecycle import TaskGroup, TaskLifecycle
from quill.core.ai.agent_prepared_work import PreparedCallbacks, deliver_prepared, run_prepared
from quill.core.ai.agent_task_words import transcript_line
from quill.core.ai.conversation_model import (
    ConversationModel,
    ModelEvent,
    RecordKind,
    RecordState,
    Session,
    SessionState,
    Turn,
)
from quill.stability.task_manager import CancellationToken, CancelledError, QuillTask, TaskManager


@dataclass(frozen=True, slots=True)
class TaskSnapshot:
    session: Session
    turns: tuple[Turn, ...]
    group: TaskGroup
    running: bool


@dataclass(frozen=True, slots=True)
class WorkerRecord:
    kind: RecordKind
    text: str
    speaker: str = ""
    classic_text: str | None = None
    visible: bool = True

    def __post_init__(self) -> None:
        # A display record cannot authorize tools or stand in for a broker ask.
        if self.kind not in (RecordKind.STEP, RecordKind.NOTE, RecordKind.ANSWER, RecordKind.ERROR):
            raise ValueError("Use the actual approval broker for requests and reviews.")
        if not self.visible and self.classic_text is not None:
            raise ValueError("A hidden event cannot have Classic display text.")

    def append_to(self, model: ConversationModel) -> None:
        """Preserve actual display metadata, never a worker's authority."""
        speaker = self.speaker or ("AI" if self.kind is RecordKind.ANSWER else "")
        classic = self.classic_text
        if self.visible and classic is None:
            classic = transcript_line(speaker, self.text) if speaker else self.text
        model.append(self.kind, self.text, speaker=speaker, classic_text=classic)


@dataclass(frozen=True, slots=True)
class WorkerOutcome:
    status: str
    error: bool = False

    def __post_init__(self) -> None:
        if self.status not in (
            "completed",
            "done",
            "declined",
            "paused",
            "cancelled",
            "incomplete",
            "error",
        ):
            raise ValueError("Unrecognized task result.")


@dataclass(frozen=True, slots=True)
class _Delivery:
    session_id: str
    turn: int
    record: WorkerRecord | None = None


Worker = Callable[[CancellationToken, Callable[[WorkerRecord], None]], WorkerOutcome]


@dataclass(slots=True)
class _OwnedTask:
    model: ConversationModel
    close_idle: Callable[[], None]
    request_stop: Callable[[], None] | None = None
    discard_hold: Callable[[], bool] | None = None
    operation: QuillTask | None = None
    generation: int = 0
    starting: bool = False
    stop_requested: bool = False
    prepared: PreparedCallbacks | None = None
    released: bool = False


@dataclass(eq=False, frozen=True, slots=True)
class TaskView:
    """Read-only scoped capability; not an engine identity or persistent token."""

    _host: AgentHost = field(repr=False)
    session_id: str

    def snapshot(self) -> TaskSnapshot:
        return self._host.snapshot(self)

    def subscribe(self, notify: Callable[[ModelEvent], None]) -> Callable[[], None]:
        return self._host.subscribe(self, notify)

    def close(self) -> None:
        self._host.detach(self)


class AgentHost:
    """The application owns this object; individual views own only TaskViews.

    All model access, including delivery of worker records, happens on the
    owner thread. A UI adapter explicitly pumps drain() on that thread. A
    task finishing while no view is attached still retains its model and
    settles its worker result when drained. No background action is started
    by pinning, snoozing, attaching, detaching or reading a snapshot.
    """

    def __init__(
        self, *, max_workers: int = 4, notify_ready: Callable[[], None] | None = None
    ) -> None:
        self._owner = threading.get_ident()
        self._tasks: dict[str, _OwnedTask] = {}
        self._views: dict[TaskView, list[Callable[[], None]]] = {}
        self._queue: SimpleQueue[_Delivery] = SimpleQueue()
        self._manager = TaskManager(max_workers)
        self._notify_ready = notify_ready
        self._lifecycle = TaskLifecycle()
        self._closed = False

    def _check(self) -> None:
        if threading.get_ident() != self._owner:
            raise RuntimeError("The Agent Host belongs to its application thread.")
        if self._closed:
            raise RuntimeError("The Agent Host is closed.")

    def _enqueue(self, delivery: _Delivery) -> None:
        self._queue.put(delivery)
        if self._notify_ready is not None:
            self._notify_ready()

    def has_pending_delivery(self) -> bool:
        self._check()
        return not self._queue.empty()

    def register(
        self,
        model: ConversationModel,
        *,
        close_idle: Callable[[], None],
        request_stop: Callable[[], None] | None = None,
        discard_hold: Callable[[], bool] | None = None,
    ) -> str:
        """Retain owner callbacks, not window methods; Stop can release the actual broker.

        Real runners provide their existing cancellation/bridge release here.
        It is never called by view detach, pin, snooze or Settle. An adapter
        with a real held instruction can provide its explicit discard callback.
        """
        self._check()
        key = model.session.id
        if model.session.state in (SessionState.WORKING, SessionState.NEEDS_YOU):
            raise ValueError("Register an idle model before launching its worker.")
        self._lifecycle.register(model.session)
        self._tasks[key] = _OwnedTask(model, close_idle, request_stop, discard_hold)
        return key

    def owns_registered_model(self, session_id: str, model: ConversationModel) -> bool:
        """Read-only identity check for returning to an existing native window."""
        self._check()
        task = self._tasks.get(session_id)
        return bool(
            task is not None
            and not task.released
            and task.model is model
            and model.session.id == session_id
        )

    def can_revisit_idle(self, session_id: str, model: ConversationModel) -> bool:
        """Exact registered, settled native task; this never launches or activates it."""
        self._check()
        task = self._tasks.get(session_id)
        return bool(
            task is not None
            and not task.released
            and task.model is model
            and model.session.id == session_id
            and not task.starting
            and task.operation is None
            and model.session.state in (SessionState.IDLE, SessionState.DONE, SessionState.STOPPED)
            and not any(record.state is RecordState.PENDING for record in model.records)
        )

    def attach(self, session_id: str) -> TaskView:
        self._check()
        if self._tasks[session_id].released:
            raise PermissionError("This task controller was released.")
        view = TaskView(self, session_id)
        self._views[view] = []
        return view

    def _for_view(self, view: TaskView) -> _OwnedTask:
        self._check()
        if view not in self._views:
            raise PermissionError("This task view is not attached.")
        return self._tasks[view.session_id]

    def snapshot(self, view: TaskView) -> TaskSnapshot:
        task = self._for_view(view)
        return TaskSnapshot(
            task.model.session,
            task.model.turns,
            self._lifecycle.group(task.model.session),
            task.starting or task.operation is not None,
        )

    def subscribe(self, view: TaskView, notify: Callable[[ModelEvent], None]) -> Callable[[], None]:
        task = self._for_view(view)
        detach = task.model.subscribe(notify)
        self._views[view].append(detach)

        def unsubscribe() -> None:
            self._check()
            detach()
            subscriptions = self._views.get(view, [])
            if detach in subscriptions:
                subscriptions.remove(detach)

        return unsubscribe

    def detach(self, view: TaskView) -> None:
        self._for_view(view)
        for detach in self._views.pop(view):
            detach()

    def start(
        self,
        session_id: str,
        instruction: str,
        worker: Worker,
        *,
        owner_confirmed: bool,
        safe_to_cancel: bool = True,
    ) -> None:
        """Explicit owner's instruction only; the adapter must use normal permissions."""
        self._check()
        task = self._tasks[session_id]
        if not owner_confirmed:
            raise PermissionError("Starting a task requires the person's instruction.")
        if (
            not instruction.strip()
            or task.released
            or task.starting
            or task.operation is not None
            or task.model.session.state
            in (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT)
        ):
            raise ValueError("Finish or resolve the existing task before starting another.")
        task.starting = True
        task.stop_requested = False
        task.generation += 1
        generation = task.generation

        def publish(record: WorkerRecord) -> None:
            if not isinstance(record, WorkerRecord):
                raise TypeError("Invalid worker record.")
            self._enqueue(_Delivery(session_id, generation, record))

        def run(*, cancellation_token: CancellationToken, **_kwargs: Any) -> WorkerOutcome:
            try:
                outcome = worker(cancellation_token, publish)
                if not isinstance(outcome, WorkerOutcome):
                    raise TypeError("Invalid worker outcome.")
                return outcome
            except CancelledError:
                raise
            except BaseException:  # the worker must not throw into the UI/log raw provider data
                publish(WorkerRecord(RecordKind.ERROR, "The task failed."))
                return WorkerOutcome("error", error=True)

        try:
            self._lifecycle.activate(session_id)
            task.model.start_turn(instruction, classic_text=transcript_line("You", instruction))
            task.model.set_state(SessionState.WORKING)
            task.operation = self._manager.submit(
                "quill-agent-host-task", run, safe_to_cancel=safe_to_cancel
            )
        except Exception:
            task.model.finish("error", error=True)
            raise
        finally:
            task.starting = False
        task.operation.future.add_done_callback(
            lambda _future: self._enqueue(_Delivery(session_id, generation))
        )

    def submit_prepared(
        self,
        session_id: str,
        name: str,
        work: Callable[[], Any],
        *,
        callbacks: PreparedCallbacks,
        owner_confirmed: bool,
    ) -> None:
        """Schedule an already prepared, broker-bound native runner once.

        The existing controller created the single turn and keeps all result,
        permission and model-event semantics. Host only owns the actual operation
        and delivers its real completion; it does not create a second turn.
        """
        self._check()
        task = self._tasks[session_id]
        if not owner_confirmed:
            raise PermissionError("Starting a task requires the person's instruction.")
        if (
            task.released
            or task.starting
            or task.operation is not None
            or task.model.session.state is not SessionState.WORKING
        ):
            raise ValueError("Choose a prepared, not already running, native turn.")
        task.starting = True
        task.stop_requested = False
        task.generation += 1
        generation = task.generation
        task.prepared = callbacks
        try:
            self._lifecycle.activate(session_id)
            task.operation = self._manager.submit(
                name,
                lambda *, cancellation_token, **_kwargs: run_prepared(work, cancellation_token),
            )
        except Exception:
            task.prepared = None
            raise
        finally:
            task.starting = False
        task.operation.future.add_done_callback(
            lambda _future: self._enqueue(_Delivery(session_id, generation))
        )

    def release(self, session_id: str) -> None:
        """Explicit controller destruction: no stale UI delivery or retained callbacks."""
        self._check()
        task = self._tasks.get(session_id)
        if task is None:
            return
        for view in tuple(self._views):
            if view.session_id == session_id:
                self.detach(view)
        task.released = True
        task.prepared = None
        task.request_stop = None
        task.discard_hold = None
        task.close_idle = lambda: None
        if task.operation is not None:
            self._manager.cancel(task.operation.operation_id)
        else:
            self._tasks.pop(session_id)
            self._lifecycle.remove(session_id)

    def shutdown_application(self) -> None:
        """Forced application teardown; stop pending jobs, don't block the UI thread."""
        self._check()
        for session_id in tuple(self._tasks):
            try:
                self.stop(session_id, owner_confirmed=True)
            except Exception:  # noqa: BLE001 - teardown must release every other task
                pass
            self.release(session_id)
        self._manager.shutdown(wait=False, cancel_pending=True)
        self._closed = True

    def stop(self, session_id: str, *, owner_confirmed: bool) -> bool:
        self._check()
        if not owner_confirmed:
            raise PermissionError("Stopping a task requires the person's instruction.")
        task = self._tasks[session_id]
        operation = task.operation
        if operation is None:
            if (
                task.model.session.state is SessionState.AT_LIMIT
                and task.discard_hold is not None
                and task.discard_hold()
            ):
                task.model.finish("cancelled")
                return True
            return False
        if task.stop_requested or not self._manager.cancel(operation.operation_id):
            return False
        task.stop_requested = True
        if task.request_stop is not None:
            task.request_stop()
        return True

    def drain(self, *, max_deliveries: int = 128) -> int:
        """Deliver a bounded owner-thread slice; no view is required or activated."""
        self._check()
        if type(max_deliveries) is not int or max_deliveries <= 0:
            raise ValueError("Choose a positive owner-pump delivery limit.")
        count = 0
        for _ in range(max_deliveries):
            try:
                delivery = self._queue.get_nowait()
            except Empty:
                return count
            task = self._tasks.get(delivery.session_id)
            if task is None or task.operation is None or task.generation != delivery.turn:
                continue  # stale worker cannot mutate a later turn
            count += 1
            if delivery.record is not None:
                record = delivery.record
                if not task.released:
                    record.append_to(task.model)
                continue
            operation = task.operation
            task.operation = None
            if task.released:
                self._tasks.pop(delivery.session_id)
                self._lifecycle.remove(delivery.session_id)
                continue
            callbacks, task.prepared = task.prepared, None
            if callbacks is not None:
                deliver_prepared(operation, callbacks)
                continue
            if operation.future.cancelled():
                task.model.finish("cancelled")
                continue
            try:
                outcome = operation.future.result()
                if not isinstance(outcome, WorkerOutcome):
                    raise TypeError("Invalid worker outcome.")
            except BaseException as error:  # a worker exception never escapes onto the UI thread
                # Don't expose raw exception details, which can contain credentials.
                if isinstance(error, CancelledError):
                    task.model.finish("cancelled")
                else:
                    task.model.append(
                        RecordKind.ERROR, "The task failed.", classic_text="The task failed."
                    )
                    task.model.finish("error", error=True)
            else:
                task.model.finish(outcome.status, error=outcome.error)
        return count

    def settle(self, session_id: str) -> None:
        self._check()
        task = self._tasks[session_id]
        self._lifecycle.settle(
            task.model.session,
            running=task.starting or task.operation is not None,
            close_idle=task.close_idle,
        )

    def snooze(self, session_id: str, until: datetime, *, now: datetime) -> None:
        self._check()
        task = self._tasks[session_id]
        self._lifecycle.snooze(
            task.model.session, until, now=now, running=task.starting or task.operation is not None
        )

    def due(self, now: datetime) -> tuple[str, ...]:
        self._check()
        return self._lifecycle.due(now)

    def toggle_pin(self, session_id: str) -> str:
        self._check()
        return self._lifecycle.toggle_pin(self._tasks[session_id].model.session)

    def move_pin(self, session_id: str, position: int) -> str:
        self._check()
        return self._lifecycle.move_pin(
            self._tasks[session_id].model.session,
            position,
            visible=(item.model.session for item in self._tasks.values()),
        )

    def undo_arrange(self) -> bool:
        self._check()
        return self._lifecycle.undo_arrange()

    def ordered_group(self, group: TaskGroup) -> tuple[str, ...]:
        self._check()
        return self._lifecycle.ordered_group(
            (task.model.session for task in self._tasks.values()), group
        )

    def close(self) -> None:
        """App shutdown requires active work to be explicitly stopped/drained first."""
        self._check()
        if any(task.starting or task.operation is not None for task in self._tasks.values()):
            raise RuntimeError("Finish or stop active tasks before closing the Agent Host.")
        for view in tuple(self._views):
            self.detach(view)
        self._manager.shutdown()
        self._closed = True
