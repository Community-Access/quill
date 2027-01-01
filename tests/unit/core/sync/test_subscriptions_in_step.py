"""Follows, unfollows and folders stay in step without doing harm on the way."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.sync import listening_places as lp
from quill.core.sync.places_interchange import InterchangeReport, sync_interchange
from quill.core.sync.subscriptions_policy import SubscriptionPolicy
from quill.core.sync.subscriptions_review import answer_unfollows, held_unfollows
from quill.core.sync.subscriptions_state import subscription_id

FEED = "https://feeds.example.com/one"
PAID = "https://feeds.supportingcast.fm/show/content/eyJabcTOKEN1234567890.rss"


def at(**ago: float) -> str:
    return (datetime.now(UTC) - timedelta(**ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def ahead(**by: float) -> str:
    return (datetime.now(UTC) + timedelta(**by)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Device:
    """One copy of Cast: its data folder, its library and its file."""

    def __init__(self, tmp: Path, number: str) -> None:
        self.tmp, self.id = tmp, number * 8
        self.data = tmp / f"data-{number}"
        self.data.mkdir()
        self.remote = tmp / "remote"
        self.remote.mkdir(exist_ok=True)
        self.library = PodcastLibrary()

    def sync(self, **policy: Any) -> InterchangeReport:
        return sync_interchange(
            data_dir=self.data,
            remote_dir=self.remote,
            device_id=self.id,
            device_label=f"Device {self.id[0]}",
            library=self.library,
            save_library=lambda _library: None,
            share_subscriptions=True,
            subscription_policy=SubscriptionPolicy(**policy),
        )

    def rows(self) -> dict[str, dict[str, Any]]:
        path = lp.device_file_path(self.remote, self.id)
        records = json.loads(path.read_text(encoding="utf-8"))["records"]
        return {str(row["id"]): row for row in records}

    def follow(self, url: str = FEED, title: str = "One", folder: str | None = None) -> Any:
        show = PodcastShow(id=title, title=title, feed_url=url, folder_id=folder)
        self.library.shows.append(show)
        return show

    def folder(self, name: str) -> PodcastFolder:
        return next(f for f in self.library.folders if f.name == name)

    def names(self) -> list[str]:
        return sorted(f.name for f in self.library.folders)

    def age(self, **ago: float) -> None:
        """Pretend everything this device knows was decided a while ago."""
        path = self.data / "listening_subscriptions.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        for table in ("updated", "first_seen", "tombstones"):
            state[table] = dict.fromkeys(state[table], at(**ago))
        path.write_text(json.dumps(state), encoding="utf-8")


@pytest.fixture
def desk(tmp_path: Path) -> Device:
    return Device(tmp_path, "a")


@pytest.fixture
def laptop(tmp_path: Path) -> Device:
    return Device(tmp_path, "b")


def phone(desk: Device, *rows: dict[str, Any], written: str = "", name: str = "c") -> None:
    folder = lp.devices_dir(desk.remote)
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": lp.FORMAT_ID,
        "device": name * 8,
        "app": "earshot/1.3.2",
        "written_at": written or at(minutes=1),
        "records": list(rows),
    }
    (folder / f"{name * 8}.json").write_text(json.dumps(payload), encoding="utf-8")


def sub(stamp: str, url: str = FEED, **more: Any) -> dict[str, Any]:
    return {
        "id": subscription_id(url),
        "kind": "subscription",
        "feed_url": url,
        "private": False,
        "updated_at": stamp,
        **more,
    }


def gone(stamp: str, url: str = FEED) -> dict[str, Any]:
    return {"id": subscription_id(url), "deleted": True, "updated_at": stamp}


def folder(number: int, name: str, stamp: str, parent: int = 0) -> dict[str, Any]:
    row = {"id": f"folder:{number:08d}", "kind": "folder", "name": name, "updated_at": stamp}
    return {**row, "parent": f"folder:{parent:08d}"} if parent else row


# -- private addresses ---------------------------------------------------------


def test_a_private_looking_address_stays_here_and_is_said_once(desk: Device) -> None:
    show = desk.follow(PAID, "Paid")
    show.episodes.append(
        PodcastEpisode(
            guid="g",
            title="E",
            audio_url="https://cdn.example.com/e.mp3",
            position_ms=60_000,
            position_updated_at=at(hours=1),
        )
    )
    said = desk.sync().summary()
    text = lp.device_file_path(desk.remote, desk.id).read_text(encoding="utf-8")
    assert "supportingcast" not in text
    assert lp.episode_id("g") in text  # its place still travels
    assert "Paid was left off the shared list" in said
    assert "Paid" not in desk.sync().summary()


def test_a_withheld_address_is_shared_when_allowed(desk: Device) -> None:
    desk.follow(PAID, "Paid")
    desk.sync(share_anyway=frozenset({subscription_id(PAID)}))
    assert desk.rows()[subscription_id(PAID)]["feed_url"] == PAID


def test_private_other_addresses_of_a_public_podcast_are_not_passed_on(desk: Device) -> None:
    phone(desk, sub(at(hours=1), alt_urls=[PAID, "https://old.example.com/one"]))
    desk.sync()
    assert desk.rows()[subscription_id(FEED)]["alt_urls"] == ["https://old.example.com/one"]


# -- unfollows -------------------------------------------------------------------


def _many(desk: Device, count: int) -> list[str]:
    urls = [f"https://feeds.example.com/{n}" for n in range(count)]
    for n, url in enumerate(urls):
        desk.follow(url, f"Show {n}")
    desk.sync()
    desk.age(days=2)
    return urls


def test_a_few_unfollows_happen_and_many_wait(desk: Device) -> None:
    urls = _many(desk, 12)
    phone(desk, *[gone(at(hours=1), url) for url in urls[:5]])
    desk.sync()
    assert len(desk.library.shows) == 7
    phone(desk, *[gone(at(hours=1), url) for url in urls])
    report = desk.sync()
    assert len(desk.library.shows) == 7
    assert "7 podcasts you follow here were unfollowed" in report.summary()
    desk.sync()  # an automatic sync later changes nothing either
    assert len(desk.library.shows) == len(held_unfollows(desk.data)) == 7


def test_the_answer_is_acted_on_and_not_asked_again(desk: Device) -> None:
    urls = _many(desk, 8)
    phone(desk, *[gone(at(hours=1), url) for url in urls])
    desk.sync()
    held = held_unfollows(desk.data)
    answer_unfollows(desk.data, held, {subscription_id(urls[0])})
    desk.sync()
    assert [s.title for s in desk.library.shows] == [f"Show {n}" for n in range(1, 8)]
    assert not desk.sync().problems and not held_unfollows(desk.data)
    # Unfollowing one of them again later is a new question, and a small one.
    phone(desk, gone(at(minutes=2), urls[1]))
    desk.sync()
    assert "Show 1" not in [s.title for s in desk.library.shows]


def test_keep_setting_is_never_asked(desk: Device) -> None:
    urls = _many(desk, 8)
    phone(desk, *[gone(at(hours=1), url) for url in urls])
    assert not desk.sync(unfollows="keep").problems
    assert len(desk.library.shows) == 8 and not held_unfollows(desk.data)


@pytest.mark.parametrize(
    ("bad", "kept"),
    [(at(hours=1), True), ("nonsense", True), (at(days=1), False)],
    ids=["later row", "no readable date", "earlier row"],
)
def test_an_unreadable_row_holds_back_only_an_older_unfollow(
    desk: Device, bad: str, kept: bool
) -> None:
    desk.follow()
    desk.sync()
    desk.age(days=3)
    phone(desk, gone(at(hours=2)))
    phone(desk, {**sub(bad), "feed_url": None}, name="d")
    desk.sync()
    assert bool(desk.library.shows) is kept


def test_our_own_unfollow_echoed_back_does_not_undo_following_again(
    desk: Device, laptop: Device
) -> None:
    desk.follow()
    desk.sync()
    desk.age(days=3)
    desk.sync()
    laptop.sync()
    laptop.age(days=2)
    desk.library.shows.clear()
    desk.sync()
    desk.age(days=1)
    desk.sync()
    laptop.sync()
    assert not laptop.library.shows
    desk.follow()
    desk.sync()
    assert desk.library.shows
    laptop.sync()
    assert laptop.library.shows


# -- clocks ----------------------------------------------------------------------


def test_a_follow_dated_years_ahead_loses_to_a_later_unfollow(desk: Device) -> None:
    phone(desk, sub("2099-01-01T00:00:00Z"), written=at(hours=3))
    phone(desk, gone(at(hours=1)), name="d")
    report = desk.sync()
    assert not desk.library.shows
    assert any("clock looks wrong" in said for said in report.problems)


def test_a_file_that_is_ahead_itself_offers_no_time(desk: Device) -> None:
    desk.follow()
    desk.sync()
    desk.age(days=3)
    phone(desk, gone("2099-01-01T00:00:00Z"), written="2099-01-01T00:00:00Z")
    desk.sync()
    assert desk.library.shows


def test_a_future_time_already_remembered_is_brought_back(desk: Device) -> None:
    desk.follow()
    desk.sync()
    path = desk.data / "listening_subscriptions.json"
    path.write_text(
        path.read_text(encoding="utf-8").replace(at(seconds=0)[:4], "2099"), encoding="utf-8"
    )
    desk.sync()
    assert desk.rows()[subscription_id(FEED)]["updated_at"] < ahead(hours=1)


# -- another shared folder ---------------------------------------------------------


def test_a_new_folder_does_not_get_the_old_ones_unfollows(desk: Device) -> None:
    desk.follow()
    desk.follow("https://feeds.example.com/two", "Two")
    desk.sync()
    desk.library.remove_show("One")
    desk.sync()
    assert desk.rows()[subscription_id(FEED)]["deleted"]
    desk.library.remove_show("Two")  # and one never sent before the change
    desk.remote = desk.tmp / "another"
    desk.remote.mkdir()
    desk.sync()
    assert not desk.rows()


def test_the_same_folder_by_another_path_keeps_them(desk: Device) -> None:
    desk.follow()
    desk.sync()
    desk.library.remove_show("One")
    moved = desk.tmp / "moved"
    desk.remote.rename(moved)
    desk.remote = moved
    desk.sync()
    assert desk.rows()[subscription_id(FEED)]["deleted"]


def test_an_unfollow_already_in_a_new_folder_does_not_apply_here(desk: Device) -> None:
    desk.follow()
    desk.sync()
    desk.age(days=3)
    desk.remote = desk.tmp / "another"
    desk.remote.mkdir()
    phone(desk, gone(at(hours=1)))
    desk.sync()
    assert desk.library.shows


# -- folders ---------------------------------------------------------------------


def test_folders_nest_at_any_depth_in_any_order(desk: Device) -> None:
    old = at(hours=1)
    phone(desk, folder(3, "Early", old, 2), folder(2, "Talk", old, 1), folder(1, "Radio", old))
    desk.sync()
    assert desk.folder("Early").parent_folder_id == desk.folder("Talk").id
    assert desk.folder("Talk").parent_folder_id == desk.folder("Radio").id


def test_folders_that_claim_each_other_as_parent_do_not_loop(desk: Device) -> None:
    phone(desk, folder(1, "A", at(hours=2), 2), folder(2, "B", at(hours=2), 1))
    desk.sync()
    phone(desk, folder(1, "A", at(hours=1), 2), folder(2, "B", at(hours=1), 1))
    desk.sync()
    assert desk.names() == ["A", "B"]
    assert None in {f.parent_folder_id for f in desk.library.folders}


def test_a_rename_a_move_and_a_removal_reach_the_other_device(desk: Device, laptop: Device) -> None:
    desk.library.folders += [
        PodcastFolder(id="news", name="News"),
        PodcastFolder(id="tech", name="Tech"),
    ]
    desk.follow(folder="news")
    desk.sync()
    desk.age(hours=3)
    desk.sync()
    laptop.sync()
    assert laptop.names() == ["News", "Tech"]

    desk.library.folders[0].name = "Current Affairs"
    desk.library.folders[0].parent_folder_id = "tech"
    desk.sync()
    said = laptop.sync().summary()
    assert laptop.names() == ["Current Affairs", "Tech"]
    assert laptop.folder("Current Affairs").parent_folder_id == laptop.folder("Tech").id
    assert "Renamed the folder News to Current Affairs" in said

    laptop.age(hours=2)
    desk.age(hours=2)
    desk.sync()
    desk.library.delete_folder("news")
    desk.sync()
    laptop.sync()
    assert laptop.names() == ["Tech"]
    assert laptop.library.shows[0].folder_id == laptop.folder("Tech").id


def test_a_folder_removed_here_does_not_come_back(desk: Device) -> None:
    phone(desk, folder(1, "Radio", at(hours=1)))
    desk.sync()
    desk.library.delete_folder(desk.folder("Radio").id)
    desk.sync()
    assert not desk.library.folders
    assert desk.rows()["folder:00000001"]["deleted"]
    phone(desk, folder(1, "Radio", ahead(minutes=5)))  # renamed or used again since
    desk.sync()
    assert desk.names() == ["Radio"]


def test_a_move_leaves_the_old_folder_and_keeps_the_others(desk: Device) -> None:
    old = at(hours=1)
    listed = ["folder:00000001", "folder:00000009"]
    phone(desk, folder(1, "One", old), folder(2, "Two", old), sub(old, folders=listed))
    desk.sync()
    desk.library.shows[0].folder_id = desk.folder("Two").id
    desk.sync()
    row = desk.rows()[subscription_id(FEED)]
    assert row["folders"] == ["folder:00000002", "folder:00000009"]
    assert row["updated_at"] > old


def test_taken_out_of_its_folder_elsewhere(desk: Device) -> None:
    old = at(hours=2)
    one = folder(1, "One", old)
    phone(desk, one, sub(old, folders=["folder:00000001"]))
    desk.sync()
    assert desk.library.shows[0].folder_id
    phone(desk, sub(at(hours=1), folders=[]))  # a device that shares no folders says nothing
    desk.sync()
    assert desk.library.shows[0].folder_id
    phone(desk, one, sub(at(minutes=30), folders=[]))
    desk.sync()
    assert not desk.library.shows[0].folder_id


def test_joining_does_not_empty_the_folders_made_here(desk: Device) -> None:
    desk.library.folders.append(PodcastFolder(id="mine", name="Mine"))
    desk.follow(folder="mine")
    phone(desk, folder(1, "Other", at(hours=1)), sub(at(hours=1), folders=[]))
    desk.sync()
    assert desk.library.shows[0].folder_id == "mine"
    assert desk.rows()[subscription_id(FEED)]["folders"]


# -- the file ----------------------------------------------------------------------


def _places(count: int) -> list[lp.PlaceRecord]:
    return [
        lp.PlaceRecord(id=f"episode:{n:016x}", position_ms=1, updated_at=at(hours=n + 1))
        for n in range(count)
    ]


@pytest.mark.parametrize(("follows", "places"), [(0, 1000), (300, 700), (1200, 250)])
def test_places_make_room_for_follows(tmp_path: Path, follows: int, places: int) -> None:
    rows: list[dict[str, object]] = [
        {"id": f"sub:{n:016x}", "deleted": True, "updated_at": at(days=1)} for n in range(follows)
    ]
    lp.write_device_file(
        tmp_path,
        device_id="a" * 8,
        device_label="",
        app="x",
        records=_places(1100),
        extra_rows=rows,
    )
    path = lp.device_file_path(tmp_path, "a" * 8)
    records = json.loads(path.read_text(encoding="utf-8"))["records"]
    kept = [r["id"] for r in records if str(r["id"]).startswith("episode:")]
    assert (len(records) - len(kept), len(kept)) == (follows, places)
    assert kept[0] == f"episode:{0:016x}"


def test_a_tie_goes_to_the_higher_device_as_in_earshot(desk: Device) -> None:
    stamp = at(hours=1)
    phone(desk, sub(stamp, title="Low"), name="c")
    phone(desk, sub(stamp, title="High"), name="d")
    desk.sync()
    assert desk.library.shows[0].title == "High"


def test_a_speed_earshot_would_refuse_still_reaches_another_cast(
    desk: Device, laptop: Device
) -> None:
    show = desk.follow()
    desk.library.apply_show_override(show, speed=6.0)
    desk.sync()
    assert "prefs" not in desk.rows()[subscription_id(FEED)]
    laptop.sync()
    assert laptop.library.effective_settings(laptop.library.shows[0]).speed == 6.0


def test_two_devices_settle(desk: Device, laptop: Device) -> None:
    desk.library.folders += [
        PodcastFolder(id="news", name="News"),
        PodcastFolder(id="deep", name="Deep", parent_folder_id="news"),
    ]
    desk.follow(folder="deep")
    laptop.library.folders.append(PodcastFolder(id="other", name="News"))  # the same name
    laptop.follow("https://feeds.example.com/two", "Two", "other")
    for _round in range(3):
        desk.sync()
        laptop.sync()
    for device in (desk, laptop):
        report = device.sync()
        assert not report.written and not report.subscription_news
        assert device.names() == ["Deep", "News"] and len(device.library.shows) == 2
    shared = [{k for k in d.rows() if k.startswith("folder:")} for d in (desk, laptop)]
    assert shared[0] == shared[1]
