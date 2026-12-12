"""Drive the Community menu with a delayed directory and an independent Cast writer."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts import acb_media_podcasts as acb
from quill.core.podcasts import subscriptions as subs
from quill.core.podcasts.models import PodcastShow
from quill.core.radio.favorites import RadioFavoritesStore
from quill.ui.radio import acb_podcasts_wiring as menu


class Queue:
    def __init__(self):
        self.work = []
        self.worker = False

    def submit(self, name, run, *, on_success, on_failure):
        self.work.append((name, run, on_success, on_failure))

    def step(self):
        name, run, done, fail = self.work.pop(0)
        self.worker = True
        try:
            result = run()
        except Exception as exc:
            self.worker = False
            fail(name, exc)
        else:
            self.worker = False
            done(name, result)


@pytest.fixture
def picker(monkeypatch, quill_data_dir):
    queue = Queue()
    host = SimpleNamespace(
        commands=Mock(),
        _task_manager=queue,
        _wx=SimpleNamespace(CallAfter=lambda f, *a: f(*a)),
        _radio_favorites=RadioFavoritesStore(),
        _save_radio_favorites=Mock(),
        _announce=Mock(),
        frame=SimpleNamespace(IsBeingDeleted=lambda: False),
    )
    shows = [
        SimpleNamespace(
            title=s,
            feed_url="https://example.org/" + s,
            homepage="",
            language="",
            category="",
            description="",
        )
        for s in ("First", "Second")
    ]
    monkeypatch.setattr(acb, "fetch_acb_media_catalog", Mock(return_value=shows))
    choose = Mock(side_effect=lambda _host, **kw: kw["items"][::-1])
    monkeypatch.setattr(menu, "choose_from_catalogue", choose)
    menu.register(host)
    action = host.commands.try_register.call_args.args[2]
    return queue, host, action, choose, quill_data_dir


def test_modal_keeps_concurrent_follows_and_order_and_avoids_ui_reads(picker, monkeypatch):
    queue, host, action, choose, root = picker
    load, save = subs.load_library, subs.save_library
    observed = []

    def read(*args, **kwargs):
        observed.append(("load", queue.worker, kwargs.get("strict")))
        return load(*args, **kwargs)

    def write(*args, **kwargs):
        observed.append(("save", queue.worker, True))
        return save(*args, **kwargs)

    monkeypatch.setattr(subs, "load_library", read)
    monkeypatch.setattr(subs, "save_library", write)

    def during(_host, **kw):
        library = load(root)
        library.add_show(PodcastShow(id="other", title="Cast", feed_url="https://example.org/cast"))
        save(root, library)
        return kw["items"][::-1]

    choose.side_effect = during
    action()
    queue.step()
    assert queue.work
    assert not host._radio_favorites.favorites
    queue.step()
    assert [s.title for s in load(root).shows] == ["Cast", "Second", "First"]
    assert observed == [("load", True, True), ("load", True, True), ("save", True, True)]
    assert [s.station.name for s in host._radio_favorites.favorites] == ["Second", "First"]
    host._save_radio_favorites.assert_called_once()
    assert "Subscribed to 2 shows" in host._announce.call_args.args[0]


@pytest.mark.parametrize("during_save", [False, True])
def test_unreadable_library_is_not_an_empty_library(picker, monkeypatch, during_save):
    queue, host, action, choose, root = picker
    action()
    if during_save:
        queue.step()
    monkeypatch.setattr(subs, "load_library", Mock(side_effect=OSError("busy")))
    monkeypatch.setattr(subs, "save_library", Mock())
    queue.step()
    subs.save_library.assert_not_called()
    assert choose.call_count == int(during_save)
    assert not host._radio_favorites.favorites
    assert "could not" in host._announce.call_args.args[0]


def test_late_result_cannot_open_another_dialog(picker):
    queue, host, action, choose, root = picker
    action()
    host.frame.IsBeingDeleted = lambda: True
    queue.step()
    choose.assert_not_called()
    assert not queue.work


@pytest.mark.parametrize("persistent", [False, True])
def test_while_saving_reapply_only_once_and_never_claim_false_success(
    picker, monkeypatch, persistent
):
    queue, host, action, choose, root = picker
    attempts = []
    save = subs.save_library

    def raced(data_dir, library):
        attempts.append(data_dir)
        if persistent or len(attempts) == 1:
            other = subs.load_library(data_dir, strict=True)
            name = f"Cast {len(attempts)}"
            other.add_show(
                PodcastShow(id=name, title=name, feed_url=f"https://example.org/{len(attempts)}")
            )
            save(data_dir, other)
        save(data_dir, library)

    monkeypatch.setattr(subs, "save_library", raced)
    action()
    queue.step()
    queue.step()
    assert len(attempts) == 2
    current = [show.title for show in subs.load_library(root, strict=True).shows]
    if persistent:
        assert current == ["Cast 1", "Cast 2"]
        assert "could not be saved" in host._announce.call_args.args[0]
        host._save_radio_favorites.assert_not_called()
        assert not host._radio_favorites.favorites
    else:
        assert current == ["Cast 1", "Second", "First"]
        host._save_radio_favorites.assert_called_once()


def test_unavailable_worker_cannot_fall_back_to_blocking_fetch(picker):
    queue, host, action, choose, root = picker
    host._task_manager = None
    action()
    acb.fetch_acb_media_catalog.assert_not_called()
    choose.assert_not_called()
    assert "could not" in host._announce.call_args.args[0]
