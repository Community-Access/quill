import json
import zipfile

import pytest
from PIL import Image

from scripts.build_scan_ocr_corpus import build_funsd


def test_build_funsd_manifest_uses_testing_annotations_and_images(tmp_path):
    zip_path = tmp_path / "funsd.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(
            "dataset/testing_data/annotations/sample.json",
            json.dumps({
                "form": [
                    {
                        "words": [
                            {"text": "Hello", "box": [10, 20, 40, 35]},
                            {"text": "world", "box": [45, 20, 75, 35]},
                        ]
                    }
                ]
            }),
        )
        image = tmp_path / "sample.png"
        Image.new("RGB", (100, 100), "white").save(image)
        archive.write(image, "dataset/testing_data/images/sample.png")

    output = tmp_path / "corpus"
    manifest = build_funsd(zip_path, output, limit=20)

    assert manifest["id"] == "funsd-cc-by-4-ocr-v1"
    assert manifest["split"] == "all"
    assert manifest["samples"][0]["license"].startswith("FUNSD:")
    assert (output / "images" / "sample.png").is_file()
    assert (output / "truth" / "sample.txt").read_text() == "Hello world"


def test_build_funsd_respects_the_selected_split(tmp_path):
    zip_path = tmp_path / "funsd.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(
            "dataset/training_data/annotations/train.json",
            json.dumps({"form": [{"words": [{"text": "Train", "box": [1, 2, 3, 4]}]}]}),
        )
        image = tmp_path / "train.png"
        Image.new("RGB", (10, 10), "white").save(image)
        archive.write(image, "dataset/training_data/images/train.png")

    output = tmp_path / "corpus"
    manifest = build_funsd(zip_path, output, split="training")
    assert [sample["id"] for sample in manifest["samples"]] == ["funsd-train"]
    assert manifest["split"] == "training"
    with pytest.raises(ValueError, match="split"):
        build_funsd(zip_path, tmp_path / "bad", split="unavailable")
