"""#4694 row 32: a synced or edited resume record is checked before it is
stored or allowed to win, so junk from another device never replaces a good
place on this one.
"""

from __future__ import annotations

import pytest

from quill.core.radio.resume import ResumeStore, merge_resume_points, stream_identity

URL = "https://a.example/book.mp3"


@pytest.fixture
def store(tmp_path) -> ResumeStore:
    return ResumeStore(tmp_path)


@pytest.mark.parametrize(
    "junk",
    [
        {"position_ms": "abc", "url": URL},
        {"position_ms": None, "saved_at": 9e18},
        {"position_ms": 10, "url": URL},  # before the first place worth keeping
        {"position_ms": 1e999},
    ],
)
def test_a_junk_synced_record_does_not_replace_a_good_place(store, junk) -> None:
    store.remember(URL, 600_000, label="The Moonstone")
    store.put_record(stream_identity(URL), junk)
    point = store.position_for(URL)
    assert point is not None and point.position_ms == 600_000
    assert point.label == "The Moonstone"


def test_a_stored_synced_record_has_typed_fields(store) -> None:
    key = stream_identity(URL)
    store.put_record(
        key,
        {
            "position_ms": "90000",
            "duration_ms": "long",
            "saved_at": "soon",
            "label": {"not": "text"},
            "url": f"  {URL} ",
        },
    )
    assert store.get_record(key) == {
        "position_ms": 90_000,
        "duration_ms": 0,
        "saved_at": 0.0,
        "label": "",
        "url": URL,
    }
    # ...and the eviction that sorts by saved_at never trips on it.
    for n in range(3):
        store.remember(f"https://a.example/{n}.mp3", 90_000)


def test_a_junk_remote_with_a_newer_saved_at_does_not_win_the_merge() -> None:
    local = {"position_ms": 600_000, "saved_at": 10.0, "label": "Book", "url": URL}
    remote = {"position_ms": "abc", "saved_at": 99.0, "url": URL}
    merged, conflicts = merge_resume_points(local, remote)
    assert merged["position_ms"] == 600_000 and conflicts == []


def test_a_junk_local_row_loses_to_a_usable_remote() -> None:
    merged, conflicts = merge_resume_points(
        {"position_ms": [1], "saved_at": 99.0}, {"position_ms": 90_000, "saved_at": 1.0}
    )
    assert merged["position_ms"] == 90_000 and conflicts == []


def test_merge_tolerates_a_record_that_is_not_a_dict() -> None:
    merged, conflicts = merge_resume_points(
        {"position_ms": 90_000, "saved_at": 1.0},
        "junk",  # type: ignore[arg-type]
    )
    assert merged["position_ms"] == 90_000 and conflicts == []
