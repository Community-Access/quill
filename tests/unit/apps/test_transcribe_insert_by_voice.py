"""QUILL Transcribe's insert by voice (IW-TXT-4), end to end without a desktop.

"QUILL insert abbreviation sig" and "QUILL insert clip 3" said while
dictating into another program: the shared dictation controller, QUILL
Transcribe's library port and its snapshot of the shared files, with the
typing recorded instead of sent. What is checked is what the person meets:
what is typed, what is said, that nothing is typed when nothing matched, the
switch, that the files are read on a worker and never written, and that the
keys typed carry the signature Quill Inkwell ignores.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from quill.apps import transcribe_dictation
from quill.apps.transcribe_commands import TranscribeCommandsMixin
from quill.apps.transcribe_insert_voice import OFF_SENTENCE, TranscribeInsertVoiceMixin
from quill.core.transcribe.settings import TranscribeSettings, load_settings
from quill.core.windows_dictation import (
    DictationController,
    DictationPreferences,
    RecognizedPhrase,
    words_from_text,
)
from quill.ui.windows_dictation_anywhere_library import NOT_READY
from quill.ui.windows_dictation_external import ExternalDocument

# -- the stand-ins ------------------------------------------------------------------- #


class _Tasks:
    """QuillTaskManager's submit, run when the test says (a worker, by hand)."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(
        self, name: str, func: Any, *, on_success: Any = None, on_failure: Any = None, **_k: Any
    ) -> None:
        self.jobs.append((name, func, on_success, on_failure))

    def run(self) -> None:
        while self.jobs:
            _name, func, done, failed = self.jobs.pop(0)
            try:
                result = func(cancellation_token=None, operation_id="op", progress_callback=None)
            except Exception as error:  # noqa: BLE001
                failed("op", error)
            else:
                done("op", result)


class _Feedback:
    def __init__(self, host: Host) -> None:
        self._host = host
        self.said: list[str] = []

    def has_cue(self, _moment: Any) -> bool:
        return False

    def cue(self, _moment: Any) -> None:
        pass

    def say(self, text: str) -> None:
        self.said.append(text)

    def read_back(self, text: str) -> None:
        self.said.append(text)

    def show(self, _text: str) -> None:
        pass

    def state_changed(self, _state: Any) -> None:
        pass

    def show_commands(self) -> None:
        pass

    def library(self) -> Any:
        return transcribe_dictation._Feedback(self._host).library()  # the real port


class Host(TranscribeInsertVoiceMixin, TranscribeCommandsMixin):
    def __init__(self, data_dir: Path, *, strict: bool = False) -> None:
        self._settings = TranscribeSettings()
        self._data_dir = data_dir
        self._safe_mode = False
        self._task_manager = _Tasks()
        self.announced: list[str] = []
        self.typed: list[str] = []
        document = ExternalDocument(
            problem=lambda: "",
            where=lambda: ("notepad", 1, "edit"),
            type_text=lambda text, *_hush: self.typed.append(text) or True,
            backspace=lambda count: self.typed.append(f"<{count} back>") or True,
        )
        self.feedback = _Feedback(self)
        self.controller = DictationController(
            recognizer=lambda _c, _p: _Recognizer(),
            document=document,
            feedback=self.feedback,
            preferences=lambda: DictationPreferences(
                phrase_feedback="speech", command_prefix_required=strict
            ),
        )
        self.controller.start()

    def _announce(self, text: str, *, force: bool = False, sound: str = "") -> None:
        self.announced.append(text)

    def _set_status(self, _text: str) -> None:
        pass

    def hear(self, *phrases: str) -> None:
        for phrase in phrases:
            self.controller.on_phrase(RecognizedPhrase(words_from_text(phrase)))

    def read_files(self) -> None:
        self._refresh_voice_library()
        self._task_manager.run()

    @property
    def said(self) -> list[str]:
        return self.feedback.said


class _Recognizer:
    def start(self, _microphone: str) -> None:
        pass

    def stop(self) -> None:
        pass


def _files(folder: Path) -> None:
    (folder / "abbreviations.json").write_text(
        json.dumps({
            "version": 1,
            "abbreviations": [
                {"id": "1", "abbreviation": ";sig", "expansion": "Best wishes, Sam"},
                {"id": "2", "abbreviation": "dear", "expansion": "Dear ${field:Name},"},
                {"id": "3", "abbreviation": "tab", "expansion": "a${key:Tab}b"},
            ],
        }),
        encoding="utf-8",
    )
    (folder / "copy_tray.json").write_text(
        json.dumps({
            "version": 1,
            "slots": [
                {"text": "1 Main Street", "label": "Address"},
                {"text": ""},
                {"text": "Kind regards"},
            ],
        }),
        encoding="utf-8",
    )


@pytest.fixture()
def host(tmp_path: Path) -> Host:
    _files(tmp_path)
    made = Host(tmp_path)
    made.read_files()
    return made


# -- saying it -------------------------------------------------------------------------- #


def test_an_abbreviation_said_is_typed_into_the_program_and_said_back(host: Host) -> None:
    host.hear("insert abbreviation sig")
    assert host.typed == ["Best wishes, Sam"]
    assert host.said[-1] == "Inserted sig"


