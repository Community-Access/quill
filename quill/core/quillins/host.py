"""Parent-process host controller for Layer 2 Quillins.

This is the trusted side of the out-of-process bridge. It spawns the sandboxed
worker (:mod:`quill.core.quillins.host_worker`), runs the extension's
``register``/handlers by message, and — crucially — **enforces capabilities and
consent** on every request the worker makes back into the editor, filesystem, or
network. The worker can ask; only the host can act.

The controller is wx-free. The concrete editor/ui operations are supplied by the
UI layer through the :class:`HostServices` protocol, so all ``wx`` effects are
marshalled onto the UI thread by the caller, never here.

SEC-8: a host is only ever constructed for an explicitly enabled Quillin, which
the loader refuses to surface unless ``core.third_party_plugins`` is on (locked
off for 1.0).
"""

from __future__ import annotations

import queue
import subprocess
import sys
import threading
import time
import urllib.parse
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from quill.core import quillin_settings
from quill.core.quillins import protocol
from quill.core.quillins.fetch_guard import blocked_fetch_reason as _blocked_fetch_reason
from quill.core.quillins.model import (
    API_VERSION,
    CAP_CLIPBOARD_READ,
    CAP_CLIPBOARD_WRITE,
    CAP_EDITOR_READ,
    CAP_EDITOR_WRITE,
    CAP_FS_READ,
    CAP_FS_WRITE,
    CAP_NET,
    CAP_SETTINGS_OWN_READ,
    CAP_SETTINGS_OWN_WRITE,
    CAP_STORAGE,
    CAP_UI_ANNOUNCE,
    CAP_UI_CHOICES,
    CAP_UI_PROMPT,
    CAP_UI_STATUS,
    CONSENT_GATED_CAPABILITIES,
    ApiVersionError,
    CapabilityError,
    ConsentDeniedError,
    ExtensionManifest,
    QuillinError,
)

#: Wall-clock budget for the worker to greet and to run ``register(api)``.
LOAD_TIMEOUT_SECONDS = 10.0

#: Wall-clock budget for one handler invocation. Time the host spends servicing
#: the worker's own API calls (a prompt, a consent dialog the user is reading)
#: is not counted -- only time spent waiting on the worker (#2658).
INVOKE_TIMEOUT_SECONDS = 30.0

#: Win32 ``CREATE_NO_WINDOW`` (spelled out: the constant exists only on Windows).
_CREATE_NO_WINDOW = 0x08000000


def _worker_creationflags() -> int:
    """``CREATE_NO_WINDOW`` on Windows, 0 elsewhere (#3270)."""
    return _CREATE_NO_WINDOW if sys.platform == "win32" else 0


# Maps each worker-callable API method to the capability it requires.
_METHOD_CAPABILITY: dict[str, str] = {
    "get_text": CAP_EDITOR_READ,
    "get_selection": CAP_EDITOR_READ,
    "get_cursor": CAP_EDITOR_READ,
    "get_cursor_offset": CAP_EDITOR_READ,
    "get_selection_range": CAP_EDITOR_READ,
    "insert_text": CAP_EDITOR_WRITE,
    "replace_selection": CAP_EDITOR_WRITE,
    "set_text": CAP_EDITOR_WRITE,
    "open_buffer": CAP_EDITOR_WRITE,
    "set_cursor": CAP_EDITOR_WRITE,
    "replace_range": CAP_EDITOR_WRITE,
    "announce": CAP_UI_ANNOUNCE,
    "prompt": CAP_UI_PROMPT,
    "set_status": CAP_UI_STATUS,
    "show_choices": CAP_UI_CHOICES,
    "read_file": CAP_FS_READ,
    "write_file": CAP_FS_WRITE,
    "fetch": CAP_NET,
    "get_clipboard": CAP_CLIPBOARD_READ,
    "set_clipboard": CAP_CLIPBOARD_WRITE,
    "get_storage": CAP_STORAGE,
    "set_storage": CAP_STORAGE,
    "delete_storage": CAP_STORAGE,
    "get_setting": CAP_SETTINGS_OWN_READ,
    "set_setting": CAP_SETTINGS_OWN_WRITE,
}


