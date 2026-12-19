from __future__ import annotations

import os
import sys
import time
import types
from argparse import SUPPRESS, ArgumentParser, Namespace
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill import __version__
from quill.core.paths import app_data_dir

#: ffmpeg powers speech audio export when present; the editor runs without it.
#: Optional-component contract: app-profiles.json.
OPTIONAL_COMPONENTS: tuple[str, ...] = ("ffmpeg",)


# Indirection so the excepthook helpers can be monkeypatched in tests
# without re-importing the settings module on every call. Defaults
# to the real ``load_settings`` so production callers see the
# current behaviour.
def quill_main_load_settings() -> object:
    """Return the user's settings; replaced by tests via monkeypatch."""
    from quill.core.settings import load_settings

    return load_settings()


def _propagate_portable_environment() -> None:
    """Mirror a verified portable bundle into the environment.

    Moved to :func:`quill.core.paths.propagate_portable_environment` so every
    app's ``main()`` shares it; kept under this name for QUILL's own caller.
    """
    from quill.core.paths import propagate_portable_environment

    propagate_portable_environment()


def _install_excepthook() -> None:
    """Install sys.excepthook so unhandled crashes offer a report dialog (#622).

    Without this, a crash in the windowed build just silently closes QUILL —
    a blank screen with no feedback for blind users (finding #51). The
    native ``ctypes`` ``MessageBoxW`` is the always-on floor (works even
    when wx is unavailable or the crash happens before wx is initialised).

    When wx is alive and the user has the ``auto_ask_crash_submit`` setting
    enabled (default True during the beta phase), the handler instead
    schedules :class:`quill.ui.crash_report_dialog.CrashReportDialog` on
    the UI thread via :func:`wx.CallAfter`. The dialog shows a redacted
    preview of the report and returns the user's choice; this handler
    then opens the user's mail program with the report addressed to
    support (:func:`_act_on_crash_choice`), copies it to the clipboard,
    or leaves the local crash file untouched. Nothing goes to GitHub.

    Every step is wrapped in ``try/except``: a misbehaving dialog or
    mail handoff must never prevent the local traceback file from
    being saved and the standard interpreter traceback from firing.
    """
    import datetime
    import traceback

    def _handler(
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_tb: types.TracebackType | None,
    ) -> None:
        # 1. Save the local traceback file first. This is the only
        #    step whose success matters -- the dialog is a nicety on
        #    top of this durable artifact.
        crash_file: Path | None = None
        try:
            crash_dir = app_data_dir() / "crash-reports"
            crash_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            crash_file = crash_dir / f"crash-{ts}.txt"
            with crash_file.open("w", encoding="utf-8") as fh:
                traceback.print_exception(exc_type, exc_value, exc_tb, file=fh)
        except Exception:  # noqa: BLE001
            crash_file = None

        # 2. Try the wx dialog path. Any failure here drops back to
        #    the native MessageBoxW so the user always sees
        #    *something*.
        dialog_used = False
        try:
            dialog_used = _try_offer_crash_submit(exc_type, exc_value, exc_tb, crash_file)
        except Exception:  # noqa: BLE001
            dialog_used = False

        # 3. If the dialog path did not run (no wx, pre-init crash,
        #    dialog disabled, or it threw), fall back to the native
        #    MessageBoxW so the user can find the local crash file.
        if not dialog_used:
            _show_native_fallback(exc_type, exc_value, crash_file)

        # 4. Always end with the standard interpreter traceback so
        #    console / debugger capture works.
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _handler


