"""Where Auphonic results go and how large an upload may be, by the real handlers.

The two decisions a person makes in File > Preferences (#2200): the upload size
ceiling (Quill Converter's own guard, 8 GB unless changed, always 1 to 64) and
the results folder (the Converter's own rule, beside the original, or a folder
they choose). Convert > Process with Auphonic, Auphonic Work Waiting,
Auphonic Production History and File > Preferences run on a stand-in host, with
the real queue inspection, the real lifecycle and the real client; only
``urlopen`` is replaced, by :mod:`tests.unit.core.auphonic_fake`. No network,
no account, no token and no real upload. The large files are sparse: they have
a size and no bytes, and nothing here reads one.
"""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.apps import (
    converter_auphonic,
    converter_auphonic_history,
    converter_auphonic_storage,
    converter_preferences,
)
from quill.core import converter_settings
from quill.core.audio import media_probe
from quill.core.audio.media_probe import MediaInfo, StreamInfo
from quill.core.converter_settings import ConverterSettings
from quill.core.publish import auphonic_history, auphonic_plan, auphonic_results
from quill.core.publish.auphonic_history import load_history
from quill.core.publish.auphonic_plan import MULTITRACK, load_pending
from quill.core.publish.auphonic_video import VIDEO_FORMAT
from quill.ui import app_preferences_dialog
from quill.ui import converter_auphonic_dialog as dialogs
from quill.ui import converter_auphonic_history_dialog as history_ui
from tests.unit.apps.test_converter_auphonic import _Host, _NowThread
from tests.unit.core.auphonic_fake import (  # noqa: F401, F811
    FakeAuphonic,
    Production,
    auphonic_fake,
)
from tests.wx_session import patch_call_after

GIB = 1024 * 1024 * 1024
REFUSED = "Nothing was uploaded or started, and no credit was used."


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText stores nothing without one
    return wx_session_app


def _file(folder: Path, name: str, data: bytes = b"12345678") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(data)
    return path


def _sparse(path: Path, size: int) -> Path:
    """A file *size* bytes long that holds nothing: never written, never read."""
    with path.open("wb") as handle:
        if os.name == "nt":
            import ctypes
            import msvcrt
            from ctypes import wintypes

            done = wintypes.DWORD()
            ctypes.windll.kernel32.DeviceIoControl(  # FSCTL_SET_SPARSE
                wintypes.HANDLE(msvcrt.get_osfhandle(handle.fileno())),
                0x900C4,
                None,
                0,
                None,
                0,
                ctypes.byref(done),
                None,
            )
        # One byte at the end: on a sparse file the rest is a hole, never written.
        handle.seek(size - 1)
        handle.write(b"\0")
    return path


