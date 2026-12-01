"""Family #3828: blocking work leaves the UI thread in Studio, the media library and
the Windows Media engine, and a stale or late answer cannot land on a dead window.

Each test hands the code under test a recorder in place of the worker, so the
assertion is the shape that matters: nothing slow ran in the handler, the slow
call runs only when the worker runs it, and a newer request retires an older one.
"""

from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.audio.sections import Section, SectionCollection
from quill.ui.audio import winrt_engine
from quill.ui.audio_studio import (
    pages_book_lookup,
    pages_shared,
    publish_dialog,
    publish_support,
    sections_dialog,
    studio_ai_pictures,
    translated_speech_export,
)
from quill.ui.media import library_dialog


class _Jobs:
    """Stands in for ``run_off_thread``: records the work instead of running it."""

    def __init__(self) -> None:
        self.jobs: list[tuple[Any, Any, dict[str, Any]]] = []

    def __call__(self, work: Any, done: Any, **kwargs: Any) -> None:
        self.jobs.append((work, done, kwargs))


@pytest.fixture
def jobs(monkeypatch: pytest.MonkeyPatch) -> _Jobs:
    recorder = _Jobs()
    monkeypatch.setattr("quill.ui.off_thread.run_off_thread", recorder)
    monkeypatch.setattr(winrt_engine, "run_off_thread", recorder)  # bound at import there
    return recorder


class _Text:
    def __init__(self, value: str = "") -> None:
        self.value = value

    def GetValue(self) -> str:  # noqa: N802 - wx API casing
        return self.value

    def SetValue(self, value: str) -> None:  # noqa: N802
        self.value = value


# -- audio_studio/pages_shared.py: book lookup and cover download -------------------


def _book_page() -> SimpleNamespace:
    page = SimpleNamespace(
        title=_Text("Dune"),
        author=_Text("Frank Herbert"),
        cover=_Text(""),
        _lookup_consented=True,
        _lookup_token=0,
        _cover_token=0,
    )
    page._lookup_alive = lambda: True
    page._on_lookup_failed = lambda _e: None
    page._on_lookup_results = lambda _t, _r: None
    return page


def test_book_lookup_searches_on_the_worker_not_in_the_handler(
    jobs: _Jobs, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str, str]] = []
    monkeypatch.setattr("quill.core.metadata_lookup.search", lambda t, a: seen.append((t, a)) or [])
    page = _book_page()
    pages_shared.BookPage._on_lookup(page)
    assert seen == []  # the handler returned without touching the network
    assert len(jobs.jobs) == 1
    jobs.jobs[0][0]()
    assert seen == [("Dune", "Frank Herbert")]


def test_a_second_book_lookup_retires_the_first(jobs: _Jobs) -> None:
    page = _book_page()
    pages_shared.BookPage._on_lookup(page)
    pages_shared.BookPage._on_lookup(page)
    first, second = (job[2]["current"] for job in jobs.jobs)
    assert first() is False and second() is True


