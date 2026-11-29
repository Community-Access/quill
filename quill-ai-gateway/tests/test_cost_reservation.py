"""The dollar caps hold (2026-11-28).

The request caps are exact because each is one atomic Redis increment taken
before the request is sent. The two dollar limits were checked against what had
already been *recorded*, so requests admitted just under a ceiling all finished
and carried the month past it: two $0.01 answers passed $0.015 caps. A request
now holds its worst-case cost in Redis (one atomic ``INCRBYFLOAT``) before the
provider is called, and is refused if recorded plus held would pass the cap.
"""

from __future__ import annotations

import pytest
from app.limits import (
    FeatureUnavailable,
    QuotaExceeded,
    _month_key,
    release_cost,
    reserve_cost,
    resolve_limit,
)
from app.models import GatewayConfig, GatewayModel, MonthlyUsageSummary, UsageEvent
from app.openai_client import Completion, OpenAICallError

from tests.conftest import (
    make_user_and_device,
    seed_config_rows,
    seed_default_model,
    seed_feature_flags,
)

_HEADERS = {"Authorization": "Bearer user-token"}
_REQUEST_COST = 0.01


def _set(db, key: str, value: float) -> None:
    row = db.session.get(GatewayConfig, key)
    if row is None:
        db.session.add(GatewayConfig(key=key, value=value, description="test"))
    else:
        row.value = value
    db.session.commit()


@pytest.fixture()
def pricey(app, db):
    """A model priced so one request's worst case, and its actual cost when the
    reply fills the ceiling, is exactly $0.01; both dollar caps are $0.015."""
    seed_default_model(db.session)
    seed_config_rows(db.session)
    seed_feature_flags(db.session)
    user, device = make_user_and_device(db.session, token="user-token")
    max_in = int(resolve_limit(app, "max_input_tokens"))
    max_out = int(resolve_limit(app, "max_output_tokens"))
    model = db.session.query(GatewayModel).one()
    model.input_cost_per_million_usd = (_REQUEST_COST / 2) / max_in * 1e6
    model.output_cost_per_million_usd = (_REQUEST_COST / 2) / max_out * 1e6
    db.session.commit()
    _set(db, "monthly_cost_cap_usd", 0.015)
    _set(db, "global_monthly_budget_usd", 0.015)
    return user, device, max_in, max_out


def _chat(client):
    return client.post(
        "/v1/chat", json={"feature": "summarize", "prompt": "Some text."}, headers=_HEADERS
    )


def test_a_second_request_that_could_pass_the_person_cap_is_refused(
    app, client, db, pricey, monkeypatch
):
    user, _device, max_in, max_out = pricey
    monkeypatch.setattr(
        "app.routes.chat.complete",
        lambda *_a, **_k: Completion(text="Done.", tokens_in=max_in, tokens_out=max_out),
    )
    # Only the person's ceiling is under test here.
    _set(db, "global_monthly_budget_usd", 100.0)

    assert _chat(client).status_code == 200
    second = _chat(client)

    assert second.status_code == 429
    assert second.get_json()["scope"] == "monthly_cost"
    summary = db.session.get(MonthlyUsageSummary, {"user_id": user.id, "year_month": _month_key()})
    assert float(summary.total_cost_usd) <= 0.015
    assert db.session.query(UsageEvent).count() == 1


def test_a_second_request_that_could_pass_the_global_budget_is_refused(
    app, client, db, pricey, monkeypatch
):
    _user, _device, max_in, max_out = pricey
    monkeypatch.setattr(
        "app.routes.chat.complete",
        lambda *_a, **_k: Completion(text="Done.", tokens_in=max_in, tokens_out=max_out),
    )
    _set(db, "monthly_cost_cap_usd", 100.0)

    assert _chat(client).status_code == 200
    second = _chat(client)

    assert second.status_code == 503
    assert second.get_json()["scope"] == "global"
    assert sum(float(e.estimated_cost_usd) for e in db.session.query(UsageEvent)) <= 0.015


def test_requests_in_flight_together_cannot_both_pass_the_cap(app, db, pricey):
    """Two requests admitted before either is answered: the check-then-record
    shape let both through, the held cost lets exactly one."""
    user, _device, _in, _out = pricey
    _set(db, "global_monthly_budget_usd", 100.0)

    first = reserve_cost(app, user, _REQUEST_COST, _REQUEST_COST)
    with pytest.raises(QuotaExceeded) as refused:
        reserve_cost(app, user, _REQUEST_COST, _REQUEST_COST)
    assert refused.value.scope == "monthly_cost"

    release_cost(app, first)
    release_cost(app, first)  # a second release is harmless
    release_cost(app, reserve_cost(app, user, _REQUEST_COST, _REQUEST_COST))


def test_a_refused_reservation_holds_nothing(app, db, pricey):
    user, _device, _in, _out = pricey
    with pytest.raises(FeatureUnavailable):
        reserve_cost(app, user, 0.001, 1.0)  # the global budget cannot fit it
    redis = app.extensions["gateway_redis"]
    assert redis.keys("gwresv:*") == []
    reserve_cost(app, user, 0.001, 0.001)  # the person's share was not left held


def test_a_failed_provider_call_gives_the_held_cost_back(app, client, db, pricey, monkeypatch):
    def broken(*_a, **_k):
        raise OpenAICallError("down")

    monkeypatch.setattr("app.routes.chat.complete", broken)
    assert _chat(client).status_code == 502
    assert app.extensions["gateway_redis"].keys("gwresv:*") == []
    # And the person was not charged a request for it.
    monkeypatch.setattr(
        "app.routes.chat.complete",
        lambda *_a, **_k: Completion(text="Done.", tokens_in=1, tokens_out=1),
    )
    assert _chat(client).status_code == 200
    assert app.extensions["gateway_redis"].keys("gwresv:*") == []