def _try_offer_crash_submit(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_tb: types.TracebackType | None,
    crash_file: Path | None,
) -> bool:
    """Try to offer the wx crash-submit dialog; return True on success.

    Returns ``False`` for every "cannot show the dialog" path --
    missing wx, no running wx.App, the user turned the setting off,
    pre-init crash -- so the caller can fall back to a native
    MessageBoxW. Every internal step is best-effort: any exception is
    swallowed and surfaced as ``False``.
    """
    try:
        import wx  # type: ignore[import-not-found]
    except Exception:  # noqa: BLE001
        return False

    # Only attempt the dialog when wx is fully alive (an App is
    # running) and the user opted in via Settings. Both checks are
    # best-effort: a failure here is the same as "user said no".
    try:
        app = wx.GetApp()  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        app = None
    if app is None:
        return False

    try:
        settings = quill_main_load_settings()
        if not getattr(settings, "auto_ask_crash_submit", True):
            return False
    except Exception:  # noqa: BLE001
        # If we cannot read settings (e.g. a corrupt file), default to
        # "show the dialog" because the beta-phase default is on.
        pass

    # Build the redacted payload. This is the wx-free half of the
    # flow; if it raises we still fall back to the native path.
    try:
        from quill import __version__
        from quill.core.diagnostics import load_diagnostic_events
        from quill.core.storage_mode import portable_root_dir
        from quill.stability.crash_submit import build_crash_report_payload

        recent = [event.name for event in load_diagnostic_events(limit=50)]
        portable = portable_root_dir() is not None
        screen_reader_name: str | None = None
        if sys.platform == "win32":
            try:
                from quill.platform.windows.sr_detect import detect_screen_reader

                detected = detect_screen_reader()
                if detected and getattr(detected, "detected", False):
                    screen_reader_name = getattr(detected, "name", None)
            except Exception:  # noqa: BLE001
                screen_reader_name = None

        active_document = _active_document_snapshot()

        payload = build_crash_report_payload(
            exc_type=exc_type,
            exc_value=exc_value,
            exc_tb=exc_tb,
            local_crash_file=crash_file,
            app_version=__version__,
            portable=portable,
            screen_reader_name=screen_reader_name,
            recent_commands=recent,
            active_document=active_document,
        )
    except Exception:  # noqa: BLE001
        return False

    # Schedule the dialog on the UI thread. We cannot show a modal
    # dialog from inside sys.excepthook because we are not on the
    # main loop. wx.CallAfter defers the call to the next idle, which
    # is exactly what we want -- the user sees the dialog after
    # QUILL has had a moment to settle.
    def _run_on_ui() -> None:
        try:
            from quill.ui.crash_report_dialog import CrashReportDialog

            dialog = CrashReportDialog(_find_main_frame_window(), payload=payload)
            try:
                result = dialog.show()
            except Exception:  # noqa: BLE001
                # Dialog construction or modal loop blew up; leave
                # the local crash file in place and do not send.
                return
            _act_on_crash_choice(payload, result)
        except Exception:  # noqa: BLE001
            pass

    try:
        wx.CallAfter(_run_on_ui)  # type: ignore[attr-defined]
        return True
    except Exception:  # noqa: BLE001
        return False


def _act_on_crash_choice(payload: Any, result: Any, host: Any = None) -> str:
    """Carry out the crash dialog's choice: email support, copy, or nothing.

    The work is :func:`quill.ui.crash_report_mail.act_on_crash_choice`; this
    passes it this module's best-effort clipboard, notice and window lookup.
    """
    from quill.ui.crash_report_mail import act_on_crash_choice

    return act_on_crash_choice(
        payload,
        result,
        host,
        copy=_copy_to_clipboard,
        notify=_notify_crash_action,
        find_window=_find_main_frame_window,
    )


def _show_native_fallback(
    exc_type: type[BaseException],
    exc_value: BaseException,
    crash_file: Path | None,
) -> None:
    """The always-on MessageBoxW so the user can find the local crash file.

    Mirrors the original (#51) behaviour: a native dialog with the
    file path, regardless of platform. On non-Windows the message is
    logged to stderr instead.
    """
    import ctypes

    msg = "QUILL encountered an unexpected error and needs to close.\n\n"
    msg += f"Error: {exc_type.__name__}: {exc_value}\n\n"
    if crash_file:
        msg += f"A crash report was saved to:\n{crash_file}"
    else:
        msg += "Could not save a crash report."
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(0, msg, "QUILL — Unexpected Error", 0x10)
        except Exception:  # noqa: BLE001
            pass
    else:
        try:
            print(msg, file=sys.stderr)
        except Exception:  # noqa: BLE001
            pass


