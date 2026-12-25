"""Optional, downloadable components — a single status model (wx-free).

QUILL ships a small base installer and fetches several large or redistributable
components on demand (PRD 10.2.x): the offline speech engine, neural voices,
classic voices, optional tools, and non-English spell-check dictionaries. Each had
its own scattered download entry point; this module gives a *single* status model
so a "Download Optional Components" dialog (Help menu) can show, in one place, what
is present versus what is available — the touch point the footprint plan asked for
(§10.2.5).

Pure logic, no ``wx``: it only *reports* status by asking each component's existing
detector. The download actions themselves stay in the UI (they need progress and
consent), keyed by :attr:`OptionalComponent.component_id`.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from quill.core.stt_word_match import covers_enough_words as _fuzzy_match

_LOG = logging.getLogger(__name__)

# Categories (also the dialog's grouping labels).
SPEECH_ENGINE = "Speech engine"
VOICES = "Voices"
DICTIONARY = "Spell-check dictionary"
TOOL = "Tool"


@dataclass(frozen=True, slots=True)
class OptionalComponent:
    """One optional component and whether it is installed right now."""

    component_id: str  # stable key the UI maps to a download action
    name: str
    description: str
    category: str
    installed: bool
    size_hint: str  # human "~8 MB" etc.; "" when unknown
    # A note shown when a component is present for a reason other than a download
    # (e.g. an upgrader's bundled copy, or a system-provided tool).
    note: str = ""
    # Display priority: lower sorts higher in the dialog (importance order).
    # Left at the default for dictionaries, which are grouped and sorted by name.
    priority: int = 500
    # None means "same as installed" for every ordinary single-download
    # component. The Dictation row is the one exception: the engine binary
    # alone isn't usable without a downloaded model, so it passes its own
    # two-tier readiness here. Read via effective_ready, never this field
    # directly, so every other call site keeps its current behavior for free.
    ready: bool | None = None

    @property
    def status_label(self) -> str:
        if self.component_id == "dectalk" and not self.installed:
            return "Install separately"
        return "Installed" if self.installed else "Available to download"

    @property
    def effective_ready(self) -> bool:
        """Whether Download/Test should treat this component as fully usable.

        Distinct from ``installed`` (which drives status_label/Manage/Remove):
        for most components the two agree, but the Dictation row is installed
        as soon as an engine binary is present even with no model downloaded
        yet -- not actually usable, so Download/Test must not treat it as done.
        """
        return self.installed if self.ready is None else self.ready


def _offline_edition() -> bool:
    """True when this running build is the self-contained Offline Edition.

    Lazy import so the core status model stays wx-free and import-cycle-free;
    a missing marker (source/dev checkout, or a slim install built before the
    marker existed) means a normal install where extras fetch on demand.
    """
    try:
        from quill.build_info import is_offline_edition

        return bool(is_offline_edition())
    except Exception:  # noqa: BLE001 - never let build-info lookup break the list
        return False


def status_label_for(component: OptionalComponent) -> str:
    """The Status-column text for *component*, offline-edition aware.

    In a normal install this is just ``component.status_label``. In the Offline
    Edition every component is bundled, so a present one reads "Bundled" rather
    than "Installed", and a missing one (a stager failed at build time, or a
    component with no offline bundler) reads "Not included" rather than
    "Available to download" -- the Download action is suppressed either way
    (no internet to fetch it).
    """
    if component.component_id == "dectalk" or not _offline_edition():
        return component.status_label
    return "Bundled (offline edition)" if component.installed else "Not included (needs internet)"


def download_allowed(component: OptionalComponent) -> bool:
    """Whether the Download action should be offered for *component*.

    Always False in the Offline Edition (extras are already bundled or not
    included, and the target machine is expected to have no internet). In a
    normal install, True unless the component is already effectively ready
    (Download resumes/refreshes; Test stays off until truly usable)."""
    if component.component_id == "dectalk" or _offline_edition():
        return False
    return not component.effective_ready


# Read Aloud engine id a voice component provides, so removing it can reset the
# active engine to the always-present SAPI 5 floor (the UI does the reset +
# menu refresh; see the design's "remove closes the loop" decision).
_ENGINE_BY_COMPONENT: dict[str, str] = {
    "kokoro": "kokoro",
    "piper": "piper",
    "espeak": "espeak",
    "dectalk": "dectalk",
}


def read_aloud_engine_for_component(component_id: str) -> str | None:
    """The ``settings.read_aloud_engine`` value this component provides, or None."""
    return _ENGINE_BY_COMPONENT.get(component_id)


def available_live_voices(engine: str) -> list:
    """Voices for *engine* that can be heard live right now (wx-free).

    The hub's Test picker offers only these, so every entry actually
    synthesizes -- undownloaded Piper/Kokoro catalog voices are filtered out,
    while the built-in eSpeak/DECtalk/SAPI voices are always available once the
    engine itself is present. A broken lister degrades to an empty list rather
    than blocking Test.
    """
    from quill.core import read_aloud as ra

    safe = (engine or "").strip().lower()
    try:
        if safe == "piper":
            return [v for v in ra.list_piper_catalog_voices() if v.installed]
        if safe == "kokoro":
            return [v for v in ra.list_kokoro_voices() if v.installed]
        if safe == "espeak":
            return list(ra.list_espeak_voices())
        if safe == "dectalk":
            return list(ra.list_dectalk_voices())
        if safe == "sapi5":
            return list(ra.list_voices())
    except Exception:  # noqa: BLE001 - a broken lister must never block Test
        return []
    return []


def voice_pick_label(voice: object) -> str:
    """Label for a voice in the Test picker: name plus accent/style note."""
    accent = str(getattr(voice, "accent", "") or "")
    description = str(getattr(voice, "description", "") or "")
    name = str(getattr(voice, "name", "") or "")
    extra = ", ".join(part for part in (accent, description) if part)
    return f"{name} ({extra})" if extra else name


# Offline STT engines whose downloadable *models* live in Manage Speech Models.
_STT_ENGINES = frozenset({"whispercpp"})


def manage_target(component_id: str) -> str | None:
    """Where the hub should route "Manage…" for this component, or None.

    Models and voices are multi-item spaces with their own tested dialogs; the
    hub links to them rather than absorbing them (meet-people-where-they-are).
    Returns "models" for offline STT engines (Manage Speech Models), "voices"
    for Read Aloud voice engines (Manage Voices), else None (no Manage action).
    """
    if component_id in _STT_ENGINES:
        return "models"
    if read_aloud_engine_for_component(component_id) is not None:
        return "voices"
    return None


def _app_data_root() -> Path:
    from quill.core.paths import app_data_dir

    return app_data_dir()


def _candidate_removable_path(component_id: str) -> Path | None:
    """The on-disk copy Remove would delete for *component_id*, before safety
    checks. None when QUILL has no managed location for it.

    For a spell dictionary this is the ``<lang>.dic`` file; :func:`remove_component`
    deletes its ``.aff`` sibling alongside it.
    """
    try:
        if component_id == "kokoro":
            return _app_data_root() / "kokoro-models"
        if component_id == "whispercpp":
            return _app_data_root() / "speech-engine"
        if component_id == "dectalk":
            return _app_data_root() / "speech" / "dectalk"
        if component_id == "piper":
            from quill.core.speech.piper_install import managed_piper_dir

            return managed_piper_dir()
        if component_id == "espeak":
            from quill.core.speech.espeak_install import managed_espeak_dir

            return managed_espeak_dir()
        if component_id == "node":
            from quill.core.node_install import managed_node_dir

            return managed_node_dir()
        if component_id == "ffmpeg":
            from quill.core.speech.ffmpeg_install import managed_ffmpeg_dir

            return managed_ffmpeg_dir()
        if component_id == "braille":
            from quill.core.braille_pack import managed_braille_dir

            return managed_braille_dir()
        if component_id == "pandoc":
            from quill.core.pandoc_install import managed_pandoc_dir

            return managed_pandoc_dir()
        if component_id == "vosk":
            from quill.core.speech.engine_install import vosk_pack_dir

            return vosk_pack_dir()
        if component_id == "audio_extras":
            # mpv is the pack's primary managed directory; remove_component
            # special-cases the pack to also delete the managed ffmpeg copy.
            # mutagen (the mp3 piece) is a pip-installed package with no
            # separate removal path, matching its pre-merge behavior.
            from quill.core.speech.engine_install import engine_packs_dir

            return engine_packs_dir() / "mpv"
        if component_id == "mathcat":
            from quill.core.math.mathcat_engine import pack_dir

            return pack_dir()
        if component_id == "pdf_ocr":
            from quill.core.pdf_ocr_install import pdf_ocr_pack_dir

            return pdf_ocr_pack_dir()
        if component_id.startswith("spell-"):
            from quill.core.spell_languages import managed_hunspell_dir

            return managed_hunspell_dir() / f"{component_id[len('spell-') :]}.dic"
        if component_id == "git":
            # git and gh share one vendor directory (quill.core.git_binaries); the
            # "cmd" subfolder is git's own top-level entry within it, distinct from
            # gh's flat executable -- so Remove for one never touches the other's
            # files (remove_component special-cases the full git cleanup below).
            from quill.core.git_binaries import vendor_dir

            return vendor_dir() / "cmd"
        if component_id == "gh":
            from quill.core.git_binaries import vendor_dir

            exe = "gh.exe" if sys.platform == "win32" else "gh"
            return vendor_dir() / exe
    except Exception:  # noqa: BLE001 - a missing helper just means "not removable"
        return None
    return None


def removable_path(component_id: str) -> Path | None:
    """Return the QUILL-downloaded copy Remove may delete, or None.

    Returns a path only when it exists **and** lives under the active data dir
    (``app_data_dir()``, which is the portable data folder in portable mode). A
    system tool on PATH, an upgrader's ``{app}`` copy, or a component with no
    managed-dir helper returns None, so no Remove is offered for those.
    """
    path = _candidate_removable_path(component_id)
    if path is None:
        return None
    try:
        root = _app_data_root().resolve()
        resolved = path.resolve()
    except Exception:  # noqa: BLE001
        return None
    if not path.exists():
        return None
    # Safety: only ever delete inside the active (portable-aware) data dir.
    if resolved != root and root not in resolved.parents:
        return None
    return path


def remove_component(component_id: str) -> bool:
    """Delete QUILL's downloaded copy of *component_id* and clear caches.

    Returns True when something was removed, False when there was nothing QUILL
    can safely remove (see :func:`removable_path`). Never raises.
    """
    import shutil

    path = removable_path(component_id)
    if path is None:
        return False
    # A spell dictionary is a .dic/.aff pair in a shared dir: remove both, not
    # the whole hunspell folder (which holds other languages).
    if component_id.startswith("spell-"):
        removed_any = False
        for sibling in (path, path.with_suffix(".aff")):
            try:
                if sibling.is_file():
                    sibling.unlink()
                    removed_any = True
            except OSError:
                continue
        return removed_any
    # git and gh share one vendor directory (quill.core.git_binaries.vendor_dir);
    # removing "git" must only delete MinGit's own top-level entries, never gh's
    # flat executable that happens to live alongside them.
    if component_id == "git":
        from quill.core.git_binaries import vendor_dir

        root = vendor_dir()
        removed_any = False
        for name in ("cmd", "etc", "mingw64", "usr", "LICENSE.txt"):
            sub = root / name
            try:
                if sub.is_dir():
                    shutil.rmtree(sub)
                    removed_any = True
                elif sub.is_file():
                    sub.unlink()
                    removed_any = True
            except OSError:
                continue
        return removed_any
    # The audio pack spans two managed directories (mpv + the downloaded
    # ffmpeg); remove both, and clear the ffmpeg resolver cache so a removed
    # binary is not reported as still installed.
    if component_id == "audio_extras":
        removed_any = False
        try:
            if path.is_dir():
                shutil.rmtree(path)
                removed_any = True
        except OSError:
            pass
        try:
            from quill.core.speech.ffmpeg_install import managed_ffmpeg_dir

            ffmpeg_dir = managed_ffmpeg_dir()
            if ffmpeg_dir.is_dir():
                shutil.rmtree(ffmpeg_dir)
                removed_any = True
            from quill.core.speech.ffmpeg import find_ffmpeg, find_ffprobe

            find_ffmpeg.cache_clear()
            find_ffprobe.cache_clear()
        except OSError:
            pass
        return removed_any
    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError:
        return False
    if component_id == "kokoro":
        try:
            from quill.core.read_aloud import clear_kokoro_cache

            clear_kokoro_cache()
        except Exception:  # noqa: BLE001 - cache clear is best-effort
            pass
    return True


# The phrase a voice speaks on Test in the Download Optional Components hub.
# It lives in scripts/phrase.txt so it can be tuned without a code change; the
# built-in default is the same text, used on shipped installs where the file is
# not alongside the app.
_DEFAULT_PREVIEW_PHRASE = (
    "QUILL is where your words come to life, turning quiet thoughts into finished "
    "pages with a little sprinkle of everyday magic."
)


def voice_preview_phrase() -> str:
    """Return the Test/preview phrase, read from ``scripts/phrase.txt`` when
    present (the app root or the source tree), else the built-in default."""
    import os

    candidates: list[Path] = []
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if app_root:
        candidates.append(Path(app_root) / "scripts" / "phrase.txt")
    candidates.append(Path(__file__).resolve().parents[2] / "scripts" / "phrase.txt")
    for path in candidates:
        try:
            if path.is_file():
                text = path.read_text(encoding="utf-8").strip()
                if text:
                    return text
        except Exception:  # noqa: BLE001 - any read problem falls back to the default
            continue
    return _DEFAULT_PREVIEW_PHRASE


# A clean, well-recognised phrase QUILL speaks with SAPI 5 and then feeds back
# through an offline STT engine to prove transcription works (the R2 loop).
_STT_TEST_PHRASE = "The quick brown fox jumps over the lazy dog."


@dataclass(frozen=True, slots=True)
class VerifyResult:
    """Outcome of a component self-test: an ok flag plus human-readable text."""

    ok: bool
    summary: str
    detail: str = ""
    # When set, the failure is an expected "you need to get one more piece" state,
    # not a bug: "models" -> Manage Speech Models, "voices" -> Manage Voices. The
    # dialog routes there instead of offering a bug report.
    remedy: str = ""


@dataclass(frozen=True, slots=True)
class DownloadFailure:
    """Captured detail of a failed download/install, for the rich error dialog
    and a one-click bug report."""

    component_id: str
    message: str
    detail: str = ""
    target: str = ""

    def as_report_text(self) -> str:
        lines = [f"Component: {self.component_id}", f"Error: {self.message}"]
        if self.target:
            lines.append(f"Target: {self.target}")
        if self.detail:
            lines.extend(["", "Detail:", self.detail])
        return "\n".join(lines)


def verify_component(component_id: str) -> VerifyResult:
    """Self-test *component_id* and return a human-readable result.

    Voice engines are handled by the dialog (it plays a spoken sample via the
    existing voice preview); here they just confirm readiness. STT engines run
    a speak->transcribe loop (SAPI 5 on Windows, the built-in ``say`` command on
    macOS); tools report their version/response; the rest do a presence/load
    check. Never raises -- any failure becomes ``ok=False``.
    """
    try:
        if component_id in ("whispercpp", "fasterwhisper", "vosk", "sherpa"):
            result = _verify_stt(component_id)
        elif component_id in ("pandoc", "ffmpeg", "node"):
            result = _verify_tool(component_id)
        elif read_aloud_engine_for_component(component_id) is not None:
            result = VerifyResult(True, "Installed — press Test to hear a sample of this voice.")
        else:
            result = _verify_presence(component_id)
    except Exception as exc:  # noqa: BLE001 - a verify must never crash the dialog
        # Log so the failure is captured in diagnostics -- the Test result is
        # otherwise shown only on-screen and never reaches the log bundle.
        _LOG.warning("verify_component(%s) could not run: %s", component_id, exc)
        return VerifyResult(False, "The self-test could not run.", str(exc))
    if result.ok:
        _LOG.info("verify_component(%s): OK -- %s", component_id, result.summary)
    else:
        _LOG.warning(
            "verify_component(%s): FAILED -- %s%s",
            component_id,
            result.summary,
            f" | {result.detail}" if result.detail else "",
        )
    return result


def _synthesize_test_clip(text: str, audio_path: Path) -> None:
    """Synthesize the STT self-test clip on the current platform (#29).

    Windows uses SAPI 5 (the system voice); macOS uses the built-in ``say``
    command so the self-test is not a hard Windows-only dependency that always
    fails on a Mac. Raises on any failure; the caller reports ``ok=False``.
    """
    if sys.platform == "darwin":
        _synthesize_test_clip_with_say(text, audio_path)
        return
    from quill.core.read_aloud import synthesize_to_file_with_sapi5

    synthesize_to_file_with_sapi5(text, audio_path)


def _synthesize_test_clip_with_say(text: str, audio_path: Path) -> None:
    """macOS test clip via the built-in ``say`` command (#29).

    ``say -o <path>`` writes AIFF by default, which the STT providers read via
    soundfile/ffmpeg. No new dependency: ``say`` ships with macOS.
    """
    from quill.stability.safe_subprocess import run_subprocess_safely

    # The safe-process contract (#4694 row 13): a bounded wait, no console
    # window, and the whole tree killed on a timeout, which raises.
    completed = run_subprocess_safely(["say", "-o", str(audio_path), text], timeout_seconds=60.0)
    if completed.returncode != 0 or not audio_path.exists():
        raise RuntimeError(
            "macOS `say` could not synthesize the test clip: "
            f"{completed.stderr.strip() or 'unknown error'}"
        )


def _verify_stt(component_id: str) -> VerifyResult:
    import os
    import tempfile

    from quill.core.speech.transcribe import provider_has_installed_model, transcribe_audio_file

    # Gate on the *selected* engine, not any engine, so testing Faster Whisper
    # while only whisper.cpp has a model correctly routes to "download a model".
    if not _safe(lambda: provider_has_installed_model(component_id)):
        return VerifyResult(
            False,
            "The engine is installed, but no speech model has been downloaded yet.",
            remedy="models",
        )
    # macOS `say` writes AIFF; SAPI 5 writes WAV. Match the suffix to the platform
    # so the clip is written in a format the synth path actually produces (#29).
    suffix = ".aiff" if sys.platform == "darwin" else ".wav"
    fd, audio_path_str = tempfile.mkstemp(prefix="quill_stt_test_", suffix=suffix)
    os.close(fd)  # mkstemp's fd must be closed or SAPI's own Open() of the same path fails
    audio = Path(audio_path_str)
    try:
        _synthesize_test_clip(_STT_TEST_PHRASE, audio)
        result = transcribe_audio_file(audio, provider_id=component_id)
        heard = (getattr(result, "full_text", "") or "").strip()
    except Exception as exc:  # noqa: BLE001
        return VerifyResult(False, "The speech engine could not transcribe a test clip.", str(exc))
    finally:
        try:
            audio.unlink(missing_ok=True)
        except OSError:
            # Best-effort cleanup of the temp clip; a leftover temp file is
            # harmless and must never mask the transcription result above.
            pass
    if _fuzzy_match(_STT_TEST_PHRASE, heard):
        return VerifyResult(True, f"It works — the engine heard: “{heard}”")
    return VerifyResult(
        False,
        f"The engine ran but the result looked off: “{heard}”",
        "This can happen transcribing the system voice; try dictating a real phrase.",
    )


def _verify_tool(component_id: str) -> VerifyResult:
    if component_id == "node":
        ok = _safe(_node_installed)
        return VerifyResult(
            ok,
            "Node.js is installed and on QUILL's path." if ok else "Node.js was not found.",
        )
    if component_id == "ffmpeg":
        from quill.core.speech.ffmpeg import ffmpeg_available

        ok = _safe(ffmpeg_available)
        return VerifyResult(
            ok, "FFmpeg is installed and responding." if ok else "FFmpeg was not found."
        )
    from quill.core.external_tools import get_external_tool_status

    status = get_external_tool_status("pandoc")
    if getattr(status, "installed", False):
        version = getattr(status, "version", "") or ""
        suffix = f" (version {version})" if version else ""
        return VerifyResult(True, f"Pandoc is installed and responding{suffix}.")
    return VerifyResult(False, "Pandoc was not found.")


def _verify_presence(component_id: str) -> VerifyResult:
    if component_id.startswith("spell-"):
        lang = component_id[len("spell-") :]
        try:
            from quill.core import spellcheck

            ok = lang in set(_safe_list(spellcheck.installed_languages))
        except Exception:  # noqa: BLE001
            ok = False
        return VerifyResult(
            ok,
            f"The {lang} dictionary is installed."
            if ok
            else f"The {lang} dictionary was not detected.",
        )
    detectors = {
        "braille": _braille_pack_installed,
        "mathcat": _mathcat_installed,
        "audio_extras": _audio_extras_installed,
        "git": _git_installed,
        "gh": _gh_installed,
    }
    detector = detectors.get(component_id)
    if detector is None:
        return VerifyResult(True, "Installed.")
    ok = _safe(detector)
    if ok and component_id == "braille":
        # Surface the embedded LibLouis version on Test, mirroring Pandoc's tool
        # self-test. braille_pack_version() reads louis.version() (the liblouis
        # library string), falling back to "unknown" when the binding can't
        # report it -- so a present-but-unversioned pack still reads cleanly.
        from quill.core.braille_pack import braille_pack_version

        version = _safe_str(braille_pack_version)
        if version and version != "unknown":
            return VerifyResult(True, f"Installed and detected — LibLouis {version}.")
        return VerifyResult(True, "Installed and detected.")
    if ok and component_id == "mathcat":
        from quill.core.math import mathcat_engine

        return VerifyResult(*mathcat_engine.self_test())  # present is not trusted
    return VerifyResult(
        ok, "Installed and detected." if ok else "Installed files were not detected."
    )


def _safe(predicate) -> bool:  # type: ignore[no-untyped-def]
    """Run a detector, treating any failure as 'not installed'."""
    try:
        return bool(predicate())
    except Exception:  # noqa: BLE001 - a broken detector must never crash the list
        return False


def _whisper_installed() -> bool:
    from quill.core.speech.providers.whispercpp import resolve_whisper_executable

    return resolve_whisper_executable() is not None


def _dictation_ready() -> bool:
    """True when some offline STT engine is installed AND has a downloaded
    model -- the Dictation row's real "ready to dictate" state.

    ``_whisper_installed`` (the row's ``installed`` detector) only checks for
    the whisper.cpp binary, so it goes True the moment the engine is fetched
    even with no model yet -- Download/Test must not treat that as "done"
    (the Test button offered no way to tell it wasn't actually usable).
    Checks every guided-picker engine, not just whisper.cpp, so a user who
    set up Faster Whisper or Parakeet instead still reads as ready.
    """
    from quill.core.speech import guided_setup
    from quill.core.speech.transcribe import provider_has_installed_model

    for opt in guided_setup.offline_speech_engine_options():
        if opt.installed and _safe(lambda pid=opt.engine_id: provider_has_installed_model(pid)):
            return True
    return False


def _kokoro_installed() -> bool:
    from quill.core.read_aloud import kokoro_engine_ready

    return kokoro_engine_ready()


def _piper_installed() -> bool:
    from quill.core.read_aloud import discover_piper_executable

    return discover_piper_executable() is not None


def _node_installed() -> bool:
    from quill.core.node_install import is_node_available

    return is_node_available()


def _espeak_installed() -> bool:
    from quill.core.read_aloud import discover_espeak_executable

    return discover_espeak_executable() is not None


def _dectalk_installed() -> bool:
    from quill.core.read_aloud import discover_dectalk_executable

    return discover_dectalk_executable() is not None


def _ffmpeg_installed() -> bool:
    from quill.core.speech.ffmpeg import ffmpeg_available

    return ffmpeg_available()


def _braille_pack_installed() -> bool:
    from quill.core.braille_pack import is_braille_pack_installed

    return is_braille_pack_installed()


def _libmpv_installed() -> bool:
    import os

    # Offline Edition bundles libmpv under {app}/tools/mpv.
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if app_root:
        for name in ("libmpv-2.dll", "mpv-2.dll", "libmpv.dll"):
            if (Path(app_root) / "tools" / "mpv" / name).is_file():
                return True
    from quill.core.speech.engine_install import engine_packs_dir

    pack = engine_packs_dir() / "mpv"
    return any((pack / name).is_file() for name in ("libmpv-2.dll", "mpv-2.dll", "libmpv.dll"))


def _pandoc_installed() -> bool:
    from quill.core.external_tools import get_external_tool_status

    return get_external_tool_status("pandoc").installed


def _mathcat_installed() -> bool:
    from quill.core.math import mathcat_engine

    return mathcat_engine.is_available()


def _mp3_installed() -> bool:
    from quill.core.speech.engine_install import is_mp3_available

    return is_mp3_available()


def _pdf_ocr_installed() -> bool:
    from quill.core.pdf_ocr_install import is_pdf_ocr_available

    return is_pdf_ocr_available()


def _git_installed() -> bool:
    from quill.core.git_binaries import git_available

    return git_available()


def _gh_installed() -> bool:
    from quill.core.git_binaries import gh_available

    return gh_available()


def _audio_extras_installed() -> bool:
    """The whole audio pack: mpv playback, MP3 chapter markers, and FFmpeg.
    Reports installed only once every piece is present, since the hub offers
    them as a single download. FFmpeg counts only where QUILL can download it
    (Windows); elsewhere it is the system's to provide and must not hold the
    pack's status at 'available' forever."""
    if not (_libmpv_installed() and _mp3_installed()):
        return False
    from quill.core.speech.ffmpeg_install import ffmpeg_install_supported

    return _ffmpeg_installed() or not ffmpeg_install_supported()


def gather_optional_components() -> list[OptionalComponent]:
    """Return every optional component with its current installed status.

    Sorted by ``priority`` (importance order: Pandoc and the braille pack first,
    then engines/voices/tools), with the spell-check dictionaries last, grouped
    and alphabetical, so the dialog reads predictably.
    """
    out: list[OptionalComponent] = [
        OptionalComponent(
            "pandoc",
            "Pandoc (document conversion)",
            "Imports and exports Word, ODT, EPUB, RTF, and many other formats. "
            "Plain-text and Markdown editing work without it. On Windows QUILL "
            "fetches the official build the first time a conversion needs it; "
            "on macOS install Pandoc yourself (for example via Homebrew) and "
            "QUILL finds it on the PATH.",
            TOOL,
            _safe(_pandoc_installed),
            "~45 MB",
            note="Provided by Pandoc (jgm/pandoc); QUILL fetches the official, pinned build.",
            priority=10,
        ),
        OptionalComponent(
            "pdf_ocr",
            "PDF and Office text extraction (MarkItDown, optional)",
            "Adds MarkItDown, which reads Office documents and PDFs more faithfully "
            "than the readers included with QUILL -- most useful for legacy "
            ".doc/.ppt/.xls files and awkward layouts. Not needed for everyday "
            "reading (Word, PDF, and spreadsheets already open without it), and "
            "scanned PDFs still need OCR (File > Import > OCR) either way.",
            TOOL,
            _safe(_pdf_ocr_installed),
            "~150 MB installed",
            note="MarkItDown (MIT), pdfplumber (MIT), pypdf (BSD-3-Clause); via pip. "
            "Large: MarkItDown needs magika (an ONNX runtime, NumPy) and pandas.",
            priority=15,
        ),
        OptionalComponent(
            "braille",
            "Braille pack (translation and BRF export)",
            "Grade 1 and Grade 2 braille translation, back-translation, and BRF "
            "export for embossing, from the liblouis tables. You do not need it to "
            "use a braille display: your screen reader shows QUILL on the display, "
            "in computer or contracted braille, with or without this pack. Get it "
            "only if you want QUILL itself to translate text or make braille files.",
            TOOL,
            _safe(_braille_pack_installed),
            "~9 MB",
            note="QUILL braille pack (liblouis, LGPL-3.0/GPL-3.0); fetched from QUILL's "
            "pinned release.",
            priority=20,
        ),
        OptionalComponent(
            "whispercpp",
            "Dictation (offline speech)",
            "Private, on-device dictation and transcription. Opens a guided setup "
            "where you choose an engine (Whisper or Faster Whisper) and a "
            "model to match your computer, then test it. "
            + (
                "SAPI 5 dictation works without any of this."
                if sys.platform.startswith("win")
                else "This is the only dictation path on macOS (there is no SAPI 5)."
            ),
            SPEECH_ENGINE,
            _safe(_whisper_installed),
            "~8 MB",
            priority=30,
            ready=_safe(_dictation_ready),
        ),
        OptionalComponent(
            "kokoro",
            "Kokoro neural voices",
            "High-quality offline neural Read Aloud voices.",
            VOICES,
            _safe(_kokoro_installed),
            "~120 MB",
            priority=40,
        ),
        OptionalComponent(
            "piper",
            "Piper neural voices",
            "Fast, local, high-quality neural Read Aloud voices (dozens of English "
            "voices). A small engine download, then pick voices in Manage Voices.",
            VOICES,
            _safe(_piper_installed),
            "~22 MB",
            note="Piper (MIT, rhasspy/piper); downloaded on demand and SHA-256 verified.",
            priority=50,
        ),
        OptionalComponent(
            "espeak",
            "eSpeak NG voices",
            "Compact offline Read Aloud engine covering many languages.",
            VOICES,
            _safe(_espeak_installed),
            "~40 MB",
            priority=60,
        ),
        OptionalComponent(
            "audio_extras",
            "Audio: export, playback & chapters",
            "Everything for richer speech audio, in one place. FFmpeg lets QUILL "
            "export speech as MP3, M4A/M4B, OGG, Opus, or FLAC and record Internet "
            "Radio streams to a file (Record Now and Schedule Recording); the mpv "
            "engine adds gapless playback, exact seeking, and instant chapter jumps "
            "in the Audio Studio player; MP3 chapter markers embed a jumpable "
            "chapter list in MP3 audiobook exports. Download installs all of it in "
            "one go (pieces already installed are skipped); each piece is also "
            "fetched on its own the first time a feature needs it. WAV export, and "
            "Internet Radio/Podcasts playback and subscribing, all work without "
            "any of them -- only recording needs FFmpeg.",
            TOOL,
            _safe(_audio_extras_installed),
            "~136 MB (mpv + MP3 support ~46 MB, FFmpeg ~90 MB)",
            note="FFmpeg (GPL/LGPL, official build), the mpv playback library (GPL; "
            "the download carries its licenses and a source offer), and mutagen "
            "(GPL-2.0+); fetched on demand from their official sources and QUILL's "
            "pinned release.",
            priority=90,
        ),
        OptionalComponent(
            "node",
            "Node.js runtime",
            "Runs Node (JavaScript/TypeScript) Quillins and the Developer Console's "
            "TypeScript interface. Python Quillins and the rest of QUILL work without "
            "it — this is the least-used extra, so it sits last.",
            TOOL,
            _safe(_node_installed),
            "~30 MB",
            note="Provided by the OpenJS Foundation; QUILL fetches the official build.",
            priority=110,
        ),
    ]
    # DECtalk and MathCAT ship only Windows .dll's (DECtalk.dll / libmathcat_c.dll),
    # so offering either on macOS advertised a download that could never work (#46).
    if sys.platform.startswith("win"):
        out.append(
            OptionalComponent(
                "dectalk",
                "DECtalk voices",
                "The classic DECtalk Read Aloud voices, if installed separately.",
                VOICES,
                _safe(_dectalk_installed),
                "Varies",
                note="QUILL does not distribute DECtalk; use a separately installed copy.",
                priority=70,
            )
        )
        out.append(
            OptionalComponent(
                "mathcat",
                "MathCAT math speech engine",
                "Natural speech for equations when QUILL itself reads them: "
                'Insert > Explore Equation Structure...\'s "Read this part aloud", and '
                "math in an EPUB that QUILL turns into text. Without it QUILL uses a "
                "simpler built-in reading. This is QUILL's own copy, separate from the "
                "MathCAT that recent versions of NVDA include: NVDA's copy is not "
                "changed by this download, and NVDA users still gain the natural "
                "reading in these two QUILL features. It does not change braille: "
                "math braille comes from your screen reader.",
                SPEECH_ENGINE,
                _safe(_mathcat_installed),
                "~3 MB",
                note="MathCAT (MIT, daisy/MathCATForC); fetched from QUILL's pinned release.",
                priority=100,
            )
        )
        out.append(
            OptionalComponent(
                "git",
                "Git (for Local Git tools)",
                "A portable copy of Git, used by Tools > Local Git (interactive rebase, "
                "merge conflict resolution, stash, blame, bisect) when git is not "
                "already installed on this computer. QUILL always prefers a system git "
                "on PATH first; this download exists only as a fallback for a user who "
                "has never installed either.",
                TOOL,
                _safe(_git_installed),
                "~40 MB",
                note="Git for Windows MinGit (GPL-2.0); byte-identical re-publish of the "
                "portable, no-installer release.",
                priority=105,
            )
        )
    # gh (the GitHub CLI) is self-hosted for Windows and macOS; there is no Linux
    # asset, but a Linux user typically already has gh via their distro's package
    # manager, so this only offers where QUILL has something real to download.
    if sys.platform.startswith("win") or sys.platform == "darwin":
        out.append(
            OptionalComponent(
                "gh",
                "GitHub CLI (for Codespaces commands)",
                "A portable copy of the official GitHub CLI, used by Tools > GitHub's "
                "Codespaces commands when gh is not "
                "already installed. QUILL always prefers a system gh on PATH first; "
                "this download exists only as a fallback for a user who has never "
                "installed it.",
                TOOL,
                _safe(_gh_installed),
                "~14 MB",
                note="GitHub CLI (MIT, cli/cli); byte-identical re-publish of the "
                "official release.",
                priority=106,
            )
        )
    out.extend(_dictionary_components())
    out.sort(key=lambda c: (c.priority, c.name))
    return out


def _dictionary_components() -> list[OptionalComponent]:
    """One entry per downloadable spell-check language, plus the installed ones."""
    try:
        from quill.core import spellcheck
    except Exception:  # noqa: BLE001
        return []
    # downloaded_, not installed_: Install and Remove are both meaningless for the
    # 22 in-payload enchant dictionaries that installed_languages also reports.
    installed = set(_safe_list(spellcheck.downloaded_languages))
    available = set(_safe_list(spellcheck.installable_languages))
    # English ships inside pyenchant and is never a separate download; omit it.
    installed.discard("en_US")
    langs = sorted(installed | available)
    rows: list[OptionalComponent] = []
    for lang in langs:
        try:
            display = spellcheck.language_display_name(lang)
        except Exception:  # noqa: BLE001
            display = lang
        rows.append(
            OptionalComponent(
                f"spell-{lang}",
                f"Spell-check dictionary: {display}",
                "A Hunspell dictionary so the spell checker can validate this language.",
                DICTIONARY,
                lang in installed,
                # Representative; exact per-language sizes are a future refinement.
                "~4 MB",
            )
        )
    return rows


def describe_component(component: OptionalComponent) -> str:
    """A rich, human description of *component* for the dialog's detail box.

    Combines what it enables, its size, its license/source note, and its current
    state with a next-step hint. Wx-free and pure so it can be unit-tested.
    """
    lines: list[str] = [component.name, ""]
    if component.description:
        lines.append(component.description)
    if component.note:
        lines.append(component.note)
    size = component.size_hint or "size varies"
    offline = _offline_edition()
    if offline:
        lines.append("")
        if component.installed:
            lines.append(
                f"Status: Bundled — included in this offline edition ({size}). Use "
                "Test to confirm it works."
            )
        else:
            lines.append(
                "Status: Not included in this offline edition (requires internet to "
                "add). The base app works without it."
            )
        return "\n".join(lines)
    if component.installed:
        lines.append("")
        lines.append(
            f"Status: Installed ({size}). Use Test to confirm it works, or Remove "
            "to delete QUILL's downloaded copy and turn its features back off."
        )
    else:
        lines.append("")
        lines.append(
            f"Status: Not installed. Download ({size}) to enable it — everything "
            "here is optional and the base app works without it."
        )
    return "\n".join(lines)


def _safe_list(getter) -> list:  # type: ignore[no-untyped-def]
    try:
        return list(getter())
    except Exception:  # noqa: BLE001
        return []


def _safe_str(getter) -> str:  # type: ignore[no-untyped-def]
    """Run a string getter, treating any failure (or None) as empty."""
    try:
        return str(getter() or "")
    except Exception:  # noqa: BLE001 - a broken getter must never crash the list
        return ""
