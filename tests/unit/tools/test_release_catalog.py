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
    assert BY_KEY["quillscan"].wave == "held"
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
    }
    companion = {"studio", "inkwell"}
    assert {key for key, product in BY_KEY.items() if product.wave == "platform"} == first
    assert {key for key, product in BY_KEY.items() if product.wave == "companion"} == companion
    assert BY_KEY["social"].wave == BY_KEY["beacon"].wave == "later"
    assert BY_KEY["player"].wave == "held"
    assert BY_KEY["quillville"].wave == "held"  # until it ships (2026-12-09)
