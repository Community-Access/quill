"""The community libraries the QUILL site serves are ones Inkwell will take.

``docs/site/libraries/`` is published as-is by the Pages workflow and read by
Inkwell's Community Libraries (IW-LIB-5): ``index.json`` through
``parse_community``, each library through ``parse_library_bytes``, both behind
``fetch_signed``. Nothing on the site end checks either file, and a refusal on
the Inkwell end is quiet: an index row without an https address is simply left
out, and a skipped entry is a line in a list nobody reads. So these tests read
every committed file through Inkwell's own code, end to end, with a test key in
place of the feed key (the real signatures are made by the release-feeds
workflow and checked there), and check the files are still what the generator
in ``scripts/community_libraries/`` makes.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from quill.core.expansion.keys import has_keys
from quill.core.expansion.libraries.community import (
    COMMUNITY_INDEX,
    fetch_community,
    parse_community,
)
from quill.core.expansion.libraries.content import parse_library_bytes
from quill.core.expansion.libraries.manifest import KNOWN_USES, newer
from quill.core.expansion.libraries.publish import uses_of
from quill.core.expansion.libraries.service import LibraryService
from quill.core.expansion.template_fill import template_problems

_ROOT = Path(__file__).resolve().parents[4]
_FOLDER = _ROOT / "docs" / "site" / "libraries"
_INDEX = _FOLDER / "index.json"
_SITE = COMMUNITY_INDEX.rsplit("/", 1)[0] + "/"
_SUFFIX = ".inkwell-library.json"
_USER_GUIDE = _ROOT / "standalone" / "inkwell" / "docs" / "userguide.md"


def _library_files() -> list[Path]:
    return sorted(_FOLDER.glob("*" + _SUFFIX))


def _file_for(address: str) -> Path:
    assert address.startswith(_SITE), address
    return _FOLDER / address.removeprefix(_SITE)


def test_the_index_lists_every_library_file_and_nothing_else() -> None:
    raw = json.loads(_INDEX.read_text(encoding="utf-8"))
    listed = parse_community(_INDEX.read_bytes())
    # parse_community quietly drops a row it cannot use; none may be dropped.
    assert len(listed) == len(raw["libraries"]) == 36
    files = [_file_for(row.address) for row in listed]
    assert all(f.is_file() for f in files), [f.name for f in files if not f.is_file()]
    assert sorted(files) == _library_files()
    assert len({row.name for row in listed}) == len(listed)


@pytest.mark.parametrize("path", _library_files(), ids=lambda p: p.name.removesuffix(_SUFFIX))
def test_each_library_reads_cleanly_through_inkwell(path: Path) -> None:
    data = path.read_bytes()
    assert b"\r" not in data, "the signature covers LF bytes"
    content = parse_library_bytes(data)
    assert content.skipped == []
    raw = json.loads(data.decode("utf-8"))
    assert len(content.entries) == len(raw["abbreviations"])
    row = next(r for r in parse_community(_INDEX.read_bytes()) if _file_for(r.address) == path)
    manifest = content.manifest
    assert (manifest.name, manifest.version, manifest.description) == (
        row.name,
        row.version,
        row.description,
    )
    assert not manifest.min_inkwell
    assert set(manifest.uses) <= KNOWN_USES
    assert tuple(manifest.uses) == uses_of(content.entries)
    triggers = [e.abbreviation for e in content.entries]
    assert len(set(triggers)) == len(triggers)
    for entry in content.entries:
        assert re.fullmatch(r";[a-z0-9]+", entry.abbreviation), entry.abbreviation
        assert template_problems(entry.expansion) == [], entry.abbreviation
        assert not has_keys(entry.expansion), entry.abbreviation


def test_no_trigger_is_claimed_twice_across_every_library() -> None:
    owners: dict[str, str] = {}
    for path in _library_files():
        for entry in parse_library_bytes(path.read_bytes()).entries:
            assert entry.abbreviation not in owners, (
                entry.abbreviation,
                owners.get(entry.abbreviation),
            )
            owners[entry.abbreviation] = path.name


def test_subscribing_from_the_signed_list_works_end_to_end(monkeypatch, tmp_path) -> None:
    pytest.importorskip("nacl", reason="PyNaCl is needed to sign or verify anything")
    from nacl.signing import SigningKey

    from quill.core.updater import feed
    from quill.core.updater.feed_publish import sign_bytes

    seed = bytes(range(32))
    public = bytes(SigningKey(seed).verify_key)
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda folder=None: [public])
    served = {COMMUNITY_INDEX: _INDEX.read_bytes()}
    served.update({_SITE + p.name: p.read_bytes() for p in _library_files()})
    fetched: list[str] = []

    def get(url: str) -> bytes:
        fetched.append(url)
        if url.endswith(".sig"):
            return sign_bytes(served[url.removesuffix(".sig")], seed).encode("ascii")
        return served[url]

    listed = fetch_community(get)
    service = LibraryService(tmp_path, get=get)
    for row in listed:
        content, _stamp = service.read_new("web", row.address, consented=True, signed=True)
        assert content.manifest.name == row.name
        assert not newer(row.version, content.manifest.version)
    assert len(fetched) == 2 * (1 + len(listed))


def test_a_changed_byte_is_refused(monkeypatch) -> None:
    pytest.importorskip("nacl", reason="PyNaCl is needed to sign or verify anything")
    from nacl.signing import SigningKey

    from quill.core.expansion.libraries.manifest import LibraryRefusedError
    from quill.core.updater import feed
    from quill.core.updater.feed_publish import sign_bytes

    seed = bytes(range(32))
    monkeypatch.setattr(
        feed, "trusted_feed_keys", lambda folder=None: [bytes(SigningKey(seed).verify_key)]
    )
    good = _INDEX.read_bytes()
    signature = sign_bytes(good, seed).encode("ascii")

    def get(url: str) -> bytes:
        return signature if url.endswith(".sig") else good.replace(b"1.0.0", b"1.0.1", 1)

    with pytest.raises(LibraryRefusedError):
        fetch_community(get)


def test_the_committed_files_are_what_the_generator_makes() -> None:
    result = subprocess.run(
        [sys.executable, str(_ROOT / "scripts" / "community_libraries" / "build.py"), "--check"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_the_user_guide_table_matches_the_published_list() -> None:
    text = _USER_GUIDE.read_text(encoding="utf-8")
    section = text.split("### Community libraries", 1)[1].split("\n## ", 1)[0]
    listed = parse_community(_INDEX.read_bytes())
    counts = [len(parse_library_bytes(_file_for(r.address).read_bytes()).entries) for r in listed]
    claim = re.search(r"QUILL keeps (\d+) community libraries, (\d+) abbreviations", section)
    assert claim, "the user guide no longer says how many libraries there are"
    assert (int(claim[1]), int(claim[2])) == (len(listed), sum(counts))
    rows = re.findall(r"^\| (?!Library |---)(.+?) \| .+? \| (\d+) \|$", section, re.MULTILINE)
    assert rows == [(r.name, str(n)) for r, n in zip(listed, counts, strict=True)]
