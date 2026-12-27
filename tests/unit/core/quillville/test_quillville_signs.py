"""The signs light the houses (``qv.md``; owner decisions Q12-Q14, 2026-12-23).

Two kinds of test live here:

* **the gate** -- the generated ``signs.json`` and the published catalogue say
  exactly what the tree shows, the hand-set flag agrees with the signs, the
  grandfathered list only shrinks, and the four apps with nothing to download
  are dark (Q14);
* **the contract** -- each sign, read from a small tree made in ``tmp_path``
  with a throwaway feed key, never the family's.
"""

from __future__ import annotations

import base64
import json
from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.quillville import signs as signs_module
from quill.core.quillville.roster import OFFERED, ROSTER_PATH
from quill.core.quillville.signs import (
    GRANDFATHERED,
    SIGNS_PATH,
    load_signs,
    lost_sign_sentence,
    read_all_signs,
    read_signs,
    signs_payload,
)
from quill.core.release_catalog import PRODUCTS, ReleaseProduct

# -- the gate --------------------------------------------------------------------


def test_the_generated_signs_are_what_the_tree_shows() -> None:
    """``python scripts/build_quillville_catalog.py`` after changing a sign."""
    fresh = signs_payload(read_all_signs())
    on_disk = json.loads(SIGNS_PATH.read_text(encoding="utf-8"))
    assert on_disk == json.loads(json.dumps(fresh)), (
        "Run: python scripts/build_quillville_catalog.py"
    )


def test_there_is_no_hand_flag() -> None:
    """qv.md section 2: ``released`` stops being typed by hand. The gate that held
    it to the signs passed, and the flag was deleted (2026-12-23); nothing may
    bring a hand-set light switch back, on the product or on a catalogue row."""
    from dataclasses import fields

    from quill.core.quillville.catalog import AppEntry

    assert "released" not in {item.name for item in fields(ReleaseProduct)}
    assert "released" not in {item.name for item in fields(AppEntry)}


#: Every grandfathered release there has ever been. The table may only shrink.
_EVER_GRANDFATHERED = {("radio", "3.0.4"), ("quilllite", "1.1.2"), ("weather", "3.1.1")}
_PAPERWORK = {"whats_new", "guest_book", "key_card"}


def test_the_grandfathered_list_only_shrinks_and_excuses_only_paperwork() -> None:
    assert set(GRANDFATHERED) <= _EVER_GRANDFATHERED
    for (key, version), (excused, why) in GRANDFATHERED.items():
        assert excused <= _PAPERWORK, f"{key} {version} may not be excused {excused - _PAPERWORK}"
        assert why.strip(), f"{key} {version} needs its reason"


def test_q14_apps_with_nothing_to_download_are_dark() -> None:
    """QUILL, Converter, Inkwell and Transcribe go dark until they ship (Q14)."""
    seen = {item.key: item for item in read_all_signs()}
    for key in ("quill", "converter", "inkwell", "transcribe"):
        assert not seen[key].lit, key
        assert any("Stable release" in r or "download" in r for r in seen[key].reasons), key


def test_held_apps_are_dark_and_say_so() -> None:
    from quill.core.release_catalog import EXTERNAL_PRODUCTS

    for item in read_all_signs():
        product = next(p for p in (*PRODUCTS, *EXTERNAL_PRODUCTS) if p.key == item.key)
        if product.wave == "held":
            assert not item.lit
            assert item.reasons[0] == "held by its owner"


