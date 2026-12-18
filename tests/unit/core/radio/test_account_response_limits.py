"""Offline Radio account lookups. No live account, login flow or outbound request."""

import http.client
import io
import urllib.error
import urllib.request

import pytest

from quill.core import net_read
from quill.core.radio import youtube_account_api, youtube_oauth_api
from quill.core.radio.youtube_oauth import YouTubeOAuthError

READS = [youtube_account_api.my_channel_id, youtube_oauth_api.list_subscriptions]


class Reply(io.BytesIO):
    status = 200


@pytest.mark.parametrize("lookup", READS)
def test_original_request_keeps_auth_local(monkeypatch, lookup):
    requests = []

    def local(request, **kwargs):
        requests.append(request)
        return Reply(b'{"items":[]}')

    monkeypatch.setattr(urllib.request, "urlopen", local)
    assert not lookup("fixture")
    [request] = requests
    assert request.get_header("Authorization") == "Bearer fixture"
    assert "Authorization" in request.unredirected_hdrs
    assert "Authorization" not in request.headers


@pytest.mark.parametrize("lookup", READS)
@pytest.mark.parametrize("failure", [False, True])
@pytest.mark.parametrize("interrupted", [False, True])
def test_limit_and_close_both_paths(monkeypatch, lookup, failure, interrupted):
    sizes = []
    calls = []

    class Limited(Reply):
        def read(self, size=-1):
            sizes.append(size)
            if interrupted:
                raise http.client.IncompleteRead(b"")
            raise net_read.ReplyTooLarge(net_read.MAX_REPLY_BYTES)

    stream = Limited()

    def local(request, **kwargs):
        calls.append(request)
        if failure:
            raise urllib.error.HTTPError(request.full_url, 503, "Unavailable", {}, stream)
        return stream

    monkeypatch.setattr(urllib.request, "urlopen", local)
    with pytest.raises(YouTubeOAuthError):
        lookup("fixture")
    assert stream.closed and len(calls) == 1
    assert sizes == [net_read.MAX_REPLY_BYTES + 1]


@pytest.mark.parametrize("lookup", READS)
def test_unreadable_json_is_not_an_empty_account(monkeypatch, lookup):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_kw: Reply(b"unavailable"))
    with pytest.raises(YouTubeOAuthError, match="unreadable"):
        lookup("fixture")


def test_connect_reports_interrupted_subscription_import_once(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.core.radio import youtube_oauth
    from quill.ui.radio.youtube_oauth_ui import connect_youtube_account

    def interrupted(*args, **kwargs):
        raise http.client.IncompleteRead(b"")

    monkeypatch.setattr(youtube_oauth, "available", lambda: True)
    monkeypatch.setattr(youtube_oauth, "sign_in", lambda **kw: None)
    monkeypatch.setattr(youtube_oauth_api, "get_access_token", lambda **kw: "fixture")
    monkeypatch.setattr(urllib.request, "urlopen", interrupted)
    importer = Mock()
    monkeypatch.setattr(youtube_oauth_api, "import_subscriptions_into_store", importer)
    wx = SimpleNamespace(
        MessageDialog=Mock(),
        OK=1,
        CANCEL=2,
        ICON_INFORMATION=4,
        ID_OK=1,
        CallAfter=lambda fn, *args: fn(*args),
    )
    host = SimpleNamespace(
        _wx=wx,
        frame=object(),
        _show_modal_dialog=lambda *_: wx.ID_OK,
        _task_manager=Mock(),
        _announce=Mock(),
        _refresh_youtube_channels=Mock(),
    )
    connect_youtube_account(host)
    call = host._task_manager.submit.call_args
    name, work = call.args
    with pytest.raises(YouTubeOAuthError) as failure:
        work()
    call.kwargs["on_failure"](name, failure.value)
    host._announce.assert_called_with(
        "[QUILL-RADIO-YTOAUTH-FAILED] "
        "YouTube could not be reached. Check your connection and try again."
    )
    assert host._announce.call_count == 2
    host._refresh_youtube_channels.assert_not_called()
    importer.assert_not_called()
