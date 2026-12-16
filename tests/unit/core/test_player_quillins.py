"""Player plugins cannot turn a playlist, handler name or filter reply into code."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.core.quillins.loader import InstalledExtension
from quill.core.quillins.model import APP_IDS, CAPABILITIES
from quill.core.quillins.player import KINDS, RESULT_KEY, checked_filter
from quill.core.quillins.validation import parse_manifest, validate_manifest
from tests.unit.core.test_quillins_app_host_part3 import _make_host, _patch

GOOD = "highpass=f=30,equalizer=f=3000:t=q:w=1.2:g=4"


def _manifest(kind="effect"):
    return {
        "schema": "quill.extension/1",
        "id": "org.example.demo",
        "name": "Demo",
        "version": "1.0.0",
        "targets": ["player"],
        "main": "extension.py",
        "capabilities": [f"player.{kind}", "storage"],
        "contributes": {
            "player": [
                {
                    "id": "ext.org.example.demo.listen",
                    "kind": kind,
                    "handler": "listen",
                    "display_name": "Listen",
                    "description": "A local example.",
                }
            ]
        },
    }


def test_schema_and_hosts_agree():
    path = Path(__file__).resolve().parents[3] / "quill/core/schemas/extension.json"
    fields = json.loads(path.read_text(encoding="utf-8"))["properties"]
    assert set(fields["targets"]["items"]["enum"]) == APP_IDS
    assert set(fields["capabilities"]["items"]["enum"]) == CAPABILITIES
    props = fields["contributes"]["properties"]["player"]["items"]["properties"]
    assert set(props["kind"]["enum"]) == KINDS.keys()


@pytest.mark.parametrize("kind", KINDS)
def test_declared_capability_only(kind):
    raw = _manifest(kind)
    assert not validate_manifest(raw)
    assert parse_manifest(raw).contributes.player[0].capability == f"player.{kind}"
    for key in ("main", "capabilities", "targets", "contributes"):
        assert validate_manifest({k: v for k, v in raw.items() if k != key})
    for caps in (["storage"], ["player." + kind], ["storage", "player.effect", "player.source"]):
        assert validate_manifest(dict(raw, capabilities=caps))


@pytest.mark.parametrize(
    "change",
    [
        {"id": "ext.unrelated.command"},
        {"id": "ext.org.example.demo.bad\n"},
        {"id": 1},
        {"kind": []},
        {"kind": "output"},
        {"handler": "a.b"},
        {"handler": ""},
        {"handler": "listen()"},
        {"display_name": "Save\tCtrl+S"},
        {"description": "\u202ehidden"},
        {"filter": GOOD},
        {},
    ],
)
def test_malformed_or_duplicate_row(change):
    data = _manifest()
    rows = data["contributes"]["player"]
    rows.append(dict(rows[0], **change))
    assert validate_manifest(data)


@pytest.mark.parametrize(
    "fragment",
    [
        "amovie=a.wav",
        "movie=https://example.org/a",
        GOOD + ";amovie=a",
        GOOD + "[out]",
        GOOD + ",asendcmd=help",
        "highpass=f=30\n",
        "highpass=f=30:f=30",
        "highpass=f=nan",
        "highpass=f=1e3",
        "highpass=f=501",
        "highpass=f=-1",
        "highpass=f=0x50",
        r"highpass=f=30\,amovie=a",
        "highpass=f=30:mode=1",
        "equalizer=f=100:t=q:w=2:g=13",
        "equalizer=f=100:t=q:w=2",
        "equalizer=f=100:w=2:g=2",
        "highpass=f=30," * 8 + "highpass=f=40",
        "anull",
        "",
        "0" * 1025,
    ],
)
def test_native_filter_boundary(fragment):
    assert not checked_filter(fragment)


def _active(monkeypatch, tmp_path, *, grants=None, kind="effect", app="player", safe=False):
    manifest = parse_manifest(_manifest(kind))
    entry = InstalledExtension(
        id=manifest.id,
        directory=tmp_path,
        manifest=manifest,
        enabled=True,
        granted_capabilities=manifest.capabilities if grants is None else grants,
    )
    _patch(monkeypatch, [manifest], [entry])
    host = _make_host(app, safe_mode=safe)
    host.load()
    return host


@pytest.mark.parametrize(
    "options",
    [
        {"safe": True},
        {"grants": ("storage",)},
        {"grants": ("player.effect",)},
        {"grants": ("player.command", "storage")},
        {"app": "studio"},
    ],
)
def test_grants_target_and_safe_mode(monkeypatch, tmp_path, options):
    assert not _active(monkeypatch, tmp_path, **options).player_entries()


@pytest.mark.parametrize("kind", KINDS)
def test_through_worker_dispatch(monkeypatch, tmp_path, kind):
    host = _active(monkeypatch, tmp_path, kind=kind)
    (row,) = host.player_entries()
    run = Mock(return_value=GOOD)
    monkeypatch.setattr(host, "_invoke_result_handler", run)
    data = {"title": "Sample"}
    assert not host.run_player_entry(replace(row, handler="other"), data)
    run.assert_not_called()
    assert host.run_player_entry(row, data) == GOOD
    assert run.call_args.args[1:] == (
        tmp_path,
        "listen",
        {} if kind == "effect" else data,
        RESULT_KEY,
    )
    run.return_value = "amovie=file"
    if kind == "effect":
        assert not host.run_player_entry(row, data)
    run.return_value = "x" * 65537
    assert not host.run_player_entry(row, data)

    def unload(*args):
        host.shutdown()
        return GOOD

    run.side_effect = unload
    assert not host.run_player_entry(row, data)
    assert not host.player_entries()
    assert not host.run_player_entry(row, data)
