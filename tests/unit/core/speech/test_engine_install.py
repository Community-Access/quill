"""Tests for the on-demand Faster Whisper engine installer (#669 follow-up)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from quill.core.speech import engine_install as ei


class _FakeResult:
    def __init__(self, returncode: int = 0, stdout: str = "", stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


@pytest.fixture(autouse=True)
def _restore_sys_path():
    before = list(sys.path)
    yield
    sys.path[:] = before


_ENGINE_MODULES = ("faster_whisper", "vosk", "kokoro_onnx", "sherpa_onnx", "mutagen")


def _make_runner(captured: dict, result: _FakeResult | None = None):
    """A pip stand-in that, on success, writes each engine module where pip would."""

    def runner(command, *, timeout_seconds):
        captured["command"] = list(command)
        captured["timeout"] = timeout_seconds
        answer = result if result is not None else _FakeResult()
        if answer.returncode == 0:
            target = Path(command[command.index("--target") + 1])
            for module in _ENGINE_MODULES:
                (target / module).mkdir(parents=True, exist_ok=True)
                (target / module / "__init__.py").write_text("", encoding="utf-8")
        return answer

    return runner


def test_install_builds_wheel_only_target_command(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    captured: dict = {}
    dest = tmp_path / "fw"
    out = ei.install_faster_whisper(
        dest_dir=dest,
        requirements=("faster-whisper>=1.0",),
        python_executable="py.exe",
        runner=_make_runner(captured),
    )
    cmd = captured["command"]
    assert out == dest and dest.is_dir()
    assert cmd[0] == "py.exe"
    assert cmd[1:4] == ["-m", "pip", "install"]
    assert "--only-binary=:all:" in cmd
    # pip writes into a sibling staging folder, never the live pack (#3322).
    assert "--target" in cmd and cmd[cmd.index("--target") + 1] == str(tmp_path / "fw.new")
    assert not (tmp_path / "fw.new").exists() and (dest / "faster_whisper").is_dir()
    assert "faster-whisper>=1.0" in cmd
    assert str(dest) in sys.path  # activated on success


def test_install_blocked_in_safe_mode(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(ei.EngineInstallError, match="Safe Mode"):
        ei.install_faster_whisper(dest_dir=tmp_path / "fw", runner=_make_runner({}))


def test_install_unsupported_runtime_raises(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "faster_whisper_install_supported", lambda: False)
    with pytest.raises(ei.EngineInstallError, match="pip is"):
        ei.install_faster_whisper(dest_dir=tmp_path / "fw", runner=_make_runner({}))


def test_install_nonzero_exit_surfaces_pip_output(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    runner = _make_runner({}, _FakeResult(returncode=1, stderr="No matching distribution"))
    with pytest.raises(ei.EngineInstallError, match="No matching distribution"):
        ei.install_faster_whisper(dest_dir=tmp_path / "fw", runner=runner)


def test_install_succeeds_but_not_importable_raises(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: False)
    with pytest.raises(ei.EngineInstallError, match="could not be imported"):
        ei.install_faster_whisper(dest_dir=tmp_path / "fw", runner=_make_runner({}))


def test_install_wraps_runner_exception(monkeypatch, tmp_path: Path) -> None:
    def boom(command, *, timeout_seconds):
        raise OSError("launch failed")

    with pytest.raises(ei.EngineInstallError, match="Could not run the installer"):
        ei.install_faster_whisper(dest_dir=tmp_path / "fw", runner=boom)


def test_install_vosk_falls_back_to_pypi_when_not_self_hosted(monkeypatch, tmp_path: Path) -> None:
    """With no uploaded assets-v1 wheel, Vosk installs from PyPI (no --no-index)."""
    monkeypatch.setattr(ei, "is_vosk_available", lambda: True)
    monkeypatch.setattr(ei, "_maybe_fetch_vosk_wheel", lambda progress: None)
    captured: dict = {}
    ei.install_vosk(
        dest_dir=tmp_path / "vosk", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "vosk>=0.3.45" in cmd
    assert "--no-index" not in cmd  # PyPI path may reach the index


def test_install_vosk_uses_self_hosted_wheel_when_pinned(monkeypatch, tmp_path: Path) -> None:
    """When a verified assets-v1 wheel is available, vosk is pinned to that file.

    The index stays enabled (no --no-index): vosk depends on ``cffi`` at install
    time, and --no-index + --target leaves pip with no source for cffi, failing
    with "No matching distribution found for cffi". Passing the wheel file path as
    the requirement still pins vosk itself to the verified wheel.
    """
    monkeypatch.setattr(ei, "is_vosk_available", lambda: True)
    wheel = tmp_path / "vosk-0.3.45-py3-none-win_amd64.whl"
    wheel.write_text("fake wheel", encoding="utf-8")
    monkeypatch.setattr(ei, "_maybe_fetch_vosk_wheel", lambda progress: wheel)
    captured: dict = {}
    ei.install_vosk(
        dest_dir=tmp_path / "vosk", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert str(wheel) in cmd  # pinned to our verified wheel
    assert "--no-index" not in cmd  # but deps (cffi) must be resolvable
    assert "vosk>=0.3.45" not in cmd


def test_maybe_fetch_vosk_wheel_returns_none_off_windows(monkeypatch) -> None:
    monkeypatch.setattr(ei.sys, "platform", "darwin")
    assert ei._maybe_fetch_vosk_wheel(None) is None


def test_vosk_asset_is_pinned_so_self_hosting_is_live() -> None:
    """The Vosk wheel is uploaded to assets-v1, so the asset is pinned and self-hosted."""
    from quill.core import release_assets

    assert release_assets.is_pinned(release_assets.ASSETS["vosk"]) is True


def test_maybe_fetch_vosk_wheel_fetches_when_pinned_on_windows(monkeypatch, tmp_path) -> None:
    """On Windows with a pinned asset, the wheel is fetched from assets-v1."""
    monkeypatch.setattr(ei.sys, "platform", "win32")
    from quill.core import release_assets

    wheel = tmp_path / "vosk-0.3.45-py3-none-win_amd64.whl"
    wheel.write_text("x", encoding="utf-8")
    calls: dict = {}

    def fake_fetch_file(component, dest_dir, **kwargs):
        calls["component"] = component
        return wheel

    monkeypatch.setattr(release_assets, "fetch_file", fake_fetch_file)
    assert ei._maybe_fetch_vosk_wheel(None) == wheel
    assert calls["component"] == "vosk"


def test_maybe_fetch_vosk_wheel_falls_back_when_unpinned(monkeypatch) -> None:
    """If the asset were unpinned (e.g. cleared), we fall back to PyPI (None)."""
    monkeypatch.setattr(ei.sys, "platform", "win32")
    from quill.core import release_assets

    monkeypatch.setitem(
        release_assets.ASSETS,
        "vosk",
        release_assets.ReleaseAsset("vosk", "assets-v1", "vosk.whl", ""),
    )
    assert ei._maybe_fetch_vosk_wheel(None) is None


def test_maybe_fetch_vosk_wheel_degrades_to_none_on_fetch_error(monkeypatch) -> None:
    """A download/verify failure never breaks the install — it falls back to PyPI."""
    monkeypatch.setattr(ei.sys, "platform", "win32")
    from quill.core import release_assets

    def boom(component, dest_dir, **kwargs):
        raise release_assets.ReleaseAssetError("network down")

    monkeypatch.setattr(release_assets, "fetch_file", boom)
    assert ei._maybe_fetch_vosk_wheel(None) is None


def test_activate_engine_packs_adds_nonempty_dir(monkeypatch, tmp_path: Path) -> None:
    pack = tmp_path / "fw"
    pack.mkdir()
    (pack / "marker.txt").write_text("x", encoding="utf-8")
    monkeypatch.setattr(ei, "faster_whisper_pack_dir", lambda: pack)
    # Never the real one: activate_engine_packs also installs the yt-dlp
    # import override, and on a machine that has run Update YouTube Support
    # that finder is real and outlives this test (test_yt_dlp_pack_priority
    # then measures the wrong thing).
    monkeypatch.setattr(ei, "yt_dlp_pack_dir", lambda: tmp_path / "no-yt-dlp")
    ei.activate_engine_packs()
    assert str(pack) in sys.path
    # Idempotent: a second call does not duplicate the entry.
    ei.activate_engine_packs()
    assert sys.path.count(str(pack)) == 1


def test_activate_engine_packs_skips_missing_or_empty(monkeypatch, tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(ei, "faster_whisper_pack_dir", lambda: empty)
    monkeypatch.setattr(ei, "yt_dlp_pack_dir", lambda: tmp_path / "no-yt-dlp")
    ei.activate_engine_packs()
    assert str(empty) not in sys.path
    missing = tmp_path / "missing"
    monkeypatch.setattr(ei, "faster_whisper_pack_dir", lambda: missing)
    ei.activate_engine_packs()
    assert str(missing) not in sys.path


def test_kokoro_install_logs_pip_failure(tmp_path: Path, caplog) -> None:
    """A failed pip exit is logged with the stderr tail, so Help > Save
    Diagnostics captures the real cause instead of only a transient status-bar
    line (the gap behind Richard's "Kokoro download does nothing" report)."""
    runner = _make_runner(
        {}, _FakeResult(returncode=1, stderr="No matching distribution found for kokoro-onnx")
    )
    with caplog.at_level("ERROR", logger="quill.core.speech.engine_install"):
        with pytest.raises(ei.EngineInstallError):
            ei.install_kokoro_onnx(
                dest_dir=tmp_path / "kok", python_executable="py.exe", runner=runner
            )
    assert any(
        "Kokoro ONNX install failed" in r.getMessage()
        and "No matching distribution" in r.getMessage()
        for r in caplog.records
    )


def test_kokoro_install_logs_runner_launch_failure(tmp_path: Path, caplog) -> None:
    """When pip cannot even be launched, the traceback is logged too."""

    def boom(command, *, timeout_seconds):
        raise OSError("launch failed")

    with caplog.at_level("ERROR", logger="quill.core.speech.engine_install"):
        with pytest.raises(ei.EngineInstallError, match="Could not run the installer"):
            ei.install_kokoro_onnx(
                dest_dir=tmp_path / "kok", python_executable="py.exe", runner=boom
            )
    assert any("pip runner could not start" in r.getMessage() for r in caplog.records)


def test_kokoro_install_uses_bundled_wheelhouse_offline(monkeypatch, tmp_path: Path) -> None:
    """When the Offline Edition's local wheelhouse is present, install_kokoro_onnx
    resolves entirely from disk (--no-index --find-links) instead of PyPI."""
    wheelhouse = tmp_path / "app-root" / "wheels" / "kokoro"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "kokoro_onnx-0.5.0-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_kokoro_onnx_available", lambda: True)
    captured: dict = {}
    ei.install_kokoro_onnx(
        dest_dir=tmp_path / "kok", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" in cmd
    assert "--find-links" in cmd and cmd[cmd.index("--find-links") + 1] == str(wheelhouse)


def test_kokoro_install_falls_back_to_pypi_without_wheelhouse(monkeypatch, tmp_path: Path) -> None:
    """No bundled wheelhouse (the regular installer, portable, or a source run)
    means the existing live-PyPI install path is unchanged."""
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setattr("quill.core.speech.patched_wheels.patched_wheels_dir", lambda: None)
    monkeypatch.setattr(ei, "is_kokoro_onnx_available", lambda: True)
    captured: dict = {}
    ei.install_kokoro_onnx(
        dest_dir=tmp_path / "kok", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" not in cmd
    assert "--find-links" not in cmd


def test_kokoro_floor_never_lets_pip_settle_on_the_uncapped_0_4_7() -> None:
    """Every PyPI kokoro-onnx from 0.5.0 on caps Requires-Python <3.14, so a
    loose floor resolves to 0.4.7 on 3.14 without a word. 0.6.1 is the version
    QUILL's patched wheel provides."""
    assert "kokoro-onnx>=0.6.1" in ei._KOKORO_ONNX_REQUIREMENTS


def test_kokoro_install_adds_patched_wheels_beside_pypi(monkeypatch, tmp_path: Path) -> None:
    """With no offline wheelhouse, the patched kokoro-onnx wheel is offered as an
    extra --find-links while PyPI still supplies onnxruntime and the rest, so
    --no-index must not appear."""
    patched = tmp_path / "app-root" / "wheels" / "patched"
    patched.mkdir(parents=True)
    (patched / "kokoro_onnx-0.6.1-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_kokoro_onnx_available", lambda: True)
    captured: dict = {}
    ei.install_kokoro_onnx(
        dest_dir=tmp_path / "kok", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" not in cmd
    assert cmd[cmd.index("--find-links") + 1] == str(patched)


def test_patched_wheels_dir_falls_back_to_the_repo_vendor_wheels(monkeypatch) -> None:
    """A source run has no app root; the repo's vendor/wheels carries the wheel."""
    from quill.core.speech import patched_wheels as pw

    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    assert pw.patched_wheels_dir() == pw.SOURCE_VENDOR_WHEELS
    assert any(pw.SOURCE_VENDOR_WHEELS.glob("kokoro_onnx-*.whl"))


def test_patched_wheels_dir_none_when_nothing_is_staged(monkeypatch, tmp_path: Path) -> None:
    from quill.core.speech import patched_wheels as pw

    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path))
    monkeypatch.setattr(pw, "SOURCE_VENDOR_WHEELS", tmp_path / "no-vendor")
    assert pw.patched_wheels_dir() is None


def test_kokoro_install_ignores_wheelhouse_when_requirements_overridden(
    monkeypatch, tmp_path: Path
) -> None:
    """An explicit `requirements` override (tests / advanced callers) is used
    as-is, matching the Vosk pinned-wheel pattern -- it skips the bundled
    wheelhouse lookup entirely rather than mixing the two."""
    wheelhouse = tmp_path / "app-root" / "wheels" / "kokoro"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "kokoro_onnx-0.5.0-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_kokoro_onnx_available", lambda: True)
    captured: dict = {}
    ei.install_kokoro_onnx(
        dest_dir=tmp_path / "kok",
        requirements=("kokoro-onnx==0.5.0",),
        python_executable="py.exe",
        runner=_make_runner(captured),
    )
    cmd = captured["command"]
    assert "--no-index" not in cmd
    assert "kokoro-onnx==0.5.0" in cmd