class _Windows:
    """The choices window and the confirmation, scripted."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.change: Any = lambda choices: choices
        self.confirmed = True
        self.offered: list[dict[str, Any]] = []
        self.shown: list[str] = []
        monkeypatch.setattr(dialogs, "ask_choices", self._ask)
        monkeypatch.setattr(dialogs, "confirm", self._confirm)

    def _ask(self, _host: Any, files: list[Path], **kwargs: Any) -> Any:
        self.offered.append({"files": files, **kwargs})
        choices = self.change(kwargs["initial"])
        return None if choices is None else (choices, "tok", False, "account fake-user")

    def _confirm(self, _host: Any, text: str) -> bool:
        self.shown.append(text)
        return self.confirmed


@pytest.fixture()
def env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> Any:
    """A host with a queued video and a sound file in ``src``, and the fake behind it."""
    src = tmp_path / "src"
    film = _file(src, "film.mp4")
    talk = _file(src, "talk.wav")

    def probe(path: Path, **_k: Any) -> MediaInfo:
        kinds = ("video", "audio") if path.suffix == ".mp4" else ("audio",)
        return MediaInfo(
            path=path,
            duration_s=600.0,
            streams=tuple(StreamInfo(kind=kind, codec="x") for kind in kinds),
        )

    monkeypatch.setattr(media_probe, "probe", probe)
    data = tmp_path / "data" / "converter"
    monkeypatch.setattr(auphonic_plan, "pending_path", lambda _d=None: data / "pending.json")
    monkeypatch.setattr(auphonic_history, "history_path", lambda _d=None: data / "history.json")
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "tok")
    monkeypatch.setattr(converter_auphonic.threading, "Thread", _NowThread)
    monkeypatch.setattr(converter_auphonic_history.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    host = _Host(tmp_path, [film, talk])
    return {
        "host": host,
        "fake": auphonic_fake,
        "windows": _Windows(monkeypatch),
        "src": src,
        "film": film,
        "talk": talk,
        "custom": tmp_path / "chosen",
        "pending": data / "pending.json",
        "history": data / "history.json",
    }


def _sent(fake: FakeAuphonic) -> list[str]:
    """Every request that could change or send anything."""
    return [request.path for request in fake.requests if request.method != "GET"]


def _files(folder: Path) -> list[str]:
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def _choose(host: Any, mode: str, folder: Path | None = None) -> None:
    host._settings.auphonic_results = mode
    host._settings.auphonic_results_dir = str(folder) if folder is not None else ""


# -- the upload limit ---------------------------------------------------------------------


def test_the_default_is_still_eight_gigabytes_and_the_converters_own_folder(env) -> None:
    host = env["host"]
    settings = ConverterSettings()
    assert settings.auphonic_upload_limit_gb == 8.0
    assert (settings.auphonic_results, settings.auphonic_results_dir) == ("converter", "")
    assert converter_auphonic_storage.upload_limit(settings) == 8 * GIB
    assert converter_auphonic_storage.place_for(settings) == auphonic_results.ResultsPlace()
    host.process_with_auphonic()
    # Untouched settings: a folder named after each file, inside the output folder.
    assert _files(host.dest) == [
        os.path.join("film", "Fake1.mp3"),
        os.path.join("talk", "Fake2.mp3"),
    ]
    assert f"saved in a folder named after it, inside {host.dest}." in env["windows"].shown[0]
    assert _files(env["src"]) == ["film.mp4", "talk.wav"]


def test_a_changed_limit_refuses_a_file_just_over_it_and_takes_one_just_under(env) -> None:
    host, fake, windows = env["host"], env["fake"], env["windows"]
    host._settings.auphonic_upload_limit_gb = 1.0
    over = _sparse(env["src"] / "over.mp4", GIB + 1)
    under = _sparse(env["src"] / "under.mp4", GIB - 1)
    windows.confirmed = False  # nothing is uploaded: only what was offered is read
    host._entries = [(over, None), (under, None)]
    host.process_with_auphonic()
    (offered,) = windows.offered
    assert offered["files"] == [under] and offered["skipped"] == 1
    assert (
        "over.mp4: it is 1.0 GB, and Quill Converter sends at most 1.0 GB in one upload"
        in windows.shown[0]
    )
    assert fake.requests == []
    # The same two files under the default 8 GB are both taken.
    host._settings.auphonic_upload_limit_gb = 8.0
    host.process_with_auphonic()
    assert windows.offered[1]["files"] == [over, under] and windows.offered[1]["skipped"] == 0
    assert fake.requests == []


def test_the_limit_is_asked_again_just_before_a_production_is_created(env, monkeypatch) -> None:
    host, fake = env["host"], env["fake"]
    host._settings.auphonic_upload_limit_gb = 2.0
    grown = _sparse(env["src"] / "grown.mp4", 2 * GIB + 1)
    # The queue check passed it (it was smaller then); the run must still refuse it.
    monkeypatch.setattr(converter_auphonic, "inspect_files", lambda paths, **_k: (paths, [], {}))
    host._entries = [(grown, None)]
    host.process_with_auphonic()
    assert _sent(fake) == [] and fake.productions == {}
    assert "grown.mp4 was not uploaded: it is 2.0 GB" in host.said[-1]
    assert "at most 2.0 GB" in host.said[-1] and "Nothing was uploaded." in host.said[-1]


@pytest.mark.parametrize(
    ("stored", "kept"),
    [
        (500, 64.0),
        (64.4, 64.0),
        (0.2, 1.0),
        (-3, 8.0),  # not a size at all: the default, as for any other nonsense
        (16, 16.0),
        ("many", 8.0),
        (True, 8.0),
        (None, 8.0),
    ],
)
def test_a_stored_limit_is_validated_and_clamped(stored: Any, kept: float) -> None:
    settings = ConverterSettings.from_json({"auphonic_upload_limit_gb": stored})
    assert settings.auphonic_upload_limit_gb == kept
    assert converter_auphonic_storage.upload_limit(settings) == int(kept) * GIB


def test_an_unknown_results_choice_is_the_converters_own_rule() -> None:
    settings = ConverterSettings.from_json({"auphonic_results": "nowhere"})
    assert settings.auphonic_results == "converter"
    assert ConverterSettings.from_json({"auphonic_results": 7}).auphonic_results == "converter"
    # A folder you choose with no folder behaves as the Converter's rule, never as nowhere.
    place = converter_auphonic_storage.place_for(ConverterSettings(auphonic_results="custom"))
    assert place.rule == "converter"


def test_the_settings_round_trip_through_the_converters_file(tmp_path) -> None:
    settings = ConverterSettings(
        auphonic_beta=True,
        auphonic_upload_limit_gb=32.0,
        auphonic_results="custom",
        auphonic_results_dir=str(tmp_path / "chosen"),
    )
    assert converter_settings.save(settings, tmp_path)
    loaded = converter_settings.load(tmp_path)
    assert loaded.auphonic_upload_limit_gb == 32.0
    assert loaded.auphonic_results == "custom"
    assert loaded.auphonic_results_dir == str(tmp_path / "chosen")
    assert loaded.auphonic_beta is True  # the beta switch is not touched by these


# -- where results go ---------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["video", "audio"])
@pytest.mark.parametrize("mode", ["converter", "beside", "custom"])
def test_each_folder_choice_saves_sound_and_video_results_there(env, mode, kind) -> None:
    host, windows = env["host"], env["windows"]
    _choose(host, mode, env["custom"] if mode == "custom" else None)
    source = env["film"] if kind == "video" else env["talk"]
    if kind == "video":
        windows.change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    result = "Fake1.mp4" if kind == "video" else "Fake1.mp3"
    folder = {
        "converter": host.dest / source.stem,
        "beside": env["src"],
        "custom": env["custom"],
    }[mode]
    host._entries = [(source, None)]
    host.process_with_auphonic()
    saved = folder / result
    assert saved.read_bytes() == (b"fake-video-bytes" if kind == "video" else b"fake-audio-bytes")
    assert host.said[-1].startswith(f"{source.name}: 1 file saved in {folder}.")
    assert host._last_output == folder  # Ctrl+Shift+F opens where it went
    (entry,) = load_history(env["history"])
    assert entry.out_dir == str(folder) and entry.files == [str(saved)]
    assert source.read_bytes() == b"12345678"  # the original is untouched
    # The confirmation said so before anything was sent.
    words = {
        "converter": f"saved in a folder named after it, inside {host.dest}.",
        "beside": "Each file's results are saved beside it, in the folder it is in.",
        "custom": f"Every file's results are saved in {env['custom']}.",
    }[mode]
    assert words in windows.shown[0]
    if mode != "converter":
        assert not host.dest.exists()  # nothing was made in the output folder


def test_beside_the_original_never_replaces_the_original(env) -> None:
    host, windows = env["host"], env["windows"]
    _choose(host, "beside")
    # The result has the very name of the file it was made from.
    source = _file(env["src"], "Fake1.mp4", b"the original")
    windows.change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    host._entries = [(source, None)]
    host.process_with_auphonic()
    assert source.read_bytes() == b"the original"
    assert (env["src"] / "Fake1 (2).mp4").read_bytes() == b"fake-video-bytes"
    assert "no existing file is replaced" in windows.shown[0]


def test_a_chosen_folder_never_replaces_a_file_already_in_it(env) -> None:
    host = env["host"]
    _choose(host, "custom", env["custom"])
    _file(env["custom"], "Fake1.mp3", b"mine")
    host.process_with_auphonic()  # two files, both into the one folder
    assert (env["custom"] / "Fake1.mp3").read_bytes() == b"mine"
    assert _files(env["custom"]) == ["Fake1 (2).mp3", "Fake1.mp3", "Fake2.mp3"]
    assert host._last_output == env["custom"]


def test_beside_saves_each_file_of_a_batch_in_its_own_folder(env, tmp_path) -> None:
    host = env["host"]
    _choose(host, "beside")
    other = _file(tmp_path / "elsewhere", "song.wav")
    host._entries = [(env["talk"], None), (other, None)]
    host.process_with_auphonic()
    assert (env["src"] / "Fake1.mp3").exists() and (other.parent / "Fake2.mp3").exists()


def test_a_multitrack_mix_goes_where_the_person_chose(env, tmp_path) -> None:
    host, windows = env["host"], env["windows"]
    guest = _file(env["src"], "guest.wav")
    host._entries = [(env["talk"], None), (guest, None)]
    windows.change = lambda choices: replace(choices, mode=MULTITRACK, title="Panel")
    _choose(host, "beside")
    host.process_with_auphonic()
    assert (env["src"] / "Fake1.mp3").read_bytes() == b"fake-audio-bytes"
    assert f"The final mix is saved in {env['src']}." in windows.shown[0]
    _choose(host, "custom", env["custom"])
    host.process_with_auphonic()
    assert (env["custom"] / "Fake2.mp3").exists()
    assert f"The final mix is saved in {env['custom']}." in windows.shown[1]


def test_a_file_from_a_web_address_is_not_saved_in_the_temp_folder(env, monkeypatch) -> None:
    host, windows = env["host"], env["windows"]
    _choose(host, "beside")
    monkeypatch.setattr(auphonic_results.tempfile, "gettempdir", lambda: str(env["src"]))
    host._entries = [(env["talk"], None)]
    host.process_with_auphonic()
    assert (host.dest / "talk" / "Fake1.mp3").exists()  # the Converter's rule instead
    assert _files(env["src"]) == ["film.mp4", "talk.wav"]
    assert f"saved in a folder named after it, inside {host.dest}." in windows.shown[0]


# -- the folder is checked before anything is uploaded -----------------------------------


def test_an_unwritable_chosen_folder_refuses_before_anything_is_uploaded(env, tmp_path) -> None:
    host, fake = env["host"], env["fake"]
    blocked = tmp_path / "not-a-folder"
    blocked.write_bytes(b"a file where the folder should be")
    _choose(host, "custom", blocked)
    host.process_with_auphonic()
    assert _sent(fake) == [] and fake.productions == {}
    assert host.said[-1].startswith("Auphonic: 0 of 2 saved, 2 not sent.")
    assert host._last_report.count(REFUSED) == 2 and str(blocked) in host._last_report
    assert load_pending(env["pending"]) == [] and load_history(env["history"]) == []
    assert not host.dest.exists()  # the output folder was neither used nor made


def test_it_is_the_chosen_folder_that_is_checked_not_the_output_folder(env, tmp_path) -> None:
    host, fake = env["host"], env["fake"]
    # The Converter's own output folder is unusable; the person chose another one.
    host.dest = tmp_path / "bad-output"
    host.dest.write_bytes(b"a file where the output folder should be")
    _choose(host, "custom", env["custom"])
    host._entries = [(env["talk"], None)]
    host.process_with_auphonic()
    assert (env["custom"] / "Fake1.mp3").exists() and fake.productions["Fake1"].started
    # And under the Converter's own rule that same output folder refuses the run.
    _choose(host, "converter")
    host.process_with_auphonic()
    assert REFUSED in host.said[-1] and len(fake.productions) == 1


def test_beside_checks_each_originals_folder_and_refuses_only_the_bad_one(
    env, tmp_path, monkeypatch
) -> None:
    from quill.core.publish import auphonic_safety

    host, fake = env["host"], env["fake"]
    _choose(host, "beside")
    locked = _file(tmp_path / "locked", "song.wav")
    asked: list[Path] = []

    def folder_problem(folder: Path) -> str:
        asked.append(folder)
        assert fake.requests == []  # every folder is asked before the first request
        return "The finished-files folder cannot be written to." if folder == locked.parent else ""

    monkeypatch.setattr(auphonic_safety, "folder_problem", folder_problem)
    host._entries = [(locked, None), (env["talk"], None), (env["film"], None)]
    host.process_with_auphonic()
    assert asked == [locked.parent, env["src"]]  # one check a folder
    assert [p.filenames for p in fake.productions.values()] == [["talk.wav"], ["film.mp4"]]
    assert "Not sent: song.wav" in host._last_report and REFUSED in host._last_report
    assert _files(locked.parent) == ["song.wav"]


# -- fetched later: Work Waiting and Production History -----------------------------------


def _stop_while_processing(host: Any) -> Any:
    note = host._note_progress

    def stop(text: str, current: int, total: int) -> None:
        note(text, current, total)
        if text.startswith("Auphonic is processing") and host._cancel is not None:
            host._cancel.cancel()

    host._note_progress = stop
    return note


@pytest.mark.parametrize("mode", ["beside", "custom"])
def test_resume_saves_in_the_folder_that_was_chosen(env, monkeypatch, mode) -> None:
    host, fake, windows = env["host"], env["fake"], env["windows"]
    folder = env["custom"] if mode == "custom" else env["src"]
    _choose(host, mode, env["custom"] if mode == "custom" else None)
    windows.change = lambda choices: replace(choices, output_format=VIDEO_FORMAT)
    host._entries = [(env["film"], None)]
    fake.processing_polls = 1
    note = _stop_while_processing(host)
    host.process_with_auphonic()
    (record,) = load_pending(env["pending"])
    assert record.out_dir == str(folder)
    host._note_progress = note
    # Changing the setting afterwards does not move work already promised a folder.
    _choose(host, "converter")
    monkeypatch.setattr(dialogs, "ask_resume", lambda _h, records, dismiss: records)
    host.show_auphonic_work()
    assert (folder / "Fake1.mp4").read_bytes() == b"fake-video-bytes"
    assert host.said[-1].startswith(f"film: 1 file saved in {folder}.")
    assert load_pending(env["pending"]) == [] and not host.dest.exists()
    assert len(fake.posts("/upload.json")) == 1  # fetched, never uploaded again


def test_download_again_from_history_saves_in_the_chosen_folder(env, monkeypatch) -> None:
    host = env["host"]
    _choose(host, "custom", env["custom"])
    host._entries = [(env["talk"], None)]
    host.process_with_auphonic()
    monkeypatch.setattr(history_ui, "ask_history", lambda _h, entries, **_k: entries[0])
    host.show_auphonic_history()
    assert host.began[-1] == "Downloading talk again from Auphonic"
    assert _files(env["custom"]) == ["Fake1 (2).mp3", "Fake1.mp3"]
    assert host._last_output == env["custom"]


def test_a_production_found_only_in_the_account_is_fetched_into_the_chosen_folder(
    env, monkeypatch
) -> None:
    host, fake = env["host"], env["fake"]
    _choose(host, "custom", env["custom"])
    fake.account_productions = [("A1", "Made Elsewhere", 3)]
    fake.productions["A1"] = Production("A1", {})

    def ask(_host: Any, _entries: Any, *, refresh: Any, **_k: Any) -> Any:
        found: list[Any] = []
        refresh(lambda entries, _words, *_more: found.extend(entries or []))
        return found[-1]  # the one the account just added

    monkeypatch.setattr(history_ui, "ask_history", ask)
    host.show_auphonic_history()
    assert (env["custom"] / "A1.mp3").read_bytes() == b"fake-audio-bytes"
    assert _sent(fake) == []  # read and downloaded; nothing created, uploaded or started
    # Beside the original cannot apply (there is no original here): the Converter's rule.
    _choose(host, "beside")
    fake.account_productions = [("A2", "Another", 3)]
    fake.productions["A2"] = Production("A2", {})
    host.show_auphonic_history()
    assert (host.dest / "Another" / "A2.mp3").exists()


# -- File > Preferences -------------------------------------------------------------------


class _Preferences:
    """The Preferences window, scripted: what it was built with, and what OK returns."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.built: dict[str, Any] = {}
        self.answer: Any = lambda checks, choices, texts: (checks, choices, texts)
        self.options: list[tuple[int, list[str], int]] = []
        outer = self

        class _Dialog:
            def __init__(self, _parent: Any, **kwargs: Any) -> None:
                outer.built = kwargs

            def set_choice_options(self, index: int, options: list[str], selected: int) -> None:
                outer.options.append((index, options, selected))

            def show(self) -> Any:
                built = outer.built
                return outer.answer(
                    [box.value for box in built["checkboxes"]],
                    [row.selected_index for row in built["choices"]],
                    [row.value for row in built["texts"]],
                )

        monkeypatch.setattr(app_preferences_dialog, "PreferencesDialog", _Dialog)


