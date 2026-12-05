"""Regenerate scanner documentation using the family HTML and EPUB renderer."""

import sys
from pathlib import Path
from shutil import copy2

app = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app.parents[1] / "scripts"))

from complete_docs_folder import render  # noqa: E402
from release_readiness import _resolve_pandoc  # noqa: E402

if __name__ == "__main__":
    pandoc = _resolve_pandoc()
    for source in sorted((app / "docs").glob("*.md")):
        render(source, [".html", ".epub"], source.parent, pandoc)
        html = source.with_suffix(".html")
        html.write_bytes(html.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
    site_docs = app.parents[1] / "docs" / "site" / "docs"
    site_docs.mkdir(parents=True, exist_ok=True)
    published = (
        "CHANGELOG",
        "keyboard-reference",
        "prd",
        "release-notes-1.0",
        "userguide",
    )
    for stem in published:
        copy2(app / "docs" / f"{stem}.html", site_docs / f"quillscan-{stem}.html")
