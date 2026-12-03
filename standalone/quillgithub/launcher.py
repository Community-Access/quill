"""Quill GitHub standalone launcher."""

import os
import sys
from pathlib import Path


def main() -> int:
    if getattr(sys, "frozen", False):
        anchor = Path(sys.executable).resolve().parent
        if (anchor / "data").is_dir():
            os.environ.setdefault("QUILL_APP_ROOT", str(anchor))
            os.environ.setdefault("QUILL_PORTABLE", "1")
    from quill.apps.quillgithub import main as run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
