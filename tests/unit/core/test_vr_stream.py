"""Use temporary cards only, including when exercising Cast's registered command."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps.podcasts_file_commands import CastFileCommandsMixin
from quill.core.devices import vr_audio
from quill.core.devices import vr_stream as vr
from quill.core.devices import vr_transfer as tx
from quill.core.podcasts.models import PodcastEpisode
from quill.platform.windows.removable_watch import arrivals


@pytest.fixture
def card(tmp_path):
    root = tmp_path / "card"
    root.mkdir()
    return vr.CardInfo(root, "Reader", 123, 2**30, "FAT32")


@pytest.mark.parametrize("encoding", ["cp1252", "utf-8", "utf-8-sig"])
def test_recognition(card, encoding):
    assert vr.recognise(card.root) is None
    label = card.root / "$vrLABEL.TXT"
    label.write_bytes(("Café" * 30).encode(encoding))
    assert vr.recognise(card.root).label == ("Café" * 30)[:50]
    label.unlink()
    (card.root / "$VrTeXT").mkdir()
    assert vr.recognise(card.root)
    assert arrivals([card], [card]) == []
    assert arrivals([], [card]) == [card]


@pytest.mark.parametrize("count", [9, 99, 999, 1000])
def test_names(count):
    names = [vr.number_prefix(i, count) for i in range(1, count + 1)]
    assert names == sorted(names)
    assert len(vr.stream_name("😃 Café &" * 120, ext=".mp3")) <= 80
    assert vr.stream_name("CON") != "CON"
    assert not vr.fits_path_limit(Path("a" * 512))
    with pytest.raises(vr.StreamError):
        vr.plan_destination(vr.SendItem(Path("a.mp3"), "a"), vr.Model.TREK)


def test_limits():
    tx.check_space([100], 102, "FAT32")
    for sizes, free in [([100], 101), ([0], 3), ([2**32], 2**33)]:
        with pytest.raises(vr.StreamError):
            tx.check_space(sizes, free, "FAT32")


def jobs(tmp_path, card):
    file = tmp_path / "audio.mp3"
    file.write_bytes(b"x" * 2300000)
    return tx.plan([vr.SendItem(file, "First", "Show")], card)


def run(card, batch, check=lambda: None, eject=None):
    return tx.transfer(card, batch, check=check, progress=lambda _: None, eject=eject)


def test_collision_and_reserved(tmp_path, card):
    batch = jobs(tmp_path, card)
    existing = card.root / batch[0].relative
    existing.parent.mkdir(parents=True)
    protected = [
        existing,
        *[
            card.root / name
            for name in [
                "$VRAudioBkm/x",
                "$VRNotes/x",
                "update.SWU",
                "update.UPG",
                "$VRAudible/key.SYS",
            ]
        ],
    ]
    for path in protected:
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"keep")
    assert "Sent 1" in run(card, batch)
    assert existing.with_name("First (2).mp3").read_bytes() == batch[0].source.read_bytes()
    assert "Already present: 1" in run(card, batch)
    assert all(p.read_bytes() == b"keep" for p in protected)


@pytest.mark.parametrize("problem", [OSError("unplugged"), vr.StreamError("cancelled")])
def test_interrupt_retry(tmp_path, card, problem):
    batch = jobs(tmp_path, card)

    def interrupt():
        if any(p.stat().st_size for p in card.root.rglob("*.part")):
            raise problem

    assert "Sent 0" in run(card, batch, interrupt)
    assert not list(card.root.rglob("*.mp3"))
    assert not list(card.root.rglob("*.part"))
    assert "ejected" in run(card, batch, eject=lambda: "ejected")
    assert "Already present: 1" in run(card, batch)
    assert len(list(card.root.rglob("*.mp3"))) == 1


def test_link_and_damaged_record(tmp_path, card):
    batch = jobs(tmp_path, card)
    record = card.root / "QUILL" / "stream-manifest.json"
    record.parent.mkdir()
    record.write_text("broken")
    assert "Sent 0" in run(card, batch)
    assert record.read_text() == "broken"
    record.unlink()
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    try:
        (card.root / "$VRPodcasts").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Cannot create a directory link")
    assert "Sent 0" in run(card, batch)
    assert not list(outside.iterdir())


def test_cast_menu(tmp_path, card, monkeypatch):
    from quill.core.app_keymaps_cast import CAST_FILE_KEYMAPS

    file = tmp_path / "one.mp3"
    file.write_bytes(b"test")
    ep = PodcastEpisode("id", "Café & Rain", "", published="2026-12-01", downloaded_path=str(file))

    def sender(host, count, start, ready):
        assert count == 1
        start()
        batch = tx.plan(ready(0), card)
        assert "Sent 1" in run(card, batch)

    monkeypatch.setitem(
        sys.modules, "quill.ui.send_to_vr_stream", SimpleNamespace(show_sender=sender)
    )
    ids = iter(range(10))
    monkeypatch.setitem(sys.modules, "wx", SimpleNamespace(NewIdRef=lambda: next(ids), EVT_MENU=1))
    handlers = {}
    labels = {}
    host = CastFileCommandsMixin()
    host._selected_tree_data = lambda: ("episode", "id")
    host._selected_episode = lambda: (SimpleNamespace(title="My Show"), ep)
    host._keep_menu_ids = lambda *_: None
    host._menu_label = lambda title, command: title + "\t" + CAST_FILE_KEYMAPS[command]
    host.frame = SimpleNamespace(Bind=lambda event, fn, id: handlers.update({id: fn}))
    host._append_edit_rows(SimpleNamespace(AppendSeparator=lambda: None, Append=labels.__setitem__))
    route = next(
        key
        for key, label in labels.items()
        if label == "Send to &Victor Reader Stream...\tAlt+Shift+J"
    )
    handlers[route](None)
    assert (
        card.root / "$VRPodcasts/podcasts/My Show/2026-12-01 Cafe Rain.mp3"
    ).read_bytes() == b"test"


@pytest.mark.parametrize(
    ("extension", "codec", "converted"),
    [
        ("mp3", "libmp3lame", ""),
        ("m4a", "aac", ""),
        ("m4a", "alac", "alac"),
        ("opus", "libopus", "opus"),
        ("wma", "wmav2", "wmav2"),
        ("flac", "flac", ""),
    ],
)
def test_formats(tmp_path, extension, codec, converted):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("Needs FFmpeg and FFprobe")
    pytest.importorskip("mutagen")
    source = tmp_path / ("original." + extension)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=0.2",
            "-c:a",
            codec,
            str(source),
        ],
        check=True,
    )
    original = source.read_bytes()
    result, reason = vr_audio.prepare(
        vr.SendItem(source, "Episode", "Show"), tmp_path / "copy", vr_audio.Stop(lambda: False)
    )
    assert reason == converted
    assert source.read_bytes() == original
    if converted:
        stream = vr_audio.probe(result.source).audio[0]
        assert (stream.codec_name, stream.sample_rate, stream.channels) == ("mp3", 44100, 1)


def test_download_wait(monkeypatch, tmp_path):
    from quill.ui.podcasts import show_actions
    from quill.ui.podcasts.stream_send import Episodes

    ep = PodcastEpisode("id", "Episode", "https://example.test/item")
    row = SimpleNamespace(status="downloading", destination=tmp_path / "episode.mp3")
    host = SimpleNamespace(
        _podcast_download_queue={"show:id": row},
        _podcast_download_root=lambda: tmp_path,
        _podcast_library=object(),
    )
    calls = []
    monkeypatch.setattr(
        show_actions,
        "enqueue_episode_download",
        lambda *args, **kwargs: calls.append(kwargs["item_id"]),
    )
    selection = Episodes(host, [(SimpleNamespace(id="show", title="Show"), ep)])
    selection.start()
    assert calls == ["show:id"]
    assert selection.ready(1) is None
    row.status = "completed"
    assert selection.ready(2)[0].source == row.destination


def test_guard_rejects_shelf_injection(card, tmp_path):
    job = jobs(tmp_path, card)[0]
    for path in (
        "$VRNotes/file.mp3",
        "$VRPodcasts/podcasts/../a.mp3",
        "$VRPodcasts/podcasts/Show/update.SWU",
    ):
        assert "Unsafe destination" in run(card, [tx.Job(job.source, Path(path), job.size)])
    assert not list(card.root.iterdir())


def test_prepare_review_send_and_eject(tmp_path, card, monkeypatch):
    """Exercise the real Sender handlers without a desktop or a drive."""
    import wave
    from threading import Event
    from unittest.mock import Mock

    pytest.importorskip("wx")
    if not shutil.which("ffprobe"):
        pytest.skip("Needs FFprobe")
    from quill.ui import send_to_vr_stream as ui

    source = tmp_path / "preview.wav"
    with wave.open(str(source), "wb") as stream:
        stream.setparams((1, 2, 44100, 0, "NONE", ""))
        stream.writeframes(bytes(88200))

    class Session:
        found = ui.Sender.found
        advance = ui.Sender.advance
        poll = ui.Sender.poll
        run = ui.Sender.run
        review = ui.Sender.review
        finish = ui.Sender.finish
        status = ui.Sender.status

    def submit(name, work, *, on_success, on_failure, on_progress):
        result = work(
            cancellation_token=SimpleNamespace(is_cancelled=lambda: False),
            progress_callback=lambda msg: on_progress(name, msg),
        )
        on_success(name, result)

    window = Session()
    window.stop = Event()
    window.scratch = tmp_path
    window.jobs = []
    window.count = 1
    window.choice = Mock()
    window.choice.GetSelection.return_value = 0
    window.action = Mock()
    window.details = Mock()
    window.eject = Mock()
    window.eject.GetValue.return_value = True
    window.host = Mock()
    window.host._task_manager.submit = submit
    window.EndModal = Mock()
    window.start = Mock()
    window.ready = lambda _: [vr.SendItem(source, "Example", "Show")]
    monkeypatch.setattr(ui.drives, "serial", lambda _: card.serial)
    eject = Mock(return_value="Eject requested.")
    monkeypatch.setattr(ui.drives, "eject", eject)
    window.found([card])
    window.advance(None)
    window.action.SetLabel.assert_called_once_with("&Send")
    assert "bookmark" in window.details.ChangeValue.call_args.args[0]
    assert not list(card.root.iterdir())
    window.advance(None)
    assert "Sent 1" in window.result
    assert (card.root / "$VRPodcasts/podcasts/Show/Example.wav").read_bytes() == source.read_bytes()
    eject.assert_called_once_with(card)
    window.EndModal.assert_called_once_with(ui.wx.ID_OK)


def test_changed_card_aborts_and_failed_eject_is_not_success(card, tmp_path, monkeypatch):
    from quill.platform.windows import removable_watch

    batch = jobs(tmp_path, card)
    monkeypatch.setattr(removable_watch, "serial", lambda _: 999)
    assert "card changed" in run(card, batch, lambda: removable_watch.verify(card))
    assert not list(card.root.iterdir())

    def fail():
        raise OSError("busy")

    assert "Eject failed" in run(card, batch, eject=fail)


def test_single_large_file_reports_progress_and_can_stop(card, tmp_path):
    percentages = []

    def check():
        if percentages:
            raise vr.StreamError("Cancelled")

    result = tx.transfer(card, jobs(tmp_path, card), check=check, progress=percentages.append)
    assert 0 < percentages[0] < 100 and "Cancelled" in result
    assert not list(card.root.rglob("*.mp3"))


def test_cast_send_shortcut_leaves_places_available():
    pytest.importorskip("wx")
    from quill.apps.podcasts_view_menu import CastViewMenuMixin
    from quill.core.app_keymaps_cast import CAST_FILE_KEYMAPS

    places = {row[0]: row[2] for row in CastViewMenuMixin._PLACE_ROWS}
    assert places["favorites"] == "Alt+Shift+V"
    assert CAST_FILE_KEYMAPS["podcasts.send_stream"] not in places.values()
