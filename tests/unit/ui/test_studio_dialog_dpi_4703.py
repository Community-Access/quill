"""The Studio dialogs size their window and list columns in DIPs (#4703 R49).

``fixed_pixel_audit`` looks at ``size=`` and ``SetMinSize`` but not at the two
shapes these dialogs used: ``SetSize((min(760, available.width), ...))`` and an
``InsertColumn(..., width=width)`` fed by a literal tuple. This reads the source
of the five dialogs for exactly those shapes, so one cannot come back raw.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import quill.ui as ui_package
from quill.tools.fixed_pixel_audit import scan_source

_MODULES = (
    "studio_go_live",
    "studio_mixer",
    "studio_stream_call",
    "studio_capture_editor",
    "studio_demo_dialog",
)
_UI = Path(ui_package.__file__).parent


def _tree(name: str) -> tuple[str, ast.Module]:
    source = (_UI / f"{name}.py").read_text(encoding="utf-8")
    return source, ast.parse(source)


def _is_scaler(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    name = getattr(node.func, "id", "") or getattr(node.func, "attr", "")
    return name in {"dip", "dip_size", "FromDIP"}


def _has_raw_number(node: ast.AST) -> bool:
    """A literal int in *node* that is not inside dip()/dip_size()/FromDIP()."""
    if _is_scaler(node):
        return False
    if isinstance(node, ast.Constant):
        return isinstance(node.value, int) and not isinstance(node.value, bool)
    return any(_has_raw_number(child) for child in ast.iter_child_nodes(node))


@pytest.mark.parametrize("name", _MODULES)
def test_window_size_comes_from_dips(name: str) -> None:
    _source, tree = _tree(name)
    raw = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "SetSize"
        and any(_has_raw_number(arg) for arg in node.args)
    ]
    assert raw == [], f"{name}: SetSize with a raw pixel number at line(s) {raw}"


@pytest.mark.parametrize("name", _MODULES)
def test_list_column_widths_are_scaled(name: str) -> None:
    _source, tree = _tree(name)
    raw = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "InsertColumn"
        ):
            for keyword in node.keywords:
                if keyword.arg != "width":
                    continue
                scaled = isinstance(keyword.value, ast.Call) and (
                    getattr(keyword.value.func, "id", "") == "dip"
                    or getattr(keyword.value.func, "attr", "") == "FromDIP"
                )
                if not scaled:
                    raw.append(node.lineno)
    assert raw == [], f"{name}: InsertColumn width not scaled at line(s) {raw}"


@pytest.mark.parametrize("name", _MODULES)
def test_the_pixel_audit_stays_clean(name: str) -> None:
    source, _tree_ = _tree(name)
    assert scan_source(source, f"{name}.py") == []
