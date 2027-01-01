"""Where Cast opens: the Simple profile's rule, and whose choice wins."""

from __future__ import annotations

import pytest

from quill.core.podcasts import interface_profiles as profiles
from quill.core.podcasts import launch_place, settings_catalog
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import LEVEL_GLOBAL
from quill.core.podcasts.subscriptions import PodcastLibrary

RULE = launch_place.INBOX_THEN_QUEUE


@pytest.mark.parametrize(
    ("full", "queued", "lands"),
    [
        ({"inbox", "continue_listening"}, True, "inbox"),
        ({"continue_listening"}, True, "queue"),
        ({"continue_listening"}, False, "continue_listening"),
        (set(), False, "podcasts"),
    ],
)
def test_the_rule_tries_each_place_in_turn(full: set[str], queued: bool, lands: str) -> None:
    library = PodcastLibrary()
    if queued:
        library.queue_episode("s", "e", "test")
    assert launch_place.landing(RULE, library, full.__contains__) == lands


def test_the_shipped_rule_still_skips_the_queue() -> None:
    library = PodcastLibrary()
    library.queue_episode("s", "e", "test")
    assert launch_place.landing("", library, lambda _place: False) == "podcasts"
    assert launch_place.landing("downloads", library, lambda _place: False) == "downloads"


def test_it_is_appended_so_older_rows_keep_their_place() -> None:
    assert launch_place.CHOICES[-1][0] == RULE
    assert launch_place.CHOICES[-2][0] == "podcasts"
    assert launch_place.index_for("") == 0


def _switch(library: PodcastLibrary, key: str) -> str:
    profiles.switch(library, profiles.read(library, "simple"), key)
    return library.settings.default_launch_view


def test_simple_uses_it_and_the_others_do_not() -> None:
    library = PodcastLibrary()
    assert _switch(library, "simple") == RULE
    assert _switch(library, "standard") == ""
    assert _switch(library, "advanced") == ""


def test_a_place_the_listener_chose_wins() -> None:
    library = PodcastLibrary()
    _switch(library, "simple")
    definition = settings_catalog.definition("default_launch_view")
    assert definition is not None
    assert set_value(library, definition, "podcasts", level=LEVEL_GLOBAL)
    for key in ("standard", "simple", "advanced"):
        assert _switch(library, key) == "podcasts"


def test_a_place_chosen_in_an_older_cast_wins() -> None:
    library = PodcastLibrary()
    library.settings.default_launch_view = "downloads"
    assert _switch(library, "simple") == "downloads"