def test_quillville_offers_only_its_owners_roster() -> None:
    """The owner's explicit offered.json is authoritative, not a generated sign.

    Offer/withdraw changes that independent input; generated signs and runtime
    selection may never grant access to an unlisted app. Keep the exact policy
    check here without a second hard-coded roster that goes stale after offers.
    """
    from quill.core.release_catalog import EXTERNAL_PRODUCTS

    raw = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    keys = raw["offered"]
    known = {p.key for p in (*PRODUCTS, *EXTERNAL_PRODUCTS) if p.in_quillville}
    assert isinstance(keys, list) and all(isinstance(key, str) for key in keys)
    assert keys == sorted(keys) and len(keys) == len(set(keys))
    assert set(keys) <= known - {"quillville"}
    assert OFFERED == frozenset(keys)
    for item in read_all_signs():
        if item.key not in OFFERED:
            assert not item.lit, item.key
            assert item.held and item.reasons[0] == "held by its owner", item.key


def test_the_roster_is_a_veto_that_lights_nothing_by_itself(tree: Tree) -> None:
    assert tree.read().lit
    dark = tree.read(roster=frozenset())
    assert not dark.lit and dark.missing == () and dark.reasons == ("held by its owner",)
    (tree.root / "docs/qa/signoffs/demo-1.2.0.md").unlink()
    assert not tree.read().lit  # on the roster, a missing sign still keeps it dark


def test_the_roster_touches_nothing_outside_quillville() -> None:
    """Unlike wave="held", the roster does not shut an app's own feed or channels."""
    from quill.core.release_catalog import BY_KEY, feed_enabled
    from quill.tools.release_feed import APPS

    held = {
        product.key
        for product in PRODUCTS
        if product.in_quillville
        and product.channels_enabled
        and product.key not in OFFERED
        and product.key != "quillville"
    }
    assert held, "at least one independently self-updating app remains held in QuillVille"
    for key in held:
        assert BY_KEY[key].channels_enabled and feed_enabled(key), key
        assert key in APPS, key


def test_the_shipped_file_loads() -> None:
    load_signs.cache_clear()
    loaded = load_signs()
    from quill.core.release_catalog import EXTERNAL_PRODUCTS

    expected = {p.key for p in (*PRODUCTS, *EXTERNAL_PRODUCTS) if p.in_quillville}
    assert set(loaded) == expected
    for entry in loaded.values():
        assert entry["lit"] is (not entry["missing_signs"])


def test_lost_sign_sentence() -> None:
    assert lost_sign_sentence("Quill Radio", "its download is not available", installed=False) == (
        "Quill Radio is not offered right now: its download is not available. "
        "Nothing on your computer was changed."
    )
    assert lost_sign_sentence(
        "Quill Radio", "its download is not available", installed=True
    ).startswith("Updates for Quill Radio are not offered right now: ")


# -- the contract, on a tree of its own -----------------------------------------


def _product(**overrides: object) -> ReleaseProduct:
    values: dict[str, object] = {
        "key": "demo",
        "name": "Quill Demo",
        "tag_prefix": "quill-demo-v",
        "asset_prefix": "Quill-Demo",
        "version_file": "quill/apps/demo.py",
        "version_constant": "_VERSION",
        "version_module": "quill.apps.demo",
        "build_file": "quill/apps/demo.py",
        "build_constant": "_BUILD",
        "changelog": "standalone/demo/docs/CHANGELOG.md",
        "build_entry": "standalone/demo/scripts/build_release.ps1",
        "wave": "platform",
        "wrapper": "standalone/demo",
    }
    values.update(overrides)
    return ReleaseProduct(**values)  # type: ignore[arg-type]


def _asset(kind: str, name: str, **extra: object) -> dict[str, object]:
    return {
        "kind": kind,
        "name": name,
        "url": f"https://github.com/Community-Access/quill/releases/download/x/{name}",
        "size": 10,
        "sha256": "ab" * 32,
        **extra,
    }


def _release(version: str = "1.2.0", channels: tuple[str, ...] = ("stable",), **extra: object):
    return {
        "version": version,
        "tag": f"quill-demo-v{version}",
        "channels": list(channels),
        "assets": [
            _asset("installer", f"Quill-Demo-Setup-{version}.exe"),
            _asset("portable", f"Quill-Demo-Portable-{version}.zip"),
        ],
        **extra,
    }


