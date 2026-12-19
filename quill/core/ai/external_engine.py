"""Consented, off-by-default boundary to external engines over stdio (AI-24).

QUILL is a Python app, but some capabilities are best served by an engine
written in another language (for example a Node accessibility backend). Rather
than embedding a foreign runtime, QUILL drives such an engine as a *local
subprocess* that speaks one JSON object per line (JSONL) on stdin/stdout. This
module defines that single boundary once so every future integration reuses it.

Design guarantees:

* **Off by default.** Nothing spawns until the user both turns on external
  engines (a master consent switch) and enables the specific engine.
* **Spawned on demand.** A process is created per request and torn down; there
  is no long-lived daemon holding state.
* **Clean unavailable path.** When an engine is disabled, unconfigured, or its
  executable is missing, callers get a structured ``EngineResult`` with
  ``unavailable=True`` and a human reason — never an exception to handle.
* **Local, not network.** The boundary spawns a local process and exchanges
  JSONL over pipes; it opens no sockets. Any network access an engine performs
  is the engine's own concern and is outside QUILL's GATE-9 egress surface,
  which inventories QUILL's own ``urlopen``/``urlretrieve`` calls.

The module is UI-framework-agnostic (no ``wx`` imports) and strict-typed. The
subprocess runner is injectable so the boundary is fully testable without
spawning real processes.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic

_CONFIG_FILE = "external-engines.json"

# Basenames for which QUILL can manage the runtime itself (node_install.py).
# Used by _resolve_which to fall back to the QUILL-managed path when the
# executable is not on the system PATH.
_MANAGED_RUNTIME_BASENAMES: frozenset[str] = frozenset({"node", "node.exe"})

# Well-known macOS install locations a Finder-launched .app bundle misses: it
# gets a minimal default PATH and never sources the user's login shell profile,
# so a Homebrew/MacPorts install (or an nvm-managed Node) can be on disk yet
# invisible to shutil.which(). Checked only after PATH itself comes up empty.
_MACOS_FALLBACK_DIRS: tuple[str, ...] = (
    "/usr/local/bin",
    "/opt/homebrew/bin",
    "/opt/local/bin",  # MacPorts
)


def _macos_engine_fallback(name: str) -> str | None:
    """Resolve *name* against macOS well-known dirs PATH misses (#48).

    Covers Homebrew/MacPorts bin dirs and, for Node, the per-version bin under
    ``~/.nvm/versions/node`` (the highest installed version wins). Returns the
    executable path or None when nothing is on disk.
    """
    base = Path(name).name
    for directory in _MACOS_FALLBACK_DIRS:
        candidate = Path(directory) / base
        if candidate.is_file():
            return str(candidate)
    if base.lower() in {"node", "node.exe"}:
        nvm_root = Path.home() / ".nvm" / "versions" / "node"
        if nvm_root.is_dir():
            # nvm keeps one dir per installed version (e.g. v20.10.0); pick the
            # highest by reverse-sorted name so a stale lower version is skipped.
            versions = sorted((p for p in nvm_root.iterdir() if p.is_dir()), reverse=True)
            for entry in versions:
                candidate = entry / "bin" / "node"
                if candidate.is_file():
                    return str(candidate)
    return None


# Canonical basenames the external-engine boundary is willing to launch.
# Anything else is rejected by ``configure_engine`` and ``probe_engine`` as
# a defense-in-depth check: a tampered ``settings.json`` (cloud sync,
# backup restore, etc.) must not be able to launch an arbitrary program.
# This mirrors ``_validate_configured_executable`` in
# ``quill.core.read_aloud`` and is intentionally an allowlist, not a
# denylist. Each entry is the platform-appropriate file name for the
# canonical engine binary.
_ENGINE_EXECUTABLE_BASENAMES: frozenset[str] = frozenset((
    # Node-based accessibility backends.
    "node",
    "node.exe",
    # Python-based backends.
    "python",
    "python.exe",
    "python3",
    "python3.exe",
    # Generic JSONL shell scripts the user may want to wire up.
    "quill-engine",
    "quill-engine.exe",
))

# The allowlisted interpreters. Allowing ``node``/``python`` alone would gut
# the allowlist: ``python -c "<payload>"`` runs arbitrary code with no file on
# disk, which is exactly what a settings-tampering attacker (who can write
# settings.json but not plant an executable) needs. So for interpreters the
# first argument must be the engine's script file, never an option flag.
_INTERPRETER_BASENAMES: frozenset[str] = frozenset((
    "node",
    "node.exe",
    "python",
    "python.exe",
    "python3",
    "python3.exe",
))


def _interpreter_arg_problem(command: tuple[str, ...]) -> str | None:
    """A plain-language reason the interpreter command is unsafe, or None.

    The script file itself is not required to exist yet (users wire engines
    up before writing them; relative paths resolve at run time) — the check
    only forbids option flags in the script position, which is the inline-code
    escape hatch.
    """
    basename = Path(command[0]).name.lower()
    if basename not in _INTERPRETER_BASENAMES:
        return None
    if len(command) < 2:
        return "An interpreter engine needs a script file to run (for example: node my-engine.js)."
    first = command[1]
    if first.startswith("-"):
        return (
            "Interpreter options such as '-c', '-e', or '-m' are not allowed in "
            "an engine command: the first argument must be the engine's script "
            "file. Inline code would let a tampered settings file run arbitrary "
            "programs."
        )
    return None


# A runner takes (command, stdin_text, timeout_seconds) and returns
# (returncode, stdout_text, stderr_text). Injectable for tests.
Runner = Callable[[list[str], str, float], "tuple[int, str, str]"]


def _resolve_which(name: str) -> str | None:
    """Like shutil.which, but also checks macOS well-known dirs and the
    QUILL-managed Node.js path.

    Used as the default ``which`` argument in :func:`probe_engine` and
    :func:`configure_engine`. Tests that inject their own ``which`` function
    bypass this entirely, so injected fakes remain authoritative. On macOS a
    Finder-launched app gets a minimal PATH, so Homebrew/nvm installs are also
    checked against well-known dirs (#48).
    """
    found = shutil.which(name)
    if found is not None:
        return found
    if sys.platform == "darwin":
        fallback = _macos_engine_fallback(name)
        if fallback is not None:
            return fallback
    if Path(name).name.lower() in _MANAGED_RUNTIME_BASENAMES:
        try:
            from quill.core.node_install import node_executable_path

            managed = node_executable_path()
            if managed is not None:
                return str(managed)
        except Exception:  # noqa: BLE001 - node_install is optional; never crash the boundary
            pass
    return None


def _resolved_executable(executable: str, which: Callable[[str], str | None]) -> str | None:
    """Resolve *executable* to an absolute path, or None if it cannot be found
    without relying on the current working directory.

    Three cases, all of which must land on an absolute path before we hand it to
    ``subprocess``:

    * An **absolute path** is accepted only when it exists on disk.
    * A **relative path with a directory component** (``bin/node``, ``./node``)
      is rejected outright: resolving it would go through the process CWD, so a
      planted ``./node`` could hijack the engine.
    * A **bare name** (``node``) is resolved through ``which`` (PATH + the
      QUILL-managed/macOS fallbacks); the result is accepted only when it is
      itself absolute, so a CWD hit from ``shutil.which`` is discarded.
    """
    # ``os.path.isabs`` (not ``Path.is_absolute``) so the check matches how the
    # OS/``subprocess`` will interpret the string on this platform -- e.g. on
    # Windows ``/usr/bin/node`` is treated as rooted, while ``.\\node`` and a
    # bare ``node`` are not.
    if os.path.isabs(executable):
        return executable if Path(executable).exists() else None
    if os.path.dirname(executable):
        # A relative path with a directory component -> would resolve via CWD.
        return None
    resolved = which(executable)
    if resolved is None:
        return None
    return resolved if os.path.isabs(resolved) else None


# ---------------------------------------------------------------------------
# Configuration (persisted, off by default)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EngineConfig:
    """How to reach one external engine."""

    engine_id: str
    command: tuple[str, ...] = ()
    enabled: bool = False
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "command": list(self.command),
            "enabled": self.enabled,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, engine_id: str, data: dict[str, Any]) -> EngineConfig:
        command_raw = data.get("command", [])
        command = tuple(str(part) for part in command_raw) if isinstance(command_raw, list) else ()
        return cls(
            engine_id=engine_id,
            command=command,
            enabled=bool(data.get("enabled", False)),
            description=str(data.get("description", "")),
        )


def _config_path() -> Path:
    return app_data_dir() / "ai" / _CONFIG_FILE


def _load_document() -> dict[str, Any]:
    raw = read_json(_config_path(), default={})
    if not isinstance(raw, dict):
        return {"master_enabled": False, "engines": {}}
    engines = raw.get("engines")
    return {
        "master_enabled": bool(raw.get("master_enabled", False)),
        "engines": engines if isinstance(engines, dict) else {},
    }


def external_engines_enabled() -> bool:
    """The master consent switch for external engines (default off)."""

    return bool(_load_document()["master_enabled"])


def set_external_engines_enabled(enabled: bool) -> None:
    document = _load_document()
    document["master_enabled"] = bool(enabled)
    document["schema_version"] = 1  # persistence contract
    write_json_atomic(_config_path(), document)


def load_engine_config(engine_id: str) -> EngineConfig:
    """Load one engine's config, or an empty disabled config if unset."""

    engines = _load_document()["engines"]
    data = engines.get(engine_id)
    if isinstance(data, dict):
        return EngineConfig.from_dict(engine_id, data)
    return EngineConfig(engine_id=engine_id)


def save_engine_config(config: EngineConfig) -> None:
    document = _load_document()
    engines = dict(document["engines"])
    engines[config.engine_id] = config.to_dict()
    document["engines"] = engines
    document["schema_version"] = 1  # persistence contract
    write_json_atomic(_config_path(), document)


def set_engine_enabled(engine_id: str, enabled: bool) -> EngineConfig:
    config = load_engine_config(engine_id)
    updated = EngineConfig(
        engine_id=config.engine_id,
        command=config.command,
        enabled=bool(enabled),
        description=config.description,
    )
    save_engine_config(updated)
    return updated


def list_engine_ids() -> tuple[str, ...]:
    """Every configured engine id, sorted, for a Settings list."""

    engines = _load_document()["engines"]
    return tuple(sorted(str(engine_id) for engine_id in engines))


def configure_engine(
    engine_id: str,
    command_text: str,
    *,
    enabled: bool = False,
    description: str = "",
    which: Callable[[str], str | None] = _resolve_which,
) -> EngineConfig:
    """Parse a shell-style command line and persist one engine's config.

    Thin, wx-free orchestration for the Settings UI: it turns the free-text
    command box into a token tuple (via ``shlex``) and saves an
    :class:`EngineConfig`, so the dialog holds no parsing or storage logic.
    Raises ``ValueError`` for a blank engine id or an unparseable command.

    ``command_text`` format: a POSIX-style shell command string (e.g.
    ``"my-engine --flag value path/to/file"``). The value is normalized
    via :func:`shlex.split`, which silently consumes leading/trailing
    whitespace, interprets single and double quotes, and joins lines
    ending in a backslash. Callers that need exact token preservation
    should pass an already-tokenized command list to
    :class:`EngineConfig` directly instead of going through this helper.
    """

    cleaned_id = engine_id.strip()
    if not cleaned_id:
        raise ValueError("Enter a name for the engine.")
    try:
        command = tuple(shlex.split(command_text.strip()))
    except ValueError as error:
        raise ValueError(f"The command could not be understood: {error}") from error
    if command:
        executable_basename = Path(command[0]).name.lower()
        if executable_basename not in _ENGINE_EXECUTABLE_BASENAMES:
            raise ValueError(
                f"The program '{command[0]}' is not in the QUILL external-engine allowlist. "
                "Allowed engines are: " + ", ".join(sorted(_ENGINE_EXECUTABLE_BASENAMES)) + "."
            )
        resolved = which(command[0])
        if resolved is None and not Path(command[0]).is_absolute():
            raise ValueError(
                f"The program '{command[0]}' was not found on PATH. "
                "Install it or provide the full path to the executable."
            )
        problem = _interpreter_arg_problem(command)
        if problem is not None:
            raise ValueError(problem)
    config = EngineConfig(
        engine_id=cleaned_id,
        command=command,
        enabled=bool(enabled),
        description=description.strip(),
    )
    save_engine_config(config)
    return config


# ---------------------------------------------------------------------------
# Availability probing and the clean unavailable path
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class EngineStatus:
    engine_id: str
    available: bool
    reason: str


def probe_engine(
    config: EngineConfig,
    *,
    master_enabled: bool | None = None,
    which: Callable[[str], str | None] = _resolve_which,
) -> EngineStatus:
    """Decide whether an engine can run right now, with a human reason."""

    master = external_engines_enabled() if master_enabled is None else master_enabled
    if not master:
        return EngineStatus(
            config.engine_id,
            False,
            "External engines are turned off. Enable them in Settings to use this feature.",
        )
    if not config.enabled:
        return EngineStatus(
            config.engine_id,
            False,
            f"The {config.engine_id} engine is off by default. Enable it in Settings.",
        )
    if not config.command:
        return EngineStatus(
            config.engine_id, False, f"No command is configured for the {config.engine_id} engine."
        )
    executable = config.command[0]
    if Path(executable).name.lower() not in _ENGINE_EXECUTABLE_BASENAMES:
        return EngineStatus(
            config.engine_id,
            False,
            f"The program '{executable}' is not in the QUILL external-engine allowlist.",
        )
    if _resolved_executable(executable, which) is None:
        return EngineStatus(
            config.engine_id, False, f"The program '{executable}' was not found on this computer."
        )
    problem = _interpreter_arg_problem(config.command)
    if problem is not None:
        return EngineStatus(config.engine_id, False, problem)
    return EngineStatus(config.engine_id, True, "Ready.")


# ---------------------------------------------------------------------------
# JSONL request / response
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class JsonlRequest:
    method: str
    params: dict[str, Any] = field(default_factory=dict)

    def to_line(self) -> str:
        return json.dumps({"method": self.method, "params": self.params}, ensure_ascii=False)


@dataclass(frozen=True, slots=True)
class EngineResult:
    ok: bool
    response: dict[str, Any] | None = None
    error: str | None = None
    unavailable: bool = False


#: The most an engine (or a Node Quillin) may write on either stream (#2429).
MAX_ENGINE_OUTPUT_BYTES = 4 * 1024 * 1024
#: Return code the default runner reports when it stopped an engine for size.
OUTPUT_TOO_LARGE = -2


def _read_capped(stream: Any, sink: bytearray, over: threading.Event, cap: int) -> None:
    try:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                return
            room = cap - len(sink)
            sink += chunk[: max(room, 0)]
            if len(chunk) > room:
                over.set()
                return
    except (OSError, ValueError):
        return


def _default_runner(
    command: list[str], stdin_text: str, timeout: float, *, cap: int = MAX_ENGINE_OUTPUT_BYTES
) -> tuple[int, str, str]:
    """Run *command* with a time limit and a size limit on what it writes.

    ``subprocess.run(capture_output=True)`` holds every byte a child writes,
    so a runaway engine could fill memory; here each stream stops at *cap*
    and the child is ended, reported as :data:`OUTPUT_TOO_LARGE`.
    """
    from quill.core.ai.harness_credentials import scrubbed_child_env

    process = subprocess.Popen(  # noqa: S603 - command is user-consented and configured
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        # No console window from the GUI process: a screen reader reads its title.
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        # An engine that needs a key gets it through its own configuration,
        # never by inheriting QUILL's exported cloud API keys.
        env=scrubbed_child_env(),
    )
    out, err, over = bytearray(), bytearray(), threading.Event()
    readers = [
        threading.Thread(target=_read_capped, args=(process.stdout, out, over, cap), daemon=True),
        threading.Thread(target=_read_capped, args=(process.stderr, err, over, cap), daemon=True),
    ]
    for reader in readers:
        reader.start()
    try:
        if process.stdin is not None:
            try:
                process.stdin.write(stdin_text.encode("utf-8"))
                process.stdin.close()
            except OSError:
                pass  # a child that exits without reading says why on stderr
        deadline = time.monotonic() + timeout
        while process.poll() is None:
            if over.is_set():
                break
            if time.monotonic() >= deadline:
                raise subprocess.TimeoutExpired(command, timeout)
            time.sleep(0.01)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        for reader in readers:
            reader.join(1.0)
    # The JSONL protocol is UTF-8; read it as such, never the locale code page.
    stdout, stderr = out.decode("utf-8", "replace"), err.decode("utf-8", "replace")
    if over.is_set():
        return OUTPUT_TOO_LARGE, "", stderr
    return int(process.returncode), stdout, stderr


def run_request(
    config: EngineConfig,
    request: JsonlRequest,
    *,
    master_enabled: bool | None = None,
    which: Callable[[str], str | None] = _resolve_which,
    runner: Runner = _default_runner,
    timeout: float = 30.0,
) -> EngineResult:
    """Drive an engine for a single request, returning a structured result.

    Never raises for the ordinary failure modes (disabled, missing program,
    bad JSON, non-zero exit, timeout); each maps to a clean ``EngineResult``.
    """

    status = probe_engine(config, master_enabled=master_enabled, which=which)
    if not status.available:
        return EngineResult(ok=False, error=status.reason, unavailable=True)

    # Hand ``subprocess`` the fully-resolved absolute path rather than the
    # configured token, so it performs no PATH/CWD lookup of its own.
    resolved = _resolved_executable(config.command[0], which)
    if resolved is None:
        return EngineResult(
            ok=False,
            error=f"The program '{config.command[0]}' was not found on this computer.",
            unavailable=True,
        )
    command = [resolved, *config.command[1:]]

    try:
        returncode, stdout, stderr = runner(command, request.to_line() + "\n", timeout)
    except subprocess.TimeoutExpired:
        return EngineResult(ok=False, error=f"The {config.engine_id} engine timed out.")
    except OSError as error:
        return EngineResult(
            ok=False, error=f"Could not start the {config.engine_id} engine: {error}"
        )
    except ValueError as error:  # UnicodeError and friends: a bad reply, not a crash
        return EngineResult(
            ok=False, error=f"The {config.engine_id} engine sent unreadable output: {error}"
        )

    if returncode == OUTPUT_TOO_LARGE:
        limit = MAX_ENGINE_OUTPUT_BYTES // (1024 * 1024)
        return EngineResult(
            ok=False,
            error=(
                f"The {config.engine_id} engine wrote more than {limit} MB, so it was "
                "stopped. Ask its author to send a shorter reply."
            ),
        )
    if returncode != 0:
        detail = stderr.strip() or f"exit code {returncode}"
        return EngineResult(ok=False, error=f"The {config.engine_id} engine failed: {detail}")

    line = stdout.strip().splitlines()[0] if stdout.strip() else ""
    if not line:
        return EngineResult(ok=False, error=f"The {config.engine_id} engine returned no output.")
    try:
        parsed = json.loads(line)
    except json.JSONDecodeError as error:
        return EngineResult(
            ok=False, error=f"The {config.engine_id} engine sent invalid JSON: {error}"
        )
    if not isinstance(parsed, dict):
        return EngineResult(ok=False, error="The engine response was not a JSON object.")
    if parsed.get("error"):
        return EngineResult(ok=False, error=str(parsed["error"]), response=parsed)
    return EngineResult(ok=True, response=parsed)
