"""The OCR model download runs on the task manager, and notices cover the OCR packages.

No network, no real model and no window: the dialog method is driven on a
stand-in, and the notices script reads fictional distributions.
"""

import importlib.util
from importlib.metadata import PackagePath
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps import scan_ocr_settings
from quill.core.release_assets import DownloadCancelled
from quill.io.scanning.models import CATALOGUE, MODEL_BY_ID, PPOCRV5_MOBILE_ID
from quill.io.scanning.recognition import Preferences
from quill.stability.task_manager import UiLifetimeToken

ROOT = Path(__file__).resolve().parents[2]


class Field:
    def __init__(self):
        self.value = None

    def SetValue(self, value):
        self.value = value

    def SetFocus(self):
        self.value = "focused"


class Stand(SimpleNamespace):
    def __bool__(self):
        return True


def test_downloaded_mobile_model_reports_missing_runtime(monkeypatch):
    spec = MODEL_BY_ID[PPOCRV5_MOBILE_ID]
    monkeypatch.setattr(scan_ocr_settings.model_store, "installed", lambda _spec: True)
    monkeypatch.setattr(scan_ocr_settings, "engine_available", lambda _prefs, _id: False)
    messages = []
    stand = Stand(
        _busy=None,
        selected=lambda: spec,
        draft=lambda _spec: Preferences(engine=spec.id),
        _tell=lambda message, **_kwargs: messages.append(message),
    )
    status = scan_ocr_settings.ScanPreferencesDialog._status(stand, spec)
    assert status == "Downloaded, but its OCR runtime is unavailable"
    scan_ocr_settings.ScanPreferencesDialog._on_ok(stand, None)
    assert "Repair or reinstall QUILL Scan" in messages[0]


@pytest.fixture
def dialog(monkeypatch):
    submitted = []
    manager = SimpleNamespace(submit=lambda name, func, **kw: submitted.append((name, func, kw)))
    monkeypatch.setattr(scan_ocr_settings, "shared_task_manager", lambda: manager)
    said = []
    stand = Stand(
        _busy=None,
        _cancel=scan_ocr_settings.threading.Event(),
        _lifetime=UiLifetimeToken(),
        _last_quarter=-1,
        gauge=Field(),
        progress=Field(),
        cancel_download=Field(),
        _show_details=lambda: None,
        _refresh_rows=lambda: None,
        _host=SimpleNamespace(_announce=said.append),
    )
    for name in ("_on_progress", "_download_finished"):
        method = getattr(scan_ocr_settings.ScanPreferencesDialog, name)
        setattr(stand, name, lambda *a, _m=method: _m(stand, *a))
    return stand, submitted, said


def test_the_download_is_submitted_to_the_task_manager_not_a_raw_thread(dialog, monkeypatch):
    stand, submitted, said = dialog
    spec = CATALOGUE[0]
    calls = []

    def download(model, *, progress, should_cancel):
        calls.append((model, should_cancel()))
        progress(0.5, "Downloading")

    monkeypatch.setattr(scan_ocr_settings.model_store, "download", download)
    scan_ocr_settings.ScanPreferencesDialog._begin_download(stand, spec)
    [(name, work, options)] = submitted
    assert name == "scan-ocr-model-download" and stand._busy is spec
    assert options["ui_lifetime"] is stand._lifetime
    steps = []
    work(progress_callback=steps.append, cancellation_token=None, operation_id="op")
    assert calls == [(spec, False)] and steps == [(0.5, "Downloading")]
    options["on_progress"]("op", steps[0])
    assert stand.gauge.value == 50 and said == ["Downloading OCR model, 50 percent."]
    stand._cancel.set()
    work(progress_callback=steps.append)
    assert calls[-1] == (spec, True)


def test_a_stopped_or_failed_download_ends_the_busy_state_and_is_said(dialog):
    stand, submitted, said = dialog
    spec = CATALOGUE[0]
    scan_ocr_settings.ScanPreferencesDialog._begin_download(stand, spec)
    options = submitted[0][2]
    options["on_failure"]("op", DownloadCancelled())
    assert stand._busy is None and "stopped" in said[-1]
    scan_ocr_settings.ScanPreferencesDialog._begin_download(stand, spec)
    submitted[1][2]["on_failure"]("op", RuntimeError("The disk is full."))
    assert stand._busy is None and said[-1] == "The disk is full."


def test_source_has_no_raw_thread_for_the_download():
    source = Path(scan_ocr_settings.__file__).read_text(encoding="utf-8")
    assert "threading.Thread(" not in source