def test_preferences_offers_both_settings_with_their_help(env, monkeypatch) -> None:
    host = env["host"]
    prefs = _Preferences(monkeypatch)
    converter_preferences.open_preferences(host)
    (choice,), (text,) = prefs.built["choices"], prefs.built["texts"]
    assert choice.name == "Auphonic &results are saved:"
    assert choice.options == [
        "In a folder named after each file, inside the output folder",
        "Beside each original file",
        "In a folder you choose (none chosen yet)",
    ]
    assert choice.selected_index == 0 and choice.key == "converter.auphonic_results"
    assert "name (2).mp4" in choice.help_text and "before anything is uploaded" in choice.help_text
    assert text.name == "Auphonic &upload limit, in gigabytes (1 to 64):" and text.value == "8"
    assert "Quill Converter's own guard" in text.help_text
    assert "not a limit set by Auphonic" in text.help_text
    button = prefs.built["actions"][-1]
    assert button.name == "&Choose the Auphonic Results Folder..."
    assert button.help_text and button.key == "converter.auphonic_results_dir"
    # One labelled box holds the switch and what it switches on; no access key twice.
    box = prefs.built["checkboxes"][-1]
    assert {box.group, choice.group, text.group, button.group} == {"Auphonic"}
    labels = [row.name for kind in ("checkboxes", "choices", "texts", "actions")
              for row in prefs.built[kind]]  # fmt: skip
    keys = [label[label.index("&") + 1].lower() for label in labels if "&" in label]
    assert len(keys) == len(set(keys)), keys
    # OK with nothing changed says nothing and saves nothing.
    assert host.said == [] and host.remembered == 0


