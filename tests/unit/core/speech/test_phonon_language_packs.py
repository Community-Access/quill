"""Gated model downloads preserve source/license and do not alter default speech."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from quill.core.speech import phonon_language_packs as packs
from quill.core.speech import phonon_tts


class Response:
    def __init__(self, status: int, content: bytes = b"abc") -> None:
        self.status_code = status
        self.content = content
        self.history: list[Response] = []
        self.headers = {
            "X-Repo-Commit": "c" * 40,
            "ETag": hashlib.sha1(b"blob 3\0abc", usedforsecurity=False).hexdigest(),
            "Content-Length": str(len(content)),
        }

    def __enter__(self) -> Response:
        return self

    def __exit__(self, *_exc: object) -> None:
        pass

    def iter_content(self, *, chunk_size: int) -> list[bytes]:
        return [self.content]


class Session:
    def __init__(self, *responses: Response) -> None:
        self.responses = iter(responses)
        self.urls: list[str] = []
        self.requests: list[dict[str, object]] = []

    def __enter__(self) -> Session:
        return self

    def __exit__(self, *_exc: object) -> None:
        pass

    def get(self, url: str, **_kwargs: object) -> Response:
        self.urls.append(url)
        self.requests.append(_kwargs)
        return next(self.responses)


def test_pack_installs_atomically_from_single_revision(tmp_path: Path) -> None:
    destination = tmp_path / "es"
    session = Session(*(Response(200) for _file in packs.FILES))
    with (
        patch.object(packs, "pack_dir", return_value=destination),
        patch("requests.Session", return_value=session),
    ):
        packs.download_pack("es", "token", cancelled=lambda: False, progress=lambda *_a: None)
        assert packs.installed("es")
    assert len(session.urls) == 4
    assert "/resolve/main/" in session.urls[0]
    assert all(("c" * 40) in url for url in session.urls[1:])
    assert json.loads((destination / "source.json").read_text())["license"] == packs.LICENSE_URL
    assert "token" not in (destination / "source.json").read_text()


@pytest.mark.parametrize(
    ("status", "message"), [(401, "authorize"), (403, "denied"), (429, "rate")]
)
def test_gate_failure_keeps_no_published_pack(tmp_path: Path, status: int, message: str) -> None:
    with (
        patch.object(packs, "pack_dir", return_value=tmp_path / "es"),
        patch("requests.Session", return_value=Session(Response(status))),
    ):
        with pytest.raises(packs.PackDownloadError, match=message):
            packs.download_pack("es", "secret", cancelled=lambda: False, progress=lambda *_a: None)
    assert list(tmp_path.iterdir()) == []


def test_checksum_failure_keeps_no_published_pack(tmp_path: Path) -> None:
    with (
        patch.object(packs, "pack_dir", return_value=tmp_path / "es"),
        patch("requests.Session", return_value=Session(Response(200, b"bad"))),
    ):
        with pytest.raises(packs.PackDownloadError, match="checksum"):
            packs.download_pack("es", "secret", cancelled=lambda: False, progress=lambda *_a: None)
    assert list(tmp_path.iterdir()) == []


def test_optional_voice_uses_its_own_model_and_language(tmp_path: Path) -> None:
    spanish = tmp_path / "es"
    with (
        patch.object(packs, "pack_dir", return_value=spanish),
        patch.object(packs, "installed", return_value=True),
        patch.object(phonon_tts, "_get_cached_phonon", side_effect=RuntimeError("stop")) as load,
    ):
        with pytest.raises(RuntimeError, match="stop"):
            phonon_tts.synthesize_with_phonon(
                "Hola", tmp_path / "es.wav", voice=packs.VOICE_PREFIX + "es"
            )
        load.assert_called_once_with(spanish, "es")


def test_token_never_goes_to_artifact_host(tmp_path: Path) -> None:
    redirect = Response(302)
    redirect.headers["Location"] = "https://cdn.example.org/model?signature=private"
    session = Session(redirect, Response(200))
    packs._fetch_file(
        session,
        packs.model_page("es") + "/resolve/main/config.json",
        "secret",
        tmp_path / "config.json",
        100,
        lambda: False,
        None,
    )
    assert session.requests[0]["headers"] == {
        "Authorization": "Bearer secret",
        "Accept-Encoding": "identity",
    }
    assert session.requests[1]["headers"] == {"Accept-Encoding": "identity"}
    assert all(not request["allow_redirects"] for request in session.requests)
