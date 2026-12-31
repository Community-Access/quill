"""GATE-BOXPARENT: controls in a ``wx.StaticBoxSizer`` are children of its box.

wxMSW prints "Element wxStaticText ... of wxStaticBoxSizer should be created as
child of its wxStaticBox and not of wxPanel" for each one that is not (Quill
Cast's Add Podcast window, 2026-12-26), and the window rather than the group
is then the control's parent.
"""

from __future__ import annotations

import textwrap

from quill.tools import static_box_parent_audit as audit


def _scan(source: str) -> list[audit.Finding]:
    return audit.scan_source(textwrap.dedent(source), "quill/ui/example.py")


def test_the_tree_has_no_new_site_and_cast_has_none() -> None:
    findings = audit.audit()
    assert audit.problems(findings, audit.load_baseline()) == []
    assert not [f for f in findings if f.path.startswith(audit.STRICT)]


def test_a_panel_child_in_a_box_is_found_directly_and_through_a_nested_sizer() -> None:
    findings = _scan(
        """
        def build(panel):
            box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Group")
            box.Add(wx.StaticText(panel, label="&Name:"), 0)
            row = wx.BoxSizer(wx.HORIZONTAL)
            ctrl = wx.TextCtrl(panel)
            row.Add(ctrl, 1)
            box.Add(row, 0)
        """
    )
    assert [f.key.rsplit("::", 1)[-1] for f in findings] == ["wx.StaticText", "ctrl"]


def test_box_parented_controls_pass() -> None:
    assert (
        _scan(
            """
            def build(panel):
                box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Group")
                parent = box.GetStaticBox()
                box.Add(wx.StaticText(parent, label="&Name:"), 0)
                row = wx.BoxSizer(wx.HORIZONTAL)
                row.Add(wx.Button(box.GetStaticBox(), label="Go"), 0)
                box.Add(row, 0)
                existing = wx.StaticBox(panel, label="Other")
                other = wx.StaticBoxSizer(existing, wx.VERTICAL)
                other.Add(wx.CheckBox(existing, label="On"), 0)
            """
        )
        == []
    )


def test_a_control_outside_any_box_is_not_a_finding() -> None:
    assert (
        _scan(
            """
            def build(panel):
                root = wx.BoxSizer(wx.VERTICAL)
                root.Add(wx.StaticText(panel, label="Plain"), 0)
            """
        )
        == []
    )


def test_a_helper_handed_the_box_sizer_is_followed() -> None:
    """Quill Cast's sync window (2026-12-31): its helper built on the dialog."""
    findings = _scan(
        """
        class Window:
            def build(self):
                shared = wx.StaticBoxSizer(wx.VERTICAL, self.dialog, "Group")
                shared.Add(wx.CheckBox(shared.GetStaticBox(), label="On"), 0)
                self._rules(shared)

            def _rules(self, sizer):
                row = wx.BoxSizer(wx.HORIZONTAL)
                row.Add(wx.Choice(self.dialog), 1)
                sizer.Add(row, 0)
        """
    )
    assert [f.key.split("::", 1)[1] for f in findings] == ["Window._rules::sizer::wx.Choice"]


def test_a_helper_that_builds_on_the_box_passes() -> None:
    assert (
        _scan(
            """
            class Window:
                def build(self):
                    group = wx.StaticBoxSizer(wx.VERTICAL, self.dialog, "Group")
                    box = group.GetStaticBox()
                    self._given(box, group)
                    self._asks(sizer=group)

                def _given(self, parent, sizer):
                    sizer.Add(wx.CheckBox(parent, label="On"), 0)

                def _asks(self, sizer):
                    sizer.Add(wx.CheckBox(sizer.GetStaticBox(), label="On"), 0)
            """
        )
        == []
    )


def test_a_control_a_helper_returns_is_checked() -> None:
    """QUILL's Open from Remote (2026-12-31): its two lists were on the panel."""
    source = """
        def build(self, panel):
            box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Saved sites")
            self.sites = create_list_box({parent}, label="Sites")
            box.Add(self.sites, 1)
        """
    assert [f.key.rsplit("::", 1)[-1] for f in _scan(source.format(parent="panel"))] == [
        "self.sites"
    ]
    assert _scan(source.format(parent="box.GetStaticBox()")) == []
