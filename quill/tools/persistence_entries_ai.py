"""The ChatGPT plan's reviewed persistence sites.

Split from :mod:`quill.tools.persistence_audit` under GATE-11 -- extract, never
rebaseline -- when the local request count (codex.md decision 24) joined the
sign-in state: both are one small file per app in ``<data>/ai``, kept apart
from the refresh token, which goes to the OS credential store.
"""

from __future__ import annotations

from quill.tools.persistence_entries_project import PROJECT_ENTRIES

AI_ENTRIES: dict[str, str] = {
    # Project tasks' recent list, allow list, checkpoints and choices.
    **PROJECT_ENTRIES,
    # The ChatGPT sign-in's non-secret state (<data>/ai/chatgpt.json): the
    # issued client id, the host id, the account label, the chosen model, the
    # web-search switch and whether OpenAI ended the sign-in. Same shape and
    # same reasons as the gateway session; the refresh token goes to the OS
    # store. One file per app since 2026-10-02 (chatgpt-<slug>.json).
    "core/ai/chatgpt_state.py::save_state": "marker",
    # The local ChatGPT request count (<data>/ai/chatgpt-usage-<slug>.json):
    # fourteen days of request and token counts under a version stamp, rebuilt
    # from zero if lost, and never used to infer a limit.
    "core/ai/chatgpt_usage.py::record_request": "cache",
    # What GitHub last said about this app's Copilot (<data>/ai/copilot-<slug>.json):
    # two flags, "ended by GitHub" and "not available for your account", so the
    # Choose Your AI row says them after a restart. No token; a sign-in clears it.
    "core/ai/copilot_state.py::_save": "marker",
    # The last Check AI Description (#2284, <data>/diagnostics/ai-description-
    # check.json): the verdict, the AI and model, and the answer, read only by
    # the diagnostic bundle. Overwritten by every check; lost, a bug report
    # simply has no such section.
    "core/ai/description_check.py::save_result": "cache",
    # The last 20 AI failures and declines (#2612, <data>/diagnostics/ai-recent-
    # failures.json): where, layer, code, sentence and redacted raw words, read
    # only by the diagnostic bundle. A capped log; lost, a bug report simply has
    # no such section, and nothing reads it back as configuration.
    "core/ai/failure_record.py::remember": "cache",
    # Which retired AI models were swapped for which (#4156, <data>/ai_model_
    # replacements.json): provider -> {retired model: its successor}, written
    # when a provider answers a model 404 and read by every app's request path.
    # Lost, the next request meets the 404 once more and finds the successor again.
    "core/ai/model_fallback.py::_record": "cache",
    # Per-app Copilot feature choices. The file carries a schema stamp, but
    # does not yet use the versioned-store migration contract.
    "core/ai/copilot_preferences.py::save_copilot_preferences": "needs-versioning",
    # The family prompt store (codex.md decision 18): the user prompts in
    # <app data>/prompts.json, in the Prompt Library's own shape, every unknown
    # key kept on write -- user-created, additive content. Its sidecar
    # prompts-family.json holds each prompt's `needs` and the migration's
    # done/checked record under a version stamp; lost, it reads as no needs
    # and an unchecked migration, which only delays retiring the old files.
    "core/ai/family_prompts.py::_write_prompts": "content",
    "core/ai/family_prompts.py::_write_meta": "marker",
    # My own key's server address for a custom service or Ollama on this
    # computer (decision 20), assistant-own-key-hosts.json beside the AI Hub's
    # assistant-connection.json: a schema_version envelope and one address per
    # provider, never a key. Lost, each provider reads its default address.
    "core/ai/own_key_providers.py::_write": "versioned",
    # <app data>/assistant-connection-followed.json: the one-time move of the
    # older AI choice into Choose Your AI has happened (2026-11-20).
    "ui/chosen_route_sender.py::migrate_older_choice": "versioned",
    # <app data>/<app>-ai.json: Quill Weather's, Quill Converter's, Quill Media
    # Player's, Quill Inkwell's and QuillBeacon's own Choose Your AI choice and
    # picture consent (codex.md Phase 3), as Studio's studio-ai.json: names and
    # ids only, never a key or a token; no version stamp yet.
    "core/ai/app_ai_settings.py::save_app_ai_settings": "needs-versioning",
    # Native agent look and review-key preference, per window kind. The shared
    # running app store is schema-stamped and preserves newer unknown rows.
    "core/ai/agent_look_preferences.py::save_preference": "versioned",
    # Existing saved writing-session content, not a new task store. Placement
    # edits and claimed snoozes preserve the exact conversation and unknown
    # top-level fields; the additive versioned placement refuses future/corrupt
    # metadata. The ordinary writer retains newer placement under the same lock.
    "core/ai/saved_task_placement.py::save_conversation_payload": "content",
    "core/ai/saved_task_placement.py::edit_placement": "content",
    "core/ai/saved_task_placement.py::take_due_snooze": "content",
    # AI task notifications: one level for each app (Off, only when a task needs me,
    # every finished turn) in one small file. An unknown or missing value reads
    # as Off, the default, so a lost file costs one visit to Preferences.
    "core/ai/task_notify.py::save_level": "marker",
}
