"""Suggestions from your typing: phrases, scrambled counts, forgetting, the learner
(IW-SUG-1, IW-SUG-3, IW-SUG-4, IW-SUG-5, IW-SUG-6).

Pure: the clock and the encryption are handed in. The protector here is a
reversible stand-in, so a test can open the file and look for words.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

from quill.core.expansion.suggestions import (
    STORE_FILENAME,
    SUGGEST_AFTER,
    WITHIN_DAYS,
    LearnRules,
    PhraseWindow,
    SuggestionLearner,
    SuggestionStore,
    TypedWord,
    propose_abbreviation,
)
from quill.core.expansion.suggestions.phrases import ends_sentence, finished_token, word_of

_DAY = 86_400.0


class _Clock:
    def __init__(self) -> None:
        self.now = 1_800_000_000.0

    def __call__(self) -> float:
        return self.now


class _Reversible:
    """Stands in for DPAPI: base64, so the test can read what reached the disk."""

    def protect(self, text: str) -> str:
        return base64.b64encode(text.encode("utf-8")).decode("ascii")

    def unprotect(self, token: str) -> str:
        return base64.b64decode(token.encode("ascii")).decode("utf-8")


def _decrypted(path: Path) -> str:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return _Reversible().unprotect(raw["protected"])


def _store(tmp_path: Path, clock: _Clock) -> SuggestionStore:
    return SuggestionStore(tmp_path / STORE_FILENAME, _Reversible(), clock=clock)


def _type_into(window: PhraseWindow, sentence: str, hwnd: int = 1) -> list[str]:
    """Type *sentence* word by word, as the hook would hand it over; the phrases."""
    buffer, found = "", []
    for token in sentence.split(" "):
        buffer = (buffer + token + " ")[-64:]
        found += [text for _words, text in window.push(buffer, hwnd).phrases]
    return found


def _learner(
    store: SuggestionStore, clock: _Clock, **rules: object
) -> tuple[SuggestionLearner, list[list[str]]]:
    told: list[list[str]] = []
    settings = {"enabled": True, **rules}
    learner = SuggestionLearner(
        store,
        lambda: LearnRules(**settings),  # type: ignore[arg-type]
        lambda new: told.append([c.text for c in new]),
        clock=clock,
    )
    return learner, told


def _say(learner: SuggestionLearner, sentence: str, *, process: str = "outlook.exe") -> None:
    buffer = ""
    for token in sentence.split(" "):
        buffer = (buffer + token + " ")[-64:]
        learner.handle(TypedWord(buffer, process, 7))
    learner.idle()  # a pause: what was learned settles


# -- phrases --------------------------------------------------------------------


def test_a_token_is_taken_at_the_space_that_ends_it() -> None:
    assert finished_token("thanks for ") == "for"
    assert finished_token("thanks for") == ""
    assert finished_token("help.") == ""  # taken at the space after it, once
    assert finished_token("help. ") == "help."


def test_only_words_are_words() -> None:
    assert word_of("Help.") == "help"
    assert word_of("“don’t”") == "don't"
    for not_a_word in ("3pm", "example.com/x", "a@b.org", "C:\\temp", ""):
        assert word_of(not_a_word) == ""
    assert ends_sentence("help.") and ends_sentence("now?") and not ends_sentence("regards,")


def test_phrases_are_three_to_twelve_words_never_single_words() -> None:
    window = PhraseWindow()
    found = _type_into(window, "one two")
    assert found == []  # one word and two words are never counted
    found = _type_into(PhraseWindow(), " ".join(f"w{'a' * i}" for i in range(15)))
    lengths = {len(text.split()) for text in found}
    assert min(lengths) == 3 and max(lengths) == 12


def test_a_sentence_end_a_number_or_another_window_starts_a_new_phrase() -> None:
    window = PhraseWindow()
    found = _type_into(window, "see you soon. thank you very")
    assert "soon. thank you" not in found and "thank you very" in found
    window = PhraseWindow()
    assert _type_into(window, "meet at 3pm with the team") == ["with the team"]
    window = PhraseWindow()
    _type_into(window, "best wishes to", hwnd=1)
    assert _type_into(window, "everyone", hwnd=2) == []


def test_a_buffer_that_was_emptied_breaks_the_phrase() -> None:
    window = PhraseWindow()
    window.push("thank ", 1)
    window.push("thank you ", 1)
    # The caret moved: the buffer starts again with only the next word.
    assert window.push("for ", 1).phrases == ()
    assert len(window) == 1


def test_the_proposed_short_form_is_the_initials_and_never_a_taken_one() -> None:
    assert propose_abbreviation("Thank you for your help.", set()) == "tyfyh"
    assert propose_abbreviation("Thank you for your help.", {"tyfyh"}) == "tyfyh2"
    assert propose_abbreviation("Thank you for your help.", {"tyfyh", "tyfyh2"}) == "tyfyh3"


# -- the store (IW-SUG-3) ------------------------------------------------------


def test_nothing_readable_is_kept_until_the_fifth_time(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER - 1):
        _say(learner, "thank you for your help.")
        clock.now += 3600
    store.save()
    on_disk = _decrypted(tmp_path / STORE_FILENAME)
    assert "thank" not in on_disk.lower() and "help" not in on_disk.lower()
    assert store.pending() == [] and store.scrambled_count() > 0

    _say(learner, "thank you for your help.")
    store.save()
    assert [c.text for c in store.pending()] == ["thank you for your help."]
    assert "thank you for your help." in _decrypted(tmp_path / STORE_FILENAME)
    # The file itself never holds the words, only the protected token.
    assert "thank" not in (tmp_path / STORE_FILENAME).read_text(encoding="utf-8")


def test_the_five_times_must_fall_within_fourteen_days(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "see you on monday.")
        clock.now += 4 * _DAY  # 16 days from the first to the fifth
    assert store.pending() == []


def test_a_phrase_unseen_for_fourteen_days_is_forgotten(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "kind regards from jeff.")
    _say(learner, "only three words")
    assert store.pending() and store.scrambled_count()
    clock.now += (WITHIN_DAYS + 1) * _DAY
    store.prune()
    assert store.pending() == [] and store.scrambled_count() == 0


def test_the_longest_overlapping_phrase_is_the_one_suggested(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "thank you for your help.")
    assert [c.text for c in store.pending()] == ["thank you for your help."]
    assert told == [["thank you for your help."]]  # one sound, for one suggestion


def test_counts_ignore_case_and_show_the_latest_typing(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for sentence in ["Best wishes to all."] * 2 + ["best wishes to all."] * 3:
        _say(learner, sentence)
    (candidate,) = store.pending()
    assert candidate.count == SUGGEST_AFTER and candidate.text == "best wishes to all."


def test_not_this_one_is_never_suggested_again_and_keeps_no_words(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "talk to you later.")
    (candidate,) = store.pending()
    assert store.refuse(candidate.key)
    for _ in range(SUGGEST_AFTER * 2):
        _say(learner, "talk to you later.")
    assert store.pending() == []
    assert "later" not in _decrypted(tmp_path / STORE_FILENAME)
    assert store.refused_count() == 1


def test_what_is_learned_survives_a_restart_and_a_bad_file_is_kept_aside(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "with best regards always.")
    learner.stop()
    again = _store(tmp_path, clock)
    assert [c.text for c in again.pending()] == ["with best regards always."]
    # Counted under the same key, so the sixth time adds to the same phrase.
    again.see(("with", "best", "regards", "always"), "with best regards always.", "x.exe")
    assert again.pending()[0].count == SUGGEST_AFTER + 1

    (tmp_path / STORE_FILENAME).write_text('{"format": "nope"}', encoding="utf-8")
    damaged = _store(tmp_path, clock)
    assert damaged.pending() == [] and damaged.load_problem
    assert not (tmp_path / STORE_FILENAME).exists()  # moved aside, never overwritten
    assert list(tmp_path.iterdir())


def test_with_no_way_to_encrypt_nothing_reaches_the_disk(tmp_path: Path) -> None:
    clock = _Clock()
    store = SuggestionStore(tmp_path / STORE_FILENAME, None, clock=clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "see you very soon.")
    store.save()
    assert store.pending() and not store.persistent
    assert not (tmp_path / STORE_FILENAME).exists()


# -- the learner (IW-SUG-1, IW-SUG-4, IW-SUG-6) ---------------------------------


def test_off_learns_nothing(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock, enabled=False)
    for _ in range(SUGGEST_AFTER * 2):
        _say(learner, "this is never learned.")
    assert store.pending() == [] and store.scrambled_count() == 0


def test_learn_only_in_the_listed_programs(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(
        store, clock, mode="only", programs=frozenset({"outlook.exe", "winword.exe"})
    )
    for _ in range(SUGGEST_AFTER):
        _say(learner, "typed only in notepad.", process="notepad.exe")
    assert store.scrambled_count() == 0
    for _ in range(SUGGEST_AFTER):
        _say(learner, "typed in word today.", process="WINWORD.EXE")
    assert [c.text for c in store.pending()] == ["typed in word today."]
    assert store.pending()[0].program == "winword.exe"


def test_learn_everywhere_except_the_listed_programs(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock, programs=frozenset({"notepad.exe"}))
    for _ in range(SUGGEST_AFTER):
        _say(learner, "typed only in notepad.", process="notepad.exe")
    assert store.scrambled_count() == 0
    assert LearnRules(enabled=True, programs=frozenset({"notepad.exe"})).allows("outlook.exe")


def test_paused_learning_records_nothing_for_the_hour(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    until = learner.pause_for()
    assert until == clock.now + 3600 and store.paused()
    for _ in range(SUGGEST_AFTER * 2):
        _say(learner, "typed while paused today.")
    assert store.scrambled_count() == 0
    clock.now += 3601
    assert not store.paused()
    _say(learner, "typed after the pause.")
    assert store.scrambled_count() > 0


def test_forget_everything_empties_the_store_in_memory_and_on_disk(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    for _ in range(SUGGEST_AFTER):
        _say(learner, "forget me right now.")
    store.save()
    key_before = store.key_of(("forget", "me", "right"))
    learner.forget_all()
    assert store.pending() == [] and store.scrambled_count() == 0
    assert not (tmp_path / STORE_FILENAME).exists()
    assert store.key_of(("forget", "me", "right")) != key_before  # a new key, too


def test_the_learner_thread_learns_what_it_is_offered(tmp_path: Path) -> None:
    clock = _Clock()
    store = _store(tmp_path, clock)
    learner, _told = _learner(store, clock)
    learner.start()
    try:
        buffer = ""
        for token in "a phrase on its thread.".split(" "):
            buffer += token + " "
            learner.offer(TypedWord(buffer, "outlook.exe", 3))
    finally:
        learner.stop()  # drains the queue first, then saves
    assert store.scrambled_count() > 0
    assert (tmp_path / STORE_FILENAME).exists()


def test_rules_from_settings_default_to_off() -> None:
    from quill.core.expansion.settings import InkwellSettings

    rules = LearnRules.from_settings(InkwellSettings())
    assert rules == LearnRules() and not rules.allows("outlook.exe")
    settings = InkwellSettings(
        typing_suggestions=True, suggestion_programs_mode="only", suggestion_programs=["A.exe"]
    )
    assert LearnRules.from_settings(settings).allows("a.exe")


def test_the_family_backup_leaves_what_was_learned_out() -> None:
    from quill.core.quillville.backup_inventory import ENTRIES, backed_up

    (row,) = [e for e in ENTRIES if e.name == STORE_FILENAME]
    assert row.app == "inkwell" and row.decision == "secret"
    assert STORE_FILENAME not in {e.name for e in backed_up()}
