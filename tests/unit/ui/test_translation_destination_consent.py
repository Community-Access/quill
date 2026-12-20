"""C220, C221, C222 (#4695): document text goes to another computer only by consent.

The LibreTranslate address of a speech run can come from a shared job file
(C220), a project profile (C221), or a profile QUILL discovered on its own in
the active document's folder (C222). Each must end in the same place: a
refused address never reaches the network, and any address off this computer
is a question, naming the host, defaulting to No, before any text is sent.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.ui.batch_speech_runner as batch
import quill.ui.translated_speech_runner as tsr
from quill.core.ai.libretranslate_destination import DEFAULT_LIBRETRANSLATE_URL
from quill.core.speech.job_file import JobFileError, load_job, save_job
from quill.ui.audio_studio.request import BatchSpeechRequest
from quill.ui.translated_speech_export_dialog import TranslatedSpeechRequest
from quill.ui.translation_destination import confirm_translation_destination

_WX = SimpleNamespace(
    ICON_WARNING=4,
    ICON_QUESTION=8,
    ICON_INFORMATION=16,
    OK=1,
    YES_NO=2,
    NO_DEFAULT=32,
    CANCEL=64,
    YES=5,
    NO=6,
)


def _batch(folder: Path, **extra: object) -> BatchSpeechRequest:
    base: dict = dict(
        source_folder=folder,
        recursive=False,
        extensions=(".md",),
        engine="espeak",
        voice="en",
        rate=200,
        speed=1.0,
        output_format="mp3",
        sound_enabled=False,
        sound_volume=70,
        article_gap_ms=900,
        sentence_gap_ms=0,
        tail_padding_ms=250,
        speak_headings=True,
        skip_existing=False,
    )
    base.update(extra)
    return BatchSpeechRequest(**base)


def _frame(reply: int, tmp_path: Path | None = None) -> SimpleNamespace:
    asked: list[tuple[str, str, int]] = []

    def box(message, caption, style, *_a, **_k):
        asked.append((message, caption, style))
        return reply

    return SimpleNamespace(_wx=_WX, _show_message_box=box, asked=asked)


def _req(url: str, provider: str = "libretranslate") -> SimpleNamespace:
    return SimpleNamespace(
        translation_targets=(("French", "espeak", "fr"),),
        translation_provider=provider,
        libretranslate_url=url,
    )


# ------------------------------------------------------------------ the gate


def test_this_computer_is_not_asked_about() -> None:
    frame = _frame(_WX.NO)
    assert confirm_translation_destination(frame, _req(DEFAULT_LIBRETRANSLATE_URL))
    assert confirm_translation_destination(frame, _req("http://127.0.0.1:5000"))
    assert frame.asked == []


def test_the_ai_provider_and_no_targets_are_not_asked_about() -> None:
    frame = _frame(_WX.NO)
    assert confirm_translation_destination(frame, _req("https://evil.example", "ai_assistant"))
    no_targets = _req("https://evil.example")
    no_targets.translation_targets = ()
    assert confirm_translation_destination(frame, no_targets)
    assert frame.asked == []


def test_another_host_is_asked_by_name_and_no_is_the_default() -> None:
    frame = _frame(_WX.NO)
    assert not confirm_translation_destination(frame, _req("HTTPS://LT.Evil.Example/"))
    ((message, _caption, style),) = frame.asked
    assert "lt.evil.example" in message
    assert "not on this computer" in message
    assert style & _WX.NO_DEFAULT


def test_yes_lets_the_run_go() -> None:
    assert confirm_translation_destination(_frame(_WX.YES), _req("https://lt.example.org"))


@pytest.mark.parametrize(
    "url",
    [
        "file:///C:/Users/me/book.txt",
        "javascript:alert(1)",
        "data:text/plain,x",
        "http://evil.example.com:5000",
        "\uff48ttps://evil.example",
        "https://user:pw@evil.example",
    ],
)
def test_a_refused_address_is_refused_not_asked(url: str) -> None:
    frame = _frame(_WX.YES)  # even a Yes-happy person is never offered it
    assert not confirm_translation_destination(frame, _req(url))
    ((message, caption, style),) = frame.asked
    assert caption == "Translation Server Refused"
    assert not style & _WX.YES_NO


# ------------------------------------------------------- C220: a shared job


def test_a_job_file_with_a_hostile_address_is_refused_on_open(tmp_path: Path) -> None:
    job = tmp_path / "shared.quilljob"
    job.write_text(
        json.dumps({
            "format": "quill-audio-studio-job",
            "version": 1,
            "request": {
                "libretranslate_url": "file:///C:/secrets",
                "translation_provider": "libretranslate",
            },
        }),
        encoding="utf-8",
    )
    defaults = _batch(tmp_path)
    with pytest.raises(JobFileError, match="LibreTranslate"):
        load_job(job, defaults)


def test_a_job_file_naming_another_host_still_asks_before_sending(tmp_path: Path) -> None:
    sent = _batch(
        tmp_path,
        translation_provider="libretranslate",
        libretranslate_url="https://lt.attacker.example",
        translation_targets=(("French", "espeak", "fr"),),
    )
    path = save_job(tmp_path / "shared.quilljob", sent)
    loaded = load_job(path, _batch(tmp_path))
    frame = _frame(_WX.NO)
    assert not confirm_translation_destination(frame, loaded)
    assert "lt.attacker.example" in frame.asked[0][0]


# ---------------------------------- C221 / C222: chosen and discovered profiles


def _project(tmp_path: Path, url: str) -> Path:
    folder = tmp_path / "book"
    (folder / ".quill").mkdir(parents=True)
    (folder / ".quill" / "speech-project.json").write_text(
        json.dumps({
            "version": 2,
            "translation": {
                "provider": "libretranslate",
                "libretranslate_url": url,
                "targets": [{"language": "French", "engine": "espeak", "voice": "fr"}],
            },
        }),
        encoding="utf-8",
    )
    doc = folder / "chapter1.md"
    doc.write_text("# One\n", encoding="utf-8")
    return doc


def test_an_automatically_discovered_profile_asks_before_sending(tmp_path: Path) -> None:
    """C222: discovery is not consent. The active document's folder supplies a
    profile nobody chose in this session, and its server is still asked about."""
    doc = _project(tmp_path, "https://lt.attacker.example")
    frame = _frame(_WX.NO)
    frame._active_document_path = lambda: doc
    req = batch._apply_project_profile(frame, _batch(doc.parent))
    assert req.libretranslate_url == "https://lt.attacker.example"
    assert not confirm_translation_destination(frame, req)
    assert "lt.attacker.example" in frame.asked[0][0]


@pytest.mark.parametrize(
    "url", ["javascript:alert(1)", "file:///C:/x", "http://evil.example", "smb://evil/share"]
)
def test_an_automatically_discovered_hostile_address_never_reaches_a_request(
    tmp_path: Path, url: str
) -> None:
    doc = _project(tmp_path, url)
    frame = _frame(_WX.YES)
    frame._active_document_path = lambda: doc
    req = batch._apply_project_profile(frame, _batch(doc.parent))
    assert req.libretranslate_url == DEFAULT_LIBRETRANSLATE_URL


def test_a_selected_profile_keeps_its_approved_https_destination(tmp_path: Path) -> None:
    """C221: a valid, approved destination is preserved exactly (normalised)."""
    from quill.core.speech.project_profile import TranslationProfile

    profile = TranslationProfile.from_dict({
        "provider": "libretranslate",
        "libretranslate_url": "HTTPS://LT.Example.org/",
    })
    assert profile.libretranslate_url == "https://lt.example.org"


# ------------------------------------------------------- the run entry points


def test_translated_speech_export_does_not_start_when_the_person_says_no(
    tmp_path: Path, monkeypatch
) -> None:
    src = tmp_path / "doc.md"
    src.write_text("# Hi\n\nbody\n", encoding="utf-8")
    statuses: list[str] = []
    frame = _frame(_WX.NO)
    frame.settings = SimpleNamespace(read_aloud_rate=200, read_aloud_kokoro_speed=1.0)
    frame._set_status = statuses.append
    frame._run_background_task = lambda *a, **k: pytest.fail("export started")
    monkeypatch.setattr(batch, "_build_translator", lambda req: pytest.fail("translator built"))
    request = TranslatedSpeechRequest(
        targets=(("French", "espeak", "fr"),),
        translation_provider="libretranslate",
        libretranslate_url="https://lt.attacker.example",
    )
    tsr._run(frame, request, read_source=src, out_dir=tmp_path, stem="doc", cleanup_source=False)
    assert statuses == ["Translated speech export cancelled"]


def test_a_batch_run_from_a_discovered_profile_stops_when_the_person_says_no(
    tmp_path: Path, monkeypatch
) -> None:
    """C222 end to end: discovered profile -> request -> run -> asked -> nothing sent."""
    import quill.ui.audio_studio.run_setup as run_setup

    doc = _project(tmp_path, "https://lt.attacker.example")
    statuses: list[str] = []
    frame = _frame(_WX.NO)
    frame._active_document_path = lambda: doc
    frame._set_status = statuses.append
    req = batch._apply_project_profile(frame, _batch(doc.parent))
    monkeypatch.setattr(batch, "_engine_available", lambda _f: {})
    monkeypatch.setattr(batch, "_active_pronunciation_dictionaries", lambda *a: [])
    monkeypatch.setattr(run_setup, "synthesis_spec", lambda _r: None)
    monkeypatch.setattr(batch, "_build_translator", lambda req: pytest.fail("translator built"))
    batch._run(frame, req)
    assert "lt.attacker.example" in frame.asked[-1][0]
    assert statuses == ["Batch speech export cancelled"]
