"""Choosing which podcasts an OPML import brings in (quill.core.podcasts.opml_choice)."""

from __future__ import annotations

from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.opml_apply import apply_plan
from quill.core.podcasts.opml_choice import ImportChoice
from quill.core.podcasts.opml_import import parse_and_plan
from quill.core.podcasts.subscriptions import PodcastLibrary

OPML = """<?xml version="1.0"?>
<opml version="2.0"><body>
  <outline text="News">
    <outline text="CBC Front Burner" type="rss" xmlUrl="https://cbc.example/frontburner"/>
    <outline text="CBC The Current" type="rss" xmlUrl="https://cbc.example/current"/>
    <outline text="Canada">
      <outline text="CBC As It Happens" type="rss" xmlUrl="https://cbc.example/aih"/>
    </outline>
  </outline>
  <outline text="Tech">
    <outline text="Accessible Podcast" type="rss" xmlUrl="https://a11y.example/feed"/>
    <outline text="Followed Show" type="rss" xmlUrl="https://followed.example/feed"/>
  </outline>
  <outline text="Empty"/>
  <outline text="Top Level Show" type="rss" xmlUrl="https://top.example/feed"/>
  <outline text="Followed At Top" type="rss" xmlUrl="https://top-followed.example/feed"/>
</body></opml>
"""


def _library() -> PodcastLibrary:
    return PodcastLibrary(
        shows=[
            PodcastShow(id="f1", title="Followed Show", feed_url="https://followed.example/feed"),
            PodcastShow(
                id="f2", title="Followed At Top", feed_url="https://top-followed.example/feed"
            ),
        ]
    )


def _choice() -> tuple[PodcastLibrary, ImportChoice, object]:
    library = _library()
    plan = parse_and_plan(library, OPML)
    return library, ImportChoice(plan), plan


def _row(choice: ImportChoice, title: str) -> int:
    return next(i for i, row in enumerate(choice.rows) if row.title == title)


def test_every_new_show_starts_included_and_followed_ones_left_out() -> None:
    _library_, choice, _plan = _choice()
    assert choice.new_total == 5
    assert choice.new_included == 5
    texts = choice.rows_text()
    assert "Included: CBC Front Burner, in News" in texts
    assert "Included: CBC As It Happens, in News / Canada" in texts
    assert "Included: Top Level Show" in texts
    assert "Left out: Followed Show, in Tech, already followed" in texts
    # Nothing to bring for a followed show the file leaves at the top level.
    assert "Already followed: Followed At Top" in texts
    assert choice.summary() == "Importing 5 of 5 podcasts into 4 folders."
    assert choice.import_label() == "&Import 5 Podcasts"


def test_importing_everything_brings_the_same_shows_and_folders_as_before() -> None:
    library, choice, plan = _choice()
    restricted = choice.restrict(plan)  # type: ignore[arg-type]
    assert restricted.folders == plan.folders  # type: ignore[attr-defined]
    added = apply_plan(library, restricted)
    assert len(added) == 5
    names = {folder.name for folder in library.folders}
    assert {"News", "Canada", "Tech", "Empty"} <= names


def test_space_toggles_and_speaks_the_whole_count() -> None:
    _library_, choice, _plan = _choice()
    said = choice.toggle(_row(choice, "CBC The Current"))
    assert said == "Left out. 4 of 5 included."
    assert choice.rows[_row(choice, "CBC The Current")].text().startswith("Left out: ")
    assert choice.toggle(_row(choice, "CBC The Current")) == "Included. 5 of 5 included."


def test_a_followed_show_with_no_folder_cannot_be_included_and_says_why() -> None:
    _library_, choice, _plan = _choice()
    index = _row(choice, "Followed At Top")
    said = choice.toggle(index)
    assert "already followed" in said and "nothing to import" in said
    assert not choice.rows[index].included


def test_filter_matches_title_folder_and_address_with_every_word() -> None:
    _library_, choice, _plan = _choice()
    choice.set_filter("cbc")
    assert len(choice.visible) == 3
    assert choice.filter_sentence() == "3 podcasts match."
    choice.set_filter("canada")  # a folder name
    assert [choice.rows[i].title for i in choice.visible] == ["CBC As It Happens"]
    assert choice.filter_sentence() == "1 podcast matches."
    choice.set_filter("a11y.example")  # an address
    assert [choice.rows[i].title for i in choice.visible] == ["Accessible Podcast"]
    choice.set_filter("cbc current")
    assert [choice.rows[i].title for i in choice.visible] == ["CBC The Current"]
    choice.set_filter("nothing like this")
    assert choice.filter_sentence() == "No podcasts match."
    choice.set_filter("")
    assert not choice.filtered
    assert choice.filter_sentence() == "Showing all 7 podcasts."


