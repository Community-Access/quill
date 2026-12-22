from quill.io.scanning.scanner_profiles import (
    ScannerProfile,
    copy_profile,
    delete_profile,
    load_profiles,
    rename_profile,
    restore_builtin_profiles,
    save_profile,
)


def test_named_scanner_profile_round_trip(tmp_path):
    profile = ScannerProfile(
        name="Archive feeder",
        device="device",
        source="source",
        dpi=600,
        color="color",
        duplex=True,
        timeout=120,
        countdown=30,
        skip_blank=False,
        read_ready=False,
        deferred_ocr=True,
        original_format="png",
        category="Archive",
    )
    target = save_profile(tmp_path, profile)
    assert target.is_file()
    assert load_profiles(tmp_path) == (profile,)


def test_profile_copy_delete_and_limit(tmp_path):
    original = ScannerProfile("Original", "device", "source")
    save_profile(tmp_path, original)
    copied = copy_profile(original, "Copy")
    save_profile(tmp_path, copied)
    assert [profile.name for profile in load_profiles(tmp_path)] == ["Copy", "Original"]
    assert delete_profile(tmp_path, "Copy")
    assert [profile.name for profile in load_profiles(tmp_path)] == ["Original"]


def test_profile_can_be_renamed(tmp_path):
    original = ScannerProfile("Original", "device", "source")
    save_profile(tmp_path, original)
    renamed = rename_profile(tmp_path, original, "Renamed")
    assert renamed.name == "Renamed"
    assert [profile.name for profile in load_profiles(tmp_path)] == ["Renamed"]


def test_restore_builtins_keeps_user_profiles(tmp_path):
    own = ScannerProfile("My archive", "device", "source", kind="archive")
    save_profile(tmp_path, own)
    restored = restore_builtin_profiles(tmp_path)
    assert any(profile.builtin for profile in restored)
    assert any(profile.name == own.name and not profile.builtin for profile in restored)
    assert all(
        profile.kind
        in (
            "scan-read",
            "background",
            "feeder",
            "timed",
            "book",
            "image-only",
            "batch",
            "mail",
            "archive",
        )
        for profile in restored
    )
