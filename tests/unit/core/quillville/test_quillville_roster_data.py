"""The owner's roster is data: ``quill/core/quillville/offered.json``.

``roster.py`` loads it, keeps the ``OFFERED`` / ``is_held`` API, and refuses a
key the release catalogue does not know. The file must stay sorted with no
duplicates, because the offer workflow (``scripts/quillville_offer.py``)
rewrites it and a reviewer reads its diff. It ships with every QuillVille:
the last tests here pin that for each way a build collects the package.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

from quill.core.quillville import roster
from quill.core.quillville.roster import (
    OFFERED,
    ROSTER_PATH,
    is_held,
    load_roster,
    offerable_keys,
    roster_problems,
    unknown_keys,
)

ROOT = Path(__file__).resolve().parents[4]


def test_offered_is_what_the_file_says() -> None:
    assert ROSTER_PATH.name == "offered.json"
    assert ROSTER_PATH.parent == Path(roster.__file__).parent
    assert frozenset(load_roster()) == OFFERED


def test_the_file_is_sorted_with_no_duplicates_and_explains_itself() -> None:
    raw = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    keys = raw["offered"]
    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))
    assert set(raw) == {"_about", "offered"}
    assert "held by its owner" in raw["_about"]
    assert roster_problems(keys) == []


def test_the_file_has_lf_endings_as_the_workflow_writes_it() -> None:
    assert b"\r\n" not in ROSTER_PATH.read_bytes()


def test_every_offered_key_is_a_release_catalogue_app() -> None:
    assert unknown_keys(OFFERED) == []


def test_offerable_keys_are_the_quillville_apps_but_not_quillville() -> None:
    from quill.core.release_catalog import EXTERNAL_PRODUCTS, PRODUCTS

    listed = {p.key for p in (*PRODUCTS, *EXTERNAL_PRODUCTS) if p.in_quillville}
    assert offerable_keys() == frozenset(listed - {"quillville"})


def test_an_unknown_key_fails_loudly() -> None:
    assert unknown_keys(["weather", "no-such-app"]) == ["no-such-app"]
    problems = roster_problems(["no-such-app", "weather"])
    assert problems == ["not a release-catalogue app QuillVille lists: no-such-app"]


def test_duplicates_and_disorder_are_problems() -> None:
    assert roster_problems(["weather", "radio", "radio"]) == [
        "listed more than once: radio",
        "not sorted",
    ]


@pytest.mark.parametrize(
    "text",
    ["[]", '{"offered": "weather"}', '{"offered": [1]}', '{"_about": "x"}'],
)
def test_a_malformed_file_raises_rather_than_offering_nothing(tmp_path: Path, text: str) -> None:
    path = tmp_path / "offered.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="offered"):
        load_roster(path)


def test_is_held_still_reads_the_roster() -> None:
    assert not is_held("weather", "platform")
    assert is_held("radio", "platform", roster=())
    assert is_held("weather", "held")


def _builder():
    name = "quill_build_quillville_catalog_roster"
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / "build_quillville_catalog.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_the_catalogue_builder_refuses_an_unknown_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    builder = _builder()
    monkeypatch.setattr(builder, "load_roster", lambda: ("no-such-app", "weather"))
    out = tmp_path / "catalogue.json"
    signs = tmp_path / "signs.json"
    code = builder.main(["--output", str(out), "--signs-output", str(signs)])
    assert code == 1
    assert "no-such-app" in capsys.readouterr().err
    assert not out.exists() and not signs.exists()


# -- it ships with every QuillVille ----------------------------------------------


def test_the_portable_build_copies_it() -> None:
    """build_portable.py copies the whole quill tree, minus its ignore patterns."""
    name = "quill_build_portable_roster"
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "standalone" / "studio" / "scripts" / "build_portable.py"
    )
    assert spec and spec.loader
    bp = importlib.util.module_from_spec(spec)
    sys.modules[name] = bp
    spec.loader.exec_module(bp)
    # Every step down from quill/ to the file survives the copy's ignore patterns.
    step = ROOT / "quill"
    for part in ROSTER_PATH.relative_to(step).parts:
        assert part not in bp._DEV_CACHE_IGNORE(str(step), os.listdir(step)), part
        step = step / part


@pytest.mark.parametrize(
    "spec_path",
    ["standalone/quillville/quillville.spec", "standalone/runtime/quillville-runtime.spec"],
)
def test_the_pyinstaller_specs_collect_quill_data(spec_path: str) -> None:
    # A prefix: the runtime spec passes include_py_files=False as well.
    assert 'collect_all("quill"' in (ROOT / spec_path).read_text(encoding="utf-8")


def test_pyinstaller_collects_it_as_data() -> None:
    hooks = pytest.importorskip("PyInstaller.utils.hooks")
    found = hooks.collect_data_files("quill", includes=["core/quillville/*.json"])
    assert any(Path(src).name == "offered.json" for src, _dest in found)