def _active_document_snapshot() -> object | None:
    """Return the active ``Document`` if MainFrame has one ready.

    Best-effort: returns ``None`` when wx is not yet alive, MainFrame
    has not finished its ``__init__``, or any attribute lookup fails.
    The excepthook uses this only for context; ``None`` is fine.
    """
    try:
        import wx  # type: ignore[import-not-found]

        app = wx.GetApp()  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return None
    if app is None:
        return None
    try:
        top = app.GetTopWindow()
    except Exception:  # noqa: BLE001
        return None
    if top is None:
        return None
    # MainFrame is a mixin; the actual wx.Frame is `frame`. The
    # active document lives on the mixin instance. Walk the typical
    # shapes so a future refactor does not crash the excepthook.
    for owner in (top, getattr(top, "frame", None), getattr(top, "_main", None)):
        if owner is None:
            continue
        document = getattr(owner, "document", None)
        if document is not None:
            return document
    return None


def _find_main_frame_window() -> object | None:
    """Return the ``wx.Window`` to parent the dialog against, or ``None``.

    Prefers the real ``wx.Frame`` (``top.frame`` when MainFrame is a
    mixin) over the mixin instance because wxPython's SIP wrapper
    rejects non-Frame parents (see #624).
    """
    try:
        import wx  # type: ignore[import-not-found]

        app = wx.GetApp()  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return None
    if app is None:
        return None
    try:
        top = app.GetTopWindow()
    except Exception:  # noqa: BLE001
        return None
    if top is None:
        return None
    real_frame = getattr(top, "frame", None)
    return real_frame if real_frame is not None else top


def _notify_crash_action(message: str) -> None:
    """Tell the user the outcome of their crash-report choice (best-effort).

    Runs in the excepthook path where wx may be unstable, so it uses the native
    ``MessageBoxW`` (same floor as :func:`_show_native_fallback`) rather than a wx
    dialog. Non-fatal: any failure is swallowed. Its purpose is that pressing
    Copy is never silent for a screen-reader user.
    """
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message, "QUILL — Crash Report", 0x40)
            return
        except Exception:  # noqa: BLE001
            pass
    try:
        print(message, file=sys.stderr)
    except Exception:  # noqa: BLE001
        pass


def _copy_to_clipboard(text: str) -> bool:
    """Copy ``text`` to the clipboard via wx (best-effort). True when it landed."""
    try:
        import wx  # type: ignore[import-not-found]

        clipboard = wx.TheClipboard  # type: ignore[attr-defined]
        if not clipboard.Open():
            return False
        try:
            clipboard.SetData(wx.TextDataObject(text))  # type: ignore[attr-defined]
        finally:
            clipboard.Close()
        return True
    except Exception:  # noqa: BLE001
        return False


@dataclass(frozen=True, slots=True)
class LaunchRequest:
    path: Path
    line: int | None = None
    column: int | None = None
    action: str = "open"
    diff_with: Path | None = None  # set by --diff; second file for compare mode


