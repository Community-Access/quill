"""A private-looking address can be shared, podcast by podcast."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core import paths
from quill.core.podcasts.models import PodcastShow
from quill.core.sync import places_config
from quill.ui.podcasts import sync_scope


def _show(url: str) -> PodcastShow:
    return PodcastShow(id="s", title="Show", feed_url=url)


def test_the_choice_is_offered_only_where_it_means_something(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    paid = _show("https://feeds.supportingcast.fm/abc/feed.rss")
    assert sync_scope.share_anyway(_show("https://feeds.example.com/show")) is None
    assert sync_scope.share_anyway(_show("https://feeds.example.com/show?token=x")) is None
    assert sync_scope.share_anyway(paid) is False
    assert sync_scope.set_share_anyway(paid, True)
    assert sync_scope.share_anyway(paid) is True
    assert sync_scope.state(paid) == (False, False)
    assert len(places_config.load(tmp_path).subscription_policy().share_anyway) == 1
    assert sync_scope.set_share_anyway(paid, False)
    assert places_config.load(tmp_path).share_anyway == []
