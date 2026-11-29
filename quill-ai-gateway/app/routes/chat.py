"""The one real inference endpoint: ``POST /v1/chat`` (PRD §24).

Every feature (summarize, rewrite, proofread, explain, document Q&A, general
questions, conversations) is the same route with a different ``feature`` value
-- the fixed server-side prompt template for that feature (``app/prompts.py``)
is what actually varies, never a client-supplied system prompt. A conversation
also sends its history, which is validated and trimmed here and formatted by
``app/prompts.py``; it never carries instructions.

This module is deliberately thin: it is the glue between ``app/limits.py``
(quota, size and refunds), ``app/model_registry.py`` (which model),
``app/prompts.py`` (what to ask, and how hard the model may think) and
``app/openai_client.py`` (the one real network call). Read those modules for
*why* each step exists; this file is the order they run in.

One rule is worth stating before the code, because it shapes every failure path
below. **Nobody is charged for a request that did not happen.** The rate-limit
counters are incremented by the gate in step 1, before the size check, before a
model is resolved and before anything is sent -- that ordering is deliberate
(see :func:`app.limits.refund_request`) and it means every later failure has
already taken one of the user's hundred requests. So every one of them refunds
it, and only then says so. The user cannot see the counter, so the claim and the
refund have to be the same commit.

**Web search** (``feature == "web_search"``, 2026-10-15) is the same route and
the same gate -- its flag ships off, and its monthly share is the feature cap
``app/limits.py::WEB_SEARCH_MONTHLY_CAP`` -- with two differences, both in step
4: the call goes to :func:`app.openai_client.search` with the search model, and
its per-search charge is added to the cost the global budget sees.
"""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from app.auth import client_ip, require_auth
from app.limits import (
    WEB_SEARCH_CALL_COST_USD,
    FeatureUnavailable,
    QuotaExceeded,
    RequestTooLarge,
    check_network_budget,
    check_request_allowed,
    clean_history,
    fit_history,
    record_usage,
    refund_network_request,
    refund_request,
    reject_if_too_large,
    release_cost,
    remaining_quota,
    reserve_cost,
    resolve_limit,
)
from app.model_registry import NoDefaultModel, resolve_default_model
from app.openai_client import OpenAICallError, complete, search
from app.prompts import (
    FEATURES,
    LANGUAGES,
    LONG_ANSWER_FEATURES,
    build_prompt,
    reasoning_effort_for,
)

bp = Blueprint("chat", __name__)


@bp.teardown_request
def _release_held_cost(_exc):
    """Give the request's reserved worst-case cost back, whatever happened."""
    release_cost(current_app, g.pop("cost_reservation", None))


_NOTHING_USED = "Nothing was sent and nothing was used."