def test_every_new_row_is_in_find_a_setting(env, monkeypatch) -> None:
    prefs = _Preferences(monkeypatch)
    converter_preferences.open_preferences(env["host"])
    declared = prefs.built["declared"]
    assert len({entry.key for entry in declared}) == len(declared)  # none declared twice
    found = {entry.key: entry for entry in declared}
    assert "converter.auphonic_beta" in found  # the Converter's own index is still there
    for key in (
        converter_auphonic_storage.KEY_RESULTS,
        converter_auphonic_storage.KEY_LIMIT,
        converter_auphonic_storage.KEY_FOLDER,
    ):
        assert found[key].area == "" and found[key].description  # drawn in Preferences itself
    assert found["converter.auphonic_upload_limit_gb"].label in (
        converter_auphonic_storage.LIMIT_LABEL.replace("&", "").rstrip(":")
    )


@pytest.mark.parametrize(
    ("typed", "kept", "said"),
    [
        ("16", 16.0, "Auphonic upload limit: 16 GB."),
        ("16 GB", 16.0, "Auphonic upload limit: 16 GB."),
        ("500", 64.0, "Auphonic upload limit: 64 GB, the most Quill Converter allows."),
        ("0", 1.0, "Auphonic upload limit: 1 GB, the least Quill Converter allows."),
        (
            "lots",
            8.0,
            "The Auphonic upload limit is still 8 GB: type a whole number of gigabytes "
            "from 1 to 64.",
        ),
        ("8", 8.0, None),
    ],
)
def test_the_limit_typed_in_preferences_is_clamped_and_said(
    env, monkeypatch, typed, kept, said
) -> None:
    host = env["host"]
    prefs = _Preferences(monkeypatch)
    prefs.answer = lambda checks, choices, _texts: (checks, choices, [typed])
    converter_preferences.open_preferences(host)
    assert host._settings.auphonic_upload_limit_gb == kept
    assert host.said == ([said] if said else [])
    assert host.remembered == (1 if kept != 8.0 else 0)
    assert host._settings.auphonic_beta is True  # the switch was not touched


