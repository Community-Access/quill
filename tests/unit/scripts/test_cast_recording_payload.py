"""#4475, #4478. Exercise Cast's two recording layouts without a build or a download."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from quill.core.speech.providers.sherpa_shared import SherpaSharedProvider
from quill.core.windows_dictation import engines, local_recognizer
from standalone.cast.quill_cast import _export_app_root

ROOT = Path(__file__).resolve().parents[3]
CAST = ROOT / "standalone" / "cast"


def test_both_cast_editions_use_the_same_staged_recording_directory() -> None:
    recipe = (CAST / "scripts/build_release.ps1").read_text(encoding="utf-8-sig")
    stage = recipe.index(r'Join-Path $appDir "dictation-models"')
    fetch = recipe.index(r"scripts\fetch_dictation_models.py", stage)
    sign = recipe.index("sign-build $sharedRuntimeDist $appDir")
    pack = recipe.index("tar.exe")
    assert stage < fetch < sign < pack
    assert (
        '--out $recordingModels --package-out (Join-Path $recordingModels "python")'
        in recipe[fetch:sign]
    )
    assert "if ($LASTEXITCODE -ne 0) { throw" in recipe[fetch:sign]
    installer = (CAST / "installer/quill-cast-shared.iss").read_text(encoding="utf-8-sig")
    rule = next(
        line
        for line in installer.splitlines()
        if line.startswith(r'Source: "..\dist\QUILLCast\dictation-models\*"')
    )
    assert r'DestDir: "{app}\dictation-models"' in rule
    assert "Components: main" in rule and "recursesubdirs" in rule
    assert "skipifsourcedoesntexist" not in rule


def test_cast_discloses_both_included_and_optional_recording_models() -> None:
    from quill.core.third_party_notices import load_catalogue, render_text

    catalogue = load_catalogue()
    text = (CAST / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    assert text == render_text(catalogue, "cast")
    components = json.loads(
        (ROOT / "quill/data/third_party/components.json").read_text(encoding="utf-8")
    )
    for key in ("sherpa-onnx", "dictation-models", "recording-speakers-nemotron"):
        row = next(component for component in components["components"] if component["id"] == key)
        assert "cast" in row["products"]
        assert row["name"] in text


def test_corrupt_recording_model_stops_packaging_before_native_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dataclasses import replace
    from hashlib import sha256

    monkeypatch.setattr(sys, "path", sys.path.copy())
    from scripts import fetch_dictation_models as fetcher

    correct = b"synthetic"
    digest = sha256(correct).hexdigest()
    base = next(model for model in engines.ENGINES if model.folder)
    speech = replace(base, files=(replace(base.files[0], sha256=digest),))
    monkeypatch.setattr(fetcher, "ENGINES", (speech,))
    monkeypatch.setattr(fetcher, "LANGUAGE_MODELS", ())
    monkeypatch.setattr(fetcher, "VAD_MODEL", replace(engines.VAD_MODEL, sha256=digest))
    monkeypatch.setattr(fetcher, "_download", lambda *_: pytest.fail("unexpected download"))
    monkeypatch.setattr(fetcher, "stage_package", lambda *_: pytest.fail("must not stage"))
    models = tmp_path / engines.MODELS_FOLDER
    folder = models / speech.folder
    folder.mkdir(parents=True)
    (models / engines.VAD_MODEL.name).write_bytes(correct)
    file = folder / speech.files[0].name
    file.write_bytes(correct)
    assert fetcher.fetch(models, check_only=True) == []
    file.write_bytes(b"truncated")
    assert (
        fetcher.main(["--check", "--out", str(models), "--package-out", str(models / "python")])
        == 1
    )
    assert not (models / "python").exists()


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
def test_recording_lookup_beside_the_cast_launcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, portable: bool
) -> None:
    # A synthetic package, no real engine or audio. Exercise the actual package copier.
    monkeypatch.setattr(sys, "path", sys.path.copy())
    from scripts.fetch_dictation_models import stage_package

    launcher = tmp_path / "Cast 2"
    models = launcher / engines.MODELS_FOLDER
    models.mkdir(parents=True)
    for model in engines.ENGINES + engines.LANGUAGE_MODELS:
        if model.folder:
            folder = models / model.folder
            folder.mkdir()
            for item in model.files:
                (folder / item.name).touch()
    (models / engines.VAD_MODEL.name).touch()
    package = tmp_path / "fixture" / "sherpa_onnx"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("fixture = True\n", encoding="utf-8")
    (package / "engine.lib").touch()
    (package / "engine.dll").touch()
    module = ModuleType("sherpa_onnx")
    module.__file__ = str(package / "__init__.py")
    monkeypatch.setitem(sys.modules, "sherpa_onnx", module)
    target = stage_package(models / "python")
    assert (target / "engine.dll").exists()
    assert not (target / "engine.lib").exists()

    for key in ("QUILL_LAUNCHER_DIR", "QUILL_APP_ROOT", "QUILL_PORTABLE"):
        monkeypatch.setenv(key, "")
    if portable:
        (launcher / "data").mkdir()
        monkeypatch.setattr(sys, "executable", str(launcher / "QUILLCast.exe"))
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        _export_app_root()
        assert Path(os.environ["QUILL_APP_ROOT"]) == launcher
    else:
        monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(launcher))
        monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path / "Shared Runtime"))

    assert engines.vad_model_path() == models / engines.VAD_MODEL.name
    for engine, language in (("moonshine", "en"), ("whisper", "en"), ("whisper", "es")):
        assert (
            engines.model_dir(engine, language)
            == models / engines.model_for(engine, language).folder
        )
    provider = SherpaSharedProvider(downloaded=list)
    assert {m.id for m in provider.list_installed_models()} == {"moonshine", "whisper"}
    # Even if a developer has sherpa installed, only the staged copy can succeed.
    with monkeypatch.context() as isolate:
        isolate.delitem(sys.modules, "sherpa_onnx")
        isolate.setattr(sys, "path", [])
        assert provider.is_available()
        loaded = local_recognizer._import_sherpa()
        assert Path(loaded.__file__).parent == target
        assert loaded.fixture


# Simulate PyInstaller's excludes in a clean interpreter and exercise the actual
# transcript renderer. Detecting python-docx alone misses a missing XML backend.
_RENDER = """
import importlib.abc, io, json, sys
excluded = set(json.loads(sys.argv[1]))
class Blocked(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in excluded:
            raise ModuleNotFoundError(fullname, name=fullname)
        return None
sys.meta_path.insert(0, Blocked())
from quill.core.transcription.document import Paragraph, Turn, TranscriptDocument
from quill.core.transcription.options import TranscriptRenderOptions
from quill.io.render_docx import render_docx
from docx import Document
words = 'Accessible Cast recording'
turn = Turn('', 0, 1500, (Paragraph(0, 1500, words),))
data = render_docx(TranscriptDocument(turns=(turn,)), TranscriptRenderOptions())
assert any(words in p.text for p in Document(io.BytesIO(data)).paragraphs)
"""


def test_cast_portable_can_read_back_a_word_transcript_with_spec_excludes() -> None:
    tree = ast.parse((CAST / "quill-cast.spec").read_text(encoding="utf-8-sig"))
    analysis = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "Analysis"
    )
    excludes = ast.literal_eval(next(k.value for k in analysis.keywords if k.arg == "excludes"))
    result = subprocess.run(
        [sys.executable, "-c", _RENDER, json.dumps(excludes)],
        text=True,
        capture_output=True,
        cwd=ROOT,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
