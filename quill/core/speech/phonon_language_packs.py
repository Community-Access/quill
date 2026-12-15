"""Opt-in user-owned Gradium checkpoints, deliberately absent from installers."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from quill.core.error_codes import CodedError

LICENSE_URL = "https://creativecommons.org/licenses/by-nc/4.0/"
VOICE_PREFIX = "phonon-language:"
PACKS = {"es": "Spanish"}
HOST = "https://huggingface.co"
FILES = {
    "config.json": 256_000,
    "tokenizer.json": 12_000_000,
    "default-voice.safetensors": 4_000_000,
    "model.q8.gguf": 180_000_000,
}


class PackDownloadError(CodedError):
    """An error safe to present without including request headers or signed URLs."""

    code = "QUILL-SPEECH-PHONON-DOWNLOAD"


def model_page(language: str) -> str:
    if language not in PACKS:
        raise ValueError("Unknown Phonon language")
    return f"{HOST}/gradium/phonon-40m-{language}"


def pack_dir(language: str) -> Path:
    from quill.core.paths import app_data_dir

    model_page(language)
    return app_data_dir() / "phonon-language-packs" / language


def installed(language: str) -> bool:
    directory = pack_dir(language)
    return (directory / "source.json").is_file() and all(
        (directory / name).is_file() for name in FILES
    )


@contextmanager
def _artifact_response(session: Any, url: str, token: str) -> Iterator[tuple[Any, Any]]:
    """Keep account auth on the first Hub request, never an artifact redirect."""
    first_headers = None
    for attempt in range(5):
        origin = urlsplit(url)
        if origin.scheme != "https" or not origin.hostname or origin.username or origin.password:
            raise PackDownloadError("Hugging Face returned an unsafe download address.")
        headers = {"Accept-Encoding": "identity"}
        if attempt == 0:
            if origin.netloc != "huggingface.co":
                raise PackDownloadError("A model download must begin at Hugging Face.")
            headers["Authorization"] = f"Bearer {token}"
        with session.get(
            url, headers=headers, timeout=(10, 30), stream=True, allow_redirects=False
        ) as response:
            if first_headers is None:
                first_headers = response.headers
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("Location")
                if not location:
                    raise PackDownloadError(
                        "Hugging Face returned an incomplete download redirect."
                    )
                url = urljoin(url, location)
                continue
            yield first_headers, response
            return
    raise PackDownloadError("Too many download redirects from Hugging Face.")


def _fetch_file(
    session: Any,
    url: str,
    token: str,
    output: Path,
    maximum: int,
    cancelled: Callable[[], bool],
    expected_commit: str | None,
) -> str:
    with _artifact_response(session, url, token) as (headers, response):
        if response.status_code == 401:
            raise PackDownloadError(
                "Hugging Face did not authorize this download. Check your token "
                "and accept the terms on the model page using the same account."
            )
        if response.status_code == 403:
            raise PackDownloadError(
                "Access to this model was denied. Accept Gradium’s conditions "
                "on the model page and check that your token can read gated models."
            )
        if response.status_code == 429:
            raise PackDownloadError("Hugging Face is rate-limiting downloads. Try again later.")
        if response.status_code != 200:
            raise PackDownloadError("Hugging Face did not return the model file. Try again later.")
        revision = str(headers.get("X-Repo-Commit", ""))
        if not re.fullmatch(r"[a-f0-9]{40}", revision) or (
            expected_commit is not None and revision != expected_commit
        ):
            raise PackDownloadError("Could not verify a consistent Gradium model revision.")
        etag = headers.get("X-Linked-Etag", headers.get("ETag", "")).strip('"')
        if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", etag):
            raise PackDownloadError("Gradium did not provide a verifiable file checksum.")
        digest = hashlib.sha256() if len(etag) == 64 else hashlib.sha1(usedforsecurity=False)
        size = 0
        with output.open("wb") as handle:
            if len(etag) == 40:
                # Git blobs use SHA-1 over a typed header and content.
                length = response.headers.get("Content-Length", "")
                if not length.isdecimal() or not 0 < int(length) <= maximum:
                    raise PackDownloadError("Could not verify the expected model file size.")
                digest.update(f"blob {length}\0".encode())
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if cancelled():
                    raise PackDownloadError("Download cancelled.")
                size += len(chunk)
                if size > maximum:
                    raise PackDownloadError("The model file exceeds its expected size limit.")
                handle.write(chunk)
                digest.update(chunk)
        if not size or digest.hexdigest() != etag:
            raise PackDownloadError("A model file did not match Gradium’s published checksum.")
        return revision


def download_pack(
    language: str,
    token: str,
    *,
    cancelled: Callable[[], bool],
    progress: Callable[[int, str], None],
) -> None:
    """Download only from Gradium's repo, without storing the user's credential."""
    import requests

    page = model_page(language)
    destination = pack_dir(language)
    if not token.strip():
        raise PackDownloadError("Add a Hugging Face read token before downloading.")
    if installed(language):
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{language}-", dir=destination.parent))
    try:
        revision: str | None = None
        with requests.Session() as session:
            session.trust_env = False
            for index, (name, maximum) in enumerate(FILES.items(), start=1):
                if cancelled():
                    raise PackDownloadError("Download cancelled.")
                progress((index - 1) * 25, f"Downloading {name} ({index} of 4)")
                revision = _fetch_file(
                    session,
                    f"{page}/resolve/{revision or 'main'}/{name}",
                    token,
                    staging / name,
                    maximum,
                    cancelled,
                    revision,
                )
        if cancelled():
            raise PackDownloadError("Download cancelled.")
        (staging / "voices.jsonl").touch()  # use only the downloaded checkpoint default
        (staging / "source.json").write_text(
            json.dumps(
                {"model": page, "revision": revision, "license": LICENSE_URL},
                indent=2,
            ),
            encoding="utf-8",
        )
        staging.rename(destination)
    except requests.RequestException as exc:
        raise PackDownloadError(
            "Could not connect to Hugging Face. Check your network and try again."
        ) from exc
    except OSError as exc:
        raise PackDownloadError(
            "Could not save the language pack. Check disk space and permissions."
        ) from exc
    finally:
        shutil.rmtree(staging, ignore_errors=True)
