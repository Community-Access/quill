"""The interpreter that runs Player's plugin helper, from source and frozen.

The helper is started as ``<interpreter> -m quill.core.media.plugin_host.helper``
(:func:`quill.core.media.plugin_host.session.helper_argv`). Which executable can
take ``-m`` depends on how Player was started, and there are three ways:

* **From source, or a portable bundle.** ``sys.executable`` is a real CPython
  (``python.exe``, or the portable bundle's ``pythonw.exe``), and ``-m`` is
  CPython's own. The helper speaks JSON lines over stdin and stdout; a
  ``pythonw.exe`` child has working streams when the parent hands it pipes,
  as ``spawn_subprocess_safely`` does (checked 2026-12-24: a ``pythonw.exe``
  child read a line from its piped stdin and answered on its piped stdout).
  ``python.exe`` opens no console either, because the spawn passes
  ``CREATE_NO_WINDOW``.
* **QUILL's own ``quill.exe``.** A renamed ``pythonw.exe``, not frozen. Its
  build-generated ``sitecustomize`` starts QUILL only on a bare launch or a
  file association, so ``quill.exe -m <module>`` runs the module, as the
  braille worker already relies on (``quill.core.braille_worker_client``).
* **The installed shared runtime.** ``sys.executable`` is
  ``QuillVilleRuntime.exe``, a *PyInstaller* bootloader (``sys.frozen`` is
  set; there is no ``python.exe`` in the bundle). PyInstaller itself has no
  ``-m``, but the runtime's entry script (``standalone/runtime/runtime_launcher.py``)
  implements it: ``QuillVilleRuntime.exe -m <module> args`` runs the module
  with ``runpy`` as ``__main__``, which is how every QuillVille app starts and
  how ``scripts/check_runtime_imports.py`` probes the bundle. The bootloader
  is windowed (``console=False``), so it is the console-less choice already,
  and its streams are real when the parent passes pipes (checked 2026-12-24
  with a windowed PyInstaller 6 build of pedalboard and PyAV). The helper
  module is in the bundle through ``collect_all("quill")``; pedalboard and PyAV
  through the runtime spec.

Any other frozen executable is a single-app bootloader with no ``-m`` route
at all, so this refuses it rather than starting the app a second time.

wx-free and strict-typed. It never imports the helper (the GPL boundary).
"""

from __future__ import annotations

import sys
from pathlib import Path

from quill.core.media.plugin_host.errors import PluginHostError

#: The shared runtime's executable, by stem: the one frozen program that takes ``-m``.
RUNTIME_STEM = "quillvilleruntime"


def helper_python(*, executable: str | None = None, frozen: bool | None = None) -> str:
    """The executable that can run ``-m quill.core.media.plugin_host.helper``.

    *executable* and *frozen* default to this process's ``sys.executable`` and
    ``sys.frozen``; tests pass them. Raises :class:`PluginHostError` when this
    build has no way to run a module.
    """
    exe = sys.executable if executable is None else executable
    exe = (exe or "").strip().strip('"')
    if not exe:
        raise PluginHostError("No Python interpreter was found to start the plugin helper.")
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if not is_frozen:
        return exe
    if Path(exe).stem.lower() == RUNTIME_STEM:
        return exe
    raise PluginHostError(
        f"This build of the app ({Path(exe).name}) cannot start the plugin helper: "
        "plugins need the QuillVille Runtime."
    )


__all__ = ["RUNTIME_STEM", "helper_python"]
