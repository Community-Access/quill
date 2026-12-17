"""A queued request belongs to exactly one profile and expires after fifteen minutes."""

import json

import pytest

from quill.core.lineups.handoff import MAX_AGE_SECONDS, read_request, write_request


def test_only_the_receiving_profile_can_consume_its_own_request(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    path = write_request(first, "morning", ["station:news"], now=0)
    assert read_request(path, data_dir=second, now=1) is None
    assert path.is_file()
    request = read_request(path, data_dir=first, now=1)
    assert request is not None and request.tokens == ("station:news",)
    assert not path.exists()
    assert read_request(path, data_dir=first, now=2) is None


def test_only_request_names_are_consumed(tmp_path):
    path = write_request(tmp_path, "morning", ["station:news"])
    temporary = path.rename(path.with_suffix(".tmp"))
    assert read_request(temporary, data_dir=tmp_path) is None
    assert temporary.is_file()


@pytest.mark.parametrize("at", ["unknown", None, {}, True, 1, 10000, float("nan")])
def test_incomplete_or_expired_stamp_is_ignored(tmp_path, at):
    path = write_request(tmp_path, "morning", ["station:news"])
    row = json.loads(path.read_text(encoding="utf-8"))
    row["at"] = at
    path.write_text(json.dumps(row), encoding="utf-8")
    assert read_request(path, data_dir=tmp_path, now=MAX_AGE_SECONDS + 2) is None
    assert not path.exists()
