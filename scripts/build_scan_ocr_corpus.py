"""Download and prepare an attributed public OCR document corpus.

FUNSD is CC-BY 4.0 and provides scanned forms plus word-level JSON truth.
The generated corpus preserves source files, but checks only the transcription
text in this first automation step. It does not claim layout or reading-order
parity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

FUNSD_URL = "https://guillaumejaume.github.io/FUNSD/dataset.zip"
FUNSD_LICENSE = "FUNSD: CC-BY 4.0"


def _download(url: Path | str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return
    request = urllib.request.Request(str(url), headers={"User-Agent": "QUILL-Scan-OCR-Corpus"})
    with urllib.request.urlopen(request, timeout=60) as response, target.open("wb") as output:
        while block := response.read(1024 * 1024):
            output.write(block)


def _truth(annotation: dict) -> str:
    words = []
    for form in annotation.get("form", []):
        if not isinstance(form, dict):
            continue
        for word in form.get("words", []):
            if not isinstance(word, dict):
                continue
            text = word.get("text")
            box = word.get("box")
            if isinstance(text, str) and text and isinstance(box, list) and len(box) == 4:
                words.append((int(box[1]), int(box[0]), text))
    words.sort(key=lambda row: (row[0], row[1]))
    lines = []
    current = []
    current_top = None
    for top, left, text in words:
        del left
        if current_top is None or abs(top - current_top) <= 20:
            current.append(text)
            current_top = top if current_top is None else (current_top + top) // 2
        else:
            lines.append(" ".join(current))
            current = [text]
            current_top = top
    if current:
        lines.append(" ".join(current))
    return "\n".join(lines)


def build_funsd(
    zip_path: Path,
    output: Path,
    *,
    limit: int = 20,
    split: str = "all",
) -> dict:
    if split not in {"all", "testing", "training"}:
        raise ValueError("split must be all, training or testing")
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    ids_seen = set()
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        images = {}
        annotations = {}
        for name in names:
            normalized = name.replace("\\", "/")
            if normalized.startswith("__MACOSX/"):
                continue
            if split != "all" and f"/{split}_data/" not in f"/{normalized}":
                continue
            if not any(
                f"/{candidate}_data/" in f"/{normalized}" for candidate in ("testing", "training")
            ):
                continue
            if normalized.lower().endswith((".png", ".jpg", ".jpeg")):
                images[Path(normalized).name] = name
            if normalized.endswith(".json"):
                annotations[Path(normalized).stem] = name
        for stem, annotation_name in sorted(annotations.items()):
            if len(rows) >= limit:
                break
            image_name = images.get(f"{stem}.png")
            if image_name is None:
                image_name = images.get(f"{stem}.jpg")
            if image_name is None:
                continue
            annotation = json.loads(archive.read(annotation_name).decode("utf-8"))
            truth = _truth(annotation)
            if not truth.strip():
                continue
            image_id = f"funsd-{stem}"
            if image_id in ids_seen:
                continue
            ids_seen.add(image_id)
            image_bytes = archive.read(image_name)
            image_path = output / "images" / f"{stem}.png"
            image_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.write_bytes(image_bytes)
            truth_path = output / "truth" / f"{stem}.txt"
            truth_path.parent.mkdir(parents=True, exist_ok=True)
            truth_path.write_text(truth, encoding="utf-8")
            rows.append({
                "id": image_id,
                "image": f"images/{stem}.png",
                "truth": f"truth/{stem}.txt",
                "language": "eng",
                "condition": "scanned-form",
                "source": FUNSD_URL,
                "license": FUNSD_LICENSE,
            })
    if not rows:
        raise ValueError("No FUNSD test images and annotations were found")
    manifest = {
        "version": 1,
        "id": "funsd-cc-by-4-ocr-v1",
        "source_archive_sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
        "samples": rows,
        "split": split,
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("tests/corpus/ocr-funsd"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/scan-ocr/funsd.zip"))
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--split", choices=("all", "testing", "training"), default="all")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 199:
        parser.error("--limit must be from 1 to 199")
    try:
        _download(FUNSD_URL, args.cache)
        manifest = build_funsd(args.cache, args.output, limit=args.limit, split=args.split)
    except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        print(f"Could not build OCR corpus: {error}", file=sys.stderr)
        return 2
    print(f"Built {len(manifest['samples'])} FUNSD samples at {args.output / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
