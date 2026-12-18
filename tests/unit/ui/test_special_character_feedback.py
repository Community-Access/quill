"""Search feedback with a controlled clock, a real catalogue and no speech engine."""

from unittest.mock import Mock

from quill.ui import special_character_dialog as picker


def test_search_summary_tracks_the_last_query_and_stays_out_of_the_list(monkeypatch):
    dlg = picker.SpecialCharacterDialog.__new__(picker.SpecialCharacterDialog)
    dlg._search, dlg._results, dlg._status, dlg._groups = (Mock() for _ in range(4))
    dlg._groups.GetSelection.return_value = 0
    dlg._detail = Mock()
    dlg._categories = picker.catalogue.list_categories()
    dlg._was_empty = False
    dlg._summary_timer = None
    heard = []
    dlg._announce = heard.append
    timers = []

    def schedule(delay, cb):
        timer = Mock(callback=cb)
        timers.append(timer)
        return timer

    monkeypatch.setattr(picker.wx, "CallLater", schedule)
    window = Mock()
    monkeypatch.setattr(picker.wx, "Window", window)
    window.FindFocus.return_value = dlg._search

    def type_text(query):
        dlg._search.GetValue.return_value = query
        dlg._on_search(None)

    type_text("da")
    type_text("dash")
    timers[0].Stop.assert_called_once()
    assert not heard
    timers[-1].callback()
    assert heard == [dlg._count_text(len(picker.catalogue.search("dash")))]
    type_text("2014")
    assert dlg._rows[0].char == "—"
    timers[-1].callback()
    assert heard[-1] == dlg._count_text(len(dlg._rows))
    for query in ("no such symbol xyz", "no such symbol xyzabc", ""):
        type_text(query)
        timers[-1].callback()
    assert len(heard) == 4
    assert heard[-2] == dlg._count_text(0)
    assert heard[-1] == dlg._count_text(len(picker.catalogue.list_by_category(dlg._categories[0])))
    dlg._search.SetFocus.assert_not_called()
    dlg._results.SetFocus.assert_not_called()
    type_text("dash")
    dlg._on_search_enter(None)
    dlg._results.SetFocus.assert_called_once()
    window.FindFocus.return_value = dlg._results
    timers[-1].callback()
    assert len(heard) == 4
    type_text("space")
    dlg._on_search_blur(Mock())
    timers[-1].Stop.assert_called_once()
    timers[-1].callback()
    assert len(heard) == 4
