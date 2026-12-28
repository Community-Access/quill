"""The packed portable layout: code from one zip, ``__file__`` and data left loose.

``scripts/pack_portable_site.py`` takes a portable's ``Lib/site-packages`` from
~12,000 files to ~2,500 by moving every importable ``.py`` into
``_quillpack.zip``; :mod:`quill.core.site_pack` imports them back. These tests
build a tiny site-packages, pack it with the real script, and import from it in
a fresh interpreter -- the only honest way to test an import hook -- pinning the
promises the layout makes: a module's ``__file__`` is still its loose path (so
``Path(__file__).parent / "data"`` reads keep working), the pack beats a stale
loose copy left by unzipping over an old version, a pip upgrade beats the pack,
the stale copies are cleaned up, and tracebacks, ``pkgutil`` and
``importlib.resources`` still work.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import textwrap
import time
import zipfile
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[3]
_SCRIPT = _REPO / "scripts" / "pack_portable_site.py"
_spec = importlib.util.spec_from_file_location("pack_portable_site", _SCRIPT)
assert _spec is not None and _spec.loader is not None
packer = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = packer
_spec.loader.exec_module(packer)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


def _site(tmp_path: Path) -> Path:
    """A bundle whose site-packages holds the shapes the real one has."""
    site = tmp_path / "bundle" / "Lib" / "site-packages"
    # quill-like: a package that reads its data next to itself.
    _write(site / "app" / "__init__.py", "VALUE = 'packed'\n")
    _write(
        site / "app" / "core" / "__init__.py",
        """
        from pathlib import Path
        DATA = (Path(__file__).resolve().parent / "data" / "table.json").read_text()
        """,
    )
    _write(site / "app" / "core" / "data" / "table.json", '{"ok": true}')
    _write(site / "app" / "core" / "boom.py", "def go():\n    raise ValueError('kaboom')\n")
    # Not a package: loaded by path, so it must stay loose.
    _write(site / "app" / "plugins-bundled" / "one" / "main.py", "X = 1\n")
    _write(site / "app" / "core" / "worker.py", "print('worker')\n")
    # A pip-installed distribution, single-file module, with its dist-info.
    _write(site / "single.py", "WHO = 'pack'\n")
    _write(site / "single-1.0.dist-info" / "METADATA", "Name: single\nVersion: 1.0\n")
    _write(site / "single-1.0.dist-info" / "RECORD", "single.py,,\nsingle-1.0.dist-info/RECORD,,\n")
    # Resource-only access (tzdata's shape), and dead weight to drop.
    _write(site / "tzdata" / "__init__.py", "")
    _write(site / "tzdata" / "zoneinfo" / "__init__.py", "")
    _write(site / "tzdata" / "zoneinfo" / "UTC", "TZif-fake")
    _write(site / "lib3p" / "__init__.py", "")
    _write(site / "lib3p" / "stub.pyi", "x: int\n")
    _write(site / "lib3p" / "tests" / "test_x.py", "assert True\n")
    return site


def _pack(site: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    monkeypatch.setattr(packer, "KEEP_LOOSE", frozenset({"app/core/worker.py"}))
    dropped = packer.drop_dead_weight(site)
    return packer.pack(site, "build-1", dropped)


def _run(site: Path, code: str, *, prune: bool = False) -> subprocess.CompletedProcess[str]:
    """A fresh interpreter whose only site-packages is *site*, pack installed."""
    boot = (
        f"import sys; sys.path.insert(0, {str(site)!r}); import _quillpack; "
        f"assert _quillpack.install({str(site)!r}, prune={prune!r})\n"
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.pop("QUILL_SITE_PACK_NO_PRUNE", None)
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", boot + textwrap.dedent(code)],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )


def test_packing_moves_code_and_leaves_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _site(tmp_path)
    counts = _pack(site, monkeypatch)
    assert counts["modules"] >= 5
    assert not (site / "app" / "core" / "__init__.py").exists()
    assert (site / "app" / "core" / "data" / "table.json").is_file()
    assert (site / "app" / "plugins-bundled" / "one" / "main.py").is_file()  # loaded by path
    assert (site / "app" / "core" / "worker.py").is_file()  # KEEP_LOOSE
    assert not (site / "lib3p" / "stub.pyi").exists()
    assert not (site / "lib3p" / "tests").exists()
    assert not (site / "tzdata" / "zoneinfo" / "UTC").exists()  # resource-packed
    assert (site / "_quillpack.py").read_bytes() == (
        _REPO / "quill" / "core" / "site_pack.py"
    ).read_bytes()
    assert (site / "_quillpack.pth").read_text().startswith("import _quillpack")
    with zipfile.ZipFile(site / "_quillpack.zip") as zf:
        index = json.loads(zf.read("index.json"))
    assert index["dists"]["single"] == ["single", "1.0"]
    assert "single.py" in index["tops"]


def test_file_still_names_the_loose_path_and_data_reads_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    result = _run(
        site,
        """
        import app.core, single, pkgutil, zoneinfo, importlib.resources as r
        print(app.core.__file__)
        print(app.core.DATA)
        print(type(app.core.__loader__).__name__)
        print(sorted(n for _f, n, _p in pkgutil.iter_modules(app.core.__path__)))
        print(r.files("tzdata.zoneinfo").joinpath("UTC").read_text())
        """,
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == str(site / "app" / "core" / "__init__.py")
    assert lines[1] == '{"ok": true}'
    assert lines[2] == "PackLoader"
    assert lines[3] == "['boom', 'worker']"
    assert lines[4] == "TZif-fake"


def test_without_source_tracebacks_and_getsource_degrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pack ships compiled code only: no source line, but never a second error."""
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    with zipfile.ZipFile(site / packer.PACK_NAME) as zf:
        assert not [name for name in zf.namelist() if name.startswith("src/")]
    result = _run(site, "import app.core.boom as b\nb.go()\n")
    assert result.returncode != 0
    assert str(site / "app" / "core" / "boom.py") in result.stderr
    assert "ValueError: kaboom" in result.stderr
    assert "raise ValueError('kaboom')" not in result.stderr
    probe = (
        "import inspect, app.core.boom as b\n"
        "try:\n    inspect.getsource(b.go)\nexcept OSError:\n    print('no source')\n"
    )
    assert _run(site, probe).stdout.strip() == "no source"


