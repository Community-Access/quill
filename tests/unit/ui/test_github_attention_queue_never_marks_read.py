"""Loading the attention queue only reads: it never marks a notification read (GX02)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.github.attention_queue import GitHubAttentionQueue
from quill.core.github.explore import GitHubExploreClient
from quill.ui import github_explore_dialog


class _Control:
    def __init__(self, value: str = "") -> None:
        self.value = value
        self.items: list[str] = []

    def GetValue(self) -> str:
        return self.value

    def SetValue(self, value: str) -> None:
        self.value = value

    def SetLabel(self, value: str) -> None:
        self.value = value

    def Set(self, values: list[str]) -> None:
        self.items = values

    def Enable(self, _value: bool) -> None:
        return None

    def SetSelection(self, _value: int) -> None:
        return None

    def SetFocus(self) -> None:
        return None


class _RecordingProvider:
    """Reads succeed; every write, notification call included, is recorded."""

    def __init__(self) -> None:
        self.is_authenticated = True
        self.token = "secret"
        self.writes: list[str] = []
        user = SimpleNamespace(login="me")
        self._gh = SimpleNamespace(get_user=lambda *_a: user, search_issues=self._search)

    def _search(self, _query: str):
        return [
            SimpleNamespace(
                number=3,
                title="Work 3",
                html_url="https://github.com/o/r/issues/3",
                repository=SimpleNamespace(full_name="o/r"),
                state="open",
                pull_request=None,
            )
        ]

    def mark_notification_read(self, notification_id: str) -> None:
        self.writes.append(f"mark_read:{notification_id}")

    def __getattr__(self, name: str):
        # Any other provider method the load reaches for is a write or a surprise.
        if name.startswith(("mark_", "set_", "delete_", "update_", "patch_", "put_")):
            return lambda *a, **k: self.writes.append(name)
        raise AttributeError(name)


def test_the_client_load_reads_only(tmp_path) -> None:
    provider = _RecordingProvider()
    result = GitHubExploreClient(provider).fetch_with_status("attention")  # type: ignore[arg-type]

    assert result.items
    assert provider.writes == []


def test_the_dialog_load_marks_nothing_read(monkeypatch, tmp_path) -> None:
    provider = _RecordingProvider()
    dialog = object.__new__(github_explore_dialog.GitHubExploreDialog)
    loaded: list[tuple] = []
    dialog._client = GitHubExploreClient(provider)  # type: ignore[arg-type]
    dialog._wx = SimpleNamespace(CallAfter=lambda func, *args: loaded.append((func, args)))
    dialog._view_key = lambda: "attention"
    dialog._repo = _Control()
    dialog._query = _Control()
    dialog._person = _Control()
    dialog._status = _Control()
    dialog._queue_options_btn = _Control()
    dialog._attention_state = None
    dialog._selected_keys = {}
    dialog._initial_discussion = None
    dialog._load_token = 0
    state = GitHubAttentionQueue.load("me", tmp_path / "queue.json")
    monkeypatch.setattr(
        GitHubAttentionQueue, "load", classmethod(lambda _cls, _login, path=None: state)
    )

    class _Inline:
        def __init__(self, target, **_kw) -> None:
            self._target = target

        def start(self) -> None:
            self._target()

    monkeypatch.setattr(github_explore_dialog.threading, "Thread", _Inline)

    dialog._load(None)

    assert len(loaded) == 1
    assert loaded[0][0] == dialog._loaded
    assert loaded[0][1][1] is not None  # the rows arrived
    assert provider.writes == []
