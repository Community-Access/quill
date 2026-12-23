"""Fail a release build when the builder's virtualenv does not match pyproject.

``standalone/runtime/quillville-runtime.spec`` builds with
``collect_all("quill")``, so PyInstaller bundles whatever is importable in the
virtualenv running it. Nothing declared what that should be, so the shared
QuillVille Runtime's contents were a photograph of one machine at one moment.

Two real failures came from that, both silent:

* wxPython sat at 4.2.5 while ``[ui]`` pins ``wxPython==4.3.1``. The runtime
  shipped wxWidgets 3.2.9 instead of 3.3.3 and the build reported success.
* ``vosk``, ``soundfile`` and ``hf_xet`` were absent, so a runtime shipped with
  no offline dictation -- again with a clean exit code.

Neither is detectable from the built artifact without unpacking the installer
and diffing it against a known-good one, which is how they were eventually
found. Checking before the build costs a second.

Usage::

    python scripts/check_build_env.py --groups runtime
    python scripts/check_build_env.py --groups runtime --python path/to/python.exe

Exits non-zero, listing every offending package, when a requirement is missing
or the installed version does not satisfy it.

``--repo <clone>`` also checks that ``import quill`` in that interpreter loads
the clone being built. An editable install points ``quill`` at whichever clone
ran ``pip install -e``, so a build in a second clone or worktree used to bundle
the *other* clone's code with a clean exit -- QUILL Cast's 2026-12-14 demo build
shipped stale modules and no ``quill.ui.list_enter_hook``, so Chapter Review
could not open. ``scripts/BuildEnv.ps1`` puts the clone first on PYTHONPATH;
this proves it took.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import InvalidVersion, Version

_REPO_ROOT = Path(__file__).resolve().parents[1]

#: Packages that must NOT be installed, with why. A requirement check only asks
#: whether what is needed is there; it never noticed what should be gone.
#: ``github-copilot-sdk`` 1.x and ``microsoft-copilot-sdk`` 2.x both install a
#: top-level ``copilot`` package, so with both present PyInstaller bundles a mix
#: of the two, and uninstalling either one deletes files the other needs. The
#: committed runtime inventory still lists the 1.x distribution for exactly this
#: reason (complete.md, "Copilot SDK 2.0 runtime verification").
FORBIDDEN: dict[str, str] = {
    "github-copilot-sdk": (
        "the Copilot SDK 1.x, superseded by microsoft-copilot-sdk 2.0.1; both install "
        "the same 'copilot' package"
    ),
}


#: The caldav -> niquests -> urllib3-future chain: nothing under quill/ imports
#: it and pyproject declares none of it, yet it reached Quill Weather's signed
#: build (jh2 and qh3 failed the runtime inventory gate, 2026-12-23).
#: ``quillville-runtime.spec`` excludes these names; this list is what the
#: test of that spec holds it to.
URLLIB3_FORK_CHAIN: tuple[str, ...] = (
    "caldav",
    "niquests",
    "wassima",
    "urllib3_future",
    "jh2",
    "qh3",
)


def is_urllib3_fork(package_dir: Path) -> bool:
    """Whether the ``urllib3`` package in *package_dir* is really urllib3-future.

    urllib3-future ships a ``.pth`` that copies itself over the real urllib3 in
    site-packages at every interpreter start, leaving ``.u3f_sync`` behind; its
    HTTP/2 and HTTP/3 layer lives in ``contrib/hface``, which urllib3 has never
    had. pip still reports the real urllib3, so only the files can tell.
    """
    return (package_dir / ".u3f_sync").is_file() or (package_dir / "contrib" / "hface").is_dir()


def urllib3_fork_problem(python: str | None = None) -> str | None:
    """Why the interpreter's ``urllib3`` must not be frozen, or None when it is the real one.

    Excluding jh2 and qh3 is not enough while ``urllib3`` is the fork: the
    frozen fork then cannot open an HTTPS connection to any HTTP/2 server
    (NotImplementedError from its protocol factory, checked against
    api.weather.gov), so every app's weather, feed and update fetches break.
    Shipping jh2 and qh3 instead is undeclared payload. The build stops either
    way, saying how to restore urllib3 without uninstalling anything.
    """
    code = (
        "import importlib.util,os;s=importlib.util.find_spec('urllib3');"
        "print(os.path.dirname(s.origin) if s and s.origin else '')"
    )
    if python is None or Path(python) == Path(sys.executable):
        import importlib.util

        spec = importlib.util.find_spec("urllib3")
        location = str(Path(spec.origin).parent) if spec and spec.origin else ""
    else:
        result = subprocess.run([python, "-c", code], capture_output=True, text=True, check=False)
        location = result.stdout.strip()
    if not location or not is_urllib3_fork(Path(location)):
        return None
    target = python or sys.executable
    return (
        f"urllib3: {location} holds urllib3-future, not urllib3 (its .pth overwrites "
        "urllib3 at every interpreter start). A frozen build would ship the fork, "
        "which needs jh2 and qh3 for HTTP/2 and HTTP/3. Restore the real urllib3 "
        "and keep caldav/niquests working with: "
        f'set URLLIB3_NO_OVERRIDE=1 && "{target}" -m pip install --force-reinstall '
        f'--no-binary urllib3-future urllib3-future && "{target}" -m pip install '
        "--force-reinstall urllib3"
    )


def _expand(group: str, optional: dict[str, list[str]], seen: set[str]) -> list[Requirement]:
    """Every requirement in ``group``, following ``quill[other]`` references.

    The runtime group is expressed as ``quill[ui]``-style references so it stays
    a single source of truth rather than a copy that drifts from the groups it
    names.
    """
    if group in seen:
        return []
    seen.add(group)
    out: list[Requirement] = []
    for spec in optional.get(group, []):
        requirement = Requirement(spec)
        if requirement.name == "quill" and requirement.extras:
            for extra in requirement.extras:
                out.extend(_expand(extra, optional, seen))
        else:
            out.append(requirement)
    return out


def _installed(python: str | None) -> dict[str, str]:
    """Installed distributions of the target interpreter, name -> version."""
    if python is None or Path(python) == Path(sys.executable):
        from importlib.metadata import distributions

        # .get(), not ["Name"]: subscripting warns (and will later raise) when a
        # distribution has no Name, which a broken sdist in site-packages can hit.
        return {
            name.lower().replace("_", "-"): (d.version or "")
            for d in distributions()
            if (name := d.metadata.get("Name"))
        }
    # A different interpreter (the release venv) -- ask it directly.
    code = (
        "import json;from importlib.metadata import distributions;"
        "print(json.dumps({n.lower().replace('_','-'): d.version "
        "for d in distributions() if (n := d.metadata.get('Name'))}))"
    )
    result = subprocess.run([python, "-c", code], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def _applies(requirement: Requirement, python: str | None) -> bool:
    """Whether an environment marker (``sys_platform == 'win32'``) applies."""
    if requirement.marker is None:
        return True
    if python is None or Path(python) == Path(sys.executable):
        return requirement.marker.evaluate()
    # Markers here are platform-based and both interpreters are the same OS.
    return requirement.marker.evaluate()


def check(groups: list[str], python: str | None) -> list[str]:
    data = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    optional = data["project"].get("optional-dependencies", {})
    unknown = [g for g in groups if g not in optional]
    if unknown:
        raise SystemExit(f"No such dependency group(s) in pyproject.toml: {', '.join(unknown)}")

    requirements: list[Requirement] = []
    for group in groups:
        requirements.extend(_expand(group, optional, set()))

    installed = _installed(python)
    problems: list[str] = []
    for requirement in requirements:
        if not _applies(requirement, python):
            continue
        name = requirement.name.lower().replace("_", "-")
        have = installed.get(name)
        if have is None:
            problems.append(f"{requirement.name}: MISSING (need {requirement.specifier or 'any'})")
            continue
        if not requirement.specifier:
            continue
        try:
            ok = requirement.specifier.contains(Version(have), prereleases=True)
        except InvalidVersion:
            continue  # a local/editable version string we cannot compare
        if not ok:
            problems.append(f"{requirement.name}: installed {have}, needs {requirement.specifier}")
    for name, why in FORBIDDEN.items():
        if name in installed:
            problems.append(f"{name}: installed {installed[name]}, must be removed ({why})")
    fork = urllib3_fork_problem(python)
    if fork:
        problems.append(fork)
    return problems


def quill_source_problem(repo: Path, python: str | None) -> str | None:
    """Why ``import quill`` in ``python`` does not load ``repo/quill``, or None."""
    # From a neutral folder: `-c` puts the working directory first on sys.path,
    # and a check run from the clone's root would pass by finding ./quill even
    # when PyInstaller (run from the app's folder) would not.
    result = subprocess.run(
        [python or sys.executable, "-c", "import quill; print(quill.__file__)"],
        capture_output=True,
        text=True,
        check=False,
        cwd=tempfile.gettempdir(),
    )
    if result.returncode != 0:
        return f"quill: cannot be imported ({result.stderr.strip().splitlines()[-1:]})"
    loaded = Path(result.stdout.strip()).resolve().parent
    expected = (repo / "quill").resolve()
    if loaded != expected:
        return (
            f"quill: imports from {loaded}, not the clone being built ({expected}); "
            f"put {repo.resolve()} first on PYTHONPATH (scripts/BuildEnv.ps1 does)"
        )
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--groups",
        default="runtime",
        help="Comma-separated pyproject optional-dependency groups (default: runtime).",
    )
    parser.add_argument(
        "--python",
        default=None,
        help="Interpreter to inspect. Defaults to the one running this script.",
    )
    parser.add_argument(
        "--repo",
        default=None,
        help="The clone being built: fail unless `import quill` loads its quill package.",
    )
    args = parser.parse_args()

    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    problems = check(groups, args.python)
    if args.repo:
        source = quill_source_problem(Path(args.repo), args.python)
        if source:
            problems.append(source)
    target = args.python or sys.executable
    if problems:
        print(f"Build environment does not match pyproject [{', '.join(groups)}]:", file=sys.stderr)
        for line in problems:
            print(f"  - {line}", file=sys.stderr)
        print(f"\nInterpreter: {target}", file=sys.stderr)
        print(
            f'Fix with: "{target}" -m pip install -e ".[{",".join(groups)}]"',
            file=sys.stderr,
        )
        forbidden = [name for name in FORBIDDEN if any(p.startswith(f"{name}:") for p in problems)]
        if forbidden:
            print(
                f'and first: "{target}" -m pip uninstall -y {" ".join(forbidden)}',
                file=sys.stderr,
            )
        return 1
    print(f"Build environment satisfies pyproject [{', '.join(groups)}].")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
