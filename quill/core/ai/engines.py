"""Build the AI engine registry used for **selection** (Phase 6 UI).

The status-bar cell, the switch hotkey, and the AI Hub's Harnesses tab all need
the same list of engines: the always-present Native harness plus every optional
SDK pack (installed or not). This helper assembles that registry in one place so
those surfaces stay consistent.

It is a *selection* registry: it enumerates engines and reports readiness, but it
does not carry a live model ``Responder`` (running an agent builds its own gateway
in :mod:`quill.ui.agent_editor_host`). Native is therefore registered with a
placeholder responder that raises if anything tries to *run* through this
registry, making the selection-only contract explicit rather than silently wrong.

Building the registry itself is cheap and import-free: it only constructs and
registers each pack. A caller asking a harness whether it is ready
(``is_available()``) is what probes its SDK — first via ``importlib.util.find_spec``,
then (only once a spec is located) a real import, to tell a genuinely usable install
apart from one merely present on disk; see :func:`quill.ai_packs._base.modules_missing`.
"""

from __future__ import annotations

from quill.core.ai.harness import AgentSpec, AIContext, HarnessRegistry
from quill.core.ai.harness.native import NativeHarness

__all__ = ["build_engine_registry"]


def _selection_only(agent: AgentSpec, ctx: AIContext) -> str:
    raise RuntimeError(
        "This engine registry is for selection only; run agents via agent_editor_host."
    )


def build_engine_registry(agent_name: str = "QUILL") -> HarnessRegistry:
    """Return a registry of Native, every optional SDK pack, My ChatGPT plan's task
    engine and Codex, for selection."""
    registry = HarnessRegistry()
    registry.register(NativeHarness(_selection_only))
    # Imported here (not at module load) to keep the dependency direction clean:
    # ai_packs depends on the harness layer, not the other way around.
    from quill.ai_packs import register_all

    register_all(registry, agent_name=agent_name)
    # My ChatGPT plan's tasks: QUILL's own loop, nothing to install; the account
    # is the service's, so this entry is for listing and choosing only.
    from quill.core.ai.harness.chatgpt_tools import ChatGptToolHarness

    registry.register(ChatGptToolHarness(None))
    # Codex is core, not a pack: its engine is the bundled app-server child,
    # with no SDK to install (codex.md 5.2, Phase 4b). It is left out only
    # while its switch is on (#2570, quill.core.ai.codex_pause; off in this version).
    from quill.core.ai.codex_pause import codex_paused

    if not codex_paused():
        from quill.core.ai.harness.codex import CodexHarness

        registry.register(CodexHarness(agent_name=agent_name))
    return registry
