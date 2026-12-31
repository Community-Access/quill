"""Directory refresh uses only the four fixed endpoints, never receiver URLs."""

from quill.core.radio.receivers import ReceiverType
from quill.io import radio_receivers as rr


def test_refresh_keeps_independent_result_and_reports_failure(monkeypatch):
    urls = []

    def get(url):
        urls.append(url)
        if url == rr.UBER_URL:
            return {"instances": [{"name": "Uber", "public_url": "https://uber.example.org"}]}
        if url == rr.PHANTOM_URL:
            raise ValueError("malformed reply")
        if url == rr.FMDX_URL:
            return {"dataset": [{"status": 1, "name": "FM", "url": "https://fm.example.org"}]}
        if url == rr.KIWI_URL:
            return {"schema": 1, "receivers": []}
        raise AssertionError("unexpected outbound URL")

    monkeypatch.setattr(rr, "_get_json", get)
    cache, rows = rr.fetch_receivers()
    assert urls == [rr.FMDX_URL, rr.KIWI_URL, rr.UBER_URL, rr.PHANTOM_URL]
    assert {r.receiver_type for r in rows} == {ReceiverType.FM_DX, ReceiverType.UBER_SDR}
    assert cache.failed_sources == ("PhantomSDR",)
