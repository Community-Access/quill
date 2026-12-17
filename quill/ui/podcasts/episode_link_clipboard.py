"""Copy an exact Cast episode identity; never copy an unvalidated media URL."""

from collections.abc import Callable

from quill.core.podcasts.cast_episode_links import make_link


def copy_episode_link(
    country: str, show_id: str, episode_id: str, *, say: Callable[[str], None]
) -> None:
    from quill.ui.say_commands import set_clipboard_text

    link = make_link(country, show_id, episode_id)
    if not link:
        say("A QUILL Cast link is not available for this episode.")
    elif set_clipboard_text(link):
        say("QUILL Cast episode link copied.")
    else:
        say("The episode link could not be copied.")
