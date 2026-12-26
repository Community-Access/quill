"""Codex is paused in this version while gate G3 is checked (#2570).

Owner decision, 2026-12-25: Codex is not offered anywhere in either editor --
no Choose Your AI row, never Auto's pick, no engine in the AI Hub, no agent
harness -- and someone who had it chosen moves to My ChatGPT plan and hears
one sentence, once. ``tests/conftest.py`` lifts the pause for every other test
(the way the owner's live check does); each test here takes that away.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.ai import codex_pause
from quill.core.ai.app_connections import excluded_connections
from quill.core.ai.connection_caps import AUTO, CHATGPT, CODEX
from quill.core.ai.engines import build_engine_registry
from quill.ui import hosted_ai_copilot_route as route
from quill.ui import hosted_ai_service_support as support
from quill.ui.hosted_ai_service import AiService


@pytest.fixture(autouse=True)
def _inline_call_after(monkeypatch: pytest.MonkeyPatch) -> None:
    """The sentence is said after the current event; here, at once."""
    monkeypatch.setattr(support, "_call_after", lambda func, *args: func(*args))


@pytest.fixture
def paused(monkeypatch: pytest.MonkeyPatch) -> None:
    """The pause as it ships: no live-check switch in the environment."""
    monkeypatch.delenv(codex_pause.LIVE_CHECK_ENV, raising=False)


class _Account:
    def __init__(self) -> None:
        self.signed_in = True
        self.ended_by_openai = False
        self.model = "gpt-6"
        self.slug = "quill"

    def access_token(self) -> str:
        return "this-apps-token"


class _App:
    ai_agent_name = "QUILL"

    def __init__(self, data_dir: Path, connection: str) -> None:
        self.data_dir = data_dir
        self.saves = 0
        self.settings = SimpleNamespace(
            ai_connection=connection,
            ai_own_key_model="",
            ai_own_key_provider="openai",
            ai_copilot_model="",
            ai_codex_model="",
        )

    def save_settings(self) -> None:
        self.saves += 1


def _service(tmp_path: Path, connection: str) -> tuple[AiService, _App, list[str]]:
    app = _App(tmp_path, connection)
    service = AiService(app)
    service._chatgpt = _Account()
    said: list[str] = []
    service.route_announce = said.append
    return service, app, said


def test_codex_ships_paused(paused: None) -> None:
    # The one line that turns Codex back on, and the switch only the live check uses.
    assert codex_pause.CODEX_PAUSED is True
    assert codex_pause.codex_paused() is True
    assert codex_pause.codex_paused({codex_pause.LIVE_CHECK_ENV: "1"}) is False
    assert codex_pause.paused_connections() == frozenset({CODEX})


def test_no_app_offers_codex_while_paused(paused: None) -> None:
    for app in ("quill", "lite", "radio", "studio", ""):
        assert CODEX in excluded_connections(app)


def test_the_ai_hub_lists_no_codex_engine_while_paused(
    paused: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert "codex" not in {h.id for h in build_engine_registry().all()}
    monkeypatch.setenv(codex_pause.LIVE_CHECK_ENV, "1")
    assert "codex" in {h.id for h in build_engine_registry().all()}


def test_choose_your_ai_has_no_codex_row_and_auto_never_picks_it(
    paused: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Even with the engine on disk, a paused Codex is not offered.
    monkeypatch.setattr(route.CopilotRouteMixin, "codex_available", property(lambda _s: True))
    service, _app, _said = _service(tmp_path, CHATGPT)

    facts = service.connection_facts()

    assert CODEX in facts.excluded
    assert not facts.available(CODEX)
    assert CODEX not in {row.connection for row in service.connection_rows()}
    assert service.auto_connection(("agent_tools",)) != CODEX
    assert service.agent_harness(CODEX) is None


def test_a_stored_codex_choice_falls_back_to_the_plan_and_is_said_once(
    paused: None, tmp_path: Path
) -> None:
    service, app, said = _service(tmp_path, CODEX)

    assert service.connection == CHATGPT
    assert app.settings.ai_connection == CHATGPT  # stored, so no later launch repeats it
    assert app.saves == 1
    assert said == [codex_pause.PAUSED_SENTENCE]

    # Read again, and again in a new session on the same settings: nothing more is said.
    assert service.connection == CHATGPT
    again = AiService(app)
    again._chatgpt = _Account()
    again.route_announce = said.append
    assert again.connection == CHATGPT
    assert said == [codex_pause.PAUSED_SENTENCE]


def test_the_sentence_waits_for_an_announcer(paused: None, tmp_path: Path) -> None:
    service, app, said = _service(tmp_path, CODEX)
    service.route_announce = None

    assert service.connection == CHATGPT
    assert app.settings.ai_connection == CHATGPT

    service.route_announce = said.append
    assert service.connection == CHATGPT
    assert said == [codex_pause.PAUSED_SENTENCE]


def test_no_fallback_and_no_sentence_when_codex_is_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(codex_pause.LIVE_CHECK_ENV, "1")
    service, app, said = _service(tmp_path, CODEX)

    assert service.connection == CODEX
    assert app.settings.ai_connection == CODEX
    assert said == []


def test_other_choices_are_left_alone(paused: None, tmp_path: Path) -> None:
    for choice in ("free", CHATGPT, "own_key", AUTO):
        service, app, said = _service(tmp_path, choice)
        assert app.settings.ai_connection == choice
        service.connection  # noqa: B018 - the read is the act under test
        assert app.settings.ai_connection == choice
        assert said == []


def test_the_sentence_says_the_plan_now_runs_their_tasks() -> None:
    # One sentence, said once: the plan answers and runs tasks through QUILL's own loop.
    said = codex_pause.PAUSED_SENTENCE
    assert said == (
        "Codex is paused in this version, so My ChatGPT plan now answers your requests "
        "and runs your tasks."
    )
    assert said.count(".") == 1
