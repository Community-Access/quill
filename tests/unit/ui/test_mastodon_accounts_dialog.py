"""The Mastodon Accounts window stays on the account the person was working with."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.mastodon import accounts


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    secrets: dict[str, str] = {}
    monkeypatch.setattr(accounts, "save_secret", lambda n, v: secrets.__setitem__(n, v))
    monkeypatch.setattr(accounts, "load_secret", lambda n: secrets.get(n, ""))
    monkeypatch.setattr(accounts, "delete_secret", lambda n: bool(secrets.pop(n, None)))


def _add(name: str) -> accounts.MastodonAccount:
    return accounts.add_account(
        nickname=name,
        instance_url="https://mastodon.social",
        handle=f"@{name}@mastodon.social",
        client_id="c",
        client_secret="s",
        access_token=f"t-{name}",
    )


def test_actions_keep_the_selection_on_the_intended_account(wx_session_app, store, monkeypatch):
    import wx

    from quill.ui import mastodon_accounts_dialog, mastodon_dialogs

    first, second, third = _add("one"), _add("two"), _add("three")
    dialog = mastodon_dialogs.MastodonAccountsDialog(None)
    try:
        ids = dialog._account_ids
        assert dialog._selected_id() == ids[0]  # opens on the first, as before
        dialog._list.SetSelection(2)
        dialog._on_set_default()  # an action on the third must not jump to the first
        assert dialog._selected_id() == ids[2]
        dialog._on_toggle_spellcheck()
        dialog._refresh()
        assert dialog._selected_id() == ids[2]

        monkeypatch.setattr(
            mastodon_accounts_dialog, "show_modal_dialog", lambda *_a, **_k: wx.ID_YES
        )
        dialog._list.SetSelection(1)
        dialog._on_remove()  # removing the middle row lands on the row that took its place
        assert dialog._account_ids == [ids[0], ids[2]]
        assert dialog._selected_id() == ids[2]
        dialog._list.SetSelection(1)
        dialog._on_remove()  # removing the last row lands on the new last row
        assert dialog._selected_id() == ids[0]
        assert {first.id, second.id, third.id} >= set(dialog._account_ids)
    finally:
        dialog.dialog.Destroy()


def test_refresh_can_land_on_a_named_account(wx_session_app, store):
    from quill.ui import mastodon_dialogs

    _add("one")
    dialog = mastodon_dialogs.MastodonAccountsDialog(None)
    try:
        newest = _add("two")
        dialog._refresh(select=newest.id)
        assert dialog._selected_id() == newest.id
    finally:
        dialog.dialog.Destroy()
