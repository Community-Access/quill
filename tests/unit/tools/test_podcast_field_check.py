"""The QUILL Cast field check (podcastfix.md item 9), with fakes for the network.

The tool itself needs the network and is a release step, never a gate. What is
tested here is everything that decides what the release step *says*: the
verdict (curl as referee), the report, the JSON round trip, the comparison that
makes a regression stand out, and the rule that a private feed's address is
never written down or sent to Feed Repair.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.tools import podcast_field_check as tool
from quill.tools.podcast_field_check_report import (
    BUG,
    OK,
    PUBLISHER,
    UNREFEREED,
    FeedResult,
    PathResult,
    compare,
    feed_key,
    is_private,
    load_json,
    public_label,
    render_markdown,
    to_json,
)

_PRIVATE = "https://feeds.example.com/members/show.xml?token=s3cr3tvalue"


def _info(*urls: str) -> Any:
    return SimpleNamespace(
        title="T",
        artwork_url="",
        episodes=[SimpleNamespace(audio_url=u, title=f"ep{i}") for i, u in enumerate(urls)],
    )


class _Net:
    """A scripted network: which addresses each path fails on, and curl's view."""

    def __init__(
        self,
        *,
        reader_fails: set[str] = frozenset(),  # type: ignore[assignment]
        probe_fails: set[str] = frozenset(),  # type: ignore[assignment]
        episode_fails: set[str] = frozenset(),  # type: ignore[assignment]
        curl_reads: set[str] = frozenset(),  # type: ignore[assignment]
        curl_missing: bool = False,
    ) -> None:
        self.reader_fails = reader_fails
        self.probe_fails = probe_fails
        self.episode_fails = episode_fails
        self.curl_reads = curl_reads
        self.curl_missing = curl_missing
        self.curled: list[str] = []
        self.repaired: list[str] = []

    def probes(self) -> tool.Probes:
        def read_feed(url: str) -> tuple[Any, str]:
            if url in self.reader_fails:
                raise OSError("[QUILL-PODCASTS-FEED] The host no longer has a feed here.")
            return _info(url + "/ep.mp3"), ""

        def import_probe(url: str) -> tuple[bool, str, str]:
            if url in self.probe_fails:
                return False, "The site's secure connection is broken.", ""
            return True, "", ""

        def open_episode(url: str) -> tuple[bool, str]:
            if url in self.episode_fails:
                return False, "This episode is no longer on the publisher's server (HTTP 404)."
            return True, ""

        def curl(url: str, _is_feed: bool) -> tuple[bool | None, str]:
            self.curled.append(url)
            if self.curl_missing:
                return None, "curl is not on PATH"
            return (True, "HTTP 200") if url in self.curl_reads else (False, "HTTP 404")

        def repair(feed: tool.Feed, _sentence: str) -> dict[str, str]:
            self.repaired.append(feed.url)
            return {"status": "suggested", "best": "https://new.example.com/feed"}

        return tool.Probes(read_feed, import_probe, open_episode, curl, repair)


def _check(url: str, net: _Net, title: str = "Show") -> FeedResult:
    return tool.check_feed(tool.Feed(title, url), net.probes())


def test_every_path_passing_is_ok_and_curl_is_never_asked() -> None:
    net = _Net()
    result = _check("https://a.example.com/feed", net)
    assert result.verdict == OK
    assert (result.reader.ok, result.import_probe.ok, result.episode.ok) == (True, True, True)
    assert result.reader.detail == "1 episode(s)"
    assert net.curled == []


def test_cast_failing_where_curl_reads_it_is_a_cast_bug() -> None:
    url = "https://a.example.com/feed"
    result = _check(url, _Net(probe_fails={url}, curl_reads={url}))
    # The reader and the import check disagreeing is exactly lesson 10.
    assert result.reader.ok is True and result.import_probe.ok is False
    assert result.verdict == BUG


def test_both_failing_is_the_publishers_problem_and_feed_repair_looks() -> None:
    url = "https://dead.example.com/feed"
    net = _Net(reader_fails={url}, probe_fails={url})
    result = _check(url, net)
    assert result.verdict == PUBLISHER
    assert result.reader.sentence == "The host no longer has a feed here."
    assert net.repaired == [url]
    assert result.repair["status"] == "suggested"