class Tree:
    """A tiny repository with every sign of Quill Demo 1.2.0, each removable."""

    def __init__(self, root: Path) -> None:
        from nacl import signing

        self.root = root
        self.key = signing.SigningKey.generate()
        self.keys = [bytes(self.key.verify_key)]
        self.write("standalone/demo/docs/userguide.md", "# Guide\n")
        self.write("standalone/demo/docs/key-card.md", "# Keys\n")
        self.write(
            "standalone/demo/installer/quill-demo.iss",
            "[Setup]\nAppId={{12345678-1234-1234-1234-123456789012}\n",
        )
        self.write("docs/release/whats-new/whats-new-demo-1.2.0.md", "# New\n")
        self.signoff("1.2.0")
        self.feed(_release())

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def signoff(self, version: str, result: str = "pass") -> None:
        self.write(
            f"docs/qa/signoffs/demo-{version}.md",
            f"# Sign-off\n\nResult: {result}\nTester: A Tester\n"
            "Screen readers: NVDA, JAWS\nDate: 2026-12-23\n",
        )

    def feed(self, *releases: dict[str, object], signed: bool = True) -> None:
        data = (
            json.dumps({
                "format": "quillville-release-feed/2",
                "app": "demo",
                "app_name": "Quill Demo",
                "sequence": 1,
                "generated_at": "2026-12-23T00:00:00Z",
                "expires_at": "2027-03-23T00:00:00Z",
                "releases": list(releases),
            })
            + "\n"
        ).encode("utf-8")
        path = self.root / "docs" / "site" / "updates" / "v2" / "demo.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        signer = self.key if signed else type(self.key).generate()
        signature = base64.b64encode(signer.sign(data).signature).decode("ascii")
        path.with_name("demo.json.sig").write_text(f"untrusted comment: test\nsig: {signature}\n")

    def read(self, product: ReleaseProduct | None = None, source: str = "1.2.0", **kw: object):
        return read_signs(
            product or _product(),
            root=self.root,
            source_version=source,
            feed_keys=self.keys,
            **{"roster": {"demo"}, **kw},  # type: ignore[arg-type]
        )


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_every_sign_present_lights_the_house(tree: Tree) -> None:
    found = tree.read()
    assert found.lit, found.missing
    assert found.version == "1.2.0" and found.published == "1.2.0"


def test_held_is_a_veto_that_never_lights(tree: Tree) -> None:
    held = tree.read(_product(wave="held"))
    assert not held.lit and held.missing == () and held.reasons == ("held by its owner",)
    (tree.root / "docs/qa/signoffs/demo-1.2.0.md").unlink()
    assert "held by its owner" in tree.read(_product(wave="held")).reasons
    assert not tree.read(_product(wave="platform")).lit  # un-holding lights nothing by itself


def test_a_feed_that_does_not_verify_is_no_door(tree: Tree) -> None:
    tree.feed(_release(), signed=False)
    found = tree.read()
    assert found.missing == ("a download on a signed update feed",)


def test_a_release_without_a_digest_is_no_door(tree: Tree) -> None:
    release = _release()
    release["assets"] = [_asset("installer", "Quill-Demo-Setup-1.2.0.exe", sha256="")]
    tree.feed(release)
    assert tree.read().missing == ("a download on a signed update feed",)


def test_a_withdrawn_release_is_no_door(tree: Tree) -> None:
    tree.feed(_release(revoked=True))
    assert "a download on a signed update feed" in tree.read().missing


def test_beta_only_is_not_a_signed_door(tree: Tree) -> None:
    tree.feed(_release("1.2.0-beta.1", ("beta",)))
    found = tree.read()
    assert not found.lit
    assert found.missing[0] == "a Stable release (only 1.2.0-beta.1 on Beta)"
    # With no Stable release, the paperwork is checked for the source's version.
    assert found.version == "1.2.0"


