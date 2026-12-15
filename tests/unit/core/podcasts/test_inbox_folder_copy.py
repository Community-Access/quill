from quill.core.podcasts import inbox, inbox_folder_copy
from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary


def test_copies_primary_nested_path_for_arrivals_without_manual_filing():
    old, fresh, kept = [
        PodcastEpisode(guid=guid, title=guid, audio_url="https://example.org/audio.mp3")
        for guid in ("old", "fresh", "kept")
    ]
    show = PodcastShow(
        id="show",
        title="Show",
        feed_url="https://example.org/feed.xml",
        folder_id="child",
        episodes=[old, fresh, kept],
        route_to_inbox=True,
    )
    library = PodcastLibrary(
        shows=[show],
        folders=[PodcastFolder("parent", "News"), PodcastFolder("child", "Mornings", "parent")],
    )
    root = inbox.add_inbox_folder(library, "news")
    inbox.file_episode(library, show, kept, None)
    inbox_folder_copy.file_arrivals(library, show, [fresh, kept])
    child = next(folder for folder in library.inbox_folders if folder.name == "Mornings")
    assert child.parent_folder_id == root.id
    assert inbox.effective_inbox_folder_id(library, show, fresh) == child.id
    assert inbox.effective_inbox_folder_id(library, show, old) is None
    assert inbox.effective_inbox_folder_id(library, show, kept) is None
    assert inbox.inbox_key(show.id, fresh.guid) not in library.inbox_assignments
    assert inbox_folder_copy.copied_folder(library, show, fresh) == child.id
    inbox_folder_copy.file_arrivals(library, show, [fresh])
    assert len(library.inbox_folders) == 2