def test_choosing_beside_in_preferences_is_kept_and_said(env, monkeypatch) -> None:
    host = env["host"]
    prefs = _Preferences(monkeypatch)
    prefs.answer = lambda checks, _choices, texts: (checks, [1], texts)
    converter_preferences.open_preferences(host)
    assert host._settings.auphonic_results == "beside" and host.remembered == 1
    assert host.said == ["Auphonic results are now saved beside each original file."]


def test_a_folder_you_choose_asks_for_the_folder_and_keeps_the_old_choice_on_cancel(
    env, monkeypatch
) -> None:
    host = env["host"]
    prefs = _Preferences(monkeypatch)
    prefs.answer = lambda checks, _choices, texts: (checks, [2], texts)
    asked: list[tuple[str, str]] = []
    answers = [""]

    def pick(_host: Any, title: str, start: str = "") -> str:
        asked.append((title, start))
        return answers[0]

    monkeypatch.setattr(converter_auphonic_storage, "pick_folder", pick)
    converter_preferences.open_preferences(host)  # the picker is cancelled
    assert asked == [("Choose the Auphonic results folder", "")]
    assert host._settings.auphonic_results == "converter"
    assert host.said == ["Auphonic results are saved where they were before: no folder was chosen."]
    answers[0] = str(env["custom"])
    converter_preferences.open_preferences(host)
    assert host._settings.auphonic_results == "custom"
    assert host._settings.auphonic_results_dir == str(env["custom"])
    assert host.said[-1] == f"Auphonic results are now saved in {env['custom']}."
    assert env["custom"].is_dir() and _files(env["custom"]) == []  # proved writable, left empty


