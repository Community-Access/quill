from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps import player_explorer as ui
from quill.core.media import player_explorer as model
from quill.core.media.player_playlist import item_path, track_item
from quill.platform.windows import player_explorer as registration


def make(folder: Path, name: str) -> Path:
    path = folder / name
    path.write_bytes(b"sample")
    return path


def test_batch_request_exact_roundtrip_and_bad_input(tmp_path):
    names = [str(tmp_path / "- leading space.mp3"), str(tmp_path / "音楽.flac")]
    request = model.parse_args([model.FLAG, "queue", "--", *names])
    assert request == model.Request("queue", tuple(names))
    assert model.decode(model.encode(request)) == request
    with pytest.raises(ValueError):
        model.parse_args([model.FLAG, "bad", "--", *names])
    with pytest.raises(ValueError):
        model.parse_args([model.FLAG, "queue", names[0]])


def test_folder_audio_and_playlists_separate_and_recursive(tmp_path):
    one = make(tmp_path, "track2.mp3")
    two = make(tmp_path, "track10.flac")
    make(tmp_path, "video.mp4")
    make(tmp_path, ".hidden.mp3")
    playlist = make(tmp_path, "order.m3u")
    nested = tmp_path / "nested"
    nested.mkdir()
    child = make(nested, "track1.mp3")
    group = model.inspect_folder(tmp_path, recursive=False, cancelled=lambda: False)
    assert [item_path(x) for x in group.audio] == [str(one), str(two)]
    assert group.playlists == [playlist]
    assert group.skipped == 2
    all_group = model.inspect_folder(tmp_path, recursive=True, cancelled=lambda: False)
    assert str(child) in [item_path(x) for x in all_group.audio]
    assert all_group.playlists == [playlist]
    with pytest.raises(InterruptedError):
        model.inspect_folder(tmp_path, recursive=True, cancelled=lambda: True)


@pytest.mark.parametrize("suffix", [".m3u", ".m3u8", ".pls", ".xspf"])
def test_playlist_order_repeats_local_only(tmp_path, suffix):
    one = make(tmp_path, "a.mp3")
    two = make(tmp_path, "b.mp3")
    playlist = tmp_path / ("order" + suffix)
    refs = ["b.mp3", "a.mp3", "b.mp3", "https://private.invalid/foo.mp3", "missing.mp3"]
    if suffix == ".pls":
        text = "[playlist]\n" + "\n".join(f"File{i}={r}" for i, r in enumerate(refs, 1))
    elif suffix == ".xspf":
        text = (
            '<playlist xmlns="http://xspf.org/ns/0/"><trackList>'
            + "".join(f"<track><location>{r}</location></track>" for r in refs)
            + "</trackList></playlist>"
        )
    else:
        text = "#EXTM3U\n" + "\n".join(refs)
    playlist.write_text(text, encoding="utf-8")
    items, skipped = model.playlist(playlist, lambda: False)
    assert [item_path(x) for x in items] == [str(two), str(one), str(two)]
    assert skipped == 2


@pytest.mark.parametrize("preferred_parser", [True, False])
def test_xspf_refuses_entity_expansion(tmp_path, monkeypatch, preferred_parser):
    from quill.core import safe_xml

    if not preferred_parser:
        monkeypatch.setattr(safe_xml, "_HAVE_DEFUSED", False)
    make(tmp_path, "song.mp3")
    playlist = tmp_path / "entity.xspf"
    playlist.write_text(
        '<!DOCTYPE playlist [<!ENTITY trackname "song.mp3">]>'
        '<playlist xmlns="http://xspf.org/ns/0/"><trackList>'
        "<track><location>&trackname;</location></track>"
        "</trackList></playlist>",
        encoding="utf-8",
    )
    assert model.playlist(playlist, lambda: False) == ([], 1)


def test_network_links_and_nested_playlist_are_rejected(tmp_path):
    sub = tmp_path / "local.m3u"
    sub.write_text("unknown.mp3", encoding="utf-8")
    current = tmp_path / "current.m3u"
    current.write_text("local.m3u\n//server/share/a.mp3\nhttps://secret/a.mp3", encoding="utf-8")
    assert model.playlist(current, lambda: False) == ([], 3)
    assert model.local_path("//server/share/a.mp3") is None
    assert model.local_path(str(tmp_path / ".." / "a.mp3")) is None


