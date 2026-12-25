"""One read of the connection stores per AI menu build (#4702 C106).

Every gated row of an AI menu asks the service whether the connection in use
can do what the row needs, and each answer used to open the ChatGPT, Copilot
and own-key stores again. Both editors and every app build their rows through
``_ai_gated_label``, so the hold lives there and in the one shared service.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.ai import own_key
from quill.ui.hosted_ai_choose_commands import ChooseAiMixin
from quill.ui.hosted_ai_service import AiService


class _App:
    ai_agent_name = "QUILL Lite"

    def __init__(self, data_dir) -> None:
        self.data_dir = data_dir
        self.settings = SimpleNamespace(ai_own_key_model="gpt-own", ai_connection="chatgpt")

    def feature_enabled(self, _name: str) -> bool:
        return True


class _Account:
    model = "gpt-6"
    web_search = False
    agent_name = "QUILL Lite"
    ended_by_openai = False

    def __init__(self) -> None:
        self.reads = 0
        self.answer = True

    @property
    def signed_in(self) -> bool:
        self.reads += 1
        return self.answer


class _Host(ChooseAiMixin):
    def __init__(self, app, service) -> None:
        self._app = app
        self._service = service

    def _ai_host(self):
        return self._app

    def _ai_service(self):
        return self._service


@pytest.fixture
def rig(tmp_path, monkeypatch):
    app = _App(tmp_path)
    service = AiService(app)
    monkeypatch.setattr(own_key, "has_own_key", lambda *_a: False)
    account = _Account()
    monkeypatch.setattr(service, "_chatgpt", account, raising=False)
    engine_reads: list[int] = []

    def engine_facts() -> dict[str, bool]:
        engine_reads.append(1)
        return {}

    monkeypatch.setattr(service, "_engine_facts", engine_facts)
    later: list = []
    import wx

    monkeypatch.setattr(wx, "CallAfter", lambda func, *args: later.append((func, args)))
    return SimpleNamespace(
        app=app,
        service=service,
        account=account,
        engine_reads=engine_reads,
        later=later,
        host=_Host(app, service),
    )


_ROWS = ("cmd_ai_image", "cmd_ai_assistant", "cmd_ai_image", "cmd_ai_image", "cmd_ai_image")


def _build_menu(rig) -> list[str]:
    return [rig.host._ai_gated_label(handler, "Row") for handler in _ROWS]


def _idle(rig) -> None:
    pending, rig.later[:] = list(rig.later), []
    for func, args in pending:
        func(*args)


def test_one_menu_build_reads_the_stores_once(rig) -> None:
    _build_menu(rig)

    assert len(rig.engine_reads) == 1
    assert rig.account.reads <= 2  # the facts' one read, not one per row
    assert len(rig.later) == 1  # one release, scheduled by the row that started it


def test_the_next_menu_build_reads_again_and_sees_a_sign_out(rig) -> None:
    first = _build_menu(rig)
    _idle(rig)
    rig.account.answer = False  # signed out between two menu builds

    second = _build_menu(rig)

    assert len(rig.engine_reads) == 2
    assert first != second or rig.service.connection_in_use == ""
    assert rig.service.connection_in_use == ""


def test_a_changed_choice_is_seen_inside_the_same_build(rig) -> None:
    _build_menu(rig)
    assert rig.service.connection_in_use == "chatgpt"

    rig.app.settings.ai_connection = "free"  # a preference change, before any idle

    assert rig.service.connection_facts().stored == "free"


def test_a_request_never_uses_the_held_read(rig) -> None:
    _build_menu(rig)
    rig.account.answer = False  # signed out, and the window has not been idle since
    said: list[str] = []

    route = rig.service.request_connection((), said.append)

    assert route == ""
    assert said, "the request read the sign-out the held menu read did not have"


def test_a_held_read_does_not_outlive_a_second(rig, monkeypatch) -> None:
    import quill.ui.hosted_ai_connection_route as route

    now = [100.0]
    monkeypatch.setattr(route.time, "monotonic", lambda: now[0])
    _build_menu(rig)  # no idle ever arrives
    now[0] += 5.0

    _build_menu(rig)

    assert len(rig.engine_reads) == 2


def test_without_the_hold_each_question_reads_afresh(rig) -> None:
    rig.service.needs_label("pictures")
    rig.service.needs_label("pictures")

    assert len(rig.engine_reads) >= 2  # callers outside a menu build are unchanged