def test_a_dead_episode_is_refereed_on_the_episode_address() -> None:
    url = "https://a.example.com/feed"
    net = _Net(episode_fails={url + "/ep.mp3"}, curl_reads={url + "/ep.mp3"})
    result = _check(url, net)
    assert net.curled == [url + "/ep.mp3"]
    assert result.episode_host == "a.example.com"
    assert result.verdict == BUG


def test_without_curl_a_failure_is_unrefereed_not_passed() -> None:
    url = "https://a.example.com/feed"
    result = _check(url, _Net(reader_fails={url}, curl_missing=True))
    assert result.verdict == UNREFEREED


def test_a_private_feed_is_never_sent_to_feed_repair_or_written_down() -> None:
    net = _Net(reader_fails={_PRIVATE}, probe_fails={_PRIVATE})
    result = _check(_PRIVATE, net, title="Members Only")
    assert net.repaired == []
    assert result.repair == {"status": "not searched", "note": "a private feed is never sent"}
    meta = {"when": "now", "version": "2.0.0+1", "opml": "library.opml"}
    for text in (render_markdown([result], meta), to_json([result], meta)):
        assert "s3cr3tvalue" not in text
        assert "/members/" not in text
        assert "feeds.example.com (private feed; address withheld)" in text


@pytest.mark.parametrize(
    ("url", "private"),
    [
        ("https://feeds.megaphone.fm/abc", False),
        ("https://user:pw@feeds.example.com/x", True),
        ("https://x.example.com/rss?auth=abc", True),
        ("https://x.example.com/rss?page=2", False),
        ("https://www.patreon.com/rss/show?auth=1", True),
        ("https://feeds.supercast.com/episodes/abc.rss", True),
        ("https://host.example.com/private/feed.xml", True),
    ],
)
def test_what_counts_as_private(url: str, private: bool) -> None:
    assert is_private(url) is private
    assert feed_key(url).startswith("private:") is private
    assert (url in public_label(url)) is not private


def test_feed_keys_ignore_host_case_and_a_trailing_slash() -> None:
    assert feed_key("https://Feeds.Example.com/show/") == feed_key("https://feeds.example.com/show")


def _result(title: str, *, reader: bool = True, episode: bool = True) -> FeedResult:
    url = f"https://{title.lower()}.example.com/feed"
    return FeedResult(
        title=title,
        feed=url,
        key=feed_key(url),
        reader=PathResult(reader, "" if reader else "The feed is gone."),
        import_probe=PathResult(True),
        episode=PathResult(episode, "" if episode else "HTTP 410"),
    )


def test_the_comparison_makes_regressions_and_fixes_stand_out() -> None:
    previous = [_result("Alpha"), _result("Beta", episode=False), _result("Gone")]
    current = [_result("Alpha", reader=False), _result("Beta"), _result("Fresh")]
    current[0].verdict = BUG
    outcome = compare(current, previous)
    assert any(
        "Alpha: Feed reader" in line and "now fails: The feed is gone." in line
        for line in outcome.regressions
    )
    assert any("Alpha: now a Cast bug" in line for line in outcome.regressions)
    assert outcome.fixed == [
        "Beta: Newest episode, downloader connection (first 4 KB) failed last time and now passes."
    ]
    assert (outcome.added, outcome.missing) == (1, 1)


def test_json_round_trips_for_the_next_runs_compare(tmp_path: Path) -> None:
    results = [_result("Alpha"), _result("Beta", reader=False)]
    results[1].extras["chapters"] = PathResult(True, "", 0.5, "12 chapter(s)")
    results[1].repair = {"status": "not_found"}
    path = tmp_path / "run.json"
    path.write_text(to_json(results, {"when": "x"}), encoding="utf-8")
    loaded = load_json(path)
    assert [r.title for r in loaded] == ["Alpha", "Beta"]
    assert loaded[1].reader.ok is False and loaded[1].extras["chapters"].detail == "12 chapter(s)"
    assert loaded[1].repair == {"status": "not_found"}
    assert load_json(tmp_path / "missing.json") == []
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert load_json(tmp_path / "bad.json") == []


