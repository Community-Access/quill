"""F11 in the GitHub Workbench reaches Plain-Language Batch from a typed sentence (PLB)."""

from __future__ import annotations

import pytest

pytest.importorskip("wx")

from quill.ui import command_key_ui  # noqa: E402
from quill.ui.command_key_workbench import workbench_command_key  # noqa: E402
from tests.unit.ui import test_github_workbench_tools as _tools  # noqa: E402

bench = _tools.bench  # the window over a recorded API, shared with the tools tests


@pytest.mark.parametrize(
    "sentence",
    [
        "plain language batch",
        "change many issues in words",
        "do a batch change by sentence",
        "batch in words",
    ],
)
def test_a_github_sentence_in_f11_opens_the_plain_language_batch(
    bench, monkeypatch, sentence: str
) -> None:
    ran: list[str] = []
    monkeypatch.setattr(bench, "run", ran.append)
    monkeypatch.setattr(command_key_ui, "ask_for_command", lambda *_a, **_k: sentence)

    workbench_command_key(bench)

    assert ran == ["github.workbench.plain_batch"]


def test_the_wordpress_sentence_is_not_reached_from_the_github_window(bench, monkeypatch) -> None:
    ran: list[str] = []
    monkeypatch.setattr(bench, "run", ran.append)
    monkeypatch.setattr(
        command_key_ui, "ask_for_command", lambda *_a, **_k: "change many posts in words"
    )

    workbench_command_key(bench)

    assert "wordpress.workbench.plain_batch" not in ran
