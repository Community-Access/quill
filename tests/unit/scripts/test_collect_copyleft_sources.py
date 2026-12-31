"""The copyleft source collector: an exact manifest, offline, from a build folder.

Every GPL/AGPL/LGPL component a release ships owes its Corresponding Source.
These tests pin the manifest half of the collector without the network: that
it lists copyleft components and nothing else, reads exact versions from the
build folder when it can (dist-info, pillow-heif's bundled list, the GCC
stamp in libstdc++) and says so, leaves build-only tools out, and never
downloads unless asked.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "collect_copyleft_sources.py"
_spec = importlib.util.spec_from_file_location("collect_copyleft_sources", _SCRIPT)
assert _spec is not None and _spec.loader is not None
collector = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = collector  # dataclasses resolve their module by name
_spec.loader.exec_module(collector)


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the collector touched the network")

    monkeypatch.setattr(urllib.request, "urlretrieve", refuse)
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


@pytest.fixture
def build_dir(tmp_path: Path) -> Path:
    """A runtime build folder shaped like PyInstaller's, with exact versions in it."""
    internal = tmp_path / "QuillVilleRuntime" / "_internal"
    (internal / "mutagen-1.48.9.dist-info").mkdir(parents=True)
    heif = internal / "pillow_heif-1.8.1.dist-info" / "licenses"
    heif.mkdir(parents=True)
    (heif / "LICENSES_bundled.txt").write_text(
        "Name: libheif\n"
        "  Source code: https://github.com/strukturag/libheif/tree/v1.99.0\n"
        "Name: x265\n"
        "  Source code: https://github.com/Multicorewareinc/x265/tree/9.9\n",
        encoding="utf-8",
    )
    (internal / "libstdc++-6.dll").write_bytes(
        b"MZ\0\0junk GCC: (Rev3, Built by MSYS2 project) 15.1.0\0more"
    )
    return tmp_path / "QuillVilleRuntime"


def _by_id(entries: list) -> dict:
    return {entry.id: entry for entry in entries}


def test_lists_copyleft_components_only(no_network: None) -> None:
    catalogue = collector.load_catalogue()
    entries = _by_id(collector.collect(catalogue, "radio"))

    assert {"mutagen", "pillow-heif", "libmpv", "mingw-runtime"} <= set(entries)
    for entry in entries.values():
        assert set(entry.licences) & collector.COPYLEFT, entry.id
    assert "pyinstaller" not in entries, "build-only tools are not distributed"
    assert "pandoc-docs" not in entries


def test_exact_versions_come_from_the_build_folder(no_network: None, build_dir: Path) -> None:
    entries = _by_id(collector.collect(collector.load_catalogue(), "radio", build_dir))

    mutagen = entries["mutagen"]
    assert mutagen.version == "1.48.9" and mutagen.version_from == "build"
    assert "mutagen==1.48.9" in mutagen.sources[0].command

    heif = {s.label.split(" ", 1)[0]: s for s in entries["pillow-heif"].sources}
    assert heif["libheif"].url.endswith("/archive/refs/tags/v1.99.0.tar.gz")
    assert heif["libheif"].version_from == "build"
    assert heif["x265"].version == "9.9"
    assert heif["libde265"].version_from == "catalogue", "not in the bundled list here"

    gcc = [s.version for s in entries["mingw-runtime"].sources]
    assert gcc == ["15.1.0"]


def test_without_a_build_folder_versions_are_marked_catalogue(no_network: None) -> None:
    entries = _by_id(collector.collect(collector.load_catalogue(), "radio"))

    assert entries["mutagen"].version_from == "catalogue"
    assert all(s.version_from == "catalogue" for s in entries["mutagen"].sources)


def test_the_practice_site_components_name_their_source(no_network: None) -> None:
    """Playground, PHP.wasm and WordPress core each name the source at their pin."""
    catalogue = collector.load_catalogue()
    entries = _by_id(collector.collect(catalogue, "quill"))
    pinned = {item.id: item.version for item in catalogue.components}
    for component in ("wp-playground-cli", "php-wasm", "wordpress-core-practice-site"):
        sources = entries[component].sources
        assert sources and all(s.kind == "url" for s in sources), component
        assert all(pinned[component] in s.url for s in sources), component


def test_pymupdf_keeps_its_pinned_sdist_and_checksum(no_network: None) -> None:
    catalogue = collector.load_catalogue()
    entry = _by_id(collector.collect(catalogue, "quill"))["pymupdf"]
    pinned = next(item for item in catalogue.components if item.id == "pymupdf")

    assert entry.sources[0].url == pinned.source_url
    assert entry.sources[0].sha256 == pinned.source_sha256


