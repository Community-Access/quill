"""WinGet package templates keep the first-party updater safeguards."""

from __future__ import annotations

import re
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from quill.core.release_tags import release_tag
from scripts.winget.manifests import (
    build_manifest_draft,
    inno_uninstall_key,
    load_catalog,
    validate_manifest_files,
    validate_templates,
    yaml_scalar,
)
from scripts.winget.prepare import resolve_app
from scripts.winget.submit import _branch_name

REPO_ROOT = Path(__file__).resolve().parents[3]
DRAFTS = REPO_ROOT / "packaging" / "winget" / "drafts" / "manifests"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "winget-submit.yml"
RADIO_KEY = "'{35DAB52F-94BB-475C-BA97-A5059C85B3D1}}_is1'"


def _release(
    *,
    tag: str = "quill-radio-v3.0.4",
    version: str = "3.0.4",
    asset: str | None = None,
) -> dict[str, object]:
    name = asset or f"Quill-Radio-Setup-Shared-{version}.exe"
    return {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "html_url": f"https://github.com/Community-Access/quill/releases/tag/{tag}",
        "published_at": "2026-11-12T18:00:00Z",
        "assets": [
            {
                "name": name,
                "browser_download_url": (
                    f"https://github.com/Community-Access/quill/releases/download/{tag}/{name}"
                ),
                "digest": "sha256:" + "a" * 64,
            }
        ],
    }


def _installer(files: dict[str, str]) -> str:
    return next(text for text in files.values() if "ManifestType: installer" in text)


def _locale(files: dict[str, str]) -> str:
    return next(text for text in files.values() if "ManifestType: defaultLocale" in text)


def test_templates_keep_schema_and_updater_guards() -> None:
    validate_templates()


def test_stable_release_renders_one_consistent_three_file_set() -> None:
    draft = build_manifest_draft(_release(), "radio")

    assert draft.package_id == "CommunityAccess.QuillRadio"
    assert draft.package_version == "3.0.4"
    assert set(draft.files) == {
        "manifests/c/CommunityAccess/QuillRadio/3.0.4/CommunityAccess.QuillRadio.version.yaml",
        "manifests/c/CommunityAccess/QuillRadio/3.0.4/CommunityAccess.QuillRadio.locale.en-US.yaml",
        "manifests/c/CommunityAccess/QuillRadio/3.0.4/CommunityAccess.QuillRadio.installer.yaml",
    }
    validate_manifest_files(
        draft.files,
        package_id=draft.package_id,
        package_version=draft.package_version,
    )
    installer = _installer(draft.files)
    assert "RequireExplicitUpgrade: true" in installer
    assert "AppsAndFeaturesEntries:" in installer
    # Radio's .iss says AppId={{35DAB52F-...}}: Inno keeps the second brace.
    assert installer.count(f"ProductCode: {RADIO_KEY}") == 2
    assert "DisplayName: Quill Radio 3.0.4" in installer
    assert "ReleaseDate: 2026-11-12" in installer
    assert "UpgradeCode:" not in installer


def test_rebuild_uses_apps_and_features_version_not_build_number() -> None:
    release = _release(
        tag="quill-radio-v3.2.0-build.5",
        version="3.2.0",
    )
    draft = build_manifest_draft(release, "radio")

    assert draft.package_version == "3.2.0"
    assert draft.asset_name == "Quill-Radio-Setup-Shared-3.2.0.exe"


@pytest.mark.parametrize(
    "change",
    [
        {"draft": True},
        {"prerelease": True},
    ],
)
def test_non_stable_release_cannot_create_a_package(change: dict[str, object]) -> None:
    release = {**_release(), **change}
    with pytest.raises(ValueError, match="Stable"):
        build_manifest_draft(release, "radio")


def test_release_tag_must_name_requested_app() -> None:
    with pytest.raises(ValueError, match="does not identify"):
        build_manifest_draft(_release(tag="quill-lite-v1.1.2", version="1.1.2"), "radio")


def test_wrong_or_missing_setup_asset_fails_closed() -> None:
    release = deepcopy(_release())
    release["assets"] = []
    with pytest.raises(ValueError, match="Expected one"):
        build_manifest_draft(release, "radio")


def test_inno_package_does_not_gain_an_msi_upgrade_code() -> None:
    draft = build_manifest_draft(_release(), "radio")
    files = dict(draft.files)
    installer_path = next(path for path in files if path.endswith("installer.yaml"))
    files[installer_path] += "UpgradeCode: '{bad-installer-id}'\n"

    with pytest.raises(ValueError, match="must not add an MSI"):
        validate_manifest_files(
            files,
            package_id=draft.package_id,
            package_version=draft.package_version,
        )