def test_scratch_that_takes_all_of_it_back(host: Host) -> None:
    host.hear("insert abbreviation sig", "scratch that")
    assert host.typed == ["Best wishes, Sam", f"<{len('Best wishes, Sam')} back>"]


@pytest.mark.parametrize(
    ("said", "typed"),
    [("insert clip three", "Kind regards"), ("insert clip address", "1 Main Street")],
)
def test_a_clip_said_by_number_or_name_is_typed(host: Host, said: str, typed: str) -> None:
    host.hear(said)
    assert host.typed == [typed]
    assert host.said[-1].startswith("Inserted clip")


def test_paste_clip_still_pastes_and_says_the_slot(host: Host) -> None:
    host.hear("paste clip three")
    assert host.typed == ["Kind regards"] and host.said[-1] == "Pasted slot 3"


@pytest.mark.parametrize(
    ("said", "sentence"),
    [
        ("insert abbreviation zzz", "No abbreviation called zzz."),
        ("insert clip two", "Slot 2 is empty."),
        ("insert clip fax", "No clip called fax."),
    ],
)
def test_nothing_matched_is_said_and_the_words_are_not_typed(
    host: Host, said: str, sentence: str
) -> None:
    host.hear(said)
    assert host.typed == []
    assert host.said[-1] == sentence


def test_an_entry_that_presses_keys_stays_off(host: Host) -> None:
    host.hear("insert abbreviation tab")
    assert host.typed == []
    assert "presses keys" in host.said[-1]


def test_a_field_is_asked_by_voice_then_the_whole_entry_goes_in_once(host: Host) -> None:
    host.hear("insert abbreviation dear")
    assert host.typed == []
    assert host.said[-1] == "Abbreviation dear, 1 question. Say cancel to stop. Name?"
    host.hear("Ana")
    assert host.typed == ["Dear Ana,"]
    assert host.said[-1] == "Inserted dear"


def test_cancel_while_asking_types_nothing(host: Host) -> None:
    host.hear("insert abbreviation dear", "cancel")
    assert host.typed == []
    assert host.said[-1] == "Abbreviation cancelled. Nothing was typed."


def test_with_the_command_word_required_only_the_command_word_inserts(tmp_path: Path) -> None:
    """QUILL Transcribe's strict mode: a bare phrase is dictation."""
    _files(tmp_path)
    strict = Host(tmp_path, strict=True)
    strict.read_files()
    strict.hear("insert abbreviation sig")
    assert strict.typed == ["Insert abbreviation sig"]
    strict.hear("quill insert abbreviation sig")
    assert strict.typed[-1].strip() == "Best wishes, Sam"


# -- the switch ---------------------------------------------------------------------------- #


def test_switched_off_every_insert_says_so_and_types_nothing(host: Host) -> None:
    host.set_insert_by_voice(False)
    assert host.announced[-1] == "Insert by voice off."
    for phrase in ("insert abbreviation sig", "insert clip three", "insert snippet greet"):
        host.hear(phrase)
        assert host.said[-1] == OFF_SENTENCE
    assert host.typed == []
    assert load_settings(host._data_dir).insert_by_voice is False
    host.set_insert_by_voice(True)
    host._task_manager.run()
    host.hear("insert abbreviation sig")
    assert host.typed == ["Best wishes, Sam"]
    assert load_settings(host._data_dir).insert_by_voice is True


def test_the_switch_is_on_by_default_and_kept() -> None:
    assert TranscribeSettings().insert_by_voice is True


def test_the_options_menu_has_the_switch_with_its_alt_path() -> None:
    source = (Path(transcribe_dictation.__file__).parent / "transcribe_menus.py").read_text(
        encoding="utf-8"
    )
    assert '"Insert Abbreviations and Clips by &Voice (Alt+O, V)"' in source
    assert "host.set_insert_by_voice" in source


# -- reading the files ------------------------------------------------------------------ #


def test_before_the_first_read_it_says_to_try_again(tmp_path: Path) -> None:
    _files(tmp_path)
    fresh = Host(tmp_path)
    fresh.hear("insert abbreviation sig")
    assert fresh.typed == [] and fresh.said[-1] == NOT_READY
    fresh._task_manager.run()  # the read that command asked for
    fresh.hear("insert abbreviation sig")
    assert fresh.typed == ["Best wishes, Sam"]


def test_the_files_are_read_on_a_worker_one_read_at_a_time(tmp_path: Path) -> None:
    _files(tmp_path)
    fresh = Host(tmp_path)
    fresh._refresh_voice_library()
    fresh._refresh_voice_library()
    assert len(fresh._task_manager.jobs) == 1  # never two reads at once
    fresh._task_manager.run()
    assert fresh._voice_snapshot is not None


