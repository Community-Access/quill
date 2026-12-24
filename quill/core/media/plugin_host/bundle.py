"""Turn the VST3 path a user picked into the file pedalboard can load.

Phase 0 finding (2026-12-24): pedalboard 0.9.26 on Windows refuses a VST3
*bundle folder* ("unsupported plugin format or scan failure") for every plugin
tried -- Airwindows Consolidated, Dragonfly, which ship the VST3 3.6.10+
bundle layout -- but loads the binary inside it,
``<Name>.vst3\\Contents\\x86_64-win\\<Name>.vst3``. Older single-file plugins
(TDR Nova's ``VST3\\x64\\TDR Nova.vst3``) are already that binary. So the host
always resolves a pick to a file before loading it.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.media.plugin_host.errors import PluginBundleError

#: The VST3 bundle's 64-bit Windows architecture folder.
_ARCH_DIR = "x86_64-win"


def resolve_vst3_binary(picked: Path) -> Path:
    """The loadable binary for *picked*: a bundle folder or a single file.

    Raises :class:`PluginBundleError` with a plain reason when *picked* is not
    a 64-bit VST3 (a 32-bit-only bundle names that, because "it is not a
    plugin" would be wrong and unhelpful).
    """
    if picked.suffix.lower() != ".vst3":
        raise PluginBundleError(f"{picked.name} is not a VST3 plugin (it does not end in .vst3).")
    if picked.is_file():
        return picked
    if not picked.is_dir():
        raise PluginBundleError(f"{picked} was not found.")
    contents = picked / "Contents"
    arch = contents / _ARCH_DIR
    if arch.is_dir():
        preferred = arch / picked.name
        if preferred.is_file():
            return preferred
        inner = sorted(p for p in arch.iterdir() if p.suffix.lower() == ".vst3" and p.is_file())
        if inner:
            return inner[0]
    if (contents / "x86-win").is_dir():
        raise PluginBundleError(
            f"{picked.stem} is a 32-bit plugin; QUILL Player loads 64-bit plugins only."
        )
    raise PluginBundleError(f"{picked.stem} has no 64-bit Windows plugin inside it.")


__all__ = ["resolve_vst3_binary"]
