"""Safety contract for subprocess execution.

Implements: ROADMAP SEC-4 (documented and validated cwd safety for
``safe_subprocess``) and SEC-15 (validates ``cwd``, catches
``OSError``/``FileNotFoundError``, surfaces a clear re-raise).
"""

from __future__ import annotations

import logging
import os
import subprocess
from collections.abc import Mapping, Sequence
from typing import Any

logger = logging.getLogger(__name__)


def run_subprocess_safely(
    args: Sequence[str],
    *,
    timeout_seconds: float = 30.0,
    cwd: str | None = None,
    input: str | None = None,  # noqa: A002 - matches subprocess.run's own parameter name
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess with a timeout and clear, logged failure handling.

    Safety contract (SEC-4):

    - ``args`` must be a non-empty sequence; the first element is the executable.
      Quill never builds these from untrusted document content — callers pass a
      fixed tool name (e.g. a bundled binary) plus controlled arguments.
    - ``cwd``, when provided, must already exist and be a directory. The working
      directory is validated before launch so a caller cannot accidentally point
      the child process at a missing or non-directory path; callers are expected
      to pass a trusted, absolute directory they control.
    - ``input``, when given, is piped to the child's stdin instead of being
      folded into ``args``. A payload of arbitrary/unbounded size (e.g. a
      whole document's text) must never become a command-line argument --
      Windows' CreateProcess has a roughly 32K total command-line length
      limit, so an argv-embedded payload silently fails to launch once a
      caller's input grows past that (braille_worker_client hit exactly this
      with a large document). Stdin has no such ceiling.
    - ``env``, when given, is the child's whole environment. It is **never
      logged**: it is how a caller hands the child a secret (Clone Repository's
      GitHub token) without putting it on the command line, where other
      processes and the log could see it.

    Raises:
        ValueError: if ``args`` is empty or ``cwd`` is not an existing directory.
        subprocess.TimeoutExpired: if the process exceeds ``timeout_seconds``.
        OSError: if the executable cannot be launched (surfaced after logging).
    """

    arg_list = list(args)
    if not arg_list:
        raise ValueError("run_subprocess_safely requires a non-empty args sequence")
    if cwd is not None and not os.path.isdir(cwd):
        raise ValueError(f"cwd must be an existing directory: {cwd!r}")
    # H-1: log only the redacted form of the args list so secrets
    # (API keys, Authorization headers, etc.) never reach quill.log
    # and therefore never reach the crash bundle.
    # Executable name and argument count only: the arguments themselves never reach the log.
    safe_args = f"{os.path.basename(str(arg_list[0]))} <{len(arg_list)} argv entries>"
    logger.info(
        "Running subprocess %s timeout=%s cwd=%s",
        safe_args,
        timeout_seconds,
        cwd,
    )
    extra_kwargs: dict = {}
    if os.name == "nt":
        extra_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        extra_kwargs["start_new_session"] = True  # its own group, so a timeout can kill it all
    try:
        result = _run_killing_tree(
            arg_list,
            cwd=cwd,
            text=True,
            # #954: without an explicit encoding, subprocess.run decodes
            # stdout/stderr using the system's preferred locale encoding --
            # on Windows that is often a legacy code page (e.g. CP1252), not
            # UTF-8. Bundled tools like Pandoc always emit UTF-8 regardless of
            # the host locale, so a mismatched default decode could fail
            # inside the reader thread and silently leave stdout as None
            # (surfacing as "Pandoc succeeded but produced an empty
            # document," #954) rather than raising anywhere visible. UTF-8 is
            # forced here for every caller, and "replace" guarantees a
            # visible mojibake fallback instead of a silent empty result if a
            # tool ever emits genuinely non-UTF-8 bytes.
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
            input=input,
            env=dict(env) if env is not None else None,
            **extra_kwargs,
        )
        logger.info(
            "Subprocess finished returncode=%s %s",
            result.returncode,
            safe_args,
        )
        return result
    except subprocess.TimeoutExpired:
        # No exc_info: TimeoutExpired.__str__ prints the raw, unredacted argv.
        logger.error("Subprocess timed out %s timeout=%s", safe_args, timeout_seconds)
        raise
    except OSError as error:
        logger.error(
            "Subprocess failed to launch %s cwd=%s (%s, errno=%s)",
            safe_args,
            cwd,
            type(error).__name__,
            error.errno,
        )
        raise OSError(f"Could not run {arg_list[0]!r}: {error}") from error


def _kill_tree(process: subprocess.Popen[str]) -> None:
    """Kill *process* and everything it started (Pandoc -> pdflatex, a shell, ...)."""
    try:
        if os.name == "nt":
            subprocess.run(  # noqa: S603 - fixed argv, no shell
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],  # noqa: S607
                capture_output=True,
                timeout=10,
                check=False,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            import signal

            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        process.kill()
    except OSError:
        pass


def _run_killing_tree(
    arg_list: Sequence[str],
    *,
    timeout: float,
    check: bool = False,
    input: str | None = None,  # noqa: A002 - mirrors subprocess.run
    capture_output: bool = True,
    **popen_kwargs: Any,
) -> subprocess.CompletedProcess[str]:
    """``subprocess.run`` whose timeout kills the whole process tree.

    ``subprocess.run`` kills only the direct child, then ``communicate()`` blocks
    until a grandchild that still holds the pipes closes them, so the "timeout"
    never returned (review #2497).
    """
    del check, capture_output  # always captured, never checked, as the caller asked
    with subprocess.Popen(  # noqa: S603 - argv list from a trusted caller, no shell
        arg_list,
        stdin=subprocess.PIPE if input is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        **popen_kwargs,
    ) as process:
        try:
            stdout, stderr = process.communicate(input, timeout=timeout)
        except subprocess.TimeoutExpired as expired:
            _kill_tree(process)
            try:
                process.communicate(timeout=5)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
            raise subprocess.TimeoutExpired(arg_list, timeout) from expired
        except BaseException:
            _kill_tree(process)
            raise
        return subprocess.CompletedProcess(arg_list, process.returncode, stdout, stderr)


def spawn_subprocess_safely(
    args: Sequence[str],
    *,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.Popen[bytes]:
    """Start a long-lived child with piped stdin, stdout and stderr (bytes).

    The same contract as :func:`run_subprocess_safely` -- non-empty ``args``
    from a fixed, trusted executable; an existing ``cwd``; only the redacted
    argv is logged -- for a child that speaks a protocol over its pipes
    rather than running to completion (the Codex app-server). ``env`` is
    never logged: it is how a caller hands the child a secret without
    putting it on the command line or in this process's environment. The
    caller owns the process: it must close stdin and wait or kill it.
    """
    arg_list = list(args)
    if not arg_list:
        raise ValueError("spawn_subprocess_safely requires a non-empty args sequence")
    if cwd is not None and not os.path.isdir(cwd):
        raise ValueError(f"cwd must be an existing directory: {cwd!r}")
    # Executable name and argument count only: the arguments themselves never reach the log.
    safe_args = f"{os.path.basename(str(arg_list[0]))} <{len(arg_list)} argv entries>"
    logger.info("Starting subprocess %s cwd=%s", safe_args, cwd)
    extra_kwargs: dict = {}
    if os.name == "nt":
        extra_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        return subprocess.Popen(  # noqa: S603 - argv list from a fixed, verified executable
            arg_list,
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
            **extra_kwargs,
        )
    except OSError as error:
        logger.exception("Subprocess failed to start %s cwd=%s", safe_args, cwd)
        raise OSError(f"Could not start {arg_list[0]!r}: {error}") from error