def test_bundled_wheelhouse_dir_none_without_app_root(monkeypatch) -> None:
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    assert ei._bundled_wheelhouse_dir("kokoro") is None


def test_bundled_wheelhouse_dir_none_when_empty(monkeypatch, tmp_path: Path) -> None:
    empty = tmp_path / "wheels" / "kokoro"
    empty.mkdir(parents=True)
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path))
    assert ei._bundled_wheelhouse_dir("kokoro") is None


def test_bundled_wheelhouse_dir_found_when_populated(monkeypatch, tmp_path: Path) -> None:
    wheelhouse = tmp_path / "wheels" / "kokoro"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "soundfile-0.14.0-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path))
    assert ei._bundled_wheelhouse_dir("kokoro") == wheelhouse


def test_bundled_wheelhouse_dir_is_name_scoped(monkeypatch, tmp_path: Path) -> None:
    """Each engine's wheelhouse is independent -- a populated kokoro wheelhouse
    must not be mistaken for a faster-whisper one."""
    kokoro = tmp_path / "wheels" / "kokoro"
    kokoro.mkdir(parents=True)
    (kokoro / "kokoro_onnx-0.5.0-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path))
    assert ei._bundled_wheelhouse_dir("faster-whisper") is None


def test_faster_whisper_install_uses_bundled_wheelhouse_offline(
    monkeypatch, tmp_path: Path
) -> None:
    wheelhouse = tmp_path / "app-root" / "wheels" / "faster-whisper"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "faster_whisper-1.0-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    captured: dict = {}
    ei.install_faster_whisper(
        dest_dir=tmp_path / "fw", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" in cmd
    assert "--find-links" in cmd and cmd[cmd.index("--find-links") + 1] == str(wheelhouse)


def test_mp3_install_uses_bundled_wheelhouse_offline(monkeypatch, tmp_path: Path) -> None:
    wheelhouse = tmp_path / "app-root" / "wheels" / "mp3"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "mutagen-1.48.1-py3-none-any.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_mp3_available", lambda: True)
    captured: dict = {}
    ei.install_mp3_support(
        dest_dir=tmp_path / "mp3", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" in cmd
    assert "--find-links" in cmd and cmd[cmd.index("--find-links") + 1] == str(wheelhouse)


def test_vosk_install_prefers_bundled_wheelhouse_over_pinned_wheel(
    monkeypatch, tmp_path: Path
) -> None:
    """The wheelhouse also captures vosk's transitive cffi dependency (a full
    `pip download` closure), so --no-index is finally safe for Vosk here --
    unlike the single pinned assets-v1 wheel path below it, which cannot."""
    wheelhouse = tmp_path / "app-root" / "wheels" / "vosk"
    wheelhouse.mkdir(parents=True)
    (wheelhouse / "vosk-0.3.45-py3-none-win_amd64.whl").write_bytes(b"x")
    (wheelhouse / "cffi-1.16.0-cp313-cp313-win_amd64.whl").write_bytes(b"x")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "app-root"))
    monkeypatch.setattr(ei, "is_vosk_available", lambda: True)

    def fail_if_called(progress):
        raise AssertionError("assets-v1 pinned-wheel fetch should not run when a wheelhouse exists")

    monkeypatch.setattr(ei, "_maybe_fetch_vosk_wheel", fail_if_called)
    captured: dict = {}
    ei.install_vosk(
        dest_dir=tmp_path / "vosk", python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert "--no-index" in cmd
    assert "--find-links" in cmd and cmd[cmd.index("--find-links") + 1] == str(wheelhouse)
    assert "vosk>=0.3.45" in cmd


def test_install_mp3_support_builds_wheel_only_command(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_mp3_available", lambda: True)
    captured: dict = {}
    dest = tmp_path / "mp3"
    out = ei.install_mp3_support(
        dest_dir=dest, python_executable="py.exe", runner=_make_runner(captured)
    )
    cmd = captured["command"]
    assert out == dest and dest.is_dir()
    assert cmd[1:4] == ["-m", "pip", "install"]
    assert "mutagen>=1.48.1" in cmd
    assert str(dest) in sys.path  # activated on success


def test_install_mp3_support_blocked_in_safe_mode(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(ei.EngineInstallError, match="Safe Mode"):
        ei.install_mp3_support(dest_dir=tmp_path / "mp3", runner=_make_runner({}))


def test_install_yt_dlp_needs_no_pip(monkeypatch, tmp_path: Path) -> None:
    """The repair must work in the shared runtime and the portable, neither of
    which carries pip: it hands off to yt_dlp_update, never to a subprocess."""
    from quill.core.speech import yt_dlp_update

    calls: dict = {}

    def fake_repair(dest, *, floor, progress, fetch, download):
        calls.update(dest=dest, floor=floor)
        return "2099.1.1"

    monkeypatch.setattr(yt_dlp_update, "repair", fake_repair)
    monkeypatch.setattr(ei, "_default_runner", lambda *a, **k: pytest.fail("pip ran"))
    dest = tmp_path / "ytdlp"
    assert ei.install_yt_dlp(dest_dir=dest) == dest
    assert calls == {"dest": dest, "floor": ei._YT_DLP_REQUIREMENTS[0].split(">=")[1]}
    assert ei.yt_dlp_install_supported() is True


def test_install_yt_dlp_already_current_is_its_own_answer(monkeypatch, tmp_path: Path) -> None:
    from quill.core.speech import yt_dlp_update

    def fake_repair(*_a, **_k):
        raise yt_dlp_update.YtDlpAlreadyCurrent("already the newest version (2026.08.19)")

    monkeypatch.setattr(yt_dlp_update, "repair", fake_repair)
    with pytest.raises(ei.YtDlpAlreadyCurrent, match="newest"):
        ei.install_yt_dlp(dest_dir=tmp_path / "ytdlp")


def test_install_yt_dlp_failure_is_coded(monkeypatch, tmp_path: Path) -> None:
    from quill.core.speech import yt_dlp_update

    def fake_repair(*_a, **_k):
        raise yt_dlp_update.YtDlpRepairError("offline")

    monkeypatch.setattr(yt_dlp_update, "repair", fake_repair)
    with pytest.raises(ei.EngineInstallError, match="offline") as info:
        ei.install_yt_dlp(dest_dir=tmp_path / "ytdlp")
    assert not isinstance(info.value, ei.YtDlpAlreadyCurrent)


def test_install_yt_dlp_blocked_in_safe_mode(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(ei.EngineInstallError, match="Safe Mode"):
        ei.install_yt_dlp(dest_dir=tmp_path / "ytdlp")


def test_yt_dlp_pack_registered_for_startup_activation() -> None:
    assert ei.yt_dlp_pack_dir() in ei._known_pack_dirs()


# -- review #3322: a failed update never touches the working pack ------------


def _working_pack(dest: Path) -> Path:
    (dest / "faster_whisper").mkdir(parents=True)
    marker = dest / "faster_whisper" / "__init__.py"
    marker.write_text("VERSION = 'old'", encoding="utf-8")
    return marker


def test_first_install_lands_whole(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    dest = tmp_path / "fw"
    ei.install_faster_whisper(dest_dir=dest, python_executable="py.exe", runner=_make_runner({}))
    assert (dest / "faster_whisper" / "__init__.py").is_file()
    assert not (tmp_path / "fw.new").exists() and not (tmp_path / "fw.old").exists()


def test_a_successful_update_replaces_the_pack(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    dest = tmp_path / "fw"
    marker = _working_pack(dest)
    ei.install_faster_whisper(dest_dir=dest, python_executable="py.exe", runner=_make_runner({}))
    assert marker.read_text(encoding="utf-8") == ""  # the new tree
    assert not (tmp_path / "fw.old").exists()


@pytest.mark.parametrize(
    "runner",
    [
        _make_runner({}, _FakeResult(returncode=1, stderr="network dropped")),
        _make_runner({}, _FakeResult(returncode=-9, stderr="timed out")),
    ],
)
def test_a_failed_or_timed_out_update_leaves_the_working_pack(
    monkeypatch, tmp_path: Path, runner
) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    dest = tmp_path / "fw"
    marker = _working_pack(dest)
    with pytest.raises(ei.EngineInstallError):
        ei.install_faster_whisper(dest_dir=dest, python_executable="py.exe", runner=runner)
    assert marker.read_text(encoding="utf-8") == "VERSION = 'old'"


def test_a_cancelled_install_that_left_half_a_tree_is_never_promoted(
    monkeypatch, tmp_path: Path
) -> None:
    """The runner dies part way: the staging folder holds no module and no marker."""
    monkeypatch.setattr(ei, "faster_whisper_pack_dir", lambda: tmp_path / "fw")
    monkeypatch.setattr(ei, "_known_pack_dirs", lambda: (tmp_path / "fw",))
    dest = tmp_path / "fw"
    marker = _working_pack(dest)

    def cancelled(command, *, timeout_seconds):
        target = Path(command[command.index("--target") + 1])
        (target / "half").mkdir(parents=True)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        ei.install_faster_whisper(dest_dir=dest, python_executable="py.exe", runner=cancelled)
    ei.activate_engine_packs()  # next start
    assert not (tmp_path / "fw.new").exists()
    assert marker.read_text(encoding="utf-8") == "VERSION = 'old'"


def test_an_install_missing_its_module_is_refused_and_the_pack_kept(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    dest = tmp_path / "fw"
    marker = _working_pack(dest)

    def empty(command, *, timeout_seconds):
        return _FakeResult()

    with pytest.raises(ei.EngineInstallError, match="not in it"):
        ei.install_faster_whisper(dest_dir=dest, python_executable="py.exe", runner=empty)
    assert marker.read_text(encoding="utf-8") == "VERSION = 'old'"
    assert not (tmp_path / "fw.new").exists()


def test_a_locked_pack_is_kept_and_the_update_waits_for_the_next_start(
    monkeypatch, tmp_path: Path
) -> None:
    from quill.core.speech import engine_pack_staging

    monkeypatch.setattr(ei, "is_faster_whisper_available", lambda: True)
    dest = tmp_path / "fw"
    marker = _working_pack(dest)
    real_replace = engine_pack_staging.os.replace

    def locked(src, dst):  # Windows refuses to move a folder with a loaded DLL
        if Path(src) == dest:
            raise PermissionError(13, "in use")
        return real_replace(src, dst)

    monkeypatch.setattr(engine_pack_staging.os, "replace", locked)
    with pytest.raises(ei.EngineInstallError, match="next time the app starts"):
        ei.install_faster_whisper(
            dest_dir=dest, python_executable="py.exe", runner=_make_runner({})
        )
    assert marker.read_text(encoding="utf-8") == "VERSION = 'old'"

    # Next start, nothing holds the pack: the verified update takes its place.
    monkeypatch.setattr(engine_pack_staging.os, "replace", real_replace)
    monkeypatch.setattr(ei, "_known_pack_dirs", lambda: (dest,))
    ei.activate_engine_packs()
    assert marker.read_text(encoding="utf-8") == ""
    assert not (tmp_path / "fw.new").exists()


def test_a_failed_second_rename_puts_the_old_pack_back(monkeypatch, tmp_path: Path) -> None:
    from quill.core.speech import engine_pack_staging

    dest = tmp_path / "fw"
    marker = _working_pack(dest)
    staging = engine_pack_staging.begin_staging(dest)
    (staging / "faster_whisper").mkdir()
    real_replace = engine_pack_staging.os.replace

    def second_fails(src, dst):
        if Path(src) == staging:
            raise OSError("disk full")
        return real_replace(src, dst)

    monkeypatch.setattr(engine_pack_staging.os, "replace", second_fails)
    with pytest.raises(ei.EngineInstallError):
        engine_pack_staging.promote(dest, "faster_whisper")
    assert marker.read_text(encoding="utf-8") == "VERSION = 'old'"