def test_product_code_must_be_the_inno_uninstall_key() -> None:
    draft = build_manifest_draft(_release(), "radio")
    files = dict(draft.files)
    installer_path = next(path for path in files if path.endswith("installer.yaml"))
    files[installer_path] = files[installer_path].replace(RADIO_KEY, "'{bad-installer-id}'", 1)

    with pytest.raises(ValueError, match="uninstall key"):
        validate_manifest_files(
            files,
            package_id=draft.package_id,
            package_version=draft.package_version,
        )


@pytest.mark.parametrize(
    ("app_id", "key"),
    [
        # The shared-runtime apps: AppId={{GUID}} keeps a literal "}}".
        (
            "{{29E58428-3465-422F-9699-EC8310798F73}}",
            "{29E58428-3465-422F-9699-EC8310798F73}}_is1",
        ),
        # Scan, Capture and Perspective Meetings: AppId={{GUID}.
        (
            "{{BCB09648-4E72-4267-85E8-06BCE475AB6C}",
            "{BCB09648-4E72-4267-85E8-06BCE475AB6C}_is1",
        ),
    ],
)
def test_inno_uninstall_key_follows_inno_brace_escaping(app_id: str, key: str) -> None:
    assert inno_uninstall_key(app_id) == key


def test_inno_app_id_must_be_spelled_as_an_iss_spells_it() -> None:
    with pytest.raises(ValueError, match="not an Inno AppId"):
        inno_uninstall_key("29E58428-3465-422F-9699-EC8310798F73")


def test_catalog_package_ids_and_monikers_are_unique() -> None:
    apps = load_catalog()["apps"]
    package_ids = [entry["package_id"].casefold() for entry in apps.values()]
    monikers = [entry["moniker"].casefold() for entry in apps.values()]

    assert len(package_ids) == len(set(package_ids))
    assert len(monikers) == len(set(monikers))


def test_catalog_is_the_owner_approved_app_list() -> None:
    assert set(load_catalog()["apps"]) == {
        "quill",
        "quilllite",
        "quillville",
        "radio",
        "weather",
        "quillscan",
        "player",
        "capture",
        "inkwell",
        "converter",
        "transcribe",
        "cast",
        "studio",
        "perspectivemeetings",
    }


@pytest.mark.parametrize("app_key", sorted(load_catalog()["apps"]))
def test_every_catalog_entry_names_its_inno_identity(app_key: str) -> None:
    app = load_catalog()["apps"][app_key]
    assert inno_uninstall_key(app["inno_app_id"]).endswith("_is1")
    assert "{version}" in app["apps_and_features_name"]
    for flag in ("package_url_verified", "setup_name_verified", "apps_and_features_verified"):
        assert isinstance(app[flag], bool), flag


def test_catalog_stays_unapproved_for_public_submission() -> None:
    assert load_catalog()["approved_for_submission"] is False


def test_new_app_requires_a_verified_https_product_page() -> None:
    catalog = load_catalog()
    catalog["apps"]["radio"]["package_url_verified"] = False

    with pytest.raises(ValueError, match="Confirm the official product page"):
        build_manifest_draft(_release(), "radio", catalog=catalog)


def test_unverified_setup_name_cannot_create_a_package() -> None:
    catalog = load_catalog()
    catalog["apps"]["radio"]["setup_name_verified"] = False

    with pytest.raises(ValueError, match="Setup asset name"):
        build_manifest_draft(_release(), "radio", catalog=catalog)


def test_free_text_with_a_colon_is_quoted_so_yaml_reads_it_as_text() -> None:
    text = "An accessible front door to the QUILL family: find, install."
    assert yaml.safe_load(f"Key: {yaml_scalar(text)}") == {"Key": text}
    assert yaml_scalar("Quill Radio 3.0.4") == "Quill Radio 3.0.4"
    assert yaml_scalar("it's: here") == "'it''s: here'"


def test_quillville_description_renders_valid_yaml() -> None:
    # Its colon broke `winget validate` ("mapping values are not allowed").
    release = _release(
        tag="quill-quillville-v1.0.0-build.3",
        version="1.0.0",
        asset="Quill-QuillVille-Setup-1.0.0.exe",
    )
    draft = build_manifest_draft(release, "quillville")
    description = yaml.safe_load(_locale(draft.files))["ShortDescription"]
    assert description.startswith("An accessible front door to the QUILL family: ")


