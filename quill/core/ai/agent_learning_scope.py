"""Synthetic learning playback belongs to the exact open learning context."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, eq=False)
class LearningScope:
    window: Any
    view: Any
    model: Any
    voice: Any
    hooks: Any
    owner: Any
    settings: Any
    look: Any

    @classmethod
    def capture(cls, view: Any, hooks: Any) -> LearningScope:
        return cls(
            view.window,
            view,
            view.model,
            view._voice,
            hooks,
            hooks.owner,
            hooks.settings,
            view.look,
        )

    def current(
        self, *, live: Callable[[Any, Any], bool], presenting: Callable[[Any], bool]
    ) -> bool:
        try:
            return bool(
                self.view is not None
                and live(self.window, self.view)
                and not presenting(self.window)
                and self.view.window is self.window
                and self.view.model is self.model
                and self.view._voice is self.voice
                and not self.voice.closed
                and self.voice.hooks is self.hooks
                and self.hooks.owner is self.owner
                and self.hooks.settings is self.settings
                and (self.owner is None or self.owner.settings is self.settings)
                and self.view.look == self.look
                and getattr(self.window, "_views", None) is self.view
            )
        except (AttributeError, RuntimeError):
            return False