def test_a_beta_whose_files_name_their_signer_is_a_signed_door(tree: Tree) -> None:
    release = _release("1.2.0-beta.1", ("beta",))
    release["assets"] = [
        _asset("installer", "Quill-Demo-Setup-1.2.0-beta.1.exe", authenticode_subject="CA"),
    ]
    tree.feed(release)
    assert not any("Stable" in item for item in tree.read().missing)


def test_a_signer_the_feed_names_is_recorded_for_the_installer_check(tree: Tree) -> None:
    from quill.core.quillville.signs import FAMILY_PUBLISHER, publisher_for

    tree.feed(_release())
    plain = tree.read()
    assert plain.publisher == ""
    assert "publisher" not in signs_payload([plain])["apps"]["demo"]
    assert publisher_for("demo", signs_payload([plain])["apps"]) == FAMILY_PUBLISHER
    release = _release()
    release["assets"] = [
        _asset("installer", "Quill-Demo-Setup-1.2.0.exe", authenticode_subject="Community Access"),
    ]
    tree.feed(release)
    named = tree.read()
    assert named.publisher == "Community Access"
    payload = signs_payload([named])["apps"]
    assert payload["demo"]["publisher"] == "Community Access"
    assert publisher_for("demo", payload) == "Community Access"


def test_the_house_number_must_be_its_own(tree: Tree) -> None:
    wrong_tag = _release()
    wrong_tag["tag"] = "quill-other-v1.2.0"
    tree.feed(wrong_tag)
    assert any(item.startswith("a version that matches") for item in tree.read().missing)
    tree.feed(_release())
    ahead = tree.read(source="1.1.0")  # the feed offers a version the source never was
    assert any(item.startswith("a version that matches") for item in ahead.missing)


def test_the_welcome_mat_and_the_guest_book(tree: Tree) -> None:
    (tree.root / "docs/release/whats-new/whats-new-demo-1.2.0.md").unlink()
    (tree.root / "standalone/demo/docs/key-card.md").unlink()
    (tree.root / "standalone/demo/docs/userguide.md").unlink()
    tree.signoff("1.2.0", result="pending")
    assert tree.read().missing == (
        "a What's New page for 1.2.0",
        "a user guide",
        "a key card",
        "a screen-reader sign-off for 1.2.0",
    )


def test_the_front_gate(tree: Tree) -> None:
    (tree.root / "standalone/demo/installer/quill-demo.iss").write_text("[Setup]\n")
    assert tree.read().missing == ("an installer with its own AppId",)


def test_a_build_is_checked_as_its_release_number(tree: Tree) -> None:
    release = _release("1.2.0+3")
    release["tag"] = "quill-demo-v1.2.0-build.3"
    tree.feed(release)
    assert tree.read().lit


def test_grandfathering_excuses_only_that_exact_stable_release(tree: Tree) -> None:
    (tree.root / "docs/release/whats-new/whats-new-demo-1.2.0.md").unlink()
    table = {("demo", "1.2.0"): (frozenset({"whats_new"}), "before the signs")}
    found = tree.read(grandfathered=table)
    assert found.lit and found.waived == ("whats_new",)
    other = {("demo", "1.1.0"): (frozenset({"whats_new"}), "another version")}
    assert not tree.read(grandfathered=other).lit
    tree.feed(_release("1.2.0", ("beta",)))
    assert "whats_new" not in tree.read(grandfathered=table).waived  # Beta is never excused


def test_the_real_tree_reads_through_the_real_key() -> None:
    """The bundled feed key verifies the committed feeds: lit apps have a door."""
    for item in read_all_signs():
        if item.lit:
            assert item.published, item.key


def test_a_product_not_in_quillville_has_no_signs() -> None:
    product = replace(PRODUCTS[0], in_quillville=False)
    assert read_all_signs([product]) == ()


def test_signs_module_is_wx_free() -> None:
    assert "wx" not in signs_module.__dict__
