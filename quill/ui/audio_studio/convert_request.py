"""The Convert Audio dialog's wx-free request building (GATE-11 split from the dialog).

``ConvertRequest`` and :func:`build_request` turn the dialog's raw choices into a
runnable request, :func:`apply_advanced` layers the Advanced overrides onto a
preset, and :func:`discard_import` removes the audio Convert from URL downloaded.
All of it is pure or file-only, so it is unit-tested without a window; the dialog
module re-exports each name so the old import path keeps working.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.audio.convert import Channels, ConversionSpec, OnExisting
from quill.core.audio.dsp import DspOptions, build_dsp_filters
from quill.core.audio.exact_optilab import ExactOptilab
from quill.core.audio.presets import preset_spec


@dataclass(frozen=True, slots=True)
class ConvertRequest:
    """The resolved user choices from the dialog, ready for :func:`plan_and_run`.

    ``queue`` is the list of ``(entry, root)`` pairs plan_jobs expects: a file
    (root ``None``) or a folder (root = itself, for source-tree mirroring).
    """

    queue: list[tuple[Path, Path | None]]
    dest_dir: Path
    spec: ConversionSpec
    recurse: bool
    on_existing: OnExisting
    flatten: bool = False


def build_request(
    entries: list[tuple[Path, Path | None]],
    *,
    fmt: str,
    preset_id: str,
    dest_dir: Path,
    recurse: bool,
    on_existing: OnExisting,
    flatten: bool = False,
) -> ConvertRequest | None:
    """Assemble a :class:`ConvertRequest` from raw dialog values (pure).

    Returns ``None`` when the request is not runnable (no inputs or no
    destination), so the caller can report a friendly "nothing to convert"
    rather than start an empty run. The preset supplies the base spec; the
    chosen output format overrides the preset's format.
    """
    if not entries or str(dest_dir).strip() in ("", "."):
        return None
    spec = replace(preset_spec(preset_id), fmt=fmt.strip().lower())
    return ConvertRequest(
        queue=list(entries),
        dest_dir=Path(dest_dir),
        spec=spec,
        recurse=recurse,
        on_existing=on_existing,
        flatten=flatten,
    )


def apply_advanced(
    base: ConversionSpec,
    *,
    bitrate_kbps: int | None = None,
    sample_rate: int | None = None,
    channels: Channels | None = None,
    bit_depth: int | None = None,
    dsp: DspOptions | None = None,
    exact_optilab: ExactOptilab | None = None,
) -> ConversionSpec:
    """Layer Advanced overrides onto a preset's *base* spec (pure).

    Every argument is optional: ``None`` (the neutral choice) leaves the preset's
    value untouched, so Advanced only changes what the user explicitly set. The
    DSP toggles compose into ``ConversionSpec.filters`` via
    :func:`build_dsp_filters`, replacing any preset filters when *dsp* is given.
    """
    return replace(
        base,
        bitrate_kbps=bitrate_kbps if bitrate_kbps is not None else base.bitrate_kbps,
        sample_rate=sample_rate if sample_rate is not None else base.sample_rate,
        channels=channels if channels is not None else base.channels,
        bit_depth=bit_depth if bit_depth is not None else base.bit_depth,
        filters=build_dsp_filters(dsp) if dsp is not None else base.filters,
        exact_optilab=exact_optilab if exact_optilab is not None else base.exact_optilab,
    )


def discard_import(path: Path | None) -> None:
    """Delete a link's downloaded audio once nothing needs it (and its folder, if empty).

    Convert from URL downloads into a fresh temp folder; neither a finished, a
    cancelled nor a failed conversion ever removed it. Only the downloaded file is
    deleted: the converted output may have been written beside it.
    """
    if path is None:
        return
    try:
        path.unlink(missing_ok=True)
        path.parent.rmdir()
    except OSError:
        pass  # the folder holds converted output, or a reader still has the file
