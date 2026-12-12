"""Exercise the Radio submission worker and durable queue with synthetic replies."""

import io
import urllib.error
from email.message import Message
from email.utils import formatdate
from unittest.mock import Mock

import pytest

from quill.core.radio import scrobble_http, scrobble_queue, scrobbling
from quill.core.radio.scrobble_http import Reply
from quill.core.radio.scrobble_tracker import Listen

NOW = 1_800_000_000.0


def queued(directory, service):
    queue = scrobble_queue.ScrobbleQueue(directory)
    for n in range(6):
        queue.add(service, Listen("Artist", f"Track {n}", int(NOW) - n))
    return queue


@pytest.mark.parametrize("service", ["listenbrainz", "lastfm", "librefm"])
@pytest.mark.parametrize(
    "reply",
    [
        Reply(403, "unavailable"),
        Reply(408, ""),
        Reply(404, "<html>offline"),
        Reply(400, "<html>login"),
        Reply(422, "{}"),
        Reply(200, "no reply"),
        Reply(200, "[]"),
        Reply(200, '{"message":"maintenance"}'),
        Reply(503, '{"error":6}'),
        Reply(429, '{"error":6}'),
    ],
)
def test_ambiguous_response_retains_every_song_and_uses_one_request(tmp_path, service, reply):
    queue = queued(tmp_path, service)
    before = queue.pending(service)
    fake = Mock(return_value=reply)
    accounts = scrobbling.Accounts(
        listenbrainz_token="test",
        lastfm_session="sample",
        librefm_session="demo",
        api_key="fictional",
        secret="fixture",
    )
    results = scrobbling.submit_due(queue, accounts, now=NOW, post=fake)
    assert [result.kind for _, result in results] == [scrobble_queue.RETRY]
    assert fake.call_count == 1
    assert not queue.has_due(service, now=NOW + 20)
    assert queue.pending(service) == before
    assert scrobble_queue.ScrobbleQueue(tmp_path).pending(service) == before


def test_many_consecutive_refusals_stop_splitting_and_preserve_the_unconfirmed_batch(tmp_path):
    queue = queued(tmp_path, "listenbrainz")
    fake = Mock(return_value=Reply(400, '{"error":"temporarily unavailable"}'))
    accounts = scrobbling.Accounts(listenbrainz_token="fixture")
    results = scrobbling.submit_due(queue, accounts, now=NOW, post=fake)
    assert fake.call_count == 4
    assert results[-1][1].kind == scrobble_queue.RETRY
    assert len(queue.pending("listenbrainz")) == 6
    assert not queue.has_due("listenbrainz", now=NOW + 30)


@pytest.mark.parametrize("delay", ["180", formatdate(NOW + 180, usegmt=True)])
def test_rate_limit_on_the_actual_post_path_sets_the_retry_time(tmp_path, monkeypatch, delay):
    headers = Message()
    headers["Retry-After"] = delay
    response = urllib.error.HTTPError(
        "https://fixture.invalid", 429, "Wait", headers, io.BytesIO(b"")
    )
    post = Mock(side_effect=response)
    monkeypatch.setattr(scrobble_http, "no_downgrade_urlopen", post)
    queue = queued(tmp_path, "listenbrainz")
    accounts = scrobbling.Accounts(listenbrainz_token="fixture")
    scrobbling.submit_due(queue, accounts, now=NOW)
    post.assert_called_once()
    assert not queue.has_due("listenbrainz", now=NOW + 179)
    assert queue.has_due("listenbrainz", now=NOW + 180)
