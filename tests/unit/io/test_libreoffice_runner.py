"""Exercise both document import routes without starting an office suite."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from quill.io import office_text, pages

_CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "office"


@pytest.mark.parametrize(
    "suffix,timeout", [(".doc", 90), (".xls", 90), (".ppt", 90), (".pages", 30)]
)
@pytest.mark.parametrize("outcome", ["ok", "timeout", "failure"])
def test_conversions_have_separate_temporary_profiles_and_checked_exits(
    suffix, timeout, outcome, monkeypatch, tmp_path
):
    source = tmp_path / ("First draft" + suffix)
    source.write_bytes(b"unchanged")
    seen = []

    def no_iwa(_path):
        raise ImportError

    def direct_run(*args, **kwargs):
        pytest.fail("Direct subprocess.run would bypass the timeout tree guard")

    def run(args, *, timeout_seconds):
        assert args[0] == "fixture-soffice" and args[-1] == str(source)
        assert timeout_seconds == timeout
        out = Path(args[args.index("--outdir") + 1])
        profile = next(
            arg.split("=", 1)[1] for arg in args if arg.startswith("-env:UserInstallation=")
        )
        assert profile == (out / "profile").resolve().as_uri()
        assert (out / "profile").is_dir()
        assert out not in seen
        seen.append(out)
        if outcome == "timeout":
            raise subprocess.TimeoutExpired(args, timeout_seconds)
        ext = args[args.index("--convert-to") + 1]
        fixture = {"docx": "report.docx", "xlsx": "budget.xlsx", "pptx": "deck.pptx"}[ext]
        shutil.copyfile(_CORPUS / fixture, out / f"{source.stem}.{ext}")
        # A failed process may leave an apparently readable output behind.
        return subprocess.CompletedProcess(args, int(outcome == "failure"), "", "failed")

    monkeypatch.setattr(
        "quill.core.external_tools.libreoffice_executable", lambda: "fixture-soffice"
    )
    monkeypatch.setattr(pages, "_read_pages_via_iwa", no_iwa)
    monkeypatch.setattr("quill.stability.safe_subprocess.run_subprocess_safely", run)
    monkeypatch.setattr(subprocess, "run", direct_run)

    for attempt in (1, 2):
        if suffix == ".pages":
            text = pages.read_pages_document(source).text
            assert ("## Highlights" if outcome == "ok" else "Pages import not available") in text
        elif outcome == "ok":
            result = office_text.read_office_text(source)
            assert result.text and result.conversion_engine == "libreoffice"
        else:
            with pytest.raises(office_text.LegacyOfficeFormatError, match="could not convert"):
                office_text.read_office_text(source)
        assert len(seen) == attempt
        assert not seen[-1].exists()
        assert source.read_bytes() == b"unchanged"
