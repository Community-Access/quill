"""The hand-over to Quill Converter's queue for Process with Auphonic (#2189, #4014).

Pure: the launcher and the beta switch are fakes, no app is started and no
network is touched. The hand-over only ever starts Quill Converter with files
as arguments; it has no Auphonic client call to make.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from quill.core import auphonic_handoff as handoff
from quill.core import converter_settings
from quill.core.app_keymaps import APP_KEYMAPS


class _Launcher:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def __call__(self, app_key: str, *, extra_args: tuple[str, ...]) -> bool:
        self.calls.append((app_key, extra_args))
        return self.ok


def _file(folder: Path, name: str) -> Path:
    path = folder / name
    path.write_bytes(b"\x00" * 16)
    return path


def test_one_finished_file_is_queued_and_the_sentence_says_nothing_was_uploaded(
    tmp_path: Path,
) -> None:
    launch = _Launcher()
    mix = _file(tmp_path, "Final mix.wav")
    result = handoff.hand_to_converter([mix], safe_mode=False, beta=lambda: True, launch=launch)
    assert result.sent
    assert launch.calls == [("converter", (str(mix.resolve()),))]
    assert "Final mix.wav" in result.message
    assert "Nothing has been uploaded" in result.message
    assert "asks before every upload" in result.message


def test_several_files_arrive_in_the_order_given_for_a_multitrack_production(
    tmp_path: Path,
) -> None:
    launch = _Launcher()
    tracks = [_file(tmp_path, name) for name in ("Host.flac", "Guest.flac", "Music.mp3")]
    result = handoff.hand_to_converter(tracks, safe_mode=False, beta=lambda: True, launch=launch)
    assert result.sent
    assert launch.calls == [("converter", tuple(str(p.resolve()) for p in tracks))]
    assert result.files == tuple(p.resolve() for p in tracks)
    assert "3 files" in result.message
    assert "track order" in result.message


def test_safe_mode_declines_before_anything_is_started(tmp_path: Path) -> None:
    launch = _Launcher()
    result = handoff.hand_to_converter(
        [_file(tmp_path, "a.mp3")], safe_mode=True, beta=lambda: True, launch=launch
    )
    assert not result.sent
    assert result.message == handoff.SAFE_MODE
    assert launch.calls == []


def test_beta_off_declines_and_says_how_to_turn_it_on_in_one_sentence(tmp_path: Path) -> None:
    launch = _Launcher()
    result = handoff.hand_to_converter(
        [_file(tmp_path, "a.mp3")], safe_mode=False, beta=lambda: False, launch=launch
    )
    assert not result.sent
    assert launch.calls == []
    assert result.message == handoff.BETA_OFF
    assert "Auphonic (beta)" in result.message and "Preferences" in result.message
    assert result.message.count(".") == 1 and result.message.endswith(".")


@pytest.mark.parametrize("name", ["notes.txt", "capture.mka", "noending"])
def test_a_kind_auphonic_does_not_take_is_refused_by_name(tmp_path: Path, name: str) -> None:
    launch = _Launcher()
    result = handoff.hand_to_converter(
        [_file(tmp_path, name)], safe_mode=False, beta=lambda: True, launch=launch
    )
    assert not result.sent and launch.calls == []
    assert name in result.message and "was not sent" in result.message


def test_one_missing_file_stops_the_whole_set(tmp_path: Path) -> None:
    launch = _Launcher()
    result = handoff.hand_to_converter(
        [_file(tmp_path, "a.mp3"), tmp_path / "gone.mp3"],
        safe_mode=False,
        beta=lambda: True,
        launch=launch,
    )
    assert not result.sent and launch.calls == []
    assert "gone.mp3 is no longer on this computer" in result.message


def test_a_converter_that_is_not_installed_is_said_plainly(tmp_path: Path) -> None:
    result = handoff.hand_to_converter(
        [_file(tmp_path, "a.mp3")], safe_mode=False, beta=lambda: True, launch=_Launcher(ok=False)
    )
    assert not result.sent
    assert result.message == handoff.NOT_INSTALLED


def test_nothing_chosen_is_not_a_launch() -> None:
    launch = _Launcher()
    result = handoff.hand_to_converter([], safe_mode=False, beta=lambda: True, launch=launch)
    assert not result.sent and launch.calls == []


def test_the_defaults_are_the_real_switch_and_launcher_looked_up_when_called(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launch = _Launcher()
    monkeypatch.setattr(handoff, "_launch", launch)
    monkeypatch.setattr(handoff, "beta_enabled", lambda: True)
    assert handoff.hand_to_converter([_file(tmp_path, "a.mp3")], safe_mode=False).sent
    assert len(launch.calls) == 1


def test_a_video_auphonic_takes_whole_is_accepted(tmp_path: Path) -> None:
    from quill.core.publish.auphonic_video import VIDEO_INPUT_EXTENSIONS

    ending = sorted(VIDEO_INPUT_EXTENSIONS)[0]
    launch = _Launcher()
    result = handoff.hand_to_converter(
        [_file(tmp_path, f"talk{ending}")], safe_mode=False, beta=lambda: True, launch=launch
    )
    assert result.sent
    assert ending in handoff.wildcard()


# -- the beta switch is read, never written -------------------------------------- #


def _settings_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, raw: Any) -> Path:
    monkeypatch.setattr(handoff, "_converter_data_dir", lambda: tmp_path)
    monkeypatch.setattr(converter_settings, "auphonic_token_stored", lambda: False)
    path = converter_settings.settings_path(tmp_path)
    if raw is not None:
        path.write_text(json.dumps(raw), encoding="utf-8")
    return path


@pytest.mark.parametrize("value", [True, False])
def test_beta_enabled_reads_the_converters_own_switch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: bool
) -> None:
    path = _settings_dir(tmp_path, monkeypatch, {"auphonic_beta": value})
    before = path.read_bytes()
    assert handoff.beta_enabled() is value
    assert path.read_bytes() == before


def test_beta_enabled_is_off_for_a_new_profile_and_writes_no_settings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _settings_dir(tmp_path, monkeypatch, None)
    assert handoff.beta_enabled() is False
    assert not path.exists()


def test_beta_enabled_survives_a_damaged_settings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _settings_dir(tmp_path, monkeypatch, None)
    path.write_bytes(b'{"auphonic_beta": tr')
    assert handoff.beta_enabled() is False
    assert path.read_bytes() == b'{"auphonic_beta": tr'


# -- one chord, three apps -------------------------------------------------------- #


def test_the_three_commands_share_one_chord_and_it_is_free_in_the_converter() -> None:
    assert APP_KEYMAPS["studio"][handoff.STUDIO_COMMAND] == handoff.CHORD
    assert APP_KEYMAPS["radio"][handoff.RADIO_COMMAND] == handoff.CHORD
    assert APP_KEYMAPS["cast"][handoff.CAST_COMMAND] == handoff.CHORD
    assert not handoff.CHORD.endswith("Insert")
    for app in ("studio", "radio", "cast"):
        owners = [cid for cid, chord in APP_KEYMAPS[app].items() if chord == handoff.CHORD]
        assert len(owners) == 1, (app, owners)
