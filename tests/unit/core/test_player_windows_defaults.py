"""Player registration and settings handoff, without touching Windows."""

from pathlib import Path
from types import SimpleNamespace

from quill.apps.player_address import PlayerAddressMixin
from quill.apps.player_windows_defaults import open_windows_defaults
from quill.core.windows_installer_lines import inno_registry_lines, replace_block
from quill.core.windows_media import PLAYER, PLAYER_PLAYLIST_TYPES, RADIO


def test_installer_registration_matches_safe_shared_profile() -> None:
    root = Path(__file__).resolve().parents[3]
    raw = (root / "standalone/player/installer/quill-player.iss").read_bytes().decode()
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = inno_registry_lines(
        PLAYER,
        launcher=r"{app}\QuillPlayer.exe",
        application=PLAYER.exe_name,
        icon=r'"{app}\quill-player.ico"',
    )
    assert replace_block(raw, lines, newline=newline) == raw
    assert "ChangesAssociations=yes" in raw
    assert all("Root: HKA" in line for line in lines if not line.startswith(";"))
    assert "UserChoice" not in "\n".join(lines)
    assert RADIO.progid not in "\n".join(lines)
    assert PLAYER.progid != RADIO.progid
    for ext in PLAYER.extensions:
        assert any(
            rf'{ext}\OpenWithProgids"' in line and "Flags: uninsdeletevalue" in line
            for line in lines
        )
    assert any(
        "Software\\RegisteredApplications" in line and "Flags: uninsdeletevalue" in line
        for line in lines
    )
    assert '"""{app}\\QuillPlayer.exe"" ""%1"""' in "\n".join(lines)


def test_exact_file_types_and_launch_dispatch(tmp_path: Path) -> None:
    from quill.apps.player_playlist import PLAYABLE_SUFFIXES

    assert set(PLAYER.extensions) == PLAYABLE_SUFFIXES | set(PLAYER_PLAYLIST_TYPES)
    called = []
    host = SimpleNamespace(
        _load_playlist_file=lambda p: called.append(("playlist", p)) or True,
        _load_book=lambda p: called.append(("audio", p)),
    )
    for ext in PLAYER.extensions:
        path = tmp_path / f"Épisode with spaces{ext}"
        path.touch()
        assert PlayerAddressMixin._open_launch_file(host, path)
        assert called[-1] == ("playlist" if ext in PLAYER_PLAYLIST_TYPES else "audio", path)


def test_default_apps_button_only_opens_settings(monkeypatch) -> None:
    from quill.platform.windows import editor_registration

    calls = []
    host = SimpleNamespace(
        _announce=lambda message: calls.append(message),
        _show_message_box=lambda message, _title: calls.append(message),
    )
    monkeypatch.setattr(editor_registration, "open_settings", lambda uri: calls.append(uri) or True)
    assert open_windows_defaults(host)
    assert calls[0] == "ms-settings:defaultapps"
    assert "portable edition does not register itself" in calls[1]
    monkeypatch.setattr(editor_registration, "open_settings", lambda uri: False)
    assert not open_windows_defaults(host)
    assert "Default apps" in calls[-1]


def test_shell_playlist_reuses_actual_loader(tmp_path: Path) -> None:
    from quill.apps.player_playlist import PlayerPlaylistMixin

    media = tmp_path / "Épisode with spaces.mp3"
    media.touch()
    playlist = tmp_path / "My list.m3u8"
    playlist.write_text("#EXTM3U\n" + media.name + "\n", encoding="utf-8")
    calls = []
    host = SimpleNamespace(
        _refresh_playlist=lambda: calls.append(("refresh",)),
        _remember_playlist_source=lambda p: calls.append(("source", p)),
        _play_row=lambda i: calls.append(("play", i)),
        _announce=lambda s: calls.append(("announcement", s)),
    )

    def replace_playlist(rows, **kw):
        host._playlist = list(rows)
        calls.append(("rows", rows, kw))

    host._replace_playlist = replace_playlist
    host._load_playlist_file = lambda p: PlayerPlaylistMixin._load_playlist_file(host, p)
    assert PlayerAddressMixin._open_launch_file(host, playlist)
    assert calls[0][1][0][1] == ("track", (str(media), 0))
    assert calls[1] == ("source", playlist)
    assert calls[2:4] == [("refresh",), ("play", 0)]

    # The same shell loader keeps a missing reference, without trying to play it.
    media.unlink()
    calls.clear()
    assert PlayerAddressMixin._open_launch_file(host, playlist)
    assert calls[0][1][0][1] == ("track", (str(media), 0))
    assert calls[1:3] == [("source", playlist), ("refresh",)]
    assert not any(call[0] == "play" for call in calls)
    assert "missing or unavailable" in calls[-1][1]