def main() -> int:
    # Headless `quill convert ...` subcommand: route to the wx-free converter CLI
    # before the GUI argument parse (which treats leading tokens as files to open).
    if sys.argv[1:2] == ["convert"]:
        from quill.core.audio.convert_cli import run_cli

        return run_cli(sys.argv[2:])
    # `quill --notes list|check|clear FILE`: notes written into a Markdown or
    # HTML file, for a script or an AI assistant. wx-free, nothing opens.
    if sys.argv[1:2] in (["--notes"], ["notes"]):
        from quill.core.inline_notes_cli import run as run_notes

        return run_notes(sys.argv[2:])

    # Windows started QUILL *as* Notepad (Tools > Open QUILL Instead of
    # Notepad): turn Notepad's command line into QUILL's, exactly as QUILL Lite does.
    from quill.core.windows_editor import translate_notepad_argv

    parsed = _parse_cli_arguments(translate_notepad_argv(sys.argv[1:]))
    if parsed.version:
        print(__version__)
        return 0

    # Explorer "Convert with Quill" verb (#1255 §4.7): hand the selected file to
    # the standalone Quill Converter app and exit, instead of opening the full
    # editor. Done before the single-instance/UI bootstrap so a running QUILL is
    # never disturbed -- the converter is its own single-instance app.
    if str(getattr(parsed, "action", "") or "").strip().lower() == "convert" and parsed.paths:
        from quill.core.convert_verb import hand_to_converter

        hand_to_converter(parsed.paths)  # FUX-02: says so when Converter is missing
        return 0

    from quill.core.handoff_feedback import confirm_handoff
    from quill.core.ipc import (
        enqueue_open_request,
        probe_primary_instance,
        release_primary_instance,
        try_claim_primary_instance,
    )

    # Probe before any pending data move, settings migration, logging, or UI
    # import. A second launch must only hand off and exit.
    probe_primary_instance()
    _propagate_portable_environment()
    launch_requests, safe_mode, reset_profile, diagnostics_mode, force_new_window, wait = (
        _launch_configuration(parsed)
    )
    with ExitStack() as cleanup:
        if not force_new_window and not parsed.dump_stacks:
            if not try_claim_primary_instance():
                if any(request.action == "scribe" for request in launch_requests):
                    _allow_foreground_for_handover()  # the Convert dialog must come to the front
                for request in (r for r in launch_requests if r.action != "missing"):
                    enqueue_open_request(
                        request.path,
                        line=request.line,
                        column=request.column,
                        action=request.action,
                    )
                enqueue_open_request(None)
                if wait:
                    _wait_for_primary_instance_shutdown()
                else:  # #2436: say so when the running QUILL does not take it
                    confirm_handoff(has_files=bool(launch_requests))
                return 0
            cleanup.callback(release_primary_instance)

        from quill.stability.diagnostics import dump_all_thread_stacks, setup_fault_handler
        from quill.stability.logging_config import configure_logging

        _prepare_profile()
        log_listener = configure_logging(app_data_dir() / "logs")
        cleanup.callback(log_listener.stop)
        setup_fault_handler()
        _install_excepthook()
        if parsed.dump_stacks:
            print(dump_all_thread_stacks("manual CLI request"))
            return 0

        from quill.core.publishing_bundled import bootstrap_bundled_publishing_providers

        bootstrap_bundled_publishing_providers()

        try:
            _t_import_main_frame = time.perf_counter()
            from quill.ui.main_frame import run_app

            _import_main_frame_seconds = time.perf_counter() - _t_import_main_frame
        except ModuleNotFoundError as exc:
            if exc.name == "wx":
                print("wxPython is required to run the UI. Install with: pip install -e .[ui]")
                return 1
            raise

        if reset_profile:
            from quill.core.features import reset_feature_profile_store

            reset_feature_profile_store()
        # H-SAFE-1: the assistant and watch folders also check the environment.
        if safe_mode:
            os.environ["QUILL_SAFE_MODE"] = "1"
        run_app(
            launch_requests,
            safe_mode=safe_mode,
            diagnostics_mode=diagnostics_mode,
            cold_import_seconds=_import_main_frame_seconds,
            persona_name=parsed.persona,
            document_kind=parsed.document_kind,
            start_minimized=parsed.tray,
        )
    return 0


def _prepare_profile() -> None:
    """Run once per editor launch, never for a handoff to an existing window."""
    from quill.core.ai.key_migration import consolidate_provider_keys_quietly
    from quill.core.data_location import apply_pending_at_launch
    from quill.core.paths import ensure_app_directories
    from quill.core.prompt_migration import consolidate_prompts_quietly
    from quill.core.startup_maintenance import run_pending_startup_maintenance

    # Apply the data-location move and legacy import before settings or logging
    # resolve app_data_dir(), after the second-instance handoff has exited.
    apply_pending_at_launch()
    ensure_app_directories()
    consolidate_provider_keys_quietly()  # one provider truth (PRD 7): migrate keys
    consolidate_prompts_quietly()  # one prompt store (AI Library): merge legacy prompts
    # Clean stale diagnostics before logging opens the active file.
    run_pending_startup_maintenance()
    # Hold refs on usable shared components so a family uninstall cannot GC them.
    from quill.core import components

    components.register_running_app("quill", OPTIONAL_COMPONENTS)
    # Release channels, Phase 0: note which data formats this build writes,
    # before its first save, so "is it safe to go back?" has a history later.
    from quill.core.data_format_ledger import record_running_build

    record_running_build("quill", __version__)
    # Add any on-demand-installed speech engine packs (e.g. Faster Whisper) to
    # sys.path so the speech registry can find them this session (#669 follow-up).
    try:
        from quill.core.speech.engine_install import activate_engine_packs

        activate_engine_packs()
    except Exception:  # noqa: BLE001 - an optional engine must never break startup
        pass
    # Add any on-demand-installed AI SDK packs (Copilot/Claude/OpenAI Agents) to
    # sys.path so the harness registry can find them this session (Phase 6/10).
    try:
        from quill.core.ai.sdk_install import activate_ai_packs

        activate_ai_packs()
    except Exception:  # noqa: BLE001 - an optional pack must never break startup
        pass
    # Add an on-demand-installed PDF/Office text-extraction pack to sys.path
    # (#909's own optional-extra fix).
    try:
        from quill.core.pdf_ocr_install import activate_pdf_ocr_pack

        activate_pdf_ocr_pack()
    except Exception:  # noqa: BLE001 - an optional pack must never break startup
        pass


