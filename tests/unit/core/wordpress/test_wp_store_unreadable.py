"""WordPress local stores never rewrite a file that failed to read (#3139, #3269, #3843).

Each store rewrites its whole file on every change. Read with ``read_json``'s
default, a locked or damaged file became empty, and the change wrote that empty
value back over the user's versions, menu history, queued sends, Undo Site Fix
records, check history or logo history.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from quill.core.storage import StoreUnreadableError
from quill.core.wordpress import local as lc
from quill.core.wordpress import looks_history as lh
from quill.core.wordpress import navigation as nav
from quill.core.wordpress import offline as off
from quill.core.wordpress import site_fixes as sf
from quill.core.wordpress import site_report as rpt
from quill.core.wordpress import sites as st
from quill.core.wordpress import visual_review as vr


def _locked(monkeypatch: pytest.MonkeyPatch, path: Path) -> Callable[[], None]:
    """Make *path* fail to read like a sharing violation; returns the undo."""
    real = Path.read_text

    def read_text(self: Path, *args: object, **kwargs: object) -> str:
        if self == path:
            raise PermissionError(32, "The process cannot access the file")
        return real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", read_text)
    return lambda: monkeypatch.setattr(Path, "read_text", real)


def _copy() -> lc.WorkingCopy:
    return lc.WorkingCopy(site_id="s", kind="post", local_id="a", title="T", text="one")


def _menu(title: str) -> nav.Menu:
    return nav.Menu(1, "Main", "classic", nodes=[nav.MenuNode(title, "page", 5)])


def _fix(fix_id: str) -> sf.SiteFix:
    return sf.SiteFix(fix_id, "s", "2026-12-01", "Alt text", [sf.FixedItem("page", 1, "P", "b")])


# Each case: (seed the store, path of its file, the change, how to see the seed survived).
def _versions(tmp: Path):
    store = lc.LocalStore(tmp)
    copy = _copy()
    store.add_version(copy, "saved")
    path = tmp / "wordpress" / copy.key / "versions.json"

    def change() -> None:
        copy.text = "two"
        store.add_version(copy, "saved")

    return path, change, lambda: [v.text for v in store.versions(copy.key)]


def _menus(tmp: Path):
    store = lh.MenuSnapshots(tmp)
    store.remember("s", _menu("Home"), "2026-12-01")
    return (
        store.path,
        lambda: store.remember("s", _menu("About"), "2026-12-02"),
        lambda: len(store.versions("s", _menu("x"))),
    )


def _queue(tmp: Path):
    queue = off.OfflineQueue(tmp)
    queue.add(key="k1", site_id="s", title="One", publish=False)
    return queue.path, lambda: queue.drop("k1"), lambda: [e.key for e in queue.entries()]


def _fixes(tmp: Path):
    store = sf.FixRecordStore(tmp)
    store.add(_fix("f1"))
    return (
        store._path("s"),
        lambda: store.mark_undone("s", "f1"),
        lambda: [(f.id, f.undone) for f in store.load("s")],
    )


def _checks(tmp: Path):
    store = rpt.CheckHistory(tmp)
    store.add("s", rpt.HistoryEntry("2026-12-01", 3, 1))
    return (
        store._path("s"),
        lambda: store.add("s", rpt.HistoryEntry("2026-12-02", 4, 0)),
        lambda: [e.date for e in store.load("s")],
    )


def _logos(tmp: Path):
    vr.remember_logo(tmp, "s", key="logo", media_id=1, label="Old", when="w1")
    return (
        vr._history_path(tmp, "s"),
        lambda: vr.remember_logo(tmp, "s", key="logo", media_id=2, label="New", when="w2"),
        lambda: [r["label"] for r in vr.load_logo_history(tmp, "s")],
    )


STORES = [_versions, _menus, _queue, _fixes, _checks, _logos]
RAISES = {_fixes}  # the undo record: the caller says it could not be recorded


@pytest.mark.parametrize("make", STORES)
def test_a_locked_store_is_left_exactly_as_it_was(
    make, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path, change, seen = make(tmp_path)
    before_bytes, before_seen = path.read_bytes(), seen()
    restore = _locked(monkeypatch, path)

    if make in RAISES:
        with pytest.raises(StoreUnreadableError):
            change()
    else:
        change()

    restore()
    assert path.read_bytes() == before_bytes
    assert seen() == before_seen


@pytest.mark.parametrize("make", STORES)
def test_a_damaged_store_is_kept_aside_before_anything_is_written(make, tmp_path: Path) -> None:
    path, change, _seen = make(tmp_path)
    path.write_text("{damaged", encoding="utf-8")

    try:
        change()
    except StoreUnreadableError:
        pass  # mark_undone on a fresh store finds nothing to mark

    assert path.with_name(f"{path.name}.bad-1").read_text(encoding="utf-8") == "{damaged"


def test_queueing_onto_a_locked_queue_raises_and_keeps_the_queue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = off.OfflineQueue(tmp_path)
    queue.add(key="k1", site_id="s", title="One", publish=False)
    before = queue.path.read_bytes()
    restore = _locked(monkeypatch, queue.path)
    with pytest.raises(StoreUnreadableError):
        queue.add(key="k2", site_id="s", title="Two", publish=True)
    restore()
    assert queue.path.read_bytes() == before


def test_recording_a_fix_onto_a_locked_record_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = sf.FixRecordStore(tmp_path)
    store.add(_fix("f1"))
    path = store._path("s")
    before = path.read_bytes()
    restore = _locked(monkeypatch, path)
    with pytest.raises(StoreUnreadableError):
        store.add(_fix("f2"))
    restore()
    assert path.read_bytes() == before


def test_two_sites_queueing_at_once_both_stay_queued(tmp_path: Path) -> None:
    queue = off.OfflineQueue(tmp_path)
    threads = [
        threading.Thread(
            target=lambda n=n: off.OfflineQueue(tmp_path).add(
                key=f"k{n}", site_id=f"s{n}", title="T", publish=False
            )
        )
        for n in range(8)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(e.key for e in queue.entries()) == [f"k{n}" for n in range(8)]


def test_a_locked_sites_file_is_never_replaced_by_the_older_connections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#3269: load_sites saved the older publishing connections over a locked file."""
    older = st.SiteStore([st.SiteProfile("old", "Old", "https://old.example")])
    monkeypatch.setattr(st, "_import_publishing_connections", lambda: older)
    mine = st.SiteStore([st.SiteProfile("mine", "Mine", "https://mine.example")], "mine")
    st.save_sites(mine, tmp_path)
    path = st.sites_path(tmp_path)
    before = path.read_bytes()
    restore = _locked(monkeypatch, path)

    loaded = st.load_sites(tmp_path)
    with pytest.raises(StoreUnreadableError):
        st.save_sites(loaded, tmp_path)

    restore()
    assert path.read_bytes() == before
    assert [s.id for s in st.load_sites(tmp_path).sites] == ["mine"]
    st.save_sites(mine, tmp_path)  # read again: saving works again


def test_a_damaged_sites_file_is_kept_before_the_connections_are_imported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    older = st.SiteStore([st.SiteProfile("old", "Old", "https://old.example")])
    monkeypatch.setattr(st, "_import_publishing_connections", lambda: older)
    path = st.sites_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[1, 2]", encoding="utf-8")

    assert [s.id for s in st.load_sites(tmp_path).sites] == ["old"]
    assert path.with_name(f"{path.name}.bad-1").read_text(encoding="utf-8") == "[1, 2]"
    assert json.loads(path.read_text(encoding="utf-8"))["sites"][0]["id"] == "old"
