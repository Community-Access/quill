"""Family #3848 (secrets, redaction, credential handling): the Quill Radio members.

- #3555: Report Bad Station carried a private feed's token and sign-in.
- #3473: My Servers stored ``user:password@`` and read it aloud as the row name.
- #2434: yt-dlp rewrote the listener's own cookies.txt on every request.

No network and no credential store: every address is a made-up string, and the
one test that drives the real yt-dlp only builds and closes it.
"""

from __future__ import annotations

import io
import json
import sys
import types

import pytest

from quill.core.radio import my_servers as ms
from quill.core.radio import youtube_signin as ys
from quill.core.radio.bad_station_report import build_bad_station_report, report_url
from quill.core.radio.models import RadioStation

TOKEN = "s3cr3t-patron-token-91"
SIGN_IN = "listener:hunter2pass"


def _station(**kw: object) -> RadioStation:
    base: dict[str, object] = {"name": "A Show", "stream_url": "http://x/a"}
    base.update(kw)
    return RadioStation(**base)  # type: ignore[arg-type]


# -- #3555: the bad-station report ---------------------------------------------


@pytest.mark.parametrize("source", ["Subscribed Podcasts", "Apple Podcasts"])
def test_a_podcast_row_reports_neither_its_token_nor_its_sign_in(source: str) -> None:
    _, body = build_bad_station_report(
        _station(
            source=source,
            stream_url=f"https://{SIGN_IN}@media.example/ep/12.mp3?anything={TOKEN}#t={TOKEN}",
            homepage=f"https://{SIGN_IN}@feeds.example/rss/9?auth={TOKEN}",
        )
    )
    assert TOKEN not in body
    assert "hunter2pass" not in body
    assert "listener" not in body
    # The report is still useful: host and path of both addresses survive.
    assert "Stream URL: https://media.example/ep/12.mp3" in body
    assert "Homepage: https://feeds.example/rss/9" in body


def test_a_station_keeps_its_query_but_not_a_secret_value_or_sign_in() -> None:
    _, body = build_bad_station_report(
        _station(
            source="Radio Browser",
            stream_url=f"http://{SIGN_IN}@stream.example:8000/;?mp=/live&Token={TOKEN}",
            homepage=f"https://station.example/listen?sid={TOKEN}&lang=en",
        )
    )
    assert TOKEN not in body
    assert "hunter2pass" not in body
    assert "Stream URL: http://stream.example:8000/;?mp=/live&Token=[REDACTED]" in body
    assert "Homepage: https://station.example/listen?sid=[REDACTED]&lang=en" in body


def test_an_ordinary_station_address_is_reported_exactly_as_written() -> None:
    for url in (
        "http://x/waai",
        "https://stream.example:8443/live.aac?mp=/stream&type=http",
        "http://stream.example/a?flag&b=1",
        "",
    ):
        assert report_url(url, source="Radio Browser") == url


def test_a_sign_in_written_without_a_scheme_is_still_cut() -> None:
    assert report_url(f"{SIGN_IN}@host.example/feed?x=1") == "host.example/feed?x=1"
    assert report_url("host.example:8000/live") == "host.example:8000/live"


def test_an_unreadable_address_is_withheld_rather_than_quoted() -> None:
    said = report_url(f"http://[{TOKEN}")
    assert TOKEN not in said
    assert said  # and the report still says there was one


# -- #3473: My Servers ----------------------------------------------------------


def test_a_pasted_sign_in_is_not_stored_and_not_the_rows_name(tmp_path) -> None:
    store = ms.ServerStore(tmp_path)
    server = store.add("http://admin:topsecret9@192.168.1.5:8000/live")
    assert server is not None
    assert server.root == "http://192.168.1.5:8000"
    assert server.display_name == "192.168.1.5:8000"
    on_disk = (tmp_path / "radio-my-servers.json").read_text("utf-8")
    assert "topsecret9" not in on_disk
    assert "admin" not in on_disk
    assert json.loads(on_disk) == [{"root": "http://192.168.1.5:8000", "name": ""}]


