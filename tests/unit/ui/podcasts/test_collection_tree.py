"""Offline Cast collection tree planning and event routing."""

from types import SimpleNamespace

from quill.core.podcasts import followed_collections as core
from quill.ui.podcasts import collection_membership as membership
from quill.ui.podcasts import collection_tree as tree


def fixture():
    publisher = core.Collection("Publisher", "https://publisher.example/collection.opml")
    feed = core.Feed("Podcast", "https://publisher.example/feed.xml", ("News", "Local"))
    snapshot = core.Snapshot((feed,), "2026-12-29T00:00:00Z", "Cached")
    host = SimpleNamespace(
        _cast_collection_registry=(publisher,),
        _cast_collection_snapshots={publisher.url: snapshot},
        _cast_collection_opened=set(),
        frame=None,
    )
    return host, publisher, feed


def test_native_plan_distinguishes_publisher_folders_and_feeds():
    host, publisher, feed = fixture()
    root = tree.plan(host)
    assert root.kind == tree.ROOT
    branch = root.children[0]
    assert branch.kind == tree.PUBLISHER
    folder = branch.children[0]
    assert folder.kind == tree.FOLDER
    assert folder.children[0].kind == tree.ACTION
    host._cast_collection_opened.add(folder.id)
    local = tree.plan(host).children[0].children[0].children[0]
    assert local.kind == tree.FOLDER
    host._cast_collection_opened.add(local.id)
    podcast = tree.plan(host).children[0].children[0].children[0].children[0]
    assert podcast.kind == tree.FEED
    assert host._cast_collection_targets[(podcast.kind, podcast.id)] == tree.Target(
        publisher, ("News", "Local"), feed
    )


def test_programmatic_restore_never_contacts_publisher(monkeypatch):
    host, _publisher, _feed = fixture()
    branch = tree.plan(host).children[0]
    host._cast_tree_mutating = True
    host._wx = SimpleNamespace(CallAfter=lambda *_args: (_ for _ in ()).throw(AssertionError()))
    assert tree.expanding(host, (branch.kind, branch.id))


def test_feed_activation_only_delegates_to_reviewed_preview(monkeypatch):
    host, publisher, feed = fixture()
    host._cast_collection_opened.update((
        tree._folder_id(publisher, ("News",)),
        tree._folder_id(publisher, feed.folder),
    ))
    podcast = tree.plan(host).children[0].children[0].children[0].children[0]
    seen = []
    monkeypatch.setattr(tree, "_preview", lambda *args: seen.append(args))
    assert tree.activate(host, (podcast.kind, podcast.id))
    assert seen == [(host, publisher, feed)]


def test_collection_root_context_offers_management_without_personal_subscription():
    host, _publisher, _feed = fixture()
    tree.plan(host)
    labels = [
        label.replace("&", "") for label, _action in tree.context_entries(host, tree.ROOT_KEY)
    ]
    assert "What's New in Collections..." in labels
    assert "Refresh All Collections" in labels
    assert "Search Collections..." in labels
    assert "Manage Collections..." in labels


def test_preview_only_release_hides_all_subscription_enrollment(monkeypatch):
    from quill.core.podcasts import public_collection_release
    from quill.core.podcasts.subscriptions import PodcastLibrary

    assert membership.enabled()
    assert not public_collection_release.follow_enabled()
    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", False)
    host, publisher, feed = fixture()
    host._podcast_library = PodcastLibrary()
    host._cast_collection_opened.update((
        tree._folder_id(publisher, ("News",)),
        tree._folder_id(publisher, feed.folder),
    ))
    branch = tree.plan(host).children[0]
    folder = branch.children[0]
    nested = folder.children[0]
    podcast = nested.children[0]
    for node in (branch, folder, nested):
        labels = [label for label, _ in tree.context_entries(host, (node.kind, node.id))]
        assert not any("Follow All" in label for label in labels)
    labels = [label for label, _ in tree.context_entries(host, (podcast.kind, podcast.id))]
    assert "&Preview Podcast..." in labels and not any(
        "Follow Podcast" in label for label in labels
    )
    assert "without following or playing" in tree.selection_help(host, (podcast.kind, podcast.id))


def test_active_sidecar_exposes_collection_only_actions(monkeypatch):
    from quill.core.podcasts import public_collection_release
    from quill.core.podcasts.subscriptions import PodcastLibrary

    assert membership.enabled() and not public_collection_release.follow_enabled()
    host, publisher, feed = fixture()
    host._podcast_library = PodcastLibrary()
    host._cast_collection_opened.update((
        tree._folder_id(publisher, ("News",)),
        tree._folder_id(publisher, feed.folder),
    ))
    monkeypatch.setattr(membership, "followed", lambda *_args: None)
    root = tree.plan(host)
    assert any("My Collection Podcasts" in row.label for row in root.children)
    assert any("Local Collection Play Queue" in row.label for row in root.children)
    branch = root.children[0]
    folder = branch.children[0]
    nested = folder.children[0]
    podcast = nested.children[0]
    assert any(
        "Follow All" in label for label, _ in tree.context_entries(host, (branch.kind, branch.id))
    )
    assert any(
        "Preview or Follow Podcast" in label
        for label, _ in tree.context_entries(host, (podcast.kind, podcast.id))
    )
