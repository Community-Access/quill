"""Usage bookkeeping after an expansion, with no hook or Windows input."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.ui import inkwell_expansion as ink


@pytest.mark.parametrize("retry", ["stop", "next", "reload"])
def test_usage_survives_failed_batch_without_duplication(monkeypatch, tmp_path, retry):
    host = ink.InkwellExpansionMixin()
    entry = Abbreviation("key", "a", "example", sound="off", speak_mode="name")
    host._library = AbbreviationLibrary(1, [entry])
    host._settings = NS(announce_expansions=False)
    host._data_dir = tmp_path
    host._announce = Mock()
    host._hook = None
    attempts = []

    def save(library, folder):
        assert folder == tmp_path
        attempts.append(library.abbreviations[0].usage_count)
        if len(attempts) == 1:
            raise OSError("temporary")

    monkeypatch.setattr(ink, "save_abbreviation_library", save)
    for _ in range(ink.USAGE_SAVE_EVERY):
        host._after_expansion(NS(abbreviation=entry))
    assert host._uses_pending == ink.USAGE_SAVE_EVERY
    assert attempts == [ink.USAGE_SAVE_EVERY]
    host._announce.assert_any_call("a")
    if retry == "reload":
        entry = Abbreviation("key", "a", "new text", sound="off")
        host._library = AbbreviationLibrary(1, [entry])
    if retry != "stop":
        host._after_expansion(NS(abbreviation=entry))
    host._stop_expansion()
    host._stop_expansion()
    assert attempts == [ink.USAGE_SAVE_EVERY, ink.USAGE_SAVE_EVERY + (retry != "stop")]
    assert host._uses_pending == 0
    if retry == "reload":
        assert entry.expansion == "new text"