class HostServices(Protocol):
    """The editor/ui/fs/net operations a Quillin may drive through the host.

    The UI layer supplies a concrete implementation that routes editor writes
    through core commands + undo history and marshals ``wx`` work onto the UI
    thread. Every method must return JSON-serialisable values.
    """

    def get_text(self) -> str: ...
    def get_selection(self) -> str: ...
    def get_cursor(self) -> dict[str, int]: ...
    def get_cursor_offset(self) -> int: ...
    def get_selection_range(self) -> dict[str, int]: ...
    def insert_text(self, text: str) -> None: ...
    def replace_selection(self, text: str) -> None: ...
    def set_text(self, text: str) -> None: ...
    def open_buffer(self, text: str, title: str) -> None: ...
    def set_cursor(self, offset: int) -> None: ...
    def replace_range(self, start: int, end: int, text: str) -> None: ...
    def announce(self, message: str, severity: str = "info") -> None: ...
    def prompt(self, title: str, label: str, default: str) -> str | None: ...
    def set_status(self, message: str) -> None: ...
    def show_choices(self, title: str, items: list[str]) -> str | None: ...
    def is_verbosity_speech_enabled(self) -> bool: ...
    def read_file(self, path: str) -> str: ...
    def write_file(self, path: str, text: str) -> None: ...
    def fetch(self, url: str, method: str, body: str | None) -> dict[str, Any]: ...
    def get_clipboard(self) -> str: ...
    def set_clipboard(self, text: str) -> None: ...


ConsentCallback = Callable[[str, str], bool]

#: Hard cap on a single Quillin fetch response body, mirrored by the UI adapter
#: which enforces it while reading the socket. Keeps a hostile endpoint from
#: streaming an unbounded body into memory even after consent is granted.
FETCH_MAX_BYTES = 10 * 1024 * 1024  # 10 MiB


def _always_deny(capability: str, detail: str) -> bool:
    return False


