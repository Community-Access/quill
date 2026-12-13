"""User-initiated Granite Docling installation for Windows x64."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from quill.core.release_assets import DownloadCancelled, download_verified
from quill.io.scanning import model_store
from quill.io.scanning.models import DOCLING_ID
from quill.stability.safe_mode import should_enable_safe_mode
from quill.stability.safe_subprocess import spawn_subprocess_safely

_REVISION = "cfc93c2fafd4b19bc7ea2f4206d4579d0ab9de6a"
_MODEL_URL = f"https://huggingface.co/ibm-granite/granite-docling-258M/resolve/{_REVISION}"
_UV_URL = (
    "https://files.pythonhosted.org/packages/6a/1d/"
    "d813afac1a7cbe3eeeca8709b47bdcd5e5189d08364b8d7a9f693082f0f1/"
    "uv-0.13.8-py3-none-win_amd64.whl"
)
_UV_SHA = "cfbc13020a64cdf2f116d2936824c38edbf41e5c07f1ea291baf02e31ebf3ed0"
_FILES = (
    ("added_tokens.json", 35, "882e49757a3bea90e00df1d2dc8c18b2b526ff77380db20439feeb1f053a63cd"),
    (
        "chat_template.jinja",
        588,
        "a4b0bf4348b014acca131da664d05b61e39d5dc8af980f1913846a57ccc6d289",
    ),
    ("config.json", 1641, "4fbb5d2ad9549663e5740b36a5f45cb3d861d20d2e1c158af8569765f9864f30"),
    (
        "generation_config.json",
        169,
        "369256b622c73d709b248da31ba4332ef19c01dec6e311d8e4b671bc1321bc06",
    ),
    ("merges.txt", 916646, "b6fe424e334903f7fb84d3a106d9730455f4744b9fe3c21ee136d97a00e72502"),
    (
        "model.safetensors",
        515093104,
        "1cdad234deb1cde18ee6a586f849057f19851daf1fedce2e40aff791dbe46f61",
    ),
    (
        "preprocessor_config.json",
        486,
        "6cb6e36d6fcb88ca1502c4a26750715dc3e7dedddc9a8f17b27d8d167d1457e7",
    ),
    (
        "processor_config.json",
        68,
        "e7bff42da73ae9eec9042ef20e066e11f1ee20f025358ff79131e3c0fb549b46",
    ),
    (
        "special_tokens_map.json",
        812,
        "45c073d82ba37a1fc69c8d6a772d17a8e4f78b64b63c0fce2c77d18a3259d18e",
    ),
    ("tokenizer.json", 7153134, "673ef3c60759806916ebf37c5d9b79f7ffd53a1419f1ebd75bfec8f177c2b1b3"),
    (
        "tokenizer_config.json",
        17774,
        "261f9491897226589c131a4ac5993c495eec2104dace144f69c397682865a3a0",
    ),
    ("vocab.json", 1612698, "e2bad0ce74e6ddfece426ef99e18067f4a6c3d4e65bb6dd9cfd638450cca0142"),
)
Cancel = Callable[[], bool]
# Every package and its SHA-256, for Windows x64 and the private Python 3.12
# (docling_requirements.in says how to regenerate it).
LOCK = Path(__file__).with_name("docling_requirements.txt")
PYTHON = "3.12"


def supported() -> bool:
    return sys.platform == "win32" and platform.machine().lower() in {"amd64", "x86_64"}


def space_problem() -> str:
    try:
        free = shutil.disk_usage(model_store.existing_ancestor(folder())).free
    except OSError:
        return "Cannot check free space. Check the installation drive or choose RapidOCR."
    if free < 12 * 1024**3:
        return "Free at least 12 GB for Granite Docling setup or choose RapidOCR."
    return ""


def ram_advice() -> str:
    # A performance recommendation only. Never reject a usable CPU-only machine.
    try:
        import psutil  # type: ignore[import-untyped,unused-ignore]

        total = psutil.virtual_memory().total
    except (ImportError, OSError, RuntimeError):
        total = 0
    if not total:
        return "QUILL could not check memory. We recommend 8 GB of RAM for Granite."
    if total < 8 * 1024**3:
        return (
            "Windows reports less than 8 GB of usable RAM. Granite may be slow or run "
            "out of memory. You can continue or choose RapidOCR."
        )
    return ""


def folder() -> Path:
    return model_store.model_folder(DOCLING_ID).absolute() / "managed"


def executable() -> Path:
    return folder() / "env" / "Scripts" / "docling.exe"


def _repo() -> Path:
    return folder() / "hub" / "models--ibm-granite--granite-docling-258M"


def installed() -> bool:
    if not supported():
        return False
    root = folder()
    snapshot = _repo() / "snapshots" / _REVISION
    try:
        return (
            (root / "ready").is_file()
            and executable().is_file()
            and (_repo() / "refs" / "main").read_text(encoding="ascii") == _REVISION
            and all((snapshot / name).stat().st_size == size for name, size, _ in _FILES)
        )
    except (OSError, UnicodeError):
        return False


def _check(cancel: Cancel) -> None:
    if cancel():
        raise DownloadCancelled("Granite Docling setup stopped.")


def _run(
    args: list[str],
    env: dict[str, str],
    cancel: Cancel,
    stage: str,
    *,
    timeout: int = 1800,
    failure: str = "",
) -> None:
    _check(cancel)
    process = spawn_subprocess_safely(args, cwd=str(folder()), env=env)
    deadline = monotonic() + timeout
    with process:
        try:
            while True:
                _check(cancel)
                if monotonic() >= deadline:
                    raise model_store.ModelDownloadError(f"{stage} timed out. Try setup again.")
                try:
                    process.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()
        if process.returncode:
            raise model_store.ModelDownloadError(
                failure
                or f"{stage} failed. Check your connection and free space, then retry setup."
            )


def install_command(prefix: list[str]) -> list[str]:
    """``uv pip install`` from the hashed lock: every wheel checked, CPU PyTorch."""
    return [
        *prefix,
        "pip",
        "install",
        "--python",
        str(executable().with_name("python.exe")),
        "--only-binary=:all:",
        "--require-hashes",
        # Docling's VLM needs PyTorch; take the CPU build, never CUDA.
        "--torch-backend=cpu",
        "-r",
        str(LOCK),
    ]


def _runtime(root: Path, progress: model_store.Progress, cancel: Cancel) -> None:
    # Use an isolated Python even in a frozen QuillScan.exe with no system Python.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("UV_", "PYTHON", "PIP_"))}
    env.update({
        "UV_PYTHON_INSTALL_DIR": str(root / "python"),
        "UV_CACHE_DIR": str(root / "cache"),
        "UV_NO_PROGRESS": "1",
    })
    with TemporaryDirectory(dir=root) as tmp:
        wheel = Path(tmp) / "uv.whl"
        download_verified(
            _UV_URL,
            wheel,
            sha256=_UV_SHA,
            should_cancel=cancel,
            label="Downloading the uv installer",
        )
        uv = Path(tmp) / "uv.exe"
        with (
            zipfile.ZipFile(wheel) as archive,
            archive.open("uv-0.13.8.data/scripts/uv.exe") as src,
            uv.open("xb") as dest,
        ):
            shutil.copyfileobj(src, dest)
        prefix = [str(uv), "--no-config"]
        progress(0.10, "Setting up private Python")
        _run(
            [*prefix, "venv", "--managed-python", "--python", PYTHON, "--allow-existing", "env"],
            env,
            cancel,
            "Python setup",
        )
        progress(0.25, "Installing Docling and PyTorch for CPU. This can take several minutes.")
        _run(install_command(prefix), env, cancel, "Docling installation")
    shutil.rmtree(root / "cache", ignore_errors=True)


def install(progress: model_store.Progress, cancel: Cancel) -> None:
    if should_enable_safe_mode(sys.argv[1:], os.environ):
        raise model_store.ModelDownloadError("Model setup is disabled in Safe Mode.")
    if not supported():
        raise model_store.ModelDownloadError("Automatic Docling setup requires Windows x64.")
    if installed():
        return
    if not LOCK.is_file():
        raise model_store.ModelDownloadError(
            "This copy of QUILL is missing Docling's package list."
        )
    root = folder()
    root.mkdir(parents=True, exist_ok=True)
    problem = space_problem()
    if problem:
        raise model_store.ModelDownloadError(problem)
    _check(cancel)
    (root / "ready").unlink(missing_ok=True)
    progress(0.01, "Downloading the verified installer")
    _runtime(root, progress, cancel)
    # Probe the installed wheel in a child process before fetching the weights.
    # Its CPU requirements can change independently of the model.
    progress(0.50, "Checking PyTorch on this computer")
    _run(
        [
            str(executable().with_name("python.exe")),
            "-I",
            "-c",
            "import torch; x = torch.ones((64, 64), device='cpu'); "
            "raise SystemExit(int((x @ x)[0, 0].item() != 64))",
        ],
        dict(os.environ),
        cancel,
        "PyTorch CPU check",
        timeout=120,
        failure=(
            "PyTorch could not run a CPU calculation on this computer. "
            "Check the runtime installation or choose RapidOCR."
        ),
    )
    snapshot = _repo() / "snapshots" / _REVISION
    snapshot.mkdir(parents=True, exist_ok=True)
    total = sum(size for _, size, _ in _FILES)
    done = 0
    for name, size, sha in _FILES:
        _check(cancel)
        target = snapshot / name

        def report(fraction: float, message: str, offset: int = done, length: int = size) -> None:
            progress(0.55 + 0.40 * (offset + fraction * length) / total, message)

        download_verified(
            f"{_MODEL_URL}/{name}",
            target,
            sha256=sha,
            progress=report,
            should_cancel=cancel,
            label=f"Downloading Granite {name}",
            partial=snapshot / (name + ".part"),
        )
        done += size
    refs = _repo() / "refs"
    refs.mkdir(exist_ok=True)
    (refs / "main").write_text(_REVISION, encoding="ascii")
    progress(0.96, "Checking offline recognition on a test image")
    from PIL import Image, ImageDraw

    from quill.io.scanning.docling_engine import managed_environment

    with TemporaryDirectory(dir=root) as tmp:
        image = Image.new("RGB", (790, 480), "white")
        ImageDraw.Draw(image).multiline_text(
            (30, 45),
            "Reading test\n\nThis is a sample document for offline recognition.\n"
            "The first line contains text.\nThe second line contains numbers.\n"
            "One two three. 1 2 3.\n\nEnd of document.",
            fill="black",
            font_size=27,
            spacing=12,
        )
        sample = Path(tmp) / "check.png"
        image.save(sample)
        _run(
            [
                str(executable()),
                "convert",
                "--to",
                "md",
                "--output",
                tmp,
                "--vlm-model",
                "granite_docling",
                str(sample.relative_to(root)),
            ],
            managed_environment(),
            cancel,
            "Offline recognition check",
        )
        if not (Path(tmp) / "check.md").is_file() or not (Path(tmp) / "check.md").stat().st_size:
            raise model_store.ModelDownloadError("Docling returned no test document. Retry setup.")
    _check(cancel)
    (root / "ready").write_text(_REVISION, encoding="ascii")


def remove() -> None:
    """Remove only the private runtime, including an interrupted setup."""
    root = folder()
    if root.is_dir():
        shutil.rmtree(root)