def test_cover_download_runs_on_the_worker_and_fills_the_field_on_return(
    jobs: _Jobs, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fetched: list[int] = []
    target = tmp_path / "cover.jpg"
    monkeypatch.setattr(
        "quill.core.metadata_lookup.fetch_cover", lambda cid, _t: fetched.append(cid) or target
    )
    monkeypatch.setattr(pages_book_lookup, "show_message_box", lambda *a, **k: wx.YES)
    page = _book_page()
    page._cover_target = lambda: target
    pages_shared.BookPage._offer_cover(page, 77)
    assert fetched == []
    work, done, _kw = jobs.jobs[0]
    done(work())
    assert fetched == [77] and page.cover.value == str(target)


# -- audio_studio/sections_dialog.py: Copy Sections save ----------------------------


class _Picker:
    def __init__(self, path: Path) -> None:
        self._path = path

    def __call__(self, *_a: Any, **_k: Any) -> _Picker:
        return self

    def __enter__(self) -> _Picker:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None

    def ShowModal(self) -> int:  # noqa: N802
        return wx.ID_OK

    def GetPath(self) -> str:  # noqa: N802
        return str(self._path)


class _Button:
    def __init__(self) -> None:
        self.enabled = True

    def Enable(self, on: bool = True) -> None:  # noqa: N802
        self.enabled = on


def _sections_dialog(tmp_path: Path, spoken: list[str]) -> Any:
    dialog = object.__new__(sections_dialog.CopySectionsDialog)
    dialog._wx = SimpleNamespace(
        FileDialog=_Picker(tmp_path / "out.mp3"),
        FD_OPEN=1,
        FD_SAVE=2,
        FD_OVERWRITE_PROMPT=4,
        ID_OK=wx.ID_OK,
    )
    dialog._collection = SectionCollection(sections=[Section(tmp_path / "talk.mp3", 0, 5000)])
    dialog._source = tmp_path / "talk.mp3"
    dialog._dialog = SimpleNamespace(IsBeingDeleted=lambda: False)
    dialog._work_dir = tmp_path
    dialog._announce = spoken.append
    dialog._saving = False
    dialog._save_btn = _Button()
    dialog._append_btn = _Button()
    dialog._refresh_body = lambda: None
    return dialog


def test_saving_sections_encodes_on_a_worker_and_locks_the_save_buttons(
    jobs: _Jobs, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    written: list[int] = []
    out = tmp_path / "out.mp3"

    def fake_save(collection: SectionCollection, *_a: Any, **_k: Any) -> Path:
        written.append(len(collection.sections))
        return out

    monkeypatch.setattr(sections_dialog, "save_sections", fake_save)
    reported: list[str] = []
    monkeypatch.setattr(
        "quill.ui.outcome_report.report_outcome", lambda _h, _a, said, **_k: reported.append(said)
    )
    spoken: list[str] = []
    dialog = _sections_dialog(tmp_path, spoken)
    dialog.save(append=False)
    assert written == []  # the encoder did not run inside the button handler
    assert dialog._save_btn.enabled is False and dialog._append_btn.enabled is False
    dialog.save(append=False)  # a second press while one is running
    assert len(jobs.jobs) == 1 and spoken[-1] == "A save is already running."
    dialog._collection.sections.append(
        Section(tmp_path / "talk.mp3", 6000, 9000)
    )  # edited while saving
    work, done, _kw = jobs.jobs[0]
    done(work())
    assert written == [1]  # the snapshot taken at the press, not the edited list
    assert reported and reported[0].startswith("1 section saved as")
    assert dialog._saving is False


def test_a_failed_section_save_is_announced_and_unlocks(jobs: _Jobs, tmp_path: Path) -> None:
    spoken: list[str] = []
    dialog = _sections_dialog(tmp_path, spoken)
    dialog.save(append=False)
    jobs.jobs[0][2]["failed"](OSError("disk full"))
    assert spoken[-1] == "The sections could not be saved. disk full"
    assert dialog._saving is False


# -- audio_studio/studio_ai_pictures.py: Describe Again -----------------------------


def test_describe_again_loads_saved_results_on_the_pool_not_in_the_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded: list[Path] = []
    monkeypatch.setattr(
        "quill.core.ai.picture_batch.load_results", lambda folder: loaded.append(folder) or ["r"]
    )
    submitted: list[dict[str, Any]] = []
    shown: list[Any] = []
    host = SimpleNamespace(
        _studio_run_busy=lambda: False,
        _choose_vision_connection=lambda: SimpleNamespace(name="x"),
        _studio_last_folder=tmp_path,
        _announce=lambda _m: None,
        _demo_lifetime=lambda: None,
        _studio_describe_again_dialog=lambda route, earlier: shown.append(earlier),
        _task_manager=SimpleNamespace(
            submit=lambda name, work, **kw: submitted.append({"work": work, **kw})
        ),
    )
    studio_ai_pictures.StudioPicturesMixin.cmd_studio_describe_again(host)
    assert loaded == [] and shown == []  # the command returned before any file was read
    job = submitted[0]
    result = job["work"]()
    assert len(loaded) == 1
    job["on_success"](None, result)
    assert shown == [["r"]]


# -- audio_studio/try_sample.py -------------------------------------------------------


def test_stop_interrupts_the_word_count_between_documents(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.ui.audio_studio import try_sample as ts

    files = [tmp_path / f"{n}.txt" for n in "abc"]
    monkeypatch.setattr(ts, "first_document", lambda _req: (files, files[0]))
    monkeypatch.setattr(ts, "sample_fingerprint", lambda *_a: "fp")
    stop = threading.Event()
    counted: list[Path] = []

    def count(path: Path) -> int:
        counted.append(path)
        stop.set()  # Stop pressed while the first document is being read
        return 10

    monkeypatch.setattr("quill.core.speech.batch_export.count_document_words", count)
    with pytest.raises(ts.SampleStopped):
        ts.make_sample(SimpleNamespace(), SimpleNamespace(), tmp_path, stop)
    assert counted == files[:1]


# -- media/library_dialog.py ------------------------------------------------------------


def test_book_library_search_runs_off_the_ui_thread_and_only_the_newest_lands(
    wx_session_app: Any, jobs: _Jobs
) -> None:
    from quill.core.media.librivox import LibriVoxBook

    calls: list[str] = []
    dialog = library_dialog.LibraryDialog(
        None, search_fn=lambda q: calls.append(q) or [LibriVoxBook.__new__(LibriVoxBook)]
    )
    try:
        dialog._query.SetValue("emma")
        dialog._on_search(None)
        dialog._query.SetValue("dracula")
        dialog._on_search(None)
        assert calls == []  # Enter returned without a network request
        first, second = jobs.jobs
        assert first[2]["current"]() is False and second[2]["current"]() is True
        assert first[2]["alive"]() is True
        second[0]()
        assert calls == ["dracula"]
        dialog._reset_results()  # clearing the field retires a search still in flight
        assert second[2]["current"]() is False
    finally:
        dialog.Destroy()


def test_book_library_failure_reaches_the_status_line(wx_session_app: Any, jobs: _Jobs) -> None:
    dialog = library_dialog.LibraryDialog(None, search_fn=lambda _q: [])
    try:
        dialog._query.SetValue("emma")
        dialog._on_search(None)
        jobs.jobs[0][2]["failed"](OSError("offline"))
        assert dialog._status.GetLabel() == "Search failed: offline"
    finally:
        dialog.Destroy()


# -- audio/winrt_engine.py ---------------------------------------------------------------


def _engine() -> Any:
    engine = object.__new__(winrt_engine.WinRtMediaEngine)
    engine._device_request = 0
    engine._terminated = False
    engine._device = ""
    engine._player = SimpleNamespace(audio_device=None)
    return engine


_GUID = "ca86f65f-6b12-449a-ae6d-e99036afdb13"


def test_switching_the_audio_device_enumerates_on_the_worker(
    jobs: _Jobs, monkeypatch: pytest.MonkeyPatch
) -> None:
    device = SimpleNamespace(
        id=f"\\\\?\\SWD#MMDEVAPI#{{0.0.0.00000000}}.{{{_GUID}}}#{{x}}", name="Headset"
    )
    asked: list[int] = []
    monkeypatch.setattr(winrt_engine, "_enumerate", lambda: asked.append(1) or [device])
    engine = _engine()
    engine.set_audio_device(f"wasapi/{{{_GUID}}}")
    assert asked == [] and engine._device == ""  # the UI thread did not wait on Windows
    work, done, _kw = jobs.jobs[0]
    done(work())
    assert asked == [1]
    assert engine._player.audio_device is device and engine._device == f"wasapi/{{{_GUID}}}"


def test_a_late_device_answer_is_dropped_after_a_newer_request_or_terminate(
    jobs: _Jobs,
) -> None:
    engine = _engine()
    engine.set_audio_device(f"wasapi/{{{_GUID}}}")
    engine.set_audio_device("")  # newer: back to the default device
    kw = jobs.jobs[0][2]
    assert kw["current"]() is False
    engine.set_audio_device(f"wasapi/{{{_GUID}}}")
    newest = jobs.jobs[-1][2]
    assert newest["current"]() and newest["alive"]()
    engine._terminated = True
    assert newest["alive"]() is False


# -- audio_studio/publish_dialog.py ------------------------------------------------------


def _publish(tmp_path: Path, queued: list[Any]) -> publish_dialog.PublishDialog:
    from quill.core.speech.book_file import BookFile
    from quill.core.speech.ffmpeg import AudioMetadata

    path = tmp_path / "book.m4b"
    path.write_bytes(b"x")
    book = BookFile(path=path, tags=AudioMetadata(), chapters=[], total_ms=0)
    dialog = publish_dialog.PublishDialog(None, book, data_dir=tmp_path, announce=lambda _m: None)
    dialog._run_background = lambda title, work, done: queued.append((title, work, done))
    dialog._media_url.SetValue("https://example.test/book.m4b")
    return dialog


def test_write_feed_probes_on_the_pool_not_in_the_button_handler(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    probed: list[Path] = []
    monkeypatch.setattr(
        "quill.core.speech.ffmpeg.probe_duration_ms", lambda p: probed.append(p) or 4000
    )
    queued: list[Any] = []
    dialog = _publish(tmp_path, queued)
    try:
        dialog._on_write_feed()
        assert probed == [] and len(queued) == 1
        _title, work, _done = queued[0]
        written = work(lambda *_a: None)
        assert probed == [dialog._book.path]
        assert Path(str(written)).name == "book.rss"
    finally:
        dialog.Destroy()


def test_write_feed_asks_before_replacing_an_existing_feed(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    queued: list[Any] = []
    dialog = _publish(tmp_path, queued)
    try:
        (tmp_path / "book.rss").write_text("keep me", encoding="utf-8")
        asked: list[str] = []
        monkeypatch.setattr(
            publish_support,
            "show_message_box",
            lambda message, *a, **k: asked.append(message) or wx.NO,
        )
        dialog._on_write_feed()
        assert asked and "already exists" in asked[0]
        assert queued == []
        assert (tmp_path / "book.rss").read_text(encoding="utf-8") == "keep me"
    finally:
        dialog.Destroy()


# -- audio_studio/translated_speech_export.py --------------------------------------------


def test_translated_export_parses_the_document_on_the_pool_before_the_cost_prompt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    parsed: list[Path] = []
    monkeypatch.setattr(
        "quill.core.speech.text_polish.extract_text", lambda p: parsed.append(p) or "abcd"
    )
    monkeypatch.setattr("quill.core.speech.voice_blacklist.load_blacklist", lambda: "blacklist")
    monkeypatch.setattr(
        "quill.ui.batch_speech_runner._build_translator", lambda _req: lambda _c: None
    )
    costs: list[int] = []
    monkeypatch.setattr(
        "quill.ui.batch_speech_runner.confirm_cloud_cost",
        lambda _f, **kw: costs.append(kw["char_count"]) or False,
    )
    tasks: list[tuple[str, Any, Any]] = []
    frame = SimpleNamespace(
        settings=SimpleNamespace(read_aloud_rate=0, read_aloud_kokoro_speed=1.0),
        _run_background_task=lambda label, work, done, **_k: tasks.append((label, work, done)),
        _set_status=lambda _m: None,
    )
    request = translated_speech_export.TranslatedSpeechRequest(targets=(("fr", "kokoro", "v"),))
    source = tmp_path / "doc.docx"
    translated_speech_export._run(frame, request, read_source=source, out_dir=tmp_path, stem="doc")
    assert parsed == [] and costs == []  # nothing parsed, nothing asked, in the handler
    label, work, done = tasks[0]
    done(work(lambda *_a: None))
    assert parsed == [source] and costs == [4]
