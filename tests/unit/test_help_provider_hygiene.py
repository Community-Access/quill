"""Restoring wx's installed help provider must never free it (PR CI, 2026-12-28).

**What crashed.** From 2026-12-28, PR CI's second pool on runner 1 lost an
xdist worker to ``Windows fatal exception: access violation`` in a different,
innocent test each time: ``test_window_state.py`` (a frame's ``Destroy`` and
``Yield``), ``test_wp_gravity_editor_dialogs.py`` and
``test_4702_c103_verbosity_access_keys.py`` (``SetHelpText`` and
``SafeYield``), ``test_player_panel_volume.py`` and ``test_studio_stream_call.py``
(``SetHelpText`` on a new button). Every faulting line was a help-text call or
a window destruction, which removes the window's help text -- both go through
wx's one global help provider.

**Why.** ``wx.HelpProvider.Set`` takes ownership of the provider it installs
and hands ownership of the one it replaces back to Python. Two native tests
added on 2026-12-27 (``test_guided_turn_review.py``, ``test_pr_repair_review.py``)
saved ``wx.HelpProvider.Get()`` and restored it with ``wx.HelpProvider.Set``
in a finalizer. Their own ``ensure_help_provider`` changed nothing (a provider
was already installed), so the "restore" was ``Set()`` of the installed
provider: it stayed installed and became Python-owned, and when the
finalizer's closure went, the provider was deleted under wx. It only crashed
when the provider had no other Python reference -- the plain
``SimpleHelpProvider`` ``test_weather_reading_fields.py`` installed, rather than
the quiet one ``quill.ui.app_context_help`` keeps alive -- which is why it took
the 2026-12-28 reshuffle of the sixteen-pool deal to put those files on one
worker: all five crashed workers had run the weather file and then one of the
two native tests, and the crash followed within seconds.

**The rule.** Tests change the provider only through
``tests.wx_session.set_help_provider``, which refuses to re-install the
installed provider and keeps every provider alive
(``tests/unit/test_wx_test_hygiene.py`` fails a raw ``wx.HelpProvider.Set``),
and the autouse ``_help_provider_stays_wxs`` check in ``tests/conftest.py``
fails the test that leaves the installed provider Python-owned.
"""

from __future__ import annotations

import pytest

from tests.wx_session import help_provider_problem, set_help_provider

wx = pytest.importorskip("wx")


def test_restoring_the_installed_provider_through_the_helper_keeps_it_wxs(
    wx_session_app,
) -> None:
    """What the two native tests' finalizer did, through the helper: a no-op."""
    original = wx.HelpProvider.Get()
    try:
        set_help_provider(wx.SimpleHelpProvider())  # what the weather test installed
        installed = wx.HelpProvider.Get()
        assert set_help_provider(installed) is installed  # nothing changes hands
        assert help_provider_problem(wx) == ""
        del installed
        frame = wx.Frame(None)
        button = wx.Button(frame)
        button.SetHelpText("still here")
        assert button.GetHelpText() == "still here"
        frame.Destroy()
    finally:
        set_help_provider(original)
    assert help_provider_problem(wx) == ""


def test_the_raw_restore_is_caught_and_cannot_free_the_provider(wx_session_app) -> None:
    """The exact pattern that crashed CI, done once on purpose.

    ``help_provider_problem`` names it and holds the provider for the rest of
    the process, so this test cannot crash the ones after it. Without that
    hold, the ``SetHelpText`` below is the access violation.
    """
    from wx import siplib

    # The pattern under test, so it is spelled through a name the
    # test_wx_test_hygiene scan does not flag. Nowhere else may do this.
    raw_set = wx.HelpProvider.Set
    original = wx.HelpProvider.Get()
    try:
        set_help_provider(wx.SimpleHelpProvider())
        previous_provider = wx.HelpProvider.Get()
        assert not siplib.ispyowned(previous_provider)
        raw_set(previous_provider)  # the old finalizer
        assert siplib.ispyowned(wx.HelpProvider.Get())  # installed, yet Python's to free
        assert "owned by Python" in help_provider_problem(wx)
        assert not siplib.ispyowned(wx.HelpProvider.Get())  # handed back to wx
        assert help_provider_problem(wx) == ""  # so the next test is not blamed
        del previous_provider
        frame = wx.Frame(None)
        button = wx.Button(frame)
        button.SetHelpText("survives")
        assert button.GetHelpText() == "survives"
        frame.Destroy()
    finally:
        set_help_provider(original)
    assert help_provider_problem(wx) == ""


def test_a_stand_in_wx_is_never_reported() -> None:
    """Tests that put a MagicMock in ``sys.modules["wx"]`` are not blamed.

    A mock answers every question with a truthy mock, ``ispyowned`` included;
    the first version of the check failed three such files in PR CI.
    """
    from unittest.mock import MagicMock

    assert help_provider_problem(MagicMock()) == ""
