"""GATE-CTLLABEL's order and spin rules, held against the shapes they were written for.

QUILL Capture's spin boxes each spoke the previous field's caption under JAWS
(owner, 2026-12-14): every caption was built *after* its control by a label
helper, and ``set_spoken_name`` -- which the scan trusted -- never reaches a
``wx.SpinCtrl``'s edit. The scan called all of them fine. These tests are the
snippets that fooled it; ``test_control_label_order_msw.py`` is the measurement
that says the rules are right.
"""

from __future__ import annotations

from quill.tools.control_label_order import MISORDERED, SPIN_UNHEARD
from quill.tools.control_label_scan import (
    LABELLED,
    OFFENDING,
    SPOKEN,
    UNLABELLED,
    classify_source,
)

_HELPER = (
    "def _label(self, text, widget):\n"
    "    self.sizer.Add(wx.StaticText(self.page, label=text))\n"
    "    self.sizer.Add(widget)\n"
    "    return widget\n"
)
_SPEAKING_HELPER = (
    "def _label(self, text, widget):\n"
    "    self.sizer.Add(wx.StaticText(self.page, label=text))\n"
    "    set_spoken_name(widget, text)\n"
    "    return widget\n"
)


def statuses(source: str) -> list[str]:
    return [site.status for site in classify_source(source)]


def test_both_new_statuses_fail_the_build() -> None:
    assert {MISORDERED, SPIN_UNHEARD} <= OFFENDING


def test_a_control_handed_to_a_label_helper_was_built_before_its_caption() -> None:
    """Capture's shape before the fix: arguments are evaluated before the call."""
    source = _HELPER + (
        "def build(self):\n"
        "    self.a = self._label('A', wx.TextCtrl(self.page))\n"
        "    self.b = self._label('B', wx.Choice(self.page))\n"
    )
    assert statuses(source) == [MISORDERED, MISORDERED]


def test_a_control_built_earlier_and_handed_over_by_name_is_late_too() -> None:
    source = _HELPER + (
        "def build(self):\n    self.a = wx.TextCtrl(self.page)\n    self._label('A', self.a)\n"
    )
    assert statuses(source) == [MISORDERED]


def test_a_factory_runs_inside_the_helper_after_the_caption() -> None:
    """Capture's shape after the fix."""
    source = _HELPER + (
        "def build(self):\n"
        "    self.a = self._label('A', lambda page: wx.SpinCtrl(page))\n"
        "    self.b = self._label('B', lambda page: wx.SpinCtrl(page))\n"
    )
    assert statuses(source) == [LABELLED, LABELLED]


def test_a_helper_that_speaks_its_control_names_every_control_but_a_spin() -> None:
    source = _SPEAKING_HELPER + (
        "def build(self):\n"
        "    self.a = self._label('A', wx.TextCtrl(self.page))\n"
        "    self.b = self._label('B, percent', wx.SpinCtrl(self.page))\n"
    )
    assert statuses(source) == [SPOKEN, SPIN_UNHEARD]


def test_a_control_with_its_own_caption_may_still_be_handed_to_a_helper() -> None:
    """Cast's settings rows: caption, control, then a helper that adds a note."""
    source = _HELPER + (
        "def build(self):\n"
        "    label = wx.StaticText(self.page, label='Speed')\n"
        "    control = wx.SpinCtrl(self.page)\n"
        "    self._label('note', control)\n"
    )
    assert statuses(source) == [LABELLED]


def test_a_spoken_name_does_not_reach_a_spin_ctrl() -> None:
    source = (
        "def build(self):\n"
        "    self.box = wx.Choice(self.page)\n"
        "    self.spin = wx.SpinCtrl(self.page)\n"
        "    set_spoken_name(self.spin, 'Minutes')\n"
    )
    assert statuses(source) == [UNLABELLED, SPIN_UNHEARD]


def test_a_spin_ctrl_double_is_named_only_by_a_spoken_name() -> None:
    source = (
        "def build(self):\n"
        "    wx.StaticText(self.page, label='Speed')\n"
        "    self.a = wx.SpinCtrlDouble(self.page)\n"
        "    wx.StaticText(self.page, label='Pitch')\n"
        "    self.b = wx.SpinCtrlDouble(self.page)\n"
        "    set_spoken_name(self.b, 'Pitch, semitones')\n"
    )
    assert statuses(source) == [SPIN_UNHEARD, SPOKEN]


def test_studio_set_accessible_name_speaks_and_the_shared_one_does_not() -> None:
    studio = (
        "from quill.ui.audio_studio.pages_base import set_accessible_name\n"
        "def build(self):\n"
        "    self.a = wx.SpinCtrlDouble(self.page)\n"
        "    set_accessible_name(self.a, 'Tempo')\n"
    )
    shared = studio.replace("quill.ui.audio_studio.pages_base", "quill.ui.accessible_names")
    assert statuses(studio) == [SPOKEN]
    assert statuses(shared)[0] in OFFENDING


def test_a_caption_placed_beside_a_control_but_built_after_it_is_misordered() -> None:
    """Studio publish's Password: the caption a sighted reader sees is not the
    one Windows reads, which was the previous field's."""
    source = (
        "def build(self):\n"
        "    grid.Add(wx.StaticText(self, label='Host'))\n"
        "    self.host = wx.TextCtrl(self)\n"
        "    grid.Add(self.host)\n"
        "    self.password = wx.TextCtrl(self)\n"
        "    grid.Add(wx.StaticText(self, label='Password'))\n"
        "    grid.Add(self.password)\n"
    )
    assert statuses(source) == [LABELLED, MISORDERED]


def test_a_late_caption_is_harmless_to_a_plain_control_with_a_spoken_name() -> None:
    source = (
        "def build(self):\n"
        "    self.unit = wx.Choice(self)\n"
        "    set_spoken_name(self.unit, 'Unit')\n"
        "    row.Add(wx.StaticText(self, label='Unit'))\n"
        "    row.Add(self.unit)\n"
    )
    assert statuses(source) == [SPOKEN]


def test_a_name_rebound_to_another_window_is_not_mistaken_for_the_first() -> None:
    """Cast preferences: ``control`` is a Choice in one branch and a Button in
    the next; the Button's row must not be read as the Choice's."""
    source = (
        "def build(self, kind):\n"
        "    if kind:\n"
        "        grid.Add(wx.StaticText(self, label='Pick'))\n"
        "        control = wx.Choice(self)\n"
        "        grid.Add(control)\n"
        "    else:\n"
        "        grid.Add(wx.StaticText(self, label=''))\n"
        "        control = wx.Button(self, label='Go')\n"
        "        grid.Add(control)\n"
    )
    assert statuses(source) == [LABELLED]
