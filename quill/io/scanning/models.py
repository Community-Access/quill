"""OCR choices exposed by QUILL Scan.

The catalogue is deliberately separate from the UI and the runners.  It is
the source of truth for descriptions, licences, privacy promises, pinned
optional assets and recommendations, so a model cannot look different in the
Preferences dialog, diagnostics and the release notes.

Before adding an engine or changing its runtime, verify its platform, CPU,
GPU, RAM and disk requirements. Check hard limits before downloads, explain
warnings and alternatives in Preferences, and test that blocked setup does
no network work. Validate the runtime offline before marking it ready.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "CATALOGUE",
    "DOCLING_ID",
    "MODEL_BY_ID",
    "OPENVINO_ID",
    "PPOCRV5_ENHANCED_ID",
    "PPOCRV5_MOBILE_ARABIC_ID",
    "PPOCRV5_MOBILE_ID",
    "PPOCRV5_MOBILE_IDS",
    "PPOCRV5_ONNX_ID",
    "RAPIDOCR_V6_ID",
    "RECOMMENDED_ID",
    "TESSERACT_ID",
    "WINDOWS_ID",
    "ModelAsset",
    "ModelSpec",
    "engine_label",
    "legacy_engine_id",
    "model",
    "ocr_status",
    "pretty_bytes",
]

WINDOWS_ID = "windows-ocr"
TESSERACT_ID = "tesseract"
RAPIDOCR_V6_ID = "rapidocr-v6-small"
PPOCRV5_MOBILE_ID = "ppocrv5-mobile-english"
PPOCRV5_MOBILE_ARABIC_ID = "ppocrv5-mobile-arabic"
PPOCRV5_MOBILE_IDS = (
    PPOCRV5_MOBILE_ID,
    "ppocrv5-mobile-latin",
    "ppocrv5-mobile-cyrillic",
    "ppocrv5-mobile-greek",
    PPOCRV5_MOBILE_ARABIC_ID,
    "ppocrv5-mobile-devanagari",
)
PPOCRV5_ENHANCED_ID = "ppocrv5-enhanced"
PPOCRV5_ONNX_ID = "ppocrv5-onnx"
OPENVINO_ID = "ppocrv5-openvino"
DOCLING_ID = "granite-docling-258m"
RECOMMENDED_ID = RAPIDOCR_V6_ID

_MIB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class ModelAsset:
    """One optional model file, pinned to an immutable URL and checksum."""

    name: str
    url: str
    sha256: str
    size: int


@dataclass(frozen=True, slots=True)
class ModelSpec:
    """One OCR choice and everything the person needs to choose it honestly."""

    id: str
    name: str
    short_name: str
    tagline: str
    description: str
    good_for: str
    cautions: str
    languages: str
    privacy: str
    licence: str
    licence_url: str
    source_url: str
    availability: str
    download_bytes: int = 0
    disk_bytes: int = 0
    recommended: bool = False
    experimental: bool = False
    assets: tuple[ModelAsset, ...] = ()
    setup: str = ""
    #: What the model is best at, in a few plain words, read before its name.
    plain_name: str = ""

    @property
    def download_size(self) -> str:
        return pretty_bytes(self.download_bytes)

    @property
    def disk_size(self) -> str:
        return pretty_bytes(self.disk_bytes)

    @property
    def is_downloadable(self) -> bool:
        return bool(self.assets)


def pretty_bytes(count: int) -> str:
    value = max(0, int(count))
    if not value:
        return "included"
    if value < 10 * 1024:
        return f"{value} bytes"
    if value < 10 * _MIB:
        return f"{value / 1024:.0f} KB"
    if value < 1024 * _MIB:
        return f"{value / _MIB:.1f} MB"
    return f"{value / (1024 * _MIB):.2f} GB"


_MONKT_REVISION = "7b02d0a30a07ba2b92ad1ff5a8941ae2c633de65"
_MONKT_BASE = f"https://huggingface.co/monkt/paddleocr-onnx/resolve/{_MONKT_REVISION}"

_RAPIDOCR_REVISION = "f2a4d3ed619c18c9b92506aa66f3c4135f14ceb7"
_RAPIDOCR_BASE = f"https://huggingface.co/pitapo/rapidocr/resolve/{_RAPIDOCR_REVISION}"

_MODELSCOPE_REVISION = "7d0781614ca1a83d5ad9603f713acb2e74855d72"
_MODELSCOPE_BASE = (
    f"https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/{_MODELSCOPE_REVISION}"
)

_OPENVINO_REVISION = "43b29ae79259658ab2af197ef7281bbe20005c4a"
_OPENVINO_BASE = (
    f"https://huggingface.co/mlboydaisuke/PP-OCRv5-OpenVINO/resolve/{_OPENVINO_REVISION}"
)

_LITERT_REVISION = "f4bcc36c81910abb1acf2401d07a570e6fa37a32"
_LITERT_BASE = f"https://huggingface.co/litert-community/PP-OCRv5-LiteRT/resolve/{_LITERT_REVISION}"

_ONNX_ASSETS = (
    ModelAsset(
        "det.onnx",
        f"{_MONKT_BASE}/detection/v5/det.onnx",
        "61824840edf6e74581898930b8091b1b2318f4b2705a2e8a40ad3de7ac480133",
        88_030_804,
    ),
    ModelAsset(
        "rec.onnx",
        f"{_MONKT_BASE}/languages/english/rec.onnx",
        "4e16deb22c4da6468bdca539b2cd3c8687825538b67109177c47d359ab994cd7",
        7_830_888,
    ),
    ModelAsset(
        "dict.txt",
        f"{_MONKT_BASE}/languages/english/dict.txt",
        "e025a66d31f327ba0c232e03f407ae8d105e1e709e7ccb3f408aa778c24e70d6",
        1_416,
    ),
)

_MOBILE_ASSETS = (
    ModelAsset(
        "det.onnx",
        f"{_RAPIDOCR_BASE}/onnx/PP-OCRv5/det/ch_PP-OCRv5_mobile_det.onnx",
        "4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae",
        4_819_576,
    ),
    ModelAsset(
        "rec.onnx",
        f"{_RAPIDOCR_BASE}/onnx/PP-OCRv5/rec/en_PP-OCRv5_rec_mobile_infer.onnx",
        "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8",
        7_872_351,
    ),
)


def _mobile_language_model(
    model_id: str, group: str, languages: str, url: str, sha256: str, size: int
) -> ModelSpec:
    assets = (_MOBILE_ASSETS[0], ModelAsset("rec.onnx", url, sha256, size))
    return ModelSpec(
        id=model_id,
        plain_name=f"Small model for {group} print",
        name=f"PP-OCRv5 Mobile {group}",
        short_name=f"PP-OCRv5 Mobile {group}",
        tagline="A lightweight language model also used by Dotted Page",
        description=(
            "The same lightweight PP-OCRv5 detector and language recognizer used by "
            "Dotted Page, run through QUILL Scan's RapidOCR integration. Scan uses its "
            "own preprocessing and layout, so results can differ from Dotted Page."
        ),
        good_for=f"Comparing recognition of {group} print with other reading models.",
        cautions=(
            "Choose the model for the page's script. Recognition quality varies; "
            "check the result against the page."
        ),
        languages=languages,
        privacy="The model is downloaded once on request; later recognition is fully offline.",
        licence="Apache-2.0 (PaddleOCR models)",
        licence_url="https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE",
        source_url=f"{_RAPIDOCR_BASE} (detector); {url} (recognizer)",
        availability="Optional verified download through Read > Reading models and settings.",
        assets=assets,
        download_bytes=sum(asset.size for asset in assets),
        disk_bytes=sum(asset.size for asset in assets),
    )


_MOBILE_LANGUAGE_MODELS = (
    _mobile_language_model(
        PPOCRV5_MOBILE_IDS[1],
        "Latin",
        "French, German, Spanish, Italian, Portuguese, Dutch, Catalan, Danish, Norwegian, "
        "Swedish, Finnish, Polish, Czech, Slovak, Slovenian, Croatian, Hungarian, Romanian, "
        "Turkish, Latin, Icelandic, Irish, Estonian, Latvian, Lithuanian, Malay, Indonesian, "
        "Vietnamese, Afrikaans and Swahili.",
        f"{_RAPIDOCR_BASE}/onnx/PP-OCRv5/rec/latin_PP-OCRv5_rec_mobile_infer.onnx",
        "b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a",
        7_904_513,
    ),
    _mobile_language_model(
        PPOCRV5_MOBILE_IDS[2],
        "Cyrillic",
        "Russian, Ukrainian, Belarusian, Bulgarian, Serbian, Macedonian, Kazakh and Mongolian.",
        f"{_MODELSCOPE_BASE}/onnx/PP-OCRv5/rec/cyrillic_PP-OCRv5_rec_mobile.onnx",
        "90f761b4bfcce0c8c561c0cb5c887b0971d3ec01c32164bdf7374a35b0982711",
        8_074_092,
    ),
    _mobile_language_model(
        PPOCRV5_MOBILE_IDS[3],
        "Greek",
        "Greek.",
        f"{_RAPIDOCR_BASE}/onnx/PP-OCRv5/rec/el_PP-OCRv5_rec_mobile_infer.onnx",
        "b4368bccd557123c702b7549fee6cd1e94b581337d1c9b65310f109131542b7f",
        7_832_350,
    ),
    _mobile_language_model(
        PPOCRV5_MOBILE_ARABIC_ID,
        "Arabic script",
        "Arabic, Persian and Urdu.",
        f"{_MODELSCOPE_BASE}/onnx/PP-OCRv5/rec/arabic_PP-OCRv5_rec_mobile.onnx",
        "c1192e632d0baa9146ae5b756a0e635e3dc63c1733737ebfd1629e87144e9295",
        8_023_828,
    ),
    _mobile_language_model(
        PPOCRV5_MOBILE_IDS[5],
        "Devanagari",
        "Hindi, Marathi, Nepali and Sanskrit.",
        f"{_MODELSCOPE_BASE}/onnx/PP-OCRv5/rec/devanagari_PP-OCRv5_rec_mobile.onnx",
        "d6f0a906580e3fa6b324a318718f1f31f268b6ea8ef985f91c2012a37f52c91e",
        7_940_361,
    ),
)

_ENHANCED_ASSETS = (
    ModelAsset(
        "det.onnx",
        f"{_MODELSCOPE_BASE}/onnx/PP-OCRv5/det/ch_PP-OCRv5_det_server.onnx",
        "0f8846b1d4bba223a2a2f9d9b44022fbc22cc019051a602b41a7fda9667e4cad",
        88_118_768,
    ),
    ModelAsset(
        "rec.onnx",
        f"{_MODELSCOPE_BASE}/onnx/PP-OCRv5/rec/ch_PP-OCRv5_rec_server.onnx",
        "e09385400eaaaef34ceff54aeb7c4f0f1fe014c27fa8b9905d4709b65746562a",
        84_577_022,
    ),
)

_OPENVINO_ASSETS = (
    ModelAsset(
        "det.xml",
        f"{_OPENVINO_BASE}/openvino/ppocr_det_fp16.xml",
        "1d57a87f4645798d3fdbc737eeeab0c5c6033ec6bed900e3acc82bd7b30e1963",
        2_976_282,
    ),
    ModelAsset(
        "det.bin",
        f"{_OPENVINO_BASE}/openvino/ppocr_det_fp16.bin",
        "7a4307b58a89aa82d02deebd1e464d2ef922ccd3c4466ad30c994b4c59c2fa70",
        15_956_512,
    ),
    ModelAsset(
        "rec.xml",
        f"{_OPENVINO_BASE}/openvino/ppocr_rec_fp16.xml",
        "7f7afb1aeda9757efeee195a238c6e67e8d7f719724fdbf718efd6ea62e6a711",
        2_865_171,
    ),
    ModelAsset(
        "rec.bin",
        f"{_OPENVINO_BASE}/openvino/ppocr_rec_fp16.bin",
        "f6c3f1c8f6364865705ebff7c65c4a56d51fd26e1af01d65fed9e9848bdfba73",
        32_025_508,
    ),
    ModelAsset(
        "ppocrv5_dict.txt",
        f"{_LITERT_BASE}/ppocrv5_dict.txt",
        "d1979e9f794c464c0d2e0b70a7fe14dd978e9dc644c0e71f14158cdf8342af1b",
        74_012,
    ),
)

CATALOGUE: tuple[ModelSpec, ...] = (
    ModelSpec(
        id=WINDOWS_ID,
        plain_name="Fast and built into Windows",
        name="Windows OCR",
        short_name="Windows OCR",
        tagline="The familiar zero-setup reader already in Windows",
        description=(
            "Windows.Media.Ocr uses the OCR languages built into Windows. It is the "
            "smallest, simplest path: nothing is downloaded, no Python model is started, "
            "and no page leaves this computer."
        ),
        good_for="Clean printed pages, envelopes and everyday documents on Windows 10 or 11.",
        cautions=(
            "Accuracy and language coverage depend on the Windows OCR languages installed "
            "on this computer. It does not return a structured table or Markdown layout."
        ),
        languages="The Windows OCR languages installed on this computer.",
        privacy="Entirely local. The image never leaves this computer.",
        licence="Microsoft Windows component",
        licence_url="https://support.microsoft.com/windows",
        source_url="https://learn.microsoft.com/windows/powertoys/text-extractor",
        availability="Built into supported Windows releases; requires a Windows OCR language.",
        disk_bytes=0,
    ),
    ModelSpec(
        id=TESSERACT_ID,
        plain_name="Best for many languages",
        name="Tesseract 5",
        short_name="Tesseract",
        tagline="The trusted local workhorse with exceptionally broad languages",
        description=(
            "Tesseract is a mature, offline OCR engine. QUILL Scan discovers normal Windows "
            "installations automatically and can read any installed traineddata language."
        ),
        good_for=(
            "Books, forms, handwriting-training material and uncommon languages with a "
            "traineddata pack."
        ),
        cautions=(
            "Runs as a separate executable. Quality varies with scan contrast and the chosen "
            "language; line confidence is not supplied by this integration."
        ),
        languages="Every language pack installed in the chosen Tesseract tessdata folder.",
        privacy="Entirely local; Tesseract runs as a child process on this computer.",
        licence="Apache-2.0",
        licence_url="https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE",
        source_url="https://github.com/tesseract-ocr/tesseract",
        availability="Found automatically, or installed after an explicit prompt.",
        setup="Tools > Get Tesseract guides the optional Windows installer.",
    ),
    ModelSpec(
        id=RAPIDOCR_V6_ID,
        plain_name="Fast and accurate, included with Scan",
        name="RapidOCR PP-OCRv6 Small",
        short_name="RapidOCR v6 Small",
        tagline="Fast, fully local CPU OCR — recommended",
        description=(
            "RapidOCR runs PaddleOCR's compact PP-OCRv6 detection and recognition models through "
            "ONNX Runtime. The verified model files and runtime are included with QUILL Scan, "
            "so this choice works offline immediately after installation."
        ),
        good_for="Fast, accurate line OCR on clean scans, letters, receipts and mixed text.",
        cautions=(
            "Optimized for print rather than handwriting. It returns line boxes and confidence, "
            "not a fully reconstructed document layout."
        ),
        languages=(
            "Chinese and Latin-script print, with the strongest bundled coverage for English."
        ),
        privacy="Entirely local. The runtime, model files and images remain on this computer.",
        licence="Apache-2.0 (RapidOCR and PaddleOCR models)",
        licence_url="https://github.com/RapidAI/RapidOCR/blob/main/LICENSE",
        source_url="https://github.com/RapidAI/RapidOCR",
        availability="Bundled with the QUILL Scan installer and portable package.",
        recommended=True,
        disk_bytes=32 * _MIB,
    ),
    ModelSpec(
        id=PPOCRV5_MOBILE_ID,
        plain_name="A small English model, for comparing",
        name="PP-OCRv5 Mobile English",
        short_name="PP-OCRv5 Mobile English",
        tagline="The lightweight models also used by Dotted Page",
        description=(
            "The same lightweight PP-OCRv5 detector and English recognizer used by "
            "Dotted Page, run locally through QUILL Scan's RapidOCR integration. "
            "Scan uses its own preprocessing and layout, so results may differ from Dotted Page."
        ),
        good_for="Comparing a small English print model with Scan's other reading models.",
        cautions=(
            "English only. The smaller model missed words on some small print in initial tests; "
            "compare its reading before relying on it."
        ),
        languages="English print.",
        privacy="The model is downloaded once on request; later recognition is fully offline.",
        licence="Apache-2.0 (PaddleOCR models)",
        licence_url="https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE",
        source_url=_RAPIDOCR_BASE,
        availability="Optional verified download through Read > Reading models and settings.",
        assets=_MOBILE_ASSETS,
        download_bytes=sum(asset.size for asset in _MOBILE_ASSETS),
        disk_bytes=sum(asset.size for asset in _MOBILE_ASSETS),
    ),
    *_MOBILE_LANGUAGE_MODELS,
    ModelSpec(
        id=PPOCRV5_ENHANCED_ID,
        plain_name="A larger English model, for comparing",
        name="PP-OCRv5 Enhanced English",
        short_name="PP-OCRv5 Enhanced",
        tagline="The larger PP-OCRv5 models also used by Dotted Page",
        description=(
            "The same server-size PP-OCRv5 detector and recognizer used by Dotted Page, "
            "run through QUILL Scan's RapidOCR integration. Scan uses its own preprocessing "
            "and layout, so results can differ."
        ),
        good_for="Comparing a larger PP-OCRv5 model on English print.",
        cautions=(
            "The download is much larger than the mobile models and may be slower or use "
            "more memory. Compare the result; a larger model is not always more accurate."
        ),
        languages="English print.",
        privacy="The model is downloaded once on request; later recognition is fully offline.",
        licence="Apache-2.0 (PaddleOCR models)",
        licence_url="https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE",
        source_url=_MODELSCOPE_BASE,
        availability="Optional verified download through Read > Reading models and settings.",
        assets=_ENHANCED_ASSETS,
        download_bytes=sum(asset.size for asset in _ENHANCED_ASSETS),
        disk_bytes=sum(asset.size for asset in _ENHANCED_ASSETS),
    ),
    ModelSpec(
        id=PPOCRV5_ONNX_ID,
        plain_name="A larger model, for comparing",
        name="PP-OCRv5 ONNX",
        short_name="PP-OCRv5 ONNX",
        tagline="A larger compatibility and comparison choice",
        description=(
            "The PP-OCRv5 detector and English recognizer suggested by Taylor, converted to "
            "ONNX. QUILL Scan downloads three immutable, SHA-256-verified files only after "
            "an explicit Download decision."
        ),
        good_for=(
            "Comparing PP-OCRv5 with v6 on difficult English print and narrow or degraded lines."
        ),
        cautions=(
            "About 96 MB, with slower recognition than PP-OCRv6 Small in QUILL's tests. "
            "This 1.0 pack uses the English recognizer and dictionary."
        ),
        languages=(
            "English in the optional 1.0 model pack; the upstream catalogue has more "
            "language groups."
        ),
        privacy="The model is downloaded once on request; later recognition is fully offline.",
        licence="Apache-2.0",
        licence_url="https://huggingface.co/monkt/paddleocr-onnx",
        source_url=f"{_MONKT_BASE}",
        availability="Optional verified download through Preferences > OCR Models.",
        assets=_ONNX_ASSETS,
        download_bytes=sum(asset.size for asset in _ONNX_ASSETS),
        disk_bytes=sum(asset.size for asset in _ONNX_ASSETS),
    ),
    ModelSpec(
        id=OPENVINO_ID,
        plain_name="An experimental speed-up for Intel computers",
        name="PP-OCRv5 OpenVINO",
        short_name="PP-OCRv5 OpenVINO",
        tagline="An experimental speed path for Intel computers",
        description=(
            "PP-OCRv5 Intermediate Representation models tuned for Intel's OpenVINO runtime. "
            "The fixed-shape models run on supported Intel CPU, GPU or NPU hardware and expose "
            "the same local result and confidence contract as the other engines."
        ),
        good_for=(
            "People deliberately testing an Intel speed path, especially an OpenVINO NPU build."
        ),
        cautions=(
            "Experimental. The fixed-shape preprocessing can lose narrow-detail accuracy on "
            "ordinary CPU scans; compare its result before choosing it. Driver and OpenVINO "
            "device support vary by computer."
        ),
        languages=(
            "The upstream PP-OCRv5 multilingual dictionary; recognition quality varies by script."
        ),
        privacy="After the optional model download, recognition is entirely local.",
        licence="Apache-2.0",
        licence_url="https://huggingface.co/mlboydaisuke/PP-OCRv5-OpenVINO",
        source_url=f"{_OPENVINO_BASE}",
        availability="Optional verified download; OpenVINO runtime is included in packaged builds.",
        experimental=True,
        assets=_OPENVINO_ASSETS,
        download_bytes=sum(asset.size for asset in _OPENVINO_ASSETS),
        disk_bytes=sum(asset.size for asset in _OPENVINO_ASSETS),
    ),
    ModelSpec(
        id=DOCLING_ID,
        plain_name="Best for tables and page structure",
        name="Granite Docling 258M",
        short_name="Granite Docling 258M",
        tagline="Structure-aware Markdown for pages with tables and formulas",
        description=(
            "IBM's Granite Docling 258M is a small vision-language document model reached "
            "through the separate Docling command-line tool. It is useful when a page's "
            "headings, tables, formulas and reading order matter more than the fastest line OCR."
        ),
        good_for=(
            "Structured papers, table-heavy reports, formulas and Markdown-oriented conversion."
        ),
        cautions=(
            "A 0.49 GB generative model plus the Docling/torch stack. It is slower, uses more "
            "RAM and can hallucinate, so QUILL never treats its output as verified text without "
            "the person reviewing it. It is an external optional engine rather than a bundled "
            "dependency."
        ),
        languages="English-centric document understanding.",
        privacy=(
            "QUILL invokes only a local Docling executable and forces Hugging Face/Transformers "
            "offline mode during recognition. Setup requires your confirmation."
        ),
        licence="Apache-2.0",
        licence_url="https://huggingface.co/ibm-granite/granite-docling-258M",
        source_url="https://huggingface.co/ibm-granite/granite-docling-258M",
        availability="Available when the local Docling CLI and cached model are installed.",
        disk_bytes=490 * _MIB,
        experimental=True,
        setup=(
            "On Windows x64 choose Install Granite Docling. Allow 12 GB of free space. "
            "QUILL recommends 8 GB of RAM. A dedicated GPU is optional. "
            "For manual setup install Docling in your own environment, then run "
            '"docling models download granite_docling" explicitly. Add the Docling '
            "executable folder to PATH, or set QUILL_DOCLING_PATH."
        ),
    ),
)

MODEL_BY_ID = {item.id: item for item in CATALOGUE}

_ALIASES = {
    "windows ocr": WINDOWS_ID,
    "windows": WINDOWS_ID,
    "tesseract": TESSERACT_ID,
    "rapidocr": RAPIDOCR_V6_ID,
    "rapidocr pp-ocrv6 small": RAPIDOCR_V6_ID,
    "rapidocr-v6-small": RAPIDOCR_V6_ID,
    "pp-ocrv5 mobile english": PPOCRV5_MOBILE_ID,
    "pp-ocrv5 mobile": PPOCRV5_MOBILE_ID,
    "pp-ocrv5 onnx": PPOCRV5_ONNX_ID,
    "ppocrv5 onnx": PPOCRV5_ONNX_ID,
    "pp-ocrv5 openvino": OPENVINO_ID,
    "ppocrv5 openvino": OPENVINO_ID,
    "granite docling 258m": DOCLING_ID,
}


def legacy_engine_id(value: str) -> str:
    """Return the stable id for a saved display name, or *value* when unknown."""
    stripped = str(value or "").strip()
    if stripped in MODEL_BY_ID:
        return stripped
    return _ALIASES.get(stripped.casefold(), stripped)


def model(model_id: str) -> ModelSpec | None:
    return MODEL_BY_ID.get(legacy_engine_id(model_id))


def plain_label(engine: str) -> str:
    """The plain words and the name, for lists: "Best for many languages (Tesseract)"."""
    selected = model(engine)
    if selected is None:
        return str(engine)
    return (
        f"{selected.plain_name} ({selected.short_name})"
        if selected.plain_name
        else selected.short_name
    )


def engine_label(engine: str) -> str:
    """Short spoken name for a saved engine id or legacy display name."""
    selected = model(engine)
    return selected.short_name if selected is not None else str(engine)


def ocr_status(engine: str, language: str) -> str:
    """The Scan status-bar cell naming the recognition engine."""
    chosen = legacy_engine_id(engine)
    if chosen == WINDOWS_ID:
        return "OCR: Windows"
    if chosen == TESSERACT_ID:
        return f"OCR: Tesseract, {language}"
    return f"OCR: {engine_label(chosen)}"
