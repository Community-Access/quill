"""Stage local notices for the frozen scanner's Python runtime dependencies."""

import html
import shutil
import sys
from importlib.metadata import distributions
from pathlib import Path


def stage(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    python_notice = Path(sys.base_prefix) / "LICENSE.txt"
    shutil.copyfile(python_notice, output / "Python-LICENSE.txt")
    rows.append(
        f"<h2>Python {sys.version.split()[0]}</h2><p>Application runtime. "
        '<a href="Python-LICENSE.txt">Python license and notices</a>.</p>'
    )
    for dist in sorted(distributions(), key=lambda d: d.metadata["Name"].casefold()):
        name = dist.metadata["Name"]
        key = name.casefold()
        if key not in {
            "pneuma-pagescan",
            "wxpython",
            "pillow",
            "pypdf",
            "pypdfium2",
            "rapidocr",
            "onnxruntime",
            "opencv-python-headless",
            "openvino",
            "pyinstaller",
            "prismatoid",
            "truststore",
            "comtypes",
            "websockets",
        } and not (key.startswith("winrt-")):
            continue
        links = []
        for file in dist.files or ():
            # PEP 639 wheels keep notices under dist-info/licenses/ with names such
            # as Apache-2.0.txt, so the folder counts as well as the file name.
            named = any(
                word in file.name.lower() for word in ("license", "licence", "copying", "notice")
            )
            if not named and "licenses" not in file.parts[:-1]:
                continue
            source = Path(dist.locate_file(file))
            if not source.is_file() or ".." in file.parts:
                continue
            relative = Path(name) / file
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            links.append(
                f'<li><a href="{html.escape(relative.as_posix())}">'
                f"{html.escape(file.as_posix())}</a></li>"
            )
        if not links:
            raise ValueError(f"No license notice found for {name}")
        rows.append(
            f"<h2>{html.escape(name)} {html.escape(dist.version)}</h2><ul>"
            + "".join(links)
            + "</ul>"
        )
    (output / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        "<title>QUILL Scan open-source notices</title><main><h1>Open-source notices</h1>"
        + "".join(rows)
        + "<h2>Camera shutter sound</h2><p>A recording of a Holga 120S camera's shutter, "
        "made by Doitashimashite (Dutch Wikipedia) in 2006 and released into the public "
        'domain: <a href="https://commons.wikimedia.org/wiki/File:Holga_shuttersound.ogg">'
        "Holga shuttersound.ogg on Wikimedia Commons</a>. Trimmed and levelled for QUILL.</p>"
        + "</main></html>",
        encoding="utf-8",
    )


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
