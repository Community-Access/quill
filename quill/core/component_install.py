"""All-or-nothing install of an unpacked component into a live folder.

Split out of ``release_assets`` (#2398). No ``wx`` imports.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from quill.core.error_codes import CodedError


class ComponentInstallError(CodedError):
    """The verified files could not be put in place; the old install is intact."""

    code = "QUILL-RELEASE-ASSET-INSTALL"


def install_tree(source: Path, target: Path) -> None:
    """Copy every file under *source* into *target* all-or-nothing.

    ``copytree(dirs_exist_ok=True)`` into the live folder left a mixed old/new
    engine when a locked DLL or a full disk stopped it half way (#2398). The
    target may hold other components' files (the spell-check folder holds every
    language), so the folder is never swapped whole: each file is first staged
    beside its destination (the step that fills the disk, if anything does),
    then renamed into place with the old copy kept until every rename succeeded,
    and put back if one did not.
    """
    staged: list[tuple[Path, Path]] = []
    try:
        for src in sorted(p for p in source.rglob("*") if p.is_file()):
            dst = target / src.relative_to(source)
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".quill-new")
            staged.append((tmp, dst))
            shutil.copy2(src, tmp)
    except OSError as exc:
        for tmp, _dst in staged:
            tmp.unlink(missing_ok=True)
        raise ComponentInstallError(f"Could not install the component: {exc}") from exc

    done: list[tuple[Path, Path | None]] = []
    try:
        for tmp, dst in staged:
            backup: Path | None = None
            if dst.exists():
                backup = dst.with_name(dst.name + ".quill-old")
                os.replace(dst, backup)
            done.append((dst, backup))
            os.replace(tmp, dst)
    except OSError as exc:
        for dst, backup in reversed(done):
            try:
                if backup is not None:
                    os.replace(backup, dst)
                else:
                    dst.unlink(missing_ok=True)
            except OSError:
                pass
        for tmp, _dst in staged:
            tmp.unlink(missing_ok=True)
        raise ComponentInstallError(
            "Could not install the component because a file is in use. "
            "Close anything using it and try again."
        ) from exc
    for _dst, backup in done:
        if backup is not None:
            try:
                backup.unlink(missing_ok=True)
            except OSError:
                pass  # a loaded DLL can be renamed but not deleted; harmless leftover
