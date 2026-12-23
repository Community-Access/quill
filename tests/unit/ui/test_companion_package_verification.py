"""The shared companion offer must verify the selected package before using it."""

import hashlib
import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import app_launcher
from quill.core import companion_install as ci
from quill.core.updater import signature_policy
from quill.platform.windows.authenticode import VALID, SignatureCheck
from quill.ui.companion_offer import try_open_or_offer


def _portable_zip() -> bytes:
    """A real (tiny) portable zip: one program and a page that is not one."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("QuillRadio/QuillRadio.exe", b"MZ" + b"\0" * 62)
        archive.writestr("QuillRadio/readme.txt", "not a program")
    return buffer.getvalue()


@pytest.mark.parametrize("portable", [False, True])
@pytest.mark.parametrize("checksum", ["missing", "malformed", "mismatch", "matching"])
def test_companion_command_checks_the_selected_download(tmp_path, monkeypatch, portable, checksum):
    data = _portable_zip() if portable else b"MZ synthetic Radio installer"
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    filename = "Quill-Radio-" + ("Portable-3.0.4.zip" if portable else "Setup-3.0.4.exe")
    url = "https://github.com/Community-Access/quill/releases/download/fixture/" + filename
    item = {"name": filename, "browser_download_url": url}
    if checksum != "missing":
        item["digest"] = {
            "matching": digest,
            "mismatch": "sha256:" + "0" * 64,
            "malformed": "sha256:incomplete",
        }[checksum]
    other = {"name": "other.zip", "browser_download_url": url + ".other", "digest": digest}
    asset = ci.resolve_companion_asset("radio", [{"assets": [other, item]}], portable=portable)
    assert asset is not None
    monkeypatch.setattr(ci, "fetch_companion_asset", lambda key: asset)
    monkeypatch.setattr(ci, "can_offer_download", lambda key: True)
    monkeypatch.setattr(app_launcher, "launch_app", lambda key: False)
    monkeypatch.setattr(ci, "sys", SimpleNamespace(executable=str(tmp_path / "Cast" / "Cast.exe")))
    target = tmp_path / filename
    target.write_bytes(b"previous copy")
    events = []

    def response(request, timeout):
        assert request.full_url == url
        events.append("download")
        result = io.BytesIO(data)
        result.headers = {"Content-Length": str(len(data))}
        return result

    def submit(name, work, on_success, on_failure):
        on_success(name, work())

    monkeypatch.setattr(ci.updates, "_open_validating_redirects", response)
    # Windows says the download is the family's, so only the checksum decides here
    # (the refusals are tests/unit/core/test_update_signature_policy.py).
    checked = []

    def family_signed(path):
        checked.append(Path(path).name)
        return SignatureCheck(VALID, signer="Jeffrey Bishop")

    monkeypatch.setattr(signature_policy, "default_verify", family_signed)

    def record(action, package):
        assert Path(package).read_bytes() == data
        events.append(action)

    monkeypatch.setattr(ci.os, "startfile", lambda p: record("run", p), raising=False)
    monkeypatch.setattr(ci.updates, "extract_portable_update", lambda p, d: record("extract", p))
    messages = []
    host = SimpleNamespace(
        _task_manager=SimpleNamespace(submit=submit),
        _wx=SimpleNamespace(YES=1, YES_NO=2, ICON_QUESTION=4),
        _show_message_box=lambda *args: 1,
        _announce=messages.append,
    )
    try_open_or_offer(host, "radio")
    assert not list(tmp_path.glob("*.partial"))
    assert target.read_bytes() == b"previous copy"
    if checksum == "matching":
        assert events == ["download", "extract" if portable else "run"]
        # The installer is checked under the unique name it was downloaded to.
        assert [Path(n).suffix for n in checked] == [".exe"]
        expected = "QuillRadio.exe" if portable else checked[0]
        assert checked[0] == expected and (portable or checked[0].startswith("quill-companion-"))
    else:
        assert events == (["download"] if checksum == "mismatch" else [])
        assert list(tmp_path.iterdir()) == [target]
        assert "checksum" in messages[-1].lower()
        assert checked == []  # never asked about a download that failed its checksum