class ApiDispatcher:
    """Capability- and consent-gated dispatch of worker API calls.

    Separated from the transport so it can be unit-tested without spawning a
    subprocess: feed it an ``api_call`` message and inspect the ``api_result``.
    """

    def __init__(
        self,
        manifest: ExtensionManifest,
        services: HostServices,
        *,
        consent: ConsentCallback = _always_deny,
        granted_capabilities: tuple[str, ...] | None = None,
        storage: dict[str, str] | None = None,
        result_key: str | None = None,
        extension_dir: Path | None = None,
    ) -> None:
        self._services = services
        self._consent = consent
        granted = granted_capabilities
        if granted is None:
            granted = manifest.capabilities
        self._granted: frozenset[str] = frozenset(granted)
        self._storage: dict[str, str] = storage if storage is not None else {}
        # Fetch and search workers for the same extension can finish together.
        # Keep their return values out of the extension's shared storage.
        self._result_key = result_key
        self._reply: dict[str, str] = {}
        self._net_allowed_hosts: tuple[str, ...] = manifest.net_allowed_hosts
        # Containment root for fs.read/fs.write. When set (always, in production,
        # via ExtensionHost), every filesystem path is resolved and must stay
        # inside this directory. Left None only by unit tests that drive the
        # dispatcher directly, which preserves their pass-through expectations.
        self._extension_dir: Path | None = extension_dir
        self._quillin_id = manifest.id
        # Settings of a manifest whose id the settings store refuses (tests,
        # odd third-party ids) stay in memory rather than failing the call.
        self._settings_fallback: dict[str, str] = {}

    def provider_result(self) -> str:
        return self._reply.get(self._result_key, "") if self._result_key else ""

    def handle(self, message: dict[str, Any]) -> dict[str, Any]:
        call_id = int(message.get("id", 0))
        method = str(message.get("method", ""))
        args = message.get("args", [])
        if not isinstance(args, list):
            return protocol.api_error(call_id, "QuillinError", "args must be a list")

        capability = _METHOD_CAPABILITY.get(method)
        if capability is None:
            return protocol.api_error(call_id, "QuillinError", f"unknown method: {method}")
        if capability not in self._granted:
            return protocol.api_error(
                call_id, "CapabilityError", f"capability not granted: {capability}"
            )
        if capability in CONSENT_GATED_CAPABILITIES:
            detail = f"{method}({', '.join(str(arg) for arg in args[:1])})"
            if not self._consent(capability, detail):
                return protocol.api_error(
                    call_id, "ConsentDeniedError", f"consent denied for {capability}"
                )

        try:
            value = self._invoke_service(method, args)
        except QuillinError as error:
            return protocol.api_error(call_id, type(error).__name__, str(error))
        except Exception as error:  # never let a service fault crash the host loop
            return protocol.api_error(call_id, "QuillinError", str(error))
        return protocol.api_ok(call_id, value)

    def _is_host_allowed(self, url: str) -> bool:
        """Return True if ``url``'s hostname matches ``net_allowed_hosts``.

        An empty allowlist means all hosts are permitted (backwards-compatible
        default). Wildcard patterns ``*.example.com`` match any subdomain.
        """

        if not self._net_allowed_hosts:
            return True
        try:
            host = urllib.parse.urlparse(url).hostname or ""
        except Exception:
            return False
        for pattern in self._net_allowed_hosts:
            if pattern.startswith("*."):
                # "*.example.com" matches "sub.example.com" but NOT "example.com"
                suffix = "." + pattern[2:]
                if host.endswith(suffix):
                    return True
            elif pattern == host:
                return True
        return False

    def _contain_fs_path(self, raw_path: str) -> str:
        """Resolve ``raw_path`` and confine it to the extension directory.

        Relative paths resolve against the extension dir; an absolute path must
        land inside it. Any ``..`` traversal (or absolute path) that escapes the
        sandbox is rejected with a :class:`QuillinError`. Returns the resolved
        absolute path so the executor opens exactly the vetted target. When no
        extension dir is configured the original string is returned unchanged
        (unit-test dispatch), so production — which always sets it — is contained
        while the pure-logic tests keep their existing behaviour.

        User-chosen files outside the sandbox (e.g. via a future host file
        picker) are not yet re-admitted here; third-party Quillins stay locked
        off for 1.0 (SEC-8), so the strict extension-dir floor is the safe
        pre-unlock default and bundled Quillins (none of which read/write
        outside their own folder) are unaffected.
        """

        root = self._extension_dir
        if root is None:
            return raw_path
        root_resolved = root.resolve()
        candidate = Path(raw_path)
        target = (candidate if candidate.is_absolute() else root_resolved / candidate).resolve()
        if target != root_resolved and root_resolved not in target.parents:
            raise QuillinError(
                f"filesystem access blocked: path escapes the extension directory ({raw_path!r})"
            )
        return str(target)

    def _invoke_service(self, method: str, args: list[Any]) -> Any:
        services = self._services
        if method == "get_text":
            return services.get_text()
        if method == "get_selection":
            return services.get_selection()
        if method == "get_cursor":
            return services.get_cursor()
        if method == "insert_text":
            services.insert_text(str(args[0]))
            return None
        if method == "replace_selection":
            services.replace_selection(str(args[0]))
            return None
        if method == "set_text":
            services.set_text(str(args[0]))
            return None
        if method == "open_buffer":
            title = str(args[1]) if len(args) > 1 else ""
            services.open_buffer(str(args[0]), title)
            return None
        if method == "announce":
            if not services.is_verbosity_speech_enabled():
                return None
            # #1306: an optional severity so an extension can signal a
            # problem properly instead of every message reading as "Saved".
            # Defaults to info, so no existing Quillin changes behaviour.
            severity = str(args[1]) if len(args) > 1 else "info"
            try:
                services.announce(str(args[0]), severity)
            except TypeError:
                # A host that predates the severity argument.
                services.announce(str(args[0]))
            return None
        if method == "prompt":
            label = str(args[1]) if len(args) > 1 else ""
            default = str(args[2]) if len(args) > 2 else ""
            return services.prompt(str(args[0]), label, default)
        if method == "read_file":
            return services.read_file(self._contain_fs_path(str(args[0])))
        if method == "write_file":
            services.write_file(self._contain_fs_path(str(args[0])), str(args[1]))
            return None
        if method == "fetch":
            url = str(args[0])
            if not self._is_host_allowed(url):
                raise QuillinError(f"fetch blocked: host not in net_allowed_hosts ({url!r})")
            blocked = _blocked_fetch_reason(url)
            if blocked is not None:
                raise QuillinError(f"fetch blocked: {blocked}")
            http_method = str(args[1]) if len(args) > 1 else "GET"
            body = args[2] if len(args) > 2 else None
            return services.fetch(url, http_method, None if body is None else str(body))
        if method == "get_clipboard":
            return services.get_clipboard()
        if method == "set_clipboard":
            services.set_clipboard(str(args[0]))
            return None
        if method == "get_cursor_offset":
            return services.get_cursor_offset()
        if method == "get_selection_range":
            return services.get_selection_range()
        if method == "set_cursor":
            services.set_cursor(int(args[0]))
            return None
        if method == "replace_range":
            services.replace_range(int(args[0]), int(args[1]), str(args[2]))
            return None
        if method == "set_status":
            services.set_status(str(args[0]))
            return None
        if method == "show_choices":
            title = str(args[0]) if args else ""
            items = [str(i) for i in args[1]] if len(args) > 1 and isinstance(args[1], list) else []
            return services.show_choices(title, items)
        if method in {"get_storage", "set_storage", "delete_storage"}:
            key = str(args[0])
            store = self._reply if key == self._result_key else self._storage
            if method == "get_storage":
                return store.get(key)
            if method == "set_storage":
                store[key] = str(args[1])
            else:
                store.pop(key, None)
            return None
        if method == "get_setting":
            # The Preferences dialog writes this store; storage is a separate
            # namespace (#2661).
            try:
                return quillin_settings.get_setting(self._quillin_id, str(args[0]))
            except ValueError:
                return self._settings_fallback.get(str(args[0]))
        if method == "set_setting":
            try:
                quillin_settings.set_setting(self._quillin_id, str(args[0]), str(args[1]))
            except ValueError:
                self._settings_fallback[str(args[0])] = str(args[1])
            return None
        raise QuillinError(f"unhandled method: {method}")


