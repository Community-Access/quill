"""Commands this build holds back cannot be reached in QUILL (2026-12-25).

A feature is *withheld* when the build does not offer it at all: it is locked
off, or unreleased (``FeatureDefinition.released=False``) with no unlock code
and no product grant. GitHub, WordPress and Forms are the case that made this
necessary: they belong to Quill GitHub and QuillPress, which grant them to
themselves, and QUILL ships without them.

Hiding a menu row was never enough, because a command has four other doors: a
key, the Command Palette, a Quillin and a macro. The palette already lists by
feature. This mixin closes the rest in two places:

* the registry's **run gate**, so a withheld command run by id never reaches
  its handler, whoever asked;
* the **command to menu id map**, so the accelerator table carries no key for
  it. A menu id answers its accelerator whether or not a row was appended, and
  most of these rows are bound straight to their handlers, past the run gate.

``tests/unit/ui/test_quill_has_no_pulled_out_features.py`` holds both.
"""

from __future__ import annotations

from typing import Any

from quill.core.features import feature_for_command

__all__ = ["WITHHELD_SENTENCE", "WithheldCommandsMixin"]

#: Said when a withheld command is asked for by id. It names no feature: the
#: caller knows what it asked for, and the answer is the same for all of them.
WITHHELD_SENTENCE = "That command is not part of this version of QUILL."


class WithheldCommandsMixin:
    """The build's own gate, ahead of every other mixin in ``MainFrame``."""

    commands: Any

    def _command_withheld(self, command_id: str) -> bool:
        """Whether *command_id* belongs to a feature this build does not offer."""
        features = getattr(self, "features", None)
        is_withheld = getattr(features, "is_withheld", None)
        if not callable(is_withheld):
            return False
        command = self.commands.get(command_id)
        feature_id = command.feature_id if command is not None else feature_for_command(command_id)
        return bool(is_withheld(feature_id))

    def _command_run_gate(self, command_id: str) -> bool:
        """The registry's dispatch gate: the build first, then the safety locks."""
        host: Any = self
        if self._command_withheld(command_id):
            host._announce(WITHHELD_SENTENCE)
            return False
        return bool(host._command_allowed_by_locks(command_id))

    def _command_reason_probe(self, command_id: str) -> str:
        """Why *command_id* cannot run, or "". Side-effect-free, for the palette."""
        host: Any = self
        if self._command_withheld(command_id):
            return WITHHELD_SENTENCE
        return str(host._command_unavailable_reason(command_id))

    def _command_to_menu_id_map(self) -> dict[str, int]:
        """Every other mixin's rows, less the ones this build holds back."""
        mapping: dict[str, int] = super()._command_to_menu_id_map()  # type: ignore[misc]
        features = getattr(self, "features", None)
        is_withheld = getattr(features, "is_withheld", None)
        if not callable(is_withheld):
            return mapping
        return {
            command_id: menu_id
            for command_id, menu_id in mapping.items()
            if not self._command_withheld(command_id)
        }
