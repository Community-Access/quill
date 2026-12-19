"""#3578: the built-in engines carry one cost in every dialog.

Transcribe a Recording once estimated Whisper tiny at 4.0 times Moonshine tiny
(a synthetic-voice figure) while the dictation advice used the real-speech 2.6,
because each module kept its own copy of the table and the tiny fallbacks.
"""

from __future__ import annotations

from quill.core.windows_dictation import file_models, model_advice, speed_check


def test_file_models_built_ins_use_the_shared_cost() -> None:
    built_in = {model.id: model.cost_factor for model in file_models._BUILT_IN}
    assert built_in == speed_check.BUILT_IN_COST
    assert model_advice._BUILT_IN_COST is speed_check.BUILT_IN_COST


def test_whisper_tiny_uses_the_real_speech_measurement() -> None:
    assert speed_check.BUILT_IN_COST["whisper"] == 2.6


def test_tiny_fallbacks_are_not_copied() -> None:
    assert file_models._WEAK_TINY is speed_check._WEAK_TINY
    assert file_models._CAPABLE_TINY is speed_check._CAPABLE_TINY
    assert file_models._tiny(True) == speed_check._WEAK_TINY
    assert file_models._tiny(False) == speed_check._CAPABLE_TINY
