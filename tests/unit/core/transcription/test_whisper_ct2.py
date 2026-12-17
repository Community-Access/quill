"""Whisper with names: the tokenizer, the features and the decoder (speaker finding T12).

The engine runs CTranslate2 directly, without faster-whisper, so these hold it to
faster-whisper and Hugging Face ``tokenizers`` where those are installed, and to
a fake model everywhere. The real-model test runs only where a Whisper with
names model is downloaded (or ``QUILL_TEST_WHISPER_CT2`` names a folder).
"""

from __future__ import annotations

import os
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from quill.core.transcription import whisper_ct2
from quill.core.transcription.whisper_ct2 import HintedRun, HintedWhisper, features
from quill.core.transcription.whisper_tokens import WhisperTokens, _byte_alphabet

np = pytest.importorskip("numpy")

_SPECIAL = [
    "<|endoftext|>",
    "<|startoftranscript|>",
    "<|en|>",
    "<|es|>",
    "<|translate|>",
    "<|transcribe|>",
    "<|startoflm|>",
    "<|startofprev|>",
    "<|nospeech|>",
    "<|notimestamps|>",
]


def _tiny_tokens() -> WhisperTokens:
    """Every byte a token, a few merges, and Whisper's special tokens after them."""
    vocab = {char: i for i, char in enumerate(_byte_alphabet().values())}
    merges = ["Ġ M", "ĠM i", "c a", "ĠMi ca", "ĠMica h"]
    for pair in merges:
        vocab["".join(pair.split(" "))] = len(vocab)
    special = {name: len(vocab) + i for i, name in enumerate(_SPECIAL)}
    return WhisperTokens(vocab, merges, special)


def test_the_tokenizer_merges_by_rank_and_round_trips() -> None:
    tokens = _tiny_tokens()
    ids = tokens.encode(" Micah and Nahum")
    assert ids[0] == tokens.id("ĠMicah")
    assert tokens.decode(ids) == " Micah and Nahum"
    assert tokens.decode([*ids, tokens.end, tokens.id("<|en|>")]) == " Micah and Nahum"
    assert tokens.decode(tokens.encode(" Zephaniah ♪ café")) == " Zephaniah ♪ café"


def _real_folder() -> Path | None:
    named = os.environ.get("QUILL_TEST_WHISPER_CT2", "")
    if named and (Path(named) / "model.bin").is_file():
        return Path(named)
    from quill.core.windows_dictation.model_catalog_hinted import HINTED_WHISPER
    from quill.core.windows_dictation.model_store import installed, model_folder

    for model in HINTED_WHISPER:
        if installed(model):
            return model_folder(model)
    return None


def test_the_tokenizer_matches_hugging_face_tokenizers() -> None:
    tokenizers = pytest.importorskip("tokenizers")
    folder = _real_folder()
    if folder is None:
        pytest.skip("no Whisper with names model is downloaded")
    ours = WhisperTokens.from_folder(folder)
    theirs = tokenizers.Tokenizer.from_file(str(folder / "tokenizer.json"))
    for text in (
        " Talking Scripture. Micah, Nahum, Habakkuk and Zephaniah.",
        " Elder McConkie and Zenos, the prophet's words; 1,000 years—café ♪",
        "  two  spaces and a\ttab",
    ):
        assert ours.encode(text) == theirs.encode(text, add_special_tokens=False).ids


def test_features_match_faster_whisper() -> None:
    extractor = pytest.importorskip("faster_whisper.feature_extractor")
    wave = (np.sin(np.arange(16_000 * 3) / 7.0) * 0.3).astype(np.float32)
    for n_mels in (80, 128):
        # As faster-whisper's transcribe does: its default padding, the last
        # frame left out (content_frames), then zeros to 3000 (pad_or_trim).
        log = extractor.FeatureExtractor(feature_size=n_mels)(wave)
        log = log[:, : log.shape[-1] - 1]
        theirs = np.zeros((n_mels, 3000), np.float32)
        theirs[:, : log.shape[-1]] = log
        ours = features(wave, n_mels)
        assert ours.shape == (n_mels, 3000)
        assert float(np.abs(ours - theirs).max()) < 1e-4