def _parse_cli_arguments(arguments: list[str]) -> Namespace:
    parser = ArgumentParser(
        prog="quill",
        description="Quill: screen-reader-first writing and document environment.",
    )
    parser.add_argument("paths", nargs="*", help="Optional files to open on startup.")
    parser.add_argument("--version", action="store_true", help="Show QUILL version and exit.")
    parser.add_argument("--safe-mode", action="store_true", help="Start QUILL in safe mode.")
    parser.add_argument("--tray", action="store_true", help=SUPPRESS)
    parser.add_argument(
        "--reset-profile",
        action="store_true",
        help="Reset the feature profile store before launch.",
    )
    parser.add_argument(
        "--diagnostics",
        action="store_true",
        help="Start with diagnostics tracing enabled.",
    )
    parser.add_argument(
        "--dump-stacks",
        action="store_true",
        help="Write a thread-stack dump and exit.",
    )
    parser.add_argument(
        "--new-window",
        action="store_true",
        help="Force a new QUILL process instead of reusing an existing instance.",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="When forwarding to an existing instance, wait for it to close.",
    )
    parser.add_argument(
        "--line",
        type=int,
        default=None,
        help="1-based line number for the first opened file.",
    )
    parser.add_argument(
        "--column",
        type=int,
        default=None,
        help="1-based column number for the first opened file.",
    )
    parser.add_argument(
        "--action",
        default="open",
        help=(
            "Shell verb to run on the opened file(s): one of "
            "open, ocr, ocr-structured, read, or scribe (Explorer's Send To: the "
            "Scribe for Documents Convert dialog for every file). Defaults to open."
        ),
    )
    parser.add_argument(
        "--goto",
        default=None,
        metavar="FILE[:LINE[:COL]]",
        help=("Open FILE at an optional 1-based LINE and COL. Example: --goto main.kt:27:5"),
    )
    parser.add_argument(
        "--diff",
        nargs=2,
        metavar=("LEFT", "RIGHT"),
        default=None,
        help="Open two files in compare mode. Example: --diff old.kt new.kt",
    )
    parser.add_argument(
        "--persona",
        default=None,
        metavar="NAME",
        help="Launch directly into a saved Work Persona (Tools > Work Personas...).",
    )
    # QUILL Lite's two, and the reason A7 was not the one-liner it looked: QUILL
    # had no "start a document in this kind" seam at all until 2026-09-17
    # (bad.md P2.16, P1.13). Mutually exclusive, because "--rich --plain" has no
    # sensible answer and argparse can say so better than we can.
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument(
        "--rich",
        dest="document_kind",
        action="store_const",
        const="rtf",
        help="Start with a new rich text document.",
    )
    kind.add_argument(
        "--plain",
        dest="document_kind",
        action="store_const",
        const="plain",
        help="Start with a new plain text document.",
    )
    parser.set_defaults(document_kind=None)
    return parser.parse_args(arguments)


