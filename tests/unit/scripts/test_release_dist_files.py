"""Only the requested app and exact version belong to a local distribution."""

from pathlib import Path

import pytest

from quill.tools import release_feed as rf


def _files(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_bytes(b"fixture")


@pytest.mark.parametrize("version", ["3.2.0", "3.2.0+2"])
def test_choose_only_this_radio_build(tmp_path: Path, version: str) -> None:
    wanted = ["Quill-Radio-Portable-3.2.0.zip", "Quill-Radio-Setup-Shared-3.2.0.exe"]
    _files(
        tmp_path,
        *wanted,
        "Quill-Radio-Setup-3.2.0-beta.1.exe",
        "Quill-Radio-Setup-13.2.0.exe",
        "Quill-Radio-Setup-3.2.0-dev.20261126.1.exe",
        "Quill-Radio-Setup-3.2.01.exe",
        "Quill-Radio-Portable-3.2.0-rc.2.zip",
        "Quill-Radio-Portable-3.2.0-copy.zip",
        "QUILL-Cast-Setup-Shared-3.2.0.exe",
    )
    (tmp_path / "Quill-Radio-Setup-3.2.0.exe").mkdir()
    assert [p.name for p in rf.dist_files(tmp_path, "radio", version)] == wanted


def test_cast_preview_keeps_only_exact_preview_and_build_record(tmp_path: Path) -> None:
    version = "2.0.0-dev.20261212.1"
    wanted = [
        f"QUILL-Cast-Portable-{version}.zip",
        f"QUILL-Cast-Setup-Shared-{version}.exe",
        f"QUILL-Cast-{version}-build.json",
    ]
    _files(tmp_path, *wanted, f"QUILL-Cast-Setup-{version}0.exe", "QUILL-Cast-Portable-2.0.0.zip")
    assert [p.name for p in rf.dist_files(tmp_path, "cast", version)] == sorted(wanted)


def test_a_machine_named_build_is_collected_and_a_stray_suffix_is_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """QUILL Scan's files carry the machine after the version, and its installed
    copies look for exactly those names (docs/release/upgrade-path-contract.md)."""
    monkeypatch.setitem(
        rf.FEED_APPS,
        "quillscan",
        rf.AppRelease("quillscan", "QUILL Scan", "quill-quillscan-v", "QuillScan", "", "", ""),
    )
    wanted = ["QuillScan-Portable-1.3.0-amd64.zip", "QuillScan-Setup-1.3.0-x64os.exe"]
    _files(
        tmp_path, *wanted, "QuillScan-Setup-1.3.0-beta.1.exe", "QuillScan-Setup-1.3.01-x64os.exe"
    )
    assert [p.name for p in rf.dist_files(tmp_path, "quillscan", "1.3.0+1")] == wanted


def test_shared_prefix_never_collects_another_products_packages(tmp_path: Path) -> None:
    _files(tmp_path, "Quill-Radio-Setup-Shared-3.2.0.exe", "QUILL-Cast-Portable-3.2.0.zip")
    assert rf.dist_files(tmp_path, "quill", "3.2.0") == []


def test_radio_preview_refuses_a_folder_with_only_other_builds(tmp_path: Path) -> None:
    from scripts import publish_release

    dist = tmp_path / "dist"
    dist.mkdir()
    _files(dist, "Quill-Radio-Setup-Shared-3.2.0-beta.2.exe", "Quill-Radio-Portable-13.2.0.zip")
    messages: list[str] = []
    previews = []
    inspected = []

    def check_fixture(path: Path) -> bool:
        inspected.append(path.name)
        return path.read_bytes() == b"fixture"

    def listing(args: list[str]) -> str:
        assert args == [
            "api",
            f"repos/{rf.MAIN_REPO}/releases?per_page=100",
            "--paginate",
            "--slurp",
        ]
        return "[]"

    def preview() -> int:
        return publish_release.run(
            [
                "--app",
                "radio",
                "--version",
                "3.2.0",
                "--channel",
                "beta",
                "--dist",
                str(dist),
                "--dry-run",
            ],
            gh=listing,
            root=tmp_path,
            seed_reader=lambda _: pytest.fail("unexpected signing request"),
            authenticode=check_fixture,
            out=messages.append,
            feed_preview=previews.append,
        )

    assert preview() == 1
    assert any("No installer or portable file" in line for line in messages)
    assert not previews
    assert not inspected
    wanted = "Quill-Radio-Portable-3.2.0.zip"
    _files(dist, wanted)
    assert preview() == 0, messages
    assert [asset.name for asset in previews[0].releases[0].assets] == [wanted]
    assert inspected == [wanted]
    assert not (tmp_path / "docs").exists()