def test_bulk_changes_act_on_exactly_the_rows_shown_and_count_the_whole_import() -> None:
    _library_, choice, _plan = _choice()
    choice.set_filter("cbc")
    said = choice.set_shown(False)
    assert said == "Left out the 3 podcasts shown. 2 of 5 included."
    assert choice.summary() == "Importing 2 of 5 podcasts into 2 folders."
    assert choice.set_shown(False).startswith("No change.")
    assert choice.invert_shown() == "Inverted the 3 podcasts shown. 5 of 5 included."
    choice.set_filter("")
    assert choice.set_shown(False) == "Left out all 5."
    assert choice.summary() == "Nothing included: all 5 podcasts are left out."
    assert choice.nothing_chosen()
    assert choice.import_label() == "&Import"
    # Invert reaches the followed show with a folder too.
    tail = " 1 show you follow filed here too."
    assert choice.invert_shown() == "Inverted. 5 of 5 included." + tail
    assert choice.set_shown(True) == "No change. 5 of 5 included." + tail


def test_a_whole_folder_is_left_out_and_the_folder_with_it() -> None:
    library, choice, plan = _choice()
    folders = dict(choice.folder_choices())
    assert folders[("News",)] == 3
    assert folders[("News", "Canada")] == 1
    assert ("Empty",) not in folders  # nothing in it to choose
    choice.set_folder(("News",))
    assert len(choice.visible) == 3
    assert choice.filter_sentence() == "3 podcasts in News."
    choice.set_shown(False)
    restricted = choice.restrict(plan)  # type: ignore[arg-type]
    assert ["News"] not in restricted.folders
    assert ["News", "Canada"] not in restricted.folders
    assert ["Empty"] in restricted.folders  # empty in the file: still brought
    added = apply_plan(library, restricted)
    assert sorted(show.title for show in added) == ["Accessible Podcast", "Top Level Show"]
    assert "News" not in {folder.name for folder in library.folders}


def test_including_a_followed_show_files_it_without_subscribing_twice() -> None:
    library, choice, plan = _choice()
    index = _row(choice, "Followed Show")
    assert choice.toggle(index).startswith("Included.")
    assert choice.rows[index].text() == (
        "Included: Followed Show, in Tech, already followed, filed here too"
    )
    assert "1 show you follow filed here too" in choice.count_sentence()
    restricted = choice.restrict(plan)  # type: ignore[arg-type]
    before = len(library.shows)
    apply_plan(library, restricted)
    assert len(library.shows) == before + 5
    assert restricted.copied_placements == 1


def test_a_followed_show_left_out_is_not_copied_into_the_files_folders() -> None:
    library, choice, plan = _choice()
    restricted = choice.restrict(plan)  # type: ignore[arg-type]
    apply_plan(library, restricted)
    assert restricted.copied_placements == 0
    assert not library.show_folder_copies.get("f1")


def test_the_original_plan_is_untouched_so_import_can_be_retried() -> None:
    library, choice, plan = _choice()
    choice.toggle(0)
    restricted = choice.restrict(plan)  # type: ignore[arg-type]
    apply_plan(library, restricted)
    assert len(plan.new) == 5  # type: ignore[attr-defined]


def test_left_out_shows_drop_out_of_the_possible_duplicates_list() -> None:
    library = PodcastLibrary(
        shows=[PodcastShow(id="x", title="The Daily", feed_url="https://other.example/daily")]
    )
    plan = parse_and_plan(
        library,
        '<opml version="2.0"><body><outline text="The Daily" type="rss" '
        'xmlUrl="https://daily.example/feed"/></body></opml>',
    )
    choice = ImportChoice(plan)
    assert choice.rows[0].text().endswith("shares its name with another feed")
    choice.toggle(0)
    assert choice.restrict(plan).same_title_different_feed == []
    assert choice.left_out_titles() == ["The Daily"]


def test_a_file_with_nothing_new_still_imports_to_report_it() -> None:
    library = _library()
    plan = parse_and_plan(
        library,
        '<opml version="2.0"><body><outline text="Followed Show" type="rss" '
        'xmlUrl="https://followed.example/feed"/></body></opml>',
    )
    choice = ImportChoice(plan)
    assert not choice.nothing_chosen()
    assert choice.summary().startswith("Nothing new to import")
    assert choice.import_label() == "&Import"