def test_scan_installer_name_carries_its_architecture_suffix() -> None:
    release = _release(
        tag="quill-quillscan-v1.2.0-build.1",
        version="1.2.0",
        asset="QuillScan-Setup-1.2.0-x64os.exe",
    )
    draft = build_manifest_draft(release, "quillscan")
    assert draft.asset_name == "QuillScan-Setup-1.2.0-x64os.exe"
    installer = _installer(draft.files)
    assert "ProductCode: '{1B55B896-E9BB-5935-9C00-4C1E74CEC01C}_is1'" in installer


def _perspective_release() -> dict[str, object]:
    repo = "https://github.com/Community-Access/perspective-meetings-windows"
    return {
        "tag_name": "v2.1.2",
        "draft": False,
        "prerelease": False,
        "html_url": f"{repo}/releases/tag/v2.1.2",
        "published_at": "2026-12-25T22:52:50Z",
        "assets": [
            {
                "name": "Perspective-Meetings-2.1.2-setup.exe",
                "browser_download_url": (
                    f"{repo}/releases/download/v2.1.2/Perspective-Meetings-2.1.2-setup.exe"
                ),
                "digest": "sha256:" + "b" * 64,
            }
        ],
    }


def test_an_app_from_its_own_repository_renders_from_that_repository() -> None:
    draft = build_manifest_draft(_perspective_release(), "perspectivemeetings")

    assert draft.package_id == "CommunityAccess.PerspectiveMeetings"
    assert draft.package_version == "2.1.2"
    assert (
        "LicenseUrl: https://github.com/Community-Access/perspective-meetings-windows/"
        "blob/v2.1.2/LICENSE"
    ) in _locale(draft.files)
    installer = _installer(draft.files)
    # Its Apps & Features entry says what its own installer writes.
    assert "Publisher: Perspective Meetings contributors" in installer
    assert "DisplayName: Perspective Meetings 2.1.2" in installer


def test_an_app_from_its_own_repository_needs_its_key_named() -> None:
    # "v2.1.2" alone is one of QUILL's tags; --app is how prepare tells them apart.
    assert resolve_app("v2.1.2", None) == "quill"
    assert resolve_app("v2.1.2", "perspectivemeetings") == "perspectivemeetings"
    release = _perspective_release()
    release["html_url"] = "https://github.com/Community-Access/quill/releases/tag/v2.1.2"
    with pytest.raises(ValueError, match="release page"):
        build_manifest_draft(release, "perspectivemeetings")


def test_submission_branch_is_stable_and_version_specific() -> None:
    assert _branch_name("CommunityAccess.QuillRadio", "3.0.4") == (
        "quill-communityaccess-quillradio-3-0-4"
    )


def test_workflow_keeps_public_submission_behind_reviewable_gates() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "environment:" in workflow
    assert "winget-submission" in workflow
    assert "WINGET_SUBMISSION_ENABLED == 'true'" in workflow
    assert "inputs.submit == true" in workflow
    assert "secrets.WINGET_SUBMIT_TOKEN" in workflow
    # The generator parses every file it writes; the runner needs the parser.
    assert "PyYAML" in workflow


def _workflow_prefixes() -> set[str]:
    text = WORKFLOW.read_text(encoding="utf-8")
    return set(re.findall(r"startsWith\(github\.event\.release\.tag_name, '([^']+)'\)", text))


def test_workflow_tag_patterns_are_the_in_tree_catalog_apps() -> None:
    apps = load_catalog()["apps"]
    expected = {
        release_tag(key, "1.0.0").removesuffix("1.0.0")
        for key, app in apps.items()
        if not app.get("repo")
    }
    assert _workflow_prefixes() == expected
    assert "quill-beacon-v" not in _workflow_prefixes()
    assert "quill-social-v" not in _workflow_prefixes()


def test_committed_drafts_are_complete_current_sets() -> None:
    apps = {app["package_id"]: app for app in load_catalog()["apps"].values()}
    folders = sorted(path for path in DRAFTS.glob("c/CommunityAccess/*/*") if path.is_dir())
    assert len(folders) == 6
    for folder in folders:
        package_id = f"CommunityAccess.{folder.parent.name}"
        version = folder.name
        app = apps[package_id]
        files = {
            f"manifests/c/CommunityAccess/{folder.parent.name}/{version}/{path.name}": (
                path.read_text(encoding="utf-8")
            )
            for path in folder.iterdir()
        }
        validate_manifest_files(files, package_id=package_id, package_version=version)
        installer = _installer(files)
        display = app["apps_and_features_name"].format(version=version)
        assert f"DisplayName: {yaml_scalar(display)}" in installer
        assert inno_uninstall_key(app["inno_app_id"]) in installer
