"""The wx.App itself can be constructed, which no other test checks.

Every other QUILL Lite test builds a stub window (``tests/unit/apps/conftest.py``)
because a real ``wx.App`` needs a display. That is the right trade for testing
commands -- and it left ``QuillLiteApp.__init__`` with no test at all, so on
2026-09-17 it could read ``self.settings`` at line 88 while ``OnInit`` set it at
line 121, and **QUILL Lite did not start**. The only thing that constructs the
real app is the live probe, which is run by hand.

This does not need a display: ``__init__`` is plain Python up to the
``super().__init__`` call, and what broke was in that plain Python. Checking the
attribute order is enough to catch the whole class of fault, which is a
constructor reaching for state a later phase sets.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

LITE = Path(__file__).resolve().parents[3] / "quill" / "apps" / "lite.py"
LITE_STARTUP = Path(__file__).resolve().parents[3] / "quill" / "apps" / "lite_startup.py"
LITE_WRAPPER = (
    Path(__file__).resolve().parents[3] / "standalone" / "quilllite" / "quill_lite" / "__init__.py"
)


def _assigned_and_read(method: str) -> tuple[set[str], set[str]]:
    """``(attributes assigned, attributes read)`` on ``self`` in *method*."""
    tree = ast.parse(LITE.read_text(encoding="utf-8"))
    node = next(
        n
        for cls in ast.walk(tree)
        if isinstance(cls, ast.ClassDef) and cls.name == "QuillLiteApp"
        for n in cls.body
        if isinstance(n, ast.FunctionDef) and n.name == method
    )
    assigned: set[str] = set()
    read: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
            if sub.value.id != "self":
                continue
            (assigned if isinstance(sub.ctx, ast.Store) else read).add(sub.attr)
    return assigned, read


def test_init_never_reads_state_that_oninit_sets() -> None:
    """The fault that stopped QUILL Lite starting, in one assertion.

    ``__init__`` runs before ``OnInit``. An attribute read in the first and
    assigned only in the second is an AttributeError on launch -- and
    ``getattr(self.settings, "x", default)`` does not protect it, because the
    default covers a missing *field*, not a missing ``self.settings``.
    """
    init_assigned, init_read = _assigned_and_read("__init__")
    oninit_assigned, _ = _assigned_and_read("OnInit")

    too_early = sorted((init_read & oninit_assigned) - init_assigned)
    assert too_early == [], (
        f"__init__ reads {too_early}, which OnInit sets later -- QUILL Lite will "
        "raise AttributeError before its first window appears"
    )


def test_settings_is_one_of_the_attributes_oninit_owns() -> None:
    """Guards the guard: if settings ever moved into __init__ the test above
    would pass for the wrong reason, having nothing left to compare."""
    oninit_assigned, _ = _assigned_and_read("OnInit")
    assert "settings" in oninit_assigned


def test_optional_startup_work_waits_for_the_editor() -> None:
    """Audio and service startup must not hold the first window hostage."""
    lite_source = LITE.read_text(encoding="utf-8")
    startup_source = LITE_STARTUP.read_text(encoding="utf-8")
    tree = ast.parse(lite_source)
    methods = {
        n.name: ast.get_source_segment(lite_source, n) or ""
        for cls in ast.walk(tree)
        if isinstance(cls, ast.ClassDef) and cls.name == "QuillLiteApp"
        for n in cls.body
        if isinstance(n, ast.FunctionDef)
    }
    oninit = methods["OnInit"]
    startup_tree = ast.parse(startup_source)
    finish = next(
        ast.get_source_segment(startup_source, node) or ""
        for cls in ast.walk(startup_tree)
        if isinstance(cls, ast.ClassDef) and cls.name == "LiteStartupMixin"
        for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name == "_finish_startup"
    )
    assert "init_app_sound" not in oninit
    assert "_load_optional_stores" not in oninit
    assert "_ensure_print_settings" not in oninit
    assert "claim_instance_marker" not in oninit.split("starting_up = False", 1)[0]
    assert "application sounds" in finish
    assert "_ensure_print_settings" in finish
    assert "_start_family_prompt_migration" in finish
    assert "_resume_scribe_queue" in finish


def test_print_settings_are_built_lazily_and_retry_after_a_failed_first_attempt(
    monkeypatch,
) -> None:
    from quill.apps import lite_printing
    from quill.apps.lite import QuillLiteApp

    made: list[object] = []
    settings = object()
    first = True

    def build(found):
        nonlocal first
        if first:
            first = False
            raise RuntimeError("printer probe unavailable")
        marker = object()
        made.append((found, marker))
        return marker

    monkeypatch.setattr(lite_printing, "PrintSettings", build)
    app = SimpleNamespace(print_settings=None, settings=settings)

    with pytest.raises(RuntimeError):
        QuillLiteApp._ensure_print_settings(app)
    created = QuillLiteApp._ensure_print_settings(app)

    assert made == [(settings, created)]
    assert app.print_settings is created


def test_portable_wrapper_enables_fatal_stack_capture_before_importing_lite() -> None:
    source = LITE_WRAPPER.read_text(encoding="utf-8")
    assert source.index("_enable_launch_fault_handler()") < source.index(
        "from quill.apps.lite import main as run"
    )


def test_lite_import_defers_the_network_stack() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import quill.apps.lite, sys; print('quill.core.net' in sys.modules)",
        ],
        cwd=Path(__file__).resolve().parents[3],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    assert result.stdout.strip().endswith("False"), result.stderr


def test_saved_scribe_work_resumes_only_after_feature_check(monkeypatch) -> None:
    from quill.apps import lite_window_scribe
    from quill.apps.lite import QuillLiteApp
    from quill.ui import scribe_controller

    started = []
    host = object()
    monkeypatch.setattr(lite_window_scribe, "LiteScribeHost", lambda _app: host)
    monkeypatch.setattr(
        scribe_controller,
        "controller_for",
        lambda found: SimpleNamespace(start_if_jobs_waiting=lambda: started.append(found is host)),
    )
    app = SimpleNamespace(shutting_down=False, feature_enabled=lambda _area: True)
    QuillLiteApp._resume_scribe_queue(app)
    assert started == [True]
    app.feature_enabled = lambda _area: False
    QuillLiteApp._resume_scribe_queue(app)
    assert started == [True]


def test_startup_resume_and_windows_share_one_scribe_controller(monkeypatch) -> None:
    """One controller for Lite's one queue: startup used to make a throwaway
    host, and with it a second controller and service keyed by its id()."""
    from quill.apps import lite_window_scribe
    from quill.apps.lite import QuillLiteApp
    from quill.ui import scribe_controller

    made = []
    monkeypatch.setattr(
        lite_window_scribe, "LiteScribeHost", lambda _app: made.append(object()) or made[-1]
    )
    controllers = {}
    monkeypatch.setattr(
        scribe_controller,
        "controller_for",
        lambda host: controllers.setdefault(
            id(host), SimpleNamespace(start_if_jobs_waiting=lambda: None)
        ),
    )
    app = SimpleNamespace(shutting_down=False, feature_enabled=lambda _area: True)
    QuillLiteApp._resume_scribe_queue(app)
    window = SimpleNamespace(app=app)
    from_window = lite_window_scribe.DocumentScribeMixin._scribe(window)
    assert len(made) == 1
    assert from_window is controllers[id(made[0])]


def test_stop_background_sources_is_idempotent() -> None:
    from quill.apps.lite import QuillLiteApp

    stopped = []
    app = SimpleNamespace(shutting_down=False)
    app._inbox_timer = SimpleNamespace(Stop=lambda: stopped.append(app.shutting_down))
    app.stop_background_sources = lambda: QuillLiteApp.stop_background_sources(app)
    app.stop_background_sources()
    assert QuillLiteApp.OnExit(app) == 0
    assert stopped == [True]
    assert app._inbox_timer is None


def test_shutdown_leaves_pending_inbox_request_on_disk(monkeypatch, tmp_path) -> None:
    from quill.apps.lite import QuillLiteApp
    from quill.core.lite import inbox

    assert inbox.post_request([tmp_path / "requested.txt"], None, directory=tmp_path)
    read_requests = inbox.read_requests
    monkeypatch.setattr(inbox, "read_requests", lambda: read_requests(tmp_path))
    QuillLiteApp._poll_inbox(SimpleNamespace(shutting_down=True), None)
    assert len(list(tmp_path.glob("*.req"))) == 1


def test_shutdown_during_inbox_processing_preserves_later_requests(monkeypatch) -> None:
    from quill.apps.lite import QuillLiteApp
    from quill.core.lite import inbox

    app = _inbox_app()
    app.new_window = lambda _mode: setattr(app, "shutting_down", True)
    returned = []
    asked = ["NEW", "later.txt", "SCRIBE:C:\\sent\\report.pdf", "NEW:rich"]
    monkeypatch.setattr(inbox, "read_requests", lambda: list(asked))
    monkeypatch.setattr(inbox, "return_requests", lambda lines: returned.append(lines))
    QuillLiteApp._poll_inbox(app, None)
    # Every line not yet answered, in order and exactly as it was written
    # (#4714 row 8): a Scribe request stays a Scribe request.
    assert returned == [asked[1:]]


def _inbox_app() -> SimpleNamespace:
    from quill.apps.lite import QuillLiteApp

    app = SimpleNamespace(shutting_down=False, settings=SimpleNamespace(default_mode="plain"))
    app._answer_request = lambda line: QuillLiteApp._answer_request(app, line)
    return app


def test_requests_returned_at_shutdown_are_read_by_the_next_launch(monkeypatch, tmp_path) -> None:
    from quill.apps.lite import QuillLiteApp
    from quill.core.lite import inbox

    first = tmp_path / "first.txt"
    assert inbox.post_request([first, tmp_path / "second.txt"], "rich", directory=tmp_path)
    read_requests, return_requests = inbox.read_requests, inbox.return_requests
    monkeypatch.setattr(inbox, "read_requests", lambda: read_requests(tmp_path))
    monkeypatch.setattr(
        inbox, "return_requests", lambda lines: return_requests(lines, directory=tmp_path)
    )
    app = _inbox_app()
    opened = []
    app.open_path = lambda path: (opened.append(path), setattr(app, "shutting_down", True))
    QuillLiteApp._poll_inbox(app, None)
    assert opened == [first.resolve()]

    assert read_requests(tmp_path) == [str((tmp_path / "second.txt").resolve()), "NEW:rich"]
    assert read_requests(tmp_path) == []  # once, as ever


def test_a_request_that_raises_does_not_take_the_ones_behind_it(monkeypatch) -> None:
    from quill.apps.lite import QuillLiteApp
    from quill.core.lite import inbox

    app = _inbox_app()
    opened = []

    def open_path(path):
        if path.name == "broken.txt":
            raise RuntimeError("the window could not be made")
        opened.append(path.name)

    app.open_path = open_path
    app.new_window = lambda mode: opened.append(f"new {mode}")
    monkeypatch.setattr(inbox, "read_requests", lambda: ["broken.txt", "fine.txt", "NEW"])
    QuillLiteApp._poll_inbox(app, None)
    assert opened == ["fine.txt", "new plain"]


@pytest.mark.parametrize("can_veto,consent", [(True, False), (True, True), (False, False)])
def test_shell_close_stops_app_sources_only_after_consent(monkeypatch, can_veto, consent) -> None:
    from quill.apps.lite_shell import QuillLiteShell

    calls = []
    child = SimpleNamespace(
        modified=True,
        confirm_discard=lambda: consent,
        stop_timers=lambda: calls.append("child"),
        remember_document_memory=lambda: calls.append("place"),
        _discard_slot=lambda: calls.append("discard"),
    )
    app = SimpleNamespace(
        frames=[child],
        remember_session=lambda: calls.append("session"),
        stop_background_sources=lambda: calls.append("app"),
    )
    shell = SimpleNamespace(app=app, Destroy=lambda: calls.append("destroy"))
    event = SimpleNamespace(CanVeto=lambda: can_veto, Veto=lambda: calls.append("veto"))
    monkeypatch.setattr("quill.ui.sound_manager.post_sound_and_wait", lambda *_args: None)
    QuillLiteShell._on_close(shell, event)
    # "place" (FUX-01): each document's cursor, which the shell's Destroy would
    # otherwise take down without the window's own close ever writing it --
    # including the close Windows sends at sign-out, which cannot be vetoed.
    after = ["place", "session", "app", "child", "destroy"]
    if can_veto and not consent:
        expected = ["veto"]
    elif can_veto:
        # Answered for (saved, or No): the saved-aside copy goes, so the next
        # start does not offer back text the user chose not to keep.
        expected = ["discard", *after]
    else:
        # A close Windows forced: nobody was asked, so the copy is kept.
        expected = after
    assert calls == expected


def test_the_editor_is_built_with_quills_two_braille_settings(monkeypatch) -> None:
    """No border and system-edit emulation, as QUILL's editor has by default."""
    import inspect

    from quill.apps import lite_window
    from quill.ui import richedit_document_surface as surface_mod

    assert "create_braille_ready_document(" in inspect.getsource(lite_window.DocumentFrame)
    made = {}

    class Control:
        def __init__(self, parent, style=0):
            made["style"] = style

    class Wrapper:
        def __init__(self, surface, mode):
            made["calls"] = []

        def set_emulate_system_edit(self, enabled):
            made["calls"].append(("emulate", enabled))

        def set_text_mode(self, mode):
            made["calls"].append(("mode", mode))

    wx_like = SimpleNamespace(
        TextCtrl=Control, TE_RICH2=0x8000, TE_NOHIDESEL=0x100, BORDER_NONE=0x200000
    )
    monkeypatch.setattr(surface_mod, "RichEditDocument", Wrapper)
    surface_mod.create_braille_ready_document(wx_like, None, 0x20, "plain")
    assert made["style"] & wx_like.BORDER_NONE
    # Emulation first: the style is set-once, so it goes on before the mode.
    assert made["calls"] == [("emulate", True), ("mode", "plain")]