def test_the_folder_button_keeps_a_writable_folder_and_refuses_one_that_is_not(
    env, monkeypatch, tmp_path
) -> None:
    host = env["host"]
    prefs = _Preferences(monkeypatch)
    blocked = tmp_path / "not-a-folder"
    blocked.write_bytes(b"x")
    answers = [str(blocked)]
    monkeypatch.setattr(converter_auphonic_storage, "pick_folder", lambda _h, _t, _s="": answers[0])

    def press_then_cancel(_checks: Any, _choices: Any, _texts: Any) -> None:
        prefs.built["actions"][-1].on_click()
        return None  # Cancel

    prefs.answer = press_then_cancel
    converter_preferences.open_preferences(host)
    assert host._settings.auphonic_results_dir == "" and prefs.options == []
    assert host.said == [
        f"The finished-files folder {blocked} cannot be created. "
        "The Auphonic results folder was not changed."
    ]
    answers[0] = str(env["custom"])
    converter_preferences.open_preferences(host)
    # Kept at once (the button does not wait for OK), and the chooser shows it selected.
    assert host._settings.auphonic_results_dir == str(env["custom"])
    assert prefs.options == [
        (
            0,
            [
                "In a folder named after each file, inside the output folder",
                "Beside each original file",
                f"In a folder you choose: {env['custom']}",
            ],
            2,
        )
    ]
    assert host.said[-1] == f"Auphonic results folder: {env['custom']}."
    assert host._settings.auphonic_results == "converter"  # Cancel: the choice itself stands


