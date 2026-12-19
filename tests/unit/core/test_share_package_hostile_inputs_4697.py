"""#4697 row 14: an unreadable schema_version is the documented PackageError."""

from __future__ import annotations

import pytest

from quill.core.share_package import (
    KIND_BACKUP,
    SCHEMA_VERSION,
    PackageError,
    read_package,
)


def _package(schema_version: object) -> dict[str, object]:
    return {
        "manifest": {"schema_version": schema_version, "kind": KIND_BACKUP},
        "sections": {},
    }


@pytest.mark.parametrize(
    "schema_version",
    [[1], {"v": 1}, float("inf"), float("nan"), "abc", None, 10**500],
    ids=["list", "dict", "inf", "nan", "text", "none", "huge"],
)
def test_unreadable_schema_version_is_a_package_error(schema_version: object) -> None:
    with pytest.raises(PackageError, match="schema version"):
        read_package(_package(schema_version))


def test_supported_schema_version_still_reads() -> None:
    assert read_package(_package(SCHEMA_VERSION)).kind == KIND_BACKUP
    assert read_package(_package(str(SCHEMA_VERSION))).kind == KIND_BACKUP
