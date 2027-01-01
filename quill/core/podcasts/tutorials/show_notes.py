"""QUILL Cast, track 3: show notes, and the rest of what a podcast sends.

One lesson of the track in :mod:`.listening_well`, kept here so neither module
outgrows the size limit. The catalogue lists it straight after that module.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="what-the-feed-published",
        title="Show notes, and what else the podcast sent",
        track="listening",
        minutes=6,
        surfaces=("About This Episode", "QUILL Cast"),
        summary=(
            "Read the show notes like a small document and follow a link or a "
            "time in them. You will also copy the notes, see who is on an episode, "
            "read a transcript, and ask AI about notes that run long."
        ),
        steps=(
            Step(
                title="Read the show notes",
                body=(
                    "Wondering what an episode is about before you play it? Its notes "
                    "are one Tab away from the list. Read them with your usual reading "
                    "keys."
                ),
                keys=("Tab", "Alt+N"),
                hear="The notes, from the top.",
            ),
            Step(
                title="Move by heading and by link",
                body=(
                    "H and Shift+H move between headings. Tab and Shift+Tab move from "
                    "link to link, and Enter opens one in your browser. A timestamp "
                    "such as 12:34 is a link too: Enter plays the episode from there."
                ),
                keys=("H", "Shift+H", "Tab", "Enter"),
                hear="Link, and its name; or Timestamp, and a time.",
            ),
            Step(
                title="Copy the notes, or list the links",
                body=(
                    "Copy Notes copies them as plain text and tells you how many "
                    "words. The Applications key on it offers Markdown or formatted "
                    "text too. Links lists every link with where it goes. View in "
                    "Browser shows the notes as the podcast wrote them."
                ),
                keys=("Alt+C", "Alt+K", "Alt+R"),
                hear="How many words it copied, or how many links there are.",
            ),
            Step(
                title="Open About This Episode",
                body=(
                    "Many podcasts send more than a title: who is on it, the best "
                    "moments, podcasts they recommend, a way to support them. Before "
                    "the window opens, Cast sums it up in one line. Ctrl+Tab moves "
                    "between the tabs, and you only get tabs that have something in "
                    "them."
                ),
                keys=("Ctrl+Shift+A", "Ctrl+Tab"),
                hear="Extra details for this episode, then a count of each kind.",
            ),
            Step(
                title="Read the transcript",
                body=(
                    "When a podcast publishes a transcript, Read Transcript on the "
                    "episode's menu opens it in a reader that follows along as the "
                    "episode plays. Arrow to any line and press Enter to hear the "
                    "moment it was spoken."
                ),
                keys=("Shift+F10",),
                hear="The transcript, following along as the episode plays.",
            ),
            Step(
                title="Make a transcript yourself",
                body=(
                    "No transcript? Select the episode and choose Transcribe Episode. "
                    "If it is not downloaded, Cast can offer to download it first. "
                    "Review the options, then start it. A local model keeps the audio "
                    "on this computer."
                ),
                keys=("Alt+Shift+T",),
                hear="The transcription options. Nothing starts until you choose it.",
            ),
            Step(
                title="Ask AI about notes that run long",
                body=(
                    "AI help stays off until you turn it on in Preferences, under The "
                    "window, and nothing is sent until you ask. Once it is on, the AI "
                    "menu has Ask About These Show Notes and the Free AI "
                    "Assistant, which can sum up, explain or shorten them for you."
                ),
                command="tools.hosted_ai_ask_document",
                keys=("Ctrl+Alt+Z", "Ctrl+Alt+G"),
                hear="The privacy agreement the first time; after that, a box for your question.",
            ),
        ),
        closing=(
            "You cannot change show notes, so an AI answer comes with a Copy button "
            "if you want to keep it."
        ),
        then=("how-much-did-i-listen",),
    ),
)
