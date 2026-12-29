"""One ``wx.App`` per test process, and one sanctioned way to patch ``wx.CallAfter``.

**The App.** Two hundred and thirty test files used to build their own
``wx.App()`` -- per test, per module, or inline -- and many destroyed it in
teardown. wx supports one App per process. Whether a file met an App another
file had already destroyed (its Python object alive, its C++ half gone: "The
wx.App object must be created first!") was decided by which files shared a
pytest-xdist worker, so adding an unrelated file could fail an old one; it
did, on 2026-09-12 (``tests/unit/apps/conftest.py`` ``wx_app`` has the story).
:func:`shared_wx_app` hands every caller the same live App and never lets a
test destroy it: ``Destroy()`` on it is a no-op, so the old teardown lines are
harmless and every test's meaning ("I need an App") is unchanged. The
``wx_session_app`` fixture in ``tests/conftest.py`` is the fixture form.

**CallAfter.** Replacing ``wx.CallAfter`` replaces it for the whole process --
every module that did ``import wx`` sees the same attribute, and so does any
background thread still running from an earlier test. :func:`patch_call_after`
is the one place that does it: always through the test's own ``monkeypatch``
(so it is undone at teardown, never left behind), always on the real ``wx``
module (patching ``some_module.wx`` is the same object, written in a way a
reader cannot see is global), and it records every call it intercepted. The
``wx_call_after`` fixture is the fixture form.

**The help provider.** ``wx.HelpProvider.Set`` takes ownership of the new
provider and hands ownership of the one it replaces back to Python, so the
returned object is deleted with its last Python reference. Restoring the
provider that is *already* installed -- ``previous = wx.HelpProvider.Get()``,
then ``wx.HelpProvider.Set(previous)`` in teardown -- therefore leaves wx's
global provider owned by a Python wrapper; when that wrapper went, the
provider was freed while still installed, and the next ``SetHelpText`` or
window destruction anywhere in the worker was an access violation. That was
PR CI's "worker crashed" in the second pool of shard 1 from 2026-12-28 on, in
five different innocent tests (``tests/unit/test_help_provider_hygiene.py``
has the evidence). :func:`set_help_provider` is the one way a test changes
it, and the autouse check in ``tests/conftest.py`` fails the test that leaves
an installed provider Python-owned.

``tests/unit/test_wx_test_hygiene.py`` fails when a test file builds its own
App or patches ``CallAfter`` any other way. Imports wx lazily, so importing
this module never fails collection where wx is absent.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = [
    "CallAfterCapture",
    "help_provider_problem",
    "patch_call_after",
    "set_help_provider",
    "shared_wx_app",
]

_APP: Any = None


def _alive(app: Any) -> bool:
    try:
        app.GetAppName()  # raises once the C++ peer is gone
    except Exception:  # noqa: BLE001 - any failure means "not usable"
        return False
    return True


def shared_wx_app() -> Any:
    """The process's one live ``wx.App``, created on first use.

    An App somebody else made (a test of a real app class) is returned while
    it lives; otherwise the session App is (re)built. Its ``Destroy`` does
    nothing: the App outlives every test.
    """
    global _APP
    import wx

    current = wx.GetApp()
    if current is not None and _alive(current):
        _KEEP.append(current)
        _help_provider(wx)
        return current

    class _SessionApp(wx.App):
        """The test process's App. Tests may call Destroy; it stays."""

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            return None

    _APP = _SessionApp(False)
    _KEEP.append(_APP)
    _help_provider(wx)
    return _APP


def _help_provider(wx: Any) -> None:
    """Install the help provider QUILL and QUILL Lite install at startup.

    Without one ``SetHelpText`` stores nothing, so a test asserting help text
    passed only when an earlier test in the same worker had installed it --
    which the sixteen-pool CI split exposed (2026-12-27). Idempotent, and it
    puts the provider back for a test that an earlier one left without.
    """
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)


#: Every App handed out, held for the life of the process. A wx.App's C++
#: destructor clears wx's one global App pointer -- even when a *newer* App
#: has taken it. So an older App whose last Python reference went (replaced
#: here after a test built its own App and destroyed it) was collected later
#: and took the live App with it: "The wx.App object must be created first!"
#: in whichever test came next (CI shard 4, 2026-10-17). Never collected,
#: never able to do that.
_KEEP: list[Any] = []


#: Every help provider a test installed or replaced, held for the life of the
#: process, so none can be deleted while wx might still be pointing at it.
_HELP_PROVIDERS: list[Any] = []


def _address(obj: Any) -> int:
    from wx import siplib

    return int(siplib.unwrapinstance(obj))


def set_help_provider(provider: Any) -> Any:
    """Install *provider* as wx's help provider; return the one it replaced.

    The only sanctioned way for a test to change it. Installing the provider
    that is already installed does nothing (``wx.HelpProvider.Set`` would hand
    its ownership back to Python while leaving it installed), and every
    provider passed in or handed back is kept alive for the whole process.
    *provider* may be ``None``, which leaves no provider installed.
    """
    import wx

    current = wx.HelpProvider.Get()
    if provider is not None and current is not None and _address(provider) == _address(current):
        return current
    if provider is not None:
        _HELP_PROVIDERS.append(provider)
    previous = wx.HelpProvider.Set(provider)
    if previous is not None:
        _HELP_PROVIDERS.append(previous)
    return previous


def help_provider_problem(wx: Any) -> str:
    """Why the installed help provider is about to be freed under wx, or "".

    An installed provider must belong to wx. One that belongs to Python is
    deleted with its last Python reference while wx still points at it. A
    provider found that way is held here for the rest of the process and
    handed back to wx, so the test that caused it fails by name and the ones
    after it neither crash nor report it again.
    """
    import sys

    get = getattr(getattr(wx, "HelpProvider", None), "Get", None)
    siplib = getattr(wx, "siplib", None) or sys.modules.get("wx.siplib")
    if not callable(get) or siplib is None:
        return ""
    current = get()
    if current is None or siplib.ispyowned(current) is not True:
        return ""
    _HELP_PROVIDERS.append(current)
    # Give it back to wx, so the one test that did this fails and the tests
    # after it in the worker do not each report it again.
    siplib.transferto(current, None)
    return (
        "the installed wx.HelpProvider is owned by Python, so it will be freed while "
        "wx still uses it (the next SetHelpText or window destruction crashes the "
        "worker). wx.HelpProvider.Set hands ownership of the provider it replaces "
        "back to Python: never Set() the provider that is already installed. Use "
        "tests.wx_session.set_help_provider."
    )


class CallAfterCapture:
    """What a patched ``wx.CallAfter`` received during one test."""

    def __init__(self) -> None:
        self.calls: list[tuple[Callable[..., Any], tuple[Any, ...], dict[str, Any]]] = []

    def __len__(self) -> int:
        return len(self.calls)


def patch_call_after(
    monkeypatch: Any,
    replacement: Callable[..., Any] | None = None,
) -> CallAfterCapture:
    """Replace ``wx.CallAfter`` for the rest of this test only.

    *replacement* receives exactly what ``CallAfter`` would; ``None`` runs the
    callback at once, inline, which is what most tests want. Returns a
    :class:`CallAfterCapture` listing every call, whatever *replacement* did.
    """
    import wx

    capture = CallAfterCapture()
    run = replacement if replacement is not None else (lambda fn, *a, **k: fn(*a, **k))

    def call_after(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        capture.calls.append((fn, args, kwargs))
        return run(fn, *args, **kwargs)

    monkeypatch.setattr(wx, "CallAfter", call_after)
    return capture