def test_the_report_counts_each_path_and_names_the_release_bar() -> None:
    results = [_result("Alpha"), _result("Beta", reader=False)]
    results[1].curl_feed = PathResult(True, "HTTP 200")
    results[1].verdict = BUG
    text = render_markdown(results, {"when": "w", "version": "2.0.0+1", "opml": "lib.opml"})
    assert "| Feed reader (fetch_and_parse_feed) | 1 of 2 |" in text
    assert "Verdicts: 1 Cast bug(s), 0 publisher problem(s), 0 unrefereed." in text
    assert "Beta (https://beta.example.com/feed): Feed reader: The feed is gone." in text
    assert "curl on the feed: reads it" in text


def test_main_writes_markdown_and_json_and_fails_on_a_cast_bug(tmp_path: Path) -> None:
    opml = tmp_path / "library.opml"
    opml.write_text(
        '<?xml version="1.0"?><opml version="2.0"><body>'
        '<outline text="Good" xmlUrl="https://good.example.com/feed"/>'
        '<outline text="Broken" xmlUrl="https://broken.example.com/feed"/>'
        "</body></opml>",
        encoding="utf-8",
    )
    broken = "https://broken.example.com/feed"
    net = _Net(reader_fails={broken}, curl_reads={broken})
    out = tmp_path / "report.md"
    status = tool.main([str(opml), "--out", str(out), "--workers", "2"], probes=net.probes())
    assert status == 1
    assert "Broken" in out.read_text(encoding="utf-8")
    data = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert [f["verdict"] for f in data["feeds"]] == [OK, BUG]
    # Run again against itself: no regression, and a clean library passes.
    clean = _Net()
    again = tmp_path / "again.md"
    status = tool.main(
        [str(opml), "--out", str(again), "--compare", str(out.with_suffix(".json"))],
        probes=clean.probes(),
    )
    assert status == 0
    assert "1 fixed" in again.read_text(encoding="utf-8")


def test_an_unreadable_library_says_so(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert tool.main([str(tmp_path / "nope.opml")], probes=_Net().probes()) == 2
    assert "Could not read nope.opml" in capsys.readouterr().err


def test_sampling_is_repeatable_and_bounded() -> None:
    feeds = [tool.Feed(f"S{i}", f"https://s{i}.example.com/f") for i in range(50)]
    args = SimpleNamespace(match="", sample=5, seed=7, limit=0)
    first = tool._choose(list(feeds), args)  # type: ignore[arg-type]
    assert len(first) == 5 and first == tool._choose(list(feeds), args)  # type: ignore[arg-type]


# -- the referee looks at what curl got, the way Cast does ------------------------


def _fake_curl(monkeypatch: pytest.MonkeyPatch, body: bytes, code: str = "200") -> list[list[str]]:
    calls: list[list[str]] = []

    def run(args: list[str], **_kwargs: Any) -> SimpleNamespace:
        calls.append(list(args))
        target = args[args.index("--output") + 1]
        if target != __import__("os").devnull:
            Path(target).write_bytes(body)
        return SimpleNamespace(returncode=0, stdout=f"{code} 0", stderr="")

    monkeypatch.setattr(tool, "_curl_path", lambda: "curl")
    monkeypatch.setattr("quill.stability.safe_subprocess.run_subprocess_safely", run)
    return calls


@pytest.mark.parametrize(
    ("body", "said"),
    [
        (b'<!DOCTYPE html>\n<html lang="en"><head><title>Parked</title>', "a web page"),
        (b'<?xml version="1.0"?><rss><channel><title>T</title></channel></rss>', "no episodes"),
    ],
)
def test_a_200_that_is_no_feed_fails_for_curl_too(
    monkeypatch: pytest.MonkeyPatch, body: bytes, said: str
) -> None:
    _fake_curl(monkeypatch, body)
    ok, sentence = tool._live_curl("https://feeds.example/x.rss", True)
    assert ok is False
    assert said in sentence


def test_a_real_feed_still_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_curl(monkeypatch, b'<?xml version="1.0"?><rss><channel><item><title>E1')
    assert tool._live_curl("https://feeds.example/x.rss", True)[0] is True
    body = Path(calls[0][calls[0].index("--output") + 1])
    assert not body.exists()  # the kept body is cleaned up


def test_an_episode_body_is_not_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _fake_curl(monkeypatch, b"")
    assert tool._live_curl("https://cdn.example/1.mp3", False)[0] is True
    assert calls[0][calls[0].index("--output") + 1] == __import__("os").devnull