def _raise_for_error(error_kind: str, message: str) -> None:
    if error_kind == "CapabilityError":
        raise CapabilityError.from_message(message)
    if error_kind == "ConsentDeniedError":
        raise ConsentDeniedError(message)
    if error_kind == "ApiVersionError":
        raise ApiVersionError(message)
    raise QuillinError(message)


class ExtensionHost:
    """Drive a single Quillin's out-of-process worker.

    Lifecycle: :meth:`start` spawns the worker and verifies the API version,
    :meth:`load` runs ``register(api)`` and returns the registered command ids,
    :meth:`invoke` runs a handler, and :meth:`close` shuts the worker down. The
    message loop is synchronous and deterministic: an ``invoke`` pumps the
    worker's API calls through the gated :class:`ApiDispatcher` until a result.
    """

    def __init__(
        self,
        manifest: ExtensionManifest,
        directory: Path,
        services: HostServices,
        *,
        consent: ConsentCallback = _always_deny,
        granted_capabilities: tuple[str, ...] | None = None,
        python_executable: str | None = None,
        storage: dict[str, str] | None = None,
        result_key: str | None = None,
        load_timeout: float = LOAD_TIMEOUT_SECONDS,
        invoke_timeout: float = INVOKE_TIMEOUT_SECONDS,
    ) -> None:
        self._load_timeout = load_timeout
        self._invoke_timeout = invoke_timeout
        self._budget: float | None = None
        self._lines: queue.Queue[str | None] = queue.Queue()
        self._manifest = manifest
        self._directory = directory
        self._dispatcher = ApiDispatcher(
            manifest,
            services,
            consent=consent,
            granted_capabilities=granted_capabilities,
            storage=storage,
            result_key=result_key,
            extension_dir=directory,
        )
        self._python = python_executable or sys.executable
        self._process: subprocess.Popen[str] | None = None
        self._call_id = 0
        self._logs: list[str] = []

    @property
    def logs(self) -> list[str]:
        return list(self._logs)

    def start(self) -> None:
        if self._manifest.main is None:
            raise QuillinError("manifest has no 'main' module; not a Layer 2 extension")
        from quill.core.ai.harness_credentials import scrubbed_child_env

        self._process = subprocess.Popen(
            [self._python, "-m", "quill.core.quillins.host_worker", str(self._directory)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            bufsize=1,
            # Extensions talk to AI through the capability-gated API bridge,
            # never by inheriting the process's exported cloud API keys.
            env=scrubbed_child_env(),
            # The frozen GUI has no console, so a console-subsystem python
            # would flash a window for every Quillin run (#3270).
            creationflags=_worker_creationflags(),
        )
        threading.Thread(  # GATE-40-OK: drains one worker's stdout so reads can time out
            target=self._drain_stdout, args=(self._process, self._lines), daemon=True
        ).start()
        hello = self._read_message(self._load_timeout)
        if hello.get("type") != protocol.MSG_HELLO:
            raise QuillinError("worker did not greet with a hello message")
        worker_version = int(hello.get("api_version", 0))
        if worker_version != API_VERSION:
            raise ApiVersionError(
                f"worker targets API v{worker_version}, host speaks v{API_VERSION}"
            )

    def load(self) -> tuple[str, ...]:
        assert self._manifest.main is not None
        self._send(protocol.load(self._manifest.main, list(self._manifest.capabilities)))
        self._budget = self._load_timeout
        message = self._pump_until_result()
        commands = message.get("commands", [])
        if isinstance(commands, list):
            return tuple(str(item) for item in commands)
        return ()

    def invoke(self, command_id: str, context: dict[str, Any]) -> Any:
        handler = self._handler_for(command_id)
        self._call_id += 1
        self._send(protocol.invoke(self._call_id, handler, context))
        self._budget = self._invoke_timeout
        message = self._pump_until_result()
        return message.get("value")

    def provider_result(self) -> str:
        """Return only the result of this provider call, if it produced one."""
        return self._dispatcher.provider_result()

    def invoke_event(self, handler_name: str, context: dict[str, Any]) -> Any:
        """Invoke a registered handler by name (event/timer dispatch).

        Works like :meth:`invoke` but takes the handler function name directly
        rather than resolving it from a command id, because document-event and
        timer handlers are not registered as commands.
        """

        if not isinstance(handler_name, str) or not handler_name:
            raise QuillinError("invoke_event requires a non-empty handler name")
        self._call_id += 1
        self._send(protocol.invoke(self._call_id, handler_name, context))
        self._budget = self._invoke_timeout
        message = self._pump_until_result()
        return message.get("value")

    def _handler_for(self, command_id: str) -> str:
        for command in self._manifest.contributes.commands:
            if command.id == command_id:
                if command.handler is None:
                    raise QuillinError(f"command '{command_id}' is a snippet, not a handler")
                return command.handler
        raise QuillinError(f"unknown command: {command_id}")

    def close(self) -> None:
        process = self._process
        if process is None:
            return
        try:
            if process.poll() is None:
                self._send(protocol.shutdown())
                process.wait(timeout=5)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
        finally:
            if process.poll() is None:
                process.kill()
            self._process = None

    def __enter__(self) -> ExtensionHost:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _pump_until_result(self) -> dict[str, Any]:
        """Service the worker's API calls until it reports a terminal result.

        ``self._budget`` is the seconds the worker may keep us waiting in total; time
        spent answering its API calls does not count. When it runs out the
        worker is killed and a :class:`QuillinError` raised (#2658).
        """

        remaining = self._budget
        while True:
            waited_from = time.monotonic()
            message = self._read_message(remaining)
            if remaining is not None:
                remaining -= time.monotonic() - waited_from
            kind = message.get("type")
            if kind == protocol.MSG_API_CALL:
                self._send(self._dispatcher.handle(message))
                continue
            if kind == protocol.MSG_LOG:
                self._logs.append(str(message.get("message", "")))
                continue
            if kind in (protocol.MSG_RESULT, protocol.MSG_REGISTERED):
                if kind == protocol.MSG_RESULT and not message.get("ok", True):
                    _raise_for_error(
                        str(message.get("error_kind", "QuillinError")),
                        str(message.get("message", "extension error")),
                    )
                return message
            raise QuillinError(f"unexpected message from worker: {kind!r}")

    def _send(self, message: dict[str, Any]) -> None:
        process = self._process
        if process is None or process.stdin is None:
            raise QuillinError("worker process is not running")
        try:
            process.stdin.write(protocol.encode_message(message))
            process.stdin.flush()
        except (OSError, ValueError) as error:
            raise QuillinError("worker process closed the connection") from error

    @staticmethod
    def _drain_stdout(process: subprocess.Popen[str], lines: queue.Queue[str | None]) -> None:
        """Move the worker's stdout lines onto a queue so reads can have a deadline."""

        try:
            stream = process.stdout
            while stream is not None:
                line = stream.readline()
                if not line:
                    break
                lines.put(line)
        except (OSError, ValueError):
            pass
        finally:
            lines.put(None)

    def _read_message(self, timeout: float | None = None) -> dict[str, Any]:
        process = self._process
        if process is None or process.stdout is None:
            raise QuillinError("worker process is not running")
        try:
            line = self._lines.get(timeout=None if timeout is None else max(timeout, 0.0))
        except queue.Empty:
            # A hung worker must not freeze the editor or linger as a process.
            process.kill()
            raise QuillinError("the Quillin did not respond in time and was stopped") from None
        if not line:
            raise QuillinError("worker process closed the connection")
        return protocol.decode_message(line)
