"""WinGet submit asks GitHub for the repository without a trailing slash (#4704 Row 42).

``/repos/o/r/`` answers 404, so ``--submit`` could never read the fork or the
upstream. Pure path building; nothing is submitted.
"""

from __future__ import annotations

from scripts.winget.submit import _api_path


def test_the_repository_itself_has_no_trailing_slash() -> None:
    assert _api_path("microsoft/winget-pkgs", "") == "/repos/microsoft/winget-pkgs"


def test_a_sub_resource_is_joined_once() -> None:
    assert _api_path("o/r", "forks") == "/repos/o/r/forks"
    assert _api_path("o/r", "/pulls") == "/repos/o/r/pulls"