def test_reparse_or_symlink_does_not_traverse(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    make(real, "one.mp3")
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("symlink privilege not available")
    assert model.local_path(str(alias / "one.mp3")) is None


def test_queue_and_next_keep_playing_track_and_order(tmp_path):
    rows = [track_item(make(tmp_path, f"{i}.mp3")) for i in range(5)]
    queue = SimpleNamespace(order=[2, 1, 0])
    host = SimpleNamespace(
        _playlist=rows[:3], _playlist_index=1, _play_queue=lambda: queue, _announce=lambda _x: None
    )

    def edit(items, current, what):
        host._playlist = items
        host._playlist_index = current

    host._edit_playlist = edit
    ui._adopt(host, "next", rows[3:], 0)
    assert host._playlist == [*rows[:2], *rows[3:], rows[2]]
    assert host._playlist_index == 1
    assert queue.order == [4, 1, 2, 3, 0]
    ui._adopt(host, "queue", rows[:1], 0)
    assert queue.order == [4, 1, 2, 3, 0, 5]
    empty = SimpleNamespace(
        _playlist=[],
        _playlist_index=-1,
        _play_queue=lambda: SimpleNamespace(order=[]),
        _announce=lambda _x: None,
        _edit_playlist=lambda *args: None,
    )
    ui._adopt(empty, "queue", rows[:1], 0)  # no player invoked on a cold queue


def test_play_carries_on_from_the_remembered_place(tmp_path, monkeypatch):
    """As File > Open (Ctrl+O) does; a file with no saved place starts at the beginning."""
    from unittest.mock import MagicMock

    from quill.core import paths
    from quill.core.speech.listening_positions import save_position_ms

    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    heard, fresh = make(tmp_path, "heard.mp3"), make(tmp_path, "fresh.mp3")
    fresh.write_bytes(b"another recording")  # a place follows the same bytes
    save_position_ms(tmp_path, heard, 90_000)
    for path, place in ((heard, 90_000), (fresh, 0)):
        host = MagicMock()
        ui._adopt(host, "play", [track_item(path)], 0)
        host._player.load.assert_called_once_with(
            str(path), host._read_chapters.return_value, resume_ms=place, autoplay=True
        )
        host._announce.assert_called_once_with("Started 1 item(s). 0 left out.")


def test_registry_plan_owns_only_unique_keys_and_rollback():
    assert all("QuillPlayer.Explorer." in path for path in registration.verb_keys("play"))
    assert "UserChoice" not in str(registration.verb_keys("play"))
    assert registration.command(Path("C:/Program Files/QuillPlayer.exe"), "play").endswith(
        '--player-explorer play -- "%1"'
    )
    state = {}

    class Registry:
        def read(self, key, _name):
            return state.get(key)

        def set_disabled(self, key, value):
            if key.endswith("QuillPlayer.Explorer.next") and value is not None:
                raise OSError("write failed")
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value

    before = dict(state)
    with pytest.raises(OSError):
        registration.update(Registry(), set())
    assert state == before


def test_handover_sends_one_batch_and_revalidates(tmp_path, monkeypatch):
    from quill.apps.player_address import PlayerAddressMixin, hand_over

    first = make(tmp_path, "first song.mp3")
    second = make(tmp_path, "第二.flac")
    sent = []
    argv = [model.FLAG, "queue", "--", str(first), str(second)]
    hand_over(argv, lambda path, **kwargs: sent.append((path, kwargs)), slot="player")
    assert len(sent) == 1
    path, kwargs = sent[0]
    assert kwargs["action"] == model.IPC_ACTION
    accepted = []
    monkeypatch.setattr(ui, "accept", lambda host, request: accepted.append(request))
    host = SimpleNamespace(_restore_from_tray=lambda: None, _announce=lambda _s: None)
    PlayerAddressMixin._take_handover(host, [SimpleNamespace(path=path, action=kwargs["action"])])
    assert accepted == [model.Request("queue", (str(first), str(second)))]
    second.unlink()
    items, skipped = ui._resolve([track_item(first), track_item(second)], 0, lambda: False)
    assert [item_path(x) for x in items] == [str(first)] and skipped == 1


def test_zero_valid_selection_never_mutates_and_stale_path_is_refused(tmp_path):
    spoken = []
    host = SimpleNamespace(_announce=spoken.append)
    ui._adopt(host, "play", [], 3)
    assert "Nothing changed" in spoken[-1]
    first = make(tmp_path, "one.mp3")
    item = track_item(first)
    host._explorer_local_paths = {str(first)}
    assert ui.guard_payload(host, item[1])
    first.unlink()
    assert not ui.guard_payload(host, item[1])


def test_installer_explorer_actions_are_gated_and_uninstalled():
    root = Path(__file__).resolve().parents[4]
    source = (root / "standalone/player/installer/player-explorer-verbs.isi").read_text()
    assert source == "\n".join(registration.installer_lines()) + "\n"
    installer = (root / "standalone/player/installer/quill-player.iss").read_text()
    assert '#include "player-explorer-verbs.isi"' in installer
    assert "#ifdef EnableExplorerBatch" in installer
    for action, label in registration.LABELS:
        for path in registration.verb_keys(action):
            lines = [line for line in source.splitlines() if f'Subkey: "{path}"' in line]
            assert any('ValueName: "MUIVerb"' in line and label in line for line in lines)
            assert any(
                'ValueName: "MultiSelectModel"; ValueData: "Single"' in line for line in lines
            )
            assert any(
                'ValueName: "MultiSelectModel"; ValueData: "Player"' in line for line in lines
            )
            assert all("Root: HKCU" in line and "Flags: uninsdeletekey" in line for line in lines)
            assert any('ValueName: "LegacyDisable"' in line for line in lines) == (
                action not in registration.DEFAULTS
            )
            command_lines = [
                line for line in source.splitlines() if f'Subkey: "{path}\\command"' in line
            ]
            assert any(
                'ValueName: "DelegateExecute"' in line and registration.CLSID[action][1:] in line
                for line in command_lines
            )
            assert any(
                'ValueName: "DelegateExecute"; Flags: deletevalue' in line for line in command_lines
            )


def test_installed_shared_runtime_registry_verifies_native_launcher(tmp_path, monkeypatch):
    from quill.core import app_command, install_edition

    exe = tmp_path / "QuillPlayer.exe"
    exe.touch()
    helper = tmp_path / registration.SERVER_EXE
    helper.touch()
    (tmp_path / install_edition.MARKER_NAME).write_text(install_edition.INSTALLER_FULL)
    monkeypatch.setattr(registration.sys, "platform", "win32")
    monkeypatch.delenv("QUILL_PORTABLE", raising=False)
    monkeypatch.setattr(app_command, "app_argv", lambda *_a, **_kw: [str(exe)])
    values = {}

    class FakeRegistry:
        batch_enabled = False

        def read(self, key, name):
            return values.get((key, name))

    monkeypatch.setattr(registration, "Registry", FakeRegistry)
    for action, label in registration.LABELS:
        for key in registration.verb_keys(action):
            values[key, "MUIVerb"] = (label, 1)
            values[key, "MultiSelectModel"] = ("Single", 1)
            values[key + "\\command", ""] = (registration.command(exe, action), 1)
    reg = registration.installed_registry()
    assert reg is not None and not reg.batch_enabled
    for action, _ in registration.LABELS:
        for key in registration.verb_keys(action):
            values[key, "MultiSelectModel"] = ("Player", 1)
            values[key + "\\command", ""] = ("", 1)
            values[key + "\\command", "DelegateExecute"] = (registration.CLSID[action], 1)
        server = registration.server_key(action) + "\\LocalServer32"
        values[server, ""] = (registration.server_command(exe), 1)
        values[server, "ServerExecutable"] = (str(helper), 1)
    reg = registration.installed_registry()
    assert reg is not None and reg.batch_enabled
    monkeypatch.setenv("QUILL_PORTABLE", "1")
    assert registration.installed_registry() is None


def test_leading_parent_relative_playlist_references(tmp_path):
    media = make(tmp_path, "song.mp3")
    lists = tmp_path / "lists"
    lists.mkdir()
    path = lists / "order.m3u"
    path.write_text("../song.mp3\nmissing/../song.mp3\n", encoding="utf-8")
    items, skipped = model.playlist(path, lambda: False)
    assert [item_path(x) for x in items] == [str(media)]
    assert skipped == 1


def test_selection_limit_preserves_value_error_and_support_code():
    from quill.core.error_codes import CodedError

    error = model.SelectionLimitError("Selection exceeds the item limit")
    assert isinstance(error, ValueError)
    assert isinstance(error, CodedError)
    assert error.code == "QUILL-PLAYER-EXPLORER-LIMIT"
    assert "item limit" in error.user_message()
    assert "Choose fewer files" in error.user_message()
