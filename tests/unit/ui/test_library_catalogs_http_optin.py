"""#4699 D111: adding a plain-http catalogue is an explicit, local-only opt-in."""

from __future__ import annotations

from unittest.mock import Mock

import pytest

from quill.ui.library_catalogs_dialog import LibraryCatalogsDialog


def _host(tmp_path, answers):
    host = LibraryCatalogsDialog.__new__(LibraryCatalogsDialog)
    host._wx = Mock()
    host._data_dir = tmp_path
    host._catalogs = []
    host._announce = Mock()
    host._refresh = Mock()
    replies = iter(answers)
    host._ask = lambda _message, _title: next(replies)
    return host


def test_https_is_added_without_a_second_question(tmp_path) -> None:
    host = _host(tmp_path, ["Library", "https://library.example/opds"])
    assert host.add_catalog() is True
    assert host._catalogs[0].allow_http is False


def test_http_on_the_home_network_needs_a_yes(tmp_path) -> None:
    host = _host(tmp_path, ["Calibre", "http://192.168.1.5/opds", "yes"])
    assert host.add_catalog() is True
    assert host._catalogs[0].allow_http is True
    assert "not an encrypted connection" in host._announce.call_args.args[0]


@pytest.mark.parametrize("answer", ["", "no", "maybe"])
def test_http_without_a_yes_is_not_added(tmp_path, answer) -> None:
    host = _host(tmp_path, ["Calibre", "http://192.168.1.5/opds", answer])
    assert host.add_catalog() is False
    assert host._catalogs == []


def test_http_on_a_public_host_is_refused_without_asking(tmp_path) -> None:
    host = _host(tmp_path, ["Public", "http://library.example.org/opds"])
    assert host.add_catalog() is False
    assert host._catalogs == []
    assert "own computer or home network" in host._announce.call_args.args[0]
