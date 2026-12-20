"""A Scribe result that is still opening (#4706 row 24).

``ScribeHost.scribe_open_result`` returns what to say about an output it
opened ("The accessible HTML is open in a new tab"), or ``""``. When opening
means reading the file first -- QUILL converting the accessible HTML or a Word
or EPUB import into a readable document -- the read runs on the controller's
task pool, never the UI thread, and the host returns an :class:`OpenPending`
instead. It is finished once, on the UI thread, with the phrase (``""`` when
nothing opened) and, on failure, the one sentence that says why; the
controller says the result then (``ScribeEventsMixin.open_job_result``).

wx-free.
"""

from __future__ import annotations

from collections.abc import Callable

Finished = Callable[[str, str], None]


class OpenPending:
    """An open that finishes later with ``(phrase, problem)``."""

    def __init__(self) -> None:
        self._waiting: list[Finished] = []
        self._result: tuple[str, str] | None = None

    @property
    def finished(self) -> bool:
        return self._result is not None

    def when_done(self, callback: Finished) -> None:
        """Call *callback* with the outcome: now if it is known, else when it is."""
        if self._result is not None:
            callback(*self._result)
        else:
            self._waiting.append(callback)

    def finish(self, phrase: str, problem: str = "") -> None:
        """The outcome; a second finish is ignored."""
        if self._result is not None:
            return
        self._result = (phrase, problem)
        waiting, self._waiting = self._waiting, []
        for callback in waiting:
            callback(phrase, problem)

    def then(self, phrase_for: Callable[[str], str]) -> OpenPending:
        """A pending open whose phrase is *phrase_for* this one's (when it opened)."""
        mapped = OpenPending()
        self.when_done(
            lambda phrase, problem: mapped.finish(phrase_for(phrase) if phrase else "", problem)
        )
        return mapped


__all__ = ["OpenPending"]
