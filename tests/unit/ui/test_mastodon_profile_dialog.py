"""The Mastodon profile dialog's follow/unfollow toggle updates label + text."""

from __future__ import annotations

from quill.core.mastodon.social import Account, Relationship, Status
from quill.ui.mastodon_social_dialogs import MastodonProfileDialog


class _FakeStatic:
    def __init__(self) -> None:
        self.label = ""

    def SetLabel(self, value: str) -> None:  # noqa: N802 - wx shape
        self.label = value


def _dialog(rel: Relationship, toggle) -> MastodonProfileDialog:
    d = MastodonProfileDialog.__new__(MastodonProfileDialog)
    d._account = Account(id="1", acct="alice", display_name="Alice")
    d._relationship = rel
    d._on_toggle_follow = toggle
    d._announce = lambda _m: None
    d._relationship_text = _FakeStatic()
    d._follow_btn = _FakeStatic()

    def _set_name(_ctrl, _name):
        pass

    # set_accessible_name is imported at module scope; patch via the module.
    import quill.ui.mastodon_social_dialogs as mod

    mod.set_accessible_name = _set_name  # type: ignore[assignment]
    return d


def test_follow_label_reflects_state() -> None:
    d = _dialog(Relationship("1", following=False, followed_by=False), toggle=lambda f, fin: None)
    assert d._follow_label() == "&Follow"
    d._relationship = Relationship("1", following=True, followed_by=False)
    assert d._follow_label() == "Un&follow"


def test_on_follow_updates_button_and_summary() -> None:
    now_following = Relationship("1", following=True, followed_by=True)
    d = _dialog(
        Relationship("1", following=False, followed_by=True),
        toggle=lambda follow, finish: finish(now_following if follow else None),
    )
    d._on_follow(None)
    assert d._relationship.following is True
    assert d._follow_btn.label == "Un&follow"
    assert "follow each other" in d._relationship_text.label


def test_on_follow_failure_leaves_state() -> None:
    d = _dialog(
        Relationship("1", following=False, followed_by=False),
        toggle=lambda follow, finish: finish(None),  # host reports failure
    )
    d._on_follow(None)
    assert d._relationship.following is False  # unchanged
    assert d._pending is False  # and the button answers again


def test_a_second_press_while_the_server_answers_sends_nothing() -> None:
    """One press is one request: the window stays live, so a repeat must not
    follow and then unfollow (#4706 row 7)."""
    asked: list[tuple[bool, object]] = []
    said: list[str] = []
    d = _dialog(
        Relationship("1", following=False, followed_by=False),
        toggle=lambda follow, finish: asked.append((follow, finish)),
    )
    d._announce = said.append
    d._on_follow(None)  # returns at once: nothing has answered yet
    assert d._relationship.following is False
    d._on_follow(None)
    assert len(asked) == 1
    assert said == ["Still working on the last change."]
    asked[0][1](Relationship("1", following=True, followed_by=False))
    assert d._follow_btn.label == "Un&follow"
    assert said[-1] == f"Now following {d._account.label}."
    d._on_follow(None)  # finished, so the next press is a new request
    assert [follow for follow, _ in asked] == [True, False]


def test_an_answer_after_the_window_closed_is_reported_without_touching_it() -> None:
    asked: list[object] = []
    said: list[str] = []
    d = _dialog(
        Relationship("1", following=False, followed_by=False),
        toggle=lambda _follow, finish: asked.append(finish),
    )
    d._announce = said.append
    d._on_follow(None)
    d._closed = True
    d._follow_btn = None  # destroyed: any touch would raise
    d._relationship_text = None
    asked[0](Relationship("1", following=True, followed_by=False))
    assert said == [f"Now following {d._account.label}."]


def test_every_access_key_in_the_profile_window_is_claimed_once(wx_session_app) -> None:
    """Bio, Follow, posts and the two people lists each get their own letter.

    The lists' labels are built per heading, so the static GATE-14 scan cannot
    see them: this builds the real window and reads the letters off the controls.
    """
    import wx

    from quill.tools.check_access_keys import mnemonic_of

    people = [Account(id="2", acct="bob", display_name="Bob")]
    frame = wx.Frame(None)
    try:
        profile = MastodonProfileDialog(
            frame,
            account=Account(id="1", acct="alice", display_name="Alice", note="Hello"),
            relationship=Relationship("1", following=False, followed_by=False),
            on_toggle_follow=lambda _follow, _finish: None,
            favouriters=people,
            boosters=people,
            statuses=[Status("9", people[0], "hi", "", "", "")],
        )
        letters = [
            mnemonic_of(child.GetLabel())
            for child in profile.dialog.GetChildren()
            if isinstance(child, (wx.StaticText, wx.Button, wx.CheckBox))
        ]
        letters = [letter for letter in letters if letter]
        assert len(letters) >= 5
        assert len(letters) == len(set(letters)), letters
        profile.dialog.Destroy()
    finally:
        frame.Destroy()
