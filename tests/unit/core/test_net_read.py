from __future__ import annotations

import io

import pytest

from quill.core.net_read import ReplyTooLarge, read_capped


def test_reads_a_small_body() -> None:
    assert read_capped(io.BytesIO(b"abc"), 10) == b"abc"


def test_refuses_a_body_over_the_limit() -> None:
    with pytest.raises(ReplyTooLarge):
        read_capped(io.BytesIO(b"x" * 11), 10)


def test_is_a_url_error_so_handlers_catch_it() -> None:
    import urllib.error

    assert issubclass(ReplyTooLarge, urllib.error.URLError)
    assert issubclass(ReplyTooLarge, OSError)


def test_works_with_a_read_that_takes_no_size() -> None:
    class Fake:
        def read(self) -> bytes:
            return b"y" * 20

    with pytest.raises(ReplyTooLarge):
        read_capped(Fake(), 10)
    assert read_capped(Fake(), 100) == b"y" * 20
