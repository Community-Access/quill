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


def test_installer_explorer_actions_are_single_and_uninstalled():
    root = Path(__file__).resolve().parents[4]
    source = (root / "standalone/player/installer/quill-player.iss").read_text()
    for action, label in registration.LABELS:
        for path in registration.verb_keys(action):
            lines = [line for line in source.splitlines() if f'Subkey: "{path}"' in line]
            assert any('ValueName: "MUIVerb"' in line and label in line for line in lines)
            assert any(
                'ValueName: "MultiSelectModel"; ValueData: "Single"' in line for line in lines
            )
            assert all("Root: HKCU" in line and "Flags: uninsdeletekey" in line for line in lines)
            disabled = any('ValueName: "LegacyDisable"' in line for line in lines)
            assert disabled == (action not in registration.DEFAULTS)
            if disabled:
                assert any("Check: not RegKeyExists" in line for line in lines)


def test_leading_parent_relative_playlist_references(tmp_path):
    media = make(tmp_path, "song.mp3")
    lists = tmp_path / "lists"
    lists.mkdir()
    path = lists / "order.m3u"
    path.write_text("../song.mp3\nmissing/../song.mp3\n", encoding="utf-8")
    items, skipped = model.playlist(path, lambda: False)
    assert [item_path(x) for x in items] == [str(media)]
    assert skipped == 1
