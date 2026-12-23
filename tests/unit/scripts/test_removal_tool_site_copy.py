"""The signed Emergency Removal Tool: the site's copy is current, and QuillVille ships it.

``scripts/sign_removal_tool.py check`` is the drift check: the site copy
(``docs/site/tools/QuillRemovalTool.ps1``) without its signature block must be
``tools/QuillRemovalTool.ps1``, its ``.sha256`` must match it, and the guide
and the FAQ must quote that digest. QuillVille's build stages that copy into
its own ``tools`` folder, signs it again under ``-Sign``, and its installer
installs it.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from scripts import sign_removal_tool as srt

_ROOT = Path(__file__).resolve().parents[3]
_QV = _ROOT / "standalone" / "quillville"


def test_the_site_copy_is_current_signed_and_quoted() -> None:
    assert srt.problems() == []


def test_the_site_copy_carries_a_signature_block() -> None:
    data = srt.SITE_COPY.read_bytes()
    assert srt.unsigned_body(data) is not None
    assert b"# SIG # End signature block" in data


def _world(tmp_path: Path, body: bytes) -> dict[str, object]:
    source = tmp_path / "QuillRemovalTool.ps1"
    source.write_bytes(b"Write-Output 'tool'\n")
    site = tmp_path / "site" / "QuillRemovalTool.ps1"
    site.parent.mkdir()
    site.write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()
    sha = site.with_name(site.name + ".sha256")
    sha.write_text(srt.hash_line(digest), encoding="ascii")
    doc = tmp_path / "guide.md"
    doc.write_text(f"SHA-256: `{digest}`\n", encoding="utf-8")
    return {"source": source, "site_copy": site, "site_hash": sha, "docs": (doc,)}


_BLOCK = b"\r\n# SIG # Begin signature block\r\n# MIIabc\r\n# SIG # End signature block\r\n"


def test_a_current_copy_passes_with_either_line_ending(tmp_path: Path) -> None:
    assert srt.problems(**_world(tmp_path, b"Write-Output 'tool'\n" + _BLOCK)) == []  # type: ignore[arg-type]
    other = tmp_path / "crlf"
    other.mkdir()
    assert srt.problems(**_world(other, b"Write-Output 'tool'\r\n" + _BLOCK)) == []  # type: ignore[arg-type]


def test_an_edited_tool_makes_the_site_copy_stale(tmp_path: Path) -> None:
    found = srt.problems(**_world(tmp_path, b"Write-Output 'old tool'\n" + _BLOCK))  # type: ignore[arg-type]
    assert any("stale" in line for line in found)


def test_an_unsigned_site_copy_fails(tmp_path: Path) -> None:
    found = srt.problems(**_world(tmp_path, b"Write-Output 'tool'\n"))  # type: ignore[arg-type]
    assert any("no signature block" in line for line in found)


def test_a_wrong_digest_in_the_hash_file_or_the_docs_fails(tmp_path: Path) -> None:
    world = _world(tmp_path, b"Write-Output 'tool'\n" + _BLOCK)
    Path(str(world["site_hash"])).write_text(srt.hash_line("0" * 64), encoding="ascii")
    (doc,) = world["docs"]  # type: ignore[misc]
    doc.write_text("SHA-256: `" + "1" * 64 + "`\n", encoding="utf-8")
    found = srt.problems(**world)  # type: ignore[arg-type]
    assert any("does not match" in line for line in found)
    assert any("does not quote" in line for line in found)


def test_quillville_build_checks_stages_and_signs_the_tool() -> None:
    text = (_QV / "scripts" / "build_release.ps1").read_text(encoding="utf-8")
    check = text.find('sign_removal_tool.py") check')
    stage = text.find(
        'Copy-Item -LiteralPath (Join-Path $QuillRepo "docs\\site\\tools\\QuillRemovalTool.ps1")'
    )
    sign = text.find("$signer sign-build $sharedRuntimeDist $appDir $removalTool")
    zip_step = text.find("tar.exe")
    assert -1 < check < stage < sign < zip_step, "check, stage and sign the tool before packing"
    assert '$removalTool = Join-Path $appDir "tools\\QuillRemovalTool.ps1"' in text


def test_quillville_installer_installs_the_tool_beside_the_program() -> None:
    text = (_QV / "installer" / "quill-quillville.iss").read_text(encoding="utf-8-sig")
    assert (
        'Source: "..\\dist\\QuillVille\\tools\\QuillRemovalTool.ps1"; DestDir: "{app}\\tools"; '
        "Components: main" in text
    )


def test_the_site_copy_keeps_its_exact_bytes_in_git() -> None:
    attributes = (_ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "docs/site/tools/QuillRemovalTool.ps1 -text" in attributes
    assert "docs/site/tools/QuillRemovalTool.ps1.sha256 -text" in attributes