def _allow_foreground_for_handover() -> None:
    """Let the running QUILL bring its window in front of Explorer.

    Windows lets only the process in the foreground hand the foreground on;
    this short-lived one, started by Explorer's Send To, is that process.
    Without it the Convert dialog would open behind Explorer, and a screen
    reader user would hear nothing (accessibility review, 2026-11-21).
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
    except Exception:  # noqa: BLE001 - a focus courtesy must never block a launch
        pass


def _launch_configuration(
    parsed: Namespace,
) -> tuple[list[LaunchRequest], bool, bool, bool, bool, bool]:
    from quill.core.shell_verbs import verb_actions

    raw_action = str(getattr(parsed, "action", "open") or "open").strip().lower()
    # "scribe" is Explorer's Send To > Convert with Scribe for Documents (PRD 8.10).
    action = raw_action if raw_action in {"open", "scribe", *verb_actions()} else "open"

    requests: list[LaunchRequest] = []

    # --diff LEFT RIGHT  →  single compare LaunchRequest
    diff_pair = getattr(parsed, "diff", None)
    if diff_pair:
        left_path = Path(str(diff_pair[0])).expanduser()
        right_path = Path(str(diff_pair[1])).expanduser()
        if left_path.exists() and right_path.exists():
            requests.append(
                LaunchRequest(
                    path=left_path.resolve(),
                    action="compare",
                    diff_with=right_path.resolve(),
                )
            )
        else:  # say which side was not found, never drop the request silently
            requests += [LaunchRequest(p, action="missing") for p in (left_path, right_path)
                         if not p.exists()]  # fmt: skip

    # --goto FILE[:LINE[:COL]]
    goto_arg = getattr(parsed, "goto", None)
    if goto_arg:
        goto_path, goto_line, goto_col = _parse_goto(goto_arg)
        if goto_path is not None and goto_path.exists():
            requests.append(
                LaunchRequest(
                    path=goto_path.resolve(),
                    line=goto_line,
                    column=goto_col,
                    action="open",
                )
            )
        else:  # named as typed, line and column included
            requests.append(LaunchRequest(path=Path(str(goto_arg)), action="missing"))

    for index, raw_path in enumerate(parsed.paths):
        if not str(raw_path).strip():
            continue
        candidate = Path(str(raw_path)).expanduser()
        if not candidate.exists():
            print(f"Warning: could not open '{candidate.name}': file not found.", file=sys.stderr)
            requests.append(LaunchRequest(path=candidate, action="missing"))
            continue
        request = LaunchRequest(
            path=candidate.resolve(),
            line=parsed.line if index == 0 else None,
            column=parsed.column if index == 0 else None,
            action=action,
        )
        requests.append(request)

    safe_mode = bool(parsed.safe_mode)
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        safe_mode = True
    return (
        requests,
        safe_mode,
        bool(parsed.reset_profile),
        bool(parsed.diagnostics),
        bool(parsed.new_window),
        bool(parsed.wait),
    )


def _parse_goto(raw: str) -> tuple[Path | None, int | None, int | None]:
    """Parse --goto FILE[:LINE[:COL]] into (path, line, col)."""
    parts = raw.rsplit(":", 2)
    # Collect up to 2 trailing integer segments (right-to-left, re-ordered).
    numbers: list[int] = []
    while len(parts) > 1 and parts[-1].isdigit() and len(numbers) < 2:
        numbers.insert(0, int(parts.pop()))
    # numbers is [] | [line] | [line, col]
    line: int | None = numbers[0] if numbers else None
    col: int | None = numbers[1] if len(numbers) > 1 else None
    # Remaining parts rejoin to form the path.
    candidate = Path(":".join(parts)).expanduser()
    if not candidate.exists():
        return None, None, None
    return candidate, line, col


def _launch_arguments(arguments: list[str]) -> tuple[list[Path], bool, bool]:
    """Compatibility helper retained for existing tests and integrations."""
    paths: list[Path] = []
    safe_mode = False
    reset_profile = False
    for value in arguments:
        if value == "--safe-mode":
            safe_mode = True
            continue
        if value == "--reset-profile":
            reset_profile = True
            continue
        if value.startswith("--"):
            continue
        if not value.strip():
            continue
        candidate = Path(value).expanduser()
        if candidate.exists():
            paths.append(candidate.resolve())
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        safe_mode = True
    return paths, safe_mode, reset_profile


def _wait_for_primary_instance_shutdown(timeout_seconds: int = 3600) -> None:
    from quill.core.ipc import release_primary_instance, try_claim_primary_instance

    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if try_claim_primary_instance():
            release_primary_instance()
            return
        time.sleep(0.25)


if __name__ == "__main__":
    raise SystemExit(main())