def test_the_pack_wins_over_a_stale_loose_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unzipping a new portable over an old folder leaves the old .py beside the zip."""
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    _write(site / "app" / "__init__.py", "VALUE = 'stale'\n")
    result = _run(site, "import app; print(app.VALUE)\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "packed"


def test_a_pip_upgrade_wins_over_the_pack(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    # What `pip install -U single` leaves: a new dist-info and a new loose module.
    for path in (site / "single-1.0.dist-info").iterdir():
        path.unlink()
    (site / "single-1.0.dist-info").rmdir()
    _write(site / "single-2.0.dist-info" / "METADATA", "Name: single\nVersion: 2.0\n")
    _write(site / "single.py", "WHO = 'upgrade'\n")
    result = _run(site, "import single; print(single.WHO)\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "upgrade"


def test_stale_loose_copies_are_cleaned_up_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    _write(site / "app" / "__init__.py", "VALUE = 'stale'\n")
    _write(site / "app" / "core" / "boom.py", "stale = True\n")
    _write(site / "tzdata" / "zoneinfo" / "UTC", "old")
    _write(site / "lib3p" / "tests" / "test_x.py", "old tests")  # a fresh build drops it
    user_data = tmp_path / "bundle" / "data" / "settings.json"
    _write(user_data, "{}")
    result = _run(
        site,
        "import _quillpack as q\nprint(q.prune_stale(q._PACK))\n",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "4"
    assert not (site / "lib3p" / "tests" / "test_x.py").exists()
    assert not (site / "app" / "__init__.py").exists()
    assert not (site / "app" / "core" / "boom.py").exists()
    assert (site / "app" / "core" / "data" / "table.json").is_file()
    assert (site / "app" / "core" / "worker.py").is_file()
    assert user_data.read_text() == "{}"
    assert (site / packer.PACK_NAME).is_file()
    assert (site / "_quillpack.pruned").read_text() == "build-1"
    again = _run(site, "import _quillpack as q\nprint(q.prune_stale(q._PACK))\n")
    assert again.stdout.strip() == "0"


def test_the_build_probe_switch_leaves_no_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["QUILL_SITE_PACK_NO_PRUNE"] = "1"
    where = str(site)
    boot = (
        f"import sys; sys.path.insert(0, {where!r}); import _quillpack; "
        f"_quillpack.install({where!r})"
    )
    subprocess.run([sys.executable, "-I", "-B", "-c", boot], check=True, env=env, timeout=60)
    time.sleep(0.2)
    assert not (site / "_quillpack.pruned").exists()


def test_a_pack_for_another_python_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _site(tmp_path)
    _pack(site, monkeypatch)
    pack = site / packer.PACK_NAME
    with zipfile.ZipFile(pack) as zf:
        members = {name: zf.read(name) for name in zf.namelist()}
    index = json.loads(members["index.json"])
    index["python"] = "2.7"
    members["index.json"] = json.dumps(index).encode()
    with zipfile.ZipFile(pack, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    where = str(site)
    boot = (
        f"import sys; sys.path.insert(0, {where!r}); import _quillpack; "
        f"print(_quillpack.install({where!r}))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", boot], capture_output=True, text=True, timeout=60
    )
    assert result.stdout.strip() == "False"


def test_keep_loose_lists_agree_between_the_two_layouts() -> None:
    """A script run by path must be loose in the portable AND the installed runtime."""
    spec_text = (_REPO / "scripts" / "frozen_layout.py").read_text(encoding="utf-8")
    for rel in packer.KEEP_LOOSE:
        parts = rel.split("/")[1:]
        assert (
            "os.path.join(" + ", ".join(repr(p).replace("'", '"') for p in parts) + ")" in spec_text
        ), rel