def test_main_writes_the_manifest_and_never_downloads_by_default(
    no_network: None, build_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_download(*_args: object, **_kwargs: object) -> int:
        raise AssertionError("downloaded without --download")

    monkeypatch.setattr(collector, "download", no_download)
    out = tmp_path / "out"

    code = collector.main([
        "--product",
        "radio",
        "--build-dir",
        str(build_dir),
        "--out",
        str(out),
        "--commit",
        "abc123",
    ])

    assert code == 0
    data = json.loads((out / collector.MANIFEST_JSON).read_text(encoding="utf-8"))
    assert data["product"] == "radio"
    assert data["quill_commit"] == "abc123"
    assert "git archive" in data["quill_source"]["command"]
    ids = {component["id"] for component in data["components"]}
    assert "mutagen" in ids
    text = (out / collector.MANIFEST_TXT).read_text(encoding="utf-8")
    assert "mutagen 1.48.9 (build)" in text
    assert "QUILL itself:" in text


def test_an_unknown_product_is_refused(no_network: None, tmp_path: Path) -> None:
    assert collector.main(["--product", "nope", "--out", str(tmp_path)]) == 2


# -- --download, against fakes only (finding #2837) -------------------------------

_GOOD = b"the real source archive"
_GOOD_SHA = hashlib.sha256(_GOOD).hexdigest()
_NAME = "demo-1.0.tar.gz"


def _data(**source: str) -> dict[str, object]:
    filled = {"label": "demo", "kind": "url", "url": "", "command": "", "sha256": "", **source}
    return {"components": [{"sources": [filled]}]}


class _FakeResponse(io.BytesIO):
    """An HTTP response that serves *body*, then raises *error* if one is given."""

    def __init__(self, body: bytes, error: BaseException | None = None) -> None:
        super().__init__(body)
        self._error = error

    def read(self, size: int | None = -1) -> bytes:
        chunk = super().read(size)
        if not chunk and self._error is not None:
            raise self._error
        return chunk


class _FakeWeb:
    """Stands in for ``urllib.request.urlopen``: serves queued responses, records calls."""

    def __init__(self) -> None:
        self.responses: list[_FakeResponse] = []
        self.calls: list[tuple[str, object]] = []

    def urlopen(self, url: str, *_args: object, timeout: object = None, **_kw: object):
        self.calls.append((url, timeout))
        return self.responses.pop(0)


@pytest.fixture
def web(no_network: None, monkeypatch: pytest.MonkeyPatch) -> _FakeWeb:
    fake = _FakeWeb()
    monkeypatch.setattr(collector.urllib.request, "urlopen", fake.urlopen)
    return fake


def _names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def _good_archive(tmp_path: Path) -> Path:
    folder = tmp_path / "sources"
    folder.mkdir()
    (folder / _NAME).write_bytes(_GOOD)
    return folder


def test_url_download_has_a_timeout_and_verifies(web: _FakeWeb, tmp_path: Path) -> None:
    web.responses.append(_FakeResponse(_GOOD))
    data = _data(url=f"https://example.invalid/a/{_NAME}", sha256=_GOOD_SHA)

    assert collector.download(data, tmp_path) == 0

    [(_url, timeout)] = web.calls
    assert isinstance(timeout, (int, float)) and 0 < timeout <= 300
    assert (tmp_path / "sources" / _NAME).read_bytes() == _GOOD
    assert _names(tmp_path / "sources") == [_NAME]


def test_a_checksum_mismatch_keeps_the_good_archive(
    web: _FakeWeb, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = _good_archive(tmp_path)
    web.responses.append(_FakeResponse(b"a swapped archive"))
    data = _data(url=f"https://example.invalid/{_NAME}", sha256=_GOOD_SHA)

    assert collector.download(data, tmp_path) == 1

    assert (folder / _NAME).read_bytes() == _GOOD
    assert _names(folder) == [_NAME], "a partial or temporary file was left behind"
    assert "sha256" in capsys.readouterr().err


def test_a_stalled_transfer_keeps_the_good_archive(web: _FakeWeb, tmp_path: Path) -> None:
    folder = _good_archive(tmp_path)
    web.responses.append(_FakeResponse(b"half an arch", TimeoutError("timed out")))

    assert collector.download(_data(url=f"https://example.invalid/{_NAME}"), tmp_path) == 1

    assert (folder / _NAME).read_bytes() == _GOOD
    assert _names(folder) == [_NAME]


def test_a_failed_first_download_leaves_no_partial_file(web: _FakeWeb, tmp_path: Path) -> None:
    web.responses.append(_FakeResponse(b"half", OSError("connection reset")))

    assert collector.download(_data(url=f"https://example.invalid/{_NAME}"), tmp_path) == 1
    assert _names(tmp_path / "sources") == []


def _fake_pip(monkeypatch: pytest.MonkeyPatch, body: bytes) -> list[dict[str, object]]:
    """Stand in for ``pip download``: write one sdist into its ``-d`` folder."""
    calls: list[dict[str, object]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append({"argv": argv, **kwargs})
        dest = Path(argv[argv.index("-d") + 1])
        (dest / _NAME).write_bytes(body)
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(collector.subprocess, "run", run)
    return calls


def _pypi_data(sha: str = "") -> dict[str, object]:
    command = "python -m pip download --no-deps --no-binary :all: demo==1.0"
    return _data(kind="pypi", command=command, sha256=sha)


def test_pip_download_has_a_timeout_and_verifies(
    no_network: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _fake_pip(monkeypatch, _GOOD)

    assert collector.download(_pypi_data(_GOOD_SHA), tmp_path) == 0

    timeout = calls[0].get("timeout")
    assert isinstance(timeout, (int, float)) and timeout > 0
    assert "demo==1.0" in calls[0]["argv"]
    assert (tmp_path / "sources" / _NAME).read_bytes() == _GOOD
    assert _names(tmp_path / "sources") == [_NAME]


def test_a_pip_checksum_mismatch_keeps_the_good_archive(
    no_network: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    folder = _good_archive(tmp_path)
    _fake_pip(monkeypatch, b"a swapped sdist")

    assert collector.download(_pypi_data(_GOOD_SHA), tmp_path) == 1

    assert (folder / _NAME).read_bytes() == _GOOD
    assert _names(folder) == [_NAME]


def test_the_pyav_pin_is_not_a_withdrawn_release() -> None:
    """18.1.0, 19.0.0 and 19.0.1 were withdrawn for memory corruption in audio decoding."""
    import tomllib
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    groups = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "optional-dependencies"
    ]
    pins = [line for line in groups["player-plugins"] if line.startswith("av==")]
    assert len(pins) == 1
    assert pins[0].removeprefix("av==") not in {"18.1.0", "19.0.0", "19.0.1"}
