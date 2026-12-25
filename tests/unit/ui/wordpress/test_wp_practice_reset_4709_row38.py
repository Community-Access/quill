"""#4709 row 38: resetting the Practice Site writes the sites file from the UI thread only."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.wordpress import sites as st
from quill.ui import wordpress_dialogs as dlg
from quill.ui import wordpress_workbench_bold_practice as practice


class _Bench(practice.WorkbenchPracticeCommands):
    def __init__(self, data_dir: Path) -> None:
        self._data_dir = data_dir
        self._contexts: dict[str, Any] = {"old": object()}
        self.parent = None
        self.show_modal = lambda *_a: 0
        self.said: list[str] = []
        self.say = self.said.append
        self.held: list[tuple[Any, Any]] = []
        self.rebuilt = 0
        bench = self

        class _Commands:
            def sites(self) -> st.SiteStore:
                return st.load_sites(data_dir)

        class _Frame:
            def rebuild_tree(self) -> None:
                bench.rebuilt += 1

        self.commands = _Commands()
        self.frame = _Frame()

    def background(self, _name: str, work: Any, done: Any) -> None:
        self.held.append((work, done))  # a worker that has not finished yet

    def reload_profiles(self) -> None:
        pass


def test_a_site_added_while_the_folder_empties_survives_the_reset(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dlg, "confirm", lambda *_a, **_k: True)
    monkeypatch.setattr(st, "forget_secret", lambda _id: None)
    store = st.SiteStore()
    store.upsert(
        st.SiteProfile(id="practice", name="Practice Site", site_url="http://127.0.0.1:9400")
    )
    st.save_sites(store, tmp_path)
    folder = tmp_path / "practice"
    folder.mkdir()
    (folder / "wp-config.php").write_text("x", encoding="utf-8")
    bench = _Bench(tmp_path)
    assert bench.practice_profile() is not None

    bench._reset_practice(folder)
    work, done = bench.held[0]
    work()  # the worker: only the folder
    assert not folder.exists()
    assert [p.id for p in st.load_sites(tmp_path).sites] == ["practice"], (
        "the worker must not write the sites file"
    )
    # Meanwhile, on the UI thread, the user connects another site.
    during = st.load_sites(tmp_path)
    during.upsert(
        st.SiteProfile(id="radio", name="Community Radio", site_url="https://radio.example")
    )
    st.save_sites(during, tmp_path)

    done(None)
    assert [p.id for p in st.load_sites(tmp_path).sites] == ["radio"]
    assert bench._contexts == {} and bench.rebuilt == 1
    assert bench.said[-1] == "The Practice Site is new again. Start it to use it."


def test_a_declined_reset_touches_nothing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dlg, "confirm", lambda *_a, **_k: False)
    bench = _Bench(tmp_path)
    bench._reset_practice(tmp_path / "practice")
    assert bench.held == []


def test_nothing_to_forget_is_fine(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dlg, "confirm", lambda *_a, **_k: True)
    bench = _Bench(tmp_path)
    bench._reset_practice(tmp_path / "practice")
    work, done = bench.held[0]
    work()
    done(None)
    assert st.load_sites(tmp_path).sites == []
