"""Regenerate scanner documentation using the family HTML and EPUB renderer."""

import sys
from pathlib import Path

app = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app.parents[1] / "scripts"))

from complete_docs_folder import render  # noqa: E402
from release_readiness import _resolve_pandoc  # noqa: E402

if __name__ == "__main__":
    pandoc = _resolve_pandoc()
    for source in sorted((app / "docs").glob("*.md")):
        render(source, [".html", ".epub"], source.parent, pandoc)