def notices_module():
    path = ROOT / "standalone" / "quillscan" / "scripts" / "stage_notices.py"
    spec = importlib.util.spec_from_file_location("quillscan_stage_notices", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake(folder, name, files):
    paths = []
    for relative in files:
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fictional notice", encoding="utf-8")
        paths.append(Path(relative))
    return SimpleNamespace(
        metadata={"Name": name},
        version="1.0",
        files=[PackagePath(p.as_posix()) for p in paths],
        locate_file=lambda file: folder / file,
    )


def test_notices_stage_ocr_packages_and_pep_639_licence_folders(tmp_path, monkeypatch):
    module = notices_module()
    site = tmp_path / "site"
    (tmp_path / "base").mkdir()
    (tmp_path / "base" / "LICENSE.txt").write_text("fictional", encoding="utf-8")
    monkeypatch.setattr(module.sys, "base_prefix", str(tmp_path / "base"))
    found = [
        fake(site, "rapidocr", ["rapidocr-3.dist-info/licenses/MODEL_LICENSES.md"]),
        fake(site, "openvino", ["openvino-1.dist-info/licenses/licensing/runtime.txt"]),
        fake(site, "onnxruntime", ["onnxruntime/ThirdPartyNotices.txt", "onnxruntime/x.py"]),
        fake(site, "opencv-python-headless", ["cv2/LICENSE-3RD-PARTY.txt"]),
        fake(site, "olefile", ["olefile-1.dist-info/LICENSE.txt"]),
        fake(site, "python-bidi", ["python_bidi-1.dist-info/licenses/COPYING.LESSER"]),
        fake(site, "unrelated", ["unrelated/LICENSE"]),
    ]
    monkeypatch.setattr(module, "distributions", lambda: found)
    out = tmp_path / "out"
    module.stage(out)
    index = (out / "index.html").read_text(encoding="utf-8")
    for name in (
        "rapidocr",
        "openvino",
        "onnxruntime",
        "opencv-python-headless",
        "olefile",
        "python-bidi",
    ):
        assert f"<h2>{name} 1.0</h2>" in index
    assert "unrelated" not in index and "x.py" not in index
    assert (out / "rapidocr" / "rapidocr-3.dist-info" / "licenses" / "MODEL_LICENSES.md").is_file()
    assert (out / "onnxruntime" / "onnxruntime" / "ThirdPartyNotices.txt").is_file()
    assert (out / "olefile" / "olefile-1.dist-info" / "LICENSE.txt").is_file()
    assert (
        out / "python-bidi" / "python_bidi-1.dist-info" / "licenses" / "COPYING.LESSER"
    ).is_file()


def test_the_freeze_collects_the_bundled_ocr_engine_and_its_models():
    script = (ROOT / "standalone" / "quillscan" / "scripts" / "build_release.ps1").read_text(
        encoding="utf-8"
    )
    assert "--collect-all rapidocr" in script and "--collect-all openvino" in script
    assert "--collect-submodules bidi" in script
    # Granite Docling setup installs only from this hashed lock.
    assert "quill\\io\\scanning\\docling_requirements.txt;quill\\io\\scanning" in script


class Box:
    def __init__(self, value=""):
        self.value = value

    def GetValue(self):
        return self.value


def test_tesseract_details_say_where_discovery_found_it(monkeypatch, tmp_path):
    exe = tmp_path / "tesseract.exe"
    monkeypatch.setattr(scan_ocr_settings, "installed_engine", lambda override: exe)
    stand = SimpleNamespace(executable=Box())
    text = scan_ocr_settings.ScanPreferencesDialog._tesseract_location(stand)
    assert text == f"Found: {exe}"


def test_tesseract_details_say_what_to_do_when_not_found(monkeypatch):
    seen = []
    monkeypatch.setattr(
        scan_ocr_settings, "installed_engine", lambda override: seen.append(override)
    )
    stand = SimpleNamespace(executable=Box("  D:\OCR  "))
    text = scan_ocr_settings.ScanPreferencesDialog._tesseract_location(stand)
    assert seen == ["D:\OCR"]
    assert text.startswith("Not found") and "Tesseract executable" in text


def test_granite_requires_confirmation_then_uses_task_manager(dialog, monkeypatch):
    from quill.core import net_metered
    from quill.io.scanning.models import DOCLING_ID, MODEL_BY_ID

    stand, submitted, said = dialog
    setup = scan_ocr_settings.docling_setup
    monkeypatch.setattr(setup, "supported", lambda: True)
    monkeypatch.setattr(setup, "installed", lambda: False)
    monkeypatch.setattr(setup, "space_problem", lambda: "")
    monkeypatch.setattr(setup, "ram_advice", lambda: "Low memory warning")
    monkeypatch.setattr(net_metered, "connection_cost", lambda: net_metered.METERED)
    monkeypatch.setattr(setup, "install", lambda progress, cancel: progress(0.25, "Installing"))
    stand.selected = lambda: MODEL_BY_ID[DOCLING_ID]
    dialog_type = scan_ocr_settings.ScanPreferencesDialog
    stand._begin_download = lambda spec: dialog_type._begin_download(stand, spec)
    questions = []
    stand._ask = lambda question: questions.append(question)
    dialog_type._on_setup(stand, None)
    assert not submitted and "metered" in questions[0] and "12 GB" in questions[0]
    assert "Low memory warning" in questions[0]
    stand._ask = lambda _: True
    dialog_type._on_setup(stand, None)
    [(_, work, options)] = submitted
    work(progress_callback=lambda step: options["on_progress"]("op", step))
    assert "Installing" in said[-1]


def test_finished_granite_setup_keeps_the_persons_docling_executable(dialog):
    from quill.io.scanning.models import DOCLING_ID, MODEL_BY_ID

    stand, _submitted, said = dialog
    stand.docling = Box("D:\Tools\docling.exe")
    stand.docling.ChangeValue = stand.docling.SetValue = lambda value: setattr(
        stand.docling, "value", value
    )
    stand.models = Field()
    stand._download_finished(MODEL_BY_ID[DOCLING_ID], None)
    assert stand.docling.GetValue() == "D:\Tools\docling.exe"
    assert said[-1].endswith("is ready for OCR.")


def test_granite_space_warning_precedes_consent(dialog, monkeypatch):
    from quill.io.scanning.models import DOCLING_ID, MODEL_BY_ID

    stand, submitted, said = dialog
    setup = scan_ocr_settings.docling_setup
    monkeypatch.setattr(setup, "supported", lambda: True)
    monkeypatch.setattr(setup, "installed", lambda: False)
    monkeypatch.setattr(setup, "space_problem", lambda: "Free 12 GB")
    stand.selected = lambda: MODEL_BY_ID[DOCLING_ID]
    stand._tell = lambda message, warning: said.append((message, warning))
    scan_ocr_settings.ScanPreferencesDialog._on_setup(stand, None)
    assert said == [("Free 12 GB", True)]
    assert not submitted
