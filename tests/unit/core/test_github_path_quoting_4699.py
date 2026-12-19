"""#4699 D109 and D110: GitHub paths built from names are encoded exactly once.

A branch called ``release 2.0`` or ``fix#12``, or an environment called
``Staging EU``, is one path piece. Sent raw, the space breaks the address and
``#`` cuts the rest off as a fragment; encoded twice, ``%20`` becomes
``%2520`` and names something else. Each name must reach GitHub encoded once.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github.across_fleet import read_fleet
from quill.core.github.sheets_deploy import _compose_environment


class RecordingApi:
    def __init__(self, branch: str) -> None:
        self.branch = branch
        self.paths: list[str] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> Any:
        self.paths.append(path)
        if path == "/repos/a/one":
            data: Any = {"default_branch": self.branch}
        elif path.startswith("/repos/a/one/commits/") and path.endswith("/status"):
            data = {"state": "success", "total_count": 1}
        elif path.startswith("/repos/a/one/commits/"):
            data = {"sha": "abc1234def", "commit": {"committer": {"date": "2026-12-01"}}}
        elif path.endswith("/releases/latest"):
            data = {"tag_name": "1.0"}
        else:
            data = []
        return SimpleNamespace(status=200, data=data, headers={})


@pytest.mark.parametrize(
    ("branch", "expected"),
    [
        ("release 2.0", "/repos/a/one/commits/release%202.0"),
        ("fix#12", "/repos/a/one/commits/fix%2312"),
        ("feature/a+b", "/repos/a/one/commits/feature/a%2Bb"),
        ("50%-off", "/repos/a/one/commits/50%25-off"),
        ("ask?why", "/repos/a/one/commits/ask%3Fwhy"),
    ],
)
def test_fleet_reads_the_default_branch_by_its_exact_name(branch: str, expected: str) -> None:
    api = RecordingApi(branch)
    (row,) = read_fleet(api, ["a/one"], read_at="now")
    assert not row.failed, row.error
    assert expected in api.paths
    assert all(" " not in path and "#" not in path for path in api.paths)


def test_fleet_refuses_a_branch_name_that_would_climb_out_of_the_path() -> None:
    api = RecordingApi("../../../user")
    (row,) = read_fleet(api, ["a/one"], read_at="now")
    assert row.failed
    assert not any(".." in path for path in api.paths)


def test_environment_save_targets_the_environment_with_spaces_in_its_name() -> None:
    ident = {"repo": "a/one", "name": "Staging EU #2"}
    ((method, path, _body),) = _compose_environment(ident, {"wait_timer": 5})
    assert method == "PUT"
    assert path == "/repos/a/one/environments/Staging%20EU%20%232"


def test_environment_save_refuses_a_name_that_is_a_path() -> None:
    with pytest.raises(ValueError):
        _compose_environment({"repo": "a/one", "name": "../../hooks"}, {"wait_timer": 5})
