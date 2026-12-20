"""Named remote-receiver preset persistence tests."""

from decimal import Decimal
from pathlib import Path

from quill.core.radio.receiver_presets import (
    StoredReceiverPreset,
    load_presets,
    save_preset,
)


def test_receiver_preset_round_trip_and_replace(tmp_path: Path) -> None:
    preset = StoredReceiverPreset(
        receiver_identity="https://kiwi.example/",
        name="Evening shortwave",
        frequency_mhz=Decimal("7.100"),
        mode="USB",
        filter_hz=2800,
    )
    assert save_preset(tmp_path, preset)
    assert load_presets(tmp_path) == (preset,)
    replacement = StoredReceiverPreset(
        receiver_identity=preset.receiver_identity,
        name=preset.name,
        frequency_mhz=Decimal("7.200"),
        mode="LSB",
        filter_hz=2400,
    )
    assert save_preset(tmp_path, replacement)
    assert load_presets(tmp_path) == (replacement,)