def test_a_change_in_inkwell_is_seen_by_the_next_command(host: Host) -> None:
    rows = json.loads((host._data_dir / "abbreviations.json").read_text(encoding="utf-8"))
    rows["abbreviations"].append({
        "id": "9",
        "abbreviation": "hrs",
        "expansion": "9 to 5, Monday to Friday",
    })
    (host._data_dir / "abbreviations.json").write_text(json.dumps(rows), encoding="utf-8")
    host.hear("insert abbreviation sig")  # this command asks for a fresh look
    host._task_manager.run()
    host.hear("insert abbreviation hrs")
    assert host.typed[-1].strip() == "9 to 5, Monday to Friday"


def test_a_phrase_looks_at_the_files_at_most_every_few_seconds(host: Host) -> None:
    host._voice_library_phrase()
    assert host._task_manager.jobs == []  # just read by the fixture
    host._voice_looked_at = 0.0
    host._voice_library_phrase()
    assert len(host._task_manager.jobs) == 1


def test_safe_mode_reads_nothing(tmp_path: Path) -> None:
    _files(tmp_path)
    safe = Host(tmp_path)
    safe._safe_mode = True
    safe._refresh_voice_library()
    assert safe._task_manager.jobs == []


def test_nothing_in_the_shared_folder_is_written(tmp_path: Path) -> None:
    _files(tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    made = Host(tmp_path)
    made.read_files()
    made.hear("insert abbreviation sig", "insert clip three", "insert abbreviation dear", "Ana")
    after = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    assert after == before  # no usage counts, no remembered answers, no repairs


def test_a_read_that_fails_keeps_the_last_snapshot(
    host: Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.windows_dictation import voice_library

    kept = host._voice_snapshot

    def broken(*_a: Any) -> Any:
        raise OSError("share went away")

    monkeypatch.setattr(voice_library, "fresh_voice_library", broken)
    host._refresh_voice_library()
    host._task_manager.run()
    assert host._voice_snapshot is kept and host._voice_reading is False


# -- the keys typed carry Inkwell's ignore signature --------------------------------------- #


@pytest.mark.skipif(sys.platform != "win32", reason="the keys are Windows input records")
def test_an_inserted_expansion_is_typed_with_the_signature_inkwell_ignores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The typing is dictation's own (send_text_checked), so every key carries
    INJECTION_SIGNATURE, which Inkwell's keyboard hook skips: the expansion is
    never expanded a second time, nor learned from."""
    from quill.platform.windows import text_injector

    sent: list[Any] = []

    def capture(inputs: list[Any]) -> Any:
        sent.extend(inputs)
        return text_injector.InjectionResult(len(inputs), len(inputs))

    monkeypatch.setattr(text_injector, "_send", capture)
    _files(tmp_path)
    made = Host(tmp_path)
    made.read_files()
    made.controller._document = ExternalDocument(
        problem=lambda: "", where=lambda: ("notepad", 1, "edit")
    )  # the real typing path
    made.hear("insert abbreviation sig")
    assert sent, "nothing was typed"
    assert {int(item.ki.dwExtraInfo or 0) for item in sent} == {text_injector.INJECTION_SIGNATURE}


def test_inkwells_hook_skips_keys_with_the_signature() -> None:
    """The other half: a key marked as ours is never fed to the expansion buffer."""
    from quill.platform.windows import expansion_hook

    source = Path(expansion_hook.__file__).read_text(encoding="utf-8")
    assert "ours=(event.dwExtraInfo or 0) == INJECTION_SIGNATURE" in source
    assert "if not self._enabled.is_set() or ours:" in source


# -- the editors reach named clips the same way --------------------------------------- #


def test_an_editors_library_finds_a_clip_by_its_name_too() -> None:
    """QUILL and QUILL Lite answer ``slot_text`` and ``slot_label`` (their Copy
    Tray), and the controller matches the name with the same rules."""
    from quill.ui.windows_dictation_library import DictationLibrary

    class _Tray:
        SLOT_COUNT = 12

        def slot(self, number: int) -> Any:
            from types import SimpleNamespace

            return SimpleNamespace(text=f"text {number}", label="Phone" if number == 7 else "")

    class _Editor:
        def _dictation_slot_text(self, number: int) -> str | None:
            return _Tray().slot(number).text if 1 <= number <= 12 else None

        def _dictation_slot_label(self, number: int) -> str:
            return _Tray().slot(number).label

    library = DictationLibrary(_Editor())
    typed: list[str] = []
    said: list[str] = []
    feedback = _Feedback.__new__(_Feedback)
    feedback.said = said
    feedback.library = lambda: library  # type: ignore[method-assign]
    controller = DictationController(
        recognizer=lambda _c, _p: _Recognizer(),
        document=ExternalDocument(
            problem=lambda: "",
            where=lambda: ("notepad", 1, "edit"),
            type_text=lambda text, *_h: typed.append(text) or True,
        ),
        feedback=feedback,
        preferences=lambda: DictationPreferences(phrase_feedback="speech"),
    )
    controller.start()
    controller.on_phrase(RecognizedPhrase(words_from_text("insert clip phone")))
    assert typed == ["text 7"] and said[-1] == "Inserted clip 7"
    controller.on_phrase(RecognizedPhrase(words_from_text("paste clip thirteen")))
    assert said[-1] == "Say a slot number, like paste clip three."