class _Result:
    def __init__(self, ids: list[int], score: float, no_speech: float = 0.0) -> None:
        self.sequences_ids = [ids]
        self.scores = [score]
        self.no_speech_prob = no_speech


class _FakeModel:
    """Answers with a script of (ids, score, no_speech) per generate call."""

    n_mels = 80

    def __init__(self, script: list[tuple[list[int], float, float]]) -> None:
        self.script = list(script)
        self.prompts: list[list[int]] = []
        self.options: list[dict[str, Any]] = []

    def encode(self, storage: Any) -> Any:
        return storage

    def generate(self, _encoded: Any, prompts: list[list[int]], **options: Any) -> list[_Result]:
        self.prompts.append(prompts[0])
        self.options.append(options)
        ids, score, no_speech = self.script.pop(0)
        return [_Result(ids, score, no_speech)]


@pytest.fixture
def fake_ct2(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = types.ModuleType("ctranslate2")
    fake.StorageView = types.SimpleNamespace(from_array=lambda array: array)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ctranslate2", fake)


def _words(tokens: WhisperTokens, text: str) -> list[int]:
    return tokens.encode(text)


def test_the_prompt_is_the_hint_then_context_then_the_task(fake_ct2: None) -> None:
    tokens = _tiny_tokens()
    whisper = HintedWhisper(_FakeModel([]), tokens)
    prompt = whisper.prompt("Micah", "and so")
    task = [tokens.id(t) for t in ("<|startoftranscript|>", "<|en|>", "<|transcribe|>")]
    assert prompt[0] == tokens.id("<|startofprev|>")
    assert prompt[1] == tokens.id("ĠMicah")
    assert prompt[-4:] == [*task, tokens.id("<|notimestamps|>")]
    assert whisper.prompt() == [*task, tokens.id("<|notimestamps|>")]
    english = HintedWhisper(_FakeModel([]), tokens, language="es", task="translate").prompt()
    assert english[-3:] == [tokens.id(t) for t in ("<|es|>", "<|translate|>", "<|notimestamps|>")]
    # A long context is cut from the front; the hint is never cut for it.
    long = whisper.prompt("Micah", "word " * 400)
    assert long[1] == tokens.id("ĠMicah") and len(long) <= 223 + 1 + 4


def test_a_confident_answer_is_taken_and_greedy_beam_comes_first(fake_ct2: None) -> None:
    tokens = _tiny_tokens()
    model = _FakeModel([(tokens.encode(" Micah spoke."), -0.2, 0.0)])
    text = HintedWhisper(model, tokens).recognise(np.zeros(16_000, np.float32), "Micah")
    assert text == "Micah spoke."
    assert model.options[0]["beam_size"] == 5
    assert tokens.id("<|startofprev|>") in model.prompts[0]


def test_a_poor_answer_falls_back_to_a_warmer_try(fake_ct2: None) -> None:
    tokens = _tiny_tokens()
    model = _FakeModel([
        (tokens.encode(" a a a"), -2.0, 0.0),
        (tokens.encode(" Nahum."), -0.3, 0.0),
    ])
    assert HintedWhisper(model, tokens).recognise(np.zeros(16_000, np.float32)) == "Nahum."
    assert model.options[1]["sampling_temperature"] == 0.2


def test_silence_is_said_as_nothing(fake_ct2: None) -> None:
    tokens = _tiny_tokens()
    model = _FakeModel([(tokens.encode(" Thank you."), -1.5, 0.9)])
    assert HintedWhisper(model, tokens).recognise(np.zeros(16_000, np.float32)) == ""


def test_a_run_keeps_its_hint_and_carries_the_last_words_forward(fake_ct2: None) -> None:
    tokens = _tiny_tokens()
    model = _FakeModel([
        (tokens.encode(" first"), -0.1, 0.0),
        (tokens.encode(" second"), -0.1, 0.0),
    ])
    run = HintedRun(HintedWhisper(model, tokens), "  Micah \n Nahum ")
    assert run.hint == "Micah Nahum"
    assert run(np.zeros(16_000, np.float32)) == "first"
    run(np.zeros(16_000, np.float32))
    second = tokens.decode(model.prompts[1])
    assert "Micah Nahum" in second and second.rstrip().endswith("first")


class _Scripted:
    """A stand-in for :class:`HintedWhisper`: answers by how long the sound is."""

    def __init__(self, answers: dict[int, str]) -> None:
        self.answers = answers
        self.heard: list[tuple[int, str]] = []

    def recognise(self, samples: Any, hint: str = "", context: str = "") -> str:
        self.heard.append((len(samples), context))
        return self.answers[len(samples)]


def _joined_pieces(*seconds: float) -> Any:
    """Loud phrases of *seconds*, with 0.3 s of silence between, as _joined makes."""
    parts: list[Any] = []
    for i, length in enumerate(seconds):
        if i:
            parts.append(np.zeros(4_800, np.float32))
        parts.append(np.full(int(length * 16_000), 0.5, np.float32))
    return np.concatenate(parts)


def test_a_long_piece_cut_short_is_heard_again_in_two_halves() -> None:
    sound = _joined_pieces(6.0, 6.0, 6.0, 7.0)  # 25.9 s; cut at the joint at 12.45 s
    half = 12 * 16_000 + 4_800 + 2_400
    whisper = _Scripted({
        len(sound): "In Nephi 22, verse 13, he says,",
        half: "In Nephi 22, verse 13, he says, the blood of that great and abominable church, "
        "which is the whore of all the earth,",
        len(sound) - half: "shall turn upon their own heads, for they shall war among themselves, "
        "and the sword of their own hands shall fall on their heads; war among themselves.",
    })
    run = HintedRun(whisper, "Nephi")  # type: ignore[arg-type]
    text = run(sound)
    assert text.endswith("war among themselves.") and text.startswith("In Nephi 22")
    assert [length for length, _ in whisper.heard] == [len(sound), half, len(sound) - half]
    # The second half follows the first; the early answer is never context.
    assert whisper.heard[2][1].endswith("all the earth,")
    assert run._context().endswith("among themselves.")


def test_a_full_answer_is_not_heard_twice() -> None:
    sound = _joined_pieces(6.0, 6.0)
    whisper = _Scripted({len(sound): " ".join(["word"] * 30)})
    HintedRun(whisper)(sound)  # type: ignore[arg-type]
    assert len(whisper.heard) == 1


def test_a_short_piece_is_never_heard_twice() -> None:
    sound = _joined_pieces(3.0, 3.0)  # 6.3 s: too short to judge by its words
    whisper = _Scripted({len(sound): "Yes."})
    assert HintedRun(whisper)(sound) == "Yes."  # type: ignore[arg-type]
    assert len(whisper.heard) == 1


def test_halves_that_say_no_more_leave_the_first_answer() -> None:
    sound = np.full(20 * 16_000, 0.5, np.float32)  # no joint: halved in the middle
    whisper = _Scripted({len(sound): "Music.", 10 * 16_000: "", 5 * 16_000: ""})
    assert HintedRun(whisper)(sound) == "Music."  # type: ignore[arg-type]
    # Halved twice at most; 5 s pieces are too short to judge, so it stops there.
    halves, quarters = 10 * 16_000, 5 * 16_000
    assert [length for length, _ in whisper.heard] == [
        len(sound),
        halves,
        quarters,
        quarters,
        halves,
        quarters,
        quarters,
    ]


def test_a_real_model_hears_its_hint() -> None:
    pytest.importorskip("ctranslate2")
    folder = _real_folder()
    if folder is None:
        pytest.skip("no Whisper with names model is downloaded")
    whisper = whisper_ct2.open_whisper(folder, threads=2)
    silence = np.zeros(16_000 * 2, np.float32)
    assert isinstance(whisper.recognise(silence, "Micah, Nahum"), str)