def test_the_real_preferences_window_builds_the_rows_labelled_and_helped(
    wx_app, env, monkeypatch
) -> None:
    host = env["host"]
    _choose(host, "beside")
    host._settings.auphonic_results_dir = str(env["custom"])
    seen: dict[str, Any] = {}
    real = app_preferences_dialog.PreferencesDialog

    class _Opened(real):  # type: ignore[misc, valid-type]
        def show(self) -> Any:
            try:
                controls = self.controls_by_key
                choice = controls[converter_auphonic_storage.KEY_RESULTS]
                limit = controls[converter_auphonic_storage.KEY_LIMIT]
                button = controls[converter_auphonic_storage.KEY_FOLDER]
                seen["choice"] = (choice.GetStrings(), choice.GetSelection())
                seen["help"] = [c.GetHelpText() for c in (choice, limit, button)]
                seen["limit"] = limit.GetValue()
                # The label is the control just before each field, so it is what is read.
                seen["labels"] = [c.GetPrevSibling().GetLabel() for c in (choice, limit)] + [
                    button.GetLabel()
                ]
                seen["box"] = {c.GetParent().GetLabel() for c in (choice, limit, button)}
                seen["switch"] = controls["converter.auphonic_beta"].GetParent().GetLabel()
                limit.SetValue("12")
                choice.SetSelection(2)
                self._capture_result()
                return self._result
            finally:
                self.dialog.Destroy()

    monkeypatch.setattr(app_preferences_dialog, "PreferencesDialog", _Opened)
    converter_preferences.open_preferences(host)
    assert seen["choice"] == (
        [
            "In a folder named after each file, inside the output folder",
            "Beside each original file",
            f"In a folder you choose: {env['custom']}",
        ],
        1,
    )
    assert seen["limit"] == "8" and all(seen["help"])
    assert seen["labels"] == [
        "Auphonic &results are saved:",
        "Auphonic &upload limit, in gigabytes (1 to 64):",
        "&Choose the Auphonic Results Folder...",
    ]
    assert seen["box"] == {"Auphonic"} and seen["switch"] == "Auphonic"
    assert host._settings.auphonic_upload_limit_gb == 12.0
    assert host._settings.auphonic_results == "custom"
    assert host.said == [
        f"Auphonic upload limit: 12 GB. Auphonic results are now saved in {env['custom']}."
    ]


# -- Safe Mode and the beta switch are unchanged ------------------------------------------


def test_safe_mode_and_the_beta_switch_decline_whatever_is_chosen(env) -> None:
    host, fake = env["host"], env["fake"]
    _choose(host, "custom", env["custom"])
    host._settings.auphonic_upload_limit_gb = 64.0
    host._safe_mode = True
    host.process_with_auphonic()
    host.show_auphonic_work()
    host.show_auphonic_history()
    assert host.boxes == ["Processing with Auphonic is unavailable in Safe Mode."] * 3
    host._safe_mode = False
    host._settings.auphonic_beta = False
    host.process_with_auphonic()
    assert fake.requests == [] and env["windows"].offered == [] and not env["custom"].exists()
