"""Plugin settings, the hash check, the plugin directory, its signature, and installing.

Everything here is offline: a download is a fake that writes bytes built in
the test, so the SHA-256 and zip checks run on real files.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest

from quill.core.media.plugin_host.directory import (
    DOWNLOAD_HOSTS,
    SIGNATURE_FIELD,
    install_downloaded,
    install_entry,
    is_64bit_pe,
    load_bundled_directory,
    parse_directory,
    verify_directory_text,
)
from quill.core.media.plugin_host.errors import (
    PluginBundleError,
    PluginDirectoryError,
    PluginInstallError,
)
from quill.core.media.plugin_host.filters import helper_filters, split_chain
from quill.core.media.plugin_host.library import (
    CONSENT_TEXT,
    ChainSlot,
    PluginSettings,
    TrustVerdict,
    allowed_path,
    find_plugins,
    load_settings,
    save_settings,
    trust_question,
    trust_verdict,
    with_trusted,
)
from quill.core.media.sound_effects import LIMITER_FILTER


# A minimal "PE" header: MZ, e_lfanew at 60 -> "PE\0\0" + machine.
def _pe(machine: int) -> bytes:
    head = bytearray(256)
    head[:2] = b"MZ"
    head[60:64] = (128).to_bytes(4, "little")
    head[128:132] = b"PE\0\0"
    head[132:134] = machine.to_bytes(2, "little")
    return bytes(head)


X64 = _pe(0x8664)
X86 = _pe(0x014C)


# -- Player's effects in the helper ------------------------------------------------


def test_the_chain_splits_and_the_limiter_moves_after_the_plugins() -> None:
    chain = f"lavfi=[equalizer=f=100:g=3,pan=stereo|c0=c0|c1=c1,{LIMITER_FILTER}]"
    assert split_chain(chain) == [
        "equalizer=f=100:g=3",
        "pan=stereo|c0=c0|c1=c1",
        LIMITER_FILTER,
    ]
    assert helper_filters(chain) == ["equalizer=f=100:g=3", "pan=stereo|c0=c0|c1=c1"]
    assert split_chain("") == [] and split_chain(r"a=x\,y,b") == [r"a=x\,y", "b"]


# -- settings: off by default, consent asked, hashes kept ----------------------------


def test_defaults_are_off_and_unconsented(tmp_path: Path) -> None:
    settings = load_settings(tmp_path / "missing.json")
    assert settings == PluginSettings()
    assert not settings.enabled and not settings.consented and settings.chain == ()


def test_settings_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "player-plugins.json"
    settings = PluginSettings(
        enabled=True,
        consented=True,
        folders=("D:/VST3",),
        trusted={"C:/a.vst3": "a" * 64},
        chain=(ChainSlot("C:/a.vst3", "A", bypass=True, params={"mix": 0.25}, state="AAE="),),
        needs_attention=("C:/a.vst3",),
    )
    save_settings(settings, path)
    assert load_settings(path) == settings
    assert ChainSlot("x.vst3", "TDR Nova", bypass=True).words == "TDR Nova, bypassed"


def test_damaged_settings_fall_back_to_off(tmp_path: Path) -> None:
    path = tmp_path / "player-plugins.json"
    path.write_text(json.dumps({"schema": "nope", "enabled": True}), encoding="utf-8")
    assert not load_settings(path).enabled


def test_the_consent_text_names_the_risk_plainly() -> None:
    assert "your permissions" in CONSENT_TEXT
    assert "does not protect your computer" in CONSENT_TEXT


def test_plugins_load_only_from_chosen_folders(tmp_path: Path) -> None:
    root = tmp_path / "own"
    chosen = tmp_path / "chosen"
    elsewhere = tmp_path / "elsewhere"
    assert allowed_path(root / "a.vst3", [], root=root)
    assert allowed_path(chosen / "b.vst3", [str(chosen)], root=root)
    assert not allowed_path(elsewhere / "c.vst3", [str(chosen)], root=root)
    assert not allowed_path(root / ".." / "elsewhere" / "c.vst3", [], root=root)


def _bundle(root: Path, name: str, payload: bytes = X64) -> Path:
    bundle = root / f"{name}.vst3"
    inner = bundle / "Contents" / "x86_64-win"
    inner.mkdir(parents=True)
    (inner / f"{name}.vst3").write_bytes(payload)
    return bundle


def test_the_hash_check_says_new_trusted_and_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "plugins"
    bundle = _bundle(root, "Nova")
    monkeypatch.setattr("quill.core.media.plugin_host.library.plugin_root", lambda base=None: root)
    settings = PluginSettings()
    first = trust_verdict(bundle, settings)
    assert first.verdict is TrustVerdict.NEW
    assert first.sha256 == hashlib.sha256(X64).hexdigest()
    settings = with_trusted(settings, [first])
    assert trust_verdict(bundle, settings).verdict is TrustVerdict.TRUSTED
    (bundle / "Contents" / "x86_64-win" / "Nova.vst3").write_bytes(X64 + b"changed")
    changed = trust_verdict(bundle, settings)
    assert changed.verdict is TrustVerdict.CHANGED
    question = trust_question([changed])
    assert "Nova has changed" in question and question.endswith("?")
    assert trust_question([]) == ""


def test_a_plugin_outside_the_chosen_folders_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "quill.core.media.plugin_host.library.plugin_root", lambda base=None: tmp_path / "own"
    )
    stray = _bundle(tmp_path / "Downloads", "Stray")
    with pytest.raises(PluginBundleError, match="not in Player's plugin folder"):
        trust_verdict(stray, PluginSettings())


def test_find_plugins_lists_each_bundle_once(tmp_path: Path) -> None:
    _bundle(tmp_path, "B")
    _bundle(tmp_path, "a")
    (tmp_path / "Single.vst3").write_bytes(X64)
    assert [p.stem for p in find_plugins([], root=tmp_path)] == ["a", "B", "Single"]


# -- the directory -----------------------------------------------------------------


def test_the_bundled_directory_loads_and_keeps_its_promises() -> None:
    directory = load_bundled_directory()
    assert len(directory.entries) >= 8
    for entry in directory.entries:
        assert entry.description and entry.homepage.startswith("https://")
        if entry.direct is not None:
            # Only a licence that lets anyone pass it on, from the author's own release.
            assert entry.redistributable
            assert any(word in entry.licence for word in ("GPL", "MIT", "BSD"))
            assert entry.direct.host in DOWNLOAD_HOSTS
            assert len(entry.direct.sha256) == 64
    closed = [e for e in directory.entries if "Freeware" in e.licence]
    assert closed and all(e.direct is None and not e.redistributable for e in closed)
    kilohearts = directory.get("kilohearts-essentials")
    assert kilohearts is not None and "account" in kilohearts.account_note


def _payload() -> dict[str, object]:
    return json.loads(
        (
            Path(__file__).parents[5] / "quill" / "data" / "player_plugins" / "directory.json"
        ).read_text(encoding="utf-8")
    )


def _keypair() -> tuple[str, str]:
    from nacl import signing

    key = signing.SigningKey.generate()
    return (
        base64.b64encode(bytes(key)).decode("ascii"),
        base64.b64encode(bytes(key.verify_key)).decode("ascii"),
    )


def test_a_signed_directory_verifies_and_a_changed_one_is_refused() -> None:
    pytest.importorskip("nacl")
    from quill.core.quillville.signature import sign_catalogue

    seed, public = _keypair()
    payload = _payload()
    payload.pop(SIGNATURE_FIELD, None)
    payload[SIGNATURE_FIELD] = sign_catalogue(payload, seed)
    text = json.dumps(payload)
    directory = verify_directory_text(text, bundled=False, public_key=lambda: public)
    assert directory.signed
    tampered = json.loads(text)
    tampered["plugins"][2]["direct"]["url"] = "https://github.com/evil/x/releases/download/1/x.zip"
    with pytest.raises(PluginDirectoryError, match="signature does not match"):
        verify_directory_text(json.dumps(tampered), bundled=True, public_key=lambda: public)
    other_seed, other_public = _keypair()
    with pytest.raises(PluginDirectoryError):
        verify_directory_text(text, bundled=False, public_key=lambda: other_public)


def test_an_unsigned_directory_is_only_accepted_as_the_bundled_copy() -> None:
    text = json.dumps({k: v for k, v in _payload().items() if k != SIGNATURE_FIELD})
    assert not verify_directory_text(text, bundled=True).signed
    with pytest.raises(PluginDirectoryError, match="not signed"):
        verify_directory_text(text, bundled=False)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda e: e["direct"].update(url="http://github.com/a/b.zip"), "not https"),
        (lambda e: e["direct"].update(url="https://example.com/a.zip"), "downloads come only"),
        (lambda e: e["direct"].update(sha256="abc"), "SHA-256"),
        (lambda e: e.update(redistributable=False), "may not be redistributed"),
        (lambda e: e["direct"].update(bundles=["../evil.vst3"]), "not a bundle path"),
    ],
)
def test_a_bad_download_entry_is_refused(change: object, message: str) -> None:
    payload = _payload()
    entry = next(e for e in payload["plugins"] if e["direct"])  # type: ignore[union-attr]
    change(entry)  # type: ignore[operator]
    with pytest.raises(PluginDirectoryError, match=message):
        parse_directory(payload, signed=False)


# -- installing --------------------------------------------------------------------


def _zip(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buffer.getvalue()


def _entry_for(archive: bytes, bundles: list[str], kind: str = "zip"):  # type: ignore[no-untyped-def]
    payload = _payload()
    row = next(e for e in payload["plugins"] if e["id"] == "dragonfly-reverb")  # type: ignore[union-attr]
    row["direct"].update(  # type: ignore[index]
        sha256=hashlib.sha256(archive).hexdigest(), size=len(archive), bundles=bundles, kind=kind
    )
    if kind == "vst3":
        row["direct"]["url"] = "https://github.com/a/b/releases/download/v1/Xfeed.vst3"  # type: ignore[index]
    directory = parse_directory(payload, signed=False)
    entry = directory.get("dragonfly-reverb")
    assert entry is not None
    return entry


def _fake_download(data: bytes):  # type: ignore[no-untyped-def]
    def download(url: str, dest: Path, sha256: str) -> Path:
        assert url.startswith("https://github.com/")
        dest.write_bytes(data)
        return dest

    return download


def test_install_unpacks_only_the_named_bundles(tmp_path: Path) -> None:
    archive = _zip({
        "pack/Room.vst3/Contents/x86_64-win/Room.vst3": X64,
        "pack/Room.vst3/Contents/Resources/moduleinfo.json": b"{}",
        "pack/Room.exe": b"standalone, never installed",
        "pack/Hall.vst3/Contents/x86_64-win/Hall.vst3": X64,
    })
    entry = _entry_for(archive, ["pack/Room.vst3"])
    installed = install_entry(entry, tmp_path, download=_fake_download(archive))
    assert installed == [tmp_path / "Room.vst3"]
    assert (tmp_path / "Room.vst3" / "Contents" / "x86_64-win" / "Room.vst3").read_bytes() == X64
    assert not (tmp_path / "Hall.vst3").exists() and not (tmp_path / "Room.exe").exists()


def test_a_download_that_does_not_match_its_checksum_is_not_installed(tmp_path: Path) -> None:
    archive = _zip({"Room.vst3/Contents/x86_64-win/Room.vst3": X64})
    entry = _entry_for(archive, ["Room.vst3"])
    with pytest.raises(PluginInstallError, match="checksum"):
        install_entry(entry, tmp_path, download=_fake_download(archive + b"tampered"))
    assert list(tmp_path.iterdir()) == []


def test_nothing_unpacks_outside_the_plugin_folder(tmp_path: Path) -> None:
    root = tmp_path / "plugins"
    archive = _zip({
        "Room.vst3/../../escaped.txt": b"x",
        "Room.vst3/Contents/x86_64-win/Room.vst3": X64,
    })
    entry = _entry_for(archive, ["Room.vst3"])
    install_entry(entry, root, download=_fake_download(archive))
    assert not (tmp_path / "escaped.txt").exists()
    assert (root / "Room.vst3" / "Contents" / "x86_64-win" / "Room.vst3").is_file()


def test_a_single_file_plugin_installs_as_itself(tmp_path: Path) -> None:
    entry = _entry_for(X64, [], kind="vst3")
    installed = install_entry(entry, tmp_path, download=_fake_download(X64))
    assert installed == [tmp_path / "Xfeed.vst3"]
    assert (tmp_path / "Xfeed.vst3").read_bytes() == X64


def test_add_a_plugin_i_downloaded_from_a_zip_keeps_the_64_bit_one(tmp_path: Path) -> None:
    picked = tmp_path / "nova.zip"
    picked.write_bytes(
        _zip({
            "TDR Nova (no installer)/VST3/Win32/TDR Nova.vst3": X86,
            "TDR Nova (no installer)/VST3/x64/TDR Nova.vst3": X64,
        })
    )
    root = tmp_path / "plugins"
    assert install_downloaded(picked, root) == [root / "TDR Nova.vst3"]
    assert (root / "TDR Nova.vst3").read_bytes() == X64


def test_add_a_plugin_i_downloaded_copies_a_whole_bundle(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path / "Downloads", "Room")
    root = tmp_path / "plugins"
    inner = bundle / "Contents" / "x86_64-win" / "Room.vst3"
    assert install_downloaded(inner, root) == [root / "Room.vst3"]  # picking the binary inside
    assert (root / "Room.vst3" / "Contents" / "x86_64-win" / "Room.vst3").is_file()


def test_add_a_plugin_i_downloaded_refuses_32_bit_and_other_files(tmp_path: Path) -> None:
    old = tmp_path / "Old.vst3"
    old.write_bytes(X86)
    with pytest.raises(PluginInstallError, match="32-bit"):
        install_downloaded(old, tmp_path / "plugins")
    other = tmp_path / "readme.txt"
    other.write_text("hi", encoding="utf-8")
    with pytest.raises(PluginInstallError):
        install_downloaded(other, tmp_path / "plugins")


def test_pe_check() -> None:
    assert is_64bit_pe(X64) and not is_64bit_pe(X86) and not is_64bit_pe(b"not a binary")


# -- signing is required once it has happened -----------------------------------


def test_a_signed_bundled_directory_turns_the_requirement_on() -> None:
    from quill.core.media.plugin_host import directory as module

    payload = _payload()
    if payload.get(SIGNATURE_FIELD):
        assert module.BUNDLED_SIGNATURE_REQUIRED, (
            "directory.json is signed: set BUNDLED_SIGNATURE_REQUIRED = True "
            "(scripts/sign_plugin_directory.py --require does it)"
        )


def test_once_required_an_unsigned_bundled_copy_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.media.plugin_host import directory as module

    monkeypatch.setattr(module, "BUNDLED_SIGNATURE_REQUIRED", True)
    text = json.dumps({k: v for k, v in _payload().items() if k != SIGNATURE_FIELD})
    with pytest.raises(PluginDirectoryError, match="not signed"):
        verify_directory_text(text, bundled=True)


# -- the plugin support download (the portable Player) -----------------------------


def test_the_support_manifest_is_a_placeholder_until_published() -> None:
    from quill.core.media.plugin_host.support import bundled_manifest_path, parse_manifest

    packages = parse_manifest(json.loads(bundled_manifest_path().read_text(encoding="utf-8")))
    assert packages and all(p.provides == ("pedalboard", "av") for p in packages)
    assert all(p.published or p.url == "" for p in packages)


def test_support_download_must_be_pinned_and_from_github() -> None:
    from quill.core.media.plugin_host.support import MANIFEST_SCHEMA, parse_manifest

    def row(**changes: object) -> dict[str, object]:
        base: dict[str, object] = {
            "python": "3.13",
            "platform": "win_amd64",
            "url": "https://github.com/Community-Access/quill/releases/download/x/s.zip",
            "sha256": "a" * 64,
            "size": 10,
        }
        base.update(changes)
        return {"schema": MANIFEST_SCHEMA, "packages": [base]}

    assert parse_manifest(row())[0].published
    with pytest.raises(PluginInstallError, match="github.com"):
        parse_manifest(row(url="https://example.com/s.zip"))
    with pytest.raises(PluginInstallError, match="SHA-256"):
        parse_manifest(row(sha256="nope"))


def test_support_installs_into_its_folder_and_is_found_there(tmp_path: Path) -> None:
    from quill.core.media.plugin_host.support import SupportPackage, install_support, missing

    archive = _zip({
        "fakeplug/__init__.py": b"",
        "fakeplug-1.dist-info/METADATA": b"Name: fakeplug",
        "../escaped.py": b"x",
    })
    package = SupportPackage(
        python="3.13",
        platform="win_amd64",
        version="1",
        url="https://github.com/a/b/releases/download/v1/support.zip",
        sha256=hashlib.sha256(archive).hexdigest(),
        size=len(archive),
        provides=("fakeplug",),
    )
    root = tmp_path / "support"
    assert missing(root, ["fakeplug"]) == ["fakeplug"]
    install_support(package, root, download=_fake_download(archive))
    assert (root / "fakeplug" / "__init__.py").is_file()
    assert not (tmp_path / "escaped.py").exists()
    assert missing(root, ["fakeplug"]) == []
    with pytest.raises(PluginInstallError, match="checksum"):
        install_support(package, root, download=_fake_download(archive + b"x"))
    unpublished = SupportPackage("3.13", "win_amd64", "1", "", "", 0, ())
    with pytest.raises(PluginInstallError, match="not available"):
        install_support(unpublished, root)
