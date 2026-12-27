from __future__ import annotations

from quill.core.quillville.signs import is_lit
from quill.core.release_catalog import BY_KEY, PRODUCTS
from quill.tools.release_catalog_audit import problems


def test_release_catalog_agrees_with_every_release_consumer() -> None:
    assert problems() == []


def test_every_product_has_one_maintained_release_identity() -> None:
    assert len(PRODUCTS) == 17
    capture = BY_KEY["capture"]
    assert not capture.buildable and capture.wave == "held"
    assert all(product.in_quillville for product in PRODUCTS if is_lit(product.key))
    # In QuillVille since 2026-12-22, but held: only development builds list it.
    assert capture.in_quillville
    assert not (capture.shared_runtime or is_lit("capture"))
    assert BY_KEY["quillpress"].wave == BY_KEY["quillgithub"].wave == "held"
    # Un-held 2026-12-26 for 1.3.0: on the signed feed, with a release channel.
    assert BY_KEY["quillscan"].wave == "companion" and BY_KEY["quillscan"].channels_enabled
    assert not BY_KEY["quillscan"].shared_runtime
    assert len(BY_KEY) == len(PRODUCTS)
    assert len({product.tag_prefix for product in PRODUCTS}) == len(PRODUCTS)
    assert len({product.asset_prefix.casefold() for product in PRODUCTS}) == len(PRODUCTS)
    from quill.tools.release_feed import APPS

    assert set(APPS) == {key for key, product in BY_KEY.items() if product.wave != "held"}


def test_preview_platform_wave_precedes_companions_social_and_beacon() -> None:
    first = {
        "quill",
        "quilllite",
        "radio",
        "cast",
        "transcribe",
        "converter",
        "weather",
        "quillville",
    }
    companion = {"studio", "inkwell", "quillscan", "player"}
    assert {key for key, product in BY_KEY.items() if product.wave == "platform"} == first
    assert {key for key, product in BY_KEY.items() if product.wave == "companion"} == companion
    assert BY_KEY["social"].wave == BY_KEY["beacon"].wave == "later"
    assert BY_KEY["quillpress"].wave == "held"


def test_quillville_checks_its_own_signed_feed() -> None:
    """qv.md section 4: QuillVille has an updater profile and its own signed
    feed. Un-held 2026-12-24 for 1.0.0 (item 3), so the publishing side lists
    and promotes it like any other app, and the held-only own_feed flag is gone."""
    from quill.core.updater import snapshots
    from quill.core.updater.profiles import PROFILES
    from quill.tools.release_feed import APPS

    quillville = BY_KEY["quillville"]
    assert quillville.wave == "platform" and not quillville.own_feed
    assert quillville.has_updater_profile and quillville.channels_enabled
    profile = PROFILES["quillville"]
    assert profile.tag_key == "quillville" and profile.uses_shared_runtime
    assert profile.snapshot_covers == "your QuillVille preferences"
    assert "quillville" in snapshots._ADAPTERS
    assert quillville.snapshot_files == ("quillville.json",)
    assert "quillville" in APPS
    assert [product.key for product in PRODUCTS if product.own_feed] == []


def test_quillvilles_update_check_reads_its_own_feed(monkeypatch) -> None:
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.core.updater import feed_fetch
    from quill.ui.app_shell import AppShellFrame
    from quill.ui.updates import quiet

    asked: list[str] = []

    def signed_feed(app_key, _legacy, *, portable, **_kwargs):
        asked.append(app_key)
        return []

    monkeypatch.setattr(quiet, "run_held", lambda _key: False)
    monkeypatch.setattr(feed_fetch, "releases_for_check", signed_feed)
    frame = AppShellFrame.__new__(AppShellFrame)
    frame._announce = Mock()
    frame._running_portable_build = lambda: False
    frame._task_manager = SimpleNamespace(submit=lambda _name, fetch, **_callbacks: fetch())
    frame.check_for_app_updates(
        repo_slug="example/fixture", current_version="1.0.0", app_key="quillville"
    )
    assert asked == ["quillville"]
