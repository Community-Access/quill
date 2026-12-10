# Screen-reader sign-off: Quill Weather 3.0.2 (build 1)

Result: pass

Tester: Jeff Bishop (owner approval)

Screen readers: JAWS and NVDA (on 3.0.1 build 2; no new screen-reader pass on 3.0.2)

Date: 2026-12-10

## Notes

The owner approved immediate Stable release of the signed 3.0.2 build 1
without a new screen-reader pass. 3.0.2 changes how AI requests pick a model
when a provider retires one (issue #4156: a Google Gemini key refused for new
accounts), explains OpenRouter's BYOK-only refusal in one sentence, and lists
only the AI Weather can use in Choose Your AI. No window, control, key or
announcement in Weather's own interface changed; the screen-reader behaviour
tested on 3.0.1 build 2 with JAWS and NVDA carries over. The model fallback
and the OpenRouter sentence are covered by tests/unit/core/ai/test_model_fallback.py.