def test_a_file_written_before_the_fix_is_read_and_rewritten_without_it(tmp_path) -> None:
    path = tmp_path / "radio-my-servers.json"
    path.write_text(
        json.dumps([{"root": "http://admin:topsecret9@radio.example:8000", "name": ""}]),
        encoding="utf-8",
    )
    store = ms.ServerStore(tmp_path)
    (server,) = store.all()
    assert server.root == "http://radio.example:8000"
    assert server.display_name == "radio.example:8000"
    # The same server pasted again is the same row, not a second one ...
    assert store.add("http://radio.example:8000") == server
    # ... and the next change that writes the list writes it clean.
    store.rename("http://radio.example:8000", "Home")
    assert "topsecret9" not in path.read_text("utf-8")


def test_display_name_never_shows_a_sign_in_even_for_a_hand_built_record() -> None:
    server = ms.Server(root="http://admin:topsecret9@radio.example:8000")
    assert server.display_name == "radio.example:8000"


def test_an_address_that_is_only_a_sign_in_is_not_a_server() -> None:
    assert ms.normalize_root("http://admin:topsecret9@") == ""
    assert ms.normalize_root("radio.example:8000") == "http://radio.example:8000"


# -- #2434: the cookies.txt sign-in --------------------------------------------

_COOKIES = (
    "# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t2147483647\tSID\tcookie-value-123\n"
)


def _file_sign_in(tmp_path, text: str | None = _COOKIES):
    path = tmp_path / "cookies.txt"
    if text is not None:
        path.write_bytes(text.encode("utf-8"))
    ys.save(ys.SignInSettings(enabled=True, source=ys.FILE_SOURCE, cookies_file=str(path)))
    return path


def test_yt_dlp_is_given_the_cookies_text_and_never_the_path(quill_data_dir, tmp_path) -> None:
    path = _file_sign_in(tmp_path)
    options = ys.cookie_options()
    assert set(options) == {"cookiefile"}
    stream = options["cookiefile"]
    assert isinstance(stream, io.StringIO)
    assert stream.getvalue() == _COOKIES
    assert str(path) not in repr(options)
    # One stream per request: a second request must not find the first one spent.
    assert ys.cookie_options()["cookiefile"] is not stream


def test_closing_a_real_yt_dlp_request_leaves_the_listeners_file_alone(
    quill_data_dir, tmp_path
) -> None:
    yt_dlp = pytest.importorskip("yt_dlp")
    path = _file_sign_in(tmp_path)
    before = path.read_bytes()
    with yt_dlp.YoutubeDL({"quiet": True, **ys.cookie_options()}) as ydl:
        # Signed in: the cookie reached yt-dlp ...
        assert [cookie.value for cookie in ydl.cookiejar] == ["cookie-value-123"]
    # ... and closing it (which saves the jar to ``cookiefile``) wrote nothing here.
    assert path.read_bytes() == before


@pytest.mark.parametrize("text", [None, "", "  \n"])
def test_a_missing_or_empty_cookies_file_asks_as_a_guest(quill_data_dir, tmp_path, text) -> None:
    # An empty stream would make yt-dlp refuse every request outright.
    _file_sign_in(tmp_path, text)
    assert ys.cookie_options() == {}


def test_the_path_is_offered_only_to_a_reader_that_only_loads_it(quill_data_dir, tmp_path) -> None:
    assert ys.cookies_file_path() == ""  # off by default
    ys.save(ys.SignInSettings(enabled=True, source="firefox", cookies_file="C:/x/cookies.txt"))
    assert ys.cookies_file_path() == ""  # a browser sign-in has no file
    path = _file_sign_in(tmp_path)
    assert ys.cookies_file_path() == str(path)
    assert ys.cookies_file_path(safe_mode=True) == ""


def test_live_chat_still_gets_the_cookies_path(quill_data_dir, tmp_path, monkeypatch) -> None:
    from quill.core.radio import youtube_live_chat_reader as reader

    seen: dict[str, object] = {}

    class _Downloader:
        def __init__(self, cookies: object = None) -> None:
            seen["cookies"] = cookies

        def get_chat(self, url: str, **_kw: object) -> list[dict[str, object]]:
            return []

        def close(self) -> None:
            return None

    fake = types.ModuleType("chat_downloader")
    fake.ChatDownloader = _Downloader  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "chat_downloader", fake)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)

    path = _file_sign_in(tmp_path)
    reader.open_chat("https://www.youtube.com/watch?v=abc")
    assert seen["cookies"] == str(path)  # a path, not the stream yt-dlp is given

    ys.save(ys.SignInSettings(enabled=True, source="firefox"))
    reader.open_chat("https://www.youtube.com/watch?v=abc")
    assert seen["cookies"] is None
