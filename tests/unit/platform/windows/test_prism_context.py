"""One Prism Context per process, so no backend outlives its context."""

import types

import pytest

from quill.platform.windows import prism_bridge
from quill.platform.windows.prism_context import shared_prism_context


class _Context:
    def acquire_best(self):
        return types.SimpleNamespace(
            name="OneCore", features=types.SimpleNamespace(is_supported_at_runtime=True)
        )


def test_the_context_is_made_once_and_reused() -> None:
    made = []
    module = types.SimpleNamespace(Context=lambda: made.append(_Context()) or made[-1])
    first = shared_prism_context(module)
    assert shared_prism_context(module) is first
    assert made == [first]


def test_a_failed_context_is_not_remembered() -> None:
    attempts = []

    def flaky():
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("Prism could not be initialized")
        return "context"

    module = types.SimpleNamespace(Context=flaky)
    with pytest.raises(RuntimeError):
        shared_prism_context(module)
    assert shared_prism_context(module) == "context"


def test_every_probe_shares_the_context(monkeypatch: pytest.MonkeyPatch) -> None:
    made = []
    module = types.SimpleNamespace(Context=lambda: made.append(_Context()) or made[-1])
    monkeypatch.setattr(prism_bridge, "_import_prism_module", lambda: module)
    _, first, _ = prism_bridge._probe_prism_backend()
    _, second, _ = prism_bridge._probe_prism_backend()
    assert first is second
    assert len(made) == 1
