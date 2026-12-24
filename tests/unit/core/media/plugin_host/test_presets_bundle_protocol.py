"""Presets on disk, the VST3 bundle resolver, and the wire format."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.media.plugin_host import ENV_FLAG, plugin_host_enabled, protocol
from quill.core.media.plugin_host.bundle import resolve_vst3_binary
from quill.core.media.plugin_host.errors import PluginBundleError, PluginPresetError, ProtocolError
from quill.core.media.plugin_host.presets import (
    PluginPreset,
    list_presets,
    load_preset,
    preset_filename,
    save_preset,
)

# -- presets -------------------------------------------------------------


def test_preset_round_trips_values_and_state(tmp_path: Path) -> None:
    preset = PluginPreset(
        "Tame the S sounds", "TDR Nova", {"gain": 0.25, "active": 1.0}, b"\x00\x01state"
    )
    path = save_preset(tmp_path, preset)
    assert path.parent.name == "TDR Nova"
    assert load_preset(path) == preset


def test_list_presets_sorts_and_skips_damaged_files(tmp_path: Path) -> None:
    save_preset(tmp_path, PluginPreset("b quiet", "Nova", {"x": 0.1}))
    save_preset(tmp_path, PluginPreset("A loud", "Nova", {"x": 0.9}))
    (tmp_path / "Nova" / "broken.json").write_text("{not json", encoding="utf-8")
    assert [p.name for p in list_presets(tmp_path, "Nova")] == ["A loud", "b quiet"]
    assert list_presets(tmp_path, "Other") == []


@pytest.mark.parametrize(
    "content",
    [
        {"schema": "something-else"},
        {"schema": "quill.player.plugin-preset/1", "name": "x", "plugin": "p"},
        {
            "schema": "quill.player.plugin-preset/1",
            "name": "x",
            "plugin": "p",
            "values": {"a": "loud"},
        },
        {
            "schema": "quill.player.plugin-preset/1",
            "name": "x",
            "plugin": "p",
            "values": {},
            "state": "!!",
        },
    ],
)
def test_load_preset_refuses_what_it_cannot_trust(
    tmp_path: Path, content: dict[str, object]
) -> None:
    path = tmp_path / "p.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(PluginPresetError):
        load_preset(path)


def test_values_are_clamped_on_load(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text(
        json.dumps({
            "schema": "quill.player.plugin-preset/1",
            "name": "x",
            "plugin": "p",
            "values": {"a": 7},
        }),
        encoding="utf-8",
    )
    assert load_preset(path).values == {"a": 1.0}


def test_preset_needs_a_name(tmp_path: Path) -> None:
    with pytest.raises(PluginPresetError):
        save_preset(tmp_path, PluginPreset("  ", "Nova"))


def test_preset_filenames_are_windows_safe() -> None:
    assert preset_filename('Hall: big / "wet"') == "Hall_ big _ _wet_.json"
    assert preset_filename("CON") == "_CON.json"
    assert preset_filename("...") == "Preset.json"


# -- bundle --------------------------------------------------------------


def test_bundle_folder_resolves_to_its_64_bit_binary(tmp_path: Path) -> None:
    bundle = tmp_path / "Dragonfly Room Reverb.vst3"
    arch = bundle / "Contents" / "x86_64-win"
    arch.mkdir(parents=True)
    (arch / "Dragonfly Room Reverb.vst3").write_bytes(b"MZ")
    assert resolve_vst3_binary(bundle) == arch / "Dragonfly Room Reverb.vst3"


def test_single_file_plugin_is_used_as_is(tmp_path: Path) -> None:
    binary = tmp_path / "TDR Nova.vst3"
    binary.write_bytes(b"MZ")
    assert resolve_vst3_binary(binary) == binary


def test_bundle_with_a_differently_named_binary(tmp_path: Path) -> None:
    arch = tmp_path / "A.vst3" / "Contents" / "x86_64-win"
    arch.mkdir(parents=True)
    (arch / "B.vst3").write_bytes(b"MZ")
    assert resolve_vst3_binary(tmp_path / "A.vst3").name == "B.vst3"


def test_32_bit_only_bundle_says_so(tmp_path: Path) -> None:
    (tmp_path / "Old.vst3" / "Contents" / "x86-win").mkdir(parents=True)
    with pytest.raises(PluginBundleError, match="32-bit"):
        resolve_vst3_binary(tmp_path / "Old.vst3")


@pytest.mark.parametrize("name", ["plugin.dll", "missing.vst3"])
def test_not_a_plugin(tmp_path: Path, name: str) -> None:
    with pytest.raises(PluginBundleError):
        resolve_vst3_binary(tmp_path / name)


# -- protocol and the switch -----------------------------------------------


def test_protocol_round_trip_is_one_line() -> None:
    line = protocol.encode({"cmd": "param", "id": 3, "name": "a\nb", "value": 0.5})
    assert line.count(b"\n") == 1
    assert protocol.decode(line) == {"cmd": "param", "id": 3, "name": "a\nb", "value": 0.5}


@pytest.mark.parametrize("line", [b"nope", b"[1]", b'{"cmd": "format_disk"}', b'{"ev": "pwned"}'])
def test_protocol_refuses_unknown_messages(line: bytes) -> None:
    with pytest.raises(ProtocolError):
        protocol.decode(line)


def test_protocol_never_sends_nan() -> None:
    with pytest.raises(ValueError):
        protocol.encode({"ev": "pos", "t": float("nan")})


def test_the_host_is_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_FLAG, raising=False)
    assert not plugin_host_enabled()
    monkeypatch.setenv(ENV_FLAG, "1")
    assert plugin_host_enabled()
