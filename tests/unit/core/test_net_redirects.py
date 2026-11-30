"""Redirects may not downgrade or leave http(s) (family #3845)."""

from __future__ import annotations


def test_no_downgrade_refuses_https_to_http_redirect() -> None:
    import io
    import urllib.error
    import urllib.request

    from quill.core.safe_redirect import _StayOnHttps

    handler = _StayOnHttps()
    request = urllib.request.Request("https://example.com/a")
    headers = {"Location": "http://example.com/b"}
    try:
        handler.redirect_request(
            request, io.BytesIO(b""), 302, "Found", headers, "http://example.com/b"
        )
    except urllib.error.HTTPError as error:
        assert error.code == 302
    else:
        raise AssertionError("an https to http redirect must be refused")
    for target in ("file:///c:/x", "ftp://example.com/x"):
        try:
            handler.redirect_request(request, io.BytesIO(b""), 302, "Found", headers, target)
        except urllib.error.HTTPError:
            continue
        raise AssertionError(target)
    followed = handler.redirect_request(
        request, io.BytesIO(b""), 302, "Found", headers, "https://example.org/c"
    )
    assert followed is not None
