"""Explicit history downloads, including non-audio production outputs."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path

from quill.core.publish import auphonic


def available_files(
    status: auphonic.ProductionStatus,
) -> tuple[list[dict[str, object]], int]:
    """Only real returned filenames with trusted result URLs; never invent outputs."""
    outputs = [
        dict(item)
        for item in status.output_files
        if isinstance(item.get("filename"), str)
        and str(item["filename"]).strip()
        and isinstance(item.get("download_url"), str)
        and auphonic.is_result_url(str(item["download_url"]))
    ]
    return outputs, len(status.output_files) - len(outputs)


@dataclass(slots=True)
class DownloadResult:
    """Completed files survive a later failure or cancellation."""

    files: list[Path] = field(default_factory=list)
    error: str = ""
    cancelled: bool = False


def download_files(
    token: str,
    status: auphonic.ProductionStatus,
    indices: list[int],
    folder: Path,
    *,
    is_cancelled: Callable[[], bool],
    progress: Callable[[str], None],
) -> DownloadResult:
    """Fetch selected returned files sequentially using the reviewed client."""
    from quill.core.publish.auphonic_run import said

    result = DownloadResult()
    files, _ = available_files(status)
    if not status.done:
        result.error = "This production is not finished. Check Files again after it finishes."
        return result
    if not indices or any(i < 0 or i >= len(files) for i in indices):
        result.error = "Choose at least one available production file."
        return result
    for number, index in enumerate(dict.fromkeys(indices), 1):
        try:
            if is_cancelled():
                raise auphonic.AuphonicCancelled("Download stopped.")
            item = files[index]
            progress(f"Downloading file {number} of {len(set(indices))}: {item['filename']}")
            result.files.extend(
                auphonic.download_results(
                    token,
                    replace(status, output_files=[item]),
                    folder,
                    is_cancelled=is_cancelled,
                )
            )
        except auphonic.AuphonicCancelled:
            result.cancelled = True
            break
        except Exception as error:  # noqa: BLE001 - preserve partial successes, report safely
            result.error = said(error)
            break
    return result
