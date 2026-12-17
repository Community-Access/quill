"""Family #3848 (secrets, redaction, credential handling): the Quill Radio members.

- #2434: yt-dlp rewrote the listener's own cookies.txt on every request.

The other two Radio rows (#3555 Report Bad Station, #3473 My Servers) landed
separately and are tested beside their own modules.

No network and no credential store: the one test that drives the real yt-dlp
only builds and closes it.
"""

from __future__ import annotations

import io
import sys
import types

import pytest

from quill.core.radio import youtube_signin as ys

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
