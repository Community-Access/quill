from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from quill.core import spell_languages, spellcheck
from quill.core.spellcheck import (
    add_word_to_scope,
    list_misspellings,
    load_combined_dictionary,
    misspelling_at_position,
    next_misspelling,
    previous_misspelling,
    suggest_words,
)
from quill.core.spellcheck_live import live_alert_suppressed


@pytest.fixture(autouse=True)
def _isolate_backend_caches(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin a deterministic backend tier for each test in this module.

    The on-host spell-check engine transparently selects between pyenchant, the
    bundled English wordlist, and a small built-in stub. On CI (windows-latest
    with no provider dictionaries installed) the enchant import resolves but
    ``check()`` returns False for every token, which would let ``"the"`` and
    ``"appears"`` slip through. Forcing the stub tier keeps the assertions
    independent of whatever backend the host happens to expose.
    """
    monkeypatch.setattr(spellcheck, "_ENCHANT_TRIED", True, raising=False)
    monkeypatch.setattr(spellcheck, "_ENCHANT_DICT", None, raising=False)
    monkeypatch.setattr(spellcheck, "_WORDLIST_CACHE", frozenset(), raising=False)


def test_list_misspellings_detects_unknown_word() -> None:
    misspellings = list_misspellings("the qwertyword appears", set())
    assert [item.word for item in misspellings] == ["qwertyword"]


def test_next_misspelling_returns_next_after_cursor() -> None:
    text = "the alpha qwertyword beta"
    misspelling = next_misspelling(text, text.index("alpha"), {"beta"})
    assert misspelling is not None
    assert misspelling.word == "qwertyword"


def test_add_word_to_scope_updates_combined_dictionary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    doc = tmp_path / "note.md"
    doc.write_text("x", encoding="utf-8")
    add_word_to_scope("qwertyword", "personal", doc, tmp_path)
    add_word_to_scope("docword", "document", doc, tmp_path)
    add_word_to_scope("projword", "project", doc, tmp_path)
    combined = load_combined_dictionary(doc, tmp_path)
    assert {"qwertyword", "docword", "projword"}.issubset(combined)


def test_hand_edited_dictionary_is_recovered_not_wiped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A taught dictionary is an asset the user may edit by hand (magic2).

    Someone who opens personal.json and saves it as a plain word list --
    or breaks the JSON while editing -- must not silently lose every
    taught word. The loader recovers it as one-word-per-line."""
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    path = tmp_path / "dictionaries" / "personal.json"
    path.parent.mkdir(parents=True)
    # A hand-authored plain list, not JSON at all.
    path.write_text("qwertyword\nzzgreat\n", encoding="utf-8")
    words = spellcheck.load_scope_dictionary("personal", None, None)
    assert words == {"qwertyword", "zzgreat"}
    # JSON broken mid-edit: a trailing comma. Words still recovered.
    path.write_text('[\n  "qwertyword",\n  "zzgreat",\n]\n', encoding="utf-8")
    words = spellcheck.load_scope_dictionary("personal", None, None)
    assert words == {"qwertyword", "zzgreat"}


def test_recovery_keeps_words_with_digits_and_punctuation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """#3101: recovery kept only letters, hyphens and apostrophes, and the next
    Add Word wrote that partial set back -- deleting COVID-19 and node.js from
    the user's own file. Every taught token survives recovery and the add."""
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    path = tmp_path / "dictionaries" / "personal.json"
    path.parent.mkdir(parents=True)
    # JSON broken mid-edit (a trailing comma and no closing bracket).
    path.write_text(
        '[\n  "covid-19",\n  "node.js",\n  "c#",\n  "x86",\n  "zzgreat",\n', encoding="utf-8"
    )
    expected = {"covid-19", "node.js", "c#", "x86", "zzgreat"}
    assert spellcheck.load_scope_dictionary("personal", None, None) == expected
    assert spellcheck.add_word_to_scope("newword", "personal", None, None)
    assert spellcheck.load_scope_dictionary("personal", None, None) == expected | {"newword"}


def test_previous_misspelling_checks_the_whole_word_at_the_caret() -> None:
    """#3104: "neces|sary" is a good word, not the misspelled fragment "neces"."""
    text = "necessary"
    assert previous_misspelling(text, 5, {"necessary"}) is None
    text = "earlywrong necessary"
    item = previous_misspelling(text, text.index("sary"), {"necessary"})
    assert item is not None
    assert item.word == "earlywrong"


def test_suggest_words_returns_close_matches() -> None:
    suggestions = suggest_words("navigtion", {"navigation", "navigator"})
    assert "navigation" in suggestions


def test_misspelling_at_position_returns_item() -> None:
    text = "the qwertyword appears"
    item = misspelling_at_position(text, text.index("qwertyword"), set())
    assert item is not None
    assert item.word == "qwertyword"


def test_misspelling_at_position_returns_none_on_known_word() -> None:
    text = "alpha bravo charlie"
    item = misspelling_at_position(text, 0, {"alpha", "bravo", "charlie"})
    assert item is None


def test_misspelling_at_position_handles_caret_between_words() -> None:
    # Caret sits on the space between words; no match should be returned.
    text = "alpha bravo"
    item = misspelling_at_position(text, text.index(" "), set())
    assert item is None


def test_next_misspelling_scans_only_after_cursor() -> None:
    # Earlier unknown words should not be returned when the cursor is past
    # them. This guards the short-circuit optimization.
    text = "earlyunknown midword anotherbad"
    item = next_misspelling(text, text.index("midword"), {"midword"})
    assert item is not None
    assert item.word == "anotherbad"


def test_previous_misspelling_returns_previous_before_cursor() -> None:
    text = "earlywrong midword laterwrong"
    item = previous_misspelling(text, text.index("laterwrong"), {"midword"})
    assert item is not None
    assert item.word == "earlywrong"


# --- #315 list_misspellings memoization ----------------------------------


def test_list_misspellings_memoizes_repeated_calls() -> None:
    """#315: two ``list_misspellings`` calls with the same text and
    dictionary must return equivalent results, and the cached result
    must survive until the cache is reset.
    """
    text = "alpha bravo charlie delta"
    dictionary = {"alpha", "bravo", "charlie", "delta"}
    first = list_misspellings(text, dictionary)
    second = list_misspellings(text, dictionary)
    assert first == second


def test_list_misspellings_cache_invalidates_on_dictionary_change() -> None:
    """#315: adding a word to the dictionary must change the result.
    The memoization key includes the dictionary identity, so an
    updated dictionary is treated as a fresh request.
    """
    text = "alpha foobar"
    short_dict = {"alpha"}
    long_dict = {"alpha", "foobar"}
    short_result = list_misspellings(text, short_dict)
    long_result = list_misspellings(text, long_dict)
    assert [item.word for item in short_result] == ["foobar"]
    assert long_result == []


def test_list_misspellings_cache_reset_clears() -> None:
    """#315: ``reset_caches`` must clear the memoization so perf-budget
    tests can measure the cold path.
    """
    text = "alpha bravo"
    dictionary = {"alpha"}
    list_misspellings(text, dictionary)
    spellcheck.reset_caches()
    # After reset, the call must still work (it just rebuilds the cache).
    assert list_misspellings(text, dictionary) == []


# --- #316 suggest_words length-bucketed cache ----------------------------


def test_length_buckets_returns_words_by_length() -> None:
    """#316: the helper exposes a ``{length: [words]}`` view. The
    bundled wordlist always has words of many lengths, so this is a
    smoke test of the bucketing contract.
    """
    wordlist = spellcheck._load_wordlist()
    if not wordlist:
        pytest.skip("bundled wordlist unavailable in this environment")
    buckets = spellcheck._length_buckets(wordlist)
    assert isinstance(buckets, dict)
    for length, words in buckets.items():
        assert all(len(word) == length for word in words)


def test_suggest_words_still_returns_close_matches_after_bucketing() -> None:
    """#316: the new length-bucketed candidate pool must produce the
    same quality of suggestions as the previous O(W) scan. The bundled
    wordlist or the stub corpus is used depending on what is
    available.
    """
    wordlist = spellcheck._load_wordlist()
    if wordlist:
        # A clear typo: ``writting`` -> ``writing`` (length delta 0).
        suggestions = suggest_words("writting", set(), limit=5)
        assert "writing" in [s.lower() for s in suggestions]
    else:
        # Stub corpus: very small; ``textt`` -> ``text`` (length delta 1).
        suggestions = suggest_words("textt", set(), limit=5)
        assert "text" in [s.lower() for s in suggestions]


def test_length_buckets_cached_after_first_call() -> None:
    """#316: a second call to ``_length_buckets`` with the same
    wordlist identity must hit the cache, so the per-call work stays
    bounded by the bucket size rather than the full corpus size.
    """
    wordlist = spellcheck._load_wordlist()
    if not wordlist:
        pytest.skip("bundled wordlist unavailable in this environment")
    spellcheck._length_buckets(wordlist)
    cached = spellcheck._LENGTH_BUCKETS_BY_WORDLIST_ID.get(id(wordlist))
    assert cached is not None


def test_length_buckets_cache_reset_clears() -> None:
    """#316: ``reset_caches`` must clear the length-bucket cache so
    perf-budget tests can rebuild from scratch.
    """
    wordlist = spellcheck._load_wordlist()
    if not wordlist:
        pytest.skip("bundled wordlist unavailable in this environment")
    spellcheck._length_buckets(wordlist)
    spellcheck.reset_caches()
    assert spellcheck._LENGTH_BUCKETS_BY_WORDLIST_ID == {}


def test_installable_languages_excludes_installed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # No downloaded dicts: en_US installed, es_ES/fr_FR offered as downloads.
    # The provider is stubbed as well as the download folder: installed
    # languages now come from both, so the developer's own machine (whose
    # enchant already resolves es_ES and fr_FR) would otherwise decide the
    # result of this test.
    monkeypatch.setattr(spell_languages, "managed_hunspell_dir", lambda: tmp_path / "hunspell")

    class _Broker:
        def list_languages(self) -> list[str]:
            return ["en_US"]

    monkeypatch.setitem(sys.modules, "enchant", types.SimpleNamespace(Broker=_Broker))
    assert spellcheck.installed_languages() == ["en_US"]
    assert set(spellcheck.installable_languages()) == {"es_ES", "fr_FR"}
    # Once es_ES is present on disk it counts as installed and drops from the offer.
    hs = tmp_path / "hunspell"
    hs.mkdir(parents=True)
    (hs / "es_ES.dic").write_text("1\nhola\n", encoding="utf-8")
    assert "es_ES" in spellcheck.installed_languages()
    assert "es_ES" not in spellcheck.installable_languages()


def test_install_language_routes_through_release_assets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    hs = tmp_path / "hunspell"
    # Both modules: install_language resolves the name from spellcheck's
    # globals, installed_languages from spell_languages'.
    monkeypatch.setattr(spellcheck, "managed_hunspell_dir", lambda: hs)
    monkeypatch.setattr(spell_languages, "managed_hunspell_dir", lambda: hs)
    calls: dict[str, object] = {}

    def _fake_fetch(component, target, **kwargs):  # type: ignore[no-untyped-def]
        calls["component"] = component
        calls["target"] = target
        Path(target).mkdir(parents=True, exist_ok=True)
        (Path(target) / "fr_FR.dic").write_text("1\nbonjour\n", encoding="utf-8")
        return target

    from quill.core import release_assets

    monkeypatch.setattr(release_assets, "fetch_component", _fake_fetch)
    spellcheck.install_language("fr_FR")
    assert calls["component"] == "spell-fr_FR"
    assert calls["target"] == hs
    assert "fr_FR" in spellcheck.installed_languages()


def test_set_active_language_updates_and_resets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(spellcheck, "_ACTIVE_LANGUAGE", "en_US", raising=False)
    spellcheck.set_active_language("fr_FR")
    assert spellcheck.active_language() == "fr_FR"
    # Blank resets to the default and re-drops caches without error.
    spellcheck.set_active_language("")
    assert spellcheck.active_language() == "en_US"


def test_language_display_name_falls_back_to_tag() -> None:
    assert spellcheck.language_display_name("es_ES") == "Spanish (Spain)"
    assert spellcheck.language_display_name("xx_XX") == "xx_XX"


# -- live_alert_suppressed: spell-check-as-you-type false-positive filter ------


def test_live_alert_suppressed_inside_url() -> None:
    text = "See https://exmaple.com/pgae for details"
    start = text.index("pgae")
    assert live_alert_suppressed(text, start, start + 4) is True


def test_live_alert_suppressed_inside_email() -> None:
    text = "Mail jeff@exmaple.com today"
    start = text.index("exmaple")
    assert live_alert_suppressed(text, start, start + 7) is True


def test_live_alert_suppressed_inside_inline_code_span() -> None:
    text = "Run `mispeledcmd` to start"
    start = text.index("mispeledcmd")
    assert live_alert_suppressed(text, start, start + 11) is True


def test_live_alert_suppressed_inside_fenced_code_block() -> None:
    text = "Intro line\n```\nmispeled_token = 1\n```\nAfter"
    start = text.index("mispeled_token")
    assert live_alert_suppressed(text, start, start + 14) is True


def test_live_alert_not_suppressed_after_closed_fence() -> None:
    text = "```\ncode\n```\nThis word is mispeled here"
    start = text.index("mispeled")
    assert live_alert_suppressed(text, start, start + 8) is False


def test_live_alert_not_suppressed_for_ordinary_prose() -> None:
    text = "This word is mispeled in plain prose"
    start = text.index("mispeled")
    assert live_alert_suppressed(text, start, start + 8) is False


def test_live_alert_not_suppressed_for_word_next_to_url() -> None:
    # The word after the URL on the same line must still alert.
    text = "See https://example.com then procede"
    start = text.index("procede")
    assert live_alert_suppressed(text, start, start + 7) is False


def test_installed_languages_includes_what_the_provider_ships(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The pyenchant wheel's own dictionaries must be offerable.

    They ship with every QuillVille app and they work, but the language chooser
    listed only en_US because this looked exclusively at the download folder --
    so a British user could not select the British English dictionary already
    on their disk.
    """
    monkeypatch.setattr(spell_languages, "managed_hunspell_dir", lambda: tmp_path / "hunspell")

    class _Broker:
        def list_languages(self) -> list[str]:
            return ["en_GB", "en_ZA", "en_US"]

    monkeypatch.setitem(sys.modules, "enchant", types.SimpleNamespace(Broker=_Broker))
    assert spellcheck.installed_languages() == ["en_GB", "en_US", "en_ZA"]


def test_installed_languages_survives_a_broken_provider(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A broker that raises must not take the language chooser down with it."""
    monkeypatch.setattr(spell_languages, "managed_hunspell_dir", lambda: tmp_path / "hunspell")

    def _explode() -> None:
        raise RuntimeError("no libenchant here")

    monkeypatch.setitem(sys.modules, "enchant", types.SimpleNamespace(Broker=_explode))
    assert spellcheck.installed_languages() == ["en_US"]


def test_language_display_names_are_speakable() -> None:
    """A screen reader reads this list aloud; "en_ZA" is not an answer."""
    assert spellcheck.language_display_name("en_ZA") == "English (South Africa)"
    assert spellcheck.language_display_name("en_GB") == "English (United Kingdom)"
    assert "extended word list" in spellcheck.language_display_name("en_AU-large")
    # An unknown tag still degrades to something rather than raising.
    assert spellcheck.language_display_name("de_DE") == "de_DE"


def test_add_word_to_scope_says_when_there_was_nowhere_to_write(tmp_path: Path) -> None:
    """bad.md S3. The document and project dictionaries are files *beside* the
    document, so an unsaved buffer has neither. This used to return None and the
    caller announced `Added "word" to this document only` anyway -- the word
    stayed underlined and the only way to find out was to try again and hear the
    same sentence twice."""
    assert add_word_to_scope("qwertyword", "document", None, None) is False
    assert add_word_to_scope("qwertyword", "project", None, None) is False


def test_add_word_to_scope_reports_the_write_it_did(tmp_path: Path) -> None:
    doc = tmp_path / "note.md"
    doc.write_text("x", encoding="utf-8")
    assert add_word_to_scope("qwertyword", "document", doc, tmp_path) is True


def test_an_empty_word_is_not_a_word(tmp_path: Path) -> None:
    doc = tmp_path / "note.md"
    doc.write_text("x", encoding="utf-8")
    assert add_word_to_scope("   ", "document", doc, tmp_path) is False


# --- #4694 row 14: bounded misspellings cache, dictionary lowered once -------------


def test_misspellings_cache_is_bounded_and_does_not_hold_the_text() -> None:
    from quill.core import spellcheck

    spellcheck.reset_caches()
    texts = [
        f"helo wurld number {index}" for index in range(spellcheck._MISSPELLINGS_CACHE_MAX + 10)
    ]
    for text in texts:
        spellcheck.list_misspellings(text, set())
    assert len(spellcheck._MISSPELLINGS_CACHE) == spellcheck._MISSPELLINGS_CACHE_MAX
    assert not any(text in key for key in spellcheck._MISSPELLINGS_CACHE for text in texts)
    # The newest entries survive; a repeat call is still answered from the cache.
    assert spellcheck.list_misspellings(texts[-1], set()) == spellcheck.list_misspellings(
        texts[-1], set()
    )
    spellcheck.reset_caches()


def test_is_known_word_does_not_relower_a_frozen_dictionary_per_word(monkeypatch) -> None:
    from quill.core import spellcheck

    class _Counting(str):
        calls = 0

        def lower(self) -> str:
            type(self).calls += 1
            return str.lower(self)

    dictionary = frozenset({_Counting("Quillish"), _Counting("Zorbly")})
    for _ in range(50):
        assert spellcheck.is_known_word("quillish", dictionary)
    assert _Counting.calls <= len(dictionary)
