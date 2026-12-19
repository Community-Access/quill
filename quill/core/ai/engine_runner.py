"""The size- and time-limited child runner for external engines and Node Quillins.

Split from :mod:`quill.core.ai.external_engine` under GATE-11; that module
re-exports these names. ``subprocess.run(capture_output=True)`` holds every
byte a child writes, so a runaway engine could fill memory (#2429, #4715 E2-4).
"""

from __future__ import annotations

import subprocess
import threading
import time
from typing import Any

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
