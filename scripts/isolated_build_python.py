"""Run a build step on the system Python, seeing one pinned package folder only.

QUILL Scan and QUILL Capture used to build inside a throwaway venv, so that
PyInstaller, which bundles whatever it can import, could import only the pinned
packages and never the rest of the build machine's Python. Jeff's rule is
system Python only, with no venvs anywhere, build scaffolding included, so the
isolation now comes from the interpreter instead:

    python -I -S isolated_build_python.py <folder> -m PyInstaller ...
    python -I -S isolated_build_python.py <folder> -c "code"
    python -I -S isolated_build_python.py <folder> script.py args...

``-I`` drops the user site-packages and every PYTHON* variable (PYTHONPATH
included) and ``-S`` drops the system site-packages, which leaves the standard
library alone on ``sys.path``. This file then adds ``<folder>`` (filled by
``pip install --target``) with ``site.addsitedir``, which also runs the folder's
own ``.pth`` files, exactly as a venv's site-packages would (pywin32 needs its
``.pth``). The rest of the command line behaves as ``python`` itself would,
including putting the working folder (``-m``, ``-c``) or the script's folder
(a script) first on ``sys.path``. Only the standard library is used here,
because nothing else is importable until the folder is added.

PyInstaller starts helper Pythons of its own (``PyInstaller.isolated`` and
``exec_python``) from ``sys.executable``. Without care those would start
without ``-I -S`` and see the whole system site-packages again, so when this
runs PyInstaller it routes every helper back through this file.
"""

from __future__ import annotations

import os
import runpy
import site
import sys

_RUNNER = os.path.abspath(__file__)
_USAGE = (
    "usage: python -I -S isolated_build_python.py [--child] <folder> "
    "(-m module | -c code | - | script) [args...]"
)


def _route_pyinstaller_helpers(folder: str) -> None:
    """Start PyInstaller's helper Pythons isolated, against the same folder."""
    from PyInstaller import compat

    original = getattr(compat, "__wrap_python")

    def wrap(args, kwargs):
        cmd, kwargs = original(args, kwargs)
        at = cmd.index(sys.executable)
        rest = list(cmd[at + 1 :])
        flags = []
        while rest and rest[0] in ("-O", "-OO"):
            flags.append(rest.pop(0))
        isolated = [sys.executable, *flags, "-I", "-S", _RUNNER, "--child", folder]
        return [*cmd[:at], *isolated, *rest], kwargs

    setattr(compat, "__wrap_python", wrap)


def main(argv: list[str]) -> int:
    child = bool(argv) and argv[0] == "--child"
    if child:
        argv = argv[1:]
    if len(argv) < 2:
        print(_USAGE, file=sys.stderr)
        return 2
    if not (sys.flags.isolated and sys.flags.no_site):
        print("Run this under python -I -S, or the system site-packages leak in.", file=sys.stderr)
        return 2
    folder = os.path.abspath(argv[0])
    if not os.path.isdir(folder):
        print(f"No package folder at {folder}.", file=sys.stderr)
        return 2
    if child:
        # A PyInstaller helper: PYTHONPATH is the one PyInstaller set for it
        # (the --paths folders), since the top-level run cleared the user's.
        extra = os.environ.get("PYTHONPATH", "")
        sys.path[:0] = [entry for entry in extra.split(os.pathsep) if entry]
    else:
        # -I already ignores these here; clear them so no child inherits them.
        for name in [n for n in os.environ if n.upper().startswith("PYTHON")]:
            del os.environ[name]
    site.addsitedir(folder)
    mode, rest = argv[1], argv[2:]
    if mode in ("-c", "-"):
        if mode == "-c" and not rest:
            print(_USAGE, file=sys.stderr)
            return 2
        if mode == "-c":
            source, name, sys.argv = rest[0], "<string>", ["-c", *rest[1:]]
        else:
            source, name, sys.argv = sys.stdin.read(), "<stdin>", ["-", *rest]
        sys.path.insert(0, "")
        code = compile(source, name, "exec")
        exec(code, {"__name__": "__main__", "__builtins__": __builtins__})
        return 0
    if mode == "-m":
        if not rest:
            print(_USAGE, file=sys.stderr)
            return 2
        module = rest[0]
        sys.argv = [module, *rest[1:]]
        sys.path.insert(0, os.getcwd())
        if module.split(".")[0] == "PyInstaller":
            _route_pyinstaller_helpers(folder)
        runpy.run_module(module, run_name="__main__", alter_sys=True)
        return 0
    script = os.path.abspath(mode)
    sys.argv = [mode, *rest]
    sys.path.insert(0, os.path.dirname(script))
    runpy.run_path(script, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
