"""The Chapter List's AI verbs (Podcast PR 7): summarise, ask, suggest titles.

Each reads the chapter's *transcript* (the episode's own, or one made for the
chapter) and sends it through Cast's shared AI service, which is behind the AI
help switch and the family agreement; ``source.ai_ask`` is that door and returns
False, having said why, when AI may not run. Results are cached per episode and
chapter, so a second ask sends nothing. Nothing here announces on focus
(GATE-13): every announcement is a progress step or an outcome.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.media.timecode import format_timecode
from quill.core.podcasts import chapter_ai as ai
from quill.core.podcasts import chapter_audio as ca
from quill.core.podcasts import chapter_list as cl

__all__ = ["ask_about", "suggest_titles", "summarise"]


def _cues_for(window: Any, rows: list[cl.ChapterRow]) -> list[Any]:
    """The episode's cues, plus any made for these chapters alone."""
    from quill.ui.podcasts import chapter_list_actions as act

    cues = list(window._source.cues())
    for row in rows:
        if not ca.cues_between(cues, row.start_ms, row.end_ms):
            cues += act._chapter_cues(window, row)
    return cues


def _texts(window: Any, rows: list[cl.ChapterRow], *, stamps: bool = False) -> list[ai.ChapterText]:
    return ai.chapter_texts(rows, _cues_for(window, rows), stamps=stamps)


def _offer_transcript(window: Any, row: cl.ChapterRow) -> None:
    """No words to work from: say so, and offer to make them for this chapter."""
    from quill.ui.podcasts import chapter_list_actions as act

    dialog = wx.MessageDialog(
        window.frame,
        f"{row.title} has no transcript yet, and the AI works from what is said. "
        "Make one now? It stays on this computer and can take a few minutes.",
        "Make a Transcript?",
        wx.YES_NO | wx.YES_DEFAULT,
    )
    try:
        agreed = window._show(dialog, "Make a Transcript?") == wx.ID_YES
    finally:
        dialog.Destroy()
    if agreed:
        act.make_transcript(window, row)
        window._say("Ask again when the transcript is ready.")


def _send(window: Any, prompt: str, on_answer: Any) -> bool:
    ask = window._source.ai_ask
    if ask is None:
        window._say("AI help is not available here.")
        return False
    return bool(ask(prompt, on_answer))


def _show(window: Any, title: str, text: str) -> None:
    show = window._source.show_answer
    if show is not None:
        show(title, text)
    else:
        window._say(text)


def summarise(window: Any, rows: list[cl.ChapterRow]) -> None:
    """A headed outline of the chapters given (all of them for the whole episode)."""
    if not rows:
        return
    texts = _texts(window, rows)
    if not any(t.text for t in texts):
        _offer_transcript(window, rows[0])
        return
    source = window._source
    key = ai.summary_key("summary", rows, source.summary_length())
    cached = ai.load_cached(source.show_id, source.episode_guid, key)
    label = rows[0].title if len(rows) == 1 else f"{len(rows)} chapters"
    title = f"Summary of {label}"
    if cached:
        _show(window, title, cached)
        return

    def done(text: str) -> None:
        ai.save_cached(source.show_id, source.episode_guid, key, text.strip())
        _show(window, title, text.strip())

    prompt = ai.summary_prompt(
        source.podcast_title, source.episode_title, texts, length=source.summary_length()
    )
    _send(window, prompt, done)


def ask_about(window: Any, row: cl.ChapterRow) -> None:
    """A question about one chapter, answered from its words, with times to jump to."""
    texts = _texts(window, [row], stamps=True)
    if not texts[0].text:
        _offer_transcript(window, row)
        return
    dialog = wx.TextEntryDialog(
        window.frame, f"What do you want to know about {row.title}?", "Ask About This Chapter"
    )
    try:
        if window._show(dialog, "Ask About This Chapter") != wx.ID_OK:
            return
        question = dialog.GetValue().strip()
    finally:
        dialog.Destroy()
    if not question:
        return
    source = window._source
    key = ai.summary_key("ask", [row], question)
    cached = ai.load_cached(source.show_id, source.episode_guid, key)

    def done(text: str) -> None:
        if not cached:
            ai.save_cached(source.show_id, source.episode_guid, key, text.strip())
        _show(window, f"{row.title}: {question}", text.strip())
        _offer_jump(window, ai.times_in_answer(text))

    if cached:
        done(cached)
        return
    _send(window, ai.question_prompt(question, texts[0]), done)


def _offer_jump(window: Any, times: list[int]) -> None:
    """When an answer cites times, offer to play from one of them."""
    if not times:
        return
    labels = [format_timecode(ms / 1000) for ms in times]
    dialog = wx.SingleChoiceDialog(  # dialog_button_contract: exempt
        window.frame,
        "The answer points at these times. Play from one?",
        "Jump to a Time",
        labels,
    )
    try:
        if window._show(dialog, "Jump to a Time") == wx.ID_OK:
            window._source.play_from(times[dialog.GetSelection()])
    finally:
        dialog.Destroy()


def suggest_titles(window: Any, rows: list[cl.ChapterRow]) -> None:
    """Suggest titles for "Untitled" chapters. Suggestions only: nothing is renamed."""
    blank = ai.untitled_rows(rows)
    if not blank:
        window._say("Every selected chapter already has a title.")
        return
    texts = [t for t in _texts(window, blank) if t.text]
    if not texts:
        _offer_transcript(window, blank[0])
        return

    def done(text: str) -> None:
        found = ai.parse_suggestions(text, texts)
        if not found:
            window._say("The AI had no title to suggest.")
            return
        body = "\n".join(f"{s.spoken()}" for s in found)
        _show(
            window,
            "Suggested chapter titles",
            "These are suggestions from the AI, not the publisher's titles, "
            "and nothing has been renamed.\n" + body,
        )

    _send(window, ai.titles_prompt(texts), done)