@bp.post("/v1/chat")
@require_auth
def chat():
    body = request.get_json(silent=True) or {}
    feature = body.get("feature", "")
    prompt = body.get("prompt", "")
    chunks = body.get("chunks") or []
    # Only a conversation carries history; every other feature ignores it, so
    # a client cannot make a summary longer by attaching one.
    history = clean_history(body.get("history")) if feature == "chat" else []
    # Only Translate takes a language, and only one from the fixed list: it is
    # the one value a client fills into a template.
    language = body.get("language") or "English"

    if feature not in FEATURES:
        return (
            jsonify({
                "status": "rejected",
                "reason": "unknown_feature",
                "message": f"Unknown feature: {feature!r}.",
            }),
            400,
        )
    if feature == "translate" and language not in LANGUAGES:
        return (
            jsonify({
                "status": "rejected",
                "reason": "unknown_language",
                "message": "That language is not one Translate offers.",
            }),
            400,
        )
    if history is None:
        return (
            jsonify({
                "status": "rejected",
                "reason": "bad_history",
                "message": "The conversation history was not in a form the service accepts.",
            }),
            400,
        )
    if not prompt or not isinstance(prompt, str):
        return (
            jsonify({
                "status": "rejected",
                "reason": "empty_prompt",
                "message": "No prompt was provided.",
            }),
            400,
        )

    # 1. Quota / feature-flag / status gate (PRD §8) -- cheapest checks first,
    #    entirely before any tokenizing or model call. This is the step that
    #    charges; everything after it may have to give the charge back.
    try:
        check_request_allowed(current_app, g.user, g.device, feature)
        # One shared ceiling for everybody behind one address. Per-user caps
        # cannot bound a person who can mint users; this can.
        check_network_budget(current_app, client_ip())
    except FeatureUnavailable as exc:
        return jsonify({"status": "unavailable", "scope": exc.scope, "message": exc.message}), 503
    except QuotaExceeded as exc:
        return (
            jsonify({
                "status": "quota_exceeded",
                "scope": exc.scope,
                "reset_at": exc.reset_at.isoformat() if exc.reset_at else None,
                "message": exc.message,
            }),
            429,
        )

    # 2. Large-document safeguards (PRD §14.1, layers 2 and 3) -- a real,
    #    server-side, tokenized size check, independent of any client-side
    #    pre-check the caller may or may not have done. Nothing has been sent
    #    upstream yet, so this costs no money -- but it has already cost the
    #    user a counted request, which is what the refund undoes.
    try:
        reject_if_too_large(current_app, prompt, chunks)
    except RequestTooLarge as exc:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        return (
            jsonify({
                "status": "rejected",
                "reason": exc.reason,
                "message": f"{exc.message} {_NOTHING_USED}",
                "max_input_tokens": exc.max_value,
                "tokens_counted": exc.actual_value,
            }),
            422,
        )

    # 2a. A conversation's history fills whatever room the message and any
    #     excerpts left under the same ceiling, oldest turns dropped first
    #     (app/limits.py::fit_history). Trimming, never refusing: the message
    #     itself already fitted, and a conversation that has run long should
    #     lose its opening, not stop working.
    history_dropped = 0
    if history:
        history, history_dropped = fit_history(current_app, prompt, chunks, history)

    # 3. Resolve the active model (admin-configured, never client-chosen).
    try:
        model = resolve_default_model()
    except NoDefaultModel:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        current_app.logger.error(
            "No enabled model is marked default -- every /v1/chat request is failing. "
            "Set one on the Models page."
        )
        return (
            jsonify({
                "status": "unavailable",
                "scope": "global",
                "message": "Hosted AI is paused for everyone right now while we look "
                "into something — check quillforall.org/status, or use your own "
                f"API key in the meantime. {_NOTHING_USED}",
            }),
            503,
        )

    # 4. Build the fixed-template prompt and make the one real call.
    full_prompt = build_prompt(feature, prompt, chunks, history, language)
    # The features whose answer may be long have the longer ceiling
    # (app/prompts.py::LONG_ANSWER_FEATURES says why); every other feature
    # shares the ordinary one.
    output_key = "max_ask_output_tokens" if feature in LONG_ANSWER_FEATURES else "max_output_tokens"
    max_output_tokens = int(resolve_limit(current_app, output_key))

    # A web search goes to the search model through its own call, and carries
    # the provider's per-search charge on top of its tokens. Everything below
    # treats it like any other request.
    searching = feature == "web_search"
    used_model = current_app.config["OPENAI_SEARCH_MODEL"] if searching else model.model_id
    search_fee = WEB_SEARCH_CALL_COST_USD if searching else 0.0

    # 4-. Hold this request's worst-case cost against the two dollar limits
    #     before sending it (app/limits.py::reserve_cost), the same way the
    #     request caps are taken before sending. Released when the request ends,
    #     by the teardown below, however it ends.
    token_ceiling = model.estimate_cost_usd(
        int(resolve_limit(current_app, "max_input_tokens")), max_output_tokens
    )
    try:
        g.cost_reservation = reserve_cost(
            current_app, g.user, token_ceiling, token_ceiling + search_fee
        )
    except FeatureUnavailable as exc:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        return jsonify({"status": "unavailable", "scope": exc.scope, "message": exc.message}), 503
    except QuotaExceeded as exc:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        return (
            jsonify({
                "status": "quota_exceeded",
                "scope": exc.scope,
                "reset_at": exc.reset_at.isoformat() if exc.reset_at else None,
                "message": exc.message,
            }),
            429,
        )

    try:
        if searching:
            completion = search(current_app, used_model, full_prompt, max_output_tokens)
        else:
            completion = complete(
                current_app,
                model.model_id,
                full_prompt,
                max_output_tokens,
                reasoning_effort_for(feature),
            )
    except OpenAICallError:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        current_app.logger.exception("OpenAI call failed for feature=%s", feature)
        return (
            jsonify({
                "status": "error",
                "message": "The AI service is having trouble right now — please try "
                "again in a moment, or use your own API key. Nothing was used.",
            }),
            502,
        )

    # 4a. An answer that is not an answer.
    #
    #     Reasoning tokens are drawn from the same budget as the reply and are
    #     billed at the output rate, so a model left thinking too hard can spend
    #     the whole allowance and return an empty string. The user experiences
    #     that as "QUILL's AI is broken"; charging them for it as well is the
    #     shape of bug nobody files and everybody abandons the feature over.
    #
    #     The provider still billed *us* for those tokens, so the usage event is
    #     written with the real cost -- the global budget must see money that was
    #     really spent. Only the user's own counters are given back.
    if completion.is_empty:
        refund_request(current_app, g.user, g.device, feature)
        refund_network_request(current_app, client_ip())
        record_usage(
            current_app,
            g.user,
            g.device,
            feature,
            used_model,
            completion.tokens_in,
            completion.tokens_out,
            model.estimate_cost_usd(completion.tokens_in, completion.tokens_out) + search_fee,
            status="throttled",
            abuse_flag=None,
            reasoning_tokens=completion.reasoning_tokens,
            user_cost_usd=(
                model.estimate_cost_usd(completion.tokens_in, completion.tokens_out)
                if searching
                else None
            ),
        )
        if completion.spent_everything_thinking:
            current_app.logger.error(
                "Model %s returned an empty answer after %d reasoning tokens for "
                "feature=%s. Lower the effort in app/prompts.py::REASONING_EFFORT, "
                "or raise max_output_tokens.",
                model.model_id,
                completion.reasoning_tokens,
                feature,
            )
        return (
            jsonify({
                "status": "error",
                "message": "The AI service returned an empty answer — please try "
                "again. Nothing was used.",
            }),
            502,
        )

    # 5. Record usage (this is what makes the quota checks above mean anything
    #    on the *next* request) and return the result plus a fresh quota
    #    snapshot for the client's status display.
    token_cost = model.estimate_cost_usd(completion.tokens_in, completion.tokens_out)
    record_usage(
        current_app,
        g.user,
        g.device,
        feature,
        used_model,
        completion.tokens_in,
        completion.tokens_out,
        token_cost + search_fee,
        status="allowed",
        abuse_flag=None,
        reasoning_tokens=completion.reasoning_tokens,
        # The search charge is bounded by the search cap, not the person's
        # monthly cost ceiling (app/limits.py::WEB_SEARCH_CALL_COST_USD).
        user_cost_usd=token_cost if searching else None,
    )
    quota = remaining_quota(current_app, g.user)

    return (
        jsonify({
            "status": "allowed",
            "text": completion.text,
            "tokens_in": completion.tokens_in,
            "tokens_out": completion.tokens_out,
            "history_dropped": history_dropped,
            "remaining_quota": {
                "monthly": max(0, quota.monthly_cap - quota.monthly_used),
                "daily": max(0, quota.daily_cap - quota.daily_used),
                "hourly": max(0, quota.hourly_cap - quota.hourly_used),
            },
        }),
        200,
    )
