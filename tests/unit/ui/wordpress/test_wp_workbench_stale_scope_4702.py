"""#4702 C104: after a reconnect or profile edit the Workbench signs in and reads authority again.

Fake sessions only: each "sign-in" is a FakeApi made for the profile as it is then.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.wordpress.sites import SiteProfile, SiteStore  # noqa: E402
from quill.ui.wordpress_workbench_window import WordPressWorkbenchProvider  # noqa: E402
from tests.unit.ui.wordpress.test_wp_workbench_window import SITE, FakeApi, _Host  # noqa: E402


class _Commands:
    """The editor's side: the saved sites, which a reconnect rewrites."""

    def __init__(self) -> None:
        self.host = _Host([])
        self.username = "admin"

    def sites(self) -> SiteStore:
        return SiteStore([SiteProfile("s1", SITE, "https://radio.example", self.username)], "s1")


@pytest.fixture
def signed_in(wx_session_app, tmp_path):
    commands = _Commands()
    sessions: list[FakeApi] = []

    def api_for(profile: SiteProfile) -> Any:
        api = FakeApi()
        api.auth.username = profile.username  # type: ignore[misc]
        api.role = "administrator" if profile.username == "admin" else "subscriber"
        sessions.append(api)
        return api

    provider = WordPressWorkbenchProvider(
        commands, announce=lambda _text: None, data_dir=tmp_path, api_for=api_for
    )
    yield provider, commands, sessions
    provider.close()


def test_a_reconnect_as_somebody_else_drops_the_old_session_and_its_authority(signed_in) -> None:
    provider, commands, sessions = signed_in
    before = provider.ensure(provider.ctx(SITE))
    assert before.account.roles == ("administrator",) and len(sessions) == 1

    commands.username = "visitor"  # reconnected with another account's password
    provider.reload_profiles()

    after = provider.ctx(SITE)
    assert after is not before and len(sessions) == 2
    assert after.account is None  # authority is not carried over; it is read again
    assert provider.ensure(after).account.roles == ("subscriber",)
    assert provider.profile(SITE).username == "visitor"


def test_nothing_changes_between_reloads_while_a_site_is_in_use(signed_in) -> None:
    provider, _commands, sessions = signed_in
    first = provider.ctx(SITE)
    assert provider.ctx(SITE) is first and len(sessions) == 1  # one sign-in per load
