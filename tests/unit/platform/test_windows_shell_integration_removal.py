"""Removing Windows shell integration cleans up after itself, and only itself (#4704 Row 27).

A fake ``winreg`` stands in for the registry: no real key is touched.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.platform.windows import shell_integration as si


class _FakeWinreg:
    HKEY_CURRENT_USER = "HKCU"
    KEY_READ = 1
    KEY_WRITE = 2
    KEY_SET_VALUE = 4
    REG_SZ = 1
    REG_EXPAND_SZ = 2
    REG_MULTI_SZ = 7
    REG_DWORD = 4
    REG_DWORD_BIG_ENDIAN = 5
    REG_QWORD = 11
    REG_NONE = 0
    REG_BINARY = 3

    def __init__(self, keys: dict[str, dict[str, Any]], stuck: set[str] = frozenset()) -> None:
        self.keys = keys
        self.stuck = set(stuck)
        self.enum_calls = 0

    def _full(self, root: Any, path: str) -> str:
        return path if root == self.HKEY_CURRENT_USER else f"{root.path}\\{path}"

    def OpenKey(self, root: Any, path: str, _reserved: int = 0, _access: int = 0) -> Any:  # noqa: N802
        full = self._full(root, path)
        if full not in self.keys:
            raise FileNotFoundError(full)
        return SimpleNamespace(path=full)

    def CloseKey(self, _key: Any) -> None:  # noqa: N802
        pass

    def EnumKey(self, key: Any, index: int) -> str:  # noqa: N802
        self.enum_calls += 1
        if self.enum_calls > 10_000:
            raise AssertionError("EnumKey loop did not end")
        prefix = key.path + "\\"
        children = sorted({
            k[len(prefix) :].split("\\")[0] for k in self.keys if k.startswith(prefix)
        })
        if index >= len(children):
            raise OSError("no more")
        return children[index]

    def DeleteKey(self, root: Any, path: str) -> None:  # noqa: N802
        full = self._full(root, path)
        if full in self.stuck or any(k.startswith(full + "\\") for k in self.keys):
            raise PermissionError(full)
        del self.keys[full]

    def DeleteValue(self, key: Any, name: str) -> None:  # noqa: N802
        values = self.keys[key.path]
        if name not in values:
            raise FileNotFoundError(name)
        del values[name]


def test_removal_takes_quills_open_with_value_and_leaves_other_programs(monkeypatch) -> None:
    ext = si.TEXT_EXTENSIONS[0]
    open_with = rf"Software\Classes\{ext}\OpenWithProgids"
    fake = _FakeWinreg({open_with: {si.PROGID_TEXT: b"", "OtherApp.Text": b""}})
    monkeypatch.setattr(si, "winreg", fake)
    si.remove_shell_integration()
    assert fake.keys[open_with] == {"OtherApp.Text": b""}


def test_a_child_key_that_cannot_be_deleted_does_not_spin_forever(monkeypatch) -> None:
    root = si.APPLICATION_KEY
    stuck = rf"{root}\shell\locked"
    fake = _FakeWinreg({root: {}, rf"{root}\shell": {}, stuck: {}}, stuck={stuck})
    monkeypatch.setattr(si, "winreg", fake)
    si._delete_tree(fake.HKEY_CURRENT_USER, root)
    assert stuck in fake.keys  # left alone, and the call returned


@pytest.fixture(autouse=True)
def _no_real_registry(monkeypatch) -> None:
    monkeypatch.setattr(si, "_reg_kind", lambda kind: 0)
