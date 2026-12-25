"""Is this still the document an AI answer was asked from? (#4705 row 1)

A request takes seconds and the editor stays live while it runs, so by the time
the answer arrives the person may have closed the document, switched to another
tab, or opened a different file in the same window. An answer delivered "at
the cursor" used to go into whatever was in front at that moment. Both editors
now remember where a request was asked from
(:class:`quill.ui.hosted_ai_answers.AnswerOrigin`) and ask this module one
question before writing: is the text in that control still the same document?

Typing while waiting is expected and must not refuse the answer, so "the same
document" is deliberately loose: the two texts are the same when what they
share at the start and at the end covers at least half of the shorter one. One
place edited -- however much was typed there -- always passes; a different file
almost never shares half its length with the one before it.

wx-free and strict-typed.
"""

from __future__ import annotations

__all__ = ["CHANGED", "CLOSED", "ELSEWHERE", "same_document"]

#: Why an answer was not put into the document, said and shown with the answer.
CLOSED = "The document you asked from is closed, so the answer was not put into a document."
ELSEWHERE = (
    "You asked from a different document than the one in front now, so the answer "
    "was not put into this one."
)
CHANGED = "The document is not the one you asked from any more, so the answer was not put into it."

_CHUNK = 65536


def _shared_prefix(left: str, right: str) -> int:
    """How many leading characters *left* and *right* share."""
    limit = min(len(left), len(right))
    done = 0
    while done < limit:
        step = min(_CHUNK, limit - done)
        if left[done : done + step] == right[done : done + step]:
            done += step
            continue
        while step > 1:  # the difference is in this chunk: halve down to it
            half = step // 2
            if left[done : done + half] == right[done : done + half]:
                done += half
                step -= half
            else:
                step = half
        if left[done] == right[done]:
            done += 1
        break
    return done


def same_document(before: str, after: str) -> bool:
    """Whether *after* is *before* with edits, rather than another document."""
    if before == after:
        return True
    shorter = min(len(before), len(after))
    if shorter == 0:
        # An empty document that was typed into is the same one; a document
        # that was emptied (New, or everything deleted) is not somewhere to
        # put an answer about what used to be there.
        return not before
    prefix = _shared_prefix(before, after)
    suffix = _shared_prefix(before[prefix:][::-1], after[prefix:][::-1])
    return (prefix + suffix) * 2 >= shorter
