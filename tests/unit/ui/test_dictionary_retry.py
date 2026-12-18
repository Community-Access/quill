"""The Look Up command shares a service across repeated invocations."""

from types import SimpleNamespace

from quill.core import lexical
from quill.ui import lookup_window
from quill.ui.word_tools_commands import WordToolsMixin


def test_look_up_retries_after_an_outage_and_respects_local_only(monkeypatch):
    settings = SimpleNamespace(dictionary_online_lookups=False)
    replies = iter([None, {"entries": [{"synonyms": ["happy"]}]}])
    requests = []
    shown = []

    def fetch(url):
        requests.append(url)
        return next(replies)

    class Window(WordToolsMixin):
        def _ai_host(self):
            return SimpleNamespace(settings=settings)

        def _ai_parent(self):
            return None

        def _current_word(self):
            return "A glad day", SimpleNamespace(word="glad")

        def _announce(self, message):
            pass

    def show(parent, word, *, service, online, **kwargs):
        shown.append(service.lookup(word, online=online).synonyms)

    monkeypatch.setattr(lookup_window, "show_lookup", show)
    monkeypatch.setattr(lexical, "_http_get_json", fetch)
    service = lexical.LexicalService(online=[lexical.FreeDictionaryProvider()])
    monkeypatch.setattr(lexical.thesaurus, "lookup", lambda word: None)
    monkeypatch.setattr(lexical, "default_service", lambda **kwargs: service)
    window = Window()
    window.cmd_look_up()
    assert requests == []
    window._set_online_lookups(True)
    window.cmd_look_up()
    window.cmd_look_up()
    window.cmd_look_up()
    window._set_online_lookups(False)
    window.cmd_look_up()
    assert shown == [(), (), ("happy",), ("happy",), ()]
    assert requests == [lexical.FREE_DICTIONARY_HOST + "/api/v1/entries/en/glad"] * 2
