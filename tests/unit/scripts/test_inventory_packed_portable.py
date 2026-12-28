"""The portable inventory gate sees packages inside a packed portable's zip.

``scripts/pack_portable_site.py`` moves every importable ``.py`` into
``_quillpack.zip``; a single-file module (``typing_extensions.py``) then has no
loose entry at all. The inventory gate must still list it -- a packed module is
shipped -- and must not list the pack's own files as packages.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_runtime_inventory.py"
_spec = importlib.util.spec_from_file_location("check_runtime_inventory_packed", _SCRIPT)
assert _spec is not None and _spec.loader is not None
gate = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gate
_spec.loader.exec_module(gate)


def test_packed_tops_count_and_the_pack_itself_does_not(tmp_path: Path) -> None:
    bundle = tmp_path / "QuillWeather"
    site = bundle / "Lib" / "site-packages"
    (site / "quill").mkdir(parents=True)
    (bundle / "pythonw.exe").write_bytes(b"MZ")
    for name in ("_quillpack.py", "_quillpack.pth", "_quillpack.pruned"):
        (site / name).write_text("x")
    with zipfile.ZipFile(site / "_quillpack.zip", "w") as zf:
        zf.writestr("index.json", json.dumps({"tops": ["quill", "typing_extensions.py"]}))

    names = gate.inventory(bundle, "portable")["site-packages"]

    assert "quill" in names
    assert gate.normalize("typing_extensions.py") in names
    assert not [name for name in names if name.startswith("_quillpack")]
